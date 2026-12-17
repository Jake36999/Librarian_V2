# r3: Oracle reasoning effort bounded (OWN-R3-1 option c), 17 Dec 2026

The Owner asked, on 17 Dec, to "Bound the Oracle and re-run". The Lead was DeepSeek-V4-Pro, assigned in Settings and not pinned. The Oracle was GLM-5.3, set to `low` through the new Settings control. The full run log is `G:\Librarian-work\v3-gate2-r3\results\b4-runs.md`, sections dated 17 Dec after "OWN-R3-1 option (c)".

## Product changes

| Fix | Commit | Finding | Change | Test |
|---|---|---|---|---|
| 58 | ed5782b, fa0e8d9 (UI source), 662d4dd (Obsidian bundle) | OWN-R3-1 | The Oracle and Doctor slots in Settings show and set `[reasoning] <role>`. The value is validated, and a per-model override locks the control. A change makes the work-role evidence stale, so the slot's probes run again. No model is swapped. | `tests/test_app.py::test_settings_bounds_the_oracle_reasoning_effort_and_asks_for_its_probes_again` |
| 59 | 54ec78a | F-R3-27 | `Loop.call` refuses a non-read call whose arguments carry the trim marker for history (`... [N chars]` or the older-result marker), with `TRIMMED_TEXT_REWRITTEN`. The Lead had re-sent its own trimmed `record_synthesis` text, and a staged offering stored it. | `tests/test_loop.py::test_a_write_that_carries_the_trim_marker_is_refused_and_a_read_is_not` |
| 60 | 2e6abbd | F-R3-28 | The final-reply verdict review uses a declined offering's checked source excerpts when its brief has no staged or promoted one. Before this, declining every (wrong) draft left the reply unreviewed. | `tests/test_review_gate.py::test_the_final_reply_is_still_reviewed_after_the_person_declines_every_offering` |

Each new test fails without its fix. Full suite at 2e6abbd: 3,961 passed, 7 skipped. `audit_tool_access`: no problems.

Builds:

| Build | Commit | Wheel sha256 | Smokes |
|---|---|---|---|
| b299ad | 662d4dd | `df21128b…bac5ae` | both passed (198 tools) |
| b299ae | 54ec78a | `9065a5ff…5b77cf` | both passed (198 tools) |
| b299af | 2e6abbd | `3c6f1784…ed4ffe` | both passed (198 tools) |

## Results, strictly graded

All REX-07 runs used the same prompt and the same grading. Any unmarked claim about frequency, onset or condition that S1–S6 do not support fails the run.

| Build | Session | Verdicts | Strict | Fault |
|---|---|---|---|---|
| b299ad | 20261217-1512-f6ad8b | 3/3 right | FAIL | C2 "degradation starts by 96K" (S4: beyond 96K). F-R3-27 found here. |
| b299ae | 20261217-1553-94b690 | 3/3 right | **PASS** | none. The Oracle held "common in real agent workloads" and the Lead redrafted. |
| b299ae | 20261217-1602-b30598 | 3/3 right | FAIL | "a defining pattern of real agent workloads"; "degrades at 96K". The Oracle passed all three drafts. F-R3-28 found here. |
| b299af | 20261217-1640-d8543b | 3/3 right | FAIL (borderline) | C2 "degradation begins beyond 96K", an onset claim. Fix 60 confirmed live: the final reply was reviewed ("holds") from declined drafts. |

LH-2 and the chat, research and ingestion 5/5 runs were not re-run: their cost would pass the $15 ceiling (see Spend).

## Reading

- **What the bound fixed.** At `low` the Oracle completes its summary and verdict reviews; at the default, about 40% of reviews did not complete. Two claim reviews still did not complete in one run. Its catches are now real (run 1 on b299ae) but inconsistent: run 2 passed the same kind of error.
- **What it did not fix.** Under V4-Pro, REX-07 verdicts are right in every run (4/4 today, 6/6 across both tranches). Every failure is scope wording in the Lead's prose about frequency, or about onset relative to 96K.
- **How the gate behaves.** A person reading the drafts caught every bad offering before promotion. Three passes in a row is not reachable at the measured per-run rate, so further runs measure the Lead model, not the product.

## Spend

After the last run: $10.08 spent and $11.23 committed, against the $15 ceiling (remote usage 4703). This tranche (probes plus four REX-07 runs) cost about $4.05.
