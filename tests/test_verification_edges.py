import unittest

from agentlab.verification import Invariant, verify_state_invariants, verify_contract


class VerificationEdgeTests(unittest.TestCase):
    def test_state_limit_is_explicit_not_a_false_proof(self):
        result = verify_state_invariants(0, lambda state: [("inc", state + 1)], [Invariant("nonnegative", lambda state: state >= 0, "nonnegative")], max_states=3)
        self.assertFalse(result.passed)
        self.assertIn("STATE_LIMIT_REACHED", result.counterexample)

    def test_custom_state_key_supports_unhashable_states(self):
        result = verify_state_invariants(
            {"n": 0}, lambda state: [("inc", {"n": 1})] if state["n"] == 0 else [],
            [Invariant("bounded", lambda state: state["n"] <= 1, "bounded")],
            state_key=lambda state: state["n"],
        )
        self.assertTrue(result.passed)
        self.assertEqual(result.visited_states, 2)

    def test_predicate_exception_is_reported_as_failed_check(self):
        result = verify_state_invariants(0, lambda _state: [], [Invariant("broken", lambda _state: 1 / 0 == 1, "broken")])
        self.assertFalse(result.passed)
        self.assertIn("ZeroDivisionError", result.detail)

    def test_transition_exception_is_reported(self):
        result = verify_state_invariants(0, lambda _state: (_ for _ in ()).throw(RuntimeError("no transition")), [])
        self.assertFalse(result.passed)
        self.assertIn("no transition", result.detail)

    def test_contract_reports_non_assertion_exception(self):
        result = verify_contract("contract", lambda: (_ for _ in ()).throw(ValueError("bad value")))
        self.assertFalse(result.passed)
        self.assertIn("ValueError", result.detail)


if __name__ == "__main__":
    unittest.main()
