"""Corporate component: Project 1 regression, the capstone repair, and the financial-condition arithmetic."""
import copy
import unittest

from joby import model as M
from src import corporate_model as C
from src import scenarios as S
from src import valuation as VAL
from src.data_loader import load_all


class Project1Regression(unittest.TestCase):
    """The reused engine must still give Project 1's answers from Project 1's own input file."""

    @classmethod
    def setUpClass(cls):
        cls.p1 = M.load_inputs(M.P1_INPUTS)

    def test_base_value_is_34_cents(self):
        self.assertAlmostEqual(M.value(self.p1)["value_per_share"], 0.3351, places=3)

    def test_upside_and_downside(self):
        self.assertAlmostEqual(M.value(M.accelerated_execution(self.p1))["value_per_share"], 3.82, places=2)
        self.assertAlmostEqual(M.value(M.delayed_certification(self.p1))["value_per_share"], -5.60, places=2)

    def test_wacc(self):
        self.assertAlmostEqual(M.compute_wacc(self.p1)["wacc"], 0.1273, places=4)


class CapstoneRepair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load_all()["corporate"]

    def test_stub_is_one_quarter(self):
        rows = M.run_statements(self.c)
        self.assertEqual(rows[0]["label"], "2026 Q4")
        self.assertEqual(rows[0]["fraction"], 0.25)
        # Q4 revenue = FY2026 plan minus nine-month actual
        self.assertAlmostEqual(rows[0]["revenue"], 137.5 - 117.974, places=3)

    def test_balance_sheet_balances_every_period(self):
        for r in M.run_statements(self.c):
            self.assertLess(abs(r["balance_gap"]), 0.01)

    def test_bad_stub_fraction_refused(self):
        bad = copy.deepcopy(self.c)
        bad["stub_fraction"] = 1.5
        with self.assertRaises(M.ModelInputError):
            M.run_statements(bad)

    def test_four_value_path_still_refused(self):
        bad = copy.deepcopy(self.c)
        bad["operating_plan"]["capex"] = [160.0, 300.0, 380.0, 460.0]
        with self.assertRaises(M.ModelInputError):
            M.value(bad)


class FinancialCondition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load_all()["corporate"]
        cls.scen = VAL.scenario_table(cls.c, load_all()["integration"]["scenarios"])

    def test_revenue_split_reconciles_and_evtol_is_zero(self):
        rev = C.revenue_composition(self.c)
        for period in rev.values():
            self.assertTrue(period["reconciles"])
            self.assertEqual(period["evtol_passenger"], 0.0)
        self.assertAlmostEqual(rev["q3_2026_actual"]["blade_share"], 53.225 / 55.089, places=6)

    def test_cash_ties_to_components(self):
        liq = self.c["liquidity"]
        self.assertAlmostEqual(liq["cash_and_cash_equivalents"] + liq["short_term_investments"],
                               self.c["opening_balance_sheet"]["cash_and_short_term_investments"], places=3)

    def test_runway_hand_calculation(self):
        liq = C.liquidity(self.c, self.scen["base"]["rows"])
        burn = (168.637 + 24.740) / 3
        self.assertAlmostEqual(liq["burn_reported_per_month"], burn, places=6)
        self.assertAlmostEqual(liq["runway_months"]["reported_burn"], (2197.866 - 450.0) / burn, places=6)
        self.assertEqual(liq["conditional_counted"], {})
        self.assertAlmostEqual(liq["conditional_excluded_total"], 870.0)

    def test_modelled_q4_cash_use_near_guidance(self):
        self.assertTrue(C.liquidity(self.c, self.scen["base"]["rows"])["q4_model_within_guidance"])

    def test_negative_cash_refused(self):
        bad = copy.deepcopy(self.c)
        bad["opening_balance_sheet"]["cash_and_short_term_investments"] = -1.0
        with self.assertRaises(ValueError):
            C.liquidity(bad, self.scen["base"]["rows"])

    def test_scenario_order_and_floor(self):
        s = self.scen
        self.assertLess(s["bear"]["model_value_per_share"], s["base"]["model_value_per_share"])
        self.assertLess(s["base"]["model_value_per_share"], s["bull"]["model_value_per_share"])
        self.assertEqual(s["bear"]["value_per_share"], 0.0)

    def test_dilution_not_double_counted(self):
        # Value per share divides by today's diluted shares, not by the post-raise count.
        base = self.scen["base"]
        self.assertAlmostEqual(base["model_value_per_share"], base["equity_value"] / base["diluted_shares"], places=9)
        self.assertGreater(base["ending_shares"], base["diluted_shares"])

    def test_scenario_spec_validation(self):
        with self.assertRaises(S.ScenarioError):
            S.build(self.c, {"delay_years": 9})
        with self.assertRaises(S.ScenarioError):
            S.build(self.c, {"delay_years": 0, "fleet_multiplier": 0})


if __name__ == "__main__":
    unittest.main()
