"""Bear / base / bull scenario builders on top of Project 1's scenario helpers.

New for the capstone. `delayed_certification` and `accelerated_execution` are Project 1's
functions, called unchanged; this file only decides which helper each named scenario uses and
validates the probability sets.
"""
from __future__ import annotations

from joby import model as M

NAMES = ("bear", "base", "bull")


class ScenarioError(ValueError):
    pass


def build(corporate: dict, spec: dict) -> dict:
    """Return the corporate input dictionary for one scenario specification."""
    delay = spec.get("delay_years", 0)
    if not isinstance(delay, int) or not 0 <= delay <= 4:
        raise ScenarioError("delay_years must be a whole number from 0 to 4")
    mult = spec.get("fleet_multiplier", 1.0)
    fare = spec.get("revenue_per_hour_multiplier", 1.0)
    if not 0 < mult <= 5 or not 0 < fare <= 5:
        raise ScenarioError("fleet and fare multipliers must be above 0 and at most 5")
    inputs = M.accelerated_execution(corporate) if spec.get("accelerated") else corporate
    if delay:
        inputs = M.delayed_certification(inputs, delay)
    return M.with_changes(inputs, fleet_multiplier=mult, revenue_per_hour_multiplier=fare)


def check_probabilities(probs: dict) -> dict:
    if set(probs) != set(NAMES):
        raise ScenarioError(f"Probabilities must be given for exactly {NAMES}")
    for name, p in probs.items():
        if not isinstance(p, (int, float)) or p != p or p < 0 or p > 1:
            raise ScenarioError(f"Probability for {name} must be between 0 and 1 (got {p!r})")
    total = sum(probs.values())
    if abs(total - 1.0) > 1e-6:
        raise ScenarioError(f"Scenario probabilities must sum to 100% (they sum to {total:.2%})")
    return {n: float(probs[n]) for n in NAMES}
