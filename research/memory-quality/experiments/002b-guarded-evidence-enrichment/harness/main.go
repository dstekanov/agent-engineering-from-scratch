// Run only inside the disposable directory created by launch.py.
package main

import (
	"compress/gzip"
	"context"
	"crypto/rand"
	"crypto/sha1"
	"encoding/json"
	"fmt"
	"net"
	"net/http"
	"net/http/httptest"
	"net/http/httputil"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	m "github.com/triageagent-dev/x-ray/v2/api/v1"
	sdk "github.com/triageagent-dev/x-ray/v2/pkg/xray"
	apierrors "k8s.io/apimachinery/pkg/api/errors"
	meta "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/client-go/rest"
	"k8s.io/client-go/tools/clientcmd"
	"sigs.k8s.io/controller-runtime/pkg/client"
)

type row map[string]any

var supplement func(string)
var observeAPI func(*http.Response)
var ctx = context.Background()
var k client.Client
var enc *json.Encoder
var lock sync.Mutex
var scenario, run, endpoint, config string
var fixture struct {
	Claims, Sources map[string]struct{ Title, Content string }
}
var fault atomic.Value
var arrived, release chan struct{}
var seq atomic.Int64
var services []*exec.Cmd
var a, b *sdk.Client
var clients [50]*sdk.Client

func check(e error) {
	if e != nil {
		panic(e)
	}
}
func emit(op string, r row) {
	lock.Lock()
	defer lock.Unlock()
	if enc == nil {
		return
	}
	r["at"] = time.Now().UnixNano()
	r["op"] = op
	r["case"] = scenario
	r["run"] = run
	check(enc.Encode(r))
}
func errstr(e error) string {
	if e == nil {
		return ""
	}
	if sdk.IsRevisionConflict(e) {
		return "revision_conflict"
	}
	return e.Error()
}
func port() string {
	l, e := net.Listen("tcp", "127.0.0.1:0")
	check(e)
	defer l.Close()
	return l.Addr().String()
}

// Only the X-Ray process uses the relay. The observer contacts envtest directly.
func relay(cfg *rest.Config) {
	u, e := url.Parse(cfg.Host)
	check(e)
	p := httputil.NewSingleHostReverseProxy(u)
	p.Transport, e = rest.TransportFor(cfg)
	check(e)
	p.FlushInterval = -1
	secret := rand.Text()
	fault.Store("")
	p.ModifyResponse = func(r *http.Response) error {
		if strings.Contains(r.Request.URL.Path, "/memorycells/") {
			if observeAPI != nil {
				observeAPI(r)
			}
			emit("api", row{"path": r.Request.URL.Path, "method": r.Request.Method, "code": r.StatusCode})
			if r.Request.Method == "PUT" && fault.CompareAndSwap("lost", "") {
				return fmt.Errorf("injected response loss")
			}
		}
		return nil
	}
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Basic "+secret {
			w.WriteHeader(403)
			return
		}
		r.Header.Del("Authorization")
		if strings.Contains(r.URL.Path, "/memorycells/") {
			if r.Method == "GET" && fault.CompareAndSwap("offline", "") {
				w.WriteHeader(503)
				return
			}
			if r.Method == "PUT" && !strings.HasSuffix(r.URL.Path, "/status") {
				if fault.CompareAndSwap("reject", "") {
					w.WriteHeader(403)
					return
				}
				if fault.CompareAndSwap("hold", "") {
					close(arrived)
					select {
					case <-release:
					case <-time.After(12 * time.Second):
					}
				}
				if fault.CompareAndSwap("timeout", "") {
					time.Sleep(350 * time.Millisecond)
				}
			}
		}
		p.ServeHTTP(w, r)
	}))
	// Local HTTP kubeconfig cannot carry credentials. Use a private random URL prefix.
	auth := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !strings.HasPrefix(r.URL.Path, "/"+secret+"/") {
			w.WriteHeader(403)
			return
		}
		r.URL.Path = strings.TrimPrefix(r.URL.Path, "/"+secret)
		r.Header.Set("Authorization", "Basic "+secret)
		s.Config.Handler.ServeHTTP(w, r)
	}))
	config, _ = filepath.Abs("relay.json")
	check(os.WriteFile(config, []byte(fmt.Sprintf(`{"apiVersion":"v1","kind":"Config","clusters":[{"name":"local","cluster":{"server":"%s/%s"}}],"contexts":[{"name":"local","context":{"cluster":"local","user":"local"}}],"current-context":"local","users":[{"name":"local","user":{}}]}`, auth.URL, secret)), 0600))
}

type loadProxy struct{}

func (loadProxy) RoundTrip(r *http.Request) (*http.Response, error) {
	i := seq.Add(1) / 10
	r.Header.Set("X-Forwarded-For", fmt.Sprintf("10.9.%d.%d", i/250, i%250+1))
	return http.DefaultTransport.RoundTrip(r)
}
func connect(addr string) *sdk.Client {
	c, e := sdk.Connect(ctx, "http://"+addr+"/mcp", sdk.WithToken(os.Getenv("MCP_TEST")), sdk.WithHTTPClient(&http.Client{Transport: loadProxy{}, Timeout: 30 * time.Second}))
	check(e)
	return c
}
func serve() string {
	addr := port()
	dir := fmt.Sprint("node", len(services))
	check(os.Mkdir(dir, 0700))
	args := []string{"--dev", "--kubeconfig=" + config, "--namespace=xray", "--http-address=" + port(), "--mcp-address=" + addr, "--metrics-address=", "--mcp-token-secret=xray-mcp-token", "--mcp-oauth=false", "--ui=false", "--trusted-proxy-hops=1", "--memory-write-dedup=false", "--embedding-endpoint=" + endpoint, "--embedding-dims=3", "--gcp-project=", "--gemini-api-key=", "--mental-maps-dir="}
	if scenario == "S11" {
		args = append(args, "--leader-elect")
	}
	cmd := exec.Command(os.Getenv("XRAY_BIN"), args...)
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "HOME="+os.Getenv("HOME")+"/"+dir, "POD_NAME="+dir)
	f, e := os.Create(dir + ".log")
	check(e)
	cmd.Stdout = f
	cmd.Stderr = f
	check(cmd.Start())
	services = append(services, cmd)
	emit("start", row{"node": dir, "address": addr})
	for j := 0; j < 300; j++ {
		c, e := net.DialTimeout("tcp", addr, 100*time.Millisecond)
		if e == nil {
			c.Close()
			return addr
		}
		time.Sleep(100 * time.Millisecond)
	}
	panic("listener")
}
func stop(cmd *exec.Cmd) {
	if cmd.ProcessState == nil {
		cmd.Process.Kill()
		cmd.Wait()
		emit("stop", row{"node": cmd.Dir, "cpu_us": (cmd.ProcessState.UserTime() + cmd.ProcessState.SystemTime()).Microseconds()})
	}
}
func cell(id string) *m.MemoryCell {
	x := fixture.Claims["c1"]
	if y, ok := fixture.Sources[id]; ok {
		x = y
	}
	return &m.MemoryCell{ObjectMeta: meta.ObjectMeta{Name: fmt.Sprintf("%s-%x", id, sha1.Sum([]byte(id)))[:len(id)+9], Namespace: "xray"}, Spec: m.MemoryCellSpec{ID: id, Title: x.Title, Content: x.Content, Scope: "public", Subject: "aster-quay", Kind: "stable_fact", Confidence: "high", Origin: "derived", Status: "active", EvidenceRefs: []string{"e1"}, CreatedAt: meta.Now(), UpdatedAt: meta.Now()}}
}
func read(x *m.MemoryCell) *m.MemoryCell {
	y := &m.MemoryCell{}
	check(k.Get(ctx, client.ObjectKeyFromObject(x), y))
	y.ManagedFields = nil
	return y
}
func until(x *m.MemoryCell, pred func(*m.MemoryCell) bool) *m.MemoryCell {
	for i := 0; i < 500; i++ {
		y := read(x)
		if pred(y) {
			return y
		}
		time.Sleep(10 * time.Millisecond)
	}
	panic("persistence gate " + x.Spec.ID)
}
func ready(x *m.MemoryCell) *m.MemoryCell {
	return until(x, func(y *m.MemoryCell) bool { return y.Status.Indexed })
}
func seed(id string) *m.MemoryCell { x := cell(id); check(k.Create(ctx, x)); return ready(x) }
func who(c *sdk.Client) string {
	if c == a {
		return "A"
	}
	return "B"
}
func fetch(c *sdk.Client, id string) sdk.Item {
	start := time.Now()
	items, e := c.FetchPersisted(ctx, []string{id})
	emit("fetch", row{"id": id, "client": who(c), "items": items, "error": errstr(e), "start": start.UnixNano()})
	check(e)
	if len(items) == 0 {
		return sdk.Item{ID: id}
	}
	return items[0]
}
func mirror(c *sdk.Client, x *m.MemoryCell) {
	start := time.Now()
	var items []sdk.Item
	var e error
	for {
		items, e = c.Fetch(ctx, []string{x.Spec.ID})
		if e != nil || len(items) == 1 && items[0].Content == x.Spec.Content && items[0].Status == x.Spec.Status && slices.Equal(items[0].EvidenceRefs, x.Spec.EvidenceRefs) || time.Since(start) > 2*time.Second {
			break
		}
		time.Sleep(10 * time.Millisecond)
	}
	emit("mirror", row{"id": x.Spec.ID, "client": who(c), "items": items, "error": errstr(e), "us": time.Since(start).Microseconds()})
}
func snapshot(id string) *m.MemoryCell {
	x := read(cell(id))
	emit("state", row{"cr": x})
	mirror(a, x)
	return x
}
func attempt(cc context.Context, c *sdk.Client, old sdk.Item, refs ...string) (*sdk.Item, error) {
	start := time.Now()
	out, e := c.AppendEvidence(cc, old.ID, old.Revision, refs)
	elapsed := time.Since(start)
	emit("append", row{"client": who(c), "start": start.UnixNano(), "id": old.ID, "revision": old.Revision, "refs": refs, "reply": out, "error": errstr(e), "us": elapsed.Microseconds()})
	return out, e
}
func add(c *sdk.Client, old sdk.Item, refs ...string) {
	attempt(ctx, c, old, refs...)
	snapshot(old.ID)
}
func valid(it sdk.Item) bool {
	return it.Content == fixture.Claims["c1"].Content && it.Status == "active" && it.Subject == "aster-quay" && it.Revision != ""
}
func write(id, key string, refs []string) sdk.Write {
	x := fixture.Claims[key]
	return sdk.Write{ID: id, Title: x.Title, Content: x.Content, Kind: "stable_fact", Confidence: "high", Scope: "public", Subject: "aster-quay", EvidenceRefs: refs}
}
func legacy(w sdk.Write, wait bool) {
	start := time.Now()
	reply, e := b.Upsert(ctx, w)
	emit("upsert", row{"client": "B", "start": start.UnixNano(), "request": w, "reply": reply, "error": errstr(e)})
	check(e)
	if wait {
		until(cell(w.ID), func(x *m.MemoryCell) bool {
			return slices.Equal(x.Spec.EvidenceRefs, w.EvidenceRefs) && x.Spec.Content == w.Content
		})
		snapshot(w.ID)
	}
}
func basic() {
	id := "c1"
	seed(id)
	snapshot(id)
	old := fetch(a, id)
	switch scenario {
	case "S02":
		other := fetch(b, id)
		add(a, old, "e2")
		add(b, other, "e3")
		if fresh := fetch(b, id); valid(fresh) {
			add(b, fresh, "e3")
		}
	case "S04":
		legacy(write(id, "corrected", []string{"ec"}), true)
		add(a, old, "e3")
		fresh := fetch(a, id)
		emit("reconsider", row{"applicable": valid(fresh)})
	case "S05", "S06":
		for _, method := range []string{"supersede", "refute", "expire"} {
			if (method == "supersede") != (scenario == "S05") {
				continue
			}
			if method == "expire" {
				id = "exp"
				seed(id)
				snapshot(id)
				old = fetch(a, id)
			}
			var res any
			var e error
			start := time.Now()
			switch method {
			case "supersede":
				res, e = b.Supersede(ctx, id, write("next", "corrected", []string{"ec"}))
			case "refute":
				res, e = b.Refute(ctx, id, "calibration correction", []string{"ec"})
			case "expire":
				e = b.Expire(ctx, id)
			}
			emit(method, row{"client": "B", "start": start.UnixNano(), "id": id, "reply": res, "error": errstr(e)})
			check(e)
			until(cell(id), func(x *m.MemoryCell) bool { return x.Spec.Status != "active" })
			snapshot(id)
			if method == "supersede" {
				for i := 0; i < 250; i++ {
					if k.Get(ctx, client.ObjectKeyFromObject(cell("next")), &m.MemoryCell{}) == nil {
						break
					}
					time.Sleep(20 * time.Millisecond)
				}
				snapshot("next")
			}
			add(a, old, "e3")
			add(a, fetch(a, id), "e3")
		}
	case "S07":
		for _, refs := range [][]string{{}, {""}, {" "}, {"e1"}, {"e2", "e2"}, {"e2"}} {
			add(a, fetch(a, id), refs...)
		}
		add(a, old, "e2")
		add(a, fetch(a, id), "e1", "e2", "e3", "e3")
	case "S08":
		check(k.Delete(ctx, cell(id)))
		emit("delete", row{"id": id})
		seed(id)
		snapshot(id)
		add(a, old, "e2")
		for _, v := range []string{"missing", "c1a"} {
			fetch(a, v)
			attempt(ctx, a, sdk.Item{ID: v, Revision: old.Revision}, "e2")
			l := &m.MemoryCellList{}
			check(k.List(ctx, l, client.InNamespace("xray")))
			var ids []string
			for _, z := range l.Items {
				ids = append(ids, z.Spec.ID)
			}
			emit("inventory", row{"ids": ids})
			snapshot(id)
		}
	case "S09":
		add(a, old, "e2")
		for _, v := range []string{"private", "human", "observed", "verified", "managed", "other"} {
			x := cell(v)
			x.Spec.Content = "restricted " + v
			switch v {
			case "private":
				x.Spec.Scope = "private"
				x.Spec.Tags = []string{"user:fictional"}
				x.Spec.Subject = ""
			case "managed":
				x.Spec.Kind = "episodic"
			case "other":
				x.Namespace = "default"
			default:
				x.Spec.Origin = v
			}
			check(k.Create(ctx, x))
			if v != "other" && v != "private" && v != "managed" {
				ready(x)
			}
			emit("before", row{"cr": read(x)})
			fetch(a, v)
			attempt(ctx, a, sdk.Item{ID: v, Revision: old.Revision}, "e3")
			emit("after", row{"cr": read(x)})
		}
	case "S10":
		attempt(ctx, a, old, "e2")
		stop(services[0])
		a = connect(serve())
		snapshot(id)
		fetch(a, id)
		add(a, old, "e3")
	case "S13":
		arrived = make(chan struct{})
		release = make(chan struct{})
		fault.Store("hold")
		legacy(write(id, "c1", []string{"e1", "e3"}), false)
		select {
		case <-arrived:
		case <-time.After(8 * time.Second):
			panic("hold")
		}
		emit("held", row{"cr": read(cell(id))})
		attempt(ctx, a, old, "e2")
		emit("committed", row{"cr": read(cell(id))})
		close(release)
		time.Sleep(150 * time.Millisecond)
		snapshot(id)
		legacy(write(id, "c1", []string{"e1", "e3", "late"}), true)
		add(a, fetch(a, id), "e2")
		r, e := b.Refute(ctx, id, "correction", []string{"ec"})
		emit("refute", row{"reply": r, "error": errstr(e)})
		check(e)
		until(cell(id), func(x *m.MemoryCell) bool { return x.Spec.Status != "active" })
		snapshot(id)
	case "S14":
		for _, v := range []string{"offline", "reject", "cancel", "timeout", "lost"} {
			fresh := fetch(a, id)
			emit("inject", row{"mode": v})
			cc, cancel := context.WithTimeout(ctx, 100*time.Millisecond)
			if v == "cancel" {
				cancel()
			} else {
				fault.Store(v)
			}
			if v != "timeout" && v != "cancel" {
				cc = ctx
			}
			attempt(cc, a, fresh, v)
			cancel()
			time.Sleep(400 * time.Millisecond)
			fault.Store("")
			snapshot(id)
			fetch(b, id)
		}
	case "S16":
		add(a, old, "e2", "e2", "missing", "ew")
		legacy(write(id, "corrected", []string{"ec"}), true)
		add(a, fetch(a, id), "e1")
	}
}
func competition(addr, second string, n int, retry bool, round int) {
	id := fmt.Sprintf("race%d-%d-%t", round, n, retry)
	if scenario == "S11" {
		id = "pair"
	}
	x := seed(id)
	mirror(a, x)
	if second != "" {
		mirror(b, x)
	}
	cs := make([]*sdk.Client, n)
	seen := make([]sdk.Item, n)
	errs := make([]error, n)
	for i := range cs {
		if second != "" {
			cs[i] = []*sdk.Client{a, b}[i]
		} else {
			cs[i] = clients[i]

		}
	}
	var group sync.WaitGroup
	wave := func(fn func(int)) {
		gate := make(chan struct{})
		var ready sync.WaitGroup
		ready.Add(n)
		group.Add(n)
		for i := 0; i < n; i++ {
			go func() { defer group.Done(); ready.Done(); <-gate; fn(i) }()
		}
		ready.Wait()
		close(gate)
		group.Wait()
	}
	get := func(i int) {
		st := time.Now()
		items, e := cs[i].FetchPersisted(ctx, []string{id})
		emit("observe", row{"id": id, "client": i, "items": items, "error": errstr(e), "start": st.UnixNano()})
		check(e)
		seen[i] = items[0]
		if !valid(seen[i]) {
			panic("claim")
		}
	}
	wave(get)
	emit("barrier", row{"id": id, "writers": n, "retry": retry, "round": round, "cr": read(x)})
	put := func(i, try int) {
		ref := "w" + strconv.Itoa(i)
		st := time.Now()
		out, e := cs[i].AppendEvidence(ctx, id, seen[i].Revision, []string{ref})
		errs[i] = e
		emit("race", row{"id": id, "client": i, "try": try, "revision": seen[i].Revision, "ref": ref, "start": st.UnixNano(), "us": time.Since(st).Microseconds(), "error": errstr(e), "reply": out})
	}
	wave(func(i int) { put(i, 0) })
	if retry {
		for i := range cs {
			for t := 1; t <= 3 && sdk.IsRevisionConflict(errs[i]); t++ {
				get(i)
				put(i, t)
			}
		}
	}
	y := snapshot(id)
	if second != "" {
		mirror(b, y)
	}
}
func indexing() {
	x := cell("c1")
	for j := 0; j < 5; j++ {
		arrived = make(chan struct{})
		release = make(chan struct{})
		fault.Store("hold")
		if j == 0 {
			check(k.Create(ctx, x))
		} else {
			x = read(x)
			x.Spec.Embedding = ""
			x.Annotations = nil
			check(k.Update(ctx, x))
		}
		select {
		case <-arrived:
		case <-time.After(8 * time.Second):
			panic("index write")
		}
		before := read(x)
		emit("before", row{"cr": before})
		old := fetch(a, "c1")
		if j == 4 {
			attempt(ctx, a, old, "parallel")
		}
		close(release)
		y := until(x, func(y *m.MemoryCell) bool { return y.Spec.Embedding != "" && y.Status.Indexed })
		emit("indexed", row{"cr": y})
		if j < 4 {
			ref := fmt.Sprintf("index%d", j)
			attempt(ctx, a, old, ref)
			if fresh := fetch(b, "c1"); valid(fresh) {
				add(b, fresh, ref)
			}
		} else {
			snapshot("c1")
		}
	}
}
func performance(size int, mode string, count int) {
	id := "bench"
	x := cell(id)
	for i := 1; i < size; i++ {
		x.Spec.EvidenceRefs = append(x.Spec.EvidenceRefs, fmt.Sprint("p", i))
	}
	base := slices.Clone(x.Spec.EvidenceRefs)
	check(k.Create(ctx, x))
	x = ready(x)
	mirror(a, x)
	stale := fetch(a, id)
	x = read(x)
	x.Annotations = map[string]string{"epoch": "1"}
	check(k.Update(ctx, x))
	for j := -5; j < count; j++ {
		if j > -5 {
			for tries := 0; ; tries++ {
				x = read(x)
				x.Spec.EvidenceRefs = base
				err := k.Update(ctx, x)
				if apierrors.IsConflict(err) && tries < 5 {
					emit("reset409", row{"index": j})
					continue
				}
				check(err)
				break
			}
		}
		before := read(x)
		mirror(a, before)
		ref := fmt.Sprint("extra", j)
		want := append(slices.Clone(base), ref)
		emit("sample", row{"cr": before, "index": j, "mode": mode, "size": size, "ref": ref})
		workflow := time.Now()
		st := workflow
		var result any
		var e error
		var seen sdk.Item
		var rejected int64
		var why string
		switch mode {
		case "legacy":
			items, err := a.Fetch(ctx, []string{id})
			check(err)
			if len(items) != 1 || items[0].Content != fixture.Claims["c1"].Content || !slices.Equal(items[0].EvidenceRefs, base) {
				panic("benchmark snapshot")
			}
			emit("ordinary", row{"client": "A", "items": items, "start": workflow.UnixNano()})
			w := write(id, "c1", append(items[0].EvidenceRefs, ref))
			st = time.Now()
			result, e = a.Upsert(ctx, w)
		case "guard":
			seen = fetch(a, id)
			st = time.Now()
			result, e = a.AppendEvidence(ctx, id, seen.Revision, []string{ref})
		case "retry":
			_, err := a.AppendEvidence(ctx, id, stale.Revision, []string{ref})
			rejected = time.Since(st).Microseconds()
			why = errstr(err)
			seen = fetch(a, id)
			if !valid(seen) || !sdk.IsRevisionConflict(err) {
				panic("retry precondition")
			}
			result, e = a.AppendEvidence(ctx, id, seen.Revision, []string{ref})
		}
		ack := time.Since(st).Microseconds()
		check(e)
		y := until(x, func(y *m.MemoryCell) bool { return slices.Equal(y.Spec.EvidenceRefs, want) })
		durable := time.Since(st).Microseconds()
		mirror(a, y)
		emit("measurement", row{"workflow": workflow.UnixNano(), "workflow_us": time.Since(workflow).Microseconds(), "index": j, "client": "A", "start": st.UnixNano(), "revision": seen.Revision, "stale": stale.Revision, "conflict": why, "reject_us": rejected, "reply": result, "error": errstr(e), "ack_us": ack, "readback_us": durable, "total_us": time.Since(st).Microseconds(), "cr": y})
	}
}
func main() {
	http.DefaultTransport.(*http.Transport).MaxIdleConnsPerHost = 128
	http.DefaultTransport.(*http.Transport).MaxIdleConns = 512
	scenario = os.Args[1]
	run = os.Args[2]
	f, e := os.OpenFile("trace.gz", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	check(e)
	defer f.Close()
	g, _ := gzip.NewWriterLevel(f, 1)
	defer func() { lock.Lock(); defer lock.Unlock(); enc = nil; check(g.Close()) }()
	enc = json.NewEncoder(g)
	data, e := os.ReadFile("fixture.json")
	check(e)
	check(json.Unmarshal(data, &fixture))
	cfg, e := clientcmd.BuildConfigFromFlags("", ".devenv/kubeconfig")
	check(e)
	cfg.QPS = -1
	sc := runtime.NewScheme()
	check(m.AddToScheme(sc))
	k, e = client.New(cfg, client.Options{Scheme: sc})
	check(e)
	relay(cfg)
	defer func() {
		for _, cmd := range services {
			stop(cmd)
		}
	}()
	if scenario == "S12" {
		stub := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			time.Sleep(200 * time.Millisecond)
			w.Header().Set("Content-Type", "application/json")
			fmt.Fprint(w, `{"data":[{"embedding":[1,0,0],"index":0}]}`)
		}))
		endpoint = stub.URL + "/v1/embeddings"
	}
	addr := serve()
	other := ""
	if scenario == "S11" {
		other = serve()
	}
	a = connect(addr)
	if other == "" {
		b = connect(addr)
	} else {
		b = connect(other)
	}
	if supplement != nil {
		supplement(addr)
		emit("done", row{})
		return
	}
	if scenario != "S17" && scenario != "S03" && scenario != "S12" {
		for _, id := range []string{"e1", "e2", "e3", "ew", "ec"} {
			x := cell(id)
			x.Spec.EvidenceRefs = nil
			check(k.Create(ctx, x))
		}
	}
	switch scenario {
	case "S03":
		for i := range clients {
			clients[i] = connect(addr)
			defer clients[i].Close()
		}
		for r := 0; r < 10; r++ {
			for _, n := range []int{2, 5, 10, 25, 50} {
				for _, retry := range []bool{false, true} {
					competition(addr, "", n, retry, r)
				}
			}
		}
	case "S11":
		competition(addr, other, 2, true, 0)
	case "S12":
		indexing()
	case "S17":
		size, _ := strconv.Atoi(os.Args[3])
		count, _ := strconv.Atoi(os.Args[5])
		performance(size, os.Args[4], count)
	default:
		basic()
	}
	emit("done", row{})
}
