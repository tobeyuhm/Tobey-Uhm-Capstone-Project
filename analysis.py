"""Reproduce the baseline: run the whole system and write the visible executed output.

    python analysis.py

Writes outputs/baseline/visible_output.json, outputs/baseline/report.md and
outputs/scenarios/*.json. It does not run the locked changed-input experiment
(that is locked_test.py, and only after the prediction is committed).
"""
import json
import sys
from pathlib import Path

from src import ai_evidence, decision_engine as DE, integration as I, portfolio_model as PM, report as R, valuation as VAL
from src.data_loader import RECOMMENDATION, load_all, load_json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"


def main():
    data = load_all()
    gate = ai_evidence.current_gate()
    result = I.run_system(gate=gate, frozen=data, detail=True)
    rec = load_json(RECOMMENDATION)
    extras = {
        "replay": PM.replay_gate(data["mandate"], data["prices"], data["curve"]),
        "robustness": DE.robustness(lambda c=None: I.run_system(c, gate=gate, frozen=data)),
        "reverse_dcf": VAL.reverse_dcf(I.copy.deepcopy(result_corporate(data, result))),
        "one_way_sensitivity": VAL.one_way_sensitivity(result_corporate(data, result)),
    }
    system_use = DE.system_use(gate)
    (OUT / "baseline").mkdir(parents=True, exist_ok=True)
    (OUT / "scenarios").mkdir(parents=True, exist_ok=True)
    visible = {"generated_by": "python analysis.py", "python": sys.version.split()[0],
               "result": R.slim(result), "system_use": system_use, "recommendation_of_record": rec}
    (OUT / "baseline" / "visible_output.json").write_text(json.dumps(visible, indent=1, default=str), encoding="utf-8")
    (OUT / "baseline" / "report.md").write_text(R.markdown(result, system_use, rec, extras), encoding="utf-8")
    for name, obj in extras.items():
        (OUT / "scenarios" / f"{name}.json").write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")
    d = result["decision"]
    print(f"Decision date {result['decision_date']}: {d['action']} - JOBY {d['joby_weight']:.0%}; "
          f"system use (engine) {system_use['decision']}; of record {rec['system_use']}")
    print("Wrote outputs/baseline/report.md, outputs/baseline/visible_output.json, outputs/scenarios/*.json")


def result_corporate(data, result):
    """The corporate inputs as run (shared risk-free rate applied)."""
    c = I.copy.deepcopy(data["corporate"])
    c["market"]["risk_free_rate"]["value"] = result["interfaces"]["risk_free"]["risk_free_rate"]
    return c


if __name__ == "__main__":
    main()
