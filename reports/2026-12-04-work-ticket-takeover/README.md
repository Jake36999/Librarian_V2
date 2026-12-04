# Work tickets: takeover report (2026-12-04)

Branch `codex/work-tickets-2026-12-03`, based on `25d6def`. Nothing is merged into `master` or
`analysis/2026-12-01-deep-analysis`: that waits for the Owner's word. The MCP and UI work that the
parallel ChatGPT/Codex agent added on this branch is described in its own report,
[`2026-12-04-work-ticket-mcp-assessment`](../2026-12-04-work-ticket-mcp-assessment/README.md).

## Summary

- **Plan phases 0–4 are done.** The phase-5 efficiency study was **not run**. The Owner chose to have this
  report written first.
- **Live demonstrations, in the pilot library only, with real models.**
  - Development: 3 of 3 cases.
  - Restart: passes. The recovery did not charge the interrupted call a second time.
  - Research: 2 of 3 runs passed.
- **Provider spend is $0.643 in total**, measured by the Core's usage log for the pilot, against the
  Owner's $20 cap. That covers qualification and demonstrations. The study's $15 is unspent.
- **Most live failures were contract defects, not model failures.** Each was confirmed by running the
  Core's own check again on the model's actual reply. All are fixed, with tests:
  - patch-format wording;
  - wrong hunk line counts;
  - JSON wrapped in a code fence;
  - wrong price field names;
  - lease takeover after a restart;
  - Windows path length on resume.
- **Four role models were swapped through the registry**, as the Owner directed. The table below
  gives the evidence for each choice.

## Roles in the pilot library

Assignments were made in the pilot library `G:\Librarian-work\work-ticket-pilot-20261204` only.
Parallax was not touched.

| Role | Model | Evidence |
|---|---|---|
| Lead | deepseek-ai/DeepSeek-V4.1-Flash | Passed L1. Selected under the Owner's recorded override, because the Lead qualification suite was not run. |
| Research helper | google/gemma-4-26B-A4B-it | Passed L1. |
| Clerk (development worker) | deepseek-ai/DeepSeek-V4-Pro | Passed L1 and 3 of 3 patch_v1 probes. |
| Doctor (repair) | Qwen/Qwen3-Coder-480B-A35B-Instruct-Turbo | Passed L1 and 3 of 3 patch_v1 probes. |
| Oracle (review) | Qwen/Qwen3-235B-A22B-Instruct-2507 | Passed L1 and 3 of 3 review probes at effort high. |

Every reviewer's model id differs from the worker it reviews; that is the Core's independence rule.

**Models tried and not assigned:**

| Model | Role | Why not |
|---|---|---|
| zai-org/GLM-5.3 | Oracle | 3 of 6: fenced JSON three times, and `accepted` flipped twice. |
| Qwen/Qwen3.5-397B-A17B | Oracle | Failed L1: a repeated tool call, and no final answer (reasoning replayed). |
| openai/gpt-oss-120b | Oracle | Answered all 6 probes correctly. Its 3 effort-"none" runs were recorded as failures by a script bug (see the defects table), and the Core rates any route with a recorded failure as experimental. |
| XiaomiMiMo/MiMo-V2.6-Pro | Oracle | 1 of 3: fenced JSON twice. |
| google/gemma-4-26B-A4B-it | Clerk | Corrupt diffs in live runs: hunk ranges past the end of the file, and a doubled `+++` line. |
| openai/gpt-oss-120b | Clerk | 1 of 3: `@@` hunk headers with no line ranges. |
| Qwen/Qwen3-Coder-480B | Clerk | 0 of 3 under the old count-strict check. The same replies pass 3 of 3 once hunk counts are recomputed, but the failures stay on record (Owner question 1). |
| ByteDance/Seed-2.0-code | Doctor | Passed the whole-file probe. On patch_v1 it scored 2 of 3: one reply miscopied the base SHA-256. In a live repair it invented a context line. |

## Demonstrations

Receipts are in `G:\Librarian-work\work-ticket-pilot-20261204\demos\`.

| Scenario | Result | Evidence |
|---|---|---|
| Research, six sources (Markdown, Python, TS/TSX; one git-ignored file with an override) | **2 of 3** | Runs 2 and 3 covered all six sources, and the Oracle accepted both; run 3 needed one repair round. Run 1 failed because the helper joined a two-line passage with a space, and the exact-quote check refused it (re-checked on the reply). There was no retry-until-pass. |
| Development: candidate | **pass** | `completed`, outcome `candidate`. |
| Development: landed | **pass** | `completed`, outcome `landed`; fast-forward only. |
| Development: target moved before landing | **pass** | `blocked` with "target moved; candidate retained"; outcome `candidate`; candidate kept. |
| Restart: stop the Core mid-run, then recover | **pass** | The worker attempt has the same id, status ($0.000829) and call id before the kill and after recovery. The only new attempt is the Oracle's review. Nothing was re-dispatched or charged twice. |

The development cases passed with the final role set on the last run, for $0.009 in total. Earlier runs
are kept as receipts and recorded in the ledger.

## Defects found by live runs, and fixed

| Defect | Found by | Fix |
|---|---|---|
| The qualification script graded effort-"none" probes on the adapter's effort mapping (it required "minimal"), not on the answer. Correct answers were recorded as failures. | Re-reading gpt-oss's answers: every diagnosis was `pass`. | `2a18ba5`: probe only at the configured effort. |
| Assignment re-chose a model that the Core already rated experimental. | Comparing MiMo's report with the assignment. | `6b6d6b9`: the Core's own status decides. |
| The work service read `input_per_1m`, but routes carry `price_input_per_1m`, so every ticket blocked at $0. | Demonstration run. | `96f8e7d` (subagent). |
| The restarted Core could not take over the lease of the Core it had just killed. | Restart demonstration. | `59bd6a8` (subagent). |
| patch_v1 asked for "a unified Git diff". Workers sent valid diffs without the `diff --git` line. The scope parser saw no files and said only "empty or violates the approved scope", so repair rounds repeated the same patch. | Running `parse_diff` and `scope_findings` again on the real replies. | `71150e3`: the instruction names the header, and the refusal says what is wrong. The parser stays strict. |
| Worker replies wholly wrapped in one code fence were refused, although `plan_dispatch` and `clerk.parse` already unwrap them. | Research demonstrations. | `71150e3`: `reply_object`. Prose is still refused. |
| Models write correct hunk bodies with wrong line counts. A count that claimed too many lines could also hide a second file from the scope parse. | Recomputing the counts on every refused reply: Qwen3-Coder went from 0 of 3 to 3 of 3. | `fa95fdb`: `recount_hunks`. Start lines are kept, so the content must still match the hash-verified base exactly. Scope check and `git apply` read the same text. A header with no ranges is refused. |
| The Clerk and Doctor were qualified without patch_v1, the format they actually use. | Live development runs. | `de086b9`, `493d49c`: patch_v1 probes graded by the Core's own `patch_files`. |
| The Oracle's review reply was parsed strictly; the Oracle accepted all three candidates inside a fence. | Development run. | `a1ae50e`: reviews, and replies recovered after a restart, use the same `reply_object` rule. |
| On Windows, resume made worktree paths longer until Git failed with `'$GIT_DIR' too big`. This was the CI-only failure. | Reproduced locally with a long `--basetemp`. | `335585f`, by the parallel agent. |

Phases 1A–1E (`fd47784` … `f06654f`) closed the gaps the audit of the hand-over code found. They are listed
in the takeover plan and in the commit messages.

## Verification

- **Full suite, in clean clones:**
  - 3,397 passed, 0 failed, at `fa95fdb`;
  - 3,398 passed, 0 failed, at `a1ae50e`, which includes the parallel agent's UI commit `e68c48c`.
- **Work, controller and trial-script suites:** 86 passed at `a1ae50e`.
- **Regression audit (`scripts/regression_audit.py deletions`):** no deleted tests, no changed
  assertions, no removed doc lines, for each pushed range.
- **Hosted CI:** run `47271960687` passed 7 of 7 at `aaf81e4`.
- **Not done:**
  - the live walk-through of the Work board in a browser (the board is the parallel agent's work, in progress);
  - the final whole-branch review;
  - the phase-5 study.

## Spend

Measured from the pilot's usage log, and from the qualification and demonstration reports:

| Item | Cap | Spent |
|---|---|---|
| Qualification and demonstrations, pilot total | $5 | $0.643 |
| Efficiency study | $15 | $0 (not run) |
| **Total** | **$20** | **$0.643** |

About $0.08 more was spent by the earlier Codex session in its own pilot, before the takeover.

Claude tokens used by tier 0 and its subagents are not part of this provider spend. They were not metered.

## Owner questions (recommended answer first)

1. **Mis-graded qualification runs.** gpt-oss-120b (Oracle) and Qwen3-Coder-480B (Clerk) are rated
   experimental permanently, because of failures caused by our own grader and contract bugs. Runs cannot
   be removed. *Recommend:* add a Core operation for tier 0 or the Owner that records a run as
   superseded, with a reason and the evidence. It removes nothing and is audited. The alternative is to
   accept that those model-and-role pairs stay out.
2. **Quote check and line breaks.** *Recommend:* accept a quote that differs from the source only by a
   line break being joined with one space, and record both forms. The alternative is to keep the exact
   check: research then stays at 2 of 3.
3. **The two parsing decisions taken during the work.**
   - Unwrapping a reply that is wholly one fenced block, for workers and reviews.
   - Recounting hunk line counts.

   Both are reversible, each in a single place. *Recommend:* keep both. Both are measured, and neither
   relaxes the content checks.
4. **Lead qualification suite.** The Lead was selected under the Owner's override. *Recommend:* run the
   Lead suite before any use outside the pilot.
5. **Qwen3.5-397B L1 failure** (repeated tool call; reasoning replayed). The cross-model probe shows it
   passing a chain probe, so this may be an adapter gap. *Recommend:* check its model card against the
   adapter.
6. **The study.** *Recommend:* run it as planned.
   - The two work-ticket conditions in full: 36 runs, provider money only, metered by the Core.
   - The "direct" and "interactive" conditions, which need a Claude agent, once per workload: 12 runs.
     The other 24 would be reported as `not_run`, never estimated.
7. **A UI smoke failure that predates this work** (Lovelace not shown under the "partial" filter). It
   also fails at `25d6def`. *Recommend:* a separate fix.
8. **Merge.** *Recommend:* review this branch together with the parallel agent's UI and MCP work. Merge
   only on the Owner's word.

## Where things are

- **Pilot library and receipts:** `G:\Librarian-work\work-ticket-pilot-20261204`
  (`qualification-*.json`, `demos\`).
- **Scripts:**
  - `scripts/work_ticket_trial.py`: qualification, Core-rule assignment, the `--clerk-model` and
    `--repair-model` options.
  - `scripts/work_ticket_demo.py`: the demonstrations.
  - `scripts/work_ticket_study.py`: study plan and summary. It has no runner yet.
- **Takeover plan:** `C:\Users\jakem\.claude\plans\d-librarian-v2-docs-developme-shimmering-kahn-of-deb0306e-936d-4a76-a0d5-2703c9ebcca5.md`.

## Closeout sprint (2026-12-04)

**Measured commits on `codex/work-tickets-2026-12-03`:** JSON-mode request and refusal handling (`a5f6edc`, `a15ca85`); adapter and harness fixes (`ae348fa`); Doctor R6 (`b0bc864`); closeout boundary fixes (`ba64481`); role timeout for R6 probes (`78f4174`); shared R6 WorkService budget, spend and paid-call enforcement (`425aac08`); commission-backed R6 with route assignment after a passing post-check (`a8cc76b`); updated access declarations (`9083802`).

**Measured S5–S7 closures:** probes resolve the configured role timeout; R6 routes its screens, probes, Oracle checks, retries and JSON fallbacks through WorkService reservations under the narrowest mandate and commission limits; the 16th paid call and exhausted budget stop with policy reasons; the commissioned path uses the real ticket, commission and usage stores, and dispatches no call for a stale-manifest, revoked or expired grant. A route remains unchanged through the post-check and is committed only after the check passes.

**Measured test results:** S1, 169 passed; S5, 50 passed; S6, 150 passed; S7, 205 passed across eight explicit suites. The clean-clone full suite at `9083802` ran 293 explicit test files (excluding `ui_demo_core.py`) and reported **3,485 passed, 3 skipped, 5 deselected** in 1,083.05 seconds. Its temporary files were kept on G:. The first full-suite attempt was discarded because an inherited `PYTEST_ADDOPTS` basetemp made nested pytest invocations invalid; the corrected run above passed.

**Measured regression audit:** `scripts/regression_audit.py deletions b20ff21 HEAD` exited 0. It reported no deleted test files. Flags were the `test_effort.py` permission-wait test's deterministic clock edit (explained in `ba64481`) and the ticket-class count assertion in `test_tickets.py` (the new R6 class). No documentation lines were removed.

**Hosted CI (reported):** run `47388969241` for HEAD `9083802` passed on attempt 2. Attempt 1 failed only `core (3.12.10)`: the worker in `test_work_ticket_uses_core_invocation_checks_review_and_local_landing` exceeded its 10-second join, while the other six jobs passed. The failed job was rerun; all seven jobs passed on attempt 2. The same test passed locally on Python 3.11 (1 passed in 7.76s).

**Still open:** the live R6 failure-to-remedy run; the efficiency study; the Lead qualification suite; and the merge. The live run and study remain held for Owner approval before spend.
