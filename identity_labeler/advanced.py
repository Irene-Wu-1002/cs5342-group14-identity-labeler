"""Person 2's extension point. No placeholder detection is enabled by default."""

from .models import DetectionContext, Signal


class AdvancedDetector:
    name = "advanced_signals_v1"

    def detect(self, context: DetectionContext) -> list[Signal]:
        """Implement contextual or image signals here.

        See docs/PERSON_2_INTERFACE.md. Similarity is not corroboration.
        Return [] while an experiment is unimplemented; never return fake scores.
        """
        return []
