package controller

import (
	"reflect"
	"sort"
	"testing"

	"github.com/dstekanov/agent-engineering-from-scratch/internal/harness"
)

func TestExperimentAgentCrashSelfHeals(t *testing.T) {
	c := newController(t, 2)
	mustReconcile(t, c)

	if err := c.Runtime.Delete("agent-1"); err != nil {
		t.Fatalf("crash agent-1: %v", err)
	}
	if c.Runtime.Actual() != 1 {
		t.Fatalf("Actual() = %d, want 1 after crash", c.Runtime.Actual())
	}

	mustReconcile(t, c)
	if c.Runtime.Actual() != 2 {
		t.Fatalf("Actual() = %d, want 2 after self-heal", c.Runtime.Actual())
	}
	if _, ok := c.Runtime.Agents["agent-2"]; !ok {
		t.Fatal("surviving agent-2 was removed")
	}
}

func TestExperimentScaleUpCreatesAgents(t *testing.T) {
	c := newController(t, 1)
	mustReconcile(t, c)

	c.Desired = 3
	mustReconcile(t, c)
	if c.Runtime.Actual() != 3 {
		t.Fatalf("Actual() = %d, want 3", c.Runtime.Actual())
	}
}

func TestExperimentScaleDownDeletesAgents(t *testing.T) {
	c := newController(t, 3)
	mustReconcile(t, c)

	c.Desired = 1
	mustReconcile(t, c)
	if c.Runtime.Actual() != 1 {
		t.Fatalf("Actual() = %d, want 1", c.Runtime.Actual())
	}
}

func TestExperimentDuplicateEventIsIdempotent(t *testing.T) {
	c := newController(t, 2)
	mustReconcile(t, c)
	before := agentNames(c.Runtime)

	mustReconcile(t, c)
	after := agentNames(c.Runtime)
	if !reflect.DeepEqual(before, after) {
		t.Fatalf("agents = %v, want unchanged %v", after, before)
	}
}

func TestExperimentFailedOperationRecoversOnRetry(t *testing.T) {
	c := newController(t, 1)
	mustReconcile(t, c)

	c.Desired = 2
	c.Runtime.FailNext = 1
	if err := c.Reconcile(); err == nil {
		t.Fatal("Reconcile() error = nil, want injected failure")
	}
	if c.Runtime.Actual() != 1 {
		t.Fatalf("Actual() = %d, want 1 after the failed create", c.Runtime.Actual())
	}

	mustReconcile(t, c)
	if c.Runtime.Actual() != 2 {
		t.Fatalf("Actual() = %d, want 2 after retry", c.Runtime.Actual())
	}
	if _, ok := c.Runtime.Agents["agent-1"]; !ok {
		t.Fatal("agent created before the failure was lost")
	}
}

func newController(t *testing.T, desired int) *Controller {
	t.Helper()
	return &Controller{Desired: desired, Runtime: harness.NewRuntime()}
}

func mustReconcile(t *testing.T, c *Controller) {
	t.Helper()
	if err := c.Reconcile(); err != nil {
		t.Fatalf("Reconcile() unexpected error: %v", err)
	}
}

func agentNames(rt *harness.Runtime) []string {
	names := make([]string, 0, len(rt.Agents))
	for name := range rt.Agents {
		names = append(names, name)
	}
	sort.Strings(names)
	return names
}
