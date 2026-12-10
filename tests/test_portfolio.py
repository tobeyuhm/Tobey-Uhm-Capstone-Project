"""Investment component: Project 2 regression, mandate reporting, satellite arithmetic."""
import unittest

from p2 import pipeline as P
from src import integration as I
from src.data_loader import load_all, load_p2_frozen


class Project2Regression(unittest.TestCase):
    """The reused engine must still give Project 2's answer from Project 2's own frozen files."""

    @classmethod
    def setUpClass(cls):
        f = load_p2_frozen()
        cls.p2run = P.run_decision(f["mandate"], f["prices"], f["curve"], {})

    def test_constrained_portfolio(self):
        w = {t: round(x, 2) for t, x in self.p2run["portfolios"]["constrained"]["weights"].items() if x > 1e-9}
        self.assertEqual(w, {"BIL": 0.85, "ACWI": 0.15})

    def test_joby_trailing_mean_was_22_68(self):
        self.assertAlmostEqual(self.p2run["estimates"]["JOBY"]["mu"], 0.2268, places=4)

    def test_decision_date(self):
        self.assertEqual(self.p2run["decision_date"], "2026-10-30")


class CurrentRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_all()
        cls.r = I.run_system(frozen=cls.data, detail=True)

    def test_weights_sum_and_dollars(self):
        for p in self.r["portfolio"]["comparison"].values():
            self.assertAlmostEqual(sum(p["weights"].values()), 1.0, places=9)
            self.assertAlmostEqual(sum(p["dollars_usd_m"].values()), 100.0, places=6)

    def test_payout_coverage(self):
        p = self.r["portfolio"]["comparison"]["integrated"]
        self.assertAlmostEqual(p["payout_coverage_years"], p["reserve_weight"] * 100 / 3.0, places=9)

    def test_infeasible_mandate_is_reported_not_relaxed(self):
        r = I.run_system({"acwi_shift_pts": -12.0}, frozen=self.data)
        p = r["portfolio"]["comparison"]["integrated"]
        self.assertFalse(p["feasible"])
        self.assertEqual(p["verdict"], "NO FEASIBLE MIX")
        self.assertEqual(p["weights"], {})
        self.assertLess(p["max_net_return"], 0.065)

    def test_return_objective_is_the_binding_constraint(self):
        b = {row["constraint"][:2]: row["binding"] for row in self.r["portfolio"]["binding"]}
        self.assertEqual(b, {"O1": True, "M3": False, "M5": False, "R1": False})

    def test_satellite_funding_keeps_reserve_and_sums(self):
        for view in self.r["portfolio"]["satellite"]["views"].values():
            for m in view["rows"]:
                self.assertAlmostEqual(sum(m["weights"].values()), 1.0, places=9)
                self.assertAlmostEqual(m["reserve_weight"], 0.05, places=9)

    def test_bear_loss_of_cap_sized_position(self):
        rows = self.r["portfolio"]["satellite"]["views"]["forward"]["rows"]
        eight = next(m for m in rows if abs(m["size"] - 0.08) < 1e-9)
        self.assertAlmostEqual(eight["joby_bear_loss_usd_m"], 8.0, places=6)
        self.assertFalse(eight["within_bear_loss_budget"])


if __name__ == "__main__":
    unittest.main()
