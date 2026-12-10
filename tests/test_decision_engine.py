"""The two-part recommendation: action rule, system-use rule, and agreement with the decision of record."""
import copy
import unittest

from src import decision_engine as DE
from src import integration as I
from src.data_loader import RECOMMENDATION, load_all, load_json

CLOSED = {"evidence_state": "UNVERIFIED", "type_certificate_issued": False, "paid_evtol_service": False,
          "conditional_financing_usd_m": {}, "basis": [], "pending_human_review": [], "run_id": None}
GOOD_SUMMARY = {"regression_ok": True, "tests_ok": True, "cross_ok": True, "robust_share": 1.0, "robust_cells": 44}
DONE_GATE = {**CLOSED, "evidence_state": "PRE_CERT", "run_id": "2026-12-11T00-00-00Z_api", "run_mode": "api", "run_model": "m"}
LOCKED = {"prediction_commit": "abc1234def", "run_utc": "2026-12-11T00:00:00Z"}


class Action(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_all()

    def test_baseline_is_defer_at_zero(self):
        d = I.run_system(gate=CLOSED, frozen=self.data)["decision"]
        self.assertEqual(d["action"], "DEFER INVESTMENT PENDING MILESTONES")
        self.assertEqual((d["joby_weight"], d["joby_usd_m"]), (0.0, 0.0))
        self.assertEqual(len(d["reversal_triggers"]), 6)

    def test_certificate_alone_does_not_initiate(self):
        r = I.run_system({"evidence_state_override": "CERTIFIED"}, gate=CLOSED, frozen=self.data)
        self.assertTrue(r["hypothetical_evidence"])
        self.assertEqual(r["decision"]["action"], "DEFER INVESTMENT PENDING MILESTONES")
        failed = [t["id"] for t in r["eligibility"]["tests"] if not t["passed"]]
        self.assertEqual(failed, ["E2", "E4"])

    def test_initiate_is_reachable_and_sized_by_the_bear_loss_budget(self):
        # Synthetic state: certificate issued and the share trading at 5 cents (below 75% of base value).
        d = {**self.data, "corporate": copy.deepcopy(self.data["corporate"]), "prices": copy.deepcopy(self.data["prices"])}
        d["corporate"]["market"]["share_price"]["value"] = 0.05
        d["prices"].series["JOBY"][-1] = 0.05
        r = I.run_system({"evidence_state_override": "CERTIFIED"}, gate=CLOSED, frozen=d)
        self.assertTrue(r["eligibility"]["eligible"])
        self.assertEqual(r["decision"]["action"], "INITIATE A LIMITED CONDITIONAL POSITION")
        self.assertAlmostEqual(r["decision"]["joby_weight"], 0.03)     # 3% loss budget / 100% bear loss, below the 8% cap
        self.assertEqual(r["shared"]["issuer_cap_passed"], 0.08)

    def test_action_names_are_the_allowed_ones(self):
        self.assertIn(I.run_system(gate=CLOSED, frozen=self.data)["decision"]["action"], DE.ACTIONS)


class SystemUse(unittest.TestCase):
    def test_incomplete_evidence_is_revise(self):
        self.assertEqual(DE.system_use(CLOSED, {}, {})["decision"], "REVISE")
        self.assertEqual(DE.system_use(CLOSED, GOOD_SUMMARY, {})["decision"], "REVISE")

    def test_failed_regression_or_tests_is_reject(self):
        self.assertEqual(DE.system_use(DONE_GATE, {**GOOD_SUMMARY, "regression_ok": False}, LOCKED)["decision"], "REJECT")
        self.assertEqual(DE.system_use(DONE_GATE, {**GOOD_SUMMARY, "tests_ok": False}, LOCKED)["decision"], "REJECT")

    def test_fragile_action_is_defer(self):
        self.assertEqual(DE.system_use(DONE_GATE, {**GOOD_SUMMARY, "robust_share": 0.8}, LOCKED)["decision"], "DEFER")

    def test_everything_met_is_approve(self):
        self.assertEqual(DE.system_use(DONE_GATE, GOOD_SUMMARY, LOCKED)["decision"], "APPROVE")

    def test_pending_human_review_blocks_approval(self):
        gate = {**DONE_GATE, "pending_human_review": [3]}
        self.assertEqual(DE.system_use(gate, GOOD_SUMMARY, LOCKED)["decision"], "REVISE")

    def test_only_the_four_allowed_words(self):
        self.assertIn(DE.system_use(CLOSED)["decision"], DE.SYSTEM_USE)


class DecisionOfRecord(unittest.TestCase):
    """The memo's recommendation must match the engine, or say in writing why it does not."""

    def test_recorded_decision_matches_engine_or_explains(self):
        from src import ai_evidence
        rec = load_json(RECOMMENDATION)
        gate = ai_evidence.current_gate()
        r = I.run_system(gate=gate)
        engine_action, engine_use = r["decision"]["action"], DE.system_use(gate)["decision"]
        self.assertIn(rec["system_use"], DE.SYSTEM_USE)
        if (rec["investment_action"], rec["system_use"]) != (engine_action, engine_use):
            self.assertTrue(rec["difference_reason"].strip(),
                            f"Record says {rec['investment_action']} / {rec['system_use']}; engine says "
                            f"{engine_action} / {engine_use}. Update config/recommendation.json or give the reason.")
        self.assertAlmostEqual(rec["joby_weight"], r["decision"]["joby_weight"] if rec["investment_action"] == engine_action else rec["joby_weight"])


if __name__ == "__main__":
    unittest.main()
