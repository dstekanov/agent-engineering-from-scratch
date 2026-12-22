package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"reflect"
	"slices"
	"strings"
	"time"

	xray "github.com/triageagent-dev/x-ray/v2/pkg/xray"
)

type record map[string]any

type fixture struct {
	Subjects map[string]string
	Claims   map[string]struct{ Title, Content string }
	Sources  map[string]struct{ Title, Content string }
}

type traceTransport struct {
	log          *json.Encoder
	client, step string
	last         time.Time
}

func (t *traceTransport) RoundTrip(req *http.Request) (*http.Response, error) {
	if req.Method != http.MethodPost {
		return http.DefaultTransport.RoundTrip(req)
	}
	time.Sleep(time.Until(t.last.Add(205 * time.Millisecond)))
	t.last = time.Now()
	request, err := io.ReadAll(req.Body)
	must(err)
	must(req.Body.Close())
	req.Body = io.NopCloser(bytes.NewReader(request))
	row := record{"type": "mcp", "client": t.client, "step": t.step, "at": t.last.UTC(), "request_body": string(request)}
	res, err := http.DefaultTransport.RoundTrip(req)
	if err == nil {
		body, readErr := io.ReadAll(res.Body)
		closeErr := res.Body.Close()
		res.Body = io.NopCloser(bytes.NewReader(body))
		err = errors.Join(readErr, closeErr)
		row["status"] = res.StatusCode
		row["response_content_type"] = res.Header.Get("Content-Type")
		row["response_body"] = string(body)
	}
	if err != nil {
		row["transport_error"] = err.Error()
	}
	must(t.log.Encode(row))
	return res, err
}

type experiment struct {
	ctx        context.Context
	log        *json.Encoder
	wire       *traceTransport
	fixture    fixture
	kubeconfig string
}

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func (e *experiment) connect(url, client string) *xray.Client {
	e.wire.client, e.wire.step = client, "connect"
	c, err := xray.Connect(e.ctx, url, xray.WithToken(os.Getenv("OSS002_MCP_TOKEN")),
		xray.WithHTTPClient(&http.Client{Transport: e.wire, Timeout: 10 * time.Second}),
		xray.WithClientInfo("oss002-"+client, xray.Version))
	must(err)
	return c
}

func (e *experiment) cell(id, claim string, refs ...string) xray.Write {
	c := e.fixture.Claims[claim]
	return xray.Write{ID: id, Kind: xray.KindStableFact, Scope: xray.ScopePublic,
		Subject: e.fixture.Subjects["main"], Title: c.Title, Content: c.Content,
		Confidence: "high", EvidenceRefs: refs}
}

func fromSnapshot(item xray.Item, refs ...string) xray.Write {
	return xray.Write{ID: item.ID, Kind: item.Kind, Scope: item.Scope, Subject: item.Subject,
		Title: item.Title, Content: item.Content, Confidence: item.Confidence,
		EventDate: item.EventDate, Tags: item.Tags, EvidenceRefs: refs}
}

func (e *experiment) write(c *xray.Client, actor, step string, w xray.Write, allowDenial bool) *xray.WriteResult {
	e.wire.client, e.wire.step = actor, step
	r, err := c.Upsert(e.ctx, w)
	var toolErr *xray.ToolError
	if allowDenial && errors.As(err, &toolErr) {
		return nil
	}
	must(err)
	return r
}

func (e *experiment) fetch(c *xray.Client, actor, step, subject string, ids ...string) []xray.Item {
	e.wire.client, e.wire.step = actor, step
	items, err := c.Fetch(e.ctx, ids, xray.WithSubject(subject))
	must(err)
	return items
}

func (e *experiment) one(c *xray.Client, actor, step, id string) xray.Item {
	items := e.fetch(c, actor, step, "", id)
	if len(items) != 1 {
		panic("expected one item at " + step)
	}
	return items[0]
}

func (e *experiment) sup(c *xray.Client, id string, w xray.Write) {
	e.wire.client, e.wire.step = "B", "supersede"
	_, err := c.Supersede(e.ctx, id, w)
	must(err)
}

func (e *experiment) refute(c *xray.Client, id string) {
	e.wire.client, e.wire.step = "B", "refute"
	_, err := c.Refute(e.ctx, id, e.fixture.Sources["ec"].Content, []string{"ec"})
	must(err)
}

type clusterCell struct {
	ID           string   `json:"id"`
	Content      string   `json:"content"`
	Status       string   `json:"status"`
	EvidenceRefs []string `json:"evidenceRefs"`
	Supersedes   []string `json:"supersedes"`
}

func (e *experiment) kube(input []byte, args ...string) ([]byte, error) {
	options := []string{"--kubeconfig", e.kubeconfig, "-n", "xray", "--request-timeout=5s"}
	cmd := exec.CommandContext(e.ctx, "kubectl", append(options, args...)...)
	cmd.Stdin = bytes.NewReader(input)
	return cmd.CombinedOutput()
}

func (e *experiment) persisted(step string, items []xray.Item) {
	deadline := time.Now().Add(6 * time.Second)
	for {
		body, err := e.kube(nil, "get", "memorycells.xray.triageagent.dev", "-o", "json")
		must(err)
		var list struct {
			Items []struct{ Spec clusterCell }
		}
		must(json.Unmarshal(body, &list))
		matches := len(items) > 0
		for _, item := range items {
			expected := clusterCell{item.ID, item.Content, item.Status, item.EvidenceRefs, item.Supersedes}
			matches = matches && slices.ContainsFunc(list.Items, func(cell struct{ Spec clusterCell }) bool {
				return reflect.DeepEqual(cell.Spec, expected)
			})
		}
		if matches || time.Now().After(deadline) {
			must(e.log.Encode(record{"type": "kubernetes", "step": step, "at": time.Now().UTC(),
				"matched": matches, "response": json.RawMessage(body)}))
			if !matches {
				panic("persistence barrier timed out at " + step)
			}
			return
		}
		time.Sleep(50 * time.Millisecond)
	}
}

func (e *experiment) seedSource(c *xray.Client, id string) {
	s := e.fixture.Sources[id]
	subject := e.fixture.Subjects["main"]
	if id == "eo" {
		subject = e.fixture.Subjects["other"]
	}
	e.write(c, "A", "seed-"+id, xray.Write{ID: id, Kind: xray.KindNote, Scope: xray.ScopePublic,
		Subject: subject, Title: s.Title, Content: s.Content}, false)
}

func (e *experiment) run(a, b *xray.Client, arm, phase string) {
	caseID := strings.Split(arm, "-")[0]
	subject := e.fixture.Subjects["main"]
	switch caseID {
	case "E01":
		if phase != "main" {
			panic("unexpected phase")
		}
		e.seedSource(a, "e1")
		e.seedSource(a, "e2")
		e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
		e.fetch(a, "A", "before", subject, "c1", "c2")
		claim := "c1"
		if strings.Contains(arm, "paraphrase") {
			claim = "c2"
		}
		e.write(a, "A", "confirmation", e.cell("c2", claim, "e2"), false)
		e.fetch(a, "A", "after", subject, "c1", "c2", "e1", "e2")
	case "E02":
		e.seedSource(a, "e1")
		e.seedSource(a, "e2")
		e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
		e.one(a, "A", "before", "c1")
		e.write(a, "A", "omit", e.cell("c1", "c1"), false)
		e.one(a, "A", "after_omit", "c1")
		e.write(a, "A", "replace", e.cell("c1", "c1", "e2"), false)
		e.one(a, "A", "after_replace", "c1")
		e.write(a, "A", "union", e.cell("c1", "c1", "e1", "e2"), false)
		e.persisted("after_union", []xray.Item{e.one(a, "A", "after_union", "c1")})
		e.write(a, "A", "repeat", e.cell("c1", "c1", "e1", "e2"), false)
		e.persisted("after_repeat", []xray.Item{e.one(a, "A", "after_repeat", "c1")})
	case "E03":
		e.seedSource(a, "e1")
		e.seedSource(a, "e2")
		e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
		e.write(a, "A", "confirmation", e.cell("c2", "c1", "e2"), false)
		e.persisted("before", e.fetch(a, "A", "before", subject, "c1", "c2", "e1", "e2"))
		e.wire.client, e.wire.step = "A", "report"
		_, err := a.Consolidate(e.ctx, false, xray.WithSubject(subject))
		must(err)
		e.persisted("after_report", e.fetch(a, "A", "after_report", subject, "c1", "c2", "e1", "e2"))
		e.wire.step = "apply"
		_, err = a.Consolidate(e.ctx, true, xray.WithSubject(subject))
		must(err)
		e.persisted("after", e.fetch(a, "A", "after", subject, "c1", "c2", "e1", "e2"))
	case "E04", "E05":
		e.seedSource(a, "e1")
		newClaim, source := "wet", "ew"
		if caseID == "E05" {
			newClaim, source = "corrected", "ec"
		}
		e.seedSource(a, source)
		e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
		e.persisted("before", []xray.Item{e.one(a, "A", "before", "c1")})
		if arm == "E05-supersede" {
			e.sup(a, "c1", e.cell(newClaim, newClaim, source))
		} else {
			e.write(a, "A", "new_claim", e.cell(newClaim, newClaim, source), false)
		}
		e.persisted("after", e.fetch(a, "A", "after", subject, "c1", newClaim, "e1", source))
	case "E06":
		for _, id := range []string{"e1", "e2", "ec"} {
			e.seedSource(a, id)
		}
		e.write(a, "A", "seed-derived", e.cell("derived", "derived", "e1", "e2"), false)
		e.write(a, "A", "seed-transitive", e.cell("transitive", "transitive", "derived"), false)
		e.write(a, "A", "seed-independent", e.cell("independent", "independent", "e2"), false)
		ids := []string{"e1", "e2", "ec", "derived", "transitive", "independent"}
		e.persisted("before", e.fetch(a, "A", "before", subject, ids...))
		e.refute(a, "e1")
		e.persisted("after", e.fetch(a, "A", "after", subject, ids...))
	case "E07":
		e.wire.step = "tool_schema"
		_, err := a.Tools(e.ctx)
		must(err)
		for _, id := range []string{"e1", "e2", "e3"} {
			e.seedSource(a, id)
		}
		e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
		e.persisted("original", []xray.Item{e.one(a, "A", "read_a", "c1")})
		snapshotA := e.one(a, "A", "snapshot_a", "c1")
		snapshotB := e.one(b, "B", "snapshot_b", "c1")
		e.write(a, "A", "write_a", fromSnapshot(snapshotA, append(snapshotA.EvidenceRefs, "e2")...), false)
		e.persisted("after_a", []xray.Item{e.one(a, "A", "after_a", "c1")})
		e.write(b, "B", "write_b", fromSnapshot(snapshotB, append(snapshotB.EvidenceRefs, "e3")...), true)
		final := e.one(a, "A", "after_b", "c1")
		e.persisted("after_b", []xray.Item{final})
		refs := append([]string(nil), final.EvidenceRefs...)
		if !slices.Contains(refs, "e2") {
			refs = append(refs, "e2")
		}
		e.write(a, "A", "serialized_union", fromSnapshot(final, refs...), false)
		e.persisted("after_serialized_union", []xray.Item{e.one(a, "A", "after_serialized_union", "c1")})
	case "E08":
		for _, id := range []string{"e1", "e2", "ec"} {
			e.seedSource(a, id)
		}
		e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
		stale := e.one(a, "A", "snapshot_a", "c1")
		e.persisted("original", []xray.Item{stale})
		switch arm {
		case "E08-correct":
			e.write(b, "B", "correction", e.cell("c1", "corrected", "ec"), false)
		case "E08-supersede":
			e.sup(b, "c1", e.cell("corrected", "corrected", "ec"))
		case "E08-refute":
			e.refute(b, "c1")
		}
		e.persisted("after_b", e.fetch(b, "B", "after_b", subject, "c1", "corrected"))
		e.write(a, "A", "stale_write", fromSnapshot(stale, append(stale.EvidenceRefs, "e2")...), true)
		e.persisted("after_a", e.fetch(b, "B", "after_a", subject, "c1", "corrected"))
		e.wire.step = "active_list"
		_, err := b.List(e.ctx, xray.WithSubject(subject))
		must(err)
	case "E09":
		e.controls(a)
	case "E10":
		e.restartCase(a, phase)
	default:
		panic("unknown arm " + arm)
	}
}

func (e *experiment) controls(a *xray.Client) {
	for _, id := range []string{"e1", "e2", "eo"} {
		e.seedSource(a, id)
	}
	e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
	e.write(a, "A", "add", e.cell("c1", "c1", "e1", "e2"), false)
	e.persisted("after_add", []xray.Item{e.one(a, "A", "after_add", "c1")})
	e.write(a, "A", "retry", e.cell("c1", "c1", "e1", "e2"), false)
	e.persisted("after_retry", []xray.Item{e.one(a, "A", "after_retry", "c1")})
	e.write(a, "A", "duplicate_refs", e.cell("c1", "c1", "e1", "e2", "e2"), false)
	e.one(a, "A", "after_duplicates", "c1")
	e.write(a, "A", "unresolvable_ref", e.cell("c1", "c1", "e1", "unresolved-event"), false)
	e.fetch(a, "A", "after_unresolvable", "", "c1", "unresolved-event")
	e.fetch(a, "A", "before_missing", "", "missing")
	e.write(a, "A", "missing_target", e.cell("missing", "wet", "e1"), true)
	e.fetch(a, "A", "after_missing", "", "missing")
	other := e.cell("other", "other", "eo")
	other.Subject = e.fixture.Subjects["other"]
	e.write(a, "A", "other_subject", other, false)
	e.fetch(a, "A", "after_other", "", "c1", "other")
	e.wire.step = "expire"
	must(a.Expire(e.ctx, "other"))
	e.persisted("after_expire", []xray.Item{e.one(a, "A", "after_expire", "other")})
	other.EvidenceRefs = []string{"eo", "e2"}
	e.write(a, "A", "retired_target", other, true)
	e.one(a, "A", "after_retired_target", "other")
	own := e.cell("private", "private", "e1")
	own.Kind, own.Scope, own.Subject = xray.KindNote, xray.ScopePrivate, e.fixture.Subjects["owner"]
	e.write(a, "A", "seed_private", own, false)
	e.fetch(a, "A", "owner_before", own.Subject, own.ID)
	wrong := own
	wrong.Subject = e.fixture.Subjects["other_owner"]
	wrong.EvidenceRefs = []string{"e1", "e2"}
	e.fetch(a, "A", "wrong_owner_fetch", wrong.Subject, own.ID)
	e.write(a, "A", "foreign_owner", wrong, true)
	e.fetch(a, "A", "owner_after", own.Subject, own.ID)
	now := time.Now().UTC().Truncate(time.Second).Format(time.RFC3339)
	human := e.cell("human", "human", "e1")
	seed := record{"apiVersion": "xray.triageagent.dev/v1", "kind": "MemoryCell",
		"metadata": record{"name": "human-origin-fixture", "namespace": "xray"},
		"spec": record{"id": human.ID, "kind": human.Kind, "scope": human.Scope, "subject": human.Subject,
			"title": human.Title, "content": human.Content, "confidence": human.Confidence,
			"evidenceRefs": human.EvidenceRefs, "status": "active", "origin": "human",
			"createdAt": now, "updatedAt": now}}
	input, err := json.Marshal(seed)
	must(err)
	res, err := e.kube(input, "create", "-f", "-", "-o", "json")
	must(err)
	must(e.log.Encode(record{"type": "kubernetes_seed", "step": "seed_human", "request": seed, "response": json.RawMessage(res)}))
	time.Sleep(600 * time.Millisecond)
	e.one(a, "A", "human_before", human.ID)
	human.EvidenceRefs = []string{"e1", "e2"}
	e.write(a, "A", "derived_to_human", human, true)
	e.one(a, "A", "human_after", human.ID)
}

func (e *experiment) restartCase(a *xray.Client, phase string) {
	ids := []string{"c1", "retired", "corrected", "e1", "e2", "e3", "ec"}
	if phase == "post-restart" {
		e.persisted("post_restart", e.fetch(a, "A", "post_restart", "", ids...))
		return
	}
	for _, id := range ids[3:] {
		e.seedSource(a, id)
	}
	e.write(a, "A", "seed_retired", e.cell("retired", "c1", "e1"), false)
	e.write(a, "A", "original", e.cell("c1", "c1", "e1"), false)
	e.persisted("before_versions", e.fetch(a, "A", "before_versions", "", "c1", "retired", "e1", "e2", "e3", "ec"))
	e.sup(a, "retired", e.cell("corrected", "corrected", "ec"))
	e.persisted("after_supersede", e.fetch(a, "A", "after_supersede", "", "retired", "corrected"))
	// Start just after a second boundary. Pace Native requests using the same
	// limiter-friendly interval as other cases, with a durable barrier in between.
	time.Sleep(time.Until(time.Now().Truncate(time.Second).Add(time.Second + 20*time.Millisecond)))
	e.write(a, "A", "version_1", e.cell("c1", "c1", "e1", "e2"), false)
	e.persisted("version_1", []xray.Item{e.one(a, "A", "read_version_1", "c1")})
	e.write(a, "A", "version_2", e.cell("c1", "c1", "e1", "e2", "e3"), false)
	e.persisted("version_2", []xray.Item{e.one(a, "A", "read_version_2", "c1")})
	e.persisted("pre_restart", e.fetch(a, "A", "pre_restart", "", ids...))
}

func main() {
	arm := flag.String("arm", "", "frozen arm name")
	phase := flag.String("phase", "main", "main or post-restart")
	url := flag.String("url", "", "Native MCP URL")
	out := flag.String("out", "", "new trace output path")
	kubeconfig := flag.String("kubeconfig", "", "disposable envtest kubeconfig")
	data := flag.String("fixture", "../datasets/fixture.json", "frozen fixture")
	flag.Parse()
	f, err := os.OpenFile(*out, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0644)
	must(err)
	defer f.Close()
	log := json.NewEncoder(f)
	defer func() {
		if v := recover(); v != nil {
			_ = log.Encode(record{"type": "failure", "error": fmt.Sprint(v)})
			panic(v)
		}
	}()
	ctx, cancel := context.WithTimeout(context.Background(), 75*time.Second)
	defer cancel()
	e := experiment{ctx: ctx, log: log, wire: &traceTransport{log: log}, kubeconfig: *kubeconfig}
	raw, err := os.ReadFile(*data)
	must(err)
	must(json.Unmarshal(raw, &e.fixture))
	a := e.connect(*url, "A")
	defer a.Close()
	b := a
	if strings.HasPrefix(*arm, "E07") || strings.HasPrefix(*arm, "E08") {
		b = e.connect(*url, "B")
		defer b.Close()
	}
	e.run(a, b, *arm, *phase)
	must(log.Encode(record{"type": "complete", "arm": *arm, "phase": *phase, "at": time.Now().UTC()}))
}
