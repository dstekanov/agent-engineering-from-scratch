package memstore

import (
	memoryv1 "github.com/triageagent-dev/x-ray/v2/api/v1"
	"testing"
	"time"
)

// Characterize the current cascade. No change to the desired semantics is assumed.
func TestRelationCascadeProbe(t *testing.T) {
	for _, relation := range []string{"none", "evidence", "triggers", "caused_by", "correlates_with", "precedes", "explains", "contradicts"} {
		s := NewStore()
		upsert(t, s, mk("root", "note", "Old claim", "The report runs hourly"))
		upsert(t, s, mk("log", "note", "Schedule", "Runs at 00 and 30 minutes"))
		c := mk("other", "note", "Independent claim", "The report runs every half hour")
		c.EvidenceRefs = []string{"log"}
		if relation == "evidence" {
			c.EvidenceRefs = append(c.EvidenceRefs, "root")
		}
		upsert(t, s, c)
		if relation != "none" && relation != "evidence" && !s.AddLink("other", memoryv1.ThoughtLink{ToID: "root", Relation: relation, Weight: 1}) {
			t.Fatal(relation)
		}
		before, _ := s.Get("other")
		if !before.IsActive() || before.Origin != OriginDerived {
			t.Fatal("invalid setup")
		}
		ok, ids := s.Refute("root", "Schedule corrected", []string{"log"}, time.Date(2026, 1, 2, 3, 4, 5, 0, time.UTC))
		after, _ := s.Get("other")
		log, _ := s.Get("log")
		if !ok || !log.IsActive() || (relation == "none" && !after.IsActive()) || (relation == "evidence" && after.IsActive()) {
			t.Fatal("invalid control")
		}
		t.Logf("relation=%s other=%s cascaded=%v log=%s", relation, after.Status, ids, log.Status)
	}
}
