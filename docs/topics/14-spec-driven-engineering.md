# 14. Spec-driven and brief engineering

![Executable workflow DAG](../figures/topics/spec-driven-engineering.png)

[Open SVG](../figures/topics/spec-driven-engineering.svg) · [Editable Graphviz source](../figures/topics/spec-driven-engineering.dot)

## Problem
Agents tend to over-interpret vague requests. A structured brief sets objective, constraints, non-goals, risks, and measurable acceptance criteria before implementation.

## Implementation
`ProjectBrief` is a typed structure with a `validate` method and JSON conversion helpers. The validator requires a useful objective, at least one unique acceptance criterion, and non-empty constraint/non-goal/risk entries. The invoice-quality fixture uses a JSON brief with five machine-checkable acceptance criteria.

## Run

```bash
python -m agentlab demo spec-driven
python -m agentlab workflow invoice-quality --brief examples/projects/invoice-quality/specs/brief.json --output-dir reports/end_to_end/spec-run
```

## A good acceptance criterion
A criterion should state an observable condition, scope, and test evidence. “Works well” is not testable; “all retained invoice IDs are unique after transformation” is. Separate required criteria from optional enhancements. Record out-of-scope operations such as posting payments or modifying production data.

## Failure modes
Duplicate criterion IDs, vague objective, missing acceptance list, missing constraints, contradictory requirements, and unmeasurable claims. A validator cannot detect every logical contradiction; a reviewer still needs to inspect the brief.

## Production extension
Add JSON Schema validation, traceability from requirements to tests and artifacts, change control, versioned specs, risk classification, dependency graphs, stakeholder signoff, and acceptance test generation. Store spec hashes in the build manifest.

## Research and practice
- [SWE-bench](https://arxiv.org/abs/2310.06770) motivates issue statements tied to verifiable repository changes.
- [Anthropic's agent engineering playbook (2026)](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents) puts acceptance criteria and production shadow mode into a broader lifecycle.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`14-spec-driven-engineering/README.md`](../../examples/topic-labs/14-spec-driven-engineering/README.md). Its [`scenario.json`](../../examples/topic-labs/14-spec-driven-engineering/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab spec-driven-engineering --output-dir reports/topic-labs/spec-driven-engineering
```

Primary references:
- [1](https://github.github.com/spec-kit/)
- [2](https://github.com/github/spec-kit)
- [3](https://openai.com/index/harness-engineering/)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
