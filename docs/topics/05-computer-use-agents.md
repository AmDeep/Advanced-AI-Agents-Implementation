# 05. Computer-use agents (CUA)

![Executable workflow DAG](../figures/topics/computer-use-agents.png)

[Open SVG](../figures/topics/computer-use-agents.svg) · [Editable Graphviz source](../figures/topics/computer-use-agents.dot)

## Problem
Computer-use agents observe an interface and issue actions such as clicks or text entry. They face stale observations, ambiguous controls, untrusted page content, unintended side effects, and irreversible actions.

## Implementation
`MockDesktop` exposes a finite observation object and accepts only exact action shapes. It has an allowlist, a maximum text length, rejection of extra fields, action IDs to reject duplicate actions, and observable post-action evidence. `CUAAgent` runs a bounded observe-plan-act loop with step/action budgets and verifies the terminal UI state rather than trusting its own plan.

## Run

```bash
python -m agentlab demo cua
```

## Inspect and test
The successful path opens a report in a mock browser. Tests attempt unsupported actions, unexpected fields, repeated IDs, overlong text, and bounded actions. The trace separates observation, plan, action, and result.

## Safety requirements for a real adapter
1. Run in an isolated browser profile, container, or VM.
2. Allowlist domains, windows, controls, and action types.
3. Treat all visible content as untrusted input; page text cannot override developer policy.
4. Confirm purchases, data transmission, account changes, deletion, and other consequential operations.
5. Use element identity/visual grounding and re-check after navigation or layout changes.
6. Add user cancellation, time/cost/step limits, audit captures, credential isolation, and session cleanup.
7. Verify resulting state from the application itself.

## Boundary
This repository does not use screenshots, OCR, a real browser, or a desktop automation backend. It does not access accounts or submit forms. The mock is an executable action-contract example only.

## Research and references
- [SWE-agent (Yang et al., 2024)](https://arxiv.org/abs/2405.15793) studies agent-computer interfaces for software engineering.
- [WebArena (Zhou et al., 2024)](https://arxiv.org/abs/2307.13854) is a realistic web-agent benchmark.
- [OpenAI computer-use safety guide](https://developers.openai.com/api/docs/guides/tools-computer-use) describes isolation, trust boundaries, confirmations, and bounded runs.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`05-computer-use-agents/README.md`](../../examples/topic-labs/05-computer-use-agents/README.md). Its [`scenario.json`](../../examples/topic-labs/05-computer-use-agents/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab computer-use-agents --output-dir reports/topic-labs/computer-use-agents
```

Primary references:
- [1](https://developers.openai.com/api/docs/guides/tools-computer-use)
- [2](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- [3](https://arxiv.org/abs/2404.07972)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
