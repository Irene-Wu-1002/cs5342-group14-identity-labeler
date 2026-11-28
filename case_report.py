"""Person 3: per-case-type test report for a predictions file (standard library only).

Joins outputs/*.jsonl (from policy_proposal_labeler.py) with the gold decisions
in data.csv, then shows which case types pass, the decision confusion table, and
every mismatch with its design note. This is the "what broke and why" view for
debugging and the demo; Person 4's evaluation computes the final metrics.

Usage:
    python3 policy_proposal_labeler.py                       # writes outputs/predictions.jsonl
    python3 case_report.py
    python3 case_report.py --predictions outputs/advanced.jsonl --split test --mistakes
"""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

DECISIONS = ["needs_review", "disclosure_needed", "allow", "insufficient_data", "error"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("data.csv"))
    parser.add_argument("--predictions", type=Path, default=Path("outputs/predictions.jsonl"))
    parser.add_argument("--split", default="test", help="dev, test, or all")
    parser.add_argument("--mistakes", action="store_true", help="list every mismatched case")
    args = parser.parse_args(argv)

    with args.data.open(encoding="utf-8-sig", newline="") as stream:
        gold = {r["URL"]: r for r in csv.DictReader(stream)
                if args.split == "all" or r.get("split", "dev") == args.split}
    predicted = {}
    for line in args.predictions.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        predicted[record["post_id"]] = record["decision"] or "error"
    missing = [url for url in gold if url not in predicted]
    if missing:
        raise SystemExit(f"{len(missing)} {args.split} cases have no prediction; rerun the labeler on {args.data}.")

    confusion, by_type, mistakes = Counter(), defaultdict(lambda: [0, 0]), []
    for url, row in gold.items():
        decision = predicted[url]
        confusion[(row["gold_decision"], decision)] += 1
        stats = by_type[(row["gold_decision"], row["case_type"])]
        stats[1] += 1
        if decision == row["gold_decision"]:
            stats[0] += 1
        else:
            mistakes.append((row, decision))

    correct = sum(s[0] for s in by_type.values())
    print(f"{args.split} split: {correct}/{len(gold)} decisions match gold ({correct / len(gold):.1%})\n")
    print("gold \\ predicted".ljust(20) + "".join(d[:12].rjust(14) for d in DECISIONS))
    for g in DECISIONS[:4]:
        print(g.ljust(20) + "".join(str(confusion[(g, p)]).rjust(14) for p in DECISIONS))

    print("\nBy case type (correct/total):")
    for (g, case_type), (ok, total) in sorted(by_type.items()):
        flag = "" if ok == total else "   <-- check"
        print(f"  [{g:17s}] {case_type:30s} {ok:3d}/{total:<3d}{flag}")

    if args.mistakes:
        print("\nMismatches:")
        for row, decision in mistakes:
            print(f"  gold={row['gold_decision']:17s} got={decision:17s} {row['URL'].split('/')[4]}\n"
                  f"      {row['case_type']}: {row.get('notes', '')}")


if __name__ == "__main__":
    main()
