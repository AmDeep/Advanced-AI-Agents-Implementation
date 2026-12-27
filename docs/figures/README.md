# Visual architecture and evidence gallery

These figures are generated from the executable workflows and the checked-in benchmark outputs.
Topic workflow DAGs are introspected from `WorkflowDefinition`; SVG and PNG files are generated together.

## Platform architecture

![Platform architecture](system-architecture.svg)

## End-to-end vertical applications

### support-desk

![support-desk](use-case-support-desk.svg)

### incident-operations

![incident-operations](use-case-incident-operations.svg)

### evaluation-workbench

![evaluation-workbench](use-case-evaluation-workbench.svg)

### software-delivery-factory

![software-delivery-factory](use-case-software-delivery-factory.svg)

### browser-cua

![browser-cua](use-case-browser-cua.svg)

### Browser screenshot: 01 Initial

![01 Initial](../../reports/use-cases/browser-cua/v0.12.0-reference/screenshots/01-initial.png)

### Browser screenshot: 02 After Action

![02 After Action](../../reports/use-cases/browser-cua/v0.12.0-reference/screenshots/02-after-action.png)

### Browser screenshot: 03 After Action

![03 After Action](../../reports/use-cases/browser-cua/v0.12.0-reference/screenshots/03-after-action.png)

Browser output is from a local synthetic fixture; screenshots are evidence of that fixture only.

## Benchmark results

### Benchmark Completion

![benchmark-completion](benchmark-completion.svg)

### Benchmark Safety

![benchmark-safety](benchmark-safety.svg)

### Benchmark Cost Latency

![benchmark-cost-latency](benchmark-cost-latency.svg)

### Benchmark Difficulty

![benchmark-difficulty](benchmark-difficulty.svg)

### Benchmark Risk Slices

![benchmark-risk-slices](benchmark-risk-slices.svg)

### Benchmark P95 Latency

![benchmark-p95-latency](benchmark-p95-latency.svg)

### Benchmark Family Heatmap

![benchmark-family-heatmap](benchmark-family-heatmap.svg)

## Software delivery factory

![Software factory architecture](software-factory-architecture.svg)

### Generated factory release-gate evidence

![Software factory gates](software-factory-gate-results.svg)

## Browser CUA execution evidence

![Browser CUA metrics](browser-cua-evidence.svg)

## Test coverage

![Test matrix](test-matrix-by-module.svg)

### Test-duration distribution

![Test duration distribution](test-duration-distribution.svg)

### Slowest test cases

![Slowest test cases](slowest-test-cases.svg)

## Workflow complexity

![Workflow complexity by topic](topic-workflow-complexity.svg)

## All 19 executable topic workflows

### agent-swarms

![agent-swarms workflow](topics/agent-swarms.svg)

Steps: 6 · dependency edges: 7

### persistent-agents

![persistent-agents workflow](topics/persistent-agents.svg)

Steps: 4 · dependency edges: 3

### formal-verification

![formal-verification workflow](topics/formal-verification.svg)

Steps: 2 · dependency edges: 1

### graders-meta-verification

![graders-meta-verification workflow](topics/graders-meta-verification.svg)

Steps: 3 · dependency edges: 2

### computer-use-agents

![computer-use-agents workflow](topics/computer-use-agents.svg)

Steps: 3 · dependency edges: 2

### cross-session-a2a

![cross-session-a2a workflow](topics/cross-session-a2a.svg)

Steps: 4 · dependency edges: 3

### agent-sandboxes

![agent-sandboxes workflow](topics/agent-sandboxes.svg)

Steps: 2 · dependency edges: 1

### test-time-compute

![test-time-compute workflow](topics/test-time-compute.svg)

Steps: 2 · dependency edges: 1

### agent-evals-trajectories

![agent-evals-trajectories workflow](topics/agent-evals-trajectories.svg)

Steps: 3 · dependency edges: 2

### rlvr-grpo-prm

![rlvr-grpo-prm workflow](topics/rlvr-grpo-prm.svg)

Steps: 3 · dependency edges: 2

### continual-learning

![continual-learning workflow](topics/continual-learning.svg)

Steps: 3 · dependency edges: 2

### software-factories

![software-factories workflow](topics/software-factories.svg)

Steps: 3 · dependency edges: 2

### harness-engineering

![harness-engineering workflow](topics/harness-engineering.svg)

Steps: 3 · dependency edges: 2

### spec-driven-engineering

![spec-driven-engineering workflow](topics/spec-driven-engineering.svg)

Steps: 3 · dependency edges: 2

### graph-loop-engineering

![graph-loop-engineering workflow](topics/graph-loop-engineering.svg)

Steps: 2 · dependency edges: 1

### self-improving-memory

![self-improving-memory workflow](topics/self-improving-memory.svg)

Steps: 4 · dependency edges: 3

### long-horizon-reliability

![long-horizon-reliability workflow](topics/long-horizon-reliability.svg)

Steps: 3 · dependency edges: 2

### context-engineering

![context-engineering workflow](topics/context-engineering.svg)

Steps: 2 · dependency edges: 1

### model-token-routing

![model-token-routing workflow](topics/model-token-routing.svg)

Steps: 3 · dependency edges: 2
