"""Person 3: integrity checks for data.csv, snapshots and the reference index.

Run with the rest of the suite: python3 -m unittest discover -s tests -v
"""

import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import build_eval_dataset
from identity_labeler.io import load_references, load_snapshots, read_dataset

ROOT = Path(__file__).resolve().parents[1]
DECISION_LABELS = {"allow": [], "insufficient_data": [], "needs_review": ["potential-impersonation"],
                   "disclosure_needed": ["disclosure-needed"]}


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_dataset(ROOT / "data.csv")
        cls.test_rows = [r for r in cls.rows if r["split"] == "test"]
        cls.snapshots = load_snapshots(ROOT / "config" / "snapshots.json")
        cls.raw_snapshots = json.loads((ROOT / "config" / "snapshots.json").read_text(encoding="utf-8"))
        cls.references = load_references(ROOT / "config" / "protected_identities.json")

    def test_splits(self):
        self.assertEqual({r["split"] for r in self.rows}, {"dev", "test"})
        self.assertTrue(140 <= len(self.test_rows) <= 200, "assignment asks for ~150 test posts")

    def test_every_url_has_a_snapshot(self):
        for row in self.rows:
            self.assertIn(row["URL"], self.snapshots)

    def test_labels_match_gold_decision(self):
        for row in self.rows:
            with self.subTest(url=row["URL"]):
                self.assertEqual(json.loads(row["Labels"]), DECISION_LABELS[row["gold_decision"]])

    def test_class_balance_allows_precision_and_recall(self):
        positives = sum(r["gold_decision"] == "needs_review" for r in self.test_rows)
        self.assertTrue(0.25 <= positives / len(self.test_rows) <= 0.5)

    def test_case_types_are_single_decision_and_documented(self):
        guidelines = (ROOT / "docs" / "ANNOTATION_GUIDELINES.md").read_text(encoding="utf-8")
        decisions = {}
        for row in self.test_rows:
            decisions.setdefault(row["case_type"], set()).add(row["gold_decision"])
        for case_type, values in decisions.items():
            self.assertEqual(len(values), 1, f"{case_type} mixes gold decisions")
            self.assertIn(f"`{case_type}`", guidelines)

    def test_all_test_identities_are_fictional(self):
        for row in self.test_rows:
            author = self.snapshots[row["URL"]].author
            self.assertTrue(author.handle.endswith(".example"), author.handle)
            self.assertTrue(author.did.startswith("did:plc:eval"), author.did)

    def test_genuine_reference_cases_use_indexed_dids(self):
        indexed = {r.profile.did for r in self.references}
        genuine = [r for r in self.test_rows if r["case_type"] == "genuine_reference"]
        self.assertEqual(len(genuine), len(indexed) - 1)  # all but the dev-only Alex Rivera
        for row in genuine:
            self.assertIn(self.snapshots[row["URL"]].author.did, indexed)

    def test_no_author_appears_in_both_splits(self):
        """Split by author DID so the test set never leaks a tuning example."""
        dev = {self.snapshots[r["URL"]].author.did for r in self.rows if r["split"] == "dev"}
        test = {self.snapshots[r["URL"]].author.did for r in self.test_rows}
        self.assertFalse(dev & test)

    def test_person2_metadata_present(self):
        for row in self.test_rows:
            author = self.raw_snapshots[row["URL"]]["author"]
            for key in ("avatar_phash", "created_at", "followers_count", "previous_handles", "handle_changed_at"):
                self.assertIn(key, author)

    def test_build_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            shutil.copy(ROOT / "data.csv", tmp / "data.csv")
            shutil.copytree(ROOT / "config", tmp / "config")
            with mock.patch("builtins.print"):
                build_eval_dataset.main(["--root", str(tmp)])
            for name in ("data.csv", "config/snapshots.json", "config/protected_identities.json"):
                self.assertEqual((tmp / name).read_bytes(), (ROOT / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
