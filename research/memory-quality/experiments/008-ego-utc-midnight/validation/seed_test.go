package api

import (
	"os"
	"path/filepath"
	"testing"
	"time"
)

// Run only through a Go test overlay, outside both executable builds.
func TestSeed008(t *testing.T) {
	dir := os.Getenv("SEED008")
	if dir == "" {
		t.Fatal("missing output directory")
	}
	date, err := time.Parse(time.DateOnly, os.Getenv("DAY008"))
	if err != nil {
		t.Fatal(err)
	}
	d := date.UnixMilli()
	old := []onlineEvalRow{
		{SessionID: "a", Tenant: "one/x", Kind: "rca", Lane: "base", AtMs: d - 2, JevCalls: 1, JudgeTokens: 7},
		{SessionID: "b", Tenant: "one/y", Kind: "rca", Lane: "boost", AtMs: d - 1, JevCalls: 1, JudgeTokens: 11},
	}
	today := []onlineEvalRow{
		{SessionID: "c", Tenant: "two/z", Kind: "rca", Lane: "base", AtMs: d, JevCalls: 1, JudgeTokens: 13},
	}
	for key, rows := range map[string][]onlineEvalRow{"mixed": append(old, today...), "previous": old, "current": today, "empty": nil} {
		path := filepath.Join(dir, key+".db")
		if _, err := os.Stat(path); !os.IsNotExist(err) {
			t.Fatal("need fresh template", path)
		}
		db, err := NewSQLiteStore(path)
		if err != nil {
			t.Fatal(err)
		}
		for _, r := range rows {
			r.TraceID = r.SessionID
			if err := db.InsertOnlineEval(r, "v1", "m", nil); err != nil {
				t.Fatal(err)
			}
		}
		if err := db.Close(); err != nil {
			t.Fatal(err)
		}
	}
}
