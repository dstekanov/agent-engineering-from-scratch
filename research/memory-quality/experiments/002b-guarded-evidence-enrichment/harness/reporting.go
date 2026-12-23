package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	m "github.com/triageagent-dev/x-ray/v2/api/v1"
	sdk "github.com/triageagent-dev/x-ray/v2/pkg/xray"
	"io"
	"net/http"
	"os"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"syscall"
	"time"
)

var guarded bool
var puts atomic.Int64

func init() {
	observeAPI = func(r *http.Response) {
		if r.Request.Method != "PUT" || strings.HasSuffix(r.Request.URL.Path, "/status") {
			return
		}
		data, e := io.ReadAll(r.Body)
		check(e)
		r.Body.Close()
		r.Body = io.NopCloser(bytes.NewReader(data))
		event := row{"code": r.StatusCode, "path": r.Request.URL.Path}
		if r.StatusCode == 200 {
			var cr m.MemoryCell
			check(json.Unmarshal(data, &cr))
			cr.ManagedFields = nil
			event["cr"] = cr
		}
		emit("storage", event)
		puts.Add(1)
	}
	supplement = reporting
}

var schedule struct {
	Writers     []int
	Idempotency [][]string
	Rounds      int
	MaxRetries  int `json:"max_retries"`
}

func observe(c *sdk.Client, i int, id string) sdk.Item {
	start := time.Now()
	var items []sdk.Item
	var err error
	if guarded {
		items, err = c.FetchPersisted(ctx, []string{id})
	} else {
		items, err = c.Fetch(ctx, []string{id})
	}
	emit("read", row{"client": i, "id": id, "items": items, "error": errstr(err), "us": time.Since(start).Microseconds(), "start": start.UnixNano()})
	check(err)
	if len(items) != 1 {
		panic("read count")
	}
	return items[0]
}
func submit(c *sdk.Client, i, t int, it sdk.Item, additions ...string) error {
	fields := row{"client": i, "id": it.ID, "try": t, "revision": it.Revision, "add": additions}
	var response any
	var err error
	start := time.Now()
	if guarded {
		response, err = c.AppendEvidence(ctx, it.ID, it.Revision, additions)
	} else {
		refs := slices.Clone(it.EvidenceRefs)
		for _, v := range additions {
			if !slices.Contains(refs, v) {
				refs = append(refs, v)
			}
		}
		w := write(it.ID, "c1", refs)
		w.Content = it.Content
		w.Title = it.Title
		w.Subject = it.Subject
		fields["request"] = w
		response, err = c.Upsert(ctx, w)
	}
	fields["us"] = time.Since(start).Microseconds()
	fields["start"] = start.UnixNano()
	fields["error"] = errstr(err)
	fields["reply"] = response
	emit("send", fields)
	return err
}
func settled(id, step string, expected int64) *m.MemoryCell {
	if !guarded {
		for j := 0; j < 200 && puts.Load() < expected; j++ {
			time.Sleep(5 * time.Millisecond)
		}
		time.Sleep(45 * time.Millisecond)
	}
	cr := read(cell(id))
	emit("point", row{"step": step, "id": id, "cr": cr, "puts": puts.Load(), "expected_puts": expected})
	mirror(a, cr)
	if guarded {
		observe(a, -1, id)
	}
	return cr
}
func present(id string) {
	for j := 0; j < 500; j++ {
		x := &m.MemoryCell{}
		if k.Get(ctx, client.ObjectKeyFromObject(cell(id)), x) == nil && x.Status.Indexed {
			return
		}
		time.Sleep(10 * time.Millisecond)
	}
	panic("creation gate")
}
func createTarget(id, key string) {
	w := write(id, key, []string{"E1"})
	legacy(w, false)
	present(id)
	settled(id, "seed", 0)
}
func parallel(n int, f func(int)) {
	gate := make(chan struct{})
	var ready, done sync.WaitGroup
	ready.Add(n)
	done.Add(n)
	for i := range n {
		go func() { defer done.Done(); ready.Done(); <-gate; f(i) }()
	}
	ready.Wait()
	close(gate)
	done.Wait()
}
func wave(id string, n int, retry bool) {
	emit("begin", row{"id": id, "writers": n, "retry": retry})
	createTarget(id, "c1")
	seen := make([]sdk.Item, n)
	errs := make([]error, n)
	parallel(n, func(i int) { seen[i] = observe(clients[i], i, id) })
	emit("gate", row{"id": id, "cr": read(cell(id))})
	base := puts.Load()
	parallel(n, func(i int) { errs[i] = submit(clients[i], i, 0, seen[i], fmt.Sprint("W", i)) })
	settled(id, "first", base+int64(n))
	if retry {
		for i := range n {
			ref := fmt.Sprint("W", i)
			for t := 1; t <= schedule.MaxRetries; t++ {
				if guarded && !sdk.IsRevisionConflict(errs[i]) {
					break
				}
				fresh := observe(clients[i], i, id)
				if !eligible(fresh, seen[i]) || slices.Contains(fresh.EvidenceRefs, ref) {
					break
				}
				p := puts.Load()
				errs[i] = submit(clients[i], i, t, fresh, ref)
				settled(id, "repair", p+1)
				if errs[i] == nil {
					break
				}
			}
		}
		settled(id, "final", 0)
	}
	emit("end", row{"id": id})
}
func eligible(x, prior sdk.Item) bool {
	ok := x.Content == prior.Content && x.Status == "active" && x.Subject == prior.Subject && x.ID == prior.ID && (!guarded || x.Revision != "")
	emit("evaluate", row{"id": x.ID, "applicable": ok})
	return ok
}
func reporting(addr string) {
	data, e := os.ReadFile("fixture.json")
	check(e)
	check(json.Unmarshal(data, &schedule))
	guarded = os.Args[3] == "C"
	emit("arm", row{"arm": os.Args[3]})
	if scenario == "S03" {
		for i := range slices.Max(schedule.Writers) {
			clients[i] = connect(addr)
			defer clients[i].Close()
		}
		for j := 0; j < schedule.Rounds/2; j++ {
			for _, n := range schedule.Writers {
				for _, retry := range []bool{false, true} {
					wave(fmt.Sprintf("race%d-%d-%t", j, n, retry), n, retry)
				}
			}
		}
		return
	}
	id := "c1"
	key := "c1"
	if scenario == "S04" || scenario == "S05" {
		key = "old"
	}
	createTarget(id, key)
	old := observe(a, 0, id)
	send := func(c *sdk.Client, i, t int, x sdk.Item, step string, refs ...string) error {
		p := puts.Load()
		for _, r := range refs {
			if !slices.Contains(x.EvidenceRefs, r) {
				p++
				break
			}
		}
		err := submit(c, i, t, x, refs...)
		settled(id, step, p)
		return err
	}
	switch scenario {
	case "S01", "S02":
		var other sdk.Item
		if scenario == "S02" {
			other = observe(b, 1, id)
		}
		check(send(a, 0, 0, old, "A", "E2"))
		if scenario == "S01" {
			other = observe(b, 1, id)
		}
		err := send(b, 1, 0, other, "B", "E3")
		if guarded && sdk.IsRevisionConflict(err) {
			fresh := observe(b, 1, id)
			if eligible(fresh, other) {
				send(b, 1, 1, fresh, "retry", "E3")
			}
		}
	case "S04", "S05":
		if scenario == "S04" {
			legacy(write(id, "corrected", []string{"E2"}), true)
		} else {
			res, err := b.Supersede(ctx, id, write("next", "corrected", []string{"E2"}))
			emit("supersede", row{"reply": res, "error": errstr(err)})
			check(err)
			present("next")
			until(cell(id), func(x *m.MemoryCell) bool { return x.Spec.Status == "superseded" })
			settled("next", "replacement", 0)
		}
		settled(id, "changed", 0)
		send(a, 0, 0, old, "stale", "E3")
		if guarded {
			eligible(observe(a, 0, id), old)
		}
		if scenario == "S05" {
			settled("next", "successor", 0)
		}
	case "S06":
		for j, refs := range schedule.Idempotency {
			send(a, 0, 0, observe(a, 0, id), fmt.Sprint(j), refs...)
		}
	case "S08":
		check(send(a, 0, 0, old, "before", "E2"))
		cmd := services[0]
		check(cmd.Process.Signal(syscall.SIGTERM))
		err := cmd.Wait()
		emit("shutdown", row{"exit": cmd.ProcessState.ExitCode(), "error": errstr(err)})
		a = connect(serve())
		settled(id, "restart", 0)
	}
}
