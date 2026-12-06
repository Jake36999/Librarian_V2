# Librarian V3 application-system review

**Status:** In progress. This index is a route to versioned acceptance evidence; it is not a V3 readiness verdict.

**Candidate line:** `codex/work-tickets-2026-12-03` at `916ec08be417e7dd40528ce9cbaa856a77b3d216`, with the selected EVI-95 dirty source snapshot preserved as checkpoint `3fc6a0e135821d8ad71f4aa7a25a42f4f0468a4e` (tree `e7a4c73aa241cff19aaf1f3786c50a791b2f9c3e`). The checkpoint is in an isolated preservation clone; it is not a commit, merge or rewrite on any original project branch. No product integration, publication or deployment has occurred.

## Scope and authority

The campaign covers the installed Librarian, its user-visible journeys, conversational and agent-driven work, the native ticket service, the Core/plugin boundary, package and CI identity, and evidence-backed architecture consolidation. The approved V3 gates include a stable UI across supported capabilities; short and sustained agent task families; native ticket execution and recovery; clean installation; plugin compatibility; and the complete REX-01–REX-22 disposition.

The existing seven UI changes and all other dirty work are preserved. No source notes, review cards, project registry, content-roots configuration, main index database or WAL were intentionally written. During EVI-121, the mode=ro/query-only SQLite inspection changed the active index.sqlite-shm sidecar size and timestamp; this unplanned transient filesystem write is recorded and was not restored. Adapters, provider configuration, routes and spending limits were not changed. No paid call, merge or deployment occurred. PID 62200 and port 53731 were absent on the final recheck; the live app was not restarted against the library, and the reason it stopped is unknown.

## Review documents

- [Acceptance summary](acceptance-summary.md) — current build identity, verified journeys, fixes, limits and open gates.
- [FND-40](FND-40.md) — staging summary-scan attribution; performance gate remains open.
- [Branch consolidation addendum](branch-consolidation.md) — current BCR dispositions, candidate reconciliation, preservation verification and decision queue.
- [Approved 22-requirement inventory](../../../reports/2026-12-05-app-system-review/review-expansion-requirements.json) — source requirement definitions and priorities.

The complete branch-level evidence remains outside the product repository:

- [Full branch capability matrix](file:///G:/Librarian-work/2026-12-05-system-review/branch-consolidation/branch-capability-matrix.md) — 24 primary branches, 21 supplementary refs, all 14 Librarian worktrees and the separate Studio/Geo repositories.
- [Integration decisions](file:///G:/Librarian-work/2026-12-05-system-review/branch-consolidation/integration-decisions.md) — selected source, capability dispositions, proposed integration order and exact AM-01 through AM-03 decisions.
- [EVI-104 repeated installed UI smoke](file:///G:/Librarian-work/2026-12-05-system-review/EVI-104/JRN-70-repeat-addendum.md) — five strict identical-runner passes; prior pass and harness failures remain separately classified.
- [EVI-103 branch reconstruction and checkpoint correction](file:///G:/Librarian-work/2026-12-05-system-review/EVI-103/assessment.md) — BCR-16 scope and verified source OID correction; earlier snapshots remain preserved.
- [Branch consolidation requirements](file:///D:/Librarian_V2/reports/2026-12-06-branch-review/branch-consolidation-requirements.json) — owner-supplied BCR-01 through BCR-16 inventory; treated as requirements, not additional authorization.
- [Ignored/generated inventory](file:///G:/Librarian-work/2026-12-05-system-review/branch-consolidation/ignored-generated-inventory.md) — generated and ignored categories observed during preservation; no ignored content was copied or removed.
- [EVI-100 candidate test manifest](file:///G:/Librarian-work/2026-12-05-system-review/EVI-100/manifest.json) — final isolated candidate identity, reproducible wheel, installed UI smoke, Core regression and preserved attempts.

## Evidence archive

Raw logs, screenshots, package artifacts, hashes, the preserved UI patch and detailed branch/architecture/requirements reports are stored outside the product repository at:

`G:\Librarian-work\2026-12-05-system-review\`

The external archive contains `environment-branch-inventory.md`, `branch-feature-matrix-current.json`, `architecture-map.md`, `plugin-boundary-inventory.md`, `journey-evidence.md`, `findings.md`, `failed-attempts.md`, `requirements-disposition.json`, `preservation-manifest.json`, `work-ticket-ui-preexisting.patch`, test logs/JUnit, installed-wheel smoke output and screenshots. The branch-consolidation subdirectory contains the current branch matrix, decisions, preservation bundles and generated/ignored inventory. The linked EVI-100 directory contains candidate build/test evidence. It contains no provider credentials or copied source-document contents.

## Stable identifiers and evidence rules

- Requirements: `REX-01` through `REX-22`; branch requirements `BCR-01` through `BCR-16`.
- Journeys: `JRN-01` through `JRN-81`.
- Findings: `FND-01` through `FND-40`.
- Evidence: `EVI-01` through `EVI-123`.

Every result names the tested revision/build and fixture. Statuses distinguish pass, partial, blocked, untested and deferred. A listed tool, HTTP success, empty result or model narration alone is not acceptance. One-off scratch timings do not satisfy the approved p95 targets or repeated final-candidate gates.

## Current completion statement

The installed source/package/UI identity has been checked on fresh candidate wheels. EVI-88 matched all 258 package files across source, wheel and site-packages and passed bounded Settings/Search/staging/ticket-board journeys once. EVI-90 used the official Windows CPython 3.13.17 runtime with the hash-locked CI dependencies: the full candidate Core pytest selection passed 3,528, skipped two, deselected five and emitted five deprecation warnings in 1,304.95 seconds. The formerly failing takeover-response test passed 30/30 repeats, and all nine reopen tests passed.

The historical hosted run on committed `916ec08` remains failed in its Python 3.13.17 Core job; the exact candidate was tested locally and the hosted workflow was not rerun or pushed. This is not a hosted green result. Installed UI evidence remains bounded to one scratch run and does not establish representative performance, five-run stability or in-app agent task completion. The current application process is absent; the campaign did not restart against the live Resource Library.

The prior Python 3.13.14 full-suite record had 3,510 passes plus one stale access-declaration failure, two skipped and five deselected. The declaration-only correction passed focused tests and the auditor, but that prior suite was not rerun after it. EVI-90 is a later exact-version run on the current preserved candidate and does not rewrite that history. No broad completion percentage or V3-ready claim is made.

The historical `run_workflow` omission came from the older `feat/video-plugin@ae61281` build. The newer candidate bundle tests include `run_workflow`; evidence so far does not establish that workflow progression is broadly harmful or beneficial. Compare ordinary chat and workflow-assisted journeys by task family before changing that design. The code-intelligence catalog is large; EVI-78's issue was task-specific offer selection, not proof that those underlying tools do not exist. PDF filenames were only discovery leads: the 12 prior candidates were checked by DOI or exact title/author and SHA-256, then copied to recorded paths; that good outcome is not evidence of a reliable general resolver. `Resource Library` registration did not prove it is the intended Source Log; identity remains unresolved. The earlier 437 schema-completeness findings did not establish SQLite corruption. No adapter-layer change is supported by the current findings, and adapters/provider configuration remain protected.

The hosted CI rerun, full native multi-file development ticket through the in-app Lead, short and sustained conversational task families, representative-scale performance, repeated final-candidate journeys, plugin failure modes, actual App Core takeover/recovery, intended Source Log identity, and the unresolved concurrent PDF spend overrun remain open. No broad completion percentage or V3-ready claim is made.

## Latest CLI evidence increment

EVI-60 records the installed `librarian --help` check and build-command follow-up. The CLI entry point ran from the clean no-MCP wheel; context/developer command behavior, hard ToolSet unavailability and plugin compatibility remain untested. See the external evidence manifest for hashes and the preserved success/failure outputs.

## Latest native work and Geo increment

JRN-36 records 104 deterministic native-work regression passes; JRN-37 records the installed no-MCP scripted Lead intake/permission/draft persistence journey; JRN-38 records why the November Geo graph cannot prove dependencies for this December candidate. FND-19 tracks that graph evidence limitation. See the external archive manifest for EVI-61 through EVI-63, full logs, harness failures and exact build identity.

## Latest full-suite and access-review increment

JRN-39 records the full default suite result and its single stale `dispatch_plan` access fingerprint. FND-20 records the cause and fingerprint-only correction. Focused access declaration tests and the complete tool-access audit passed after correction. See EVI-64/EVI-65 and the archive manifest; the post-correction full run later passed 3,501 tests (JRN-40/EVI-66); hosted Python 3.13.17 CI remains open.

## Latest full-suite and Python-version increment

JRN-40 records the passing default suite after the access-fingerprint refresh. FND-21 tracks the Python 3.14 tar extraction compatibility warning; 3.14 is outside current support. EVI-66 contains the complete run log and exit. See JRN-39/FND-20/EVI-64/EVI-65 for the first failed run, correction and focused retest.

## Latest exact-interpreter CI increment

JRN-41 records the hosted Python 3.13.17 failure test replayed locally on that exact Windows interpreter and the complete 9-test reopen module pass. FND-05/FND-13 distinguish this local evidence from the still-unrerun hosted workflow. EVI-67 includes Python.org runtime/manifest hashes, test logs and preserved setup failures.

## Latest sustained-traffic increment

JRN-42 and FND-12 record the repeated 30-round timeout and measured refresh/queue split. The checkpoint assertion was narrowed to the expected per-round PASSIVE maintenance calls; the 10-round profiled diagnostic passed, while unchanged 30-round acceptance remains failed. REX-14 stays partial pending representative and 2x-corpus latency/recall evidence. See EVI-68.

## Latest work-isolation increment

JRN-43 records a scratch-only two-library WorkService isolation test plus restart, patch and landing regressions (7 passed). This covers separate ledger roots in one process; separate Core-process isolation and crash-boundary state comparisons remain open under REX-03. See EVI-69.

## Latest two-Core isolation increment

JRN-44 records two coordinated App Core instances with separate scratch libraries and WorkService ledgers; the focused seven-test isolation/recovery/patch/landing slice passed. Separate OS-process interruption and execution-boundary recovery remain open under REX-03. See EVI-70.

## Latest legacy library census — JRN-45

The current read-only Resource Library census separates legacy Markdown schema gaps from SQLite integrity. The old V1 index is physically intact but stale; no V2 content-root manifest or derived index is configured at that path, and intended Source Log identity remains unresolved. See JRN-45/FND-22/EVI-71 for exact counts, source hashes, limitations and no-mutation evidence.

## Latest native-work process recovery check — JRN-46

A scripted native ticket was approved, interrupted in a reserved helper call and recovered by a successor Core without redispatch. The 60-test focused work-service slice passed; other crash boundaries remain open under REX-03. See EVI-72.

## Latest cross-source context provenance — JRN-47 / FND-23 / EVI-73

A scratch context package reproduced and fixed dropped Librarian-note and project provenance. Candidate manifests now retain note revision receipts and hashes, project Git revision/current-byte hash/dirty status, and linked-worktree revisions. Missing source/anchor gaps, synthetic Geo snapshot, readable artifact handle and changed-content reuse invalidation were verified; the focused regression group passed 110 tests on Python 3.11.3. REX-04 remains partial pending actual Geo packet/native WorkService page and range evidence. No live library, adapter or provider configuration was changed.

## Historical evidence hash audit — JRN-48 / FND-24 / EVI-73

Read-only validation found five unrecovered historical digest mismatches in EVI-31/EVI-43 (307 of 312 entries matched at audit time). Current EVI-73 artifacts validate. The old hashes were not rewritten to fit later files; claims that depend on those five exact artifacts remain blocked. See `evidence-manifest-validation-rex04.json` and FND-24.

## REX-05 context-budget boundary — EVI-74

The 160-test focused scratch run passed on Python 3.11.3. Two local scripted-worker tests verified UTF-8 byte accounting for serialized multilingual messages and refusal before attempt reservation/dispatch when the byte bound cannot fit. The configured model cache has no model-specific tokenizer JSON, so tokenizer, delivered-token and billing limits remain unverified. No provider call was made. EVI-74 records the current dirty test file, exact two-test excerpt, tokenizer-cache check, preservation snapshot and regression output. REX-05 remains partial.

The same run passed one deterministic REX-06 helper path: a required finding after the preview reached scripted synthesis through a durable result handle. It does not cover restart-before-synthesis, late DAG synthesis or real-agent delivery. REX-06 remains partial.

## REX-06 durable result recovery — FND-25 / EVI-75

A real child-Core scratch test now stops immediately after a >4,000-character helper result is committed and before synthesis. Before the fix, successor recovery completed synthesis but appended the same `finding_ready` record twice. The cause was a fresh random ledger request key per note. The candidate now keys helper and DAG findings by ticket generation and full event digest; a replay emits no duplicate finding or `work_changed` event. After the fix, the successor reused the durable helper response, synthesized the late marker, stored one finding event and made one post-restart worker call for synthesis. A keyed-DAG late claim beyond the preview also reached synthesis and paged from its durable handle. The 184-test focused set passed on Python 3.13.14; three directly affected tests passed on Python 3.11.3. REX-03/06/08 remain partial pending broader boundaries and installed UI/real-agent evidence. Scratch-only, no provider call or live-library write.

## Latest candidate evidence: UI, tool availability and spend control

- JRN-49 / EVI-77: fresh-installed candidate wheel, scratch UI journeys, visible plugin absence and exact asset identity. Search first display was 2,249ms on an empty synthetic corpus; representative performance remains open.
- EVI-78: candidate phase-bundle and native MCP suites passed together (26 tests; 66.58s; Python 3.13.14; scripted workers). No-session Lead includes run_workflow and ticket intake/read tools; execution controls remain withheld.
- JRN-50 / FND-26 / EVI-76: fake PDF cleanup reproduced a spend-ceiling overrun with four concurrent calls and zero network traffic. Paid PDF cleanup is blocked pending an owner-approved accounting design.
- Read-only project registry still has no project named Source Log. Identity unresolved; no registration, scan or database change.
- Campaign spend remains $0/$6. Adapters and provider configuration are protected.

## Accounting regression follow-up

EVI-79 records 185 passing deterministic tests across nine accounting/service modules with provider credentials removed. The confirmed PDF ceiling overrun remains open; this suite does not clear that finding.

## Full-suite result and access-review correction

EVI-80 preserves the complete candidate run summary and correction: 3,510 passed, 1 stale get_note/read_project access fingerprint failure, 2 skipped, 5 deselected. Only source hashes/line references were refreshed after verifying access policy unchanged. Four focused tests and the 228-tool audit pass; full suite not rerun after correction, hosted CI remains open.
## Native ticket path correction and Geo dependency investigation — JRN-53 / FND-28–29 / EVI-81

The earlier graph-dependant refusal came from the legacy DELEG-06 script and does not block native WorkService. Native execution uses the native package validator, pins a committed base, sets patch_v1, and is currently gated by missing role readiness in the installed scratch UI. The detached worktree does not overlay dirty project files; context equivalence remains open. Geo's flat MCP dependant tool is incoming-only and excludes tests. The saved graph is stale and earlier scratch graph metadata is incomplete. Source-span evidence is not described as a graph witness.

## Latest full-suite correction

The latest full candidate run was 3,510 passed, one stale access-declaration failure, 2 skipped and 5 deselected. The declaration-only correction passed four focused tests and the auditor, but the full suite was not rerun.## Dirty-source worker context repair — JRN-54 / FND-29 / EVI-82



Candidate WorkService now retains admitted dirty source text when its original hash differs from the committed worker file hash. Focused context/provenance and WorkService/MCP regressions passed. This was a Tier-0 reviewer fix, not an in-app Librarian ticket. Native ticket execution remains blocked by missing existing role prerequisites; REX-04/11 remain partial.

## REX-02 rebuild and concurrency confirmation — JRN-55 / EVI-83

Thirteen focused scratch-vault tests passed on Python 3.11.3. The added cases cover SQLite materialization with an uncertain reservation, no worker dispatch or JSONL rewrite, and rebuilding after rewind reconciliation without restoring withdrawn approval or releasing reserved spend. The set also covers distinct-key concurrent commits in addition to the existing same-key race. This supplements, rather than replaces, the earlier 159-test Python 3.13.14 ledger gate. REX-02 remains a scoped deterministic PASS; REX-03 crash/patch/check boundaries and installed-release acceptance remain separate open gates.

## Native work process-restart confirmation — JRN-56 / EVI-84

The two Windows child-Core interruption tests passed on Python 3.11.3. After a crash during an uncertain provider attempt, the successor blocked the ticket, retained its reservation and did not redispatch. After a crash immediately following a durable helper finding, the successor reused the result and completed synthesis without a second helper call. This is scripted-provider scratch evidence; REX-03 remains partial because patch/check/landing crash boundaries and two-Core isolation are not covered by these cases.

## Controller recovery at patch, check and landing boundaries — JRN-57 / EVI-85

The full native development-controller test module passed 30 tests on Python 3.11.3. Four new WorkService recovery cases injected exceptions after patch application, after the declared suite check, after candidate commit but before the controller receipt, and after target fast-forward. Resumption reused the durable worker reply; post-fast-forward landing was idempotent and did not add another commit. These are in-process fault injections, not hard process crashes. REX-03 remains partial pending child-process kills at those boundaries and two-Core isolation.

## Child-Core hard-crash recovery at patch/check/landing boundaries — JRN-58 / EVI-86

EVI-86 supersedes EVI-85's open item about hard process termination at these four boundaries. The full development-controller module passed 34 tests; the four child-process cases were also rerun after adding result, receipt, check, reservation and duplicate-call assertions. Each child used os._exit at patch application, after the suite check, after candidate commit but before receipt, or after target fast-forward. A successor WorkService completed from durable state, reused the settled Clerk reply, performed one independent Oracle review, retained no reservation, and produced an accepted controller receipt. Candidate-only runs left the target branch unchanged; landed recovery did not add a second commit. REX-03 remains partial pending the remaining concurrency and broader Core/runtime matrix.

## Active cancellation, revocation and Core ownership — JRN-59 / EVI-87

Three Python 3.11.3 scratch tests passed. Active cancellation left a possibly delivered provider attempt uncertain and retained its reservation. Revoking a ticket commission during the helper call allowed that result to settle, then blocked the next Oracle dispatch with `COMMISSION_REVOKED`. A coordinated App returned the same WorkService instance and refused a second Core owner for its library. The first harness run had two fixture errors, corrected and preserved in EVI-87. This is not installed UI/Lead acceptance or full App Core takeover evidence; REX-03 remains partial.

## Fresh installed candidate UI — JRN-60 / EVI-88

The current candidate wheel was installed into a clean Python 3.11.3 environment. All 258 package files matched across source, wheel and installed package; the served JavaScript and CSS matched installed assets. Settings/Search, synthetic staging acceptance through reload and search, and the board’s persistence/cancellation/readiness-refusal/disconnect/retry/390px checks passed once on a scratch vault. No provider credentials or optional `anyio` were present. The first-display search took 2.247 seconds on the empty scratch corpus; this is not representative performance evidence. Long and short in-app agent execution remains blocked/unverified; this installed UI run is not a V3 stability claim.

## Hosted CI finding — JRN-61 / EVI-89

The hosted run `47397035904` tested committed `916ec08`: six of seven jobs passed; Core Python 3.13.17 failed the stale-lease wrong-token POST with WinError 10053 before HTTP 403. The preserved dirty candidate already drains bounded unauthorized request bodies, a change present before this review turn. Thirty local Python 3.11.3 repetitions passed. At EVI-89 capture, Python 3.13.17 was unavailable, so the exact-version cause remained open. EVI-90 later supersedes that local-version limitation with an exact Python 3.13.17 candidate run. The hosted workflow itself remains failed and was not rerun or pushed.

## Latest exact-version Core run — JRN-62 / EVI-90

On official Windows CPython 3.13.17 with the hash-locked CI requirements and editable candidate, all nine reopen tests passed in 7.134 seconds, the previously failing test passed 30/30 repeats, and the full default Core pytest selection passed **3,528 tests**, skipped two and deselected five, with five deprecation warnings in 1,304.95 seconds. The historical hosted run on committed `916ec08` remains failed; it was not pushed or rerun. This is local exact-version candidate evidence, not hosted CI acceptance. REX-01 records it; REX-12 remains focused on clean installed/ToolSet isolation.

### Latest installed UI and performance increment — JRN-63/64 / FND-30–33 / EVI-91

The current FND-31 wheel matches all 258 source package files and served UI assets. The localized UI fix now loads the custom pipeline catalogue only when the paperclip menu opens. On a scratch installed build, actionable UI appeared in 1.273s with no startup catalogue request; delayed loading, visible HTTP-503 error and Retry worked. The Board persisted draft cancellation across reload, safely blocked missing-role preparation with zero calls, distinguished an offline list from an empty board, and fit 390px. The 26-test phase-bundle/MCP regression passed on fake workers.

Five post-fix restarts per 403/806-note synthetic scale measured first Staging p95 4.308/8.919s, cold Search 7.374/15.060s and warm Search 1.713/3.316s. Startup meets the proposed synthetic screen; Staging misses at both sizes and 2× Search misses. Real 13,774-card performance, recall and in-app agent journeys remain open. An earlier background-load prototype worsened Staging and was replaced; both outcomes are recorded.

The current no-session Lead offer has 54 tools against a 56 cap and includes `run_workflow` plus work contract/intake/read tools. Registered `work_*` tools remain distinct from the subset offered to Lead; execution controls remain person-facing. Current route readiness has no qualification evidence for Lead/Clerk and no Oracle/Repair assignment, so an actual native implementation task remains correctly blocked before model dispatch. No adapter/provider change, route change, paid call, live-library write, merge or deployment occurred. See `EVI-91/review-increment.md` and `EVI-91/performance-report.md` in the external evidence archive.

## EVI-92 — installed Settings and identity follow-up

JRN-65 passed once on the exact FND-31 wheel: Settings roles/services settled, Search stayed usable, and absent Geo-Grapher was clearly reported. Both public --help commands exited 0, but their wrappers came from a prior venv with PYTHONPATH selecting the exact wheel. The Settings footer still says commit no-git; app-visible source revision identity is open (FND-01/REX-12). Harness selector/timeout failures are preserved and were not product failures. No new product change was made in EVI-92. Details and raw evidence are in the external EVI-92 archive.

## EVI-93 — source continuity deterministic checks

Six existing ingestion and source-promotion test modules passed 103 tests on Python 3.13.14 with scratch fixtures and scripted providers. This adds evidence for conversion, staging, acceptance, indexing/quoting, interrupted promotion, moved sources and duplicate destination refusal. A full installed UI/MCP path through Geo publication and retrieval remains untested; REX-15 remains partial. Raw output is in the external EVI-93 archive.

## EVI-94 — Geo service boundary checks

Twenty-five deterministic tests passed on Python 3.13.14 using scratch libraries and fake Geo processes. They cover disabled and old-wheel states, failed startup, interruption/restart, token/loopback restrictions and MCP handoff. The current Geo-Grapher and Studio releases were not launched; installed healthy/failed-mode UI compatibility remains open. REX-18 remains partial. Raw output is in the external EVI-94 archive.


## Latest plugin UI status evidence

EVI-97 records a wheel-matched installed UI matrix for unavailable, incompatible and interrupted Geo-Grapher modes (five repetitions each), including FND-34/FND-35 candidate fixes. Raw evidence and versioned requirement snapshots remain in `G:\Librarian-work\2026-12-05-system-review\EVI-95` through `EVI-97`. Healthy Geo/Studio compatibility and standalone ToolSet/source isolation remain open.

## EVI-98 — healthy Geo-Grapher UI/MCP path

JRN-68 demonstrates one healthy scratch integration on the installed Librarian candidate: Geo service running, 12 Core MCP tools connected, an exact UI permission request and **Allow once** for read-only `list_graphs`, a useful result, and the matching graph displayed in the Geo workspace. Search remained usable and served Librarian assets matched the installed package. The Geo wheel is an untagged local candidate and Studio remains untested. REX-18/12 remain partial. Raw evidence: `G:\Librarian-work\2026-12-05-system-review\EVI-98\review-increment.md`.

## FND-36 — evidence archive provenance

A corrected whole-manifest check found four mismatching hashes in the older REX-06 preservation bundle. Nine mismatching root-register entries are rolling documents updated during review and now have EVI-98 immutable snapshots. All 16 original EVI-98 artifact rows validate; the 177-artifact EVI-97 scoped check remains recorded as passing. Cause and recovery of the four REX-06 originals remain unresolved. See `EVI-98/manifest-integrity-audit.json` and FND-36.

## EVI-99 — Geo reconnect and permission boundary

JRN-69: two scratch installed UI recovery cycles passed; a third list_graphs call was held pending, correlated across broker, named SSE, Chat and Checkpoints, then denied for cleanup. The cleanup closeout confirms the broker drained, both recorded Core PIDs and the owned Geo listener are absent, and no owned request/process blocker remains. This is two completed cycles plus one pending-permission outcome, not five successes or V3 acceptance. Raw evidence and cleanup verification: G:/Librarian-work/2026-12-05-system-review/EVI-99/review-increment.md and cleanup-verification-2026-12-06.json. REX-18 remains partial.

## Latest installed Work Board journey — JRN-71 / EVI-100

Five independent fresh-scratch browser runs passed on the same final installed wheel. Each checked cancellation persistence, safe missing-role refusal with zero calls, visible work-list failure and Retry, and 390px layout; scratch Cores closed after every run. One wrapper setup error after R2 is preserved and is not a product failure. This is scenario-specific evidence only; it does not demonstrate a conversational Lead task, native ticket execution or full-app stability. See [versioned scenario card](JRN-71.md), EVI-100 and EVI-102.

## REX-16 deterministic trust and license check — JRN-72 / EVI-101

The final candidate source passed 90 focused tests across source trust, third-party acceptance, staging safety, reply review/recheck and model-card provenance. The new synthetic cases show license labels do not change source authorship, instruction-risk detection, or the existing person-review boundary. This is a bounded deterministic PASS; legal interpretation and UI review remain outside this evidence. See [scenario card](JRN-72.md) and external EVI-101 artifacts.

## REX-03 process recovery increment — EVI-105 / EVI-106

On the selected source checkout, two separate-process App Core restart tests passed on Python 3.11.3: uncertain reserved delivery was blocked without redispatch, and a durable helper result beyond the preview was reused before synthesis. Four additional hard child-WorkService crash cases passed at patch application, after the declared suite check, before the controller receipt, and after landing. Successor recovery retained one settled Clerk and Oracle attempt, zero reservation, one readable completion receipt, correct toy-repository state and no duplicate call. All used scripted workers and disposable fixtures. REX-03 remains PARTIAL: concurrent independent App Core ownership and the complete in-app Lead task path remain separate gaps. See the [EVI-105 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-105/process-recovery-summary.md), [EVI-106 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-106/recovery-boundaries.md), and [EVI-107 disposition update](file:///G:/Librarian-work/2026-12-05-system-review/EVI-107/disposition-update.md). Each evidence manifest validates; no live library or paid call was used.

## Plugin checks contribute to the stable UI gate

Plugin UI compatibility is an explicit part of stable-UI acceptance. The UI must report plugin state truthfully, expose the supported recovery action, and leave native Librarian features usable when an optional plugin is absent or unhealthy. These checks contribute to UI acceptance; they do not substitute for in-app short- and long-horizon agent tasks.

| Plugin state | Current evidence | Remaining gate |
| --- | --- | --- |
| Absent/disabled | One installed UI absent-state journey (JRN-65/EVI-92) plus deterministic disabled-service checks (EVI-94). | Repeat against the immutable final candidate and retain visible fallback evidence. |
| Unavailable | Five installed UI runs (EVI-97). | Repeat after final integration; preserve startup/reconnect and native-feature checks. |
| Incompatible | Five installed UI runs (EVI-97), plus deterministic pinned-version rejection (EVI-94). | Establish the supported Core/plugin version contract and repeat on release artifacts. |
| Interrupted | Five installed UI runs (EVI-97); visible state timing was within the 5-second screen. | Repeat after final integration, including recovery/reconnect. |
| Healthy Geo Grapher | One installed UI/MCP pass (EVI-98), then two successful recovery cycles and a separate pending permission request denied for cleanup (EVI-99). | Repeat healthy start/call/reconnect on the final immutable candidate; do not count EVI-99 as five successes. |
| Digital Studio | No live compatibility matrix yet. | Test healthy, absent, unavailable, incompatible and interrupted states on an identified Studio artifact. |

REX-18 remains PARTIAL: Geo is an untagged candidate without an agreed release contract, repeated final-candidate healthy operation remains open, and Studio has no release/protocol contract or tested matrix. Plugin checks are scenario-specific UI evidence, not proof that the Librarian Lead can complete work.

## Latest deterministic REX-03 closeout — JRN-73 / EVI-108 / EVI-109

The same-library process race now passes: a competing Core was refused; after the exact owner process died, the stale lease was identified and an explicit successor takeover acquired and released a distinct lease. Combined with EVI-105 App Core ticket restarts, EVI-106 patch/check/receipt/landing recovery and the earlier retry/isolation matrix, **REX-03 is PASS for the named deterministic scenarios**. This supersedes earlier in-progress REX-03 summaries without removing them. See [JRN-73](JRN-73.md), [EVI-108 details](file:///G:/Librarian-work/2026-12-05-system-review/EVI-108/process-lease-takeover-summary.md), and [EVI-109 disposition](file:///G:/Librarian-work/2026-12-05-system-review/EVI-109/closeout.md). The overall campaign remains IN_PROGRESS.

## Stable UI plugin matrix — JRN-74

Plugin compatibility is a contributor to the stable UI gate: Geo and Studio must be assessed in healthy, absent, unavailable, incompatible and interrupted states, with visible status/recovery and native Librarian usability during optional-plugin failures. The current evidence and remaining gaps are in [JRN-74](JRN-74.md). Geo degraded-state repeats exist; Geo healthy release-artifact repetition and the full Studio matrix remain open. EVI-112 passes 20 selected Studio Track tests but confirms the Studio video MCP suite cannot import against this candidate because media_client is absent; the Studio test body and UI compatibility matrix remain open. None of these checks substitutes for the outstanding native in-app short- and long-horizon task families.

## EVI-111 — staging summary scan attribution / FND-40

A read-only direct REGISTRY diagnostic on the synthetic EVI-91 2x fixture traced three distinct folder-summary callers: Staging filtering, counts, and provenance decision_snapshot. The first per-process cache population took 24.695s in one run and 9.406s in a fresh process whose OS file cache was uncontrolled; a same-process warm call took 0.294s. The provenance scan remains in place because it classifies folder decisions for returned paths. Focused paging and cache-freshness tests passed 4/4. This is not p95, cold-disk, representative-volume or search-recall acceptance. REX-14 remains partial. See FND-40 and the external EVI-111 archive. No product code changed.

## EVI-113 — installed CLI and import-path isolation

The exact final-candidate wheel ran from its isolated Python 3.11.3 venv with PYTHONPATH unset and no checkout, DEV_TOOLS or ToolSet path on sys.path. Public help, scratch init, doctor, and workflow listing returned exit 0; 24 standard workflows were listed, required doctor checks passed, and optional embedding/Docker-daemon gaps were visible. The runtime reported its site-packages location but no immutable source revision. This advances REX-12 but does not complete physical ToolSet isolation, other supported Python versions, upgrade/rollback, app-visible build identity, plugin compatibility, or in-app agent task acceptance. Full logs and scratch records are in the external [EVI-113 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-113-installed-cli/review-increment.md).

## EVI-114 — inspectable revision-bound context package

On the selected source candidate, six current-context tests passed. A separate no-Core scratch run assembled and reopened a persisted package containing a modified tracked file and an untracked file through read_project. Both sources retained selection reasons, committed HEAD, dirty flags, original/delivered hashes, locator and length; artifact readback matched the returned manifest hash. REX-04 advances for deterministic packaging but remains partial pending the installed native-ticket path and agent use. The full metadata-only report is in the external [EVI-114 archive](file:///G:/Librarian-work/2026-12-05-system-review/EVI-114-context-package/review-increment.md).


## EVI-115 — REX-05 local tokenizer availability and request bounds

On review HEAD `d76fcc16`, the focused Python 3.11.3 request-fit, result-limit and UTF-8 admission selection passed 15 tests. The initial attempt was stopped before collection by the import guard because another checkout resolved first; the corrected `PYTHONPATH=src` run and original failure are both preserved. Tokenizer packages are installed, but no model vocabulary was present in the configured/common local caches, so no model-specific token count was available and none was downloaded. No provider call was made. REX-05 remains PARTIAL: model-token, delivered-token and billing evidence still requires a verified enabled call-accounting path. Full details and hashes: `G:\Librarian-work\2026-12-05-system-review\EVI-115-rex05-budget-lookup\review-increment.md`.


## EVI-116 — REX-15 source lifecycle regression slice

On the selected candidate, 11 deterministic source/conversion/ingest/Core acceptance/index/identity/metadata/staging/graph-evidence/Geo MCP test modules passed (142 tests, Python 3.11.3). Fixtures and helper/Geo endpoints were scratch or scripted. This does not prove one UI/MCP source lifecycle or actual graph publication; REX-15 remains PARTIAL. See the external [EVI-116 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-116-rex15-source-lifecycle/review-increment.md) and manifest.

## EVI-117 — installed UI/MCP permission-denial journey

[JRN-75](JRN-75.md) records the installed-wheel scratch path for an MCP `ingest` permission request, a visible UI denial, and the resulting empty Staging/Search state. The active request and the broker's `PERMISSION_DENIED` response agree; no source was staged or accepted. The earlier unanswered request correctly expired after 150 seconds. The screenshot named `permission-pending-ui.png` is post-expiry; the active request is shown in the separately named `permission-request-active-ui.png`.

REX-15 remains PARTIAL: this is a permission and safe-denial check, not a successful ingestion, review, acceptance, or Geo publication journey. The installed app process and scratch Core were stopped and verified absent. See the external [EVI-117 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-117-source-ui-mcp/review-increment.md) and manifest. No paid call was made.

## EVI-118 — REX-17 legacy library state refresh

[JRN-76](JRN-76.md) records the read-only repeat of EVI-71. The model-corpus and V1 catalogue hashes match exactly; 48 legacy model stubs and five non-model wikilink errors remain, while the catalogue passes SQLite physical integrity and is stale/incomplete relative to current Markdown.

The current root has no configured V2 content root. A moved `.librarian` tree is present but not established as active; the intended Source Log and runtime search/qualification impact remain unresolved. REX-17 is PARTIAL. FND-36 and the four older preservation mismatches remain unresolved. No live data, sidecar, source, adapter, provider configuration or historical evidence was changed.

See the external [EVI-118 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/review-increment.md), [aggregate census](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/current-state-summary.json), [REX-17 disposition delta](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/rex17-disposition-addendum.json) and [manifest](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/manifest.json).

## EVI-119 — candidate source identity and regression boundary

[JRN-77](JRN-77.md) ties the current selected checkout to the EVI-100 reproducible wheel: application source files are identical to wheel commit 37c968, and the three reported UI working-tree flags have blob hashes equal to HEAD and index. The full Core suite passed 3,529 tests at d8e. Two later test-only files have a focused 90-test pass at b2a; the full suite was not rerun after those additions. This distinction is recorded; no current full-tree suite claim is made.

The branch matrix and integration decisions remain linked above. Candidate source is reproducibly identified but not accepted, merged or deployed. Native conversational short/long task gates remain open. See the external [EVI-119 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-119-candidate-source-identity/review-increment.md), [source identity record](file:///G:/Librarian-work/2026-12-05-system-review/EVI-119-candidate-source-identity/source-identity.json) and [manifest](file:///G:/Librarian-work/2026-12-05-system-review/EVI-119-candidate-source-identity/manifest.json).

## EVI-120 — workflow bundle reachability and EVI-99 cleanup closeout

JRN-78 records a focused source regression pass: 35 tests passed across phase gates, no-session reads/workflow/ticket draft reachability and library status tools. The current no-session contributor offer is 54 of the 56-tool cap; run_workflow and the four work-intake tools are present, while approval/execution controls are absent. The earlier workflow omission was observed on the older ae61281 build. These tests establish reachability, not model-level usefulness or the effect of phase progression. The paired task-family comparison remains open. EVI-99 cleanup is verified without changing its two-success-plus-pending-permission classification. Raw evidence: [EVI-120](file:///G:/Librarian-work/2026-12-05-system-review/EVI-120-workflow-bundle-regression/review-increment.md).

## EVI-121 — Source Log identity and active index integrity

JRN-79 confirms the active V2 derived index returned one successful full integrity_check result in WAL mode. No main DB or WAL size/mtime change was observed; SQLite did change the -shm WAL-index sidecar, recorded as an unplanned transient filesystem write and not restored. The current registry names four project roots but none is Source Log. Resource Library is connected to D:\Resource-Library read-only, and the active content-roots file attaches that library and its PDF subtree; identity is still not owner-confirmed. This passes physical SQLite integrity only; it does not validate source attribution, freshness or completeness. No reconnection, rebuild or further live DB read was performed. EVI-118's V1 stale-catalogue finding remains separate. FND-36 and the four prior preservation mismatches remain unresolved. See the [EVI-121 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-121-source-root-and-index-integrity/review-increment.md).

## EVI-122 — code/project tool reachability

The built-in registry contains 228 tools. The no-session contributor offer exposes 54 of the 56-tool cap, including project_map, project_scan and read_project. Project-oriented add_project and start_pursuit phases advertise those same tools; suggest/map offers read_project. Dynamic MCP tools were not attached in this source survey. This checks registration and offer only, not callability, result quality or agent completion. The earlier workflow omission was task-specific to the older build; EVI-120 covers the corrected current run_workflow surface. Phase-progression efficacy remains untested. See [JRN-80](JRN-80.md) and the external [EVI-122 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-122-tool-reachability/review-increment.md).

## EVI-123 — FND-40 current-source follow-up

The current candidate has no source or test-file changes in the staging summaries, staging_list, folder-decision/access provenance, or paging/freshness paths since the EVI-111 measurement. The 24.695s first summary population remains applicable to the same code, but it is not an installed UI p95 result. Scratch freshness/paging tests remain bounded to four cases. No fix was made because a durable/incremental summary path needs an explicit edit/delete/restart/rebuild freshness contract. FND-40 and REX-14 remain open. See [JRN-81](JRN-81.md) and the external [EVI-123 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-123-staging-source-lineage/review-increment.md).

## EVI-124 — installed staging pagination and category-count regression

[JRN-82](JRN-82.md) records one functional pass on the 3,334-card scratch fixture. FND-41 (invalid folder count kind) and FND-42 (unbounded folder DOM) have candidate fixes in commit `21c46b74a716bae0917871638cc5ae2ae734f82d`. First-card time was 4.984 seconds and all 3,334 records still arrive in the API response; this is not p95 or cold-scale acceptance. FND-40 remains open. See [FND-41](FND-41.md), [FND-42](FND-42.md) and external [EVI-124](file:///G:/Librarian-work/2026-12-05-system-review/EVI-124-installed-staging-ui-2x/review-increment.md).

## EVI-125 — current branch and preservation refresh

The supplied BCR-01–16 inventory is incorporated. Current 24 primary and 21 supplementary OIDs match the seed; 14 registered worktrees match the prior snapshot exactly. Two ephemeral Codex capture refs rolled; the refreshed 93-ref bundle and separate review candidate are recorded in [branch consolidation refresh](branch-consolidation-refresh.md). Full capability dispositions and exact AM-01/02/03 decisions remain linked above. EVI-99 cleanup is resolved as two completed cycles plus a third pending-permission outcome; FND-36 and four historical hash mismatches remain open. See external [EVI-125](file:///G:/Librarian-work/2026-12-05-system-review/EVI-125-branch-consolidation-refresh/review-increment.md).

## EVI-126 — native work lifecycle deterministic slice

[JRN-83](JRN-83.md) records 87 passing work-service/MCP/runtime-boundary tests and 108 passing phase-bundle/reachability tests at `20db183` on the isolated review candidate. The no-session contributor surface offered the four intake/read work tools and `run_workflow`; preparation and execution remained separately commission-gated. This is deterministic source/MCP evidence with fake workers, not installed UI or conversational ticket completion. REX-03/09/11 remain partial. See the [EVI-126 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-126-native-work-deterministic/review-increment.md).

The same 87-test slice exercised targeted REX-02 ticket-ledger cases: incomplete/malformed tails, prefix preservation, rebuild without dispatch, Git rewind/tamper handling, authority withdrawal and concurrent commits. These subcases passed; overall REX-02 remains partial pending complete divergence and state-comparison coverage.

EVI-126 also carries a refreshed Git bundle at current review head `257b1e8`; the bundle was verified and reconstructed to the same commit/tree. The tested runtime source remains `20db183`; post-test commits changed review documents only. See the EVI-126 `candidate-checkpoint.json` and bundle.

The latest review-only branch head and its reconstructed bundle are pinned in the external EVI-126 [candidate checkpoint](file:///G:/Librarian-work/2026-12-05-system-review/EVI-126-native-work-deterministic/candidate-checkpoint.json); runtime tests remain tied to `20db183` and no runtime files changed afterward.

## EVI-126 Work board state refresh / FND-43

[JRN-84](JRN-84.md) records one installed scratch journey before and after the Work detail notice/refresh fix in [FND-43](FND-43.md). Core emitted a matching `work_changed` event while the old UI detail stayed stale and silent; the candidate now shows the notice and enables a detail refresh. One fixed-build retest passed. Native conversational completion, ticket execution and repeated UI acceptance remain open. See the EVI-126 report and candidate checkpoint.

## EVI-127 — native work route readiness and current process snapshot

[JRN-85](JRN-85.md) records the source path from Core to WorkService, role qualification requirements, ticket/commission reservation and uncertain-delivery handling. The EVI-126 deterministic suite uses fake route callbacks, so it does not prove the installed Core-to-route/accounting bridge. At the 2026-12-06 14:22 UTC snapshot, no identifiable Librarian Core listener was running; generic Python processes could not be attributed to Librarian, and no current runtime profile/route state was available. REX-09 and REX-10 remain PARTIAL; actual paid execution is BLOCKED. The $0 paid-call total and the R6 boundary are unchanged. REX-11 remains untested as an in-app acceptance scenario. See [EVI-127](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/review-increment.md).

## EVI-127 installed-wheel smoke — JRN-86

[JRN-86](JRN-86.md) records a fresh-venv smoke of the pinned installed wheel with the source checkout, DEV_TOOLS, PYTHONPATH and PYTHONHOME absent from import paths. Packaged CLI, scratch vault, Host startup, UI assets, authenticated API and MCP stdio passed; 190 tools were listed and vault_status reached the same scratch Core. The Host stopped cleanly and no scratch process remained. This passes the named installed-wheel scenario; REX-12 remains PARTIAL because no OS filesystem boundary or full-feature matrix was exercised. It does not cover browser interaction or agent task completion. See the [EVI-127 addendum](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/installed-wheel-smoke-addendum.md).

The served-asset check also passed after accounting for the Host’s documented token substitution in index.html: app.js and app.css matched the installed package byte-for-byte, and the transformed index matched the expected served bytes. The original false-failing probe is preserved; it was not a product defect.

The fresh installed venv also confirmed ToolSet and toolset were not importable, in addition to the source and DEV_TOOLS paths being absent from sys.path. Filesystem access was not OS-sandboxed; see the external [ToolSet probe](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/toolset-import-probe.json).

## Reproducible review candidate — 2026-12-06

The selected development line is preserved as a review-only candidate branch, not merged or deployed. Its final commit, tree, bundle SHA-256 and clean reconstruction are recorded in the external [current candidate checkpoint](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/candidate-checkpoint-current.json); the corresponding [Git bundle](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/review-candidate-current.bundle) is verified and reconstructable. The two pre-existing app.css/index.html worktree status marks remain byte-identical to index and HEAD and are not staged or included in the candidate bundle. Full branch capability dispositions and the exact AM-01/02/03 integration decisions remain linked at the top of this index.

This is a reproducible QA candidate, not a V3 release claim. Hosted CI on 916ec08 remains historically failed and has not been rerun; exact-version local full-suite and current installed-wheel evidence are separately identified above.

## EVI-128 — clean-environment full candidate regression

[JRN-87](JRN-87.md) records the complete default test suite on candidate source HEAD `6bab5fd697d7e00670b4637e274f619c0e0f3ccb` / tree `1837f10b41bff43221c9865013c6c1c9be3460ae`: 3,534 passed, 3 skipped, 5 deselected, zero failures/errors, in 1,324.78 seconds. The fresh Python 3.11.3 venv used hash-locked development requirements, `pip check` passed, and import identity resolved to this candidate. The 5 deselected `slow` scale/traffic tests and 3 skips are listed in JRN-87. This is a local source regression, not hosted CI, installed-browser acceptance, plugin compatibility, or in-app agent completion. Full logs, JUnit, artifact hashes and the corrected replay script are in external [EVI-128](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/review-increment.md). Stable UI, in-app short/long tasks, native ticket execution, hosted Python 3.13 CI and plugin compatibility remain open.

## EVI-128 — review-document checkpoint

The full-suite result above is tied to runtime source `6bab5fd`; subsequent commits on the selected review branch change only review documentation. The latest review HEAD/tree, Git bundle hash and clean reconstruction are recorded in the external [EVI-128 candidate checkpoint](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/candidate-checkpoint-EVI128-final.json). The earlier EVI-127 checkpoint remains the immutable source-test baseline.

## EVI-128 — FND-44 Workbench archive-mode repair

[JRN-88](JRN-88.md) and [FND-44](FND-44.md) record a reproduced read-only-mode leak from pinned source archives and the candidate repair in `aac9a3a`. The focused Workbench/remediation slice passed 45/45 on Python 3.11.3 and 45/45 on Python 3.13.14. The full-suite results above predate this repair; no post-fix full-suite or installed-wheel claim is made. The current candidate HEAD/tree and verified bundle/reconstruction are recorded in the external [EVI-128 FND-44 checkpoint](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/candidate-checkpoint-EVI128-fnd44.json).

## EVI-128 closeout — FND-44 post-fix source regression

[JRN-89](JRN-89.md) records the complete default post-FND-44 Python 3.13.14 source suite on runtime HEAD `26ce6380e42b0b08eaebf2836d0344fb641d3604` / tree `438ce95c55a4574e537e70d1fbdaa4ba2f55ff94`: 3,536 passed, 3 skipped, 5 deselected, zero failures/errors, exit 0, in 1,268.50 seconds. JUnit records 3,539 selected cases and three skips. The five `slow` tests remain explicitly excluded; the skips remain visible. This supersedes earlier statements that the full post-fix suite had not run. The installed-wheel retest remains open, so FND-44 is still a candidate fix rather than an accepted release result. The subsequent candidate commit changes review documents only; runtime source identity remains the tested HEAD above. Raw results and the latest immutable checkpoint are linked in the external EVI-128 closeout addendum.

The branch capability matrix and integration decisions for the supplied BCR inventory remain linked in the branch-consolidation section above. The 24-branch dispositions, exact AM-01/02/03 decision requests, EVI-99 two-success-plus-pending-permission classification, and unresolved FND-36/four historical hash mismatches are unchanged.
