# 12. Software factories and dark factories

![Executable workflow DAG](../figures/topics/software-factories.png)

[Open SVG](../figures/topics/software-factories.svg) · [Editable Graphviz source](../figures/topics/software-factories.dot)

## Problem
A software factory turns a brief into a tested artifact through repeatable, auditable stages. A dark factory attempts to automate substantial engineering work with minimal human intervention, but should still have explicit gates, provenance, test evidence, and safe failure behaviour.

## Implementation
`SoftwareFactory.build_counter_artifact` preserves a small constrained-template example. `build_project` accepts a structured brief and a set of relative project files; rejects path traversal and duplicate paths; writes into an explicit output directory; parses/compiles Python; discovers and executes unit tests with a timeout; and writes a hash manifest. Existing non-empty directories require an explicit overwrite opt-in.

`run_invoice_quality_pipeline` is the full project example: structured brief, specialist roles, policy-checked tools, data transformation, quarantine, acceptance criteria, trajectory grade, benchmark, durable A2A handoff, memory, and artifact checksums.

## Run

```bash
python -m agentlab demo software-factory
python -m agentlab workflow invoice-quality --output-dir reports/end_to_end/factory-run
```

## Gates to extend
Brief validation → plan → code generation → path/dependency validation → formatting/lint → type checks → unit tests → property tests → integration tests → security/static analysis → dependency/license review → package build → artifact signing → deployment approval → post-deploy verification.

## Limits
The factory does not accept arbitrary remote model-generated source and execute it in a hardened environment. It is a constrained build orchestrator for trusted sample artifacts. The invoice workflow demonstrates deterministic remediation, not a production accounting integration.

## Production extension
Pin dependencies, lock tool versions, generate SBOMs, scan secrets, run SAST/DAST, use isolated ephemeral build workers, sign provenance, record source commit + toolchain, enforce human approvals for deployment, and compare outputs to a reproducible baseline.

## Research
- [SWE-bench (2023/ICLR 2024)](https://arxiv.org/abs/2310.06770) tests issue resolution against real repositories.
- [SWE-agent (2024/NeurIPS 2024)](https://arxiv.org/abs/2405.15793) examines repository interaction interfaces.
- [Anthropic's agent engineering playbook (2026)](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents) describes use-case selection, design, evaluation, shadow mode, launch, and sustainment.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`12-software-factories/README.md`](../../examples/topic-labs/12-software-factories/README.md). Its [`scenario.json`](../../examples/topic-labs/12-software-factories/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab software-factories --output-dir reports/topic-labs/software-factories
```

Primary references:
- [1](https://github.com/openhands/software-agent-sdk)
- [2](https://github.com/swe-agent/SWE-agent)
- [3](https://github.com/OpenHands/benchmarks)
- [4](https://openai.com/index/harness-engineering/)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
