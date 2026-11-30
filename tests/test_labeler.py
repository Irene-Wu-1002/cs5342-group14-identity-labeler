"""Policy regression tests with fictional identities, independent of the network."""

import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import collect_snapshots

from identity_labeler.client import BlueskyReader, parse_post_url
from identity_labeler.engine import PolicyEngine
from identity_labeler.io import load_references, post_from_dict, read_dataset
from identity_labeler.models import Post, Profile, Signal
from identity_labeler.runner import run_batch
from policy_proposal_labeler import AutomatedLabeler

ROOT = Path(__file__).resolve().parents[1]


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.labeler = AutomatedLabeler(None, ROOT / "config")
        # Legacy dev fixtures. The inspected split=test benchmark is measured,
        # not asserted as perfect, and is no longer independent validation.
        self.rows = [r for r in read_dataset(ROOT / "data.csv") if r.get("split", "dev") == "dev"]

    def test_development_policy_cases(self):
        for row in self.rows:
            with self.subTest(case=row["case_type"]):
                decision = self.labeler.explain_post(row["URL"])
                # Policy v2 follows ANNOTATION_GUIDELINES: a valid handle is
                # sufficient even without a display name. Preserve the original
                # v1 gold in data.csv and explicitly document this one change.
                expected = "allow" if row["case_type"] == "missing_identity" else row["gold_decision"]
                self.assertEqual(decision.decision, expected)
                self.assertEqual(list(decision.labels), json.loads(row["Labels"]))

    def test_course_class_interface_and_import(self):
        from pylabel import AutomatedLabeler as Adapter
        from pylabel.automated_labeler import AutomatedLabeler as ModuleAdapter
        self.assertIs(Adapter, AutomatedLabeler)
        self.assertIs(ModuleAdapter, AutomatedLabeler)
        result = self.labeler.moderate_post(self.rows[0]["URL"])
        self.assertIsInstance(result, list)
        self.assertTrue(all(isinstance(item, str) for item in result))

    def test_offline_never_falls_back_to_network(self):
        with patch.object(self.labeler.reader, "get_post") as fetch:
            self.labeler.moderate_post(self.rows[0]["URL"])
            with self.assertRaisesRegex(ValueError, "offline snapshots"):
                self.labeler.moderate_post("https://bsky.app/profile/unknown.example/post/absent")
            fetch.assert_not_called()

    def test_annotation_columns_cannot_change_predictions(self):
        rows = self.rows[:1]
        changed = copy.deepcopy(rows)
        changed[0].update(Labels='["fabricated"]', gold_decision="allow", case_type="anything")
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.jsonl", Path(tmp) / "b.jsonl"
            run_batch(self.labeler, rows, a)
            run_batch(self.labeler, changed, b)
            first, second = json.loads(a.read_text()), json.loads(b.read_text())
            for key in ("decision", "labels", "reasons", "pairs"):
                self.assertEqual(first[key], second[key])

    def test_errors_and_missing_data_are_not_successes(self):
        # Empty display name alone is valid in v2; exercise a truly missing DID.
        url = self.rows[-1]["URL"]
        post = self.labeler.snapshots[url]
        self.labeler.snapshots[url] = replace(post, author=replace(post.author, did=""))
        rows = [self.rows[-1], {"URL": "https://bsky.app/profile/absent.example/post/nope"}]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "predictions.jsonl"
            summary = run_batch(self.labeler, rows, out)
            records = [json.loads(line) for line in out.read_text().splitlines()]
            self.assertEqual(summary["insufficient_data"], 1)
            self.assertEqual(summary["errors"], 1)
            self.assertEqual(records[0]["status"], "insufficient_data")
            self.assertIsNone(records[1]["labels"])

    def test_plugin_corroboration_requires_candidate(self):
        class Plugin:
            name = "test_plugin"
            def detect(self, context):
                return [Signal("test_context", "corroboration", "Test-only corroboration")]
        engine = PolicyEngine(load_references(ROOT / "config/protected_identities.json"), [Plugin()])
        same_name = next(r for r in self.rows if r["case_type"] == "shared_name")
        unrelated = next(r for r in self.rows if r["case_type"] == "unrelated")
        self.assertEqual(engine.evaluate(self.labeler.snapshots[same_name["URL"]]).decision, "needs_review")
        self.assertEqual(engine.evaluate(self.labeler.snapshots[unrelated["URL"]]).decision, "allow")

    def test_plugin_similarity_cannot_trigger_review_alone(self):
        class Plugin:
            name = "test_image_similarity"
            def detect(self, context):
                return [Signal("similar_avatar", "similarity", "Test-only image resemblance")]
        engine = PolicyEngine(load_references(ROOT / "config/protected_identities.json"), [Plugin()])
        unrelated = next(r for r in self.rows if r["case_type"] == "unrelated")
        self.assertEqual(engine.evaluate(self.labeler.snapshots[unrelated["URL"]]).decision, "allow")

    def test_plugin_failure_is_visible(self):
        class BrokenPlugin:
            name = "broken"
            def detect(self, context):
                raise RuntimeError("detector failed")
        self.labeler.engine.detectors += (BrokenPlugin(),)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(run_batch(self.labeler, self.rows[:1], Path(tmp) / "out")["errors"], 1)

    def test_complete_disclosure_suppresses_official_claim_in_baseline(self):
        post = Post("synthetic", "", Profile("did:plc:test", "alexriveraofficial.example",
                                             "Alex Rivera (Parody)",
                                             "Parody of the official account of Alex Rivera."))
        self.assertEqual(self.labeler.moderate_record(post).decision, "allow")

    def test_unimplemented_advanced_detector_does_not_change_results(self):
        from identity_labeler.advanced import AdvancedDetector
        before = [self.labeler.explain_post(r["URL"]).to_dict() for r in self.rows]
        self.labeler.engine.detectors += (AdvancedDetector(),)
        after = [self.labeler.explain_post(r["URL"]).to_dict() for r in self.rows]
        self.assertEqual(before, after)

    def test_all_reference_pairs_are_evaluated(self):
        refs = list(self.labeler.engine.references)
        from identity_labeler.models import ReferenceIdentity
        refs.insert(0, ReferenceIdentity(Profile("did:plc:anotherreference", "alexother.example",
                                                "Alex Rivera", "Different long reference bio for an unrelated professional."),
                                        "Synthetic second reference"))
        engine = PolicyEngine(refs)
        row = next(r for r in self.rows if r["case_type"] == "copied_bio")
        result = engine.evaluate(self.labeler.snapshots[row["URL"]])
        self.assertEqual(len(result.pairs), 2)
        self.assertEqual(result.decision, "needs_review")

    def test_missing_snapshot_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            post_from_dict({"post_id": "x", "text": "x", "author": {"did": "x"}})

    def test_empty_reference_index_is_rejected(self):
        with self.assertRaises(ValueError):
            PolicyEngine([])

    def test_duplicate_urls_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.csv"
            path.write_text("URL,Labels\nx,[]\nx,[]\n")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                read_dataset(path)


class RetrievalTests(unittest.TestCase):
    def test_collection_preserves_failures_and_capture_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, out = Path(tmp) / "data.csv", Path(tmp) / "snapshots.json"
            data.write_text("URL,Labels\nhttps://bsky.app/profile/person.example/post/a,[]\n")
            with patch.object(BlueskyReader, "get_post", side_effect=ValueError("deleted")):
                with patch("builtins.print"):
                    status = collect_snapshots.main(["--data", str(data), "--output", str(out), "--delay", "0"])
            self.assertEqual(status, 1)
            self.assertEqual(json.loads(out.read_text()), {})
            self.assertEqual(len(json.loads(out.with_suffix(".errors.json").read_text())), 1)
            self.assertIn("collection_completed_at", json.loads(out.with_suffix(".meta.json").read_text()))

    def test_supported_url_forms(self):
        self.assertEqual(parse_post_url("https://bsky.app/profile/person.example/post/abc"),
                         ("person.example", "abc"))
        self.assertEqual(parse_post_url("at://did:plc:sample/app.bsky.feed.post/abc"),
                         ("did:plc:sample", "abc"))

    def test_reject_other_hosts_and_collections(self):
        for url in ("https://evil.example/profile/person/post/abc",
                    "at://did:plc:sample/app.bsky.actor.profile/self",
                    "https://bsky.app/profile/a/post/%2F"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_post_url(url)

    def test_post_retrieval_resolution_and_profile_cache(self):
        reader = BlueskyReader()
        calls = []
        def request(method, params):
            calls.append(method)
            if method.endswith("resolveHandle"):
                return {"did": "did:plc:sample"}
            if method.endswith("getPosts"):
                return {"posts": [{"uri": params["uris"][0], "author": {"did": "did:plc:sample"},
                                    "record": {"text": "hello"}}]}
            return {"did": "did:plc:sample", "handle": "person.example",
                    "displayName": "A Person", "description": "A biography"}
        with patch.object(reader, "_request", side_effect=request):
            first = reader.get_post("https://bsky.app/profile/person.example/post/abc")
            reader.get_post("https://bsky.app/profile/person.example/post/abc")
            reader.get_post("https://bsky.app/profile/person.example/post/def")
        self.assertEqual(first.text, "hello")
        self.assertEqual(calls.count("com.atproto.identity.resolveHandle"), 1)
        self.assertEqual(calls.count("app.bsky.actor.getProfile"), 1)
        self.assertEqual(calls.count("app.bsky.feed.getPosts"), 2)

    def test_deleted_post_is_an_error(self):
        reader = BlueskyReader()
        with patch.object(reader, "_request", return_value={"posts": []}):
            with self.assertRaisesRegex(ValueError, "inaccessible"):
                reader.get_post("at://did:plc:sample/app.bsky.feed.post/abc")

    def test_author_mismatch_is_an_error(self):
        reader = BlueskyReader()
        uri = "at://did:plc:sample/app.bsky.feed.post/abc"
        with patch.object(reader, "_request", return_value={"posts": [
            {"uri": uri, "author": {"did": "did:plc:wrong"}, "record": {"text": "x"}}]}):
            with self.assertRaisesRegex(ValueError, "author"):
                reader.get_post(uri)


if __name__ == "__main__":
    unittest.main()
