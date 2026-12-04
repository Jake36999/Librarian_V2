# Work-ticket demos: harness or model choice? (4 December 2026)

**Question from the Owner:** the ticket service is reported complete, yet the demos still show weaknesses. Is the cause the harness or our model choice?

**Answer:** mostly the harness and its contract, plus one wrong model choice that the harness let through.

- **Harness failures.** Of the 31 failed demo runs, 16 were harness defects. All 16 are fixed on the branch.
- **Model-choice failures.** 12 failed runs came from one pairing, the gemma-4-26B Clerk with the Seed-2.0-code Doctor. Qualification had tested a different reply format from the one the work used, so it never caught that this pairing could not do the work.
- **Since the fixes and the change of models:** the last three development runs met their intended outcome. That is one run per case. It is a working result, not a reliability figure.

Four harness weaknesses are still open. None of them is reported in the takeover report:

1. JSON mode is never requested.
2. The timeout is fixed at 120 s for every model.
3. The spend reservation can be exceeded by a model that ignores `max_tokens`.
4. The L1 screen mislabels whether reasoning was replayed.

**How this was measured.** No model calls were made and nothing was spent. Every number comes from the saved pilot `G:\Librarian-work\work-ticket-pilot-20261204`. The pilot was re-graded with the branch's own checks at `b20ff21`, using a clean `git archive`. The scripts and their outputs are in [`evidence/`](evidence/):

| Script | What it does | Output |
|---|---|---|
| `regrade_probes.py` | Re-grades all 42 qualification replies | `regrade_probes.json` |
| `live_replies.py` | Lists the features of every Clerk and Doctor reply in the ledger | `live_replies.json` |
| `audit_demo.py` | Classifies all 39 demo runs, the probes and 121 attempts | `audit_demo.json` |

Run them in that order from `G:\Librarian-work\demo-diagnosis-20261204`. Tags follow the evidence rules:

- **verified:** re-measured here;
- **plausible:** consistent with the evidence but not re-measured;
- **unverified:** reported only.

## 1. Every demo run, classified

`audit_demo.py` covers 39 runs: 21 development, 15 research and 3 restart. 8 met their intended outcome.

| Class | Runs | Cause | Status |
|---|---|---|---|
| Harness | 7 | The Oracle reply reader refused JSON wrapped in a code fence. The Oracle had accepted every one of these candidates. | Fixed in `a1ae50e`. |
| Harness | 6 | The Oracle prerequisite was missing because the role was not yet screened when the research demos ran. This was setup order. | Fixed. |
| Harness | 3 | The rate-card key: the code read `input_per_1m`, but routes carry `price_input_per_1m`. | Fixed in `96f8e7d`. |
| Model choice | 7 | The gemma-4-26B Clerk's patch was still unusable after Doctor repairs. | The assignment has since changed. |
| Model choice | 5 | Seed-2.0-code as Doctor did not answer within the fixed 120 s timeout, with one try. In every one of these runs the Doctor was repairing a gemma patch. | The assignment has since changed. |
| Model or contract | 1 | Research: a quoted extract was not found verbatim in its source. The takeover report says the helper joined a two-line passage with a space (plausible). | Open: Owner question 2. |
| Provider | 1 | HTTP 429 rate limit, in a restart run. | None needed. |
| Unresolved | 1 | DeepSeek-V4-Pro + Seed: the patch did not apply after two Seed repairs. The base file is no longer in any fixture history, so the patch cannot be re-applied. n=1. | — |

**Development runs by Clerk and Doctor pair** (verified):

| Clerk / Doctor | Time (UTC) | Intended outcome | What failed |
|---|---|---|---|
| gemma-4-26B-A4B-it / Seed-2.0-code | 02:44–03:54 | **0 of 12** | 7 unusable patches, 5 Doctor timeouts |
| DeepSeek-V4-Pro / Seed-2.0-code | 05:46–05:49 | 2 of 3 | 1 unresolved |
| DeepSeek-V4-Pro / Qwen3-Coder-480B | 06:17–06:19 | 0 of 3 | The Oracle reader; fixed at 06:22 |
| DeepSeek-V4-Pro / Qwen3-Coder-480B | 06:22–06:23 | **3 of 3** | — |

**The gemma Clerk failures are the model under this contract, not the instruction.** None of its 12 replies:

- had a `diff --git` header;
- gave the file bases as SHA-256 hashes.

5 of the 12 replies were not parseable at all. 9 of the 12 came after `71150e3` (02:58), the commit that names the header in the instruction. Under the same contract, DeepSeek-V4-Pro included the header in every reply.

Wording: gemma-4-26B **did not** produce usable patch_v1 replies under this configuration. It still serves as research helper: 21 attempts, median 6 s, no failures attributable to it except the one quote case.

## 2. Qualification probes, re-graded

All 42 saved replies were re-graded with the branch's current checks: `grade_oracle`, `reply_object`, `patch_files` and `recount_hunks`. Each Clerk patch was also graded without the hunk recount. Results are verified.

| Role | Model | Recorded pass | Re-graded now | Without recount | Reading |
|---|---|---|---|---|---|
| Clerk | Qwen3-Coder-480B | 0/3 | **3/3** | 0/3 | Harness: the hunk-count check was too strict |
| Clerk | DeepSeek-V4-Pro | 3/3 | 3/3 | **1/3** | Its passes depend on the recount too |
| Clerk | gpt-oss-120b | 1/3 | 1/3 | 1/3 | Model under this configuration: `@@` headers with no ranges |
| Doctor (patch) | Qwen3-Coder-480B | 3/3 | 3/3 | 0/3 | Passes depend on the recount |
| Doctor | Seed-2.0-code | 5/6 | 5/6 | — | One patch reply failed. The takeover report says it miscopied the base SHA-256 (unverified). |
| Oracle | Qwen3.5-397B (effort none) | 0/3 | **3/3** | — | Harness: effort-mapping grading, fixed in `2a18ba5` |
| Oracle | gpt-oss-120b (effort low) | 0/3 | **3/3** | — | Harness: same bug |
| Oracle | MiMo-V2.6-Pro | 1/3 | **3/3** | — | Harness: fenced JSON only |
| Oracle | GLM-5.3 | 2/6 | 4/6 | — | 2 fence-only; 2 substance (`accepted` flipped) |
| Oracle | Qwen3-235B-Instruct-2507 | 3/3 | 3/3 | — | — |

Two consequences follow.

**The recount is load-bearing.** Every patch_v1 pass in the final role set depends on it, except one DeepSeek reply. That supports keeping it (takeover question 3). It also means the models' own hunk line counts are routinely wrong. That stays acceptable only because start lines and content are still checked against the base, which is verified by its hash.

**Three Oracle candidates were turned down only by harness failures:** Qwen3.5-397B, gpt-oss-120b and MiMo-V2.6-Pro. GLM-5.3 is the only one with substance failures.

## 3. Open harness weaknesses

Line numbers are in the branch at `b20ff21`. These are reported, not fixed: the branch belongs to the other agent.

| # | Weakness | Evidence (verified) | Where | Suggested direction |
|---|---|---|---|---|
| H1 | **JSON mode is never requested on the work path.** The 2026-12-03 records mark ten routes `structured_output: true`, but nothing on the provider path adds `response_format`. Only the legacy Clerk (`clerk.py:1433`) does. Fenced JSON, the commonest harness failure (7 runs and 5 probes), is now absorbed by `reply_object`. It is still never prevented at the source. | `structured_output` is false on 0/121 ticket attempts and 0/42 probes | `providers.py:946` only reports it | P6 from the 2026-12-03 proposal: request JSON mode where the reviewed record says it works, and keep the unwrap as a fallback |
| H2 | **The timeout is fixed at 120 s for every model.** Uncertain delivery correctly blocks the ticket with no blind retry. But the limit is the same for a model whose median is 5 s and for one whose median is 88 s. | Seed-2.0-code as Doctor: median 87.5 s, max 121 s, 6 of 28 attempts uncertain. Every other role and model: max ≤ 29 s. | `providers.py:1049`, `providers.py:783` | A per-record or per-role latency budget. Or treat a model's typical latency near the timeout as an assignment warning. |
| H3 | **The reservation can be exceeded.** It is priced at `output + reserve` (5,120 tokens). DeepInfra let Seed-2.0-code emit more than the `max_tokens` it was sent. | 16 of 22 Seed attempts with usage went over `max_tokens` 5,120, up to 9,714 tokens. 15 cost more than their reservation, up to 69.5% over. No other model went over. | `work_service.py:496` | Treat output over the bound as a provider-honesty finding on the record. Either price that route's reservation at observed output, or exclude the route from budget-tight roles. |
| H4 | **The L1 screen mislabels reasoning replay.** `reasoning_replayed` is a copy of `reasoning_content_returned`. It never looks at what was sent. Qwen3.5-397B's record is reviewed, with `never_replay`. It matches by model and host, and `apply_dialect` runs inside the adapter that the L1 path uses, so reasoning was most likely stripped (plausible: the wire body is not saved). The takeover's "reasoning replayed" rests on this field. | The flag is true on every reasoning model's L1, including GLM-5.3, Seed and gpt-oss | `hosts.py:671-672`; L1 path `app.py:2076-2113` → `model_invocation.py:1100` | Record whether the dialect stripped the field, not whether the model returned it |
| H5 | **The L1 screen gives a thinking model tiny output budgets:** 64 tokens for the tool call and 256 for the answer, plus the 1,024 reserve on reviewed records. Qwen3.5-397B passed the first step, then called the tool again instead of answering. A small budget is one plausible cause, alongside model behaviour. It is not separable from this n=1. | One L1 run, 02:20 | `app.py:2090`, `app.py:2105` | Re-run the L1 for Qwen3.5-397B once (cents) before calling it a model gap |
| H6 | **Clerk patches arrive with CR line endings.** On this machine `core.autocrlf=true` (global). The base files are checked out with CRLF, and the Clerk echoes them. The controller already retries `git apply` on an LF copy, so this caused no failure here. | 16 of 22 Clerk patches contain CR; 0 of 31 Doctor patches | `development/controller.py:84-108` | Keep the LF retry. Consider checking out the fixtures and worktrees with `core.autocrlf=false`. |

## 4. The takeover report, claim by claim

| Claim or question | Verdict | Note |
|---|---|---|
| "Most live failures were contract defects, not model failures" | **Agree**, with a qualification | 16 of 31 failed runs were harness and 12 were model choice. The 12 trace to a qualification that probed the wrong format, which is itself a harness defect (fixed in `de086b9`, `493d49c`). |
| Development 3 of 3 | **Agree, n=1 per case** | Verified: 06:22–06:23. That supports "works", not "reliable". |
| Restart passes | Agree | 1 of 3 restart runs met the intended outcome. The other two were the 429 and the Oracle reader, both outside the restart logic. |
| Research 2 of 3 | Agree | The third is the quote case (question 2). |
| Qwen3-Coder 0/3 → 3/3 with the recount | **Agree** (verified) | — |
| gemma Clerk: corrupt diffs | Agree, and stronger | 0 of 12 replies had a header or SHA-256 bases, including the 9 after the header instruction. |
| Seed-2.0-code as Doctor | Agree, and add cost and latency | H2 and H3 above. |
| GLM-5.3 "3 of 6" | Partly | With the unwrap it is 4 of 6. 2 are real substance failures. |
| Qwen3.5-397B "reasoning replayed" | **Disagree on the cause** | See H4 and H5. The field cannot show replay, and the dialect most likely applied. |
| Q1: record superseded runs | Agree | Three Oracle candidates and one Clerk candidate are blocked only by harness failures (section 2). |
| Q2: quote line-break tolerance | Agree, if both forms are recorded | — |
| Q3: keep the unwrap and the recount | **Agree** | The recount is load-bearing (section 2). Pair the unwrap with H1, so that it becomes a fallback. |
| Q4: Lead suite before use outside the pilot | Agree | 33 Lead attempts, median 6 s, no failures. That is still not a qualification. |
| Q5: Qwen3.5-397B adapter gap | **Disagree, as framed** | It is not an adapter gap: the dialect path exists and the record matches. Re-run L1 once (H5) and fix the label (H4). |
| Q6: run the study | Agree, after H1–H3 | Otherwise the study measures the 120 s timeout and the fence unwrap, not the service. |
| Q7, Q8 | No view | Outside this diagnosis. |

## 5. Assignments (the Owner's decision)

The evidence above supports the takeover's final role set: Clerk DeepSeek-V4-Pro, Doctor Qwen3-Coder-480B, Oracle Qwen3-235B-Instruct-2507. Notes:

- **Clerk.** DeepSeek-V4-Pro passed in 2 of 3 replies only because of the recount. Keep a second Clerk qualified as a fallback. Qwen3-Coder-480B re-grades 3 of 3, but its record says experimental until Q1 is answered.
- **Oracle alternates.** Qwen3.5-397B, gpt-oss-120b and MiMo-V2.6-Pro all re-grade 3 of 3. They are worth re-qualifying once Q1 exists, so the Oracle is not a single point of failure.
- **Seed-2.0-code.** Not for Doctor under the 120 s timeout. Its output also overruns the reservation (H3).

## 6. Recommended next run (not run)

Spend was not approved, so these were not run:

- one L1 re-run for Qwen3.5-397B with a larger budget;
- one further pass of the three development cases with the final set.

Together they cost no more than $0.15 at the measured rates. The development set's last pass cost $0.009.

A larger n is needed before calling the development path reliable. Five passes per case would cost about $0.05 and would give a first rate, not a single pass.
