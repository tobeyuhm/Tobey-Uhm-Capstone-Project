"""The integration layer: corporate outputs -> portfolio inputs -> one committee result.

New for the capstone. Three things cross between the components here, each checked:

  1. Treasury 10-year yield (portfolio data, Project 2's point-in-time rule) -> risk-free rate in
     the corporate CAPM/WACC (Project 1 used a number typed in from a 10-Q note).
  2. Scenario values (corporate) -> forward expected annual return and downside for JOBY ->
     `mu_override_pct` in Project 2's `run_decision` (replacing the trailing 36-month mean).
  3. Eligibility gate (Project 1's initiate rule, fed by validated AI evidence and the liquidity
     runway) -> JOBY's issuer cap in the mandate (8% if eligible, 0% if not).

`run_system` is the only entry point the app, analysis.py, locked_test.py and the tests use.
"""
from __future__ import annotations

import copy
from datetime import date

from joby import model as M
from p2 import mandate as MAND
from p2 import pipeline as P

from . import corporate_model as C
from . import decision_engine as DE
from . import portfolio_model as PM
from . import scenarios as S
from . import valuation as VAL
from .data_loader import InterfaceError, check_dates, load_all

DEFAULT_CONTROLS = {
    "probabilities": None,          # None -> the set selected by the evidence state
    "horizon_years": None,          # None -> integration.json
    "base_delay_years": 0,          # extra delay applied to the base case (locked changed input)
    "fleet_multiplier": 1.0,        # applied to every scenario
    "fare_multiplier": 1.0,         # revenue per flight hour, every scenario
    "beta": None, "equity_risk_premium": None,
    "use_forward_return": True,     # False -> the optimizer sees the trailing mean (Project 2 behaviour)
    "evidence_state_override": None,  # hypothetical what-if only; always labelled in the output
    "issuer_limit": None, "cpi_pct": None, "window_months": None, "acwi_shift_pts": 0.0,
}


def shared_risk_free(curve, decision_date: str, lag: int, max_age_days: int) -> dict:
    """Interface 1: the 10-year Treasury yield known on the decision date, with a staleness check."""
    if curve is None:
        raise InterfaceError("Shared input missing: no Treasury curve, so the corporate discount rate cannot be set.")
    reading = curve.value_known_on(decision_date, lag)
    age = (date.fromisoformat(decision_date) - date.fromisoformat(reading["observation_date"])).days
    if age > max_age_days:
        raise InterfaceError(f"Shared input stale: latest Treasury observation {reading['observation_date']} is "
                             f"{age} days before the decision date (limit {max_age_days}).")
    y10 = reading["y10_pct"]
    if not 0 < y10 < 25:
        raise InterfaceError(f"Shared input out of range: 10-year yield {y10}% (units must be percent).")
    return {"risk_free_rate": y10 / 100, "observation_date": reading["observation_date"], "age_days": age,
            "y10_pct": y10, "y3m_pct": reading["y3m_pct"]}


def check_price(corporate: dict, prices, mandate: dict, tol: float) -> dict:
    """Interface check: the price in the valuation is the price series the optimizer uses."""
    month = mandate["last_price_month"]
    series = prices.series.get("JOBY")
    value = series[prices.months.index(month)] if series and month in prices.months else None
    if value is None:
        raise InterfaceError(f"Shared input missing: no JOBY month-end price for {month}.")
    p = corporate["market"]["share_price"]["value"]
    if abs(p / value - 1) > tol:
        raise InterfaceError(f"Price mismatch: valuation uses ${p:.2f}, portfolio data has ${value:.2f} for {month}.")
    return {"valuation_price": p, "portfolio_price": value, "month": month}


def eligibility(gate: dict, fwd: dict, scen: dict, liq: dict, objective: float, rules: dict, decision_date: str) -> dict:
    """Interface 3: Project 1's initiate rule as explicit tests. All must pass for JOBY to be eligible."""
    base_value = scen["base"]["value_per_share"]
    price = fwd["price"]
    threshold = rules["initiate_price_to_base_value_max"] * base_value
    tests = [
        {"id": "E1", "test": "FAA type certificate issued (validated, human-approved evidence)",
         "passed": bool(gate["type_certificate_issued"]),
         "evidence": f"evidence state {gate['evidence_state']}"},
        {"id": "E2", "test": f"Price at or below {rules['initiate_price_to_base_value_max']:.0%} of base value",
         "passed": price <= threshold + 1e-12,
         "evidence": f"price ${price:.2f} vs threshold ${threshold:.2f} (base value ${base_value:.2f})"},
        {"id": "E3", "test": f"Liquidity runway at least {rules['min_runway_months']} months, conditional financing excluded",
         "passed": bool(liq["runway_ok"]),
         "evidence": f"{liq['binding_runway_months']:.1f} months after committed uses"},
        {"id": "E4", "test": "Forward expected return at least the mandate objective",
         "passed": fwd["expected_annual_return"] >= objective,
         "evidence": f"{fwd['expected_annual_return']:.1%} a year vs {objective:.1%}"},
    ]
    exclude_reasons = []
    if scen["bull"]["value_per_share"] <= 0:
        exclude_reasons.append("bull-case value is $0")
    if not liq["runway_ok"]:
        exclude_reasons.append(f"runway {liq['binding_runway_months']:.1f} months is below {rules['min_runway_months']}")
    if decision_date > rules["type_certificate_deadline"] and not gate["type_certificate_issued"]:
        exclude_reasons.append(f"no type certificate by {rules['type_certificate_deadline']}")
    eligible = all(t["passed"] for t in tests)
    return {"tests": tests, "eligible": eligible, "exclude_reasons": exclude_reasons,
            "initiate_price_threshold": threshold}


def run_system(controls: dict | None = None, gate: dict | None = None, frozen: dict | None = None,
               detail: bool = False) -> dict:
    """Run both components end to end and return every number the committee sees."""
    ctl = {**DEFAULT_CONTROLS, **(controls or {})}
    unknown = set(ctl) - set(DEFAULT_CONTROLS)
    if unknown:
        raise ValueError(f"Unknown control(s): {sorted(unknown)}")
    data = frozen or load_all()
    corporate = copy.deepcopy(data["corporate"])
    mandate, prices, curve, integ = data["mandate"], data["prices"], data["curve"], data["integration"]
    tol = integ["tolerances"]
    dates = check_dates(corporate, mandate, integ)
    decision_date = dates["decision_date"]

    # ---- interface 1: shared risk-free rate
    rf = shared_risk_free(curve, decision_date, mandate["signal"]["lag_business_days"], tol["curve_max_age_days"])
    stored = corporate["market"]["risk_free_rate"]["value"]
    if stored is None or abs(stored - rf["risk_free_rate"]) > tol["risk_free_abs"]:
        raise InterfaceError(f"Risk-free rate mismatch: corporate file has {stored}, Treasury curve gives "
                             f"{rf['risk_free_rate']:.4f} ({rf['observation_date']}). Re-freeze the corporate input.")
    corporate["market"]["risk_free_rate"]["value"] = rf["risk_free_rate"]
    if ctl["beta"] is not None:
        if not 0.2 <= ctl["beta"] <= 4:
            raise ValueError("Beta must be between 0.2 and 4")
        corporate["market"]["beta"]["value"] = float(ctl["beta"])
    if ctl["equity_risk_premium"] is not None:
        if not 0.01 <= ctl["equity_risk_premium"] <= 0.12:
            raise ValueError("Equity risk premium must be between 1% and 12%")
        corporate["market"]["equity_risk_premium"]["value"] = float(ctl["equity_risk_premium"])
    price_check = check_price(corporate, prices, mandate, tol["price_rel"])

    # ---- corporate component
    specs = copy.deepcopy(integ["scenarios"])
    if not isinstance(ctl["base_delay_years"], int) or not 0 <= ctl["base_delay_years"] <= 2:
        raise ValueError("Base-case delay must be 0, 1 or 2 years")
    specs["base"]["delay_years"] += ctl["base_delay_years"]
    if ctl["base_delay_years"]:
        specs["base"]["label"] += f" (delayed {ctl['base_delay_years']} year)"
    for spec in specs.values():
        spec["fleet_multiplier"] = spec.get("fleet_multiplier", 1.0) * float(ctl["fleet_multiplier"])
        spec["revenue_per_hour_multiplier"] = float(ctl["fare_multiplier"])
    scen = VAL.scenario_table(corporate, specs)
    gate = copy.deepcopy(gate) if gate is not None else _stored_gate()
    hypothetical = False
    if ctl["evidence_state_override"]:
        state = ctl["evidence_state_override"]
        if state not in ("PRE_CERT", "CERTIFIED", "PAID_SERVICE"):
            raise ValueError("Evidence state override must be PRE_CERT, CERTIFIED or PAID_SERVICE")
        hypothetical = state != gate["evidence_state"]
        gate.update(evidence_state=state, type_certificate_issued=state != "PRE_CERT",
                    paid_evtol_service=state == "PAID_SERVICE")
        gate["basis"] = [f"HYPOTHETICAL what-if: evidence state set to {state} by the user, not by evidence."]
    prob_state = "PRE_CERT" if gate["evidence_state"] == "UNVERIFIED" else gate["evidence_state"]
    probs = S.check_probabilities(ctl["probabilities"] or integ["probability_sets"][prob_state])
    horizon = float(ctl["horizon_years"] or integ["convergence_horizon_years"])
    price = corporate["market"]["share_price"]["value"]
    ke = scen["base"]["cost_of_equity"]
    fwd = VAL.forward_return({n: scen[n]["model_value_per_share"] for n in S.NAMES}, probs, price, ke, horizon)
    liq = C.liquidity(corporate, scen["base"]["rows"], None, integ["gate"]["min_runway_months"])
    dilution = C.funding_and_dilution(corporate, scen)
    revenue = C.revenue_composition(corporate)

    # ---- interface 3: eligibility gate -> issuer cap
    p2_overrides = {}
    if ctl["cpi_pct"] is not None:
        p2_overrides["cpi_pct"] = float(ctl["cpi_pct"])
    if ctl["window_months"] is not None:
        p2_overrides["window_months"] = int(ctl["window_months"])
    if ctl["acwi_shift_pts"]:
        p2_overrides["mu_shift_pts"] = {"ACWI": float(ctl["acwi_shift_pts"])}
    cfg_eff = P.effective_config(mandate, {**P.DEFAULTS, **p2_overrides})
    objective = MAND.objective_return(cfg_eff)
    elig = eligibility(gate, fwd, scen, liq, objective, integ["gate"], decision_date)
    mandate_cap = mandate["limits"]["issuer_limit"] if ctl["issuer_limit"] is None else float(ctl["issuer_limit"])
    if not 0 <= mandate_cap <= 1:
        raise ValueError("Issuer limit must be between 0% and 100%")
    cap = mandate_cap if elig["eligible"] else integ["gate"]["issuer_cap_when_ineligible"]

    # ---- investment component (Project 2's run_decision, unchanged)
    mu_fwd_pct = fwd["expected_annual_return"] * 100
    mu_bear_pct = fwd["scenarios"]["bear"]["annualised_return"] * 100
    runs = {
        "historical": P.run_decision(mandate, prices, curve, {**p2_overrides, "issuer_limit": mandate_cap}),
        "integrated": P.run_decision(mandate, prices, curve, {
            **p2_overrides, "issuer_limit": cap,
            **({"mu_override_pct": {"JOBY": mu_fwd_pct}} if ctl["use_forward_return"] else {})}),
        "ex_joby": P.run_decision(mandate, prices, curve, {**p2_overrides, "exclude": ["JOBY"]}),
        "adverse": P.run_decision(mandate, prices, curve, {
            **p2_overrides, "issuer_limit": cap, "mu_override_pct": {"JOBY": mu_bear_pct}}),
    }
    hist = runs["historical"]["estimates"].get("JOBY")
    if hist is None:
        raise InterfaceError("JOBY has no full estimation window; the historical comparison cannot be made.")
    portfolios = PM.comparison(runs, cfg_eff, fwd, mandate)
    satellite = PM.satellite_analysis(cfg_eff, prices, runs["historical"], fwd, integ["satellite"],
                                      {"historical": hist["mu"], "forward": fwd["expected_annual_return"],
                                       "bear": fwd["scenarios"]["bear"]["annualised_return"]})
    binding = PM.binding_constraints(mandate, prices, curve, runs["integrated"], p2_overrides, cap,
                                     mu_fwd_pct if ctl["use_forward_return"] else None) if detail else None

    result = {
        "decision_date": decision_date, "information_cutoff": integ["information_cutoff"],
        "balance_sheet_date": corporate["balance_sheet_date"], "controls": ctl,
        "controls_changed": {k: v for k, v in ctl.items() if v != DEFAULT_CONTROLS[k]},
        "hypothetical_evidence": hypothetical,
        "interfaces": {"risk_free": rf, "price": price_check, "dates": dates,
                       "return_convention": "annual arithmetic expected return, decimal; forward = annualised expected terminal value"},
        "corporate": {"price": price, "cost_of_equity": ke, "wacc": scen["base"]["wacc"],
                      "scenarios": scen, "probabilities": probs, "probability_state": prob_state,
                      "forward": fwd, "liquidity": liq, "dilution": dilution, "revenue": revenue,
                      "beta": corporate["market"]["beta"]["value"],
                      "equity_risk_premium": corporate["market"]["equity_risk_premium"]["value"]},
        "evidence_gate": gate, "eligibility": elig,
        "shared": {"joby_mu_historical": hist["mu"], "joby_vol_historical": hist["vol"],
                   "joby_mu_forward": fwd["expected_annual_return"],
                   "joby_mu_passed": fwd["expected_annual_return"] if ctl["use_forward_return"] else hist["mu"],
                   "mandate_issuer_cap": mandate_cap, "issuer_cap_passed": cap, "objective_return": objective},
        "portfolio": {"runs": runs, "comparison": portfolios, "satellite": satellite, "binding": binding,
                      "reserve_usd_m": mandate["reserve_usd_m"],
                      "annual_payout_usd_m": 4 * mandate["quarterly_distribution_usd_m"]},
    }
    result["decision"] = DE.investment_action(result, integ)
    return result


def _stored_gate():
    from . import ai_evidence
    return ai_evidence.current_gate()
