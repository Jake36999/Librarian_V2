# FND-44 — Pinned source archive permission metadata

- **Status:** Candidate fix passes focused and full default source regression; installed-wheel acceptance remains open.
- **Severity:** P2, Workbench source-preparation boundary. No host privilege escalation was demonstrated.
- **First reproduced on:** Review source before `aac9a3ac1485b3d4675e652364374cf22c15a862`.
- **Fixed in candidate:** `aac9a3ac1485b3d4675e652364374cf22c15a862`.
- **Scenario:** [JRN-88](JRN-88.md).

## Expected and observed

`_validated_members` already rejects path escapes, links, devices, unsupported types and expanded-size excess. `_extract_pinned_archive` then called `TarFile.extractall` without an extraction filter, despite its comment saying source permissions are not preserved. A synthetic `0444` file extracted as read-only on Windows; the regression assertion that the extracted file remain owner-writable failed. A `04755` file was extracted as `0666` on this Windows host because Windows does not represent the Unix special/executable bits in the same way. The Python 3.13.14 full suite emitted five `DeprecationWarning`s at the same unfiltered extraction call because Python 3.14 changes the default extraction filter.

## Candidate repair and verification

Commit `aac9a3a` uses Python's `data` filter when available. Python 3.11.0–3.11.3 lack that API, so the fallback normalizes directories to owner-only access and regular files to owner read/write plus the original owner-execute bit. Existing archive path/type/size validation remains in place.

The new parameterized regression checks `0444` and `04755` source modes, requires owner writeability, rejects special permission bits, and checks the owner-execute bit on POSIX. The initial failing result and before/after probes are preserved in external [EVI-128](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/review-increment.md). After the fix, the three Workbench/remediation test files passed **45/45 on Python 3.11.3** and **45/45 on Python 3.13.14**. The synthetic probes confirmed that the read-only archive mode no longer makes the extracted Windows file read-only.

The earlier full-suite results (3,534 passed, 3 skipped, 5 deselected on each runtime) predate this fix and are not post-fix regression evidence. At the time this initial finding record was written, the full post-fix suite had not run. It subsequently passed on Python 3.13.14 (see [JRN-89](JRN-89.md)); no installed wheel or browser journey has exercised the fix yet. Do not claim FND-44 accepted or landed until the packaged Workbench path is retested on an identified candidate.

## Full source regression follow-up — 2026-12-06

The full default suite passed after the repair on Python 3.13.14: 3,536 passed, 3 skipped, 5 default-deselected slow tests, zero failures/errors, exit code 0. See [JRN-89](JRN-89.md). This raises confidence in the source candidate but does not establish installed-wheel/UI acceptance or V3 readiness. The fix remains a candidate pending that retest.
