# Work tracker

Generated from `items.json` and `../verification/requirements.json` by `render.py`; do not edit by hand.
Items record work and flags with their source. Policy lives in [Owner decisions](../verification/owner-decisions.md).

**By status:** open 6, in progress 1, waiting owner 5, held 2, deferred 1, done 30

## Milestones

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| M-2.9.9 | Paid r3 live acceptance campaign | open | 2.9.9 | Owner decisions, 13-16 Dec 2026 (docs/verification/owner-decisions.md) |
| M-3.0.0 | 3.0.0 freeze, Owner signing and tag | open | 3.0.0 | Consolidation plan milestones; Owner: v3 tag waits until regressions are addressed |

- **M-2.9.9:** Six sustained successes (REX-07 x3, LH-2 x1, LH-3/two-file Development x1, GA-08 x1); short families 5/5 consecutive. Budget: $6.00 working target, $15.00 hard ceiling, $3.00 DeepInfra reserve outside campaign spend. Paid runs start only on the Owner's go.
  Blocked by: OPS-02, OPS-03, OPS-04.
  Ledger requirements still to close at 2.9.9: 17 (12 open, 5 built, not yet qualified).
  GA:GA-05, GA:GA-08, GA:GA-12, GA:GA-13, GA:GA-14, GA:GA-16, GA:GA-23, XAUDIT:AC-07, XAUDIT:AC-09, ARCH:ARCHMAP-03, REX:REX-07, REX:REX-10, REX:REX-11, REX:REX-18, CLOSEOUT:F-B4-41, CLOSEOUT:F-B4-53, CLOSEOUT:F-B4-57.
- **M-3.0.0:** Follows M-2.9.9. Freeze the commit, final build and smokes, Owner signs and tags. No merge or tag without Owner sign-off.
  Blocked by: M-2.9.9.
  Ledger requirements still to close at 3.0.0: 5 (5 open, 0 built, not yet qualified).
  GA:GA-20, GA:GA-24, ARCH:ARCHMAP-18, BCR:BCR-13, BCR:BCR-16.

## Operations and held items

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| PRE-01 | Close the offline 2.9.9 ledger work before any paid round | done | 2.9.9 | Owner, 16 Dec 2026: all work completed before paid test rounds; ledger requirements.json |
| PRE-02 | Confirm Core's native code intelligence replaces the external toolchain | done | 2.9.9 | Owner prompts in the Gemini session review (docs/Development transcripts/gemini-session-transcript review.pdf), prompts 18-20 |
| PRE-03 | V3 builds without referring to V1 or V2 (retirement map) | done | 3.0.0 | Owner prompts in the Gemini session review (docs/Development transcripts/gemini-session-transcript review.pdf), prompt 22; BCR:BCR-16 |
| PRE-04 | Second pass on items carried forward without re-audit | done | 2.9.9 | Owner prompts in the Gemini session review (docs/Development transcripts/gemini-session-transcript review.pdf), prompt 7 |
| PRE-05 | REX-20 and REX-21 deliverables | done | 2.9.9 | Second pass, docs/verification/second-pass-20261216.md section 3 |
| PRE-06 | Finish the orchestration map's contract fields | done | 2.9.9 | Second pass section 4; ChatGPT architecture-map.md sections 4-5 |
| OPS-01 | Merge codex/checkpoint-1-v291 into master | waiting owner | 3.0.0 | Standing boundary: no merge or tag until Owner sign-off |
| OPS-02 | Folder-card backlog on D: and Parallax | waiting owner | 2.9.9 | Owner, Session C: 'skip for now, but flag the issue as still present' |
| OPS-03 | Point D: and Parallax at the current Geo runtime | in progress | 2.9.9 | Owner, Session C: 'flag it with the folder card issue' |
| OPS-04 | Remove D:'s stale F: content root | done | 2.9.9 | Owner, Session C: 'Leave it, fix post-v2.9' |
| OPS-05 | Three dirty worktrees kept after archiving | held | post-2.9 | Session C record (G:/Librarian-work/v3-closeout-2026-12-09/progress.md) |
| OPS-06 | Geo main has diverged from feat/per-library-service | held | post-2.9 | Owner, Session C: 'Leave main as is' |
| OPS-07 | Reconcile GA-24's ledger disposition with Option 1B | done | 2.9.9 | Owner ruling 15-16 Dec 2026 vs docs/verification/requirements.json GA:GA-24 |
| OPS-08 | Studio Track UI has no home | waiting owner | post-2.9 | Second pass section 1; Owner ruling 10 Dec 2026 (Studio UI is plugin scope) |

- **PRE-01:** Done 16 Dec 2026. AC-10 and AC-11 closed on Owner rulings; AC-01..06, AC-08 and AC-12..15 closed by docs/release/v3.0-acceptance-contract.md (event ACCEPTANCE-CONTRACT-20261216; AC-06 B6 identity resolved by install order); GA-08, GA-12 and GA-16 dispositions refreshed to their WS3/WS5/WS7 receipts; ARCHMAP-03 and REX-18 offline checks recorded. Every remaining 2.9.9 requirement now waits only on live r3 runs: GA-05, GA-08, GA-12, GA-13, GA-14, GA-16, GA-23, AC-07, AC-09, ARCHMAP-03, REX-07, REX-10, REX-11, REX-18, F-B4-41, F-B4-53, F-B4-57.
- **PRE-02:** Mapping done 16 Dec 2026: docs/verification/code-intelligence-map.md. Core covers the toolchain's role for its own agents. Open Owner choice: build a compiled snapshot export (self-contained, hashed, optionally redacted project file for outside models; all inputs exist natively)? Native architecture-rule evaluation exists only in Geo and is not raised as a V3 requirement. Owner 16 Dec: snapshot capability yes (exists, tested), system snapshot no; B9 system slices dropped from the 3.0.0 gate (OWNER-CLOSEOUT-RULINGS-20261216).
- **PRE-03:** Done 16 Dec 2026 (offline part): docs/verification/v1-v2-independence.md. Product code, release build, dependencies and tests need no V1 or V2 material; the V2 editable install is gone; branches covered by the second pass. Left for BCR-16 at 3.0.0: v1_import_status on D: (read through the app; not run, no D: Core attached), moving the DeepInfra key file out of the V1 folder (Owner; five dev scripts default to it), and OPS-08.
- **PRE-04:** Done 16 Dec 2026, recorded in docs/verification/second-pass-20261216.md (event PRE04-SECOND-PASS-20261216). The Owner rated ChatGPT's campaign solid; the pass confirms it: all 45 audited refs are archived and represented except the Studio Track UI (OPS-08); REX-16 re-run 199/199; ChatGPT's orchestration map steps 1-5 are the five implemented contracts. Outstanding work moved to PRE-05 and PRE-06.
- **PRE-05:** Done 16 Dec 2026: docs/release/rex-20-21-dispositions.md. REX-20: D5, verdict rechecks and native comparison implemented; 'retention' traced to S5's open 'retention/pruning decisions'; topic bootstrap/regrouping, a library-wide retention policy and Obsidian rollout coverage deferred with objective, prerequisite and smallest scenario. REX-21: metered measures recorded or derivable (failed retrievals via PRE-06 call states); discovery/preparation/reused-context roll-up computed when the study runs; Tier-0 effort is self-reported by construction.
- **PRE-06:** Done 16 Dec 2026 (event PRE06-CONTRACT-FIELDS-20261216): offer trace call states and receipt parent/cancel/error envelope/review outcome; full suite green. Core side of a Studio handshake already exists (library_mode manifest, test_plugin_contract_and_grants.py); a Studio probe waits for the Studio repository's own manifest.
- **OPS-01:** Branch is pushed and carries the 2.9.1 and 2.9.5 consolidation; master is at 2ff29ed (v2.9.0).
- **OPS-02:** The candidates are the legacy backlog (inherited/exclude cards), not scanner over-flagging; the Session C over-flagging diagnosis was wrong. Since f456212 (12 Dec) Core has the guarded app action: preview, fingerprinted apply, crash journal and restore (GA-10). Remaining: the residual 10 D: / 19 Parallax card classification audit, and the Owner's yes before any card moves on a real library. Owner 16 Dec: run before r3, through the app's guarded controls after E: backups. 16 Dec: D: preview 12,633 movable / 10 need review / 0 malformed (matches 11 Dec). The move stays disabled until the waiting folder-purpose cards (., external, baseline, needs-ocr-stopgap, exact-duplicates, retracted-third-party, ...) are decided by a person in Staging -> Folders. No card moved.
- **OPS-03:** Both libraries still run Geo 0.2.0. The scripted geographer.json repoint was refused by the permission check; there was no app control for a library's Geo runtime then. Check whether GA-18 runtime selection on the branch now covers it. Owner 16 Dec: run before r3, through the app's guarded controls after E: backups. 16 Dec: D: repointed to G:\Libraries\_geo-runtime-v032 through Settings (0.3.2, healthy, 22 tools). Parallax: Geo stopped, chooser dialog open on the folder; it opens frontmost and refuses background clicks.
- **OPS-04:** There was no content-root detach in the app. Check whether the WS2 detach work on the branch now covers it. Owner 16 Dec: run before r3, through the app's guarded controls after E: backups. Done 16 Dec: detached through Settings (preview named only the F: root; 75 roots remain, three E: roots kept). Record: docs/verification/session-c-closeout-20261216.md.
- **OPS-05:** park-worktree, evi95-geo-status-fix and work-tickets-20261203 were archived to E: and kept in place; removal needs the Owner's word.
- **OPS-06:** Geo main carries 2d46b0b, which feat/per-library-service (1b7e922, tagged v0.3.1) lacks. No force-push.
- **OPS-07:** Done 16 Dec 2026: GA-24's disposition no longer lists an OpenAI+Anthropic L3 release-lead qualification at 2.9.9 and now cites the Option 1B ruling (OWNER-CORRECTION-20261216) and the 2.9.5 signing rehearsal (MILESTONE-295-OFFLINE-GATE). No other disposition carried the stale wording.
- **OPS-08:** studio_view.py, Tracks and Videos UI and their tests (feat/studio-track-ui, aeefb5efc) exist only in the archived branch and bundle: not in Core (by ruling) and not yet in the Digital Studio repository. Porting them to Studio needs work in that repository.

## Flags

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| FLAG-01 | Session desync after an app update lost agent memory notes | open | process | Owner, 16 Dec 2026 |
| FLAG-02 | Agent-written text surfacing as design or policy | open | process | Owner, 16 Dec 2026 review of the bundle-and-review and policy-extraction transcripts |
| FLAG-03 | A recycled PID could lock a library out after a reboot | done | 2.9.9 | Lead, 16 Dec 2026 (D: Core start) |
| FLAG-04 | First Settings load on D: hung on /api/library | open | 3.0.0 | Lead, 16 Dec 2026 (Session C, browser UI) |
| FLAG-05 | Content-root detach rebuilds the whole index inside the request | open | post-3.0 | Lead, 16 Dec 2026 (Session C, F: root detach) |
| FLAG-06 | Two timing tests failed once in hosted CI on 6cb0c55 | done | 3.0.0 | Lead, 16 Dec 2026 (CI run on 6cb0c55) |
| F-R3-6 | record_application refused Geo 0.3.2 code entities (revision only in result.revisions) | done | 3.0.0 | Lead, r3 campaign 16-17 Dec 2026 (G:\Librarian-work\v3-gate2-r3\results\b4-runs.md) |
| F-R3-7 | A kept candidate could not be moved to the brief it answers | done | 3.0.0 | Lead, r3 campaign 16-17 Dec 2026 (G:\Librarian-work\v3-gate2-r3\results\b4-runs.md) |
| F-R3-8 | A person's 'no' to promotion re-opened the synthesise gate | done | 3.0.0 | Lead, r3 campaign 16-17 Dec 2026 (G:\Librarian-work\v3-gate2-r3\results\b4-runs.md) |
| F-R3-9 | Oracle review budgets: verdict review always ran out; profile clamped every Oracle call to 4096+1024 | done | 3.0.0 | Lead, r3 campaign 16-17 Dec 2026 (G:\Librarian-work\v3-gate2-r3\results\b4-runs.md) |
| F-R3-10 | An Oracle that gave no verdict blocked the brief with no route to the person | done | 3.0.0 | Lead, r3 campaign 16-17 Dec 2026 (G:\Librarian-work\v3-gate2-r3\results\b4-runs.md) |
| F-R3-11 | The final-reply verdict review deleted the answer instead of flagging it | done | 3.0.0 | Lead, r3 campaign 16-17 Dec 2026 (G:\Librarian-work\v3-gate2-r3\results\b4-runs.md) |
| OWN-R3-1 | REX-07 3/3 strict not reached: the assigned Lead calls C3 'contradicted' in every r3 run | waiting owner | 3.0.0 | Lead, r3 campaign 16-17 Dec 2026 (G:\Librarian-work\v3-gate2-r3\results\b4-runs.md) |
| F-R3-5 | An attached project shows in Settings but has no Project note; the Lead said nothing was attached | done | 3.0.0 | Lead, r3 Development setup turn 16 Dec 2026 (results\b4-runs.md); GA-08 on b299x |
| F-R3-12 | One batch of parallel calls with the same mistake stopped the turn as 'no progress' | done | 3.0.0 | Lead, r3 REX-07 attempt 20261217-0300-fc7020 (results\b4-runs.md) |
| F-R3-13 | The verdict Oracle held a correct 'not established' conclusion as 'insufficient' | done | 3.0.0 | Lead, r3 attempt 20261217-0320-2efd44 (results\b4-runs.md) |
| F-R3-14 | A person's 'no' inside the promotion call left the offering staged, so the gate kept asking | done | 3.0.0 | Lead, r3 attempts 20261217-0233-fdfce3 and 20261217-0353-003265 (results\b4-runs.md) |
| OWN-R3-2 | Lead assignment for the r3 acceptance counts: keep DeepSeek-V4.1-Flash (r2-comparable) or assign a stronger Lead | waiting owner | 3.0.0 | Lead, r3 results\b4-runs.md (b299l, 2026-12-17) |
| F-R3-15 | Settings called the Oracle qualified while work preparation refused it, with no control to re-run its work-role probes | done | 3.0.0 | Lead, r3 LH-3 setup on b299l (results\b4-runs.md) |
| F-R3-16 | A work source that could not be read was reported without the tool's reason | done | 3.0.0 | Lead, r3 LH-3 on b299n (results\b4-runs.md) |
| F-R3-17 | Preparation passed a work package that execution refuses, so the person approved a plan that could not run | done | 3.0.0 | r3 LH-3 on b299o, work_794c2934a2c367be5ed67fbd (results\b4-runs.md) |
| F-R3-18 | An interrupted work call's Core budget reservation stayed open after the person reconciled it | done | 3.0.0 | r3 LH-3 mid-flight kill on b299p, work_c9195b1d00bf847a03daa38b (results\b4-runs.md) |
| F-R3-19 | work_get cut a ticket's spec at 16,000 characters with no handle to read the rest | done | 3.0.0 | r3 LH-3 rerun on b299q, fresh conversation, Lead report (results\b4-runs.md) |
| F-R3-20 | A call killed mid-flight used up one of the work run's repair rounds | done | 3.0.0 | r3 LH-3 rerun on b299s, work_aec777448c6ebb399d728a89 (results\b4-runs.md) |
| F-R3-21 | A thread could not draft a workflow from its trace, and a person could not accept one | done | 3.0.0 | r3 LH-2 on b299t, session 20261217-0759-bdb664 (results\b4-runs.md) |
| F-R3-22 | A workflow draft asked for trace call numbers that no tool showed | done | 3.0.0 | r3 LH-2 on b299v, session 20261217-0759-bdb664 (results\b4-runs.md) |
| F-R3-23 | A search during a content-root detach could fail with a Windows permission error | done | 3.0.0 | hosted CI core (3.12.10) on dd3b776: tests/test_ws2_detach_and_cleanup_qualification.py::test_concurrent_reads_and_search_during_content_root_detach |
| F-R3-24 | A workflow draft told the agent to report its typed inputs but did not return them | done | 3.0.0 | r3 LH-2 on b299w, session 20261217-0759-bdb664 (results\b4-runs.md) |

- **FLAG-01:** Earlier sessions desynced after a recent update, and most project memory notes listed in the index went missing from disk, so corrections the Owner had made stopped carrying over. The Owner keeps development transcripts under docs/Development transcripts on D:, and those are the recovery source. Memory notes for tiers, roles, keys, harness and spend were rewritten from the transcripts and confirmed rulings on 16 Dec 2026. Other lost notes survive only as one-line index summaries until they are rebuilt.
- **FLAG-02:** Past or agent-proposed choices, architecture and restrictions were being treated as current rules. Repeated Owner corrections: agent tiers (Tier 0 outside agents; Lead 1, Scribe 2, Clerk 3; 'lead' means whoever acts for the Owner), roles and service assignments, models assigned not pinned, API key availability, the adaptive harness, spend limits, Geo-Grapher is not a ToolSet replacement, and the folder-card diagnosis. Authority order: Owner decisions, then specs, then code; agent reports are never policy.
- **FLAG-03:** D:'s lease named pid 2844 from 11 Dec; after a reboot that PID belonged to svchost, whose identity Windows will not expose, so access-denied counted as alive and both reopen and --takeover refused. Fixed in 6cb0c55: an unqueryable PID whose recorded start predates the current boot is gone. Regression tests in tests/test_process_identity.py.
- **FLAG-04:** The first Review & promotion load after D:'s Core started stayed on 'Loading…' for over six minutes with the Core nearly idle; a reload loaded it within 40 s. The same doctor checks run standalone (no live MCP) finish in 11 s, so the wait is probably in a live-app call such as MCP status under a lock. Not reproduced yet; a repeat is the trigger to investigate.
- **FLAG-05:** apply_content_detach calls index_service.refresh() synchronously, so on a large library the Settings button waits on a full index rebuild with no progress shown. Works, but should run as tracked background work.
- **FLAG-06:** core (3.11): test_budget_locks::test_multiprocess_race_never_exceeds_ceiling hit the spend-lock timeout in a child process; slow-scale: test_index_sustained_traffic exceeded its characterization bound. The next commit (64fe57b, tracker only) passed 8/8 and both pass locally, so both look load-dependent. Watch the freeze CI; a repeat is the trigger to widen the lock timeout or the bound. 17 Dec: slow-scale repeated on 6449f18 (28/30 rounds at 120 s, errors=[]); the trigger fired. The fixture enforces correctness only, so its hang guard went from 120 s to 240 s (passing hosted runs take 85-106 s). The budget-lock race has not repeated.
- **F-R3-6:** Fixed in 37d2ef2 (fix 36): a missing chunk/node revision is taken from the same response; a stated one is never replaced; ambiguous responses still refuse.
- **F-R3-7:** Fixed in 13f49c4 (fix 33): decide(..., brief=) with corpus/project-file guards; record_synthesis names the move.
- **F-R3-8:** Fixed in da82321 (fix 34): a person-declined offering settles its brief. Confirmed live on b299h.
- **F-R3-9:** Fixed in d3cf807/31e877b/9703736 (fixes 35, 37, 38): research_verdict 8000, claim review 6000, Oracle profile output_budget 8192. Residual: GLM-5.3 at default effort still runs past 9024 tokens in some reviews (unbounded tail).
- **F-R3-10:** Fixed in 72c305a (fix 39): the draft stages flagged 'check did not complete' and promotes only on the person's explicit answer. Confirmed live on b299h.
- **F-R3-11:** Fixed in 3ad09a3 (fix 40): the answer is kept under '⚑ The independent review could not confirm / disputes this answer's verdict: <reason>'. Confirmed live on b299i. Residual noise: the review also fires on interim time-limit replies, and its evidence set can omit sources (S3/S4 on 20261217-0233).
- **OWN-R3-1:** 4 graded runs: C1/C2 right every time, C3 wrong every time (F-B4-41); the person gate caught it each time. Options: (a) accept the person gate as the control and record REX-07 as not met; (b) assign a different Lead model for research and rerun; (c) give the Oracle a bounded reasoning effort ([reasoning] oracle; no Settings control exists) so the verdict review completes and rerun. Also: should 'Check research conclusions' ship on by default (currently off). Update 17 Dec: on b299i (fixes 34-40) the verdict Oracle held a 'contradicted' C3 three times and the Lead redrafted to 'not established' (Oracle holds); final answer passed strict - so the product's own check can carry REX-07 when the Oracle completes. Measured 17 Dec (b299h-j): verdict review incomplete 6/15 (40%), claim review 6/79 (8%); GLM-5.3's card lists a reasoning_effort parameter.
- **F-R3-5:** Seen on the unscored Development setup turn, then again on GA-08 (session 20261217-0941-e4bb9e): two folders attached in Settings under names had no Project notes; project_map/read_project refused 'create_project first', and a suggest thread cannot create one (its Frame bundle does not offer create_project, though the refusal's remedy said it was offered in Frame). Fix 55: attaching a folder under a project name writes its Project note as the person when it is missing (summary names the folder; stage active). Test: tests/test_projects.py (the projects page test).
- **F-R3-12:** Four decide calls in one step, all missing 'reason', counted as four refusals in a row before the model saw any. Fix 41: the same failure counts once per model step. Fixed in 6449f18; suite 3,945 passed.
- **F-R3-13:** The instruction defined 'insufficient' as excerpts that do not establish the verdict; a verdict about absence is never established by an excerpt. Fix 42 clarifies the instruction. Fixed in eea9b1b; suite 3,946 passed.
- **F-R3-14:** The decline was recorded only if the Lead called promote_offering again; leads asked the person again, tried writing the declined content as a note, then parked. Fix 43: after_call records a 'no' returned inside the promotion call as declined; a later call names the decline. Suite 3,948 passed.
- **OWN-R3-2:** After fixes 37-43 the remaining r3 failures are Lead-model variance with no product fault: REX-07 b299l parked in Map after spending the phase budget; Development b299l P F P F (a fabricated check claim; a misread of a complete four-test file). The verdict Oracle catches C3 when it completes (OWN-R3-1). Options: keep the Lead and accept the measured rate, or assign a stronger Lead and re-run the counts. Spend so far $1.99 of $15.
- **F-R3-15:** The F-R3-9 Oracle profile change re-marked the Oracle's behaviour fingerprint; the work gate needs an exact match, the Settings qualification tolerates a soft change, and only role_requalify (R6, swaps models) could re-probe. Fix 44: the Oracle/Doctor slot says when work tickets will not start with it and runs the work-role probes after the person approves the spend.
- **F-R3-16:** read_project takes no 'revision'; the gap said only 'source read refused or unavailable'. Fix 45: the gap keeps the tool's own refusal (redacted, bounded).
- **F-R3-17:** A check's covers named a file path, not a predicate id; refused only after approval. Fix 46: readiness checks the same admission package execution admits.
- **F-R3-18:** Reservation 2a7348ae19d6824a ($0.0051) counted against the ceiling with no way to close it. Fix 47: reservations carry ref work:<ticket>:<attempt>; reconciliation releases (never sent) or settles at the confirmed cost (kept as liability).
- **F-R3-19:** Only read_source_file/get_note/search got oversized-result handles; every other tool was cut silently in the Loop. The Lead rebuilt the hidden spec tail from memory and sent malformed copies (schema_version in admission, type in work_package) for hours. Fix 48: any result over 16,000 characters keeps a ~15,000-character preview and a conversation handle readable with read_result. Fix 48's 16,000 threshold was measured in compact JSON while the Loop cuts its spaced JSON, so the live 16,359-character ticket still fell between them (seen live on b299r); fix 49 lowers the threshold and preview to 12,000 and the test now uses a result inside that gap.
- **F-R3-20:** The repair-budget count included the reconciled, unanswered Clerk call, so the resumed run failed WORK_REPAIR_BUDGET after only two replies of its three. Fix 50: only answered calls count; answered calls stay in the ledger, so a restart still cannot reset the count.
- **F-R3-21:** draft_workflow_from_trace needs the open session's trace, yet no phase bundle offered it (the Lead said so and made nothing up); accept_workflow is person-only, yet no app control called it. Fix 51: check-out offers draft_workflow_from_trace; Settings -> Methods & lenses lists saved workflows with their text and an Accept button. GA-05's trace-to-template-to-reuse path is reachable end to end.
- **F-R3-22:** With fix 51 the Lead reached draft_workflow_from_trace at check-out, guessed call_numbers [7, 21, 22, 23] and was refused 'not a supported successful source read'; nothing listed the trace positions, so it asked the person (honest). Fix 52: call_numbers=[] lists the eligible reads with their numbers, and every wrong selection is refused with the same list.
- **F-R3-23:** content_roots.load read the manifest with a bare read_text while detach replaced it under file_access(path); on Windows a reader opening the file mid-replace gets PermissionError 13. Fix 53: load reads through file_access.read_text, the same per-path lock the writer holds. The qualification test is the regression test (failed 1 of 3 CI interpreters before).
- **F-R3-24:** The saved definition was right (six steps from calls 14/39/40/41/42/43, 16 inputs step1_query..step6_source, mandate contribute), but the result carried only the save receipt and 'Review the typed inputs'. The Lead reported invented names (quote.radio, search.query), said call 42 was folded into another step and gave the tier as consult. Fix 54: the result returns the typed inputs and each step with its trace call. The Lead's prose is still graded on its own (OWN-R3-2).

## Research tickets

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| RES-01 | Memory compression and an agent 'sleep phase' for consolidation | deferred | post-3.0 | Owner, 16 Dec 2026 |

- **RES-01:** Research memory-compression methods and the recent Google paper on giving agents a sleep phase (cited by the Owner; not yet located or read, so unverified) as a fix for FLAG-01. Delegate to a separate session, or raise it as a ticket for a Librarian agent once the system is stable.
