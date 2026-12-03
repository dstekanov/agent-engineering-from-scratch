package controller

import (
	"testing"

	"github.com/dstekanov/agent-engineering-from-scratch/internal/harness"
)

func TestPlanReplicas(t *testing.T) {
	tests := []struct {
		name    string
		desired int
		actual  int
		want    Plan
		wantErr bool
	}{
		{name: "create missing replicas", desired: 3, actual: 2, want: Plan{Create: 1}},
		{name: "already reconciled", desired: 3, actual: 3, want: Plan{}},
		{name: "delete extra replicas", desired: 2, actual: 4, want: Plan{Delete: 2}},
		{name: "scale to zero", desired: 0, actual: 2, want: Plan{Delete: 2}},
		{name: "negative desired is an error", desired: -1, actual: 2, wantErr: true},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got, err := PlanReplicas(tt.desired, tt.actual)
			if tt.wantErr {
				if err == nil {
					t.Fatalf("PlanReplicas(%d, %d) error = nil, want error", tt.desired, tt.actual)
				}
				return
			}
			if err != nil {
				t.Fatalf("PlanReplicas(%d, %d) unexpected error: %v", tt.desired, tt.actual, err)
			}
			if got != tt.want {
				t.Fatalf("PlanReplicas(%d, %d) = %+v, want %+v", tt.desired, tt.actual, got, tt.want)
			}
		})
	}
}

func TestReconcile(t *testing.T) {
	tests := []struct {
		name     string
		desired  int
		existing []string
		wantErr  bool
	}{
		{name: "creates missing agents", desired: 3},
		{name: "does nothing when already reconciled", desired: 2, existing: []string{"a", "b"}},
		{name: "deletes extra agents", desired: 1, existing: []string{"a", "b", "c"}},
		{name: "scales to zero", desired: 0, existing: []string{"a", "b"}},
		{name: "rejects negative desired", desired: -1, existing: []string{"a"}, wantErr: true},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			rt := harness.NewRuntime()
			for _, name := range tt.existing {
				if err := rt.Create(name); err != nil {
					t.Fatalf("Create(%q): %v", name, err)
				}
			}

			c := &Controller{Desired: tt.desired, Runtime: rt}
			err := c.Reconcile()
			if tt.wantErr {
				if err == nil {
					t.Fatal("Reconcile() error = nil, want error")
				}
				if rt.Actual() != len(tt.existing) {
					t.Fatalf("Actual() = %d, want runtime unchanged at %d", rt.Actual(), len(tt.existing))
				}
				return
			}
			if err != nil {
				t.Fatalf("Reconcile() unexpected error: %v", err)
			}
			if rt.Actual() != tt.desired {
				t.Fatalf("Actual() = %d, want %d", rt.Actual(), tt.desired)
			}

			if err := c.Reconcile(); err != nil {
				t.Fatalf("second Reconcile() unexpected error: %v", err)
			}
			if rt.Actual() != tt.desired {
				t.Fatalf("after second Reconcile Actual() = %d, want %d", rt.Actual(), tt.desired)
			}
		})
	}
}
