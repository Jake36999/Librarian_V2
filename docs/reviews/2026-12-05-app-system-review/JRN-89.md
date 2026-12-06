
# JRN-89 — Full post-FND-44 source regression

## Scenario

- **Precondition:** Review candidate branch `codex/branch-consolidation-2026-12-06`; source HEAD `26ce6380e42b0b08eaebf2836d0344fb641d3604`, tree `438ce95c55a4574e537e70d1fbdaa4ba2f55ff94`. This source includes FND-44 commit `aac9a3ac1485b3d4675e652364374cf22c15a862`.
- **Environment:** Fresh external Python 3.13.14 venv, pytest 9.2.0, hash-locked development requirements, `pip check` clean, import path resolved to the selected candidate's `src/resource_librarian/workbench.py`. Logs and JUnit were written outside the checkout.
- **Action:** Run the repository's default full pytest selection from the selected candidate root with cache provider disabled.
- **Expected:** The default suite completes on the identified source; failures, skips and default exclusions are reported explicitly.
- **Observed:** **3,536 passed, 3 skipped, 5 deselected, zero failures and zero errors**, exit code 0, in 1,268.50 seconds. JUnit contains 3,539 selected cases, zero failures/errors and three skips. The run log contains no warning summary.

## Skip and exclusion disposition

The three skips remain the CI-only wheel timestamp build, Windows symlink privilege case, and absent Gemini replay trace. The five `slow` tests remain deselected by the repository default: 20,000-file watcher budget, large-vault incremental refresh, large-attachment streaming, sustained traffic convergence and 1,000-to-5,000-note write scaling. They are not passes; see [JRN-87](JRN-87.md) for the exact test identifiers.

## Interpretation and limits

This is a PASS for the full default **source** regression on the named FND-44 candidate. It supersedes the earlier statement in [JRN-88](JRN-88.md) that a post-fix full run had not yet been performed. The result does not include the five deselected tests, hosted CI, a post-fix installed wheel/browser journey, plugin failure-mode acceptance, or in-app conversational short/long task completion. FND-44 remains a candidate fix pending installed-wheel retest and broader acceptance. The source was not changed during the run; subsequent review-only documentation records the result.

No adapter/provider configuration, live library, branch ref or deployed app was changed. No paid call, merge or deployment occurred. Raw log, JUnit, import identity and dependency check are in external EVI-128.
