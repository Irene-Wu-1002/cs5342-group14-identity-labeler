"""Batch runner. Gold annotations are never passed into the moderation engine."""

import argparse
import json
from pathlib import Path
import time

from .io import read_dataset


def run_batch(labeler, rows: list[dict], output: Path) -> dict:
    records = []
    for row in rows:
        start = time.perf_counter()
        requests_before = labeler.reader.network_requests
        try:
            # Only the input identifier crosses the moderation boundary. Labels,
            # gold_decision, case_type, and annotations cannot affect prediction.
            record = labeler.explain_post(row["URL"]).to_dict()
            record["status"] = ("insufficient_data" if record["decision"] == "insufficient_data"
                                else "ok")
        except Exception as exc:
            # Preserve failures as failures. Never silently score them as safe.
            record = {"post_id": row["URL"], "author_did": "", "status": "error",
                      "decision": None, "labels": None, "reasons": [], "pairs": [],
                      "error_type": type(exc).__name__, "error": str(exc)}
        record["latency_ms"] = round((time.perf_counter() - start) * 1000, 3)
        record["network_requests"] = labeler.reader.network_requests - requests_before
        records.append(record)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    summary = {"total": len(records), "ok": sum(r["status"] == "ok" for r in records),
               "errors": sum(r["status"] == "error" for r in records),
               "insufficient_data": sum(r["status"] == "insufficient_data" for r in records),
               "output": str(output), "mode": "offline" if labeler.snapshots is not None else "live"}
    return summary


def main(argv=None) -> int:
    from policy_proposal_labeler import AutomatedLabeler
    parser = argparse.ArgumentParser(description="Read-only identity risk labeler")
    parser.add_argument("--data", type=Path, default=Path("data.csv"))
    parser.add_argument("--input-dir", type=Path, default=Path("config"))
    parser.add_argument("--output", type=Path, default=Path("outputs/predictions.jsonl"))
    parser.add_argument("--advanced", action="store_true", help="Enable Person 2's detector")
    args = parser.parse_args(argv)
    try:
        labeler = AutomatedLabeler(None, args.input_dir)
        if args.advanced:
            from .advanced import AdvancedDetector
            labeler.engine.detectors += (AdvancedDetector(),)
        summary = run_batch(labeler, read_dataset(args.data), args.output)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Configuration/data error: {exc}\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if summary["errors"] else 0
