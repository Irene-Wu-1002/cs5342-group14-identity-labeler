"""Person 3: blind annotation workflow for the evaluation split (standard library only).

1. Make batches: every teammate gets their own cases plus a shared overlap set.
       python3 annotation_tools.py make-batches --annotators Irene Kanta Rita Manaswita
   Writes annotation/batch_<name>.csv. Batches hide gold_decision, case_type,
   difficulty and notes. The overlap cases (default 20) are labeled by everyone
   so we can report inter-annotator agreement.

2. Each person fills `annotator_decision` with one of
       allow / needs_review / disclosure_needed / insufficient_data
   following docs/ANNOTATION_GUIDELINES.md (optional: confidence 1-3, comment).

3. Merge:
       python3 annotation_tools.py merge
   Prints each annotator's agreement with the designed gold label (percent and
   Cohen's kappa), Fleiss' kappa on the overlap set, and writes
   annotation/disagreements.csv for team adjudication. Gold changes are made in
   build_eval_dataset.py, then data.csv is rebuilt.
"""

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "annotation"
DECISIONS = ("allow", "needs_review", "disclosure_needed", "insufficient_data")
BATCH_COLUMNS = ["URL", "author_handle", "author_display_name", "author_bio", "avatar_looks_like",
                 "account_age_days", "previous_handles", "post_text",
                 "annotator_decision", "confidence", "comment"]


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def describe_avatar(author, references):
    """Text stand-in for looking at the avatar picture (hashes are unreadable to people)."""
    phash = author.get("avatar_phash", "")
    if not phash:
        return "no avatar"
    for ref in references:
        ref_hash = ref["profile"].get("avatar_phash", "")
        if ref_hash and bin(int(phash, 16) ^ int(ref_hash, 16)).count("1") <= 8:
            same = author["did"] == ref["profile"]["did"]
            return f"{'same as' if same else 'near-copy of'} {ref['profile']['handle']}'s avatar"
    return "own/unrelated avatar"


def age_days(author, today="2026-11-25T00:00:00Z"):
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    try:
        return (datetime.strptime(today, fmt) - datetime.strptime(author.get("created_at", ""), fmt)).days
    except ValueError:
        return ""


def make_batches(args):
    rows = [r for r in read_csv(args.data) if r.get("split") == "test"]
    snapshots = json.loads(Path(args.snapshots).read_text(encoding="utf-8"))
    references = json.loads(Path(args.references).read_text(encoding="utf-8"))
    random.Random(args.seed).shuffle(rows)
    overlap, rest = rows[:args.overlap], rows[args.overlap:]
    own = defaultdict(list)
    for i, row in enumerate(rest):
        own[args.annotators[i % len(args.annotators)]].append(row)

    OUT_DIR.mkdir(exist_ok=True)
    for name in args.annotators:
        batch = overlap + own[name]
        random.Random(f"{args.seed}-{name}").shuffle(batch)  # overlap cases are not marked
        path = OUT_DIR / f"batch_{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=BATCH_COLUMNS)
            writer.writeheader()
            for row in batch:
                post = snapshots[row["URL"]]
                author = post["author"]
                writer.writerow({
                    "URL": row["URL"], "author_handle": author["handle"],
                    "author_display_name": author["display_name"], "author_bio": author["bio"],
                    "avatar_looks_like": describe_avatar(author, references),
                    "account_age_days": age_days(author),
                    "previous_handles": ";".join(author.get("previous_handles", [])),
                    "post_text": post["text"], "annotator_decision": "", "confidence": "", "comment": "",
                })
        print(f"{path.relative_to(ROOT)}: {len(batch)} cases ({len(own[name])} own + {len(overlap)} overlap)")
    (OUT_DIR / "overlap_urls.txt").write_text("\n".join(r["URL"] for r in overlap) + "\n", encoding="utf-8")


def cohen_kappa(pairs):
    """Multi-class Cohen's kappa for (annotator, gold) pairs."""
    n = len(pairs)
    if not n:
        return float("nan")
    observed = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(left[c] * right[c] for c in DECISIONS) / (n * n)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def fleiss_kappa(items):
    """Fleiss' kappa; `items` is a list of decision lists, one list per case."""
    items = [votes for votes in items if len(votes) >= 2]
    if not items:
        return float("nan")
    agreement, totals, ratings = [], Counter(), 0
    for votes in items:
        n, counts = len(votes), Counter(votes)
        agreement.append(sum(k * (k - 1) for k in counts.values()) / (n * (n - 1)))
        totals.update(counts)
        ratings += n
    p_bar = sum(agreement) / len(items)
    p_e = sum((totals[c] / ratings) ** 2 for c in DECISIONS)
    return 1.0 if p_e == 1 else (p_bar - p_e) / (1 - p_e)


def merge(args):
    data = {r["URL"]: r for r in read_csv(args.data) if r.get("split") == "test"}
    overlap_path = OUT_DIR / "overlap_urls.txt"
    overlap = set(overlap_path.read_text().split()) if overlap_path.exists() else set()
    votes, comments = defaultdict(dict), defaultdict(list)
    for path in sorted(OUT_DIR.glob("batch_*.csv")):
        name = path.stem[len("batch_"):]
        for row in read_csv(path):
            decision = row["annotator_decision"].strip().lower()
            if not decision:
                continue
            if decision not in DECISIONS:
                raise SystemExit(f"{path.name}: unknown decision '{decision}' for {row['URL']}")
            votes[row["URL"]][name] = decision
            if row.get("comment"):
                comments[row["URL"]].append(f"{name}: {row['comment']}")
    if not votes:
        print("No filled-in annotations yet in annotation/batch_*.csv.")
        return

    print(f"Annotated cases: {len(votes)}/{len(data)}")
    pairs = defaultdict(list)
    for url, by_name in votes.items():
        for name, decision in by_name.items():
            pairs[name].append((decision, data[url]["gold_decision"]))
    for name, items in sorted(pairs.items()):
        agree = sum(a == b for a, b in items) / len(items)
        print(f"  {name}: {len(items)} cases, {agree:.1%} agree with gold, Cohen's kappa {cohen_kappa(items):.2f}")
    shared = [list(votes[u].values()) for u in overlap if u in votes]
    print(f"Fleiss' kappa on {len(shared)} overlap cases: {fleiss_kappa(shared):.2f}")

    disputed = [u for u, v in votes.items() if any(d != data[u]["gold_decision"] for d in v.values())]
    out = OUT_DIR / "disagreements.csv"
    with out.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["URL", "case_type", "gold_decision", "votes", "comments"])
        for url in sorted(disputed):
            writer.writerow([url, data[url]["case_type"], data[url]["gold_decision"],
                             ";".join(f"{n}={d}" for n, d in sorted(votes[url].items())),
                             " | ".join(comments[url])])
    print(f"{len(disputed)} cases for team discussion -> {out.relative_to(ROOT)}")
    print("By case type:", dict(Counter(data[u]["case_type"] for u in disputed)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    batches = sub.add_parser("make-batches")
    batches.add_argument("--annotators", nargs="+", default=["Irene", "Kanta", "Rita", "Manaswita"])
    batches.add_argument("--overlap", type=int, default=20)
    batches.add_argument("--seed", type=int, default=5342)
    batches.add_argument("--data", default=ROOT / "data.csv")
    batches.add_argument("--snapshots", default=ROOT / "config" / "snapshots.json")
    batches.add_argument("--references", default=ROOT / "config" / "protected_identities.json")
    batches.set_defaults(func=make_batches)
    merger = sub.add_parser("merge")
    merger.add_argument("--data", default=ROOT / "data.csv")
    merger.set_defaults(func=merge)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
