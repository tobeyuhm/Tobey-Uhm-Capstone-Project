"""Integration and cross-component tests: the shared inputs, the contradiction, the failures."""
import copy
import unittest

from p2.data import TreasuryCurve
from src import integration as I
from src import portfolio_model as PM
from src import scenarios as S
from src import valuation as VAL
from src.data_loader import InterfaceError, load_all


def fresh():
    d = load_all()
    return {**d, "corporate": copy.deepcopy(d["corporate"]), "mandate": copy.deepcopy(d["mandate"]),
            "integration": copy.deepcopy(d["integration"])}


class ForwardReturnMath(unittest.TestCase):
    def test_known_answer(self):
        # V = 0 / 5 / 20, p = .5 / .3 / .2, k_e = 10%, T = 2, P0 = 10
        f = VAL.forward_return({"bear": -3.0, "base": 5.0, "bull": 20.0}, {"bear": 0.5, "base": 0.3, "bull": 0.2}, 10.0, 0.10, 2)
        self.assertAlmostEqual(f["expected_terminal_price"], (0.3 * 5 + 0.2 * 20) * 1.21, places=9)      # 6.655
        self.assertAlmostEqual(f["expected_annual_return"], (6.655 / 10) ** 0.5 - 1, places=9)
        self.assertAlmostEqual(f["scenarios"]["bull"]["annualised_return"], (24.2 / 10) ** 0.5 - 1, places=9)
        self.assertEqual(f["scenarios"]["bear"]["cumulative_return"], -1.0)
        self.assertAlmostEqual(f["probability_of_loss"], 0.8)

    def test_not_the_average_of_scenario_returns(self):
        f = VAL.forward_return({"bear": 0.0, "base": 5.0, "bull": 20.0}, {"bear": 0.5, "base": 0.3, "bull": 0.2}, 10.0, 0.10, 2)
        naive = sum(s["probability"] * s["annualised_return"] for s in f["scenarios"].values())
        self.assertNotAlmostEqual(f["expected_annual_return"], naive, places=3)

    def test_price_at_value_earns_cost_of_equity(self):
        f = VAL.forward_return({"bear": 4.0, "base": 4.0, "bull": 4.0}, {"bear": 0.2, "base": 0.5, "bull": 0.3}, 4.0, 0.139, 3)
        self.assertAlmostEqual(f["expected_annual_return"], 0.139, places=9)

    def test_invalid_probabilities(self):
        for bad in ({"bear": 0.5, "base": 0.5, "bull": 0.5}, {"bear": -0.1, "base": 0.6, "bull": 0.5},
                    {"bear": 0.5, "base": 0.5}, {"bear": float("nan"), "base": 0.5, "bull": 0.5}):
            with self.assertRaises(S.ScenarioError):
                VAL.forward_return({"bear": 0, "base": 1, "bull": 2}, bad, 4.0, 0.1, 3)

    def test_missing_value_and_bad_horizon(self):
        p = {"bear": 0.35, "base": 0.45, "bull": 0.20}
        with self.assertRaises(S.ScenarioError):
            VAL.forward_return({"bear": 0, "base": None, "bull": 2}, p, 4.0, 0.1, 3)
        with self.assertRaises(S.ScenarioError):
            VAL.forward_return({"bear": 0, "base": 1, "bull": 2}, p, 4.0, 0.1, 0)
        with self.assertRaises(S.ScenarioError):
            VAL.forward_return({"bear": 0, "base": 1, "bull": 2}, p, 0.0, 0.1, 3)


class PassThrough(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_all()
        cls.base = I.run_system(frozen=cls.data)

    def test_forward_return_is_what_the_optimizer_received(self):
        r = self.base
        self.assertAlmostEqual(r["portfolio"]["runs"]["integrated"]["estimates"]["JOBY"]["mu"],
                               r["corporate"]["forward"]["expected_annual_return"], places=12)
        self.assertNotAlmostEqual(r["shared"]["joby_mu_forward"], r["shared"]["joby_mu_historical"], places=2)

    def test_gate_sets_the_issuer_cap(self):
        self.assertFalse(self.base["eligibility"]["eligible"])
        self.assertEqual(self.base["portfolio"]["runs"]["integrated"]["issuer_limit"], 0.0)
        self.assertEqual(self.base["portfolio"]["runs"]["historical"]["issuer_limit"], 0.08)

    def test_risk_free_comes_from_the_curve(self):
        rf = self.base["interfaces"]["risk_free"]
        self.assertEqual(rf["observation_date"], "2026-11-27")
        self.assertAlmostEqual(self.base["corporate"]["cost_of_equity"], rf["risk_free_rate"] + 1.8 * 0.05, places=9)

    def test_corporate_change_flows_to_the_portfolio_input(self):
        # One change at the start of the pipeline (fleet +30%) must move value, forward return and the passed input.
        up = I.run_system({"fleet_multiplier": 1.3}, frozen=self.data)
        self.assertGreater(up["corporate"]["scenarios"]["base"]["model_value_per_share"],
                           self.base["corporate"]["scenarios"]["base"]["model_value_per_share"])
        self.assertGreater(up["shared"]["joby_mu_forward"], self.base["shared"]["joby_mu_forward"])
        self.assertAlmostEqual(up["portfolio"]["runs"]["integrated"]["estimates"]["JOBY"]["mu"],
                               up["shared"]["joby_mu_forward"], places=12)

    def test_forward_switch_off_restores_project2_behaviour(self):
        r = I.run_system({"use_forward_return": False}, frozen=self.data)
        self.assertAlmostEqual(r["portfolio"]["runs"]["integrated"]["estimates"]["JOBY"]["mu"],
                               r["shared"]["joby_mu_historical"], places=12)

    def test_unknown_control_refused(self):
        with self.assertRaises(ValueError):
            I.run_system({"joby_weight": 0.08}, frozen=self.data)


class CrossComponent(unittest.TestCase):
    """X1 contradiction between the components; X2-X6 failures of inputs they share."""

    @classmethod
    def setUpClass(cls):
        cls.data = load_all()
        cls.base = I.run_system(frozen=cls.data)

    def test_x1_contradiction_trailing_mean_vs_fundamentals(self):
        r = self.base
        # The portfolio side, on its own inputs, sees JOBY clearing the 6.5% objective ...
        self.assertGreater(r["shared"]["joby_mu_historical"], r["shared"]["objective_return"])
        # ... and its rule checker passes an 8% position on the policy core.
        hist8 = next(m for m in r["portfolio"]["satellite"]["views"]["historical"]["rows"] if abs(m["size"] - 0.08) < 1e-9)
        self.assertTrue(hist8["passed"])
        # The corporate side says the price is above even the bull value.
        self.assertGreater(r["corporate"]["price"], r["corporate"]["scenarios"]["bull"]["value_per_share"])
        # Resolution: forward return is negative, the same 8% position now fails the mandate, and the cap is 0%.
        self.assertLess(r["shared"]["joby_mu_forward"], 0)
        fwd8 = next(m for m in r["portfolio"]["satellite"]["views"]["forward"]["rows"] if abs(m["size"] - 0.08) < 1e-9)
        self.assertFalse(fwd8["passed"])
        self.assertEqual(r["shared"]["issuer_cap_passed"], 0.0)
        self.assertEqual(r["decision"]["joby_weight"], 0.0)

    def test_x1_replay_blocks_the_december_2024_purchase(self):
        rp = PM.replay_gate(self.data["mandate"], self.data["prices"], self.data["curve"])
        self.assertEqual(rp["joby_held_as_run"], ["2024-12"])
        change = rp["rebalances_changed"][0]
        self.assertAlmostEqual(change["joby_usd_m_as_run"], 5.0)
        self.assertFalse(change["gated_feasible"])          # without JOBY no mix passed: reported as a STOP
        self.assertNotIn("JOBY", change["gated_weights"])

    def test_x2_shared_risk_free_mismatch_stops_the_run(self):
        d = fresh()
        d["corporate"]["market"]["risk_free_rate"]["value"] = 0.042      # Project 1's stale 4.20%
        with self.assertRaisesRegex(InterfaceError, "Risk-free rate mismatch"):
            I.run_system(frozen=d)

    def test_x2_stale_or_missing_curve_stops_the_run(self):
        d = fresh()
        d["curve"] = TreasuryCurve([row for row in d["curve"].rows if row[0].isoformat() <= "2026-10-30"])
        with self.assertRaisesRegex(InterfaceError, "stale"):
            I.run_system(frozen=d)
        d["curve"] = None
        with self.assertRaisesRegex(InterfaceError, "missing"):
            I.run_system(frozen=d)

    def test_x3_decision_dates_must_agree(self):
        d = fresh()
        d["corporate"]["valuation_date"] = "2026-09-01"
        with self.assertRaisesRegex(InterfaceError, "Decision dates disagree"):
            I.run_system(frozen=d)

    def test_x3_stale_balance_sheet(self):
        d = fresh()
        d["corporate"]["balance_sheet_date"] = "2026-06-30"
        with self.assertRaisesRegex(InterfaceError, "stale"):
            I.run_system(frozen=d)

    def test_x4_price_must_match_the_price_series(self):
        d = fresh()
        d["corporate"]["market"]["share_price"]["value"] = 6.69          # Project 1's September price
        with self.assertRaisesRegex(InterfaceError, "Price mismatch"):
            I.run_system(frozen=d)

    def test_x5_invalid_probabilities_stop_the_run(self):
        with self.assertRaises(S.ScenarioError):
            I.run_system({"probabilities": {"bear": 0.6, "base": 0.6, "bull": 0.2}}, frozen=self.data)

    def test_x6_short_runway_changes_the_action_to_exclude(self):
        d = fresh()
        d["corporate"]["liquidity"]["committed_uses"]["hypothetical_extra_use"] = 600.0
        r = I.run_system(frozen=d)
        self.assertFalse(r["corporate"]["liquidity"]["runway_ok"])
        self.assertEqual(r["decision"]["action"], "EXCLUDE JOBY")


if __name__ == "__main__":
    unittest.main()
