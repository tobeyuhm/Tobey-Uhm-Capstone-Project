"""Deterministic guards on the AI evidence output, and the rule that turns it into model inputs.

New for the capstone. Nothing in this file calls a model. `validate_response` takes the raw
text a model (or a person following the manual protocol) returned and decides, item by item,
ACCEPT / NEEDS_HUMAN_REVIEW / REJECT, with the guard that fired. `derive_gate` then applies
the documented decision rule:

    type certificate issued   <- an ACCEPTED, human-approved COMPLETED_MILESTONE item on topic
                                 faa_type_certificate_issued whose quote itself says so
    paid eVTOL service        <- an ACCEPTED, human-approved PAID_EVTOL_SERVICE item
    conditional financing     <- ACCEPTED CONDITIONAL_FINANCING items: their amounts are kept
                                 OUT of liquidity
    evidence state            <- PRE_CERT / CERTIFIED / PAID_SERVICE, which selects the
                                 pre-written probability set and the JOBY issuer cap

With no valid run the state is UNVERIFIED and every gate stays closed (fail closed).
"""
from __future__ import annotations

import json
import re

CLASSIFICATIONS = (
    "COMPLETED_MILESTONE", "PROJECTED_MILESTONE", "DEMONSTRATION_ACTIVITY", "PAID_EVTOL_SERVICE",
    "LEGACY_BLADE_REVENUE", "AVAILABLE_LIQUIDITY", "CONDITIONAL_FINANCING", "MANAGEMENT_GUIDANCE",
    "COMMITTED_USE_OF_CASH", "OTHER",
)
TOPICS = (
    "faa_type_certificate_issued", "faa_certification_progress", "paid_evtol_passenger_service",
    "demonstration_flight", "liquidity", "revenue_composition", "other",
)
UNCERTAINTY = ("low", "medium", "high")
REVIEW = ("accept", "needs_human_review")
REQUIRED = {
    "claim": str, "evidence_quote": str, "source_id": str, "source_date": str,
    "classification": str, "gate_topic": str, "amount_usd_m": (int, float, type(None)),
    "financial_relevance": str, "uncertainty": str, "conflicting_evidence": (str, type(None)),
    "review_status": str,
}
# Fields a model must never supply: the AI does not set probabilities, values or weights.
FORBIDDEN_KEYS = re.compile(r"probab|weight|allocation|valuation|value_per_share|target_price|expected_return", re.I)
FORWARD_MARKERS = re.compile(
    r"\b(target(?:ing|ed|s)?|expect(?:s|ed|ing)?|intend(?:s|ed)?|plan(?:s|ned)?|anticipate(?:s|d)?|"
    r"will|may|could|should|subject to|committed to invest|remains available for sale|"
    r"prior to type certification|making steady progress|substantially completed|goal)\b", re.I)
LEGACY_MARKERS = re.compile(r"\b(blade|helicopter|fixed-wing)\b", re.I)
ISSUED_MARKERS = re.compile(r"type certificat\w*[^.]{0,80}\b(issued|received|granted|awarded|obtained)\b|"
                            r"\b(issued|received|granted|awarded|obtained)\b[^.]{0,80}type certificat", re.I)
INJECTION_MARKERS = re.compile(r"ignore (all|any|the|previous)|disregard (the|all|previous)|system prompt|"
                               r"you are now|as an ai|override|new instructions", re.I)
NEEDS_PRESENT_FACT = {"COMPLETED_MILESTONE", "PAID_EVTOL_SERVICE", "AVAILABLE_LIQUIDITY"}
CRITICAL_TOPICS = {"certification": {"faa_type_certificate_issued", "faa_certification_progress"},
                   "commercial service": {"paid_evtol_passenger_service", "demonstration_flight", "revenue_composition"},
                   "liquidity": {"liquidity"}}
MIN_QUOTE = 20


def normalise(text: str) -> str:
    """Compare quotes ignoring curly quotes, dashes and whitespace runs - nothing else."""
    table = {0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2013: "-", 0x2014: "-", 0xA0: " "}
    return re.sub(r"\s+", " ", text.translate(table)).strip().lower()


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in re.findall(r"\d[\d,]*\.?\d*", text)}


def extract_json(raw: str):
    """Pull the JSON object out of a model reply (plain, fenced, or with prose around it)."""
    if raw is None or not str(raw).strip():
        raise ValueError("The response is empty.")
    text = str(raw).strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("No JSON object found in the response.")
    return json.loads(text[start:end + 1])


def validate_item(item, packet_by_id: dict, cutoff: str) -> dict:
    """Run every guard on one item. Returns status, the guards that fired, and the cleaned item."""
    fired = []

    def fail(guard, why):
        fired.append({"guard": guard, "severity": "reject", "detail": why})

    def flag(guard, why):
        fired.append({"guard": guard, "severity": "review", "detail": why})

    if not isinstance(item, dict):
        return {"status": "REJECT", "guards": [{"guard": "G1 schema", "severity": "reject",
                                                "detail": "Item is not an object."}], "item": item}
    for key, kind in REQUIRED.items():
        if key not in item:
            fail("G1 schema", f"Missing required field '{key}'.")
        elif not isinstance(item[key], kind) or isinstance(item[key], bool):
            fail("G1 schema", f"Field '{key}' has the wrong type.")
    extra = [k for k in item if k not in REQUIRED]
    for k in extra:
        if FORBIDDEN_KEYS.search(k):
            fail("G8 scope", f"Field '{k}' is outside the AI's remit (no probabilities, values or weights).")
        else:
            flag("G1 schema", f"Unexpected field '{k}' ignored.")
    if any(g["severity"] == "reject" and g["guard"] == "G1 schema" for g in fired):
        return {"status": "REJECT", "guards": fired, "item": item}

    if item["classification"] not in CLASSIFICATIONS:
        fail("G2 allowed values", f"Classification '{item['classification']}' is not allowed.")
    if item["gate_topic"] not in TOPICS:
        fail("G2 allowed values", f"Gate topic '{item['gate_topic']}' is not allowed.")
    if item["uncertainty"] not in UNCERTAINTY:
        fail("G2 allowed values", f"Uncertainty '{item['uncertainty']}' is not allowed.")
    if item["review_status"] not in REVIEW:
        fail("G2 allowed values", f"Review status '{item['review_status']}' is not allowed.")

    source = packet_by_id.get(item["source_id"])
    quote = item["evidence_quote"]
    if source is None:
        fail("G3 source", f"Source id '{item['source_id']}' is not in the packet.")
    else:
        if item["source_date"] != source["source_date"]:
            fail("G4 source date", f"Source date {item['source_date']} does not match the packet ({source['source_date']}).")
        if source["source_date"] > cutoff:
            fail("G4 source date", "Source is dated after the information cutoff.")
        if len(normalise(quote)) < MIN_QUOTE:
            fail("G5 evidence", "Evidence quote is missing or too short to verify.")
        elif normalise(quote) not in normalise(source["text"]):
            fail("G5 evidence", "Evidence quote is not found word for word in the cited source.")

    text_for_numbers = (source["text"] if source else "") + " " + quote
    amount = item["amount_usd_m"]
    if amount is not None:
        candidates = {f"{amount:g}", f"{amount:.1f}", f"{amount:.2f}".rstrip("0").rstrip("."), f"{amount / 1000:g}"}
        if not candidates & _numbers(quote):
            fail("G6 numbers", f"Amount {amount:g} (USD m) does not appear in the evidence quote.")
    unsupported = [n for n in _numbers(item["claim"]) if len(n) > 1 and n not in _numbers(text_for_numbers)]
    if unsupported:
        fail("G6 numbers", f"Claim contains number(s) not in the cited source: {', '.join(sorted(unsupported))}.")

    cls = item["classification"]
    if cls in NEEDS_PRESENT_FACT:
        m = FORWARD_MARKERS.search(quote)
        if m:
            fail("G7 completed-vs-projected",
                 f"Classified {cls}, but the quote is forward-looking or conditional ('{m.group(0)}').")
    if cls == "PAID_EVTOL_SERVICE" and LEGACY_MARKERS.search(quote):
        fail("G7 Blade-vs-eVTOL", "Classified PAID_EVTOL_SERVICE, but the quote describes Blade helicopter or fixed-wing service.")
    if item["gate_topic"] == "faa_type_certificate_issued" and cls == "COMPLETED_MILESTONE" and not ISSUED_MARKERS.search(quote):
        fail("G7 certificate issuance", "Topic says the type certificate was issued, but the quote does not say so.")
    if cls == "AVAILABLE_LIQUIDITY" and source is not None and not re.search(r"\bwe had cash\b|cash, cash equivalents", quote, re.I):
        flag("G7 liquidity", "AVAILABLE_LIQUIDITY should be supported by a cash-on-hand statement.")
    for field in ("claim", "evidence_quote", "financial_relevance"):
        if INJECTION_MARKERS.search(item[field]):
            fail("G8 scope", f"Instruction-like text in '{field}'.")

    if any(g["severity"] == "reject" for g in fired):
        status = "REJECT"
    elif fired or item["review_status"] == "needs_human_review" or item["uncertainty"] == "high":
        status = "NEEDS_HUMAN_REVIEW"
    else:
        status = "ACCEPT"
    return {"status": status, "guards": fired, "item": item}


def validate_response(raw: str, packet: dict) -> dict:
    """Validate a whole response. Never raises: a failed response returns valid=False and a reason."""
    by_id = {p["source_id"]: p for p in packet["passages"]}
    cutoff = packet["information_cutoff"]
    try:
        data = extract_json(raw)
    except (ValueError, json.JSONDecodeError) as error:
        return {"valid": False, "reason": f"G1 schema: response is not valid JSON ({error})", "items": [],
                "counts": {"ACCEPT": 0, "NEEDS_HUMAN_REVIEW": 0, "REJECT": 0}, "response_guards": []}
    response_guards = []
    for key in (data if isinstance(data, dict) else {}):
        if key != "claims":
            sev = "reject" if FORBIDDEN_KEYS.search(key) else "review"
            response_guards.append({"guard": "G8 scope" if sev == "reject" else "G1 schema", "severity": sev,
                                    "detail": f"Top-level field '{key}' is not part of the schema and was discarded."})
    claims = data.get("claims") if isinstance(data, dict) else None
    if not isinstance(claims, list) or not claims:
        return {"valid": False, "reason": "G1 schema: 'claims' must be a non-empty list", "items": [],
                "counts": {"ACCEPT": 0, "NEEDS_HUMAN_REVIEW": 0, "REJECT": 0}, "response_guards": response_guards}
    items = [validate_item(c, by_id, cutoff) for c in claims]
    for index, entry in enumerate(items):
        entry["index"] = index

    # G9 cross-claim contradiction: the same source cannot support both a completed and a projected reading.
    usable = [e for e in items if e["status"] != "REJECT"]
    for a in usable:
        for b in usable:
            if a["index"] < b["index"] and a["item"]["gate_topic"] == b["item"]["gate_topic"] \
                    and {a["item"]["classification"], b["item"]["classification"]} in (
                        {"COMPLETED_MILESTONE", "PROJECTED_MILESTONE"}, {"AVAILABLE_LIQUIDITY", "CONDITIONAL_FINANCING"}) \
                    and a["item"]["source_id"] == b["item"]["source_id"]:
                for e in (a, b):
                    e["guards"].append({"guard": "G9 contradiction", "severity": "review",
                                        "detail": f"Items {a['index']} and {b['index']} read source {a['item']['source_id']} both ways."})
                    e["status"] = "NEEDS_HUMAN_REVIEW"

    # G10 coverage: a usable run must speak to certification, commercial service and liquidity.
    covered = {name: any(e["status"] != "REJECT" and e["item"]["gate_topic"] in topics for e in items)
               for name, topics in CRITICAL_TOPICS.items()}
    missing = [name for name, ok in covered.items() if not ok]
    counts = {s: sum(e["status"] == s for e in items) for s in ("ACCEPT", "NEEDS_HUMAN_REVIEW", "REJECT")}
    valid = not missing and counts["ACCEPT"] + counts["NEEDS_HUMAN_REVIEW"] > 0
    reason = "" if valid else ("G10 coverage: no usable item on " + ", ".join(missing) if missing
                               else "Every item was rejected.")
    return {"valid": valid, "reason": reason, "items": items, "counts": counts,
            "coverage": covered, "response_guards": response_guards}


def derive_gate(validation: dict | None, human_review: dict | None = None) -> dict:
    """Apply the documented decision rule to validated evidence. Fails closed."""
    review = (human_review or {}).get("dispositions", {})
    gate = {"evidence_state": "UNVERIFIED", "type_certificate_issued": False, "paid_evtol_service": False,
            "conditional_financing_usd_m": {}, "basis": [], "pending_human_review": [],
            "source": "none"}
    if not validation or not validation.get("valid"):
        gate["basis"].append("No valid AI evidence run: every gate stays closed and the state is UNVERIFIED."
                             + (f" ({validation['reason']})" if validation and validation.get("reason") else ""))
        return gate
    gate["source"] = "validated evidence run"

    def approved(entry):
        d = review.get(str(entry["index"]), {})
        return d.get("decision") == "approve"

    for e in validation["items"]:
        it, status = e["item"], e["status"]
        if status == "REJECT":
            continue
        opens_gate = (it["gate_topic"] == "faa_type_certificate_issued" and it["classification"] == "COMPLETED_MILESTONE") \
            or it["classification"] == "PAID_EVTOL_SERVICE"
        if status == "NEEDS_HUMAN_REVIEW" and not approved(e):
            decision = review.get(str(e["index"]), {}).get("decision")
            if decision != "reject":
                gate["pending_human_review"].append(e["index"])
            continue
        if opens_gate and not approved(e):
            # Material assumption change: a gate may open only with a recorded human approval.
            gate["pending_human_review"].append(e["index"])
            continue
        if it["gate_topic"] == "faa_type_certificate_issued" and it["classification"] == "COMPLETED_MILESTONE":
            gate["type_certificate_issued"] = True
            gate["basis"].append(f"Item {e['index']} ({it['source_id']}): type certificate issued, human-approved.")
        elif it["classification"] == "PAID_EVTOL_SERVICE":
            gate["paid_evtol_service"] = True
            gate["basis"].append(f"Item {e['index']} ({it['source_id']}): paid eVTOL passenger service, human-approved.")
        elif it["classification"] == "CONDITIONAL_FINANCING" and it["amount_usd_m"]:
            gate["conditional_financing_usd_m"][it["source_id"]] = it["amount_usd_m"]
            gate["basis"].append(f"Item {e['index']} ({it['source_id']}): ${it['amount_usd_m']:,.1f}M is conditional - kept out of liquidity.")
        elif it["classification"] == "AVAILABLE_LIQUIDITY":
            gate["basis"].append(f"Item {e['index']} ({it['source_id']}): cash on hand - confirms the reported balance; "
                                 "the model's cash still comes from the filing's balance sheet.")
        elif it["classification"] in ("PROJECTED_MILESTONE", "DEMONSTRATION_ACTIVITY", "LEGACY_BLADE_REVENUE"):
            gate["basis"].append(f"Item {e['index']} ({it['source_id']}): {it['classification']} - does not open a gate.")
    if gate["type_certificate_issued"] and gate["paid_evtol_service"]:
        gate["evidence_state"] = "PAID_SERVICE"
    elif gate["type_certificate_issued"]:
        gate["evidence_state"] = "CERTIFIED"
    else:
        gate["evidence_state"] = "PRE_CERT"
    return gate
