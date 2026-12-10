"""Scenario valuation, the market cross-check and the forward return passed to the portfolio.

New for the capstone; every per-share value comes from Project 1's `joby.model.value`.

Return conventions (used everywhere, stated once):
* Scenario value per share V_s is today's intrinsic value (FCFF/WACC), floored at $0.
* If the price converges to value over T years, the scenario price at T is V_s x (1 + k_e)^T,
  where k_e is the CAPM cost of equity (a correctly priced share then earns k_e).
* Scenario return (annualised, compound): r_s = (V_s (1 + k_e)^T / P0)^(1/T) - 1.
* Probability-weighted expected terminal price: E[P_T] = sum_s p_s V_s (1 + k_e)^T.
* Forward expected return passed to the optimizer: mu = (E[P_T] / P0)^(1/T) - 1.
  This is the annual ARITHMETIC expected return consistent with the expected terminal value
  (E[W_T] = (1 + mu)^T for independent years), which is the convention Project 2's
  mean x 12 estimates use. It is not the probability-weighted average of the r_s.
"""
from __future__ import annotations

from joby import model as M

from . import scenarios as S


def scenario_table(corporate: dict, specs: dict) -> dict:
    out = {}
    for name in S.NAMES:
        inputs = S.build(corporate, specs[name])
        v = M.value(inputs)
        rows = v["rows"]
        first_pos = next((r["year"] for r in rows if r["fcff"] > 0), None)
        raise_total = sum(r["equity_raise"] for r in rows)
        rev2030 = next(r for r in rows if r["year"] == 2030)
        out[name] = {
            "label": specs[name]["label"],
            "model_value_per_share": v["value_per_share"],
            "value_per_share": max(0.0, v["value_per_share"]),
            "enterprise_value": v["enterprise_value"],
            "equity_value": v["bridge"]["equity_value"],
            "diluted_shares": v["bridge"]["diluted_shares"]["total"],
            "wacc": v["wacc"],
            "cost_of_equity": v["wacc_detail"]["cost_of_equity"],
            "revenue_2030": rev2030["revenue"],
            "evtol_revenue_2030": rev2030["evtol_revenue"],
            "services_revenue_2030": rev2030["services_revenue"],
            "ebit_2030": rev2030["ebit"],
            "first_positive_fcff_year": first_pos,
            "external_equity_needed": raise_total,
            "ending_shares": rows[-1]["shares_outstanding"],
            "share_count_growth": rows[-1]["shares_outstanding"] / corporate["share_count"]["basic_shares_outstanding"] - 1,
            "pv_explicit_fcff": v["pv_explicit_fcff"],
            "pv_terminal_value": v["pv_terminal_value"],
            "bridge": {k: val for k, val in v["bridge"].items() if k != "diluted_shares"},
            "rows": rows,
        }
    return out


def forward_return(values: dict, probs: dict, price: float, cost_of_equity: float, horizon: float) -> dict:
    """Probability-weighted forward return and downside measures for JOBY (see module docstring)."""
    probs = S.check_probabilities(probs)
    if price is None or price <= 0:
        raise S.ScenarioError("Share price must be positive")
    if not 0.5 <= horizon <= 10:
        raise S.ScenarioError("Convergence horizon must be between 0.5 and 10 years")
    if any(values.get(n) is None for n in S.NAMES):
        raise S.ScenarioError("A scenario value is missing; the forward return cannot be computed")
    growth = (1 + cost_of_equity) ** horizon
    per = {}
    for n in S.NAMES:
        terminal = max(0.0, values[n]) * growth
        cumulative = terminal / price - 1
        per[n] = {"value_per_share": max(0.0, values[n]), "terminal_price": terminal,
                  "cumulative_return": cumulative,
                  "annualised_return": (terminal / price) ** (1 / horizon) - 1,
                  "probability": probs[n]}
    expected_terminal = sum(probs[n] * per[n]["terminal_price"] for n in S.NAMES)
    expected_value_today = sum(probs[n] * per[n]["value_per_share"] for n in S.NAMES)
    mu = (expected_terminal / price) ** (1 / horizon) - 1
    prob_loss = sum(probs[n] for n in S.NAMES if per[n]["cumulative_return"] < 0)
    return {
        "price": price, "horizon_years": horizon, "cost_of_equity": cost_of_equity, "scenarios": per,
        "expected_value_per_share_today": expected_value_today,
        "expected_terminal_price": expected_terminal,
        "expected_cumulative_return": expected_terminal / price - 1,
        "expected_annual_return": mu,
        "probability_of_loss": prob_loss,
        "bear_cumulative_loss": -per["bear"]["cumulative_return"],
        "expected_loss_given_loss": (
            -sum(probs[n] * per[n]["cumulative_return"] for n in S.NAMES if per[n]["cumulative_return"] < 0) / prob_loss
            if prob_loss else 0.0),
        # Prices at which the forward return would equal a hurdle (same probabilities and horizon).
        "breakeven_price_zero_return": expected_terminal,
        "breakeven_price_cost_of_equity": expected_value_today,
    }


def price_for_return(fwd: dict, hurdle: float) -> float:
    """Price at which the forward expected annual return equals `hurdle`."""
    return fwd["expected_terminal_price"] / (1 + hurdle) ** fwd["horizon_years"]


def reverse_dcf(corporate: dict, price: float | None = None) -> dict:
    """Fleet multiplier (all years) at which base-case value per share equals the market price."""
    price = corporate["market"]["share_price"]["value"] if price is None else price

    def val(mult):
        return M.value(M.with_changes(corporate, fleet_multiplier=mult))["value_per_share"]

    lo, hi = 1.0, 6.0
    if val(lo) >= price:
        return {"fleet_multiplier": 1.0, "note": "Base value already at or above the price"}
    if val(hi) < price:
        return {"fleet_multiplier": None, "note": "No fleet multiple up to 6x reaches the price"}
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if val(mid) < price else (lo, mid)
    mult = (lo + hi) / 2
    rows = M.value(M.with_changes(corporate, fleet_multiplier=mult))["rows"]
    fleet_2031 = corporate["operating_plan"]["avg_commercial_fleet"][-1] * mult
    return {"fleet_multiplier": mult, "fleet_2031": fleet_2031,
            "revenue_2030": next(r for r in rows if r["year"] == 2030)["revenue"], "price": price}


def one_way_sensitivity(corporate: dict) -> list[dict]:
    """Base-case value per share (unfloored) for one-at-a-time changes, Project 1's tornado set."""
    import copy
    base = M.value(corporate)["value_per_share"]

    def run(mutate):
        c = copy.deepcopy(corporate)
        mutate(c)
        return M.value(c)["value_per_share"]

    def scen(**kw):
        return M.value(M.with_changes(corporate, **kw))["value_per_share"]

    def set_path(c, path, v):
        node = c
        for k in path[:-1]:
            node = node[k]
        node[path[-1]] = v

    rows = [
        ("Fleet size, all years", "x0.7", scen(fleet_multiplier=0.7), "x1.3", scen(fleet_multiplier=1.3)),
        ("Revenue per flight hour", "x0.8", scen(revenue_per_hour_multiplier=0.8), "x1.2", scen(revenue_per_hour_multiplier=1.2)),
        ("Steady-state gross margin", "35%", run(lambda c: set_path(c, ("convergence", "steady_state_gross_margin"), 0.35)),
         "45%", run(lambda c: set_path(c, ("convergence", "steady_state_gross_margin"), 0.45))),
        ("Beta", "2.2", run(lambda c: set_path(c, ("market", "beta", "value"), 2.2)),
         "1.4", run(lambda c: set_path(c, ("market", "beta", "value"), 1.4))),
        ("Equity risk premium", "6%", run(lambda c: set_path(c, ("market", "equity_risk_premium", "value"), 0.06)),
         "4%", run(lambda c: set_path(c, ("market", "equity_risk_premium", "value"), 0.04))),
        ("Terminal growth", "2%", run(lambda c: set_path(c, ("terminal", "growth"), 0.02)),
         "4%", run(lambda c: set_path(c, ("terminal", "growth"), 0.04))),
    ]
    out = [{"driver": d, "low_label": ll, "low_value": lv, "high_label": hl, "high_value": hv,
            "swing": abs(hv - lv), "base_value": base} for d, ll, lv, hl, hv in rows]
    return sorted(out, key=lambda r: -r["swing"])
