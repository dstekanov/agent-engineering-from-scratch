package controller

import (
	"fmt"
	"sort"

	"github.com/dstekanov/agent-engineering-from-scratch/internal/harness"
)

// Controller drives a runtime toward a desired replica count.
type Controller struct {
	Desired int
	Runtime *harness.Runtime
}

// Reconcile observes the runtime and applies the plan that closes the gap.
func (c *Controller) Reconcile() error {
	// 1. Read desired state.
	desired := c.Desired

	// 2. Observe runtime state.
	actual := c.Runtime.Actual()

	// 3. Calculate plan.
	plan, err := PlanReplicas(desired, actual)
	if err != nil {
		return err
	}

	// 4. Apply corrective actions.
	if err := c.createAgents(plan.Create); err != nil {
		return err
	}
	if err := c.deleteAgents(plan.Delete); err != nil {
		return err
	}

	// 5. Return result.
	return nil
}

func (c *Controller) createAgents(n int) error {
	created := 0
	for i := 1; created < n; i++ {
		name := fmt.Sprintf("agent-%d", i)
		if _, exists := c.Runtime.Agents[name]; exists {
			continue
		}
		if err := c.Runtime.Create(name); err != nil {
			return err
		}
		created++
	}
	return nil
}

func (c *Controller) deleteAgents(n int) error {
	names := make([]string, 0, len(c.Runtime.Agents))
	for name := range c.Runtime.Agents {
		names = append(names, name)
	}
	sort.Strings(names)

	for i := 0; i < n; i++ {
		name := names[len(names)-1-i]
		if err := c.Runtime.Delete(name); err != nil {
			return err
		}
	}
	return nil
}

// Plan is the reconciliation action for a replica count.
type Plan struct {
	Create int
	Delete int
}

// PlanReplicas compares desired and actual replica counts.
// A negative desired count is invalid. Otherwise the plan creates
// missing replicas or deletes extras so actual can reach desired.
func PlanReplicas(desired, actual int) (Plan, error) {
	if desired < 0 {
		return Plan{}, fmt.Errorf("desired replicas must be >= 0, got %d", desired)
	}
	if desired > actual {
		return Plan{Create: desired - actual}, nil
	}
	if actual > desired {
		return Plan{Delete: actual - desired}, nil
	}
	return Plan{}, nil
}
