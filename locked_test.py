"""Locked Changed-Input experiment LCI-01. Run ONLY after the prediction is committed and pushed.

    python locked_test.py --check     verify the lock (does not run the experiment)
    python locked_test.py             run it once the lock is verified

Changed input: `base_delay_years` 0 -> 1 - in the base case, FAA certification and the start of
paid eVTOL service slip one year (first paid service 2028 instead of 2027); development spending
runs a year longer. Nothing else changes. The input enters the corporate model first and
reaches the portfolio model through the forward return and the eligibility gate.

The script refuses to run unless docs/locked-changed-input.md
  (1) has the prediction filled in (no "TOBEY:" placeholders left in Part A),
  (2) is committed with no uncommitted edits, and
  (3) that commit is on the GitHub remote.
It records the prediction commit, runs baseline and changed input with the AI component
closed (the evidence gate is read from disk, no model is called), and writes
outputs/validation/locked_changed_input_result.json and .md. It never edits the prediction.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RECORD = ROOT / "docs" / "locked-changed-input.md"
OUT = ROOT / "outputs" / "validation"
EXPERIMENT = {"id": "LCI-01", "control": "base_delay_years", "old": 0, "new": 1,
              "units": "years of delay to FAA certification and first paid eVTOL service in the base case"}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def verify_lock():
    problems = []
    if not RECORD.exists():
        return None, ["docs/locked-changed-input.md is missing."]
    text = RECORD.read_text(encoding="utf-8")
    part_a = text.split("## Part A")[-1].split("## Part B")[0]
    if "TOBEY:" in part_a:
        problems.append("Part A still contains 'TOBEY:' placeholders - write your own prediction first.")
    if git("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
        return None, problems + ["This folder is not a git repository yet (see docs/github-upload.md)."]
    if git("status", "--porcelain", "--", str(RECORD.relative_to(ROOT))).stdout.strip():
        problems.append("docs/locked-changed-input.md has uncommitted changes - commit it.")
    sha = git("log", "-1", "--format=%H", "--", str(RECORD.relative_to(ROOT))).stdout.strip()
    if not sha:
        problems.append("docs/locked-changed-input.md has never been committed.")
    elif not git("branch", "-r", "--contains", sha).stdout.strip():
        problems.append(f"Commit {sha[:7]} is not on the remote yet - run: git push")
    if (OUT / "locked_changed_input_result.json").exists():
        problems.append("A result already exists. The experiment runs once; do not overwrite it.")
    return sha, problems


def snapshot(r):
    c, f, sh, d = r["corporate"], r["corporate"]["forward"], r["shared"], r["decision"]
    p = r["portfolio"]["comparison"]["integrated"]
    return {
        "base_value_per_share": c["scenarios"]["base"]["model_value_per_share"],
        "base_external_equity_needed_usd_m": c["scenarios"]["base"]["external_equity_needed"],
        "base_first_positive_fcff_year": c["scenarios"]["base"]["first_positive_fcff_year"],
        "base_revenue_2030_usd_m": c["scenarios"]["base"]["revenue_2030"],
        "probability_weighted_value_today": f["expected_value_per_share_today"],
        "joby_forward_expected_annual_return": sh["joby_mu_forward"],
        "runway_months_binding": c["liquidity"]["binding_runway_months"],
        "issuer_cap_passed": sh["issuer_cap_passed"],
        "eligibility_tests_failed": [t["id"] for t in r["eligibility"]["tests"] if not t["passed"]],
        "integrated_weights": p.get("weights"), "integrated_joby_weight": p.get("joby_weight"),
        "integrated_net_return": p.get("net_return"), "integrated_volatility": p.get("volatility"),
        "satellite_5pct_forward_verdict": next(m["verdict"] for m in r["portfolio"]["satellite"]["views"]["forward"]["rows"] if abs(m["size"] - 0.05) < 1e-9),
        "initiate_price_threshold": r["eligibility"]["initiate_price_threshold"],
        "action": d["action"], "joby_weight": d["joby_weight"],
    }


def main():
    sha, problems = verify_lock()
    if problems:
        print("LOCK NOT VERIFIED - the experiment was not run:")
        for p in problems:
            print("  -", p)
        sys.exit(2)
    print(f"Lock verified: prediction committed in {sha} and present on the remote.")
    if "--check" in sys.argv:
        print("--check only: experiment not run.")
        return
    from src import ai_evidence, integration as I
    from src.data_loader import load_all
    data, gate = load_all(), ai_evidence.current_gate()
    before = snapshot(I.run_system(gate=gate, frozen=data))
    after = snapshot(I.run_system({EXPERIMENT["control"]: EXPERIMENT["new"]}, gate=gate, frozen=data))
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result = {"experiment": EXPERIMENT, "prediction_commit": sha, "run_utc": stamp,
              "python": sys.version.split()[0], "command": "python locked_test.py",
              "ai_during_run": "closed - no model call; evidence gate read from disk: " + gate["evidence_state"],
              "before": before, "after": after}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "locked_changed_input_result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    lines = [f"# Locked changed-input result {EXPERIMENT['id']}", "",
             f"Prediction commit `{sha}` | run {stamp} | `python locked_test.py` | AI closed during the run.", "",
             f"Changed input: `{EXPERIMENT['control']}` {EXPERIMENT['old']} -> {EXPERIMENT['new']} ({EXPERIMENT['units']}).", "",
             "| Output | Before | After |", "|---|---|---|"]
    for k in before:
        fmt = lambda v: f"{v:.4f}" if isinstance(v, float) else str(v)
        lines.append(f"| {k} | {fmt(before[k])} | {fmt(after[k])} |")
    (OUT / "locked_changed_input_result.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("\nNow complete Part B of docs/locked-changed-input.md from these numbers and commit again.")


if __name__ == "__main__":
    main()
