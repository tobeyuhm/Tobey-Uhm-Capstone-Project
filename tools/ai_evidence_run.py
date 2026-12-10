"""Run the AI evidence component from the command line.

    python tools/ai_evidence_run.py --show-prompt            print the exact prompt (manual protocol step 1)
    python tools/ai_evidence_run.py --list-models            ask GenAI Studio which model ids your key can use
    python tools/ai_evidence_run.py --api [--model ID]       call Purdue GenAI Studio, validate, record, adopt
    python tools/ai_evidence_run.py --manual reply.txt --model-label "NAME"
                                                             manual protocol: validate and record a pasted reply

Needs GENAI_API_KEY in the environment or in .env for --api and --list-models. Every run is
saved in full (prompt, raw reply, guard results) under data/evidence/runs/.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import ai_evidence as A                               # noqa: E402
from src.data_loader import SOURCE_PACKET, load_json           # noqa: E402


def summarise(record):
    v = record["validation"]
    print(f"\nRun {record['run_id']} | mode {record['mode']} | model {record['model']}")
    print(f"Valid: {v['valid']} {v['reason']} | counts {v['counts']}")
    for e in v["items"]:
        it = e["item"] if isinstance(e["item"], dict) else {}
        print(f"  [{e['index']}] {e['status']:<18} {it.get('source_id', '?')} {it.get('classification', '?')} / {it.get('gate_topic', '?')}")
        for g in e["guards"]:
            print(f"        {g['guard']}: {g['detail']}")
    gate = A.current_gate()
    print(f"\nEvidence state now: {gate['evidence_state']} | awaiting your review: {gate['pending_human_review']}")
    print("Review each flagged or rejected item on the app's 'AI evidence' page and record your decision there.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show-prompt", action="store_true")
    ap.add_argument("--list-models", action="store_true")
    ap.add_argument("--api", action="store_true")
    ap.add_argument("--manual", metavar="FILE")
    ap.add_argument("--model")
    ap.add_argument("--model-label")
    args = ap.parse_args()
    packet = load_json(SOURCE_PACKET)
    if args.show_prompt:
        p = A.build_prompt(packet)
        print("===== SYSTEM =====\n" + p["system"] + "\n\n===== USER =====\n" + p["user"])
    elif args.list_models:
        try:
            print("\n".join(A.list_models()))
        except A.AIUnavailable as error:
            sys.exit(f"AI unavailable: {error}")
    elif args.api:
        try:
            result = A.classify_disclosures(packet, model=args.model)
        except A.AIUnavailable as error:
            sys.exit(f"AI unavailable: {error}\nNothing was recorded. Use the manual protocol (README, 'If the API fails').")
        summarise(A.record_run(result, packet))
    elif args.manual:
        raw = Path(args.manual).read_text(encoding="utf-8")
        summarise(A.record_run(A.manual_response(packet, raw, args.model_label or ""), packet))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
