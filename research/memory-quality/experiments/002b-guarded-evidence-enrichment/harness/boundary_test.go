// Run as a test-only overlay in internal/xray at the candidate pin.
package xray

import (
	"context"
	"encoding/json"
	"net/http/httptest"
	"os"
	"sync"
	"testing"
	"time"

	"github.com/rs/zerolog"
	"github.com/stretchr/testify/require"
	m "github.com/triageagent-dev/x-ray/v2/api/v1"
	sdk "github.com/triageagent-dev/x-ray/v2/pkg/xray"
	meta "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/envtest"
)

// Delay the legacy goroutine at the entrance to Get. The underlying client
// reads real etcd-backed state. A second barrier delays the expiry case.
type gatedClient struct {
	client.Client
	once                       sync.Once
	entered, resume, persisted chan struct{}
}

func (g *gatedClient) Get(ctx context.Context, key client.ObjectKey, obj client.Object, opts ...client.GetOption) error {
	if key.Name == cellResourceName("c1") {
		g.once.Do(func() {
			close(g.entered)
			select {
			case <-g.resume:
			case <-time.After(10 * time.Second):
			}
		})
	}
	return g.Client.Get(ctx, key, obj, opts...)
}
func (g *gatedClient) Update(ctx context.Context, obj client.Object, opts ...client.UpdateOption) error {
	if obj.GetName() == cellResourceName("deadline") {
		time.Sleep(time.Until(obj.(*m.MemoryCell).Spec.StaleAfter.Time.Add(100 * time.Millisecond)))
	}
	e := g.Client.Update(ctx, obj, opts...)
	if obj.GetName() == cellResourceName("c1") && e == nil && len(obj.(*m.MemoryCell).Spec.EvidenceRefs) == 2 && obj.(*m.MemoryCell).Spec.EvidenceRefs[1] == "e3" {
		close(g.persisted)
	}
	return e
}
func Test002BBoundary(t *testing.T) {
	ctx := context.Background()
	env := &envtest.Environment{CRDDirectoryPaths: []string{"../../config/crd"}, ErrorIfCRDPathMissing: true}
	env.ControlPlane.GetAPIServer().Configure().Set("advertise-address", "127.0.0.1")
	cfg, e := env.Start()
	require.NoError(t, e)
	defer env.Stop()
	scheme := runtime.NewScheme()
	require.NoError(t, m.AddToScheme(scheme))
	c, e := client.New(cfg, client.Options{Scheme: scheme})
	require.NoError(t, e)
	g := &gatedClient{c, sync.Once{}, make(chan struct{}), make(chan struct{}), make(chan struct{})}
	store := NewMemoryStore()
	syncer := NewCellSyncer(g, store, zerolog.Nop())
	syncer.SetAPIReader(c)
	auth := newMemberAuthorizer(t, true)
	server := httptest.NewServer(NewMCPServer(store, zerolog.Nop(), func() string { return testMCPToken }, auth, syncer, "default", nil, 0, 0, 0))
	defer server.Close()
	connect := func(tok string) *sdk.Client {
		cli, err := sdk.Connect(ctx, server.URL+"/mcp", sdk.WithToken(tok))
		require.NoError(t, err)
		t.Cleanup(func() { cli.Close() })
		return cli
	}
	a, b := connect(testMCPToken), connect(testMCPToken)
	out, e := os.CreateTemp(os.Getenv("TRACE_DIR"), "boundary-*.jsonl")
	require.NoError(t, e)
	defer out.Close()
	log := func(op string, start time.Time, request, response any, err error, x *m.MemoryCell) {
		end := time.Now()
		y := &m.MemoryCell{}
		require.NoError(t, c.Get(ctx, client.ObjectKeyFromObject(x), y))
		y.ManagedFields = nil
		msg := ""
		if err != nil {
			msg = err.Error()
		}
		require.NoError(t, json.NewEncoder(out).Encode(map[string]any{"op": op, "start": start.UnixNano(), "end": end.UnixNano(), "request": request, "reply": response, "error": msg, "cr": y}))
	}
	x := evidenceFixture("c1")
	require.NoError(t, c.Create(ctx, x))
	store.MirrorCell(x)
	private := evidenceFixture("private")
	private.Spec.Scope = "private"
	private.Spec.Subject = "another"
	require.NoError(t, c.Create(ctx, private))
	start := time.Now()
	items, e := a.FetchPersisted(ctx, []string{"c1"})
	log("A.fetch", start, "c1", items, e, x)
	require.NoError(t, e)
	revision := items[0].Revision
	for _, role := range []string{"member", "reader"} {
		scopes := []string{scopeRead}
		if role == "member" {
			scopes = append(scopes, scopeWriteOwn)
		}
		tok, e := auth.signToken(memberSubA, scopes)
		require.NoError(t, e)
		cli := connect(tok)
		ids := []string{"c1", "private"}
		start = time.Now()
		seen, e := cli.FetchPersisted(ctx, ids)
		log(role+".fetch", start, ids, seen, e, x)
		start = time.Now()
		r, e := cli.AppendEvidence(ctx, "c1", revision, []string{"e3"})
		log(role+".append", start, []string{"c1", revision, "e3"}, r, e, x)
	}
	w := sdk.Write{ID: "c1", Title: x.Spec.Title, Content: x.Spec.Content, Kind: "stable_fact", Confidence: "high", Scope: "public", EvidenceRefs: []string{"e1", "e3"}}
	start = time.Now()
	ack, e := b.Upsert(ctx, w)
	log("B.legacy", start, w, ack, e, x)
	require.NoError(t, e)
	select {
	case <-g.entered:
	case <-time.After(5 * time.Second):
		t.Fatal("no pending persist")
	}
	start = time.Now()
	r, e := a.AppendEvidence(ctx, "c1", revision, []string{"e2"})
	log("A.append", start, []string{"c1", revision, "e2"}, r, e, x)
	start = time.Now()
	close(g.resume)
	select {
	case <-g.persisted:
	case <-time.After(5 * time.Second):
		t.Fatal("no persist")
	}
	seen, e := a.FetchPersisted(ctx, []string{"c1"})
	log("A.afterRelease", start, "c1", seen, e, x)
	start = time.Now()
	seen, e = a.Fetch(ctx, []string{"c1"})
	log("A.ordinary", start, "c1", seen, e, x)
	d := evidenceFixture("deadline")
	deadline := meta.NewTime(time.Now().Add(2 * time.Second))
	d.Spec.StaleAfter = &deadline
	require.NoError(t, c.Create(ctx, d))
	start = time.Now()
	seen, e = a.FetchPersisted(ctx, []string{"deadline"})
	log("A.timedFetch", start, "deadline", seen, e, d)
	require.NoError(t, e)
	start = time.Now()
	r, e = a.AppendEvidence(ctx, "deadline", seen[0].Revision, []string{"e2"})
	log("A.timedAppend", start, []string{"deadline", seen[0].Revision, "e2"}, r, e, d)
}
