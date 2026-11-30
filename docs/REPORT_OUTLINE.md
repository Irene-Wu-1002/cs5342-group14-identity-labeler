# Two-page report working outline

This is a repository planning file, not the final report. Coordinate space before
combining four independently written sections.

1. Motivation: identity confusion, impersonation harm, parody/pseudonymity safeguards.
2. Policy and approach: implemented subset, CSV/profile/reference inputs, candidate
   matching, corroboration, disclosure decisions, human review and ethical scope.
3. Tests: dataset provenance, case composition, annotation procedure/disagreement
   handling, author-disjoint legacy splits, inspected development benchmark and frozen-v1/v2
   comparison; independent validation and human adjudication status.
4. Results: development counts, accuracy/precision/recall, FP/FN examples, coverage,
   latency, memory and network measurements. Reproducible v1/v2 results are in
   `experiments/results/benchmark_v2/`; see `docs/IMPLEMENTATION_V2.md` for limits.
5. Analysis: why errors occur, limitations, evidence-backed improvements and future
   deployment tests. No claims of platform exposure reduction from offline results.

Person 1 can draft section 2 now. Persons 3 and 4 must verify annotations and
interpret the generated results before finalizing. Existing empirical development
values are available; independent-validation results remain pending.
