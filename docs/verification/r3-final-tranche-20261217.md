# r3: final tranche under the $20 ceiling, 17 Dec 2026

On 17 Dec the Owner raised the r3 ceiling from $15 to $20 ("push to $20 if you need too"; addendum in `owner-decisions.md`). This tranche ran on that budget. The Lead was DeepSeek-V4-Pro and the Oracle was GLM-5.3 at reasoning effort `low`, both assigned in Settings and not pinned. The full run log is `G:\Librarian-work\v3-gate2-r3\results\b4-runs.md`, sections from "Build b299ag" onwards.

## Grading and cap, declared before the runs

Every family was graded on the REX-07 standard: any unmarked scope or range shift, prevalence claim or misattribution fails the run. This is stricter than the 2.9.9 Flash family grading, which passed loose synthesis lines with a note, so the two are not directly comparable. Each family had at most 10 attempts on the final build. The best consecutive run and the pass rate are reported however they came out.

## Product changes

| Fix | Commit | Finding | Change | Test |
|---|---|---|---|---|
| 61 | fa78282 | F-R3-29 | A `staging_list` source row carries `draft` (ok / needs_review / none) and `source_kind`. | `tests/test_staging_list_paging.py::test_a_row_says_whether_a_draft_exists_and_what_kind_of_source_it_is` |
| 62 | d0f9a3d | F-R3-29 | The row also carries `captured`, `captured_reason` and `next` from the capture's quality record. | same test, extended |
| 63 | d0f9a3d | F-R3-30 | The base Lead prompt names two error classes: prevalence claims (mark them or leave them out) and measured ranges (keep them as the note gives them). | `tests/test_prompt_size.py::test_the_base_prompt_marks_prevalence_claims_and_keeps_measured_ranges` |
| 64 | 0baf64c | F-R3-29 | `staging_list` returns `deciding`: the capture lifecycle's own text (`quality.DECIDING`) plus the needs_review step. | `tests/test_staging_list_paging.py` (asserts the deciding text) |
| 65 | 293c1e9 | F-R3-32 | `intake.GITHUB` accepts `github.com/owner/repo` and `www.github.com/...` without a scheme. | `tests/test_intake.py::test_a_repository_named_without_its_scheme_is_still_a_repository` |

Each new test fails without its fix. The full suite at 293c1e9 had 3,964 passed and 7 skipped. `audit_tool_access` reported no problems; the `staging_list` fingerprint was refreshed for fix 64, with its access class unchanged.

Builds:

| Build | Commit | Wheel sha256 | Smokes |
|---|---|---|---|
| b299ag | fa78282 | `d6aa0f96…` | both passed |
| b299ah | d0f9a3d | `33e71528…a4fa8e` | both passed (198 tools) |
| b299ai | 0baf64c | `52d64dad…73a68e` | both passed (198 tools) |

Fix 65 came out of the b299ai runs and is not in a deployed build. The final 3.0.0 build carries it.

## Results on b299ai (strict)

| Family | Attempts | Passes | Best consecutive | Failures |
|---|---|---|---|---|
| Chat | 8 | 5 | 3 | <ul><li>S5 "guarantees a request never runs out of KV cache memory" (S5 measured eliminated tail OOM evictions in soak tests)</li><li>S5 called "counter-evidence"</li><li>"up to 32K" and "appears at 96K"</li></ul> |
| Ingestion | 9 | 7 | **5 (runs 5–9)** | <ul><li>flashinfer: product fault, fix 65, and invented capture details</li><li>sglang: "approving simply commits it", and an invented README summary</li></ul> |
| REX-07 | 1 | 0 | 0 | <ul><li>Verdicts right 3/3</li><li>"a hallmark of real agents"</li><li>"degradation begins past 96K"</li></ul> |
| LH-2 | 1 | 0 | 0 | <ul><li>All three findings dated to the blizzard deployment</li><li>"journaling" added to the capacitor-protected path</li><li>Open First not stated</li></ul> |

Research was measured on b299ag and b299ah: 6 of 13 strict passes, best run of 4. No research step calls `staging_list`, so fix 64 does not change that family.

Product legs that passed live on b299ai:
- **Fix 64.** The staging answer is right: approval is not acceptance; Kwon's batch fetches the PDF and then comes back to be accepted; Softmax needs review; Medusa is a repository.
- **Ingestion records.** Every staged record matched what the reply said: truncation counts, metadata-only, and the PDF URL. A re-ingest was recognised with no duplicate.
- **Quote checks.** In LH-2, the card-only quote refusal named the source passage (fix 57).
- **Oracle catches.** The Oracle review caught the LH-2 calibration-interval overstatement and the REX-07 reservation verdict.
- **LH-2 thread.** It was parked, not closed, as asked.

## Reading

- **What the fixes did.** Fixes 61, 62 and 64 closed the staging-answer fault. The Lead now states the lifecycle from the tool's own text, so it no longer reconstructs it.
- **Fix 63 did not work.** Naming the two error classes in the base prompt did not stop V4-Pro adding them. They appear in drafts and in final replies. The Oracle at `low` passes them more often than it catches them.
- **Where the failures sit.** Under strict grading no assigned Lead passes every family. V4-Pro gets verdicts and quotes right throughout, and every failure is prose scope. Flash passed the short families under the looser grading but failed REX-07, LH-2 and Development.
- **What is left is the Owner's call.** The product-controlled legs pass. Whether to accept the release with these Lead-model shortfalls is the Owner's decision (F-R3-30, M-2.9.9).

## Spend

Paid runs stopped at $13.40 spent and $14.54 committed, against the $20 ceiling (remote usage 5035). This tranche (b299ag–ai) cost about $3.30. A REX-07 run costs about $1.17. At V4-Pro's measured strict rate, one pass in its seven runs (b299z ×2, b299ad, b299ae ×2, b299af, b299ai), three passes in a row are out of reach on the remaining $5.46, so no further REX-07 runs were made. The headroom is kept for an ingestion re-check on the final 3.0.0 build, which carries fix 65.

## Ledger note

The 17 Dec ceiling addendum (fa78282) changed `owner-decisions.md` without a decision event for the new hash, so `validate.py` failed from fa78282 until this record. Event `OWNER-CEILING-20261217` now witnesses the file and supersedes `OWNER-CORRECTION-20261216` and `OWNER-DECISIONS-CURRENT-20261216`, carrying their requirements.
