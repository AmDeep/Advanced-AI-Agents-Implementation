# 10. RLVR, GRPO, and process reward models

![Executable workflow DAG](../figures/topics/rlvr-grpo-prm.png)

[Open SVG](../figures/topics/rlvr-grpo-prm.svg) · [Editable Graphviz source](../figures/topics/rlvr-grpo-prm.dot)

## Problem
Outcome-only rewards do not show where reasoning or tool-use trajectories fail. Reinforcement learning with verifiable rewards (RLVR) uses checkable outcomes; group-relative policy optimization (GRPO) normalizes reward within groups of sampled outputs; process reward models (PRMs) score intermediate steps.

## Implementation
`ToyGRPOTrainer` holds logits for a tiny categorical action policy. It demonstrates group reward normalization, a PPO-style clipped importance ratio, and a KL penalty against a reference distribution. `ProcessRewardModel` is a transparent lexical heuristic with a small labelled-set audit. `run_synthetic_grpo` uses a rule-based reward for a two-action task and records policy probabilities and training diagnostics.

## Run

```bash
python -m agentlab demo grpo
```

## Inspect
Compare before/after correct-action probabilities. Inspect reward mean/std, group advantages, clipping counts, and KL-to-reference. The PRM score is inspectable because it uses fixed positive/negative phrase patterns; it is not learned from human labels.

## Explicit limits
This is **GRPO-inspired synthetic optimization**, not a neural-language-model trainer. It does not include token-level rollout generation, distributed sampling, batching, optimizer states, reference-model inference, adaptive KL control, entropy management, reward normalization across prompts, checkpointing, mixed precision, or held-out model evaluation. The heuristic PRM is not a learned reward model.

## Risks and required research practice
Reward hacking, shortcut learning, verifier exploits, reward misspecification, distribution shift, group-size effects, KL collapse, length bias, and contamination must be actively tested. Keep reward functions versioned and include adversarial counterexamples.

## Research
- [Let's Verify Step by Step (Lightman et al., 2023)](https://arxiv.org/abs/2305.20050) studies process supervision.
- [DeepSeekMath (Shao et al., 2024)](https://arxiv.org/abs/2402.03300) introduces GRPO.
- [DeepSeek-R1 (DeepSeek-AI et al., 2025; arXiv revision 2026)](https://arxiv.org/abs/2501.12948) reports large-scale RL approaches for reasoning.
- [Reinforcement Learning with Verifiable Rewards: GRPO's Loss, Dynamics, and Success Amplification (ICML 2026)](https://proceedings.mlr.press/v306/mroueh26a.html) provides a theoretical analysis of GRPO variants, normalization, and KL regularization.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`10-rlvr-grpo-prm/README.md`](../../examples/topic-labs/10-rlvr-grpo-prm/README.md). Its [`scenario.json`](../../examples/topic-labs/10-rlvr-grpo-prm/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab rlvr-grpo-prm --output-dir reports/topic-labs/rlvr-grpo-prm
```

Primary references:
- [1](https://arxiv.org/abs/2402.03300)
- [2](https://arxiv.org/abs/2503.14476)
- [3](https://github.com/BytedTsinghua-SIA/DAPO)
- [4](https://github.com/verl-project/verl)
- [5](https://huggingface.co/docs/trl/main/grpo_trainer)
- [6](https://arxiv.org/abs/2305.20050)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
