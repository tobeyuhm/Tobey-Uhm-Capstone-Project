"""Integrated JOBY / Meridian Foundation Reserve system - the web app.

    python app.py              then open http://127.0.0.1:8000
    python app.py --port 8050  if port 8000 is taken

Standard library only (no pip install). Seven pages; every control is a URL parameter, so a
view can be bookmarked and "Reset to baseline" is simply the page without parameters.
The app never runs the locked changed-input experiment: the base-case delay control stays
locked until locked_test.py has written its result.
"""
from __future__ import annotations

import html
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

from src import ai_evidence as AI, decision_engine as DE, integration as I, statements as ST
from src.data_loader import RECOMMENDATION, SOURCE_PACKET, load_all, load_json
from src.report import musd, pct, usd, wtext

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
LOCKED_RESULT = OUT / "validation" / "locked_changed_input_result.json"
SCEN = ("bear", "base", "bull")
PAGES = [("/", "1 Executive decision"), ("/corporate", "2 Corporate fundamentals"),
         ("/valuation", "3 Scenario valuation"), ("/portfolio", "4 Portfolio allocation"),
         ("/integration", "5 Integration and stress tests"), ("/ai", "6 AI evidence and validation"),
         ("/method", "7 Methodology and limitations")]
FIELDS = ("pb", "pm", "pu", "h", "fleet", "fare", "beta", "erp", "fwd", "state", "cap", "cpi", "win", "acwi", "delay")
_DATA = None
_CACHE: dict = {}

STYLE = """
:root{--ink:#1b2430;--mute:#5d6875;--line:#d5dae0;--bg:#f4f5f7;--card:#fff;--navy:#14304f;--accent:#1f5a8c;
--bad:#9b2c2c;--good:#22643c;--warn:#8a5a00}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 "Segoe UI",Arial,Helvetica,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--navy);color:#fff;padding:14px 24px}header h1{margin:0;font-size:18px;font-weight:600}
header p{margin:2px 0 0;font-size:12px;color:#c9d4e0}
nav{background:#fff;border-bottom:1px solid var(--line);padding:0 16px;display:flex;flex-wrap:wrap}
nav a{padding:10px 12px;color:var(--mute);text-decoration:none;font-size:13px;border-bottom:3px solid transparent}
nav a.on{color:var(--navy);border-bottom-color:var(--accent);font-weight:600}
hr{border:0;border-top:1px solid var(--line);margin:18px 0}
.wrap{display:grid;grid-template-columns:270px 1fr;gap:20px;padding:20px 24px;max-width:1500px}
@media(max-width:1000px){.wrap{grid-template-columns:1fr}}
aside,section.card{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:16px}
aside h2{font-size:13px;text-transform:uppercase;letter-spacing:.05em;color:var(--mute);margin:0 0 8px}
aside label{display:block;font-size:12px;color:var(--mute);margin-top:9px}
aside input,aside select{width:100%;padding:5px 6px;border:1px solid var(--line);border-radius:3px;font:inherit}
aside .tri{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px}
button,.btn{background:var(--accent);color:#fff;border:0;border-radius:3px;padding:7px 14px;font:inherit;cursor:pointer;text-decoration:none;display:inline-block}
.btn.ghost{background:#fff;color:var(--accent);border:1px solid var(--accent)}
main section.card{margin-bottom:18px}h2{font-size:16px;margin:0 0 10px;color:var(--navy)}h3{font-size:14px;margin:16px 0 6px}
table{border-collapse:collapse;width:100%;font-size:13px;margin:6px 0 4px}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-weight:600;color:var(--mute);font-size:12px;background:#fafbfc}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:10px 0}
.tile{border:1px solid var(--line);border-radius:4px;padding:10px 12px;background:#fafbfc}.tile b{display:block;font-size:20px;color:var(--navy)}
.tile span{font-size:12px;color:var(--mute)}
.banner{padding:10px 14px;border-radius:4px;margin-bottom:14px;border:1px solid}
.banner.err{background:#fbeeee;border-color:#e2b4b4;color:var(--bad)}.banner.note{background:#fff7e3;border-color:#e6cf97;color:var(--warn)}
.banner.info{background:#eef4fa;border-color:#bcd0e4;color:var(--navy)}
.decision{border-left:5px solid var(--navy);padding:10px 16px;background:#f7f9fb;margin:8px 0}
.decision .big{font-size:20px;font-weight:600;color:var(--navy)}
.pass{color:var(--good);font-weight:600}.fail{color:var(--bad);font-weight:600}.mute{color:var(--mute)}small{color:var(--mute)}
.stmt{font-size:12.5px;color:var(--mute);border:1px solid var(--line);background:#fff;padding:10px 14px;border-radius:4px;margin-bottom:14px}
textarea{width:100%;font:12px/1.4 Consolas,monospace;border:1px solid var(--line);border-radius:3px;padding:8px}
pre{background:#f7f8fa;border:1px solid var(--line);padding:10px;overflow:auto;font-size:12px;white-space:pre-wrap}
form.inline{display:grid;grid-template-columns:130px 1fr 160px auto;gap:6px;margin-top:6px}form.inline input,form.inline select{padding:5px;border:1px solid var(--line);border-radius:3px;font:inherit}
svg text{font:11px "Segoe UI",Arial,sans-serif;fill:#1b2430}
footer{padding:14px 24px;color:var(--mute);font-size:12px}
"""


# ---------------------------------------------------------------- helpers
def e(x) -> str:
    return html.escape(str(x), quote=True)


def data():
    global _DATA
    if _DATA is None:
        _DATA = load_all()
    return _DATA


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def table(headers, rows, numeric=()):
    h = "".join(f'<th class="{"n" if i in numeric else ""}">{e(x)}</th>' for i, x in enumerate(headers))
    body = "".join("<tr>" + "".join(f'<td class="{"n" if i in numeric else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
                   for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>"


def pf(ok, yes="pass", no="FAIL"):
    return f'<span class="pass">{yes}</span>' if ok else f'<span class="fail">{no}</span>'


def card(title, body):
    return f'<section class="card"><h2>{e(title)}</h2>{body}</section>'


def tiles(items):
    return '<div class="tiles">' + "".join(f'<div class="tile"><b>{e(v)}</b><span>{e(k)}</span></div>' for k, v in items) + "</div>"


def hbar(items, unit=usd, ref=None, ref_label="", width=640):
    """Horizontal bar chart. items = [(label, value)]; ref = optional reference line."""
    vals = [v for _, v in items] + ([ref] if ref is not None else []) + [0]
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    left, right, row = 190, 90, 26
    plot = width - left - right
    x = lambda v: left + (v - lo) / span * plot
    h = row * len(items) + 30
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" style="max-width:{width}px" role="img">']
    for i, (label, v) in enumerate(items):
        y = 8 + i * row
        x0, x1 = sorted((x(0), x(v)))
        out.append(f'<text x="{left - 8}" y="{y + 13}" text-anchor="end">{e(label)}</text>')
        out.append(f'<rect x="{x0:.1f}" y="{y}" width="{max(x1 - x0, 1):.1f}" height="16" fill="{"#9b2c2c" if v < 0 else "#1f5a8c"}"/>')
        out.append(f'<text x="{x1 + 5:.1f}" y="{y + 13}">{e(unit(v))}</text>')
    out.append(f'<line x1="{x(0):.1f}" y1="4" x2="{x(0):.1f}" y2="{h - 22}" stroke="#5d6875"/>')
    if ref is not None:
        out.append(f'<line x1="{x(ref):.1f}" y1="4" x2="{x(ref):.1f}" y2="{h - 22}" stroke="#8a5a00" stroke-dasharray="4 3"/>')
        out.append(f'<text x="{x(ref):.1f}" y="{h - 8}" text-anchor="middle" style="fill:#8a5a00">{e(ref_label)}</text>')
    return "".join(out) + "</svg>"


def linechart(series, labels, unit=musd, width=680, height=240):
    """series = {name: [values]} over shared labels."""
    colors = {"bear": "#9b2c2c", "base": "#1f5a8c", "bull": "#22643c"}
    allv = [v for s in series.values() for v in s] + [0]
    lo, hi = min(allv), max(allv)
    span = (hi - lo) or 1
    L, R, T, B = 70, 60, 12, 34
    n = len(labels)
    x = lambda i: L + i / max(n - 1, 1) * (width - L - R)
    y = lambda v: T + (hi - v) / span * (height - T - B)
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img">']
    for k in range(5):
        v = lo + span * k / 4
        out.append(f'<line x1="{L}" y1="{y(v):.1f}" x2="{width - R}" y2="{y(v):.1f}" stroke="#e3e6ea"/>')
        out.append(f'<text x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{e(unit(v, 0))}</text>')
    for i, lab in enumerate(labels):
        if i % 2 == 0:
            out.append(f'<text x="{x(i):.1f}" y="{height - 12}" text-anchor="middle">{e(lab)}</text>')
    for name, s in series.items():
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(s))
        col = colors.get(name, "#14304f")
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>')
        out.append(f'<text x="{width - R + 4}" y="{y(s[-1]) + 4:.1f}" style="fill:{col}">{e(name)}</text>')
    return "".join(out) + "</svg>"


# ---------------------------------------------------------------- controls
def parse_controls(q: dict):
    """Turn URL parameters into engine controls. Returns (controls, errors, kept_parameters)."""
    c, errors, kept = {}, [], {}

    def num(key, label, lo, hi, scale=1.0, integer=False):
        raw = (q.get(key) or "").strip()
        if not raw:
            return None
        try:
            v = float(raw)
            if v != v or not lo <= v <= hi or (integer and v != int(v)):
                raise ValueError
        except ValueError:
            errors.append(f"{label}: enter a {'whole ' if integer else ''}number from {lo:g} to {hi:g} (got '{raw}'). Baseline value used.")
            return None
        kept[key] = raw
        return int(v) if integer else v * scale

    probs = [num(k, f"{n} probability (%)", 0, 100, 0.01) for k, n in zip(("pb", "pm", "pu"), ("Bear", "Base", "Bull"))]
    if any(p is not None for p in probs):
        if any(p is None for p in probs):
            errors.append("Scenario probabilities: fill in all three or leave all three blank. Baseline set used.")
            for k in ("pb", "pm", "pu"):
                kept.pop(k, None)
        elif abs(sum(probs) - 1) > 1e-6:
            errors.append(f"Scenario probabilities must sum to 100% (they sum to {sum(probs) * 100:.1f}%). Baseline set used.")
            for k in ("pb", "pm", "pu"):
                kept.pop(k, None)
        else:
            c["probabilities"] = dict(zip(SCEN, probs))
    for key, name, label, lo, hi, scale, integer in (
            ("h", "horizon_years", "Convergence horizon (years)", 1, 10, 1, False),
            ("fleet", "fleet_multiplier", "Fleet multiplier", 0.3, 3, 1, False),
            ("fare", "fare_multiplier", "Revenue per flight hour multiplier", 0.3, 3, 1, False),
            ("beta", "beta", "Beta", 0.2, 4, 1, False),
            ("erp", "equity_risk_premium", "Equity risk premium (%)", 1, 12, 0.01, False),
            ("cap", "issuer_limit", "Mandate issuer cap (%)", 0, 20, 0.01, False),
            ("cpi", "cpi_pct", "CPI assumption (%)", 0, 10, 1, False),
            ("win", "window_months", "Estimation window (months)", 24, 120, 1, True),
            ("acwi", "acwi_shift_pts", "ACWI return shift (points)", -10, 10, 1, False)):
        v = num(key, label, lo, hi, scale, integer)
        if v is not None:
            c[name] = v
    if q.get("fwd") == "0":
        c["use_forward_return"], kept["fwd"] = False, "0"
    state = (q.get("state") or "").strip()
    if state:
        if state in ("PRE_CERT", "CERTIFIED", "PAID_SERVICE"):
            c["evidence_state_override"], kept["state"] = state, state
        else:
            errors.append("Evidence state what-if: unknown value ignored.")
    delay = (q.get("delay") or "").strip()
    if delay and delay != "0":
        if not LOCKED_RESULT.exists():
            errors.append("Base-case delay is locked until the Locked Changed-Input experiment (LCI-01) has been run with "
                          "locked_test.py. The baseline (no delay) is shown.")
        elif delay in ("1", "2"):
            c["base_delay_years"], kept["delay"] = int(delay), delay
        else:
            errors.append("Base-case delay must be 0, 1 or 2 years.")
    return c, errors, kept


def run(controls: dict):
    gate = AI.current_gate()
    key = json.dumps([controls, gate], sort_keys=True, default=str)
    if key not in _CACHE:
        if len(_CACHE) > 40:
            _CACHE.clear()
        _CACHE[key] = I.run_system(controls, gate=gate, frozen=data(), detail=True)
    return _CACHE[key], gate


def sidebar(path, q, kept):
    v = lambda k: e(q.get(k, "")) if k in kept else ""
    sel = lambda k, val: " selected" if kept.get(k) == val else ""
    locked = not LOCKED_RESULT.exists()
    delay = ('<select disabled><option>0 - locked until LCI-01 is run</option></select>' if locked else
             f'<select name="delay"><option value="0">0 (baseline)</option><option value="1"{sel("delay", "1")}>1 year</option>'
             f'<option value="2"{sel("delay", "2")}>2 years</option></select>')
    return f"""<aside><h2>What-if controls</h2>
<form method="get" action="{e(path)}">
<label>Scenario probabilities % (bear / base / bull)</label>
<div class="tri"><input name="pb" value="{v('pb')}" placeholder="35"><input name="pm" value="{v('pm')}" placeholder="45"><input name="pu" value="{v('pu')}" placeholder="20"></div>
<label>Convergence horizon (years, 1-10)</label><input name="h" value="{v('h')}" placeholder="3">
<label>Base-case certification delay (years)</label>{delay}
<label>Fleet multiplier (0.3-3)</label><input name="fleet" value="{v('fleet')}" placeholder="1.0">
<label>Revenue per flight hour multiplier (0.3-3)</label><input name="fare" value="{v('fare')}" placeholder="1.0">
<label>Beta (0.2-4)</label><input name="beta" value="{v('beta')}" placeholder="1.8">
<label>Equity risk premium % (1-12)</label><input name="erp" value="{v('erp')}" placeholder="5">
<label>JOBY return passed to the portfolio</label>
<select name="fwd"><option value="">Forward (corporate model)</option><option value="0"{sel('fwd', '0')}>Trailing mean (Project 2)</option></select>
<label>Evidence state (hypothetical what-if)</label>
<select name="state"><option value="">As recorded by the AI evidence run</option><option value="PRE_CERT"{sel('state', 'PRE_CERT')}>PRE_CERT</option>
<option value="CERTIFIED"{sel('state', 'CERTIFIED')}>CERTIFIED</option><option value="PAID_SERVICE"{sel('state', 'PAID_SERVICE')}>PAID_SERVICE</option></select>
<label>Mandate issuer cap % (0-20)</label><input name="cap" value="{v('cap')}" placeholder="8">
<label>CPI assumption % (0-10)</label><input name="cpi" value="{v('cpi')}" placeholder="2.5">
<label>Estimation window, months (24-120)</label><input name="win" value="{v('win')}" placeholder="36">
<label>ACWI expected-return shift, points (-10 to 10)</label><input name="acwi" value="{v('acwi')}" placeholder="0">
<p style="margin:14px 0 0"><button type="submit">Run</button> <a class="btn ghost" href="{e(path)}">Reset to baseline</a></p>
</form>
<p><small>Blank = baseline value shown in grey. Every run recomputes the corporate model, the forward return, the gate and the four portfolios.</small></p></aside>"""


# ---------------------------------------------------------------- pages
def comparison_table(comp):
    rows = []
    for p in comp.values():
        mu = pct(p["joby_mu_used"]) if p["joby_mu_used"] is not None else "excluded"
        if p["feasible"]:
            rows.append([e(p["label"]), mu, e(wtext(p["weights"])), musd(p["joby_usd_m"]), pct(p["net_return"], 2), pct(p["volatility"], 2),
                         f"{p['sharpe']:.2f}", pct(p["loss_95"], 2), f"{p['payout_coverage_years']:.1f}",
                         pf(p["passed"], e(p["verdict"]), e(p["verdict"]))])
        else:
            rows.append([e(p["label"]), mu, "-", "-", f"max {pct(p.get('max_net_return'), 2)}", "-", "-", "-", "-",
                         '<span class="fail">NO FEASIBLE MIX - constraints not relaxed</span>'])
    return table(["Portfolio", "JOBY return used", "Weights", "JOBY $", "Net exp. return", "Volatility", "Sharpe",
                  "95% 1-yr loss", "Payout cover (yrs)", "Mandate verdict"], rows, numeric=(1, 3, 4, 5, 6, 7, 8))


def page_executive(r, gate, changed):
    c, f, sh, d = r["corporate"], r["corporate"]["forward"], r["shared"], r["decision"]
    rec = load_json(RECOMMENDATION)
    su = DE.system_use(gate)
    reserve = r["portfolio"]["reserve_usd_m"]
    body = f"""<div class="decision"><div class="mute">Recommendation of record (baseline inputs, decision date {e(rec['decision_date'])}) - {e(rec['status'])}</div>
<div class="big">1. Investment action: {e(rec['investment_action'])} - JOBY {pct(rec['joby_weight'], 0)} ({musd(rec['joby_weight'] * reserve)})</div>
<div class="big">2. System use: {e(rec['system_use'])}</div>
<div>Engine proposal at the settings on this page: <b>{e(d['action'])}</b> at {pct(d['joby_weight'], 0)} ({musd(d['joby_usd_m'])}); system use <b>{e(su['decision'])}</b>. {e(su['why'])}</div></div>"""
    body += tiles([("JOBY close, " + r["decision_date"], usd(c["price"])), ("Base value per share", usd(c["scenarios"]["base"]["value_per_share"])),
                   ("Bull value per share", usd(c["scenarios"]["bull"]["value_per_share"])),
                   ("Forward expected return / yr", pct(sh["joby_mu_forward"])), ("Trailing 36-month mean / yr", pct(sh["joby_mu_historical"])),
                   ("Issuer cap passed to portfolio", pct(sh["issuer_cap_passed"], 0)), ("Binding liquidity runway", f"{c['liquidity']['binding_runway_months']:.1f} months"),
                   ("Evidence state", r["evidence_gate"]["evidence_state"])])
    body += "<h3>Why (computed)</h3><ul>" + "".join(f"<li>{e(x)}</li>" for x in d["why"] + d["drivers"]) + "</ul>"
    body += f"<p>{e(d['conditions'])}</p>"
    out = card("Decision for the Meridian Foundation Reserve investment committee", body)
    out += card("Four portfolios under the same mandate", comparison_table(r["portfolio"]["comparison"]) +
                "<p><small>Net expected return is after trading costs on turnover; ETF prices are already net of fund expenses. Volatility, Sharpe and the 95% one-year loss are parametric (normal) "
                "estimates from 36 monthly returns; they are not forecasts of a crash year.</small></p>")
    out += card("What the committee is asked to do", "<ol>" + "".join(f"<li>{e(x)}</li>" for x in rec["committee_ask"]) + "</ol>")
    out += card("Reversal triggers", table(["Monitor", "Trigger", "Effect"], [[e(t["monitor"]), e(t["trigger"]), e(t["effect"])] for t in d["reversal_triggers"]]))
    out += card("System-use criteria", table(["Criterion", "Met", "Evidence"], [
        [e(f"{k['id']} {k['criterion']}"), pf(k["met"], "yes", "not yet" if k["met"] is None else "no"), e(k["evidence"])] for k in su["criteria"]]) +
        "<h3>What would change the system-use decision</h3><ul>" + "".join(
            f"<li>{e(' - '.join(str(v) for v in x.values()) if isinstance(x, dict) else x)}</li>" for x in rec.get("system_use_reversal", [])) + "</ul>")
    out += card("What this system cannot establish", "<ul>" + "".join(f"<li>{e(x)}</li>" for x in rec["cannot_establish"]) + "</ul>")
    return out


def page_corporate(r, gate, changed):
    c = r["corporate"]
    liq, rev, dil = c["liquidity"], c["revenue"], c["dilution"]
    q3, ytd = rev["q3_2026_actual"], rev["ytd_actual"]
    out = card("Revenue: what Joby actually sells today", table(
        ["Period", "Total", "Blade passenger", "Other (incl. government)", "Proprietary eVTOL passenger", "Blade share", "Reconciles to total"],
        [[e(x["label"]), musd(x["total"]), musd(x["blade_passenger"]), musd(x["other"]), musd(x["evtol_passenger"]), pct(x["blade_share"]),
          pf(x["reconciles"], "yes", "NO")] for x in (q3, ytd)], numeric=(1, 2, 3, 4, 5)) +
        hbar([("Blade passenger", q3["blade_passenger"]), ("Other", q3["other"]), ("eVTOL passenger", q3["evtol_passenger"])], unit=musd) +
        "<p>Reported revenue comes from the acquired Blade passenger business (helicopter and seaplane flights). Paid passenger service on "
        "Joby's own aircraft has produced no revenue. The valuation rests entirely on a business that has not started.</p>")
    rm = liq["runway_months"]
    rows = [["Cash and short-term investments, Sept. 30, 2026", musd(liq["cash_and_short_term_investments"])],
            ["Less committed use: Resonant acquisition cash consideration", musd(-liq["committed_total"])],
            ["Available liquidity", musd(liq["available_liquidity"])],
            ["Conditional sources NOT counted (Toyota second tranche, ATM capacity)", musd(liq["conditional_excluded_total"])],
            ["Monthly burn, reported (Q3 operating cash use + capex)", musd(liq["burn_reported_per_month"])],
            ["Monthly burn, modelled FY2027", musd(liq["burn_modelled_per_month"])],
            ["Runway at reported burn", f"{rm['reported_burn']:.1f} months"], ["Runway at modelled burn (binding)", f"{rm['modelled_burn']:.1f} months"],
            ["Minimum runway required by the gate", f"{liq['min_runway_months']} months - " + pf(liq["runway_ok"])],
            ["Q4 2026 cash use: model vs management guidance range", f"{musd(liq['q4_cash_use_modelled'])} vs {musd(liq['q4_cash_use_implied_by_guidance'][0])} to {musd(liq['q4_cash_use_implied_by_guidance'][1])} - " +
             pf(liq["q4_model_within_guidance"], "within tolerance", "outside tolerance")]]
    out += card("Liquidity and runway", table(["Item", "Value"], rows, numeric=(1,)) +
                "<p><small>Conditional financing is excluded until an 8-K or 10-Q states it closed. The AI evidence component reads those sentences; "
                "it cannot add cash to this table.</small></p>")
    out += card("Funding need and dilution to 2040", table(
        ["Scenario", "New equity needed", "First raise", "New shares (M)", "Share-count growth", "Today's holders own after"],
        [[e(n), musd(dil["scenarios"][n]["external_equity_needed"], 0), e(dil["scenarios"][n]["first_raise_period"] or "none"),
          f"{dil['scenarios'][n]['new_shares']:,.0f}", pct(dil["scenarios"][n]["share_count_growth"], 0),
          pct(dil["scenarios"][n]["existing_holder_ownership_after"], 0)] for n in SCEN], numeric=(1, 3, 4, 5)) +
        f"<p><small>Raises are modelled at {usd(dil['issue_price'])} a share (10% below the current price) whenever cash would fall under {musd(dil['minimum_liquidity'], 0)}. "
        "That issue price is an assumption; a lower price means more dilution.</small></p>")
    rowsets = {n: c["scenarios"][n]["rows"] for n in SCEN}
    labels = [x["label"].replace("FY", "") for x in rowsets["base"]]
    out += card("Cash balance before new equity, by scenario (cumulative free cash flow from today's cash)", linechart(
        {n: _cum_cash(liq["cash_and_short_term_investments"], rowsets[n]) for n in SCEN}, labels))
    base = rowsets["base"]
    out += card("Base-case operating forecast (USD millions)", table(
        ["Period", "Revenue", "eVTOL revenue", "Services revenue", "EBIT", "Capex", "FCFF", "Equity raised", "Ending cash", "Shares (M)"],
        [[e(x["label"]), *[("-" if x.get(k) is None else f"{x[k]:,.0f}") for k in ("revenue", "evtol_revenue", "services_revenue", "ebit", "capex", "fcff",
                                                                    "equity_raise", "cash", "shares_outstanding")]] for x in base],
        numeric=tuple(range(1, 10))))
    return out


def _cum_cash(start, rows):
    out, cash = [], start
    for x in rows:
        cash += x["fcff"]
        out.append(cash)
    return out


def page_valuation(r, gate, changed):
    c, f = r["corporate"], r["corporate"]["forward"]
    rows = []
    for n in SCEN:
        s, fs = c["scenarios"][n], f["scenarios"][n]
        floor = f" <small>(model {usd(s['model_value_per_share'])}, floored at zero)</small>" if s["model_value_per_share"] < 0 else ""
        rows.append([e(s["label"]), pct(fs["probability"], 0), usd(s["value_per_share"]) + floor, usd(fs["terminal_price"]), pct(fs["annualised_return"]),
                     musd(s["revenue_2030"], 0), e(s["first_positive_fcff_year"] or "none by 2040"), musd(s["external_equity_needed"], 0)])
    out = card("Scenario values per share", table(
        ["Scenario", "Probability", "Value per share today", f"Price in {f['horizon_years']:g} yrs if converged", "Annualised return from today",
         "2030 revenue", "First positive FCFF", "New equity needed"], rows, numeric=(1, 2, 3, 4, 5, 7)) +
        hbar([(n.capitalize() + " (model value)", c["scenarios"][n]["model_value_per_share"]) for n in SCEN] +
             [("Probability-weighted", f["expected_value_per_share_today"])], ref=c["price"], ref_label=f"price {usd(c['price'])}") +
        f"<p>Cost of equity {pct(c['cost_of_equity'], 2)} (risk-free {pct(r['interfaces']['risk_free']['risk_free_rate'], 2)} + beta {c['beta']:g} x "
        f"equity risk premium {pct(c['equity_risk_premium'], 1)}); WACC {pct(c['wacc'], 2)}. Probability set: {e(c['probability_state'])}.</p>")
    out += card("From scenario values to one expected return", tiles([
        ("Probability-weighted value today", usd(f["expected_value_per_share_today"])),
        (f"Expected price in {f['horizon_years']:g} years", usd(f["expected_terminal_price"])),
        ("Expected cumulative return", pct(f["expected_cumulative_return"])), ("Expected annual return (passed on)", pct(f["expected_annual_return"])),
        ("Probability of loss", pct(f["probability_of_loss"], 0)), ("Bear-case loss", pct(f["bear_cumulative_loss"], 0)),
        ("Price for a 0% return", usd(f["breakeven_price_zero_return"])), ("Price that earns the cost of equity", usd(f["breakeven_price_cost_of_equity"]))]) +
        "<p>Method: each scenario's value today grows at the cost of equity for the horizon (a negative model value is floored at zero because "
        "shareholders have limited liability), the three future prices are probability-weighted, and the result is compared with today's price and "
        "annualised. The scenario probabilities and the horizon are my judgment; change them on the left.</p>")
    b = c["scenarios"]["base"]["bridge"]
    out += card("Base case: enterprise value to value per share (USD millions)", table(["Step", "Amount"], [
        ["Present value of explicit free cash flows", f"{c['scenarios']['base']['pv_explicit_fcff']:,.0f}"],
        ["Present value of terminal value", f"{c['scenarios']['base']['pv_terminal_value']:,.0f}"],
        ["Enterprise value", f"{b['enterprise_value']:,.0f}"], ["Plus cash and short-term investments", f"{b['plus_cash_and_short_term_investments']:,.0f}"],
        ["Less convertible notes at principal", f"{b['less_convertible_notes_principal']:,.0f}"], ["Less mortgage loan", f"{b['less_mortgage_loan']:,.1f}"],
        ["Less warrants at fair value", f"{b['less_warrants_fair_value']:,.1f}"], ["Equity value", f"{b['equity_value']:,.0f}"],
        ["Diluted shares (M)", f"{c['scenarios']['base']['diluted_shares']:,.1f}"], ["Value per share", usd(b["value_per_share"], 4)]], numeric=(1,)))
    sens, rv, rb = (read_json(OUT / "scenarios" / f"{k}.json") for k in ("one_way_sensitivity", "reverse_dcf", "robustness"))
    extra = ""
    if rv and rv.get("fleet_multiplier"):
        extra += (f"<p><b>Reverse DCF.</b> {usd(rv['price'])} is the base-case value only if the fleet is {rv['fleet_multiplier']:.2f}x my base case in "
                  f"every year - about {rv['fleet_2031']:.0f} aircraft in average service in 2031 and {musd(rv['revenue_2030'], 0)} of 2030 revenue - with "
                  "everything else held fixed. This shows what the price needs; it does not prove the price is wrong.</p>")
    if sens:
        extra += table(["Driver (one at a time)", "Low", "Base value at low", "High", "Base value at high", "Swing"],
                       [[e(s["driver"]), e(s["low_label"]), usd(s["low_value"]), e(s["high_label"]), usd(s["high_value"]), usd(s["swing"])] for s in sens],
                       numeric=(2, 4, 5))
    if rb:
        extra += (f"<p><b>Robustness of the action.</b> Across {len(rb['cells'])} combinations of bull probability (0-100%) and horizon (1, 2, 3, 5 years) the "
                  f"action is unchanged in {pct(rb['share_same_action'], 0)} of cells; the forward return ranges from {pct(rb['min_mu_forward'])} to "
                  f"{pct(rb['max_mu_forward'])}; {pct(rb['share_mu_above_objective'], 0)} of cells reach the mandate objective.</p>")
    out += card("Sensitivity, reverse DCF and robustness (baseline inputs, written by python analysis.py)",
                extra or "<p>Run <code>python analysis.py</code> to produce these tables.</p>")
    return out


def page_portfolio(r, gate, changed):
    p, sh = r["portfolio"], r["shared"]
    hist = p["runs"]["historical"]
    est = hist["estimates"]
    out = card("Four portfolios under the Meridian mandate", comparison_table(p["comparison"]) + hbar(
        [(f"{k}: {t}", w) for k, v in p["comparison"].items() if v["feasible"] for t, w in v["weights"].items() if w > 1e-9],
        unit=lambda x: pct(x, 0)) +
        "<p>The optimizer is Project 2's: an exhaustive 5% grid that minimises volatility subject to the mandate. It holds 0% JOBY with either "
        "return input because JOBY's volatility keeps it out. The corporate input matters where a position is proposed directly - see page 5.</p>")
    out += card(f"Inputs: trailing estimates, {e(hist['window_first_month'])} to {e(hist['window_last_month'])} ({hist['window_months']} months)", table(
        ["Asset", "Trailing mean return / yr", "Volatility / yr", "Return used in the integrated run"],
        [[e(t), pct(v["mu"], 2), pct(v["vol"], 2), pct(sh["joby_mu_passed"], 2) + " (from the corporate model)" if t == "JOBY" and r["controls"]["use_forward_return"]
          else pct(v["mu"], 2)] for t, v in est.items()], numeric=(1, 2, 3)) +
        f"<p>Objective O1: {pct(sh['objective_return'])} a year (CPI + 4%). Reserve {musd(p['reserve_usd_m'], 0)}; payouts {musd(p['annual_payout_usd_m'])} a year. "
        f"Signal: {e(hist['signal_action'])}.</p>")
    integ = p["comparison"]["integrated"]
    if integ["feasible"]:
        out += card("Mandate rule check: integrated portfolio", table(["Rule", "Measured", "Limit", "Result"], [
            [e(f"{x['id']} {x['rule']}"), pct(x["measured"], 2) if isinstance(x["measured"], (int, float)) else e(x["measured"]), e(x["limit"]),
             pf(x["passed"]) if x["passed"] is not None else '<span class="mute">needs committee approval</span>'] for x in integ["rules"]], numeric=(1,)))
    else:
        out += card("Mandate rule check: integrated portfolio", '<div class="banner err">No portfolio on the grid satisfies every mandate rule at these '
                    f"settings. Highest achievable net return: {pct(integ.get('max_net_return'), 2)} against an objective of {pct(sh['objective_return'])}. "
                    "The system stops here; it does not relax a constraint to produce an answer.</div>")
    out += card("Which constraints bind", table(["Constraint", "Binding", "Portfolio without it", "Weight moved"], [
        [e(b["constraint"]), "yes" if b["binding"] else "no", e(wtext(b["weights_without_it"])) if b.get("weights_without_it") else "infeasible",
         pct(b["shift"], 0)] for b in p["binding"]], numeric=(3,)))
    out += card("Project 2 reference portfolios on today's data", table(["Portfolio", "Weights", "Net return", "Volatility", "95% 1-yr loss", "Verdict"], [
        [e(k), e(wtext(v["weights"])), pct(v["net_return"], 2), pct(v["volatility"], 2), pct(v["loss_95"], 2), e(v["verdict"]["text"])]
        for k, v in hist["portfolios"].items() if v.get("weights")], numeric=(2, 3, 4)))
    return out


def page_integration(r, gate, changed):
    sh, itf, el, sat = r["shared"], r["interfaces"], r["eligibility"], r["portfolio"]["satellite"]
    out = card("The inputs that cross from the corporate component to the portfolio component", table(
        ["Input", "Project 2 on its own", "Integrated system", "Where it enters"], [
            ["JOBY expected annual return", pct(sh["joby_mu_historical"], 2) + " (trailing 36-month mean)", pct(sh["joby_mu_forward"], 2) + " (scenario valuation)",
             "<code>mu_override_pct</code> in <code>p2.pipeline.run_decision</code>"],
            ["JOBY issuer cap (rule M5)", pct(sh["mandate_issuer_cap"], 0), pct(sh["issuer_cap_passed"], 0) + " (after the eligibility gate)", "<code>issuer_limit</code> in <code>run_decision</code>"],
            ["Risk-free rate in CAPM", "4.20% typed by hand in Project 1", f"{pct(itf['risk_free']['risk_free_rate'], 2)} (10-year Treasury, {e(itf['risk_free']['observation_date'])})",
             "Project 2's Treasury curve into <code>joby.model.compute_wacc</code>"]]) +
        f"<p>Interface checks on this run: curve age {itf['risk_free']['age_days']} days; valuation price {usd(itf['price']['valuation_price'])} equals the portfolio price file "
        f"({e(itf['price']['month'])}); balance sheet {itf['dates']['balance_sheet_age_days']} days old at the decision date. A mismatch stops the run with a named error.</p>")
    out += card("Eligibility gate: Project 1's initiate rule as code", table(["Test", "Result", "Evidence"], [
        [e(f"{t['id']} {t['test']}"), pf(t["passed"]), e(t["evidence"])] for t in el["tests"]]) +
        f"<p>Eligible: {pf(el['eligible'], 'yes', 'no')}. Price at which test E2 would pass: {usd(el['initiate_price_threshold'])}. "
        f"Evidence state {e(r['evidence_gate']['evidence_state'])}{' (HYPOTHETICAL what-if)' if r['hypothetical_evidence'] else ''}.</p>")
    rows = []
    for view, t in sat["views"].items():
        for m in t["rows"]:
            rows.append([e(f"{view} ({pct(t['joby_mu'])})"), e(m["name"]), pct(m["net_return"], 2), pct(m["volatility"], 2), pct(m["loss_95"], 2),
                         f"{musd(m['joby_bear_loss_usd_m'])} ({m['joby_bear_loss_payout_years']:.1f} yrs of payouts)",
                         pf(str(m["verdict"]).startswith("PASS"), e(m["verdict"]), e(m["verdict"]))])
    out += card("Satellite test: a funded JOBY position on the policy core", table(
        ["JOBY return view", "Position", "Net exp. return", "Volatility", "95% 1-yr loss", "Loss if the bear case happens", "Mandate verdict"], rows, numeric=(2, 3, 4)) +
        f"<p>Core: {e(wtext(sat['core']))}. Largest position whose bear-case loss stays within {pct(sat['bear_loss_budget'], 0)} of the reserve: "
        f"{pct(sat['max_size_within_bear_budget'], 0)}. This table is where the two components disagree: the same position can pass on the trailing mean and fail on the forward return.</p>")
    rp = read_json(OUT / "scenarios" / "replay.json")
    if rp:
        items = "".join(
            f"<li>{e(ch['rebalance'])}: Project 2's process held {e(wtext(ch['as_run_weights']))} (JOBY {musd(ch['joby_usd_m_as_run'])}). With the gate: "
            f"{'no mix passed the mandate, so the process stopped and held the benchmark' if not ch['gated_feasible'] else e(wtext(ch['gated_weights']))}. "
            f"{e(ch['following_year'])} return {pct(ch['as_run_return'])} as run, {pct(ch['gated_return'])} gated.</li>" for ch in rp["rebalances_changed"])
        out += card("Walk-forward replay with the gate", f"<ul>{items}</ul><p>Whole holdout {e(rp['first_month'])} to {e(rp['last_month'])}: "
                    f"{pct(rp['as_run']['annual_return'], 2)} a year as run, {pct(rp['gated']['annual_return'], 2)} gated; stops {rp['as_run_stops']} vs {rp['gated_stops']}. "
                    "One changed rebalance is one observation, not evidence that the gate adds return.</p>")
    xc = read_json(OUT / "validation" / "cross_component.json")
    if xc:
        out += card("Cross-component tests (written by python tools/run_validation.py)", table(
            ["Test", "Purpose", "Expected", "Actual", "Result"],
            [[e(x["id"]), e(x["purpose"]), e(x["expected"]), e(x["actual"]), pf(x["result"] == "PASS", "PASS", e(x["result"]))] for x in xc]))
    lk = read_json(LOCKED_RESULT)
    if lk:
        b, a = lk["before"], lk["after"]
        fmt = lambda v: f"{v:.4f}" if isinstance(v, float) else e(v)
        body = (f"<p>Prediction commit <code>{e(lk['prediction_commit'])}</code>; run {e(lk['run_utc'])}; {e(lk['ai_during_run'])}.</p>" +
                table(["Output", "Before", "After"], [[e(k), fmt(b[k]), fmt(a[k])] for k in b], numeric=(1, 2)))
    else:
        body = ("<p>Experiment LCI-01 changes one input: the base-case FAA certification and first paid service slip one year. "
                "<b>Status: not run.</b> The prediction in <code>docs/locked-changed-input.md</code> must be written by Tobey, committed and pushed first; "
                "<code>python locked_test.py</code> refuses to run otherwise, and the matching control on the left stays locked.</p>")
    out += card("Locked Changed-Input Record", body)
    return out


def page_ai(r, gate, changed, message=""):
    packet = load_json(SOURCE_PACKET)
    run_rec, review = AI.load_adopted(), AI.load_human_review()
    out = f'<div class="banner info">{e(message)}</div>' if message else ""
    status = (f"Adopted run <code>{e(run_rec['run_id'])}</code> ({e(run_rec['mode'])}, model {e(run_rec['model'])}); valid: "
              f"{pf(run_rec['validation']['valid'], 'yes', 'no')} - {e(run_rec['validation']['reason'])}" if run_rec else
              "<b>No AI evidence run is recorded.</b> Every evidence gate is closed and the decision uses the pre-certification probability set.")
    out += card("What the AI component does", f"""<p>A Purdue GenAI Studio model reads {len(packet['passages'])} verbatim passages from Joby's Q3 2026 Form 10-Q and
the Nov. 4, 2026 results release and classifies each as completed, projected, conditional or a risk, with a supporting quote. Code (<code>src/ai_validation.py</code>, guards G1-G10)
checks every item against the source text. Only a validated and human-approved item can open a gate: the gate picks which pre-written probability set the valuation uses and whether
eligibility test E1 can pass. The model never supplies a number, a probability, a valuation or a recommendation. Function: <code>src/ai_evidence.py :: classify_disclosures</code>.</p>
<p>{status}</p>
<p>Evidence state in force: <b>{e(gate['evidence_state'])}</b>. Type certificate issued: {e(gate['type_certificate_issued'])}. Paid eVTOL service: {e(gate['paid_evtol_service'])}.
Items awaiting your review: {e(gate['pending_human_review'] or 'none')}.</p><ul>{''.join(f'<li>{e(b)}</li>' for b in gate['basis'])}</ul>""")
    have_key = AI.api_configured()
    prompt = AI.build_prompt(packet)
    out += card("Run it", f"""<h3>A. Purdue GenAI Studio API</h3>
<p>API key found: {pf(have_key, 'yes', 'no - copy .env.example to .env, add GENAI_API_KEY, restart the app')}.</p>
<form method="post" action="/ai/run"><button type="submit">Call GenAI Studio and validate the reply</button></form>
<h3>B. Manual protocol (if the API is unavailable)</h3>
<p>Copy the exact prompt below into the GenAI Studio chat window, then paste the model's full reply here. The same guards run; the record is marked <code>manual</code>.</p>
<details><summary>Show the exact prompt</summary><pre>{e('SYSTEM:\n' + prompt['system'] + '\n\nUSER:\n' + prompt['user'])}</pre></details>
<form method="post" action="/ai/manual"><p><input name="model_label" placeholder="Model name as shown in GenAI Studio" style="width:320px;padding:5px"></p>
<textarea name="raw" rows="7" placeholder="Paste the model's full reply here"></textarea><p><button type="submit">Validate and record the pasted reply</button></p></form>""")
    if run_rec:
        disp = review.get("dispositions", {}) if review.get("run_id") == run_rec["run_id"] else {}
        blocks = []
        for it in run_rec["validation"]["items"]:
            item = it["item"] if isinstance(it["item"], dict) else {}
            guards = "".join(f"<li><b>{e(g['guard'])}</b>: {e(g['detail'])}</li>" for g in it["guards"]) or "<li>no guard fired</li>"
            d = disp.get(str(it["index"]))
            done = (f"<p>Human decision: <b>{e(d['decision'])}</b> by {e(d['reviewer'])} at {e(d['recorded_utc'])} - {e(d['reason'])}</p>" if d else "")
            form = f"""<form class="inline" method="post" action="/ai/review"><input type="hidden" name="run_id" value="{e(run_rec['run_id'])}">
<input type="hidden" name="index" value="{it['index']}"><select name="decision"><option>approve</option><option>modify</option><option>reject</option></select>
<input name="reason" placeholder="Reason (what you checked in the filing)"><input name="reviewer" placeholder="Your name"><button type="submit">Record</button></form>"""
            blocks.append(f"""<h3>[{it['index']}] {e(item.get('source_id', '?'))} - {e(item.get('classification', '?'))} / {e(item.get('gate_topic', '?'))} -
{pf(it['status'] == 'ACCEPTED', 'ACCEPTED', e(it['status']))}</h3>
<p>Claim: {e(item.get('claim', ''))}<br>Quote: <i>{e(item.get('evidence_quote', ''))}</i><br>Amount (USD m): {e(item.get('amount_usd_m'))} |
model uncertainty: {e(item.get('uncertainty', ''))} | model review status: {e(item.get('review_status', ''))}<br>
Relevance: {e(item.get('financial_relevance', ''))}<br>Conflicting evidence: {e(item.get('conflicting_evidence'))}</p><ul>{guards}</ul>{done}{form}""")
        out += card("Items, guard results and human review", "".join(blocks) +
                    f"<details><summary>Raw model reply (unedited)</summary><pre>{e(run_rec['raw_response'])}</pre></details>")
    runs = sorted((AI.RUNS).glob("*.json")) if AI.RUNS.exists() else []
    out += card("Run log", (table(["File", "Size"], [[e(p.name), f"{p.stat().st_size:,} bytes"] for p in runs], numeric=(1,)) if runs else
                            "<p>No runs recorded. Nothing on this page is simulated: until a real reply is recorded, the page says so.</p>") +
                "<p><small>Every run stores the prompt, the raw reply, the model name, and each guard result under <code>data/evidence/runs/</code>. "
                "Unit tests use labelled synthetic replies in <code>tests/test_ai_validation.py</code>; those are never written to this log.</small></p>")
    out += card("Source passages given to the model", table(["Id", "Filing date", "Source", "Passage"], [
        [e(p["source_id"]), e(p.get("source_date", "")), e(p.get("document", "") + " - " + p.get("locator", "")), e(p.get("text", ""))] for p in packet["passages"]]))
    return out


def page_method(r, gate, changed):
    snap = read_json(ROOT / "data" / "portfolio" / "data_snapshot.json", {})
    vs = read_json(OUT / "validation" / "validation_summary.json")
    integ = data()["integration"]
    out = card("How the system works", """<ol>
<li><b>Corporate component</b> (reused from Project 1, <code>joby/model.py</code>): a free-cash-flow-to-firm model of Joby Aviation with three scenarios, re-based to the Sept. 30, 2026 balance sheet.</li>
<li><b>Bridge</b> (new, <code>src/valuation.py</code>, <code>src/integration.py</code>): scenario values become one forward expected annual return; Project 1's initiate rule becomes an eligibility gate.</li>
<li><b>Investment component</b> (reused from Project 2, <code>p2/</code>): the Meridian mandate, trailing estimates and the minimum-volatility grid optimizer, called unchanged with the forward return and the gated issuer cap.</li>
<li><b>AI evidence component</b> (new, <code>src/ai_evidence.py</code>, <code>src/ai_validation.py</code>): classifies filing sentences; guarded; human-approved; selects the probability set and test E1.</li>
<li><b>Decision engine</b> (new, <code>src/decision_engine.py</code>): turns the results into the investment action and the system-use criteria.</li></ol>""")
    ps = integ["probability_sets"]
    out += card("Assumptions that are my judgment", table(["Assumption", "Value", "Why it matters"], [
        ["Scenario probabilities before certification (bear / base / bull)", " / ".join(pct(ps["PRE_CERT"][n], 0) for n in SCEN), "Drive the forward return; tested 0-100% bull"],
        ["After a certificate is evidenced", " / ".join(pct(ps["CERTIFIED"][n], 0) for n in SCEN), "Selected only by validated, approved AI evidence"],
        ["After paid service is evidenced", " / ".join(pct(ps["PAID_SERVICE"][n], 0) for n in SCEN), "Same"],
        ["Convergence horizon", f"{integ['convergence_horizon_years']} years", "Price is assumed to reach scenario value by then"],
        ["Beta / equity risk premium", f"{r['corporate']['beta']:g} / {pct(r['corporate']['equity_risk_premium'], 1)}", "Cost of equity"],
        ["Initiate price ceiling", f"{pct(integ['gate']['initiate_price_to_base_value_max'], 0)} of base value", "Project 1's margin of safety"],
        ["Minimum runway", f"{integ['gate']['min_runway_months']} months", "Project 1's liquidity trigger"]]))
    out += card("Limitations", """<ul>
<li>One company and one mandate. Nothing here generalises to other stocks without rebuilding the corporate model.</li>
<li>The scenario probabilities are not estimated from data. No history exists for certifying a new aircraft category.</li>
<li>Expected returns for the ETFs are 36-month trailing means, which Project 2's own holdout test showed are unstable.</li>
<li>Volatility, Sharpe ratio and the 95% loss are normal-distribution estimates from monthly data. No drawdown or tail measure is claimed for the forward portfolios.</li>
<li>The model value can be negative; equity value is floored at zero when computing returns.</li>
<li>Dilution assumes new shares are sold 10% below today's price. A lower price means more dilution than shown.</li>
<li>The AI component reads only the passages given to it. It cannot find a disclosure that is not in the packet.</li>
<li>Information cutoff Nov. 30, 2026. Nothing published after that date is used.</li></ul>""")
    files = snap.get("files", {})
    out += card("Data provenance", table(["File", "Rows", "Source", "SHA-256"], [
        [e(k), f"{v['rows']:,}", e(v["source"]), f"<code>{e(v['sha256'][:16])}...</code>"] for k, v in files.items()], numeric=(1,)) +
        f"<p>Downloaded {e(snap.get('downloaded_utc', 'n/a'))} by <code>tools/download_data.py</code>, filtered to the Nov. 30, 2026 cutoff. Corporate inputs: "
        "<code>data/corporate/joby_inputs_2026-11-30.json</code> (every value carries its filing source). Full list: <code>docs/source-register.md</code>.</p>")
    if vs:
        out += card("Validation status (written by python tools/run_validation.py)", table(["Check", "Result", "Detail"], [
            ["Regression against Project 1 and Project 2", pf(vs["regression_ok"]), e(vs["regression_note"])],
            ["Unit and integration tests", pf(vs["tests_ok"]), e(vs["tests_note"])],
            ["Cross-component tests", pf(vs["cross_ok"]), e(vs["cross_note"])],
            ["Robustness grid", pct(vs["robust_share"], 0) + " unchanged", f"{vs['robust_cells']} cells"]]))
    out += card("Documents", "<p>Read in the browser (useful while recording):</p><ul>" +
                "".join(f'<li><a href="/doc?f={k}">{e(v)}</a></li>' for k, v in DOCS.items()) + "</ul>")
    out += card("Reproduce", "<pre>python analysis.py              # baseline outputs\npython -m unittest discover -s tests\n"
                "python tools/run_validation.py  # tests, regression, cross-component tests\npython locked_test.py --check   # lock status (does not run the experiment)</pre>")
    return out


# ---------------------------------------------------------------- document viewer
DOCS = {"video-1-script": "Video 1 script", "video-2-script": "Video 2 script", "video-3-script": "Video 3 script", "visual-aids": "Visual aids in order",
        "decision-memo": "Decision memo", "validation-and-ai-use": "Validation and AI use",
        "locked-changed-input": "Locked Changed-Input Record", "methodology": "Methodology",
        "source-register": "Source register", "launch-post": "Launch post draft", "manifest": "Manifest",
        "recording-guide": "Recording guide", "rubric-audit": "Rubric audit"}


def _inline(text):
    import re
    t = e(text)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![*\w])\*([^*]+)\*(?![*\w])", r"<i>\1</i>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    return re.sub(r"&lt;(https?://[^&\s]+)&gt;", r'<a href="\1">\1</a>', t)


def render_markdown(md):
    """Small Markdown-to-HTML converter for the docs/ files: headings, tables, lists, code, paragraphs."""
    out, para, lines, i = [], [], md.split("\n"), 0

    def flush():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            flush()
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre>" + e("\n".join(lines[i + 1:j])) + "</pre>")
            i = j + 1
            continue
        if ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            body = [r for r in rows[1:] if not all(set(c) <= set("-: ") for c in r)]
            out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>" +
                       "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table>")
            continue
        if ln.startswith("#"):
            flush()
            n = min(len(ln) - len(ln.lstrip("#")), 3)
            out.append(f"<h{n + 1}>{_inline(ln.lstrip('#').strip())}</h{n + 1}>")
        elif ln.strip() == "---":
            flush()
            out.append("<hr>")
        elif ln.lstrip().startswith(("- ", "* ")) or (ln.lstrip()[:1].isdigit() and ". " in ln.lstrip()[:4]):
            flush()
            items = []
            while i < len(lines) and (lines[i].lstrip().startswith(("- ", "* ")) or (lines[i].lstrip()[:1].isdigit() and ". " in lines[i].lstrip()[:4])
                                      or (lines[i].startswith("  ") and lines[i].strip() and items)):
                cur = lines[i].lstrip()
                if cur.startswith(("- ", "* ")) or (cur[:1].isdigit() and ". " in cur[:4]):
                    items.append(cur.split(" ", 1)[1])
                else:
                    items[-1] += " " + cur
                i += 1
            out.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ul>")
            continue
        elif not ln.strip():
            flush()
        else:
            para.append(ln.strip())
        i += 1
    flush()
    return "\n".join(out)


def page_doc(name):
    if name not in DOCS:
        return None
    path = ROOT / "docs" / f"{name}.md"
    links = " | ".join(f'<a href="/doc?f={k}">{e(v)}</a>' for k, v in DOCS.items())
    body = (f'<section class="card" style="max-width:900px;font-size:16px;line-height:1.65">'
            f'<p><small>{links}</small></p>{render_markdown(path.read_text(encoding="utf-8"))}</section>')
    return shell("/doc", "", body, "", f"docs/{name}.md")


RENDER = {"/": page_executive, "/corporate": page_corporate, "/valuation": page_valuation, "/portfolio": page_portfolio,
          "/integration": page_integration, "/ai": page_ai, "/method": page_method}


def render(path, q, message=""):
    controls, errors, kept = parse_controls(q)
    try:
        r, gate = run(controls)
    except ValueError as error:           # InterfaceError and ScenarioError are ValueErrors
        errors.append(f"{error} The baseline is shown instead.")
        controls, kept = {}, {}
        try:
            r, gate = run({})
        except ValueError as fatal:
            return shell(path, "", f'<div class="banner err">The system cannot run on the frozen data: {e(fatal)}</div>', "")
    changed = bool(controls)
    qs = ("?" + urlencode(kept)) if kept else ""
    banners = "".join(f'<div class="banner err">{e(x)}</div>' for x in errors)
    if changed:
        banners += ('<div class="banner note">What-if view: ' + e(", ".join(f"{k}={v}" for k, v in kept.items())) +
                    '. The recommendation of record uses the baseline. <a href="' + e(path) + '">Reset to baseline</a></div>')
    if r.get("hypothetical_evidence"):
        banners += '<div class="banner note">HYPOTHETICAL evidence state selected by the user. It is not supported by a filing and is not part of the decision.</div>'
    stmt = f'<div class="stmt"><b>AI use.</b> {e(ST.AI_USE)}<br><b>Education, not investment advice.</b> {e(ST.EDUCATION)}</div>'
    fn = RENDER[path]
    body = fn(r, gate, changed, message) if path == "/ai" else fn(r, gate, changed)
    return shell(path, qs, stmt + banners + body, sidebar(path, q, kept),
                 f"Decision date {r['decision_date']} | JOBY {usd(r['corporate']['price'])} | 10-year Treasury {pct(r['interfaces']['risk_free']['risk_free_rate'], 2)}")


def shell(path, qs, body, side, sub=""):
    nav = "".join(f'<a class="{"on" if p == path else ""}" href="{p}{e(qs)}">{e(t)}</a>' for p, t in PAGES)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>JOBY / Meridian integrated system</title><style>{STYLE}</style></head><body>
<header><h1>Integrated Financial Analysis System: Joby Aviation and the Meridian Foundation Reserve</h1>
<p>FIN 43900 Capstone - Tobey Uhm - {e(sub)}</p></header><nav>{nav}</nav>
<div class="wrap"{'' if side else ' style="grid-template-columns:1fr"'}>{side}<main>{body}</main></div>
<footer>Fictional client. Education, not investment advice. Sources: docs/source-register.md.</footer></body></html>"""


# ---------------------------------------------------------------- server
class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.log_date_time_string(), fmt % args))

    def send_html(self, text, status=200):
        raw = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/doc":
            page = page_doc((parse_qs(url.query).get("f") or [""])[-1])
            return self.send_html(page or shell("", "", '<div class="banner err">Document not found.</div>', ""), 200 if page else 404)
        if url.path not in RENDER:
            return self.send_html(shell("", "", '<div class="banner err">Page not found.</div>', ""), 404)
        q = {k: v[-1] for k, v in parse_qs(url.query).items() if k in FIELDS}
        try:
            self.send_html(render(url.path, q))
        except Exception as error:           # show the failure instead of a blank page
            self.send_html(shell(url.path, "", f'<div class="banner err">Unexpected error: {e(type(error).__name__)}: {e(error)}</div>', ""), 500)

    def do_POST(self):
        url = urlparse(self.path)
        if (self.headers.get("Host") or "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.send_html("Forbidden", 403)
        length = int(self.headers.get("Content-Length") or 0)
        if length > 400_000:
            return self.send_html(shell("/ai", "", '<div class="banner err">Submission too large.</div>', ""), 413)
        form = {k: v[-1] for k, v in parse_qs(self.rfile.read(length).decode("utf-8", "replace")).items()}
        packet = load_json(SOURCE_PACKET)
        try:
            if url.path == "/ai/run":
                rec = AI.record_run(AI.classify_disclosures(packet), packet)
                msg = f"GenAI Studio reply recorded as {rec['run_id']}. Guards: {rec['validation']['counts']}. Review the items below."
            elif url.path == "/ai/manual":
                rec = AI.record_run(AI.manual_response(packet, form.get("raw", ""), form.get("model_label", "")), packet)
                msg = f"Pasted reply recorded as {rec['run_id']} (manual protocol). Guards: {rec['validation']['counts']}. Review the items below."
            elif url.path == "/ai/review":
                AI.save_disposition(form.get("run_id", ""), int(form.get("index", "-1")), form.get("decision", ""),
                                    form.get("reason", ""), form.get("reviewer", ""))
                msg = f"Decision recorded for item {form.get('index')}."
            else:
                return self.send_html("Not found", 404)
        except AI.AIUnavailable as error:
            msg = f"AI unavailable - nothing was recorded and the decision is unchanged: {error}"
        except ValueError as error:
            msg = f"Not recorded: {error}"
        _CACHE.clear()
        self.send_html(render("/ai", {}, msg))


def main():
    port = 8000
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    data()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Integrated JOBY / Meridian system running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
