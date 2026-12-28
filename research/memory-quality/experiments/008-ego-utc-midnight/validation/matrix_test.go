// External characterization, applied only through go test -overlay.
package api

import (
	"github.com/triageagent-dev/ego/internal/online"
	"testing"
	"time"
)

func TestCalendar008(t *testing.T) {
	for _, c := range []struct{ id, instant, zone, history string }{
		{"01-utc", "2026-06-15T11:00:00Z", "UTC", "mixed"},
		{"01-same", "2026-06-15T11:00:00Z", "Asia/Tokyo", "mixed"},
		{"02-west", "2026-06-15T11:00:00Z", "Etc/GMT+12", "mixed"},
		{"03-east", "2026-06-15T11:00:00Z", "Pacific/Kiritimati", "mixed"},
		{"04-at", "2026-06-15T00:00:00Z", "Etc/GMT+12", "mixed"},
		{"05-before", "2026-06-14T23:59:59.999Z", "Pacific/Kiritimati", "mixed"},
		{"06-after", "2026-06-15T00:00:00.001Z", "Etc/GMT+12", "mixed"},
		{"07-month", "2026-04-01T00:05:00Z", "Etc/GMT+12", "mixed"},
		{"08-year", "2026-12-31T23:05:00Z", "Pacific/Kiritimati", "mixed"},
		{"08-jan", "2027-01-01T00:05:00Z", "Etc/GMT+12", "mixed"},
		{"09-leap", "2028-03-01T00:05:00Z", "Etc/GMT+12", "mixed"},
		{"10-spring-early", "2026-03-08T00:05:00Z", "America/Los_Angeles", "mixed"},
		{"10-gap-left", "2026-03-08T09:59:59.999Z", "America/Los_Angeles", "mixed"},
		{"10-gap-right", "2026-03-08T10:00:00Z", "America/Los_Angeles", "mixed"},
		{"10-fall-early", "2026-11-01T00:05:00Z", "America/Los_Angeles", "mixed"},
		{"10-fold-left", "2026-11-01T08:59:59.999Z", "America/Los_Angeles", "mixed"},
		{"10-fold-right", "2026-11-01T09:00:00Z", "America/Los_Angeles", "mixed"},
		{"11-repeat", "2026-06-15T00:05:00Z", "Etc/GMT+12", "mixed"},
		{"12-empty", "2026-06-15T00:05:00Z", "Etc/GMT+12", "empty"},
		{"13-previous", "2026-06-15T00:05:00Z", "Etc/GMT+12", "previous"},
		{"14-current", "2026-06-15T23:05:00Z", "Pacific/Kiritimati", "current"},
		{"15-mixed", "2026-06-15T23:05:00Z", "UTC", "mixed"},
	} {
		t.Run(c.id, func(t *testing.T) {
			instant, err := time.Parse(time.RFC3339Nano, c.instant)
			if err != nil {
				t.Fatal(err)
			}
			loc, err := time.LoadLocation(c.zone)
			if err != nil {
				t.Fatal(err)
			}
			now := instant.In(loc)
			fixture, sessions, db, _ := newTestEngine(t, testOnlineConfig)
			d := instant.UnixMilli() / 86400000 * 86400000
			var want online.Cost
			for _, r := range []onlineEvalRow{
				{SessionID: "old", Tenant: "a/x", Kind: "rca", Lane: "base", AtMs: d - 1, JevCalls: 4, JudgeTokens: 17},
				{SessionID: "exact", Tenant: "b/x", Kind: "rca", Lane: "base", AtMs: d, JevCalls: 1, JudgeTokens: 11},
				{SessionID: "after", Tenant: "b/y", Kind: "rca", Lane: "boost", AtMs: d + 1, JevCalls: 2, JudgeTokens: 13},
			} {
				if r.AtMs > instant.UnixMilli() || c.history == "empty" || (c.history == "current" && r.AtMs < d) || (c.history == "previous" && r.AtMs >= d) {
					continue
				}
				if err := db.InsertOnlineEval(r, "v", "m", nil); err != nil {
					t.Fatal(err)
				}
				if r.AtMs >= d {
					want.JevCalls += r.JevCalls
					want.JudgeTokens += r.JudgeTokens
				}
			}
			for i := 1; i <= 2; i++ {
				e := NewOnlineEngine(fixture.conf(), db, sessions, "tenant.id")
				e.now = func() time.Time { return now }
				stop := make(chan struct{})
				e.Start(stop)
				b := e.budget.Status(now)
				close(stop)
				t.Logf("result %d %s %d %d %d %d", i, now.Format(time.RFC3339Nano), want.JevCalls, want.JudgeTokens, b.Spent.JevCalls, b.Spent.JudgeTokens)
				if b.Day != instant.Format(time.DateOnly) || b.Spent != want || b.Reserved != (online.Cost{}) {
					t.Errorf("status %+v, want %+v", b, want)
				}
			}
		})
	}
}

func TestCompatibility008(t *testing.T) {
	for _, loc := range []*time.Location{time.UTC, time.FixedZone("west", -12*3600), time.FixedZone("east", 14*3600)} {
		t.Run(loc.String(), func(t *testing.T) {
			now := time.Date(2026, 6, 15, 11, 0, 0, 0, time.UTC).In(loc)
			d := now.UnixMilli() / 86400000 * 86400000
			for _, lane := range []string{"base", "boost"} {
				t.Run(lane, func(t *testing.T) {
					e, _, db, _ := newTestEngine(t, `{"budget":{"judgeTokensPerDay":16000,"jevCallsPerDay":12,"senderShare":0.5},"profiles":[{"kind":"rca","evaluators":[{"name":"hallucinations_v1"}]}]}`)
					e.now = func() time.Time { return now }
					for _, r := range []onlineEvalRow{
						{SessionID: "old", Tenant: "b/old", Kind: "rca", Lane: "base", AtMs: d - 1, JevCalls: 3, JudgeTokens: 4000},
						{SessionID: "x", Tenant: "a/x", Kind: "rca", Lane: "base", AtMs: d, JevCalls: 3, JudgeTokens: 4000},
						{SessionID: "y", Tenant: "a/y", Kind: "rca", Lane: "boost", AtMs: d + 1, JevCalls: 3, JudgeTokens: 4000},
						{SessionID: "z", Tenant: "b/z", Kind: "rca", Lane: "base", AtMs: d + 2, JevCalls: 1, JudgeTokens: 1000},
						{SessionID: "gold", Tenant: "b/gold", Kind: "rca", Lane: laneGolden, AtMs: d + 3},
					} {
						if err := db.InsertOnlineEval(r, "v", "m", nil); err != nil {
							t.Fatal(err)
						}
					}
					if err := db.SetOnlineState(findingsSpendKey, "2026-06-15:31"); err != nil {
						t.Fatal(err)
					}
					stop := make(chan struct{})
					defer close(stop)
					e.Start(stop)
					budget := e.budget.Status(now)
					t.Logf("spend %d %d", budget.Spent.JevCalls, budget.Spent.JudgeTokens)
					if budget.Spent != (online.Cost{JevCalls: 7, JudgeTokens: 9031}) {
						t.Error("spend including findings", budget)
					}
					for _, metric := range []string{"jev_response_kind", "hallucinations_v1"} {
						p := online.Profile{Kind: "rca", Evaluators: []online.Evaluator{{Name: metric}}}
						for _, sender := range []string{"a", "b"} {
							r, ok := e.budget.Reserve(p, sender, false, 0, now)
							if ok {
								e.budget.Settle(p, sender, false, r, nil, now)
							}
							t.Log(metric, sender, ok)
							if ok != (sender == "b") {
								t.Error(metric, sender, ok)
							}
						}
					}
					for _, probe := range []struct {
						tenant, kind string
						cap          bool
					}{
						{"a/x", "rca", true}, {"a/y", "rca", true}, {"b/z", "rca", true}, {"b/old", "rca", false}, {"b/gold", "rca", false}, {"a/x", "other", false},
					} {
						f := online.Features{Tenant: probe.tenant, Kind: probe.kind, Fingerprint: probe.tenant + probe.kind}
						if lane == "boost" {
							f.Errors = 1
						}
						got := e.sampler.DecideCapped(f, 100, 1, now)
						t.Log(probe.tenant, probe.kind, got)
						if probe.cap && got.Skip != online.SkipDaily || !probe.cap && (!got.Sample || got.Lane != lane) {
							t.Error(probe, got)
						}
					}
					next := time.UnixMilli(d + 86400000).In(loc)
					if b := e.budget.Status(next); b.Spent != (online.Cost{}) || b.Reserved != (online.Cost{}) {
						t.Error("rollover", b)
					}
					if got := e.sampler.DecideCapped(online.Features{Tenant: "a/x", Kind: "rca", Fingerprint: "next"}, 100, 1, next); !got.Sample {
						t.Error("rollover", got)
					}
				})
			}
			for _, delta := range []int64{0, 1} {
				e, _, db, _ := newTestEngine(t, testOnlineConfig)
				e.now = func() time.Time { return now }
				for _, r := range []onlineEvalRow{
					{SessionID: "recent", Tenant: "a/x", AtMs: d},
					{SessionID: "edge", Tenant: "b/y", AtMs: now.UnixMilli() - 7*86400000 - delta},
				} {
					if err := db.InsertOnlineEval(r, "v", "m", nil); err != nil {
						t.Fatal(err)
					}
				}
				stop := make(chan struct{})
				e.Start(stop)
				close(stop)
				want := 0.5
				if delta == 1 {
					want = 1
				}
				if b := e.budget.Status(now); b.SenderShare != want {
					t.Error("week", delta, b)
				}
			}
		})
	}
}
