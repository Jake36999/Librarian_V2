# Track C3: Commissioned Ingestion Measurement

**Status:** complete on fresh scratch run `20261128T055052-c3-178893`; all 8 sources accepted and handed over in two scripted Core phases.
**Run harness:** [`scripts/run_c3_commission.py`](../../scripts/run_c3_commission.py)

## Preflight

The read-only preflight found all **8 PDFs** under the fixed M5 source folder, in its `baseline/` and `external/` subfolders. It recorded each file's path, size and SHA-256 for before/after comparison. The source folder, the prior M5 libraries and the shared intake queue are not modified by the harness.

The initial no-write preflight checked the shared `2026-11-28-tracks` ledger and found **$0.0214218** in delegated calls and **$0.309814** in completed application runs. The failed run `20261128T021645-c3-6d9b9f` was reconciled as **failed, $0.00 actual model spend**; its $0.25 reservation was released. The remaining pool headroom is therefore unchanged. A new attempt will reserve **$0.25**, leaving **$14.418764** after the reservation. The ledger reservation is written under its lock immediately before execution and settled with actual library usage when the run exits.

No library was created and no model call was made by preflight.

## Final measured result

The final measurement ran in `G:\Libraries\_scratch\track-c3-measured-final4-20261128\library`, from an empty staging state. The commissioned `ingest-folder` pipeline itself queued exactly 8 sources; no source was pre-queued. It processed all 8 to an eligible state (7 `enriched`, 1 `partial`), the consolidated question listed all 8, and the single answer accepted all 8. The commission recorded `handover.status = completed` at `2026-11-28T06:09:16Z`, with a historical harness field `tier0_turns = 2` (assigned, not measured), no deferred or reserved items, 11 person/Core calls, and 3 MCP calls. The partial item followed the existing HTTP 429 cleanup fallback; its read completed from raw extraction and it remained eligible. The queue step and question/answer path completed without a permission timeout.

The library recorded **$0.154893** actual model spend, below both the **$0.25** application reservation and library ceiling. The shared ledger settled run `20261128T055052-c3-178893` as `completed` at that amount. The 8 source-folder SHA-256 values before and after matched. The scratch library was isolated; the fixed source folder and shared intake queue were not written. Full step records, item IDs, call/token totals, and before/after hashes are in the run's `summary.json`.

An earlier stale-worker run, `20261128T053706-c3-04453d`, was stopped after repeated 150-second `PERMISSION_UNANSWERED` read-stage waits. That worker was created before the final marker-stripping worker-context fix and is not a measurement of current code. Its 40 Gemma calls cost **$0.005984**; the ledger marks it `cancelled_incomplete`. Other preserved attempts are:

| Run | Outcome | Actual spend | Finding |
|---|---|---:|---|
| `20261128T021645-c3-6d9b9f` | Failed | $0.000000 | Initial commission path did not reach a successful pipeline/answer. |
| `20261128T023638-c3-11fbb7` | Failed | $0.000000 | Question returned `no_delegable_decisions`; no valid handover. |
| `20261128T033139-c3-c18f80` | Failed | $0.005957 | `ingestion_begin` was refused by permission enforcement. |
| `20261128T051621-c3-b1babc` | Failed | $0.006059 | `process_approved` hit the provenance Ask; no batch start. |
| `20261128T053348-c3-428e39` | Failed | $0.006059 | Batch started, but its worker lacked the verified session context and reads were refused. |
| `20261128T053706-c3-04453d` | Cancelled/incomplete | $0.005984 | Stale worker repeatedly waited 150 seconds for `deep_read`; cancelled after preserving logs. |
| `20261128T055052-c3-178893` | **Completed** | **$0.154893** | Current code: pipeline queued 8, question/answer accepted 8, handover completed in two turns. |

All application reservations were reconciled in the shared ledger. The final run's $0.25 reservation was settled to $0.154893.

## Measurement path

The harness creates a fresh, uniquely named scratch library under `G:\Librarian-work\track-c-c3-run-<run-tag>\library`, configures a $0.25 library budget ceiling and the G5 Geo-Grapher runtime, and uses the same fixed eight-PDF folder as M5. It prepares the folder cards as the person, then issues a short-lived, session-bound commission for the exact `ingest-folder` manifest, normalized inputs and folder root.

The harness groups the overseer's work into two turns:

1. Run the commissioned `ingest-folder` process through MCP and wait for the batch result.
2. Obtain one fresh consolidated question, account for every eligible source as accepted or deferred, and complete handover.

The result will distinguish these two harness turns from individual Core/MCP calls. Since the harness calls the Core directly rather than invoking an external tier-0 model, it will not claim tier-0 model-token savings. It will report Core calls, in-library model calls/tokens/cost, accepted/deferred/reserved items, handover, elapsed time, tickets, and unchanged source-folder hashes.

## Execution gates

- Keep the C3 application-run reservation at **$0.25** and the library's own ceiling at the same amount.
- Run only after the C2 clean full test suite and the shared ledger preflight pass.
- Fail closed if the fixture is not exactly eight PDFs, the scratch library already exists, the G5 runtime is missing, or the ledger no longer has room.
- Never persist or print the commission bearer capability. The summary records only its redacted commission reference.
- A result above the cap or with a non-completed handover is reported as incomplete; do not retry against the same scratch library.
- The early `BUDGET_SPENT`, queue-closure, provenance Ask, missing worker-session, and stale worker-context failures remain recorded above. The implemented path validates nested pipeline/action closure, authorizes only exact approved staged IDs beneath the commissioned folder, propagates the verified session into the commissioned batch worker, and removes only the per-call publication-review marker before dispatch. The worker retains session taint; uncommissioned batch workers retain their previous sessionless behavior. Focused positive/negative tests cover these boundaries.

## Independent design review limitation

The first sanitized MiMo Pro review (`20261128T012959-763a220d`) returned no review text because its 1,500 completion tokens were consumed by reasoning (`finish_reason=length`); the provider usage estimate, **$0.001301049**, was reconciled in the shared ledger. One authorized GLM-5.3 follow-up (`20261128T013534-562bcecf`, **$0.0018565**) returned five abstract design risks, with final test suggestions truncated at the 400-token cap. No implementation files were sent. Local verification confirmed exact tool/decision allow-lists and attribution-only names. The answer race is closed: full staged-record digests are checked in the staging write intent and exact persisted fingerprints are rechecked by VaultWriter before write; the deterministic mutation test passes. Folder grants intentionally bind the canonical approved root, with normal intake checks still applied, rather than freezing all file bytes. Revocation blocks subsequent admissions but cannot cancel an already-dispatched provider request; later actions and acceptance/handover require a still-active commission.

## Current verification and closeout

- Access audit: **208 registered / 103 content / 0 problems**.
- Current adjacent commission/Broker/staging/batch/session/access suite: **101 passed, 1 deselected**. The single deselection is the CredRead `WinError 5` test independently reproduced on unchanged base `c22781f`.
- The all-suite invocation is not green: it is baseline-blocked by intermittent Windows MCP/Geo teardown hangs and CredRead failures reproduced on unchanged `c22781f`. No broad test exclusions were used to claim a clean full-suite pass.
- Regression comparison and deletion audit are recorded above; the §19 entry and reports were committed locally in `af084f7`. No push or merge was made.

## M0 comparison and measurement correction

M0 reports 8 main-path and 10 worst-path Tier-0 turns as diagram model figures, explicitly stating that historical turns were not measured. The C3 runner records 3 MCP calls and 11 person/Core calls, including setup and inspection; it invokes no external Tier-0 model. Therefore two grouped phases cannot establish a measured 75% turn reduction or token saving against M0. Actual Tier-0 turns and model tokens are unmeasured, not zero.

The runner now records `tier0_turns=null`, `tier0_model_tokens=null`, `measurement_kind=scripted_core_phases` and the number of logical phases actually entered. The historical run summary remains immutable evidence, with its assigned field explained here. Accepted notes, completed handover, source hashes and actual provider usage remain valid evidence. An external-harness token/turn comparison requires an observed model trace and a comparable baseline; the available M0 record cannot supply that baseline.
