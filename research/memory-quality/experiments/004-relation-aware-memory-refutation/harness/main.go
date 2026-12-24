// External driver. Build this file from the pinned module directory.
package main

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/rand"
	"crypto/sha1"
	"encoding/json"
	"fmt"
	v "github.com/triageagent-dev/x-ray/v2/api/v1"
	ms "github.com/triageagent-dev/x-ray/v2/pkg/memstore"
	sdk "github.com/triageagent-dev/x-ray/v2/pkg/xray"
	"io"
	core "k8s.io/api/core/v1"
	meta "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/client-go/tools/clientcmd"
	api "k8s.io/client-go/tools/clientcmd/api"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/envtest"
	"sort"
	"strings"
	"time"
)

type row map[string]any
type spec = v.MemoryCellSpec
type graph struct {
	ID, Query       string
	Cells           map[string]spec
	Prepare, Repeat bool
}

var ctx = context.Background()
var k client.Client
var c *sdk.Client
var enc *json.Encoder
var phase, caseID string
var seq int

func check(e error) {
	if e != nil {
		panic(e)
	}
}
func require(ok bool, msg string) {
	if !ok {
		panic(caseID + " " + msg)
	}
}
func emit(r row)           { r["case"] = caseID; r["phase"] = phase; check(enc.Encode(r)) }
func encoded(x any) string { b, e := json.Marshal(x); check(e); return string(b) }
func (g graph) id(x string) string {
	if strings.HasPrefix(x, "event:") {
		return x
	}
	return g.ID + "-" + x
}
func (g graph) keys() []string {
	var a []string
	for x := range g.Cells {
		a = append(a, x)
	}
	sort.Strings(a)
	return a
}
func (g graph) setup() {
	for _, x := range g.keys() {
		s := g.Cells[x]
		s.ID = g.id(x)
		s.Subject = g.ID
		s.Title = s.ID + " " + s.Content
		s.Kind = "stable_fact"
		s.Scope = "public"
		s.Status = "active"
		s.Confidence = "high"
		s.CreatedAt = meta.Now()
		s.UpdatedAt = s.CreatedAt
		for j, r := range s.EvidenceRefs {
			s.EvidenceRefs[j] = g.id(r)
		}
		for j := range s.Links {
			l := &s.Links[j]
			l.ToID = g.id(l.ToID)
			for z, r := range l.EvidenceRefs {
				l.EvidenceRefs[z] = g.id(r)
			}
			require(ms.ThoughtLinkRejection(s.ID, *l) == "", "bad link")
		}
		g.Cells[x] = s
	}
}
func (g graph) matches(states map[string]spec) bool {
	for x, w := range g.Cells {
		a := states[x]
		if x == "y" {
			w.Status = "stale"
		}
		if x == "z" {
			w.Status = "superseded"
		}
		if a.ID != w.ID || a.Status != w.Status || a.Origin != w.Origin || a.Content != w.Content || a.Subject != w.Subject || strings.Join(a.EvidenceRefs, ",") != strings.Join(w.EvidenceRefs, ",") || len(a.Links) != len(w.Links) {
			return false
		}
		for j, l := range w.Links {
			if encoded(a.Links[j]) != encoded(l) {
				return false
			}
		}
	}
	return true
}
func (g graph) store() {
	s := ms.NewStore()
	for _, x := range g.keys() {
		if x == "u" {
			continue
		}
		a := g.Cells[x]
		a.Links = nil
		_, msg := s.Upsert(ms.Item{MemoryCellSpec: a})
		require(msg == "", msg)
	}
	for _, a := range g.Cells {
		for _, l := range a.Links {
			require(s.AddLink(a.ID, l), "add")
		}
	}
	if g.Prepare {
		require(s.Expire(g.id("y")), "expire")
		_, msg := s.Supersede(g.id("z"), ms.Item{MemoryCellSpec: g.Cells["u"]})
		require(msg == "", msg)
	}
	snap := func() map[string]spec {
		out := map[string]spec{}
		for x := range g.Cells {
			a, ok := s.Get(g.id(x))
			require(ok, "missing")
			out[x] = a.MemoryCellSpec
		}
		return out
	}
	before := snap()
	emit(row{"store": before})
	require(g.matches(before), "store preload")
	for _, phase = range g.phases() {
		start := time.Now()
		ok, ids := s.Refute(g.id("a"), "Audit withdrew report", []string{"event:audit"}, start)
		ns := time.Since(start).Nanoseconds()
		require(ok, "refute")
		emit(row{"store": snap(), "cascaded": ids, "ns": ns})
	}
}
func (g graph) phases() []string {
	if g.Repeat {
		return []string{"after", "again"}
	}
	return []string{"after"}
}

// Local proxy-load identities for this isolated, loopback-only dev server.
type recorder struct{}

func (recorder) RoundTrip(r *http.Request) (*http.Response, error) {
	if r.Method != "POST" {
		return http.DefaultTransport.RoundTrip(r)
	}
	seq++
	j := seq / 10
	r.Header.Set("X-Forwarded-For", fmt.Sprintf("10.44.%d.%d", j/250, j%250+1))
	b, e := io.ReadAll(r.Body)
	check(e)
	r.Body.Close()
	r.Body = io.NopCloser(bytes.NewReader(b))
	res, e := http.DefaultTransport.RoundTrip(r)
	if e != nil {
		return res, e
	}
	body, e := io.ReadAll(res.Body)
	check(e)
	res.Body.Close()
	res.Body = io.NopCloser(bytes.NewReader(body))
	emit(row{"request": string(b), "response": string(body), "http": res.StatusCode})
	return res, nil
}
func port() string {
	l, e := net.Listen("tcp", "127.0.0.1:0")
	check(e)
	defer l.Close()
	return l.Addr().String()
}
func start() {
	env := &envtest.Environment{CRDDirectoryPaths: []string{os.Getenv("X") + "/config/crd"}, ErrorIfCRDPathMissing: true}
	cfg, e := env.Start()
	check(e)
	defer env.Stop()
	cfg.QPS = -1
	sc := runtime.NewScheme()
	check(core.AddToScheme(sc))
	check(v.AddToScheme(sc))
	k, e = client.New(cfg, client.Options{Scheme: sc})
	check(e)
	check(k.Create(ctx, &core.Namespace{ObjectMeta: meta.ObjectMeta{Name: "xray"}}))
	token := rand.Text()
	check(k.Create(ctx, &core.Secret{ObjectMeta: meta.ObjectMeta{Name: "local-mcp", Namespace: "xray"}, StringData: map[string]string{"token": token}}))
	dir, e := os.MkdirTemp("", "isolated004")
	check(e)
	defer os.RemoveAll(dir)
	conf := api.NewConfig()
	conf.Clusters["local"] = &api.Cluster{Server: cfg.Host, CertificateAuthorityData: cfg.CAData}
	conf.AuthInfos["local"] = &api.AuthInfo{ClientCertificateData: cfg.CertData, ClientKeyData: cfg.KeyData}
	conf.Contexts["local"] = &api.Context{Cluster: "local", AuthInfo: "local"}
	conf.CurrentContext = "local"
	check(clientcmd.WriteToFile(*conf, filepath.Join(dir, "config")))
	addr := port()
	cmd := exec.Command(os.Getenv("W")+"/xray", "--dev", "--kubeconfig=config", "--namespace=xray", "--http-address="+port(), "--mcp-address="+addr, "--metrics-address=", "--mcp-token-secret=local-mcp", "--mcp-oauth=false", "--ui=false", "--trusted-proxy-hops=1", "--memory-write-dedup=false", "--embedding-endpoint=", "--gcp-project=", "--gemini-api-key=", "--mental-maps-dir=")
	cmd.Dir = dir
	cmd.Env = []string{"HOME=" + dir, "POD_NAME=local"}
	cmd.Stderr = os.Stderr
	cmd.Stdout = os.Stderr
	check(cmd.Start())
	defer func() {
		cmd.Process.Kill()
		cmd.Wait()
		emit(row{"server_cpu_us": (cmd.ProcessState.UserTime() + cmd.ProcessState.SystemTime()).Microseconds()})
	}()
	for j := 0; j < 300; j++ {
		a, e := net.DialTimeout("tcp", addr, time.Second)
		if e == nil {
			a.Close()
			break
		}
		time.Sleep(time.Millisecond * 100)
	}
	c, e = sdk.Connect(ctx, "http://"+addr+"/mcp", sdk.WithToken(token), sdk.WithHTTPClient(&http.Client{Transport: recorder{}, Timeout: 15 * time.Second}))
	check(e)
	defer c.Close()
	run()
}
func resource(s spec) *v.MemoryCell {
	return &v.MemoryCell{ObjectMeta: meta.ObjectMeta{Name: fmt.Sprintf("%s-%x", s.ID, sha1.Sum([]byte(s.ID)))[:len(s.ID)+9], Namespace: "xray"}, Spec: s}
}
func (g graph) persisted(want map[string]string) map[string]spec {
	out := map[string]spec{}
	for _, x := range g.keys() {
		key := client.ObjectKeyFromObject(resource(g.Cells[x]))
		for j := 0; ; j++ {
			o := &v.MemoryCell{}
			e := k.Get(ctx, key, o)
			if e == nil && (want[x] == "" || o.Spec.Status == want[x]) {
				out[x] = o.Spec
				break
			}
			if j > 300 {
				emit(row{"failed_read": o.Spec})
				check(e)
				panic("persistence " + key.Name)
			}
			time.Sleep(20 * time.Millisecond)
		}
	}
	return out
}
func (g graph) read(want map[string]string) {
	p := g.persisted(want)
	emit(row{"cr": p})
	var ids []string
	for _, x := range g.keys() {
		ids = append(ids, g.id(x))
	}
	for j := 0; ; j++ {
		a, e := c.Fetch(ctx, ids)
		check(e)
		m := map[string]spec{}
		for _, it := range a {
			var s spec
			check(json.Unmarshal([]byte(encoded(it)), &s))
			m[strings.TrimPrefix(it.ID, g.ID+"-")] = s
		}
		if phase != "before" || g.matches(m) {
			emit(row{"fetch": a})
			break
		}
		require(j < 200, "fetch preload")
		time.Sleep(30 * time.Millisecond)
	}
	if phase == "before" {
		require(g.matches(p), "CR preload")
	}
	if phase == "again" {
		return
	}
	hits, e := c.Search(ctx, g.Query, sdk.WithSubject(g.ID), sdk.WithLimit(10))
	check(e)
	a, e := c.Context(ctx, g.id("a"), 8)
	check(e)
	b, e := c.Context(ctx, g.id("b"), 8)
	check(e)
	emit(row{"search": hits, "a": a, "b": b})
}
func (g graph) native() {
	for _, x := range g.keys() {
		if x != "u" {
			check(k.Create(ctx, resource(g.Cells[x])))
		}
	}
	want := map[string]string{}
	if g.Prepare {
		for j := 0; ; j++ {
			a, e := c.Fetch(ctx, []string{g.id("y"), g.id("z")})
			check(e)
			if len(a) == 2 {
				break
			}
			require(j < 200, "history load")
			time.Sleep(30 * time.Millisecond)
		}
		check(c.Expire(ctx, g.id("y")))
		u := g.Cells["u"]
		result, e := c.Supersede(ctx, g.id("z"), sdk.Write{ID: u.ID, Kind: u.Kind, Scope: u.Scope, Title: u.Title, Content: u.Content, Subject: u.Subject, Confidence: u.Confidence, EvidenceRefs: u.EvidenceRefs})
		check(e)
		require(result.ID == u.ID, "successor ID")
		want = map[string]string{"y": "stale", "z": "superseded", "u": "active"}
	}
	phase = "before"
	g.read(want)
	for _, phase = range g.phases() {
		t := time.Now()
		res, e := c.Refute(ctx, g.id("a"), "Audit withdrew report", []string{"event:audit"})
		ns := time.Since(t).Nanoseconds()
		check(e)
		emit(row{"refute": res, "ns": ns})
		want = map[string]string{"a": "stale"}
		for _, id := range res.Cascaded {
			want[strings.TrimPrefix(id, g.ID+"-")] = "stale"
		}
		g.read(want)
	}
}
func run() {
	var graphs []graph
	b, e := os.ReadFile("fixtures/graphs.json")
	check(e)
	check(json.Unmarshal(b, &graphs))
	for _, g := range graphs {
		caseID = g.ID
		phase = "before"
		g.setup()
		if c == nil {
			g.store()
		} else {
			phase = "seed"
			g.native()
		}
	}
}
func main() {
	f, e := os.OpenFile(os.Args[2], os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	check(e)
	defer f.Close()
	z := gzip.NewWriter(f)
	defer func() { check(z.Close()) }()
	enc = json.NewEncoder(z)
	emit(row{"start": time.Now().UTC(), "layer": os.Args[1]})
	if os.Args[1] == "go" {
		run()
	} else {
		start()
	}
	emit(row{"end": time.Now().UTC(), "posts": seq})
}
