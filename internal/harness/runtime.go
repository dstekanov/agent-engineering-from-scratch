package harness

import "fmt"

// Agent is a stand-in for a Kubernetes Pod.
type Agent struct {
	Name string
}

// Runtime is an in-memory cluster. It creates and deletes agents
// and reports how many are actually running.
// FailNext makes the next n successful mutations return an error
// without changing Agents, so a later Reconcile can retry.
type Runtime struct {
	Agents   map[string]Agent
	FailNext int
}

// NewRuntime returns an empty runtime.
func NewRuntime() *Runtime {
	return &Runtime{Agents: map[string]Agent{}}
}

// Create adds an agent. The name is the agent's identity.
func (r *Runtime) Create(name string) error {
	if name == "" {
		return fmt.Errorf("agent name must not be empty")
	}
	if _, exists := r.Agents[name]; exists {
		return fmt.Errorf("agent %q already exists", name)
	}
	if err := r.consumeFailure(); err != nil {
		return err
	}
	r.Agents[name] = Agent{Name: name}
	return nil
}

// Delete removes an agent by name.
func (r *Runtime) Delete(name string) error {
	if _, exists := r.Agents[name]; !exists {
		return fmt.Errorf("agent %q not found", name)
	}
	if err := r.consumeFailure(); err != nil {
		return err
	}
	delete(r.Agents, name)
	return nil
}

func (r *Runtime) consumeFailure() error {
	if r.FailNext == 0 {
		return nil
	}
	r.FailNext--
	return fmt.Errorf("injected operation failure")
}

// Actual returns the number of agents currently in the runtime.
func (r *Runtime) Actual() int {
	return len(r.Agents)
}
