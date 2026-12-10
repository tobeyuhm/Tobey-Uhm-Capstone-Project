"""Joby's financial condition from reported figures: revenue mix, burn, runway, funding, dilution.

New for the capstone. Everything here is arithmetic on the reported numbers in
data/corporate/joby_inputs_2026-11-30.json and on the statement rows Project 1's engine
produces; no figure is typed into this file.
"""
from __future__ import annotations


def revenue_composition(corporate: dict) -> dict:
    """Blade passenger revenue vs other revenue vs proprietary eVTOL passenger revenue."""
    out = {}
    for key, label in (("q3_2026_actual", "Q3 2026"), ("ytd_actual", "Nine months 2026")):
        a = corporate[key]
        total = a["revenue"]
        evtol = a.get("evtol_passenger_revenue", 0.0)
        out[key] = {
            "label": label, "total": total,
            "blade_passenger": a["passenger_revenue_blade"], "other": a["other_revenue"], "evtol_passenger": evtol,
            "blade_share": a["passenger_revenue_blade"] / total, "other_share": a["other_revenue"] / total,
            "evtol_share": evtol / total,
            "reconciles": abs(a["passenger_revenue_blade"] + a["other_revenue"] + evtol - total) < 0.002,
        }
    return out


def liquidity(corporate: dict, base_rows: list[dict], counted_conditional: dict | None = None,
              min_runway_months: float = 12.0) -> dict:
    """Runway in months under two burn measures, before and after committed uses.

    Burn A (reported): Q3 2026 net cash used in operations + capex, per month.
    Burn B (modelled): FY2027 cash need from the base-case statements, per month - Project 1's measure.
    Conditional sources (Toyota tranche, ATM capacity) count only if `counted_conditional`
    names them, which happens only through a validated and human-approved evidence item.
    """
    liq = corporate["liquidity"]
    q3 = corporate["q3_2026_actual"]
    cash = corporate["opening_balance_sheet"]["cash_and_short_term_investments"]
    if cash < 0:
        raise ValueError("Cash and short-term investments cannot be negative")
    committed = sum(liq["committed_uses"].values())
    counted = {k: v for k, v in (counted_conditional or {}).items() if k in liq["conditional_sources"]}
    burn_reported = (q3["net_cash_used_in_operating_activities"] + q3["capex"]) / 3
    fy27 = next(r for r in base_rows if r["year"] == 2027)
    stub = base_rows[0]
    burn_modelled = (stub["cash"] - fy27["cash_before_funding"]) / 12
    if burn_reported <= 0 or burn_modelled <= 0:
        raise ValueError("Cash burn must be positive for a runway to be defined")
    available = cash - committed + sum(counted.values())
    runway = {
        "reported_burn_before_committed": cash / burn_reported,
        "reported_burn": available / burn_reported,
        "modelled_burn_before_committed": cash / burn_modelled,
        "modelled_burn": available / burn_modelled,
    }
    binding = min(runway["reported_burn"], runway["modelled_burn"])
    guide = liq["h2_2026_cash_use_guidance"]
    q4_implied = [guide[0] - _q3_cash_use(corporate), guide[1] - _q3_cash_use(corporate)]
    q4_model_cash_use = -(stub["cfo"] - stub["capex"]) - corporate_sbc_q(corporate)
    return {
        "cash_and_short_term_investments": cash,
        "committed_uses": dict(liq["committed_uses"]), "committed_total": committed,
        "conditional_sources": dict(liq["conditional_sources"]),
        "conditional_counted": counted, "conditional_excluded_total":
            sum(v for k, v in liq["conditional_sources"].items() if k not in counted),
        "available_liquidity": available,
        "burn_reported_per_month": burn_reported, "burn_modelled_per_month": burn_modelled,
        "runway_months": runway, "binding_runway_months": binding,
        "min_runway_months": min_runway_months, "runway_ok": binding >= min_runway_months,
        "q3_cash_use_excl_financing": _q3_cash_use(corporate),
        "q4_cash_use_implied_by_guidance": q4_implied,
        "q4_cash_use_modelled": q4_model_cash_use,
        "q4_model_within_guidance": q4_implied[0] - 25 <= q4_model_cash_use <= q4_implied[1] + 25,
    }


def _q3_cash_use(corporate):
    q3 = corporate["q3_2026_actual"]
    return q3["net_cash_used_in_operating_activities"] + q3["capex"]


def corporate_sbc_q(corporate):
    """Quarterly stock-based compensation: a non-cash cost the model treats as an economic cost."""
    return corporate["q3_2026_actual"]["stock_based_compensation"]


def funding_and_dilution(corporate: dict, scenario_values: dict) -> dict:
    """External equity the linked statements require, and what it does to the share count.

    These raises are shown for liquidity and dilution only. They are NOT deducted again from
    value per share: the negative FCFF they fund is already inside enterprise value (Project 1's
    no-double-count rule).
    """
    od = corporate["other_drivers"]
    price = corporate["market"]["share_price"]["value"]
    issue_price = price * (1 - od["equity_issue_discount_to_price"])
    basic = corporate["share_count"]["basic_shares_outstanding"]
    out = {"issue_price": issue_price, "minimum_liquidity": od["minimum_liquidity"], "scenarios": {}}
    for name, s in scenario_values.items():
        first = next((r["label"] for r in s["rows"] if r["equity_raise"] > 0), None)
        out["scenarios"][name] = {
            "external_equity_needed": s["external_equity_needed"],
            "first_raise_period": first,
            "new_shares": s["ending_shares"] - basic,
            "share_count_growth": s["share_count_growth"],
            "existing_holder_ownership_after": basic / s["ending_shares"],
        }
    return out
