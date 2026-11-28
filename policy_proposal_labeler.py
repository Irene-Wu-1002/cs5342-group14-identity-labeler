"""Assignment entry point. Preserve the course's public class signatures."""

from pathlib import Path
from typing import List

from identity_labeler.client import BlueskyReader
from identity_labeler.engine import PolicyEngine
from identity_labeler.io import load_references, load_snapshots
from identity_labeler.models import Decision, Post


class AutomatedLabeler:
    """Pure policy decisions; returned labels are local review outputs only.

    client: optional atproto.Client; None selects the read-only public API.
    input_dir: directory containing protected_identities.json. If snapshots.json
    is also present, URL lookups use those snapshots exclusively (no fallback).
    """

    def __init__(self, client, input_dir):
        self.client = client
        self.input_dir = Path(input_dir)
        self.reader = BlueskyReader(client)
        self.engine = PolicyEngine(load_references(self.input_dir / "protected_identities.json"))
        snapshots = self.input_dir / "snapshots.json"
        self.snapshots = load_snapshots(snapshots) if snapshots.exists() else None

    def moderate_post(self, url: str) -> List[str]:
        """Return list[str] as in the course starter; failures raise exceptions.

        Use explain_post when empty-label outputs must be distinguished from
        insufficient_data. This function never writes to the Bluesky network.
        """
        return list(self.explain_post(url).labels)

    def explain_post(self, url: str) -> Decision:
        if self.snapshots is not None:
            if url not in self.snapshots:
                raise ValueError("URL missing from offline snapshots; network fallback disabled")
            post = self.snapshots[url]
        else:
            post = self.reader.get_post(url)
        return self.moderate_record(post)

    def moderate_record(self, post: Post) -> Decision:
        """Person 3 may supply a normalized record directly, without retrieval."""
        return self.engine.evaluate(post)


if __name__ == "__main__":
    from identity_labeler.runner import main
    raise SystemExit(main())
