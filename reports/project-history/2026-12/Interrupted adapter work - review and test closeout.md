# Interrupted adapter work - review and test closeout

Review date: **4 December 2026**. This records completion of the interrupted review,
not blanket acceptance of Doctor R6. Read [[System completeness - 2026-12-04]] for
the unresolved bounds. Back to [[Librarian History - 2026-12]].

## Where Claude stopped

The supplied transcript ends with the reviewer for `b0bc864` terminated by an API
error. Its handover says JSON mode was completed locally (`a5f6edc`, `a15ca85`), the
adapter/harness adjustments were reviewed (`ae348fa`), and R6 was committed locally
but its independent review and final full-suite/push were unfinished. It does not
contain a completed reviewer's verdict.

I read those commits and the relevant code, then created an isolated checkout at
`G:/Librarian-work/codex-adapter-closeout-20261204`, branch
`codex/adapter-closeout-2026-12-04`, starting at `b0bc864`. The existing ticket branch
had separate UI edits; those were not reset, staged, rebuilt or deployed by this
review. No paid model calls, library model assignments or live fault repairs were run.

## New verification, distinguished from Claude's counts

1. **Original affected suites:** 147 passed in 35.94 seconds. This covers role
   requalification, structured output, adapter fixes, repair loop, work service and
   tickets. It is a newly observed subset; Claude's reported 216/226 counts describe
   different earlier suite selections and are not added to this number.
2. **Eight added boundary cases:** all eight failed on the interrupted code. Six
   combine timeout/output-over-limit patterns with budget, commission or permission
   stops. One asks the Oracle to review its own replacement. One asks a work-role
   probe for required JSON against an explicitly unsupported record.
3. **After three bounded fixes:** all 155 affected cases passed in 33.13 seconds.
4. **Timing regression and boundary rerun:** 22 passed in 6.56 seconds. The actual
   permission-wait behavior is retained; only the Loop's clock is controlled in the
   test. No unrelated threading/index clocks are mocked.
5. **Full suite:** **3,473 passed, 3 skipped, 5 deselected in 1,128.41 seconds**
   (18 minutes 48 seconds). The three production fixes were present before collection.
   The timing test was made deterministic while that suite was running, so its final
   version is separately covered by the 22-case rerun above.

Commands and evidence:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
python -m pytest tests/test_role_requalify.py tests/test_structured_output.py `
  tests/test_adapter_harness_fixes.py tests/test_repair_loop.py `
  tests/test_work_service.py tests/test_tickets.py -q
python -m pytest tests/test_role_remedy_closeout.py tests/test_role_requalify.py `
  tests/test_structured_output.py tests/test_adapter_harness_fixes.py `
  tests/test_repair_loop.py tests/test_work_service.py tests/test_tickets.py -q
python -m pytest tests/test_effort.py tests/test_role_remedy_closeout.py -q
```

Artifacts live outside the checkout under `G:/Librarian-work/`:
`adapter-boundaries-before-20261204.log`,
`adapter-takeover-before2-20261204.xml`,
`adapter-takeover-after-20261204.xml`, and
`adapter-closeout-full-20261204.{xml,log}`. Tests use the explicit source checkout,
not the older editable installation selected by a bare command.

## Fixed in this review

| Finding | Before | After |
| --- | --- | --- |
| Policy-stop exclusion | Only the format pattern respected the exclusion; timeout and output-overrun patterns could still create suitability findings | Budget/authority/permission/cancel stops return before all pattern classification. |
| Reviewer conflict | R6 compared Oracle versus repair worker, not Oracle versus the role/model being replaced | An Oracle replacement or a failing-model reviewer fails closed, without invoking that reviewer. It requires an independent route/person decision; no substitute is silently selected. |
| Required JSON in work-role qualification | Work calls checked an explicit unsupported record, but `run_probe` could let the runtime suppress JSON while the role still required it | The probe refuses before invoking the provider, matching the required-mode work behavior. |

The production changes are in `role_requalify.py`, `repair.py` and
`work_qualification.py`. The new regression module is `test_role_remedy_closeout.py`.
These are additions to Claude's implementation, not claims that its original test
suite covered the cases.

## Review of the other R6 concerns

**Catalogue limits.** The installed remedy catalogue is first-party packaged data,
not a table an agent can replace by proposing a workflow. The workflow installer
still requires Owner review/acceptance. I did not reproduce the hypothesized
self-installation of an arbitrary catalogue cap.

**Tier authority.** The execution context is elevated only after the repair loop
accepts explicit person authority, a ticket/exact-manifest checkpoint, or a matching
Core commission. The existing test proves no route changes before approval. Its R6
commission test substitutes the store, however, so a production-equivalent
commissioned-run proof remains missing. A forged actor label is not a person.

**Budget enforcement — still open.** I reproduced an R6 admission check with
`max_paid_calls=1` and `max_usd=0.01`. It returned `within_radius=true`, retained the
one-call number, dropped `max_usd`, and counted both actions as non-open-world.
The model requests happen inside those actions, so the manifest's static check does
not enforce that one-call number at the network boundary. The proof is saved as
`G:/Librarian-work/r6-mandate-review-20261204.json`. The default $0.50 input and
fixed per-screen/per-probe allowances do not repair this invariant. Oracle reviews,
JSON fallback, retries, uncertain spend and provider output overrun all need inclusion
in the same per-run accounting boundary.

**Qualification equivalence — still open.** The work-role probe builds its own
provider and applies effort/reply format, but the new per-role timeout application
is not evident on that path. R6 should qualify the settings it will actually use.
The automatic format trigger still lacks a new live failure-to-repair acceptance run.

Consequently, **R6 remains partial and is not approved for unattended rollout**.
This closes the interrupted review and fixes the demonstrated small boundary defects;
it does not close the larger financial/runtime acceptance work. Existing assignments
and Owner decisions remain unchanged.

## Latest hosted result from Claude's earlier limits commit

The formerly pending run for `0381e25` is now known:
[Core CI run 165](https://github.com/Jake36999/Librarian_V2/actions/runs/47289360734)
**failed**. The query result is retained in [[december-ci-review.json]]. Six jobs passed; Python 3.11.9 failed
`test_time_spent_waiting_on_a_person_is_not_the_replys_time`, with 3,317 passing,
four skipped and five deselected. This is not evidence that adding model-limit data
broke the adapter: the failed test slept for real time against a 0.5-second turn
budget, and could expire before it recorded the simulated wait.

This review replaces that test's wall-clock sleeps with a Loop-local monotonic clock:
0.05 seconds of model work per step and five seconds of actual simulated permission
wait. The original assertion is preserved. The targeted 22-case run passes. This
removes host-load dependence while still detecting a failure to exclude the wait.
A targeted pass is not a retroactive green result for run 165.

There is no pushed CI run for `b0bc864` in the checked evidence. Earlier green service
CI at `aaf81e4` covers that revision, not the newer JSON/harness/R6 commits. No new
hosted result is claimed until a corresponding pushed revision has actually passed.

## Historical-result checks performed for the report

- Rebuilt the cross-model summary from its three result files: **414 latest-result
  jobs, 26 models, byte-identical summary**. Read-only; no provider access.
- Counted the pre-expansion card revision `5ba4070`: 30 API-fact sections = 29
  live-model card sections / 28 distinct live IDs, plus deprecated Seed-2.0-mini.
- Re-ran the saved API-doc verifier: **75 models, 76 card sections, no problems**.
  Its current working-tree diff has zero changed cards. The separate committed
  `a61973a` diff supplies the 78-file, 2,565-addition/no-deletion history.
- Read the demo audit's classification: 39 runs = 8 intended + 16 harness + 12 model
  pairing + 1 quote/contract + 1 provider + 1 unresolved. This validates the saved
  classification's arithmetic, not a fresh live repetition of those runs.

## Closeout result

The isolated full suite and affected checks passed. The regression inventory retained
228 tools, 198 modules, 108 API routes and 119 rules; its one flagged constant change
is the intended expansion of the policy-stop exclusion. The timing test keeps its
original assertion and receives a Loop-local fake clock. No new skips or removed
assertions were introduced.

The code fixes are committed as `92443abc941ebb0884fb0e8587b46481f2f6c2b8` on the
isolated `codex/adapter-closeout-2026-12-04` branch, not
merged into the analysis or ticket/UI worktrees. The local receipt is
[adapter closeout](<G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-adapter-closeout/README.md>).
There was no new hosted CI run, provider spend, route assignment or deployment in
this review. R6 remains partial for the explicit runtime-budget and acceptance gaps.
