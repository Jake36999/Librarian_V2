# Librarian V3 application-system review: acceptance summary

**Status:** In progress; this is not a V3 readiness verdict.

## Candidate and preservation

The current review line is `codex/work-tickets-2026-12-03` at `916ec08be417e7dd40528ce9cbaa856a77b3d216`, plus preserved dirty worktree changes and uncommitted, evidence-backed review fixes. No branch merge, push or deployment occurred. Seven pre-existing UI files were preserved; four remain byte-identical and three contain additive changes or regenerated UI assets. The preservation snapshot and complete patch/status files are in the external evidence archive.

No source notes, pending cards, project registry, content-roots configuration, main index database or WAL were intentionally written. EVI-121's mode=ro/query-only SQLite integrity inspection changed only the active index.sqlite-shm sidecar size/timestamp; this unplanned transient filesystem write is documented and was not restored. Existing adapter files, provider configuration, model routes and campaign spending limits were not changed. Paid calls: 0; spend: $0 of the $6 cap.

## Verified evidence to date

### EVI-100 — isolated candidate build, regression and installed UI

The selected EVI-95 source snapshot was checked out and built in an isolated clone at the immutable source checkpoint. The full default Core run on Python 3.11.3 at source commit d8e2c8333eeee1c9b4708e00c2bbd5725af8c389 passed 3,529 tests, skipped three and deselected five in 1,357.09 seconds. The CI-workflow test module passed 20 tests and skipped one. A clean wheel installation matched all 258 package files across source, wheel and site-packages; the installed no-MCP UI smoke passed its scripted Settings, search, staging/review, chat cancellation, settings/MCP and narrow-layout journeys. EVI-100 identifies the final post-commit wheel and served asset hashes and preserves all harness/build failures. This is deterministic installed-product evidence, not in-app model-task acceptance or a V3 stability claim.

FND-37 fixes Windows newline normalization when copying CSS/HTML into the package. FND-38 repairs the smoke fixture ordering and asserts visible cancellation state before pressing Stop. FND-39 removes the smoke fixture's assumption that D:\Techno is absent; this host has that folder, so the UI correctly did not show Add anyway. A CI reproducibility step sets wheel timestamps from the source commit. The first smoke timeout from the state-fixture race, the existing-folder result, and the initial CI test setup error are retained. No assertion was weakened.

- Earlier Python 3.13.14 full-suite evidence: 3,510 passed, one stale access-declaration failure, 2 skipped and 5 deselected. Four focused access tests and the 228-tool auditor passed after source fingerprints were refreshed; that full suite was not rerun. The later exact Python 3.13.17 candidate full run is recorded under EVI-90.
- EVI-90 ran on official Windows Python 3.13.17 with the hash-locked CI dependencies: all nine reopen tests passed, the hosted-failure test passed 30/30 repeats, and the default Core suite passed 3,528, skipped 2 and deselected 5. Hosted workflow 47397035904 remains historically failed; it was not rerun or pushed.
- Installed no-MCP UI checks verified packaged-source and served asset hashes, Settings, Search, Work board, scripted chat intake, permission checkpoint, scratch draft persistence, reload and narrow layout. This was a scripted journey, not real-model agent acceptance.
- Native work, recovery, result-limit, context-budget and Geo lifecycle suites have bounded scratch-only passes recorded in the evidence archive. They do not establish complete task-family stability or plugin-release compatibility.
- The unchanged 30-round, six-worker sustained traffic test again exceeded its 120-second limit on a 750-note scratch vault. A separate 10-round profile passed after correcting a stale checkpoint assertion. Refresh measured about 1 second p50; queue wait reached 863 ms p95 while `index_status` work itself remained below 1 ms. The 30-round result remains failed, and representative-corpus/2x search acceptance remains open.

## Still required before any V3 readiness claim

The review remains open for representative and 2x-corpus search/staging performance, repeated short and sustained in-app agent task families, qualified native multi-file development through the actual ticket lifecycle, remaining A-requirement scenarios, plugin absent/unavailable/incompatible/interrupted compatibility, clean ToolSet-unavailable standalone operation, full architecture/migration decisions, and hosted Python 3.13.17 CI. See the repository [review index](INDEX.md) for the scope and stable evidence route, and the external archive at `G:\Librarian-work\2026-12-05-system-review\` for raw logs and detailed dispositions.

A blocked or untested scenario remains visible as such. A tool listing, scripted UI pass, direct MCP result, one demonstration or model narration does not establish V3 stability.

## Latest work-isolation check — EVI-69

A new scratch-only regression confirms two separate WorkService ledgers do not share tickets or idempotency state, and a ticket update stays within its vault. Restart result reuse, patch validation and landing refusals also passed in the same seven-test slice. This did not run two independent Core processes and does not close REX-03.
## Latest sustained-traffic result — EVI-68

The unchanged 30-round six-worker scratch scenario exceeded its 120-second deadline again. A separate profiled 10-round diagnostic passed after correcting the test’s stale checkpoint count, with `Index.refresh` taking about one second p50 and queue wait reaching 863 ms p95; `index_status` query work was under 1 ms. The 30-round throughput result remains failed. No timeout or production freshness behavior was changed. Representative corpus and 2x-scale latency/recall gates remain open under FND-12 and REX-14.

## Latest two-Core check — EVI-70

Two coordinated App Core instances owned separate WorkService ledgers for separate scratch vaults. Same-key ticket creation, listing, cross-Core reads, a one-vault update and Core shutdown were checked; 7 isolation/restart/patch/landing tests passed. OS-process crashes and patch/check/landing interruption recovery remain unverified.

## Latest legacy library census — EVI-71

Read-only inspection found 48 legacy model stubs missing four required fields and five required sections; all current link errors are separate application/document notes. The existing V1 catalogue database passes physical integrity check but is a stale derived index: it contains 22 of 111 current model cards, 21 indexed cards have mtime drift, and no stubs are indexed. There is no V2 content-root or derived index at this library path, so V2 search/qualification effects are unverified. No metadata, source or database was changed. REX-17 remains partial while the intended Source Log and active V1 consumer are unresolved.

## Latest native-work process interruption — EVI-72

A Windows child Core was terminated during a fake research-helper call after the attempt reservation was durable. Restart blocked the ticket, retained the reservation and did not send a second call. The focused 60-test work-service slice passed on Python 3.13.14. This does not test interruption after durable results or during patch, check or landing. REX-03 remains partial.

## Latest context provenance increment — EVI-73

The candidate fix passed 110 focused tests. Scratch evidence verifies note revision/hash, project revision/hash/dirty state, linked-worktree HEAD lookup, synthetic Geo snapshot retention, explicit gaps, readable context handles and changed-content reuse invalidation. REX-04 remains partial pending actual Geo packet/native WorkService range evidence; no V3 readiness claim is made.

## Historical evidence hash audit — EVI-73

The archive audit found five unrecovered historical digest mismatches in EVI-31/EVI-43; current EVI-73 artifacts validate. Do not use the five mismatched records as byte-exact evidence. FND-24 records the scope and recovery limits.

## REX-05 context-budget boundary — EVI-74

A 160-test focused scratch suite passed on Python 3.11.3. Two scripted-worker tests verified serialized-message UTF-8 byte bounds and pre-reservation refusal. No model-specific tokenizer vocabulary was found in the configured local cache; actual model tokens, delivered tokens and billing remain unknown. One deterministic late-helper-result synthesis case also passed (REX-06). Both requirements remain partial. No provider call was made. Raw evidence is in the external archive under EVI-74.

## REX-06 durable result recovery — FND-25 / EVI-75

A real child-Core scratch test now stops immediately after a >4,000-character helper result is committed and before synthesis. Before the fix, successor recovery completed synthesis but appended the same `finding_ready` record twice. The cause was a fresh random ledger request key per note. The candidate now keys helper and DAG findings by ticket generation and full event digest; a replay emits no duplicate finding or `work_changed` event. After the fix, the successor reused the durable helper response, synthesized the late marker, stored one finding event and made one post-restart worker call for synthesis. A keyed-DAG late claim beyond the preview also reached synthesis and paged from its durable handle. The 184-test focused set passed on Python 3.13.14; three directly affected tests passed on Python 3.11.3. REX-03/06/08 remain partial pending broader boundaries and installed UI/real-agent evidence. Scratch-only, no provider call or live-library write.

## Latest evidence increment

Fresh candidate wheel passed bounded scratch journeys through Settings, Search, Work board, staging acceptance/reload, cancellation/readiness refusal, disconnect/retry, narrow layout and visible absent-Geo status. Search timing is not representative. Candidate phase-bundle and native MCP tests passed 26 cases with scripted workers. run_workflow is present in no-session contributor offer; work execution controls are omitted until explicitly prepared and approved.

A fake no-network PDF probe confirmed concurrent cleanup can exceed the configured UsageLog ceiling. FND-26 remains open; no budget/accounting, adapter, route or provider change was made. No real-agent task, multi-file ticket execution or paid call occurred. Current project registry has no exact Source Log entry.

A nine-module accounting/service regression run passed 185 tests with provider credentials removed. It did not exercise or clear the confirmed concurrent PDF ceiling overrun (FND-26).

The current full local suite reported 3,510 passes plus one stale access-declaration failure, 2 skipped and 5 deselected. The access metadata was refreshed without policy changes; focused tests and auditor pass. The full suite was not rerun.
## Native ticket and dependency-evidence correction — EVI-81

The earlier graph-dependant admission refusal belonged to the older DELEG-06 helper, not native WorkService. The current native implementation uses the DELEG-11 package, pins a commit, forces patch_v1, and does not require graph dependants. The prior installed scratch board safely refused execution because roles were unavailable; no model call or ticket execution occurred. The worker tree is detached at the package commit, so dirty candidate files are not overlaid. Lead-context equivalence is unproven and remains a REX-04/11 acceptance gap.

Geo's flat find_dependants MCP surface is incoming-only and excludes tests/candidate edges. The existing librarian-v2 graph is a November snapshot at another revision and has no test entity. The earlier scratch graph has no repository revision identity. Source-span evidence remains distinct from graph evidence. No adapter, Geo source, provider configuration, route, library data or graph database changed.## Dirty-source worker context repair — EVI-82



Fixed candidate context de-duplication to compare source original_sha256 with selected worker-file base_sha256. Different or missing hashes preserve the admitted source text; exact matches may be de-duplicated. Six focused context/provenance tests and 73 WorkService/MCP tests passed on Python 3.11.3. This was a manual Tier-0 reviewer repair because native role readiness is unavailable; no Librarian ticket executed and no model call occurred. REX-04/11 remain partial.

## REX-02 rebuild and concurrency confirmation — EVI-83

Thirteen focused scratch-vault tests passed on Python 3.11.3. New coverage verifies SQLite reconstruction leaves JSONL byte-for-byte unchanged, does not start a worker, preserves an uncertain reservation, and does not restore an approval withdrawn during rewind reconciliation. A six-way distinct-key commit test supplements the existing same-key idempotency race. Earlier 159-test Python 3.13.14 coverage remains part of the scoped REX-02 PASS. This does not clear REX-03's wider crash/patch/check fault matrix or installed-release acceptance. The first added concurrency-test run failed only because its assertion assumed `events()` always included an empty `integrity` key; after aligning the assertion with the API's omission of that key on healthy ledgers, all 13 focused tests passed.

## Native work process-restart confirmation — EVI-84

Two separate-process Windows tests passed on Python 3.11.3 using scripted providers and disposable vaults. A successor Core blocked work after a crash with an uncertain reserved provider attempt and made no retry call. In a second case, a child Core crashed immediately after a durable helper finding; the successor reused that finding, completed synthesis and called the helper only once. REX-03 remains partial; patch, checks, landing and two-running-Core boundaries still need evidence. No paid call or live-library write occurred.

## Controller patch/check/landing recovery — EVI-85

The complete native development-controller module passed 30 tests on Python 3.11.3. Four new WorkService cases injected an exception after patch application, after the declared suite check, after a candidate commit before its controller receipt, and after target fast-forward. Resume reused the settled worker response; landing after the already completed fast-forward returned the same candidate without a second commit. This is controlled in-process fault injection, not evidence of a hard process crash at those points. REX-03 remains partial pending hard-crash and two-Core coverage.

## Child-Core hard-crash recovery — EVI-86

EVI-86 closes the specific hard-crash gap named in EVI-85 for patch, check, candidate receipt and landing boundaries. The full controller module passed 34 tests on Python 3.11.3; all four child-process crash cases passed again with stronger assertions. Each child terminated with os._exit at its boundary. Successor WorkService reused the settled Clerk result, completed exactly one Oracle review, left no reserved spend, persisted an accepted controller receipt and avoided duplicate provider attempts. Candidate-only target branches stayed at the base; recovered landing did not create a second commit. This remains synthetic WorkService evidence, not UI/native-Lead acceptance. REX-03 remains partial pending its remaining concurrent-Core and runtime boundaries.

## Active cancellation, revocation and Core ownership — EVI-87

Three Python 3.11.3 scratch tests passed. Cancellation during a fake provider call left the attempt uncertain and retained its reservation. Commission revocation during the helper call allowed that in-flight result to settle, then blocked the next Oracle dispatch and left the ticket blocked. The coordinated App returned one WorkService singleton and rejected a second Core owner for the same library. No provider call or live-library write occurred. The initial harness run had two fixture errors; the final corrected run passed, with both attempts preserved in the external EVI-87 record. REX-03 remains partial pending full App Core replacement/recovery and in-app Lead acceptance.

## Fresh installed candidate UI — EVI-88

The current candidate was built and installed into a clean Python 3.11.3 venv with ToolSet/`anyio` and source/DEV_TOOLS import paths absent. All 258 package files matched across source, wheel and installed site-packages; served JS/CSS hashes matched the package. On a synthetic scratch vault, Settings/Search, staging acceptance through reload and Search, and Work UI persistence, cancellation, missing-role refusal, disconnect/retry and 390px layout passed once. Search first display was 2.247 seconds on an empty corpus, so representative-scale performance remains untested. No provider calls or live-library writes occurred. Long/short in-app agent execution and five-run stability remain unproven.

## Hosted CI finding — JRN-61 / EVI-89

The hosted run `47397035904` tested committed `916ec08`: six of seven jobs passed; Core Python 3.13.17 failed the stale-lease wrong-token POST with WinError 10053 before HTTP 403. The preserved dirty candidate already drains bounded unauthorized request bodies, a change present before this review turn. Thirty local Python 3.11.3 repetitions passed. At EVI-89 capture, Python 3.13.17 was unavailable, so the exact-version cause remained open. EVI-90 later supersedes that local-version limitation with an exact Python 3.13.17 candidate run. The hosted workflow itself remains failed and was not rerun or pushed.

## Latest exact-version Core run — JRN-62 / EVI-90

On official Windows CPython 3.13.17 with the hash-locked CI requirements and editable candidate, all nine reopen tests passed in 7.134 seconds, the previously failing test passed 30/30 repeats, and the full default Core pytest selection passed **3,528 tests**, skipped two and deselected five, with five deprecation warnings in 1,304.95 seconds. The historical hosted run on committed `916ec08` remains failed; it was not pushed or rerun. This is local exact-version candidate evidence, not hosted CI acceptance. REX-01 records it; REX-12 remains focused on clean installed/ToolSet isolation.

## Latest installed UI and performance increment — EVI-91

FND-31 is a localized candidate UI sequencing fix: pipeline discovery starts when the person opens the paperclip menu, not during startup. A fresh exact-source wheel matched all 258 package files and served assets. A scratch installed journey reached actionable state in 1.273 seconds with no startup catalogue request; it verified loading, a visible 503 failure and Retry. A separate Work Board journey verified draft/cancel persistence, blocked missing-role preparation with zero usage, offline/retry rendering and 390px width. The phase-bundle and native MCP slice passed 26 tests with fake workers.

Five restarts per 403/806-note synthetic scale yielded first Staging p95 of 4.308/8.919 seconds, cold Search 7.374/15.060 seconds and warm Search 1.713/3.316 seconds. Startup met the proposed synthetic timing screen; Staging missed at both scales and 2× Search missed. Representative-volume recall/performance and 13,774-card staging remain untested. A background-load prototype's worse Staging latency was preserved and superseded.

No in-app real-model task ran. Lead/Clerk have no qualification evidence and Oracle/Repair remain unassigned; the Board correctly blocks execution before calls. The current Lead no-session bundle exposes workflow and ticket intake/read tools but not execution controls. No paid call, route change, adapter/provider change, live library write, merge or deployment. V3 remains not ready.

## EVI-92 — installed Settings and identity follow-up

JRN-65 passed once on the exact FND-31 wheel: Settings roles/services settled, Search stayed usable, and absent Geo-Grapher was clearly reported. Both public --help commands exited 0, but their wrappers came from a prior venv with PYTHONPATH selecting the exact wheel. The Settings footer still says commit no-git; app-visible source revision identity is open (FND-01/REX-12). Harness selector/timeout failures are preserved and were not product failures. No new product change was made in EVI-92. Details and raw evidence are in the external EVI-92 archive.

## EVI-93 — source continuity deterministic checks

Six existing ingestion and source-promotion test modules passed 103 tests on Python 3.13.14 with scratch fixtures and scripted providers. This adds evidence for conversion, staging, acceptance, indexing/quoting, interrupted promotion, moved sources and duplicate destination refusal. A full installed UI/MCP path through Geo publication and retrieval remains untested; REX-15 remains partial. Raw output is in the external EVI-93 archive.

## EVI-94 — Geo service boundary checks

Twenty-five deterministic tests passed on Python 3.13.14 using scratch libraries and fake Geo processes. They cover disabled and old-wheel states, failed startup, interruption/restart, token/loopback restrictions and MCP handoff. The current Geo-Grapher and Studio releases were not launched; installed healthy/failed-mode UI compatibility remains open. REX-18 remains partial. Raw output is in the external EVI-94 archive.


## EVI-97 — Geo status failure-mode matrix

The isolated candidate adds periodic status refresh after a child-service exit (FND-34) and labels `GEOGRAPHER_EXITED` as “stopped unexpectedly” (FND-35). Its Python 3.11.3 wheel matched all 258 package files against source and the installed target; served assets matched. Five runs each for unavailable, incompatible and interrupted Geo modes passed the mode-specific accessible-label check and synthetic Search check. There were zero browser errors/failed requests, and each scratch Core stopped. Interrupted status appeared 116–2,425 ms after child exit (median 1,430 ms). The target package imported first but the source checkout was still on the interpreter path, so clean standalone/ToolSet-isolation acceptance remains open. Healthy Geo, Studio, representative-scale performance and agent task cycles remain untested. REX-12/18 remain partial; no paid calls, live-library writes, adapter/provider changes, merge or deployment occurred. Raw artifacts are external at `G:\Librarian-work\2026-12-05-system-review\EVI-97`.

## EVI-98 — healthy Geo-Grapher UI/MCP path

JRN-68 demonstrates one healthy scratch integration on the installed Librarian candidate: Geo service running, 12 Core MCP tools connected, an exact UI permission request and **Allow once** for read-only `list_graphs`, a useful result, and the matching graph displayed in the Geo workspace. Search remained usable and served Librarian assets matched the installed package. The Geo wheel is an untagged local candidate and Studio remains untested. REX-18/12 remain partial. Raw evidence: `G:\Librarian-work\2026-12-05-system-review\EVI-98\review-increment.md`.

## Evidence archive integrity — FND-36

The corrected manifest audit found 13 stale references: nine rolling root-register records updated during this review and four records under the older REX-06 preservation bundle. The nine current registers were snapshotted under unique EVI-98 paths. The four REX-06 content mismatches were not caused by this increment; their origin and original bytes are unresolved. This does not invalidate the scoped EVI-97 (177 artifacts) or EVI-98 (16 original artifacts) checks, but historical claims relying on those four copies remain unverified. See `EVI-98/manifest-integrity-audit.json`.

## EVI-99 — Geo reconnect and permission boundary

JRN-69: two scratch installed UI recovery cycles passed; a third list_graphs call was held pending, correlated across broker, named SSE, Chat and Checkpoints, then denied for cleanup. The Core stopped with no active request. This is not five-cycle or V3 acceptance. Raw evidence: G:/Librarian-work/2026-12-05-system-review/EVI-99/review-increment.md. REX-18 remains partial.

## JRN-71 — installed Work Board follow-up

The final installed candidate passed one additional scripted scratch UI run for ticket-board persistence, cancellation, safe readiness refusal, disconnect/retry and 390px layout. The missing-role path made zero calls and showed no delivered result. This remains UI behavior evidence only; short and sustained in-app agent task acceptance and repeated journeys are open. The full evidence is in the EVI-100 JRN-71 addendum.
## REX-16 — bounded deterministic pass — JRN-72 / EVI-101

The focused seven-module source-trust/review suite passed 90 tests on the candidate source. Parameterized cases covered three license classifications alongside third-party acceptance, per-section authorship and planted-instruction risk. Existing person-only release, stale evidence, disagreement/rebuttal, reply recheck and staging-safety tests remained green. This closes the targeted deterministic license/authorship/risk case; it does not establish legal advice, UI review acceptance or V3 readiness.

## JRN-71 five-run Work Board result — EVI-102

The same installed wheel passed five independent fresh-scratch Work Board runs for cancellation persistence, honest zero-call readiness refusal, visible list failure/retry and 390px layout. All scratch listeners closed. This clears the repetition threshold for this named board journey only; it does not clear other UI journeys or the short/sustained in-app agent task gates. R2's wrapper archive-check error is preserved, after its browser assertions passed and Core shutdown completed.

## JRN-70 identical-runner repetition — EVI-104

The installed candidate wheel passed five fresh-scratch repetitions of the 60-checkpoint UI smoke using the exact candidate runner hash `35e86956f601a8357b4a42746e23a4ef635b91a059676eed3c80d7feea084946` and wheel hash `f1d3635f32d9044fc7750f1a6db4c755f6274e54c2cdf2fe428218dc9435b5f7`. This clears the repetition threshold for that named scripted journey only. The EVI-100 one-pass log is retained but excluded from the strict count because its archived diagnostic runner differs and its log does not identify the exact runner hash. EVI-104 retains the setup failure, blocked scratch cleanup, logs, and process/port checks. This does not establish every-feature UI stability, real-model short tasks, sustained agent work, native ticket execution, representative-scale performance, or V3 readiness.

## Plugin/UI and conversational release gates

Geo Grapher and Digital Studio compatibility checks contribute directly to the stable UI gate. Required visible states include healthy, absent/disabled, unavailable, incompatible and interrupted; the UI must show the actual state and recovery option, and native Librarian features must remain usable when an optional plugin is unhealthy. Geo has five-run installed UI evidence for unavailable, incompatible and interrupted states, one healthy UI/MCP demonstration, and a separate two-cycle reconnect result with a third pending permission request denied for cleanup. Studio has not completed the matrix. These results keep REX-18 partial until the artifacts and versions are agreed and the final-candidate gaps are retested.

Native conversational task completion remains an explicit outstanding product requirement. Plugin tests, scripted browser runs and direct MCP success do not count as short- or sustained in-app Lead task completion. The campaign still needs task-family evidence for ordinary conversation, research, development and ingestion, with sustained tasks including handoffs, durable intermediate results, checks, bounded repair and interruption recovery. No V3 readiness claim is made.

## REX-03 recovery increment — EVI-105 / EVI-106

On selected source HEAD `a7ba905a3a948888608eb793917500dd4810fcad`, the two separate-process App Core interruption cases passed; four WorkService hard-crash boundary cases also passed on a disposable toy repository. Outcomes cover uncertain reservation handling, durable helper-result reuse, patch/check/receipt/landing recovery, no duplicate calls, one completion receipt and released reservations. REX-03 remains partial because simultaneous independent App Core ownership and full in-app Lead execution remain open. The installed wheel/package identity is from product baseline `37c96814ffb4f3926eaf39d1242bd42cffa83f56`; tests ran from the selected source checkout, not from an installed-package process. The two committed test-only changes after 37c and the three line-ending-only dirty UI files are described in the [EVI-105 source-delta correction](file:///G:/Librarian-work/2026-12-05-system-review/EVI-105/source-delta-correction.md).

## Latest REX-03 and plugin-gate update

The deterministic REX-03 crash/retry/concurrency matrix is now PASS on the named source candidate (EVI-105, EVI-106, EVI-108, EVI-109). This scoped result is separate from in-app agent acceptance. Plugin state journeys contribute to the stable UI gate under [JRN-74](JRN-74.md): current Geo failure-state repetitions are bounded passes, Geo healthy operation is demonstrated once on an untagged candidate, and Studio has no complete installed matrix. REX-18 remains partial.

Native in-app Librarian short-task and sustained long-task completion is still explicitly outstanding. No direct MCP result, plugin test or scripted UI smoke closes that product gate.

## EVI-111 — Staging performance attribution

The read-only synthetic 2x diagnostic traced the first-call staging delay to population of the process-local summary cache for 25,728 folder cards. It took 24.695s in one run and 9.406s in a fresh process with uncontrolled OS file cache; the same-process warm call took 0.294s. Three callers have distinct roles: row filtering, status counts and folder-decision provenance. The focused paging and freshness tests passed 4/4, but this does not satisfy the proposed staging latency gate or establish representative-volume performance. REX-14 remains partial; no code change was made. See FND-40 and the external EVI-111 report. Plugin status journeys continue to contribute to stable UI acceptance; short and sustained in-app agent task completion remains explicitly outstanding.

## EVI-112 — Studio plugin boundary check

On Studio repository HEAD ea965e15 and the selected Librarian source, 20 Studio-owned Track tests passed on scratch libraries, with three media-dependent tests excluded. The Studio video MCP test module failed during collection because the selected Core candidate has no resource_librarian.media_client; no test body or media call ran. This candidate does not claim Studio support, so the result blocks the V3 Studio compatibility claim without identifying a regression in its declared feature set. JRN-74 records the exact boundary and remaining matrix. Plugin tests contribute to stable UI acceptance; native in-app short and sustained agent task completion remains a separate outstanding gate. No source or Studio worktree changes were made.

## EVI-113 — installed CLI and import-path isolation

The exact final candidate wheel passed public help and a scratch CLI cycle: init, doctor and list_workflows returned exit 0. The package imported from site-packages with PYTHONPATH unset and with the source checkout, DEV_TOOLS and ToolSet absent from sys.path. Doctor passed required checks and displayed optional missing capabilities; it still exposed no immutable source revision. REX-12 remains partial because physical ToolSet isolation, broader Python support, upgrade/rollback and app-visible build identity remain open. See the external EVI-113 report. This does not close plugin UI or native in-app short/long task gates.

## EVI-114 — inspectable revision-bound context package

Six context-provenance tests passed on the selected source. A scratch package was assembled from a modified tracked file and a new untracked file, with both source hashes, dirty state and committed HEAD preserved in the manifest. The handle was read back and its stored manifest hash matched. REX-04 remains partial: the package was assembled deterministically, not prepared by an in-app Lead or consumed in a native ticket. See the external EVI-114 report.


## EVI-115 — REX-05 context budget checks

The focused Python 3.11.3 request-fit, result-limit and UTF-8 admission selection passed 15 tests on the selected source baseline. A local cache check found tokenizer libraries but no model vocabulary in the configured/common cache locations. The corrected test run and the initial import-guard stop are both retained. No paid call was made. These checks do not establish model-token counts or billing; REX-05 remains PARTIAL pending a verified accounting path. Native in-app short and sustained agent work remains a separate open V3 gate. See the external EVI-115 report and manifest.


## EVI-116 — REX-15 component regression

Eleven deterministic test modules passed 142 cases on Python 3.11.3, covering conversion preservation, scripted ingestion/enrichment, Core acceptance, in-place source indexing and quotes, moved/duplicate identity, staging and a fake library-owned Geo MCP endpoint. These are separate fixtures, not one source journey; no real Geo graph publication or installed UI/MCP run occurred. REX-15 remains PARTIAL pending its scratch end-to-end provenance journey. See the external [EVI-116 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-116-rex15-source-lifecycle/review-increment.md) and manifest.

## EVI-117 — installed UI/MCP permission denial

One installed-wheel scratch run showed the active `ingest` permission request in the UI; Deny cleared it and MCP returned `PERMISSION_DENIED`. Staging remained empty and a sentinel search was uncovered. A prior unanswered request expired after 150 seconds. The active prompt was shown in Chat; this run did not test whether it should also appear in Checkpoints. The app Core was shut down and verified absent. This passes the named denial path only; no source was staged or accepted, so REX-15 remains PARTIAL. The harness corrections and all screenshots are retained in the external [EVI-117 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-117-source-ui-mcp/review-increment.md). No paid call was made. Native in-app short/long task acceptance, actual ingestion acceptance and representative-scale performance remain open.

## REX-17 current-state refresh — EVI-118

The Dec 6 read-only repeat matches EVI-71 exactly by model-corpus digest and V1 catalogue SHA-256: 111 model cards, 48 stubs, five non-model link errors, and an unchanged 22-model indexed subset. The database reports `integrity_check=ok`; its 89 missing current model rows and 21 mtime drifts indicate a stale derived view, not established SQLite corruption.

The root has no active V2 config/content-root markers. A moved legacy app data tree exists but its active status is unknown. Candidate V2 code keeps owner-reviewed model-card refresh separate from Core qualification. The Source Log identity and actual runtime search/qualification impact remain unverified. REX-17 remains PARTIAL; no live rebuild, reconnect or metadata repair was performed. FND-36 and the four historical preservation mismatches remain unresolved.

Detail: [JRN-76](JRN-76.md); external [EVI-118 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/review-increment.md), [REX-17 disposition delta](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/rex17-disposition-addendum.json) and [manifest](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/manifest.json).

## Candidate source checkpoint — EVI-119

The selected checkout's `src/resource_librarian` is identical to the EVI-100 wheel source commit; the installed candidate wheel SHA-256 remains `f1d3635f32d9044fc7750f1a6db4c755f6274e54c2cdf2fe428218dc9435b5f7`. The full Core suite passed 3,529 tests at d8e. Later source-trust/model-card additions change only two test files and passed 90 focused tests at b2a; the full suite was not rerun after them. The current UI status flags are raw blob-identical to HEAD and index. This preserves a reproducible candidate identity while keeping the full-suite and later focused evidence distinct. It is not V3 readiness evidence. See [JRN-77](JRN-77.md) and [EVI-119](file:///G:/Librarian-work/2026-12-05-system-review/EVI-119-candidate-source-identity/review-increment.md).

## EVI-120 — workflow reachability and recovery closeout

On the selected source candidate, three focused modules passed 35 tests in 7.26 seconds on Python 3.11.3. The current no-session contributor selection offers 54 tools within the 56-tool cap, including run_workflow and work draft/introspection tools; prepare, approve, resume and reconcile are not offered. A first import-guard stop is retained as test setup failure, not a product failure. This supports the correction that the earlier gather-agenda blockage was specific to older build ae61281; it does not establish whether phase progression helps or harms real tasks. Compare task-family outcomes, tool/context burden and Tier-0 effort before changing the approach.

EVI-99 cleanup is verified: two completed recovery cycles, then one correlated pending permission request denied after evidence capture; broker state drained and no owned request, recorded Core process or Geo listener remains. Do not count five successful cycles. No model call, paid call, live-library write or product source change occurred in EVI-120. Full evidence is in the external archive.

## EVI-121 — Source Log and active index

The current registry has no Source Log project name. It has Resource Library registered at D:\Resource-Library read-only, and the active content-root record includes that root and its PDFs. The active V2 derived SQLite index passed the full integrity_check in WAL mode. The check changed only the -shm shared WAL-index sidecar; main database and WAL size/mtime were unchanged, and no sidecar restoration was attempted. Physical integrity does not certify content coverage or the intended Source Log identity. The owner-intended path is still needed before any reconnect or rebuild. See [JRN-79](JRN-79.md) and external EVI-121.

## EVI-122 — registered and advertised project tools

The selected candidate registers 228 built-in tools. The no-session contribute bundle advertises project_map, project_scan and read_project, and add_project/start_pursuit phase bundles include them where declared; suggest/map exposes read_project. The earlier UI workflow failure was not evidence that the code-intelligence catalog was absent. This source survey does not exercise tools, MCP registration, result handles or agent completion, and does not settle whether phase progression helps or harms. See JRN-80 and the external EVI-122 artifact set.

## EVI-123 — Staging performance source lineage

The current candidate's staging, folder-decision and access/provenance source plus the paging/freshness tests are unchanged since the EVI-111 measured revision. Thus FND-40 still applies to this code. The first summary fill at 25,728 folder cards exceeded the proposed list target; the recorded single-run timings are not p95 or installed UI acceptance. No simple cache tweak closes the cold population gap. A persistent/incremental index requires an explicit freshness and recovery contract; no change was made. REX-14 stays partial. See JRN-81 and external EVI-123.

## EVI-124 — staging UI candidate fix

On installed Python 3.11 wheel SHA-256 `94facb5d20811cdc685af1d4e063699c50ffac31f072e401fa082d98b8582442`, one 3,334-card synthetic journey passed count and pagination checks: 50 rows, then 100 after “Show next 50”, with checkbox selection retained and no browser errors. First card appeared in 4.984 seconds; the endpoint returned all cards in 4.853 seconds. The Core was already in use; this is one lab sample, not p95 or cold acceptance. Candidate fix commit is `21c46b74a716bae0917871638cc5ae2ae734f82d`. FND-41/FND-42 are fixed in this candidate pending repetition; FND-40 remains open. The close selector timed out after its click, but the owned PID/listener disappeared; exact UI receipt was not captured. Stable UI and native in-app task gates remain open.

## EVI-125 — branch consolidation refresh

The 24 primary and 21 supplementary seeded refs match current OIDs; all 14 registered worktrees reconstruct exactly from the prior package. The refreshed 93-ref bundle accounts for two rolled ephemeral capture refs. Geo and Digital Studio states still match their preservation package. The review candidate is isolated and reproducible; no branch merge or protected adapter/provider edit occurred. See [branch refresh](branch-consolidation-refresh.md) and external EVI-125. AM-01/02/03 remain pending; stable UI, native conversational short/long work, consolidated plugin compatibility, and full regression remain gates.

## EVI-126 — native work lifecycle deterministic slice

On candidate source revision `20db183`, 87 work-service/MCP/runtime-boundary tests and 108 phase-bundle/reachability tests passed. The no-session contributor offer was 54 of 56 tools and included the four work-intake/read tools and `run_workflow`; prepare/approve/resume/cancel remain separate gated actions. The run used scratch fixtures and fake workers. This is not evidence of installed in-app ticket completion, live paid-path accounting or the substantive multi-file REX-11 task. REX-03, REX-09 and REX-11 remain partial. Full details: [JRN-83](JRN-83.md) and [EVI-126](file:///G:/Librarian-work/2026-12-05-system-review/EVI-126-native-work-deterministic/review-increment.md).

The EVI-126 work-service run includes passing ticket-ledger tests for incomplete/malformed suffixes, prefix retention, rebuild without execution, uncertain-work non-replay, withdrawn-approval preservation, Git rewind/tamper handling and concurrency. This advances targeted REX-02 evidence but does not close its full recovery matrix.

The isolated review branch now has a refreshed, verified/reconstructed bundle at `257b1e8`. Runtime tests remain tied to `20db183`; subsequent commits are documentation-only. No product branch was merged.

The latest documentation-only review head, verified bundle, and clean reconstruction are pinned in the EVI-126 candidate checkpoint. Tested runtime source remains `20db183`; there are no later runtime-source changes.

## EVI-126 — native work checks and Work board detail refresh

The deterministic service/MCP slice passed 87 tests; phase bundle/reachability tests passed 108. The installed board exposed FND-43: an open ticket detail failed to show a current `work_changed` event. Commit `59c93ec` adds an accessible stale-state notice and enabled Refresh ticket control; one installed wheel regression journey passed. The board still requires an explicit refresh to preserve the open plan/focus. This does not establish native in-app ticket completion or clear the repeated V3 UI gate. Details: [FND-43](FND-43.md), [JRN-83](JRN-83.md), [JRN-84](JRN-84.md), and external EVI-126.

A focused route/readiness trace at candidate source HEAD 69cc233 confirmed that assignment, Oracle/Doctor qualification, role independence, pre-dispatch reservation and uncertain-attempt retention exist in source. Existing deterministic WorkService tests use fake route callbacks; they do not prove installed Core route or paid-account integration. The current process snapshot identified no Librarian endpoint and no live role readiness state. REX-09 and REX-10 remain partial, paid execution remains blocked pending exact path evidence, FND-26 remains unresolved, and no R6 repair call was made. Native in-app Lead completion remains untested. See [JRN-85](JRN-85.md) and the external [EVI-127 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/review-increment.md).

The pinned EVI-126 wheel also passed a fresh-venv installed smoke: CLI help, scratch initialization, Host start/stop, packaged UI asset/API reads, and MCP stdio discovery plus a read-only vault_status call (190 tools listed). The source checkout and DEV_TOOLS were absent from the process import path; physical filesystem access was not sandboxed. This is a PASS for the named installed-wheel scenario, while REX-12 remains partial for the complete standalone contract. It does not exercise browser behavior or agent tasks. See [JRN-86](JRN-86.md) and the external [EVI-127 smoke addendum](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/installed-wheel-smoke-addendum.md).

A corrected served-asset hash check matched package/served app.js and app.css exactly and matched index.html after its documented page-token substitution. The first literal index comparison failed because the probe omitted this transform; that harness attempt is preserved and not counted as a product defect. See JRN-86 and the EVI-127 asset log.

The fresh venv also reported ToolSet and toolset not importable; this is import-path evidence, not physical filesystem isolation. See the external EVI-127 ToolSet probe.

The review has a reproducible selected candidate branch with preserved worktree changes and an externally verified Git bundle/reconstruction. The latest immutable commit, tree and bundle hash are linked from the [review index](INDEX.md) and recorded in the external EVI-127 current candidate checkpoint. The candidate is not merged or deployed; the named acceptance gaps remain open.

## EVI-128 — clean-environment full candidate regression

On source HEAD `6bab5fd697d7e00670b4637e274f619c0e0f3ccb` / tree `1837f10b41bff43221c9865013c6c1c9be3460ae`, a fresh Python 3.11.3 environment installed hash-locked development requirements and passed `pip check`. The default full suite completed with 3,534 passed, 3 skipped and 5 deselected (zero failures/errors) in 1,324.78 seconds. The three skipped cases and five default-excluded `slow` scale/traffic tests are listed in [JRN-87](JRN-87.md); none is counted as passed. The earlier ambient run had the same counts but unrelated global dependency conflicts. This local source regression does not clear hosted Python 3.13 CI, installed UI repetition, plugin compatibility or native in-app short/long task gates. Detailed logs and hashes are in external [EVI-128](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/review-increment.md).

The review-only docs checkpoint and verified bundle/reconstruction are pinned in the external EVI-128 [candidate checkpoint](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/candidate-checkpoint-EVI128-final.json). Runtime source remains 6bab5fd; later commits only update the review record.

## FND-44 — Workbench source archive modes

A candidate fix in `aac9a3ac1485b3d4675e652364374cf22c15a862` now applies Python's `data` extraction filter where available and a permission-normalizing fallback for Python 3.11.0–3.11.3. The source regression tests a read-only file and setuid mode; the pre-fix read-only case failed on Windows. The affected 45-test Workbench/remediation slice passes on both Python 3.11.3 and 3.13.14. The full 3.11/3.13 suites recorded above ran before this fix; the installed wheel and full post-fix regression are still required before accepting the candidate. See [FND-44](FND-44.md), [JRN-88](JRN-88.md) and external [EVI-128](file:///G:/Librarian-work/2026-12-05-system-review/EVI-128-clean-regression/review-increment.md).

## EVI-128 closeout — full post-FND-44 source regression

The selected candidate including FND-44 passed the full default Python 3.13.14 source suite: 3,536 passed, 3 skipped, 5 deselected, zero failures/errors, exit 0, in 1,268.50 seconds. The clean venv used pytest 9.2.0 and hash-locked development dependencies; `pip check` was clean and import identity resolved to the selected candidate. Three environment-dependent skips and five default-excluded `slow` tests remain unpassed. [JRN-89](JRN-89.md) and external EVI-128 contain exact evidence. This supersedes the earlier statement that the full post-fix run remained open. The post-fix installed-wheel retest, hosted CI and in-app conversational task gates remain open; no V3 readiness claim is made.
