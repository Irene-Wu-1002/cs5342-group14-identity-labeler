"""Person 3 helper: save public post/profile inputs for reproducible offline runs."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import time

from identity_labeler.client import BlueskyReader
from identity_labeler.io import read_dataset


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("private-data/snapshots.json"))
    parser.add_argument("--delay", type=float, default=0.2, help="Seconds between posts")
    args = parser.parse_args(argv)
    if args.delay < 0:
        parser.error("--delay must not be negative")
    reader = BlueskyReader()
    started_at = datetime.now(timezone.utc).isoformat()
    snapshots, errors = {}, []
    for row in read_dataset(args.data):
        url = row["URL"]
        try:
            snapshots[url] = asdict(reader.get_post(url))
        except Exception as exc:
            errors.append({"URL": url, "error_type": type(exc).__name__, "error": str(exc)})
        time.sleep(args.delay)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshots, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    error_path = args.output.with_suffix(".errors.json")
    error_path.write_text(json.dumps(errors, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    metadata = {"collection_started_at": started_at,
                "collection_completed_at": datetime.now(timezone.utc).isoformat(),
                "api": "https://public.api.bsky.app", "saved": len(snapshots),
                "errors": len(errors), "network_requests": reader.network_requests,
                "context": "Profiles reflect collection time, not necessarily post publication time."}
    args.output.with_suffix(".meta.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"saved": len(snapshots), "errors": len(errors),
                      "network_requests": reader.network_requests, "output": str(args.output)}))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
