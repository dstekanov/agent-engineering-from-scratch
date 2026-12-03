package harness

import "testing"

func TestRuntimeCreateDeleteAndActual(t *testing.T) {
	rt := NewRuntime()
	if got := rt.Actual(); got != 0 {
		t.Fatalf("Actual() = %d, want 0", got)
	}

	if err := rt.Create("a"); err != nil {
		t.Fatalf("Create(a) unexpected error: %v", err)
	}
	if err := rt.Create("b"); err != nil {
		t.Fatalf("Create(b) unexpected error: %v", err)
	}
	if got := rt.Actual(); got != 2 {
		t.Fatalf("Actual() = %d, want 2", got)
	}
	if _, ok := rt.Agents["a"]; !ok {
		t.Fatal("Agents missing created agent a")
	}

	if err := rt.Delete("a"); err != nil {
		t.Fatalf("Delete(a) unexpected error: %v", err)
	}
	if got := rt.Actual(); got != 1 {
		t.Fatalf("Actual() = %d, want 1", got)
	}
	if _, ok := rt.Agents["a"]; ok {
		t.Fatal("Agents still contains deleted agent a")
	}
}

func TestRuntimeRejectsInvalidChanges(t *testing.T) {
	rt := NewRuntime()
	if err := rt.Create("a"); err != nil {
		t.Fatalf("Create(a) unexpected error: %v", err)
	}

	if err := rt.Create(""); err == nil {
		t.Fatal("Create(empty) error = nil, want error")
	}
	if err := rt.Create("a"); err == nil {
		t.Fatal("Create(duplicate) error = nil, want error")
	}
	if err := rt.Delete("missing"); err == nil {
		t.Fatal("Delete(missing) error = nil, want error")
	}
	if got := rt.Actual(); got != 1 {
		t.Fatalf("Actual() = %d, want 1 after rejected changes", got)
	}
}

func TestRuntimeFailNextFailsOneMutation(t *testing.T) {
	rt := NewRuntime()
	rt.FailNext = 1

	if err := rt.Create("a"); err == nil {
		t.Fatal("Create(a) error = nil, want injected failure")
	}
	if rt.Actual() != 0 {
		t.Fatalf("Actual() = %d, want 0 after failed create", rt.Actual())
	}

	if err := rt.Create("a"); err != nil {
		t.Fatalf("Create(a) after consumed failure: %v", err)
	}
	if rt.Actual() != 1 {
		t.Fatalf("Actual() = %d, want 1", rt.Actual())
	}
}
