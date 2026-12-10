"""Run the validation experiments and keep the actual output.

    python tools/run_validation.py

Writes to outputs/validation/:
  test_output.txt          the unittest run, verbatim
  cross_component.md/.json one row per cross-component test: purpose, input, expected, actual, pass/fail
  validation_summary.json  what src/decision_engine.system_use reads (criteria U1-U4)
It never runs the locked changed-input experiment.
"""
import copy
import io
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from joby import model as M                                    # noqa: E402
from p2 import pipeline as P                                   # noqa: E402
from p2.data import TreasuryCurve                              # noqa: E402
from src import ai_validation as V                             # noqa: E402
from src import decision_engine as DE                          # noqa: E402
from src import integration as I                               # noqa: E402
from src import portfolio_model as PM                          # noqa: E402
from src.data_loader import SOURCE_PACKET, load_all, load_json, load_p2_frozen   # noqa: E402

OUT = ROOT / "outputs" / "validation"
CLOSED = {"evidence_state": "UNVERIFIED", "type_certificate_issued": False, "paid_evtol_service": False,
          "conditional_financing_usd_m": {}, "basis": [], "pending_human_review": [], "run_id": None}


def run_tests():
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    text = stream.getvalue()
    (OUT / "test_output.txt").write_text(
        f"python -m unittest discover -s tests -v\nPython {sys.version.split()[0]} | "
        f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}\n\n{text}", encoding="utf-8")
    return result.testsRun, len(result.failures) + len(result.errors)


def regression():
    p1 = M.value(M.load_inputs(M.P1_INPUTS))["value_per_share"]
    f = load_p2_frozen()
    run = P.run_decision(f["mandate"], f["prices"], f["curve"], {})
    w = {t: round(x, 2) for t, x in run["portfolios"]["constrained"]["weights"].items() if x > 1e-9}
    mu = run["estimates"]["JOBY"]["mu"]
    ok = abs(p1 - 0.3351) < 0.0005 and w == {"BIL": 0.85, "ACWI": 0.15} and abs(mu - 0.2268) < 0.00005
    return ok, (f"Project 1 base value ${p1:.4f} (expected $0.34); Project 2 constrained {w} "
                f"(expected BIL 0.85 / ACWI 0.15); JOBY trailing mean {mu:.2%} (expected 22.68%)")


def cross_component(data):
    rows = []

    def case(cid, purpose, inputs, expected, fn, interpretation):
        try:
            actual, passed = fn()
        except Exception as error:                              # a test that crashes is a failed test
            actual, passed = f"UNEXPECTED {type(error).__name__}: {error}", False
        rows.append({"id": cid, "purpose": purpose, "inputs": inputs, "expected": expected, "actual": actual,
                     "result": "PASS" if passed else "FAIL", "interpretation": interpretation})

    def stops(mutate, needle):
        def fn():
            d = {**data, "corporate": copy.deepcopy(data["corporate"]), "mandate": copy.deepcopy(data["mandate"])}
            mutate(d)
            try:
                I.run_system(gate=CLOSED, frozen=d)
            except Exception as error:
                return f"Run stopped: {error}", needle.lower() in str(error).lower()
            return "Run completed (no error raised)", False
        return fn

    base = I.run_system(gate=CLOSED, frozen=data)
    sat = base["portfolio"]["satellite"]["views"]
    h8 = next(m for m in sat["historical"]["rows"] if abs(m["size"] - 0.08) < 1e-9)
    f8 = next(m for m in sat["forward"]["rows"] if abs(m["size"] - 0.08) < 1e-9)
    sh = base["shared"]
    case("X1a", "Contradiction: the portfolio side likes JOBY on its trailing mean; the corporate side says the price is above the bull value.",
         f"Trailing 36-month mean {sh['joby_mu_historical']:.2%}; price ${base['corporate']['price']:.2f}; bull value "
         f"${base['corporate']['scenarios']['bull']['value_per_share']:.2f}; 8% JOBY on the policy core",
         "The mandate checker passes the 8% position on the trailing mean; the integrated system must not fund it.",
         lambda: (f"Trailing mean: 8% position {h8['verdict']} (net {h8['net_return']:.2%}). Forward return {sh['joby_mu_forward']:.2%}: "
                  f"same position {f8['verdict']} (net {f8['net_return']:.2%}, 95% loss {f8['loss_95']:.2%}). Cap passed {sh['issuer_cap_passed']:.0%}; "
                  f"action {base['decision']['action']} at {base['decision']['joby_weight']:.0%}.",
                  h8["passed"] and not f8["passed"] and sh["issuer_cap_passed"] == 0 and base["decision"]["joby_weight"] == 0),
         "The rule checker alone would let $8M into JOBY. The corporate input turns the same position into a mandate failure and the gate sets the cap to 0%.")

    def replay():
        rp = PM.replay_gate(data["mandate"], data["prices"], data["curve"])
        ch = rp["rebalances_changed"]
        ok = rp["joby_held_as_run"] == ["2024-12"] and len(ch) == 1 and not ch[0]["gated_feasible"]
        return (f"As run: JOBY held at {rp['joby_held_as_run']} (${ch[0]['joby_usd_m_as_run']:.1f}M). Gated: no feasible mix at "
                f"{ch[0]['rebalance']} -> STOP, benchmark held; 2025 return {ch[0]['as_run_return']:.1%} as run vs {ch[0]['gated_return']:.1%} gated; "
                f"holdout {rp['as_run']['annual_return']:.2%} vs {rp['gated']['annual_return']:.2%} a year.", ok)
    case("X1b", "Contradiction in history: did Project 2's process ever buy JOBY on the trailing mean, and what does the gate do there?",
         "Walk-forward 2012-01 to 2026-11, December rebalances; gate = no FAA type certificate at any date, so cap 0%",
         "The December 2024 purchase is blocked; if no other mix passes, the system reports a STOP instead of inventing one.",
         replay, "In December 2024 the optimizer needed JOBY's trailing mean to meet the 6.5% objective at all. Without it the honest answer was 'no feasible portfolio'.")
    case("X2a", "Shared input failure: risk-free rate in the valuation differs from the Treasury curve the portfolio uses.",
         "Corporate risk-free set to 4.20% (Project 1's value); curve says 4.94%", "Run stops with a mismatch message.",
         stops(lambda d: d["corporate"]["market"]["risk_free_rate"].__setitem__("value", 0.042), "Risk-free rate mismatch"),
         "A 74 bp gap in the discount rate would move every scenario value; the two components may not use different rates silently.")
    case("X2b", "Shared input failure: stale Treasury curve.", "Curve truncated at 2026-10-30 for a 2026-11-30 decision",
         "Run stops: stale.", stops(lambda d: d.__setitem__("curve", TreasuryCurve([r for r in d["curve"].rows if r[0].isoformat() <= "2026-10-30"])), "stale"),
         "A month-old yield is not 'known at the decision date'.")
    case("X2c", "Shared input failure: Treasury curve missing.", "curve = None", "Run stops: missing.",
         stops(lambda d: d.__setitem__("curve", None), "missing"), "No discount rate, no valuation, no forward return - the system does not fall back to a default.")
    case("X3a", "Interface: decision dates must agree across components.", "Corporate valuation date 2026-09-01, mandate 2026-11-30",
         "Run stops: dates disagree.", stops(lambda d: d["corporate"].__setitem__("valuation_date", "2026-09-01"), "Decision dates disagree"),
         "Prevents Project 1's September valuation being paired with November prices.")
    case("X3b", "Interface: stale financial statements.", "Balance sheet dated 2026-06-30 (153 days old)",
         "Run stops: stale.", stops(lambda d: d["corporate"].__setitem__("balance_sheet_date", "2026-06-30"), "stale"),
         "Cash burned since June would be missed.")
    case("X4", "Interface: the valuation price must be the price series the optimizer uses.", "Valuation price $6.69 vs month-end $4.02",
         "Run stops: price mismatch.", stops(lambda d: d["corporate"]["market"]["share_price"].__setitem__("value", 6.69), "Price mismatch"),
         "A forward return computed against the wrong price would be passed to the optimizer as if it were current.")

    def bad_probs():
        try:
            I.run_system({"probabilities": {"bear": 0.6, "base": 0.6, "bull": 0.2}}, gate=CLOSED, frozen=data)
        except Exception as error:
            return f"Run stopped: {error}", "sum to 100%" in str(error)
        return "Run completed", False
    case("X5", "Invalid scenario probabilities.", "bear 60% / base 60% / bull 20%", "Run stops.", bad_probs,
         "An expected value built on probabilities that sum to 140% is not an expected value.")

    def unsupported_ai():
        packet = load_json(SOURCE_PACKET)
        fake = {"claims": [{"claim": "The FAA has issued Joby's type certificate.",
                            "evidence_quote": "The FAA issued our type certificate in October 2026.", "source_id": "E01",
                            "source_date": "2026-11-05", "classification": "COMPLETED_MILESTONE",
                            "gate_topic": "faa_type_certificate_issued", "amount_usd_m": None,
                            "financial_relevance": "Would open the eligibility gate.", "uncertainty": "low",
                            "conflicting_evidence": None, "review_status": "accept"}]}
        v = V.validate_response(json.dumps(fake), packet)
        gate = {**CLOSED, **V.derive_gate(v, {"dispositions": {"0": {"decision": "approve"}}}), "run_id": None}
        r = I.run_system(gate=gate, frozen=data)
        guards = sorted({g["guard"] for g in v["items"][0]["guards"]})
        return (f"Item {v['items'][0]['status']} by {guards}; evidence state {gate['evidence_state']}; E1 "
                f"{'pass' if r['eligibility']['tests'][0]['passed'] else 'FAIL'}; cap {r['shared']['issuer_cap_passed']:.0%}",
                v["items"][0]["status"] == "REJECT" and not r["eligibility"]["tests"][0]["passed"])
    case("X6", "Unsupported AI evidence (synthetic test input, not a model reply): a fabricated quote says the type certificate was issued.",
         "One item, quote not in the source, even with a human 'approve' recorded", "Guard rejects it; the gate stays closed; cap stays 0%.",
         unsupported_ai, "A hallucinated milestone cannot reach the eligibility test, with or without a careless approval.")

    def runway():
        d = {**data, "corporate": copy.deepcopy(data["corporate"])}
        d["corporate"]["liquidity"]["committed_uses"]["hypothetical_extra_use"] = 600.0
        r = I.run_system(gate=CLOSED, frozen=d)
        return (f"Runway {r['corporate']['liquidity']['binding_runway_months']:.1f} months; action {r['decision']['action']}",
                r["decision"]["action"] == "EXCLUDE JOBY")
    case("X7", "Corporate downside reaches the action: runway below 12 months.", "A further $600M committed use of cash (hypothetical)",
         "Action changes from DEFER to EXCLUDE.", runway, "The liquidity trigger from Project 1 is live in the integrated decision.")

    def infeasible():
        r = I.run_system({"acwi_shift_pts": -12.0}, gate=CLOSED, frozen=data)
        p = r["portfolio"]["comparison"]["integrated"]
        return (f"feasible={p['feasible']}; verdict {p['verdict']}; best return inside the hard rules {p['max_net_return']:.2%}",
                not p["feasible"] and not p["weights"])
    case("X8", "Infeasible mandate.", "ACWI expected return 12 points lower", "Reported as NO FEASIBLE MIX; no constraint relaxed.",
         infeasible, "The system says the mandate cannot be met rather than manufacturing a compliant portfolio.")
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_all()
    n, bad = run_tests()
    reg_ok, reg_note = regression()
    rows = cross_component(data)
    rb = DE.robustness(lambda c=None: I.run_system(c, gate=CLOSED, frozen=data))
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    summary = {
        "generated_utc": stamp, "python": sys.version.split()[0],
        "regression_ok": reg_ok, "regression_note": reg_note,
        "tests_ok": bad == 0, "tests_run": n, "tests_failed": bad,
        "tests_note": f"{n} tests run, {bad} failed or errored ({stamp}); outputs/validation/test_output.txt",
        "cross_ok": all(r["result"] == "PASS" for r in rows),
        "cross_note": f"{sum(r['result'] == 'PASS' for r in rows)} of {len(rows)} cross-component tests behave as specified",
        "robust_share": rb["share_same_action"], "robust_cells": len(rb["cells"]),
        "robust_mu_range": [rb["min_mu_forward"], rb["max_mu_forward"]],
    }
    (OUT / "validation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (OUT / "cross_component.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    md = ["# Cross-component tests - executed output", "",
          f"Generated by `python tools/run_validation.py` on {stamp} (Python {summary['python']}). "
          "Evidence gate held closed (UNVERIFIED) so the tests do not depend on an AI run.", "",
          "| ID | Purpose | Inputs | Expected | Actual | Result | Financial interpretation |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| " + " | ".join(str(r[k]).replace("|", "/") for k in
                                    ("id", "purpose", "inputs", "expected", "actual", "result", "interpretation")) + " |")
    (OUT / "cross_component.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    for r in rows:
        print(r["id"], r["result"], "-", r["actual"][:150])
    sys.exit(0 if (bad == 0 and reg_ok and summary["cross_ok"]) else 1)


if __name__ == "__main__":
    main()
