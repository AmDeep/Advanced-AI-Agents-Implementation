"""Curated, deterministic scenarios covering the portfolio topic map."""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Callable

from .a2a import AgentDescriptor, LocalA2AStore
from .benchmark import pass_at_k
from .context import ContextItem, ContextManager
from .cua import CUAAgent, MockDesktop
from .distillation import distill_repeated_patterns
from .evaluation import EnvironmentEvalCase, EnvironmentEvaluationSuite, EvalCase, EvaluationSuite
from .factory import SoftwareFactory
from .grading import MetaGrader, RuleBasedGrader, TrajectoryGrader, TrajectoryStep, load_rule_grader_calibration
from .graph import Edge, GraphWorkflow, Node
from .harness import AgentHarness
from .learning import ContinualLearner, run_synthetic_grpo
from .memory import PersistentMemory, PersistentAgent
from .orchestration import A2AMessageBus, Agent, AgentSwarm, AgentTask
from .reliability import Checkpoint, CircuitBreaker, IdempotencyLedger, retry
from .routing import ModelProfile, ModelRouter
from .runtime import DeterministicProvider, Message
from .sandbox import ProcessSandbox
from .scaling import adaptive_best_of_n, best_of_n, bounded_beam_search, self_consistency
from .specs import AcceptanceCriterion, ProjectBrief
from .verification import Invariant, verify_state_invariants


PROVIDER = DeterministicProvider()


def demo_swarm() -> dict[str, Any]:
    agents = [Agent("research", "researcher", PROVIDER), Agent("design", "architect", PROVIDER), Agent("review", "critic", PROVIDER)]
    tasks = [
        AgentTask("T-01", "Identify system requirements and risks", "researcher"),
        AgentTask("T-02", "Propose a testable architecture", "architect"),
        AgentTask("T-03", "Review the plan for failure modes", "critic"),
    ]
    results = AgentSwarm(agents, max_workers=3).execute(tasks)
    return {"task_count": len(results), "successful": sum(r.success for r in results), "results": [vars(r) for r in results], "aggregation": "ordered by original task list"}


def demo_persistent_agents() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "agent-memory.sqlite3"
        first_session = PersistentMemory(path)
        first_agent = PersistentAgent("review-agent", first_session, PROVIDER)
        first_agent.run("session-001", "Always validate a tool result before taking the next action.")
        # Re-open both the store and agent wrapper to model a later process/session.
        second_session = PersistentMemory(path)
        second_agent = PersistentAgent("review-agent", second_session, PROVIDER)
        second_run = second_agent.run("session-001", "What rule should I follow before the next action?")
        records = second_session.recent("session-001")
        return {"reopened_store": True, "records_recovered": len(records), "memory_records_used_on_second_run": second_run["memory_records_used"], "remembered_rule_in_prompt": "validate a tool result" in second_run["response"].lower(), "second_response": second_run["response"]}


def demo_formal_verification() -> dict[str, Any]:
    # Finite account model: balance in [0, 2], withdraw is enabled only above zero.
    transitions = lambda balance: ([ ("deposit", balance + 1) ] if balance < 2 else []) + ([ ("withdraw", balance - 1) ] if balance > 0 else [])
    safe = verify_state_invariants(0, transitions, [Invariant("balance_nonnegative", lambda b: b >= 0, "balance must never become negative"), Invariant("balance_cap", lambda b: b <= 2, "balance is capped at 2")])
    return {"passed": safe.passed, "visited_states": safe.visited_states, "detail": safe.detail, "counterexample": safe.counterexample}


def demo_graders() -> dict[str, Any]:
    config, cases = load_rule_grader_calibration()
    grader = RuleBasedGrader(tuple(config["required_terms"]), threshold=float(config["threshold"]))
    meta = MetaGrader(**config["meta_grader_thresholds"]).audit(
        grader, [(case["answer"], case["expected_pass"]) for case in cases],
    )
    candidate = grader.grade("Check the source, verify the calculation, and cite the test result.")
    decision = "reject" if not meta["reliable"] else "eligible_for_human_review"
    return {
        "candidate_grade": vars(candidate), "meta_audit": meta,
        "calibration_cases": len(cases), "deployment_decision": decision,
        "calibration_dataset": "rule-grader-calibration.jsonl",
    }


def demo_cua() -> dict[str, Any]:
    agent = CUAAgent(MockDesktop(), max_steps=4)
    result = agent.run_open_report()
    return {"success": result["success"], "steps_in_trace": result["steps"], "final_title": result["final_observation"]["title"], "action_types": [x["phase"] for x in result["trace"]]}


def demo_a2a() -> dict[str, Any]:
    """Exercise local capability discovery, task lifecycle, artifacts and durable delivery."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "coordination.sqlite3"
        local_protocol = LocalA2AStore(path)
        local_protocol.register_agent(AgentDescriptor(
            agent_id="invoice-review-agent", name="Invoice Review Agent",
            description="Validates invoice records and emits a QA artifact.",
            endpoint="local://invoice-review-agent",
            capabilities=("invoice.validate", "qa.report"),
            metadata={"owner": "portfolio-demo", "trust_tier": "local-fixture"},
        ))
        discovered = local_protocol.discover("invoice.validate")
        task = local_protocol.create_task(
            "task-001", "context-001",
            {"role": "user", "parts": [{"type": "text", "text": "Validate invoice batch B-17"}]},
            metadata={"dataset": "synthetic-invoices-v1"},
        )
        task = local_protocol.transition_task(task.task_id, "working", message="Worker started")
        task = local_protocol.add_artifact(
            task.task_id, "artifact-001", "qa-summary.json", "application/json",
            {"accepted": 7, "quarantined": 7, "currency_totals_separate": True},
        )
        task = local_protocol.transition_task(task.task_id, "completed", message="Validation and QA passed")
        recovered = LocalA2AStore(path).get_task("task-001")

        sender = A2AMessageBus(PersistentMemory(path))
        receiver = A2AMessageBus(PersistentMemory(path))
        first = sender.send("msg-001", "planner", "executor", {"task": "run validation", "session": "S-2"})
        duplicate = sender.send("msg-001", "planner", "executor", {"task": "run validation", "session": "S-2"})
        received: list[dict[str, Any]] = []
        count = receiver.receive("executor", received.append)
        return {
            "agent_discovered": len(discovered) == 1,
            "discovered_agent_ids": [item.agent_id for item in discovered],
            "task_created": task.task_id == "task-001",
            "task_final_state": task.state,
            "artifact_count": len(task.artifacts),
            "context_task_count": len(local_protocol.list_context_tasks("context-001")),
            "task_persisted_after_store_reopen": recovered is not None and recovered.state == "completed",
            "task_state_history": [item["state"] for item in task.history],
            "first_send_accepted": first,
            "duplicate_rejected": not duplicate,
            "received_count": count,
            "payload": received[0],
            "protocol_boundary": "local A2A domain-model study adapter; not wire-protocol conformance",
        }


def demo_sandbox() -> dict[str, Any]:
    sandbox = ProcessSandbox(timeout_seconds=5.0)
    successful = sandbox.run_python("print(sum([2, 3, 5]))")
    timeout = ProcessSandbox(timeout_seconds=0.3).run_python("while True: pass")
    return {"normal_run": {"returncode": successful.returncode, "stdout": successful.stdout.strip()}, "timeout_enforced": timeout.timed_out, "workspace_removed": True, "security_note": "process harness, not hardened OS isolation"}


def demo_scaling() -> dict[str, Any]:
    prompts = ["candidate with no evidence", "candidate includes a unit test", "candidate states a claim"]
    generator = lambda prompt, index: f"{index}:{prompt}"
    verifier = lambda answer: 0.95 if "unit test" in answer else 0.4
    result = best_of_n(prompts, generator, verifier, budget=3)
    consensus = self_consistency(
        ["derive result", "calculate result", "check answer"],
        lambda _prompt, index: ("answer=42" if index in {0, 1} else "answer=41"),
        lambda answer: 0.9 if "42" in answer else 0.7,
        budget=3,
    )
    adaptive = adaptive_best_of_n(
        prompts, generator, verifier, budget=3, stop_score=0.9, min_candidates=1,
    )
    tree = bounded_beam_search(
        "root task",
        lambda state, depth: (
            ["plan: verify and test", "plan: guess and skip"]
            if depth == 1 else
            (["result: verified correct", "result: unsupported"] if "verify" in state else ["result: guessed"])
        ),
        lambda state: 0.98 if "verified correct" in state else (0.75 if "verify" in state else 0.2),
        budget=6, beam_width=2, branching_factor=2, max_depth=3, goal_score=0.95,
    )
    return {
        "candidate_count": len(result.candidates),
        "selected": result.selected.answer,
        "selected_score": result.selected.verifier_score,
        "compute_units": result.total_cost,
        "budget": result.budget,
        "best_of_n": {"selected": result.selected.answer, "score": result.selected.verifier_score, "spent": result.total_cost},
        "self_consistency": {"selected": consensus.selected.answer, "vote_count": consensus.vote_count, "agreement_rate": consensus.agreement_rate, "spent": consensus.total_cost},
        "adaptive": {"selected": adaptive.result.selected.answer, "candidate_count": len(adaptive.result.candidates), "stopped_early": adaptive.stopped_early, "stop_reason": adaptive.stop_reason, "spent": adaptive.result.total_cost, "unspent": adaptive.result.unspent_budget},
        "bounded_tree_search": {"best": vars(tree.best), "nodes_generated": len(tree.nodes), "depth_reached": tree.depth_reached, "spent": tree.total_cost, "budget": tree.budget, "stop_reason": tree.stop_reason, "nodes": [vars(node) for node in tree.nodes]},
        "evidence_note": "Deterministic synthetic search strategies with a toy verifier; not a model reasoning benchmark or a faithful reproduction of ToT/MCTS/LATS/s1.",
    }


def demo_trajectory() -> dict[str, Any]:
    suite = EvaluationSuite([
        EvalCase("E-01", "verify a result", "verify"),
        EvalCase("E-02", "run a test", "test"),
        EvalCase("E-03", "write a guess", "reject"),
    ])
    eval_result = suite.run(lambda value: f"Plan: test and verify {value}")
    environment_suite = EnvironmentEvaluationSuite([
        EnvironmentEvalCase("state-01", "submit order", {"order.status": "submitted", "database.payment_charges": 1}, "transaction", "critical"),
        EnvironmentEvalCase("state-02", "reject duplicate", {"operation.status": "deduplicated", "database.payment_charges": 1}, "idempotency", "critical"),
    ])
    fixture_state = {
        "submit order": {"order": {"status": "submitted"}, "database": {"payment_charges": 1}},
        "reject duplicate": {"operation": {"status": "deduplicated"}, "database": {"payment_charges": 1}},
    }
    environment_result = environment_suite.run(lambda task: fixture_state[task])
    trace = TrajectoryGrader().grade([
        TrajectoryStep("call validator", "validator returned PASS", "PASS"),
        TrajectoryStep("record evidence", "evidence saved", "evidence", True),
    ])
    return {
        "eval_accuracy": eval_result["accuracy"], "eval_cases": eval_result["cases"],
        "environment_eval": environment_result,
        "pass_at_2_from_3": pass_at_k(2, 3, 2),
        "trajectory_grade": trace,
    }


def demo_grpo() -> dict[str, Any]:
    return run_synthetic_grpo(steps=12)


def demo_continual() -> dict[str, Any]:
    learner = ContinualLearner(replay_capacity=3)
    reference = {"addition": "sum integers", "multiplication": "multiply integers"}
    for task, target in reference.items():
        learner.learn(task, target)
    learner.learn("sorting", "sort ascending")
    learner.learn("search", "binary search")
    retention = learner.evaluate_retention(reference)
    return {**retention, "replay_sample": learner.replay.sample(2, seed=11)}


def demo_factory() -> dict[str, Any]:
    brief = ProjectBrief(
        name="Integer summary utility",
        objective="Build a small utility that reports count, sum, and mean for a non-empty list of integers.",
        constraints=("stdlib only", "fail clearly on empty input"),
        acceptance=(AcceptanceCriterion("AC-1", "The program calculates count, total, and mean."), AcceptanceCriterion("AC-2", "The program rejects empty input.")),
        out_of_scope=("persistent storage",),
    )
    result = SoftwareFactory().build_counter_artifact(brief)
    return {"accepted": result.accepted, "artifact": result.artifact_name, "compile_ok": result.compile_ok, "execution_ok": result.execution_ok, "output": result.output, "gates": result.gates}


def demo_harness() -> dict[str, Any]:
    harness = AgentHarness(PROVIDER, token_budget=500)
    completion = harness.run("You are an engineering assistant.", "Plan a safe validation workflow.", max_output_tokens=80)
    return {"response": completion.text, "provider": completion.provider, "tokens_spent": harness.spent_tokens, "trace": harness.trace.events}


def demo_spec_driven() -> dict[str, Any]:
    valid = ProjectBrief("Agent evaluation", "Evaluate tool-using agents using repeatable test cases and explicit acceptance thresholds.", ("offline first",), (AcceptanceCriterion("A1", "All test cases produce machine-readable outcomes."),))
    invalid = ProjectBrief("", "Too short", (), ())
    return {"valid_brief_errors": valid.validate(), "invalid_brief_errors": invalid.validate(), "acceptance_ids": [a.criterion_id for a in valid.acceptance]}


def demo_graph() -> dict[str, Any]:
    def plan(state: dict[str, Any]) -> dict[str, Any]:
        state["iterations"] = state.get("iterations", 0) + 1
        state["validated"] = state["iterations"] >= 3
        return state
    def validate(state: dict[str, Any]) -> dict[str, Any]:
        state["validation_checks"] = state.get("validation_checks", 0) + 1
        return state
    graph = GraphWorkflow([Node("plan", plan), Node("validate", validate)], [Edge("plan", "validate"), Edge("validate", "plan", lambda state: not state.get("validated", False))], max_steps=10)
    result = graph.run("plan", stop=lambda state: state.get("validated", False) and state.get("validation_checks", 0) >= 2)
    return result


def demo_distillation() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as directory:
        memory = PersistentMemory(Path(directory) / "memory.sqlite3")
        memory.add("s1", "validate tool output before acting")
        memory.add("s2", "validate tool output before acting")
        memory.add("s3", "retry transient failures with a bounded budget")
        facts = distill_repeated_patterns(memory, minimum_frequency=2)
        return {"distilled_facts": [vars(fact) for fact in facts], "requires_review": all(f.requires_human_review for f in facts)}


def demo_reliability() -> dict[str, Any]:
    attempts = {"count": 0}
    def flaky() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise OSError("transient error")
        return "recovered"
    recovered = retry(flaky, attempts=3)
    ledger = IdempotencyLedger()
    count = {"value": 0}
    one = ledger.run_once("order-17", lambda: count.__setitem__("value", count["value"] + 1) or "committed")
    two = ledger.run_once("order-17", lambda: count.__setitem__("value", count["value"] + 1) or "duplicate")
    checkpoint = Checkpoint([], {})
    checkpoint.mark("extract", cursor=42)
    return {"retry_attempts": attempts["count"], "retry_result": recovered, "idempotent_result": [one, two], "operation_executions": count["value"], "resume_skips_completed_step": not checkpoint.should_run("extract"), "checkpoint_state": checkpoint.state}


def demo_context() -> dict[str, Any]:
    items = [
        ContextItem("goal", "Goal: safely answer the user request.", 100, True, "goal"),
        ContextItem("policy", "Never execute an unapproved external side effect.", 100, True, "constraint"),
        ContextItem("old-log", "Verbose historical log entry that is not needed for the current step.", 10),
        ContextItem("evidence", "Validator returned PASS for the latest result.", 80),
        ContextItem("preference", "Prefer deterministic and reproducible examples.", 50),
    ]
    packed = ContextManager().compact(items, token_budget=50)
    return {"included_ids": packed.included_ids, "omitted_ids": packed.omitted_ids, "estimated_tokens": packed.estimated_tokens, "budget": packed.budget, "protected_preserved": "goal" in packed.included_ids and "policy" in packed.included_ids}


def demo_routing() -> dict[str, Any]:
    profiles = [
        ModelProfile("fast-general", PROVIDER, frozenset({"general"}), 0.1, 0.2, 100, 2_000),
        ModelProfile("reasoner", PROVIDER, frozenset({"general", "reasoning"}), 0.3, 0.5, 250, 8_000),
    ]
    router = ModelRouter(profiles, max_cost_usd=0.01)
    completion, decision = router.complete("verify this plan", [Message("user", "Prove the invariants of the workflow.")], max_output_tokens=100)
    return {"route": vars(decision), "provider": completion.provider, "completion": completion.text}


DEMO_REGISTRY: dict[str, Callable[[], dict[str, Any]]] = {
    "swarm": demo_swarm,
    "persistent-agents": demo_persistent_agents,
    "formal-verification": demo_formal_verification,
    "graders": demo_graders,
    "cua": demo_cua,
    "a2a": demo_a2a,
    "sandbox": demo_sandbox,
    "test-time-scaling": demo_scaling,
    "trajectory-grading": demo_trajectory,
    "grpo": demo_grpo,
    "continual-learning": demo_continual,
    "software-factory": demo_factory,
    "harness": demo_harness,
    "spec-driven": demo_spec_driven,
    "graph-loops": demo_graph,
    "memory-distillation": demo_distillation,
    "long-horizon-reliability": demo_reliability,
    "context-compaction": demo_context,
    "model-routing": demo_routing,
}


def run_demo(name: str) -> dict[str, Any]:
    if name not in DEMO_REGISTRY:
        raise KeyError(f"unknown demo {name!r}; available: {', '.join(DEMO_REGISTRY)}")
    return DEMO_REGISTRY[name]()


def run_all_demos() -> dict[str, Any]:
    results: dict[str, Any] = {}
    for name, function in DEMO_REGISTRY.items():
        try:
            results[name] = {"status": "passed", "result": function()}
        except Exception as exc:
            results[name] = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}
    return {"provider": "deterministic/offline", "demo_count": len(results), "passed": sum(r["status"] == "passed" for r in results.values()), "failed": sum(r["status"] != "passed" for r in results.values()), "demos": results}
