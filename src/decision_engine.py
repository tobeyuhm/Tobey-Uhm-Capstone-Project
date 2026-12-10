"""The two-part recommendation as explicit rules.

New for the capstone. Part 1 (`investment_action`) applies Project 1's initiate / watch-defer /
do-not-initiate rule and Project 2's JOBY trigger to the integrated numbers. Part 2
(`system_use`) scores the system against evidence criteria and proposes APPROVE / REVISE /
DEFER / REJECT. Both are proposals: the analyst's recorded decision lives in
config/recommendation.json, and tests/test_decision_engine.py fails if the two disagree
without a written reason.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATION_SUMMARY = ROOT / "outputs" / "validation" / "validation_summary.json"
LOCKED_RESULT = ROOT / "outputs" / "validation" / "locked_changed_input_result.json"

ACTIONS = ("INITIATE A LIMITED CONDITIONAL POSITION", "DEFER INVESTMENT PENDING MILESTONES", "EXCLUDE JOBY")
SYSTEM_USE = ("APPROVE", "REVISE", "DEFER", "REJECT")


def investment_action(result: dict, integ: dict) -> dict:
    elig, fwd = result["eligibility"], result["corporate"]["forward"]
    scen, shared = result["corporate"]["scenarios"], result["shared"]
    sat = result["portfolio"]["satellite"]
    reserve = result["portfolio"]["reserve_usd_m"]
    cap = shared["mandate_issuer_cap"]
    failed = [t for t in elig["tests"] if not t["passed"]]
    if elig["exclude_reasons"]:
        action, weight = "EXCLUDE JOBY", 0.0
        why = ["Exclusion condition met: " + "; ".join(elig["exclude_reasons"]) + "."]
    elif elig["eligible"]:
        size_cap = sat["max_size_within_bear_budget"]
        weight = min(cap, size_cap if size_cap is not None else cap)
        weight = int(weight * 100) / 100                       # whole percent, rounded down
        action = "INITIATE A LIMITED CONDITIONAL POSITION" if weight > 0 else "DEFER INVESTMENT PENDING MILESTONES"
        why = [f"All four eligibility tests pass. Size = the smaller of the {cap:.0%} issuer cap and the "
               f"bear-loss budget ({sat['bear_loss_budget']:.0%} of the reserve / {fwd['bear_cumulative_loss']:.0%} bear loss)."]
    else:
        action, weight = "DEFER INVESTMENT PENDING MILESTONES", 0.0
        why = [f"Eligibility test {t['id']} fails: {t['test']} ({t['evidence']})." for t in failed]
    integrated = result["portfolio"]["comparison"]["integrated"]
    hist = result["portfolio"]["comparison"]["historical"]
    drivers = [
        f"Price ${fwd['price']:.2f} is above the bull-case value ${scen['bull']['value_per_share']:.2f}; "
        f"base ${scen['base']['value_per_share']:.2f}, bear ${scen['bear']['value_per_share']:.2f}.",
        f"Forward expected return {shared['joby_mu_forward']:.1%} a year over {fwd['horizon_years']:g} years, "
        f"against a trailing 36-month mean of {shared['joby_mu_historical']:.1%} and an objective of {shared['objective_return']:.1%}.",
        f"Probability of loss on these scenarios {fwd['probability_of_loss']:.0%}; bear-case loss {fwd['bear_cumulative_loss']:.0%}.",
        f"Issuer cap passed to the mandate: {shared['issuer_cap_passed']:.0%} (mandate limit {cap:.0%}).",
    ]
    if integrated["feasible"] and hist["feasible"]:
        drivers.append(f"Optimizer JOBY weight: {hist['joby_weight']:.0%} on the trailing mean, "
                       f"{integrated['joby_weight']:.0%} integrated.")
    triggers = [
        {"monitor": "FAA type certificate", "trigger": "Issued, stated in a filing, validated by the evidence guard and approved by the analyst",
         "effect": "Eligibility test E1 passes; probability set moves to CERTIFIED; re-run the system"},
        {"monitor": "JOBY price", "trigger": f"At or below ${elig['initiate_price_threshold']:.2f} (75% of base value) with E1 passed",
         "effect": "E2 passes; with E3 and E4, DEFER becomes INITIATE (limited)"},
        {"monitor": "Forward return", "trigger": f"Price at or below ${_price_for(fwd, shared['objective_return']):.2f} on today's scenario values "
                                                  f"(forward return reaches the {shared['objective_return']:.1%} objective)",
         "effect": "E4 passes"},
        {"monitor": "Liquidity runway (conditional financing excluded)",
         "trigger": f"Below {integ['gate']['min_runway_months']} months (today {result['corporate']['liquidity']['binding_runway_months']:.1f})",
         "effect": "DEFER becomes EXCLUDE"},
        {"monitor": "Certification deadline", "trigger": f"No type certificate by {integ['gate']['type_certificate_deadline']}",
         "effect": "DEFER becomes EXCLUDE (Project 1 delay trigger)"},
        {"monitor": "Paid eVTOL service", "trigger": "Two reported quarters of fare-paying eVTOL passenger revenue with fleet, hours and fare disclosed",
         "effect": "Replace the judgment drivers in the operating plan and re-value"},
    ]
    return {"action": action, "joby_weight": weight, "joby_usd_m": weight * reserve, "why": why, "drivers": drivers,
            "reversal_triggers": triggers,
            "hypothetical": result["hypothetical_evidence"],
            "conditions": ("Hold 0% JOBY. Keep it on the watch list and re-run this system at each 10-Q/10-K "
                           "and at every December rebalance." if weight == 0 else
                           f"Fund {weight:.0%} of the reserve from ACWI and AGG pro rata; stop-review if any trigger fires.")}


def _price_for(fwd, hurdle):
    return fwd["expected_terminal_price"] / (1 + hurdle) ** fwd["horizon_years"]


def robustness(run_system, grid_probs=None, horizons=(1, 2, 3, 5)) -> dict:
    """Does the action survive other probability sets and horizons? Bull probability 0-100%."""
    cells, base_action = [], None
    for pb in [x / 10 for x in range(0, 11)]:
        rest = 1 - pb
        probs = {"bull": pb, "bear": rest * 0.35 / 0.80, "base": rest * 0.45 / 0.80}
        for h in horizons:
            r = run_system({"probabilities": probs, "horizon_years": h})
            cells.append({"p_bull": pb, "horizon": h, "mu_forward": r["shared"]["joby_mu_forward"],
                          "action": r["decision"]["action"], "joby_weight": r["decision"]["joby_weight"]})
    base_action = run_system()["decision"]["action"]
    same = sum(c["action"] == base_action for c in cells)
    objective = run_system()["shared"]["objective_return"]
    return {"cells": cells, "base_action": base_action, "share_same_action": same / len(cells),
            "share_mu_above_objective": sum(c["mu_forward"] >= objective for c in cells) / len(cells),
            "max_mu_forward": max(c["mu_forward"] for c in cells), "min_mu_forward": min(c["mu_forward"] for c in cells)}


def _load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def system_use(gate: dict, summary: dict | None = None, locked: dict | None = None) -> dict:
    """Propose APPROVE / REVISE / DEFER / REJECT from recorded evidence, with the rule stated.

    REJECT  - a reused engine no longer reproduces its Project 1 / Project 2 answer, or tests fail.
    DEFER   - the action is not robust to the judgment inputs (it flips inside the tested grid).
    REVISE  - the engines and the action hold, but required evidence is incomplete.
    APPROVE - every criterion is met. Approval is for the bounded use named in the memo.
    """
    summary = summary if summary is not None else _load(VALIDATION_SUMMARY)
    locked = locked if locked is not None else _load(LOCKED_RESULT)
    s = summary or {}
    crit = [
        {"id": "U1", "criterion": "Reused engines reproduce Project 1 ($0.34 base) and Project 2 (BIL 85% / ACWI 15%)",
         "met": s.get("regression_ok"), "evidence": s.get("regression_note", "not yet run: python tools/run_validation.py"), "fatal": True},
        {"id": "U2", "criterion": "All unit and integration tests pass", "met": s.get("tests_ok"),
         "evidence": s.get("tests_note", "not yet run"), "fatal": True},
        {"id": "U3", "criterion": "Cross-component tests behave as specified", "met": s.get("cross_ok"),
         "evidence": s.get("cross_note", "not yet run"), "fatal": True},
        {"id": "U4", "criterion": "Action unchanged across the probability and horizon grid",
         "met": (s.get("robust_share") == 1.0) if "robust_share" in s else None,
         "evidence": (f"{s['robust_share']:.0%} of {s.get('robust_cells', '?')} cells keep the action" if "robust_share" in s else "not yet run"),
         "robustness": True},
        {"id": "U5", "criterion": "A real AI evidence run is recorded and passes the guards",
         "met": gate.get("evidence_state") != "UNVERIFIED" and gate.get("run_id") is not None,
         "evidence": (f"run {gate.get('run_id')} ({gate.get('run_mode')}, {gate.get('run_model')})" if gate.get("run_id")
                      else "no run recorded: evidence state UNVERIFIED, gates closed")},
        {"id": "U6", "criterion": "Human review of flagged AI items is complete",
         "met": gate.get("run_id") is not None and not gate.get("pending_human_review"),
         "evidence": (f"{len(gate.get('pending_human_review', []))} item(s) awaiting review" if gate.get("run_id") else "no run to review")},
        {"id": "U7", "criterion": "Locked Changed-Input Record complete (prediction committed before the run)",
         "met": bool(locked and locked.get("prediction_commit")),
         "evidence": (f"prediction commit {locked['prediction_commit'][:7]}, run {locked.get('run_utc')}" if locked and locked.get("prediction_commit")
                      else "prediction not yet committed; experiment not run")},
    ]
    fatal_fail = [c for c in crit if c.get("fatal") and c["met"] is False]
    not_run = [c for c in crit if c["met"] is None]
    robust_fail = [c for c in crit if c.get("robustness") and c["met"] is False]
    incomplete = [c for c in crit if c["met"] is False and not c.get("fatal") and not c.get("robustness")]
    if fatal_fail:
        decision, why = "REJECT", "A reused engine or a test fails: " + ", ".join(c["id"] for c in fatal_fail)
    elif robust_fail:
        decision, why = "DEFER", "The action changes inside the tested range of judgment inputs (U4)."
    elif incomplete or not_run:
        ids = ", ".join(c["id"] for c in incomplete + not_run)
        decision, why = "REVISE", f"The engines and the action hold, but required evidence is incomplete: {ids}."
    else:
        decision, why = "APPROVE", "Every criterion is met. Approval covers the bounded use only."
    return {"decision": decision, "why": why, "criteria": crit,
            "scope": "Screening and capping a single-company (JOBY) position in the Meridian reserve. "
                     "Not approved for setting the core allocation: Project 2 rejected the optimizer for that use."}
