"""Load every frozen input once, and refuse inputs that are missing, stale or out of period.

New for the capstone. The portfolio loaders themselves (Prices, TreasuryCurve) are Project 2's.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from joby import model as joby_model
from p2.data import Prices, TreasuryCurve, load_config

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
INTEGRATION = DATA / "assumptions" / "integration.json"
SOURCE_PACKET = DATA / "evidence" / "source_packet.json"
RECOMMENDATION = ROOT / "config" / "recommendation.json"


class InterfaceError(ValueError):
    """A shared input or an interface between the two components failed its contract."""


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_all():
    """Return the frozen inputs of both components plus the integration assumptions."""
    mandate = load_config()
    return {
        "corporate": joby_model.load_inputs(),
        "mandate": mandate,
        "prices": Prices.load(assets=mandate["assets"]),
        "curve": TreasuryCurve.load(),
        "integration": load_json(INTEGRATION),
    }


def load_p2_frozen():
    """Project 2's own frozen files (decision of Oct. 30, 2026), kept for the regression test."""
    folder = DATA / "portfolio" / "p2_frozen_2026-10"
    mandate = load_json(DATA / "assumptions" / "mandate_p2_2026-10-30.json")
    return {
        "mandate": mandate,
        "prices": Prices.load(folder / "prices_monthly.csv", assets=mandate["assets"]),
        "curve": TreasuryCurve.load(folder / "treasury_curve_daily.csv"),
    }


def check_dates(corporate, mandate, integration):
    """Both components and the integration layer must share one decision date."""
    d = integration["decision_date"]
    found = {"corporate valuation_date": corporate.get("valuation_date"),
             "mandate decision_as_of": mandate.get("decision_as_of"),
             "integration decision_date": d}
    if len(set(found.values())) != 1:
        raise InterfaceError(f"Decision dates disagree across components: {found}")
    if mandate["last_price_month"] != d[:7]:
        raise InterfaceError(f"Last price month {mandate['last_price_month']} is not the decision month {d[:7]}")
    age = (date.fromisoformat(d) - date.fromisoformat(corporate["balance_sheet_date"])).days
    limit = integration["tolerances"]["corporate_data_max_age_days"]
    if age < 0:
        raise InterfaceError("Balance sheet is dated after the decision date (look-ahead).")
    if age > limit:
        raise InterfaceError(f"Corporate balance sheet is {age} days old on the decision date (limit {limit}): stale.")
    return {"decision_date": d, "balance_sheet_age_days": age}
