package memstore

import (
	memoryv1 "github.com/triageagent-dev/x-ray/v2/api/v1"
	"testing"
	"time"
)

func TestLinkBoundaryProbe(t *testing.T) {
	s := NewStore()
	upsert(t, s, mk("obs42", "note", "Observation", "Timeout in job"))
	upsert(t, s, mk("rule88", "note", "Pattern", "Nightly maintenance"))
	edge := memoryv1.ThoughtLink{ToID: "rule88", Relation: "correlates_with", Weight: 0.8}
	for i := 0; i < 2; i++ {
		if !s.AddLink("obs42", edge) {
			t.Fatal("rejected")
		}
		a, _ := s.Get("obs42")
		_, f := s.Context("obs42", 1)
		_, r := s.Context("rule88", 1)
		t.Logf("write %d edges=%d forward=%d reverse=%d", i+1, len(a.Links), len(f), len(r))
		if len(f) != 1 || len(r) != 0 || len(a.Links) != 1 {
			t.Fatal("unexpected graph")
		}
	}
	_, ids := s.Refute("rule88", "withdrawn", nil, time.Now())
	t.Logf("refute pattern: cascaded=%v", ids)
	for _, x := range []struct {
		id string
		w  float32
	}{{"absent", 0.5}, {"rule88", 1.2}, {"rule88", 0.8}} {
		n := NewStore()
		upsert(t, n, mk("src", "note", "Example", "Test"))
		upsert(t, n, mk("rule88", "note", "Rule", "Example"))
		if x.w == 0.8 {
			n.Expire("rule88")
		}
		t.Logf("target=%s weight=%v retired=%v accepted=%v", x.id, x.w, x.w == 0.8, n.AddLink("src", memoryv1.ThoughtLink{ToID: x.id, Relation: "explains", Weight: x.w}))
	}
}
