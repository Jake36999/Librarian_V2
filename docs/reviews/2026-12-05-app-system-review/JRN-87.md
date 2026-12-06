# JRN-87 — Clean-environment full candidate regression

## Scenario

- **Precondition:** The selected review candidate is pinned to `codex/branch-consolidation-2026-12-06` at source HEAD `6bab5fd697d7e00670b4637e274f619c0e0f3ccb`, tree `1837f10b41bff43221c9865013c6c1c9be3460ae`.
- **Action:** Create an external Python 3.11.3 venv, install hash-locked development requirements, install the candidate editable, confirm `pip check`, and run the default full pytest suite from the candidate root.
- **Expected:** The exact candidate imports, dependency checks pass, all default tests finish, and failures/skips/deselections are explicitly reported.
- **Observed:** Python 3.11.3 and pytest 9.2.0; `pip check` reported no broken requirements; import resolved to the selected candidate. Result: **3,534 passed, 3 skipped, 5 deselected, zero failures/errors**, 1,324.78 seconds, exit code 0.

## Skip and deselection disposition

Three cases skipped: CI-only wheel timestamp build, Windows symlink privilege requirement, and a Gemini trace absent from this checkout. The repository's `pyproject.toml` defaults to `-m 'not slow'`; its five scale/traffic tests remain deselected: the 20,000-file watcher budget, large-vault refresh, large attachment streaming, sustained traffic convergence, and 1,000-to-5,000-note write scaling scenarios. They are not counted as passes.

The first clean-venv invocation stopped before test execution because its process working directory was the outer workspace rather than this candidate. The repository guard detected the mismatch. That harness error is preserved in EVI-128; the corrected invocation used the candidate root and completed. It is not a product failure.

## Evidence and limits

Full logs, JUnit, dependency locks, import identity, replay script and artifact hashes are in external [EVI-128](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/review-increment.md). This is a local source regression, not hosted CI, installed-browser acceptance, plugin compatibility, or agent completion. The earlier ambient run also passed the same counts but had a failing global `pip check`; the clean venv provides a separate dependency baseline, not a controlled performance comparison.

No adapter/provider setting, plugin, branch ref, live library or deployed app changed. The two pre-existing UI status marks remain unstaged and Git object-identical to index and HEAD. No paid call, merge or deployment occurred. Stable UI repetition, native in-app short/long tasks, native ticket execution, hosted Python 3.13 CI and plugin compatibility remain open.
