# Candidate calibration set

`cases.csv` contains **20 engineering cases reconstructed from existing gold**.
The exact team-confirmed 20-case document was not found. Every row is marked
`pending-match-to-team-confirmed-list`; no human approval is fabricated.

Composition: 15 original dev rows (excluding the disputed legacy
`missing_identity` row), plus fake platform support, empty-name impersonation,
empty-name ordinary, name-only disclosure, and the incidental `Bills fan` case
from the inspected benchmark. These are development/regression fixtures and
partly overlap the benchmark. The full legacy dev discrepancy remains in the
source CSV, version documentation and dev evaluation.

Each row includes a stable case ID, URL, expected decision/labels, policy reason,
source split and approval status. Profile/post data are joined by URL from
`../config/snapshots.json`; reference identities are in the sibling index.

Run both versions:

```bash
python3 run_experiment.py --data calibration/cases.csv --split calibration --output-dir experiments/results/new-calibration-run
```

To use the team's actual list, preserve its original answers and case reasons,
replace the candidate rows, provide matching offline snapshots/reference inputs,
and pass `--input-dir` if those inputs live elsewhere. Update the regression
fixture input path accordingly. Set `approval_status` to `team-confirmed` only
after matching the actual decision record. Conflicting policies require a
recorded team decision, not a label change to make the current code pass.
