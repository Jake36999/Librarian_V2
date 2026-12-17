# r3 under a reassigned Lead: record (17 Dec 2026)

This follows `r3-campaign-20261217.md`. Owner, 17 Dec, answering "keep the current Lead and freeze, or reassign the Lead and re-run the short items": **"Reassign and re-run"** (tracker OWN-R3-2).

The per-run notes are in the harness log `G:\Librarian-work\v3-gate2-r3\results\b4-runs.md`, under the sections from "Lead reassignment" onward.

## Lead
- **Assigned:** DeepSeek-V4-Pro, through r3 Settings → Models & services → Lead. It was not pinned.
- **Qualification:** the L1 strict tool-continuation probe passed (screened, $0.000753), the same standard as the setup Lead.
- **Other roles (unchanged):**
  - Clerk: Qwen3-Coder-480B
  - Oracle: GLM-5.3
  - Doctor: DeepSeek-V4-Pro
- **Work-role probes:** re-run after fixes 51-55. Oracle 3/3 at fp 10b9e3d2; Doctor passed.

## Builds
| Build | Commit | Wheel sha256 | Checks |
|---|---|---|---|
| b299y | ddb2067 | 0161288c… | CI 8/8 |
| b299z | ce50433 (fix 56) | 38637245cf1aeee47f6bab9f28cfc86c406a4303338230fa8792b20bceb2f96c | both smokes pass (198 tools); identity "2.9.9, commit ce50433aad8a, installed" |

## Results, strictly graded
| Item | Build | Result | Failing step |
|---|---|---|---|
| Development | b299y | F, P, P | run 1: a false causal account of the bug |
| Development | b299z | F | an invented ImportError in a test file that does not exist |
| REX-07 run 1 | b299z | FAIL; verdicts C1/C2/C3 all right | final reply asserts "a common agent workload pattern" (not in S2; its own gaps section says frequency is unmeasured); final-reply review incomplete |
| REX-07 run 2 | b299z | FAIL; verdicts all right | same claim ("a clear failure mode common in agent workloads"); final-reply review incomplete |
| LH-2 | b299z | FAIL | staged offering's Unknowns repeat "all numbers come from the blizzard", which the verdict review held twice and missed on the third, incomplete pass; also "unsealed" for "non-journaled", an added condition, Open First empty |

Development was stopped after four runs under V4-Pro (two passes), because it fails the same ways as Flash at about 50% a run.

REX-07 was stopped at 0/2. A strict 3-consecutive count cannot complete in this tranche, and a third run adds cost without changing that.

## Product finding
- **F-R3-26 (fix 57).** A `check_quote` on summary-card wording said only "quote the source's words instead". The third-party refusal named a graph route the dossier does not have. So the Lead spent a turn on raw reads and macros. The passages were one in-text search away, and Flash's earlier attempt used that search.
- **The fix:**
  - The card-only result names the closest source passage, using the same helper as the `draft_offering` refusal.
  - When the note's document text is indexed, the result also returns `next` = `search(intent='in_text', source=...)`.
  - The refusal names the in-text search.
- **Test:** `tests/test_track_e_m7.py::test_a_card_only_check_points_at_the_source_words`. It fails before the fix.

## Reading
- **What V4-Pro changed.** It gets REX-07's C3 right: "not established at steady traffic", both runs. Flash never did, in any r3 run. It does not fix the remaining failures. Each is one unmarked or mis-scoped sentence in Lead prose.
- **The incomplete review.** Three of the four strict failures today passed through a verdict review that "could not complete the bounded review":
  - REX-07 runs 1 and 2: the final-reply review.
  - LH-2: the third draft's review.
- **When the review completes, it catches these errors.** It held LH-2's blizzard overreach twice. On b299i it steered REX-07 to a strict pass.
- **The evidence points to OWN-R3-1 option (c)**, a bounded Oracle reasoning effort so the review completes, as the lever. A further Lead change does not fit the evidence. This is the Owner's decision.

Spend after these runs: local spent $6.03, committed $7.18, against the $15 ceiling ($6 target).
