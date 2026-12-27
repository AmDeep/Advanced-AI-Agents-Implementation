# 03. Formal verification

![Executable workflow DAG](../figures/topics/formal-verification.png)

[Open SVG](../figures/topics/formal-verification.svg) · [Editable Graphviz source](../figures/topics/formal-verification.dot)

## Problem
Agent workflows combine state transitions, external actions, retries, and loops. A final answer check cannot reveal every unsafe intermediate state. Formal methods make invariants, preconditions, postconditions, and counterexamples explicit.

## Implementation
`require` implements a small design-by-contract assertion. `verify_contract` converts assertion or unexpected exceptions into a structured result. `verify_state_invariants` performs breadth-first exploration of a supplied finite transition relation, applies invariants to every reachable state, de-duplicates via a canonical state key, and returns a shortest counterexample trace when a property fails. A configurable state cap makes incomplete exploration fail closed rather than claim proof.

The default state identity is `repr(state)`; complex state types should supply a canonical `state_key` function. Transition labels must be non-empty strings.

## Run

```bash
python -m agentlab demo formal-verification
```

## Inspect
The demo models a small account balance system, checks non-negative and upper-bound invariants, and includes a known unsafe transition to demonstrate counterexample reporting. Tests cover success, invariant violation, state-space cap, unhashable state values, transition exceptions, and predicate exceptions.

## Correctness boundary
The checker proves a property only for the supplied initial state, transition function, state identity, and invariants. It does not prove arbitrary Python code, LLM reasoning, external service behaviour, fairness, timing, or liveness. State-space truncation is a failed/incomplete proof, never a pass.

## Production extension
Use TLA+/PlusCal, Alloy, statechart tools, SMT solvers, property-based testing, and runtime monitors where appropriate. Specify safety and liveness separately. Model retries, duplicate messages, leases, cancellation, and crash points. Validate that the abstraction preserves the important behaviours of the deployed system.

## Research and tools
- [TLA+](https://lamport.azurewebsites.net/tla/tla.html) is a formal specification language for concurrent/distributed systems.
- [Alloy](https://alloytools.org/) supports relational modelling and bounded analysis.
- [Hypothesis](https://hypothesis.readthedocs.io/) supports property-based test generation.
- [Agentic Model Checking (2026)](https://arxiv.org/abs/2605.21434) explores agent-proposed specifications/refinements with a bounded model checker as the soundness boundary.
- [Lean4Agent (2026)](https://arxiv.org/abs/2606.06523) studies formal modelling and verification of agent workflows and trajectories.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`03-formal-verification/README.md`](../../examples/topic-labs/03-formal-verification/README.md). Its [`scenario.json`](../../examples/topic-labs/03-formal-verification/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab formal-verification --output-dir reports/topic-labs/formal-verification
```

Primary references:
- [1](https://lamport.azurewebsites.net/tla/tla.html)
- [2](https://apalache-mc.org/docs/apalache/index.html)
- [3](https://github.com/tlaplus/Examples)
- [4](https://arxiv.org/abs/2605.21434)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.


## TLA+ model artifact

This repository includes two finite TLA+ specifications: the leased-message queue at [`formal/AgentQueue.tla`](../../formal/AgentQueue.tla), with [`formal/AgentQueue.cfg`](../../formal/AgentQueue.cfg), and the local A2A-inspired task lifecycle at [`formal/AgentTaskLifecycle.tla`](../../formal/AgentTaskLifecycle.tla), with [`formal/AgentTaskLifecycle.cfg`](../../formal/AgentTaskLifecycle.cfg). See the [queue model guide](../formal-methods/tla-queue-model.md) and [task lifecycle model guide](../formal-methods/tla-task-lifecycle-model.md). The static contract checks only verify required model/config artifacts; TLC is optional and external, and the standard test suite does not claim that TLC has run.
