# JRN-88 — Workbench pinned-archive permission handling

## Scenario

- **Precondition:** Use isolated scratch archives and extraction destinations; do not run a live ticket or touch a library.
- **Expected:** Reject links, devices, unsupported members and escaping paths before helper execution; do not carry read-only or special permission bits into the host work directory; preserve owner execution for scripts on POSIX.
- **Observed before fix:** A `0444` regular file remained read-only after extraction on Windows. The `04755` mode was not represented as a setuid file on Windows, and the unfiltered extraction emitted the Python 3.14 default-filter deprecation warning under Python 3.13.14.
- **Repair:** Candidate commit `aac9a3ac1485b3d4675e652364374cf22c15a862` applies the standard `data` filter where available and uses a conservative mode normalization fallback on Python 3.11.0–3.11.3. Existing member/path/size checks remain in force.
- **Result:** The focused test files `test_workbench_boundaries.py`, `test_accept_workbench.py`, and `test_v2_remediation.py` passed 45 tests on Python 3.11.3 and 45 on Python 3.13.14. The before-fix red test and after-fix scratch mode probes are retained externally.

## Acceptance boundary

This verifies the source-level candidate repair and its affected deterministic test slice. The full default suites were run before this code change; a full post-fix run, installed-wheel smoke and native ticket path remain untested. See [FND-44](FND-44.md) and external [EVI-128](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/review-increment.md). No paid call, live-library mutation, adapter/provider change, merge or deployment occurred.

## Post-fix full-suite follow-up — 2026-12-06

The previously open full post-fix source regression has now passed on Python 3.13.14: 3,536 passed, 3 skipped and 5 default-deselected `slow` tests, with zero failures/errors in 1,268.50 seconds. See [JRN-89](JRN-89.md) and external EVI-128. This supersedes the earlier open status for the full source suite. Installed-wheel acceptance remains open.
