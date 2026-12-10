"""Portfolio comparisons built on Project 2's engine.

New for the capstone. The optimizer, the mandate checker and the walk-forward test are
Project 2's (`p2/`), called unchanged. This file adds: one comparison table across the four
required portfolios, a satellite test on the policy core, the binding-constraint test and the
walk-forward replay with the corporate gate.
"""
from __future__ import annotations

from p2 import mandate as MAND
from p2 import pipeline as P
from p2.estimates import estimate

LABELS = {
    "historical": "Project 2 process, trailing-mean JOBY return",
    "integrated": "Integrated: forward JOBY return and corporate gate",
    "ex_joby": "JOBY excluded from the universe",
    "adverse": "Integrated, adverse case (JOBY bear scenario)",
}


def _metrics(p: dict, cfg: dict, bil_mu: float, bear_loss: float) -> dict:
    """Committee metrics for one described portfolio (`p` is Project 2's _describe output)."""
    w = p["weights"]
    reserve = sum(x for t, x in w.items() if cfg["assets"][t]["reserve_eligible"])
    usd = cfg["reserve_usd_m"]
    payout = 4 * cfg["quarterly_distribution_usd_m"]
    joby = w.get("JOBY", 0.0)
    return {
        "weights": {t: x for t, x in w.items() if x > 1e-9},
        "dollars_usd_m": {t: x * usd for t, x in w.items() if x > 1e-9},
        "joby_weight": joby, "joby_usd_m": joby * usd,
        "expected_return": p["expected_return"], "net_return": p["net_return"], "volatility": p["volatility"],
        "sharpe": (p["net_return"] - bil_mu) / p["volatility"] if p["volatility"] > 1e-9 else None,
        "loss_95": p["loss_95"], "reserve_weight": reserve,
        "payout_coverage_years": reserve * usd / payout,
        "joby_bear_loss_usd_m": joby * usd * bear_loss,
        "joby_bear_loss_share": joby * bear_loss,
        "joby_bear_loss_payout_years": joby * usd * bear_loss / payout,
        "rules": p["rules"], "verdict": p["verdict"]["text"], "passed": p["verdict"]["passed"],
    }


def comparison(runs: dict, cfg: dict, fwd: dict, mandate: dict) -> dict:
    out = {}
    for key, run in runs.items():
        bil = run["estimates"]["BIL"]["mu"]
        row = {"label": LABELS[key], "feasible": run["feasible"],
               "joby_mu_used": run["estimates"].get("JOBY", {}).get("mu"),
               "issuer_limit": run["issuer_limit"], "diagnosis": run["optimizer_diagnosis"]}
        if run["feasible"]:
            row.update(_metrics(run["portfolios"]["constrained"], cfg, bil, fwd["bear_cumulative_loss"]))
        else:
            row.update(verdict="NO FEASIBLE MIX", passed=False, weights={}, joby_weight=None,
                       max_net_return=run["optimizer_diagnosis"]["max_net_return_within_hard_rules"])
        out[key] = row
    return out


def satellite_analysis(cfg: dict, prices, hist_run: dict, fwd: dict, spec: dict, mu_views: dict) -> dict:
    """What a funded JOBY satellite does to the policy core under each view of JOBY's return.

    The satellite is funded pro rata from the core's non-reserve assets. Volatility and
    correlations are the trailing-window estimates in every view; only JOBY's mean changes.
    """
    end, window = hist_run["end_month"], hist_run["window_months"]
    _, rets = prices.window(list(cfg["assets"]), end, window)
    core = spec["core"]
    if abs(sum(core.values()) - 1) > 1e-9:
        raise ValueError("Policy core weights must sum to 100%")
    risky = {t: w for t, w in core.items() if not cfg["assets"][t]["reserve_eligible"]}
    risky_total = sum(risky.values())
    table = {}
    for view, mu in mu_views.items():
        est = estimate(rets)
        est["mu"]["JOBY"] = mu
        bil = est["mu"]["BIL"]
        rows = []
        for size in [0.0, *spec["sizes"]]:
            w = {t: (x - size * x / risky_total if t in risky else x) for t, x in core.items()}
            if size:
                w["JOBY"] = size
            d = P._describe(f"Core + {size:.0%} JOBY" if size else "Policy core, no JOBY", w, est, cfg,
                            cfg["current_holdings"], 1.0)
            m = _metrics(d, cfg, bil, fwd["bear_cumulative_loss"])
            m["name"], m["size"] = d["name"], size
            rows.append(m)
        base = rows[0]
        for m in rows:
            m["delta_net_return"] = m["net_return"] - base["net_return"]
            m["delta_volatility"] = m["volatility"] - base["volatility"]
            m["delta_sharpe"] = (m["sharpe"] - base["sharpe"]) if m["sharpe"] is not None and base["sharpe"] is not None else None
            m["within_bear_loss_budget"] = m["joby_bear_loss_share"] <= spec["max_bear_loss_share_of_reserve"] + 1e-12
        table[view] = {"joby_mu": mu, "rows": rows}
    return {"core": core, "views": table, "bear_loss_budget": spec["max_bear_loss_share_of_reserve"],
            "max_size_within_bear_budget": (spec["max_bear_loss_share_of_reserve"] / fwd["bear_cumulative_loss"]
                                            if fwd["bear_cumulative_loss"] > 0 else None)}


def binding_constraints(mandate, prices, curve, integrated_run, p2_overrides, cap, mu_fwd_pct) -> list[dict]:
    """A constraint is binding if removing it (and nothing else) changes the chosen portfolio."""
    if not integrated_run["feasible"]:
        return [{"constraint": "all", "binding": None, "note": "No feasible mix: the constraints conflict."}]
    base_w = integrated_run["portfolios"]["constrained"]["weights"]
    mu = {"mu_override_pct": {"JOBY": mu_fwd_pct}} if mu_fwd_pct is not None else {}
    cpi_floor = -mandate["objective"]["real_return_pct"]          # makes the return target 0%
    trials = [
        ("O1 return objective (CPI + 4%)", {"cpi_pct": cpi_floor}),
        ("M3 payout reserve minimum", {"reserve_min": 0.0}),
        ("M5 issuer cap on JOBY (after the corporate gate)", {"issuer_limit": 1.0}),
        ("R1 one-year 95% loss limit", {"loss_limit": 10.0}),
    ]
    rows = []
    for name, change in trials:
        run = P.run_decision(mandate, prices, curve, {**p2_overrides, "issuer_limit": cap, **mu, **change})
        w = run["portfolios"]["constrained"]["weights"] if run["feasible"] else None
        shift = MAND.one_way_turnover(w, base_w) if w else None
        rows.append({"constraint": name, "binding": bool(shift and shift > 1e-9),
                     "weights_without_it": {t: x for t, x in (w or {}).items() if x > 1e-9}, "shift": shift})
    return rows


def replay_gate(mandate, prices, curve) -> dict:
    """Walk-forward replay: Project 2's process as run, and the same process with the corporate gate.

    The gate needs one fact per rebalance date - had the FAA issued Joby's type certificate? It
    had not at any date through November 2026, so the gated replay holds JOBY's cap at 0%
    throughout. No valuation is back-dated: only that dated fact is used.
    """
    as_run = P.walk_forward(mandate, prices, curve, {})
    gated = P.walk_forward(mandate, prices, curve, {"issuer_limit": 0.0})
    changed = []
    for a, g in zip(as_run["rebalances"], gated["rebalances"]):
        if a["weights"] != g["weights"] or a["feasible"] != g["feasible"]:
            year = str(int(a["rebalance"][:4]) + 1)
            changed.append({
                "rebalance": a["rebalance"], "as_run_weights": a["weights"], "gated_weights": g["weights"],
                "as_run_feasible": a["feasible"], "gated_feasible": g["feasible"],
                "joby_usd_m_as_run": a["weights"].get("JOBY", 0.0) * mandate["reserve_usd_m"],
                "following_year": year,
                "as_run_return": as_run["performance"]["constrained"]["calendar_years"].get(year),
                "gated_return": gated["performance"]["constrained"]["calendar_years"].get(year)})
    keep = ("annual_return", "volatility", "max_drawdown", "worst_calendar_year", "worst_calendar_year_return")
    return {"first_month": as_run["first_month"], "last_month": as_run["last_month"],
            "as_run": {k: as_run["performance"]["constrained"][k] for k in keep},
            "gated": {k: gated["performance"]["constrained"][k] for k in keep},
            "as_run_stops": as_run["stops"], "gated_stops": gated["stops"],
            "rebalances_changed": changed,
            "joby_held_as_run": [r["rebalance"] for r in as_run["rebalances"] if r["weights"].get("JOBY", 0) > 0]}
