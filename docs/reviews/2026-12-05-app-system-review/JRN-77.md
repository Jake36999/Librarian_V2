# JRN-77 — candidate source and regression checkpoint reconciliation

- **Status:** Passed for source identity and evidence reconciliation; not a V3 release verdict.
- **Evidence:** EVI-119 (`G:\Librarian-work\2026-12-05-system-review\EVI-119-candidate-source-identity\`).
- **Candidate review head:** `8782fe1f5ed456764f551b3d5340ed6d16e2b3d2`, tree `5bcea149ee91f50ca629f0d499c3bd8a4eb2f4aa`.
- **Preconditions:** Read-only Git and manifest inspection; no model calls, tests, product edits, branch merge, or deployment.
- **Expected:** Tie the current candidate to its reproducible wheel, identify later runtime/test differences, and account for their existing regression evidence.
- **Observed:** No `src/resource_librarian` difference from EVI-100 wheel source commit `37c96814ffb4f3926eaf39d1242bd42cffa83f56` (wheel SHA-256 `f1d3635f32d9044fc7750f1a6db4c755f6274e54c2cdf2fe428218dc9435b5f7`). The three UI asset working-tree blobs match HEAD and index exactly. The full suite at d8e passed 3,529, skipped 3 and deselected 5. Two test files changed afterward; EVI-101's focused seven-module suite passed 90 tests at b2a. No full-suite rerun at b2a is claimed.
- **New fixtures:** The post-suite test-only changes cover three license labels through model-card authorship/instruction-risk checks and third-party staged acceptance. They are included in the current branch; runtime source is unchanged.
- **Preservation:** The selected dirty source checkpoint and its `tool_result_limits.py`, work-context/execution modules and interruption fixtures remain represented as documented by candidate reconciliation. The UI status marks remain unmodified and unstaged.
- **Disposition:** Current candidate source is reproducibly identifiable. Candidate remains unaccepted, unmerged and undeployed. Native in-app short- and long-horizon task acceptance remains outstanding. See the EVI-119 report/manifest and branch reconciliation.
