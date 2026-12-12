# System completeness - 2026-12-04

Assessment at 4 December 2026. Read with [[Week 2026-12-02 - Adapters, evidence and model qualification]] and [[Interrupted adapter work - review and test closeout]].
This is a scoped acceptance review, not a whole-product certification or a model
leaderboard. The seven requested packages do not supply a complete denominator for
“percentage complete.”

## Which system is being assessed?

| Surface | Revision/state observed | Consequence |
| --- | --- | --- |
| Main analysis checkout | `0381e25`, `analysis/2026-12-01-deep-analysis`, with unrelated report edits | Contains the published-limit expansion and diagnosis reports; it does not contain the whole ticket/JSON/R6 branch. |
| Ticket branch | `b0bc864`, `codex/work-tickets-2026-12-03`, with separate UI edits present | Contains the new work service, JSON policy, timeout/overrun work and R6. Local commits are not proof of deployment. |
| This review's isolated checkout | Starts at `b0bc864`, branch `codex/adapter-closeout-2026-12-04` | Tests and bounded review fixes are isolated from the UI. See the closeout for its final revision/results. |
| Model-card repository | `a61973a`, `tmp/api-docs-refresh-2026-12-03` | Card changes remain unpushed/unmerged. Unrelated card-repository edits were not staged or changed. |
| Running libraries | Not restarted or model-reconfigured by this review | No assertion that all running Cores use the reviewed branch or that any route is newly qualified. |

The unified plan's own vocabulary is used below: **implemented** means source and
focused deterministic tests exist; **partial** means an invariant, integration path
or acceptance evidence is missing; **planned** means proposed without an accepted
implementation; **blocked externally** applies to missing approved budget or target
environment. Implemented does not mean released, reliable or completely measured.

## Plan basis

- [Unified implementation plan](<D:/Librarian_V2/docs/unified-implementation-plan.md>): sequencing, acceptance and the five delivery-status definitions.
- [Model-adapter requirements](<D:/Librarian_V2/docs/model-adapter-requirements.md>) and [adapter contract](<D:/Librarian_V2/docs/adapter-contract.md>): protocol/behavior boundaries; their own historical status headers are not a fresh code census.
- [2 December Lead-agent implementation plan](<D:/Librarian_V2/reports/2026-12-02-ui-stress-testing/02-lead-agent-implementation-plan.md>): K/L tasks, ownership and explicit acceptance gates.
- [Work-package contract](<D:/Librarian_V2/docs/delegation-work-package.md>) and [reviewed ticket-service contract](<G:/Librarian-work/codex-adapter-closeout-20261204/docs/work-tickets.md>): admission, source-bound context, approval and evidence-bearing completion.

## The thirteen adapter proposals, reconciled across their revisions

The proposal source is [[Source - 2026-12-03-adapter-role-proposal - README - 7342be32|Adapter and role proposals]]. Its own section 14 closes only its stated slice;
later commits and this review can change specific rows without retroactively changing
what the original experiment tested.

| Plan | Status in the reviewed branch | Evidence and remaining acceptance |
| --- | --- | --- |
| P1: effort rewriting | implemented | Adapter wire table handles the recorded GLM/gpt-oss mappings on both relevant paths. It is a deliberate alternative to a new record dialect. Model-specific adequacy still rests on small probes. |
| P2: no silent substitution and visible mismatch | partial | DeepInfra-only `no_replacement` is sent; invocation/work records detect identity drift. Do not infer a uniform, user-visible fault-event path for every old caller. |
| P3: output/context limits | implemented | Dedicated published-limits data plus clamp/fitting; the measured DeepSeek-V3 32,768 exception is retained. The expansion adds 48 models' published data, not 48 qualifications. |
| P4: estimated reasoning usage | implemented | Estimate is separately labeled; it is not substituted for reported reasoning in length-cut notices. No invoice reconciliation is implied. |
| P5: Qwen never-replay policy | implemented | Reviewed records carry `never_replay`; H4 fixes the misleading L1 replay label. A returned reasoning field is not proof of replay. |
| P6: one Clerk request contract | partial | Ticket calls/probes support per-role required/preferred/off JSON policy. Legacy Clerk still constructs strict `json_schema` requests under its own policy. Shared transport is not complete semantic unification; `json_object` is not arbitrary schema enforcement. |
| P7: retries and optional model fallback | partial | Work retries and approved fallback routes exist; plain legacy Clerk attempts use shared transient retries, while strict-schema attempts intentionally differ. No evidence here completes optional provider `models`/`fail_fast` behavior across every path. |
| P8: cache/service-tier usage | implemented | Safe usage records retain these fields. Effective discounts and account-wide attribution remain separate billing questions. |
| P9: empty final recovery | partial | Work-service recovery is tested. The general Lead Loop can still assign an empty final string with an incomplete result flag; ticket behavior does not prove every Lead-final case is fixed. |
| P10: learn endpoint limits from errors | partial | Static published limits and the known measured exception are delivered. General persistence/adaptation from new provider 400 limits was not found in the inspected paths. |
| P11: bounded final evidence context | partial | Native work packets, source coverage and request fitting exist. A separately bounded final-answer packet and repeated real Lead acceptance across long histories are not established by these reports. |
| P12: optional cache key / Flex policy | planned | No demonstrated general execution policy for the proposal. A response's recorded service tier does not show that this policy was implemented. |
| P13: maker sampling profile | planned | Proposal remains optional; no measured improvement establishes a reason to adopt it. |

These are statuses of the thirteen named proposals, not scores for ADAPT-01–11 or
for all Librarian features. In particular, blanket “ADAPT implemented” wording in a
progress narrative does not close the narrower later failures. Conversely, an older
requirements document still saying most ADAPT rows are planned is not a reliable
current code census. The plan/progress headers need reconciliation with pinned source
and acceptance results; neither is silently rewritten by this history.

## The five diagnosed harness gaps

[[Source - 2026-12-04-demo-diagnosis - README - 0d13892d|Saved-demo diagnosis and re-grading]] identifies the historical gaps. Later commits address them in stages:

| Gap | Delivered | What remains |
| --- | --- | --- |
| H1: work never requests JSON mode | `a5f6edc`, `a15ca85`: per-role policy; preferred rejection falls back once; required/unsupported work refuses before spending | This review also fixes the missing required/unsupported check in the Core's work-role probe. Provider JSON mode does not establish schema or semantic correctness, and no fresh paid confirmation was run. |
| H2: fixed timeout | `ae348fa`: role → host → 120-second precedence, still bounded by the ticket deadline | R6's direct work-role probe builds a provider separately; matching the live role's timeout is not established there. Qualifications should use the same effective settings as the work. |
| H3: output exceeds reservation | `ae348fa`: records overrun, charges actual settled cost and remembers a route's peak for later reservations | Reactive peak pricing cannot guarantee a first or larger provider overrun stays inside the approved amount. R6 needs a shared per-call spend ledger, not only estimated per-probe allowances. |
| H4: replay label | `ae348fa`: actual sent state when known, unknown otherwise | Historical “replayed=true” outcomes must not remain model disqualifications without re-grading. |
| H5: tiny L1 budgets | `ae348fa`: tool step 512 and answer step 1,024 before applicable headroom | A larger deterministic budget is delivered; live adequacy and the recommended Qwen rerun remain unmeasured here. |

H6 (CRLF/LF differences) was reported as handled by the controller's LF retry, not
as the demonstrated cause of these failures. Hunk recount remains constrained by
base hashes, start lines and applicable patch content; it is not a semantic repair.

## Doctor R6: review concerns resolved or still open

| Concern from the interrupted handover | Review conclusion |
| --- | --- |
| Can an agent install a higher paid-call limit? | The remedy catalogue is loaded from first-party packaged resources. `repair_install_remedy` saves an Owner-reviewed workflow; it does not install arbitrary catalogue mandate entries. The stated concern is not established as an agent self-edit hole. However, the runtime cap gap below is real. |
| Is the curate tier granted only after approval? | `run_ticket_repair` resolves direct person authority, an exact-manifest checkpoint or a Core commission before constructing the elevated context. Unapproved deterministic tests do not route a model. This is not independent certification of every live commissioned path; the R6 commission unit test uses a substituted store. |
| Can an Oracle approve its own replacement? | It could reach the review in `b0bc864`. This review adds a fail-closed guard: Oracle replacement, or review by the failing model, requires an independent review path/person decision. No automatic alternative reviewer was invented. |
| Can automatic tickets be raised for budget/permission/cancel stops? | Format-path tests covered the exclusion, but timeout and over-limit paths bypassed it. Six new cases reproduced this; the policy exclusion now precedes every pattern. |
| Is the 15-call/$0.50 mandate enforced at every actual request? | **Not established; partial.** The reproducible admission check drops a $0.01 parent limit and admits a one-call mandate because both actions are marked non-open-world. Internal screening/probe calls are not counted by that static check. |

The default $0.50 input and estimated L1/probe allowances are not proof of a strict
financial ceiling. Three candidates nominally involve 15 screening/probe calls;
pre/post reviews, format fallbacks and any underlying retries also need explicit
accounting. The automatic format trigger is still supported by simulated attempts
rather than a new end-to-end live failure/recovery trial.

**R6 remains partial and unsuitable for unattended rollout.** To close it: carry the
narrowest approved USD/call/deadline/cancel bounds into every provider attempt,
including qualification and reviews; reserve before sending and reconcile uncertain
effects; prove the commissioned path with the real stores; align probe timeout/reply
settings with the live role; then run an approved, attributable failure-to-remedy
acceptance case. An independently selected reviewer is still needed for Oracle
replacement. These are required closures, not permission to spend or change routes.

## Ticket service against its five increments

The first plan put invocation recovery in increment 4. The approved revision moved the ledger and invocation safeguards into increment 1 and kept end-to-end recovery acceptance in increment 4. The scores below follow that revision and retain the earlier multi-file development requirement. The takeover report calls its own phases 0–4 done. Its demonstration table records enough detail to assess the individual acceptance items separately. [Original plan, lines 1318–1336, and approved revision, lines 1765–1789](obsidian://open?path=D%3A%2FLibrarian_V2%2Fdocs%2FDevelopment%20transcripts%2F%23%20orchestration%20Librarian%20V2%20-%20chatgpt%20transcript%206.txt) · [Ticket takeover report](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-work-ticket-takeover/README.md>)

| Increment | Assessment at 4 December | Deciding evidence |
| --- | --- | --- |
| 1. Ledger and invocation foundations | **Implemented for the ordinary ticket lifecycle. Partial recovery coverage.** | Create, prepare, approve, execute and read a durable result are exercised through MCP. Tests also cover index rebuild, reconnect idempotency, spend reservation, bounded retries and empty-final recovery. Revocation and cancellation during active work have narrower evidence below. [Service tests](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/tests/test_work_service.py>) · [MCP tests](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/tests/test_mcp_work.py>) |
| 2. Qualification and research | **Partial. The three-repeat acceptance gate was missed.** | The pilot used qualified Clerk, Doctor and Oracle replacements. The Lead ran under a recorded owner override. Two of the three designated research runs delivered all six sources with exact quotations and independent acceptance. [Pilot assignments and results](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-work-ticket-takeover/README.md>) |
| 3. Development integration | **Demonstrated for the revised candidate, landing and moved-target cases. Original multi-file case open.** | The Core-backed worker returned a base-bound patch, the controller checked the candidate, and the final pilot exercised both delivery targets. The package authorized edits only to `src/textkit/duration.py`. Its two protected test files were read targets. [Demo package](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/scripts/work_ticket_demo.py>) · [Run diagnosis](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-demo-diagnosis/README.md>) |
| 4. Recovery acceptance and release | **Partial.** | One live research restart reused a settled worker result. The installed package and agent-facing operations have smoke evidence. The crash boundaries below remain open for both task types, and deployment to every running library is unverified. [Installed-package assessment](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-work-ticket-mcp-assessment/README.md>) |
| 5. Visual board and efficiency study | **Board demonstrated. Study unrun.** | The Staging Work board shares ticket operations and records with the document pane. The focused smoke exercised ticket controls, and a read-only browser check covered desktop and phone width. The study has a design but no comparative results. [Board assessment](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-work-ticket-mcp-assessment/ui-board.md>) · [Study script](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/scripts/work_ticket_study.py>) |

### Acceptance checklist

| Plan item | What the existing evidence establishes | What remains open |
| --- | --- | --- |
| Context fixtures and installed operation | The pilot included Markdown, Python, TS/TSX and a deliberately included git-ignored source. Deterministic fixtures retain original text on Python parse failure, record a missing required file and block both `.env` and a path escape. There is a separate installed-wheel smoke. [Service fixtures](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/tests/test_work_service.py>) · [Package smoke](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-work-ticket-mcp-assessment/README.md>) | Separate roots exercised in one native request, explicit dirty-versus-approved revision coverage and an installed run with ToolSet deliberately unavailable lack matching receipts in this review. The partial-anchor fixture is addressed below. |
| Research with counterevidence, exact locators and independent review | In the designated three-run series, run 1 failed the exact-quote check. The takeover attributes this to a newline replaced with a space. Runs 2 and 3 passed six-source coverage and Oracle review. Run 3 used a repair round. [Takeover demonstration table](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-work-ticket-takeover/README.md>) | **2/3 against a 3/3 requirement.** Both successful receipts have empty counterevidence lists for all six sources, leaving that requirement unverified. The 39-run diagnosis counts all pilot attempts. [Run 2 receipt](<file:///G:/Librarian-work/work-ticket-pilot-20261204/demos/research-2-work_1d88b06d2f695b6f2c7518a4.json>) · [Run 3 receipt](<file:///G:/Librarian-work/work-ticket-pilot-20261204/demos/research-3-work_d1f691fb1e098d2ce36c6866.json>) |
| Development delivery and scope | A final run produced a verified candidate, another landed by fast-forward, and a moved target blocked landing while retaining the candidate. The recorded check environment and protected tests were part of the package. [Demo package and checks](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/scripts/work_ticket_demo.py>) | A verified change to multiple authorized files and a measured comparison of routine tier-0 intervention remain unverified. One final pass per case gives limited evidence about repeatability. |
| Recovery and authority | The next table scores each requested boundary, including the route-change case from the first plan. | Duplicate local application and false completion across every crash boundary remain open. |
| Regression checks | The saved closeout JUnit contains ticket, commission, workflow, delegation, controller, Oracle, invocation and work-service tests. It records 3,473 passes, three skips and zero failures or errors. The takeover separately records seven green hosted CI jobs at `aaf81e4`. [Local JUnit](<file:///G:/Librarian-work/adapter-closeout-full-20261204.xml>) · [[Interrupted adapter work - review and test closeout]] | The two records cover different revisions. The suite result provides regression evidence for the cases it actually contains. |

### Recovery and authority by interruption point

The saved live restart stopped the Core **after the research worker's provider attempt had settled**, while the ticket was still active. The same worker attempt and call ID survived takeover with the same $0.00082853 charge. Only Oracle review added a call. The demo driver explicitly waits for the settled state before killing the process. [Restart receipt](<file:///G:/Librarian-work/work-ticket-pilot-20261204/demos/restart-work_54240b46c085ae2b688aad09.json>) · [Driver, restart scenario](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/scripts/work_ticket_demo.py>)

| Requested case | Assessment | Evidence and limit |
| --- | --- | --- |
| Interruption before dispatch | **Exact crash unverified** | Rebuilding the derived index leaves execution idle, and a commission ceiling can stop dispatch before any provider call. Neither fixture kills a Core between admission and send. |
| Interruption during uncertain provider delivery | **Simulated uncertainty. Live boundary unverified.** | Unknown cost and uncertain 5xx fixtures retain the reservation and require fresh headroom for retry. The live restart receipt covers the later settled-result boundary. |
| Interruption after checks | **Exact crash unverified** | A development MCP fixture reconstructs the service after scripted rate-limit responses. It does not interrupt a verified candidate between successful checks and recording the outcome. |
| Interruption during landing | **Exact crash unverified** | Dirty-target, moved-target and fast-forward checks protect normal landing. A crash between the Git update and the ticket ledger entry still needs a receipt showing reconciliation without a second application or false completion. |
| Duplicate request across reconnect | **Exercised through MCP** | Repeating creation in a new transport session returns the original ticket. In that new session the test also repeats approval after completion and observes one research worker call in total. |
| Stale approval | **Exercised through MCP** | Revising a completed ticket returns it to planning, clears approval and result, and causes the earlier approval request to be refused. |
| Revocation | **Commission guard tested. Active-ticket boundary open.** | Generic commission tests revoke a grant and refuse further use. An approved executing ticket crossing revocation and restart has no matching demonstration here. |
| Exhausted budget | **Tested on the ticket invocation path** | The commission ceiling prevents an unaffordable call. An uncertain reservation continues to consume headroom. The separate Doctor R6 assessment above identifies remaining call paths where the same bounds still require evidence. |
| Cancellation | **Tested before dispatch. Active interruption open.** | Cancelling a draft over MCP leaves the worker idle. Cancellation while a live provider call or local landing is in progress remains unverified. |
| Route changes | **Guard and fallback tested** | A model mismatch is recorded and excluded from reuse. A permitted fallback is recorded and a fallback that would break reviewer independence is skipped. An externally changed route across a live restart lacks a matching receipt. |
| Library isolation | **Scoped discovery and grant checks tested** | MCP discovery is library-scoped, and commission authorization rejects the wrong library. Cross-library replay of a ticket or artifact during recovery remains unverified. |

The named fixtures can be traced in the [work-service tests](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/tests/test_work_service.py>), [MCP ticket tests](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/tests/test_mcp_work.py>) and [commission tests](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/tests/test_commissions.py>).

### Two fixes named in the plan

- **Validate every required anchor — implemented in both inspected paths.** Native context assembly computes the difference between requested and supplied Geo anchor IDs and records a required gap for an incomplete packet. Plan dispatch checks each requested reference and raises `ANCHOR_OMITTED` before sending work to the Clerk. The focused test omits the only requested anchor. A packet returning one of two required anchors would exercise the precise partial-return case. [Native assembly](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/src/resource_librarian/work_context.py>) · [Dispatch check](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/src/resource_librarian/tools/plan_dispatch.py>) · [Missing-anchor test](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/tests/test_plan_dispatch.py>)
- **Remove fixed answer truncation — full answers preserved on the ticket path.** The helper stores the entire answer and provenance before returning a 4,000-character preview plus an `answer_reference`. Ticket synthesis and keyed plan dispatch reopen the reference. The ordinary non-ticket helper response still uses the preview. Artifact paging and durable helper findings have tests. An end-to-end assertion that the part beyond character 4,000 reaches the consumer is still unverified. [Helper output](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/src/resource_librarian/tools/delegate.py>) · [Keyed dispatch](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/src/resource_librarian/tools/plan_dispatch.py>) · [Ticket synthesis](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/src/resource_librarian/work_service.py>)

### Context assembly and the unrun efficiency study

| Advice | Assessment |
| --- | --- |
| Use a patch output mode and demonstrate both kinds of work | **Delivered in the pilot.** The development worker can return a versioned patch against a verified base. Candidate and local-landing demonstrations exist. The six-source research series exists with the 2/3 outcome above. |
| Make prepared context a separate deliverable | **Outstanding.** Ticket preparation assembles sources and records whether matching content and settings were reused. The review found no separately delivered, inspectable context package for the comparison that a recipient could evaluate on its own against the assignment, approved revision, locators and omissions. |
| Measure better context, reduced supervision and output format separately | **Unmeasured.** The demonstrations combine changes to preparation, supervision and the worker's output contract. They cannot attribute a change in effort to any one of the three. The four proposed study conditions compare working arrangements. They do not independently vary patch versus whole-file output. |
| Count the full cost per accepted task | **Study planned and unrun.** Three research and three development workloads × four conditions (direct, interactive delegation, cold prepared context, reused context) × three repeats gives 72 workload runs plus Oracle checks. The planned accounting includes discovery, failed selections, assembly and verification, reuse, calls and rounds, repairs, review, integration, elapsed time and tier-0 effort alongside quality and source coverage. Keep unmetered effort visible. The pilot's $0.643 was provider spend for qualification and demos. Whole-workflow cost and savings remain unknown. |

The original advice specifies the separate deliverable and the three variables. The approved plan supplies the study design. The takeover identifies the study as unrun. [Context-assembly advice, lines 665–735, and study design, lines 1781–1789](obsidian://open?path=D%3A%2FLibrarian_V2%2Fdocs%2FDevelopment%20transcripts%2F%23%20orchestration%20Librarian%20V2%20-%20chatgpt%20transcript%206.txt) · [Study plan and summary script](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/scripts/work_ticket_study.py>) · [Pilot accounting](<file:///G:/Librarian-work/codex-adapter-closeout-20261204/reports/2026-12-04-work-ticket-takeover/README.md>)

## Wider system plans: what this report can and cannot close

| Area | Assessment |
| --- | --- |
| Native context, ticket execution and research/development reliability | [[#Ticket service against its five increments]] and [[#Recovery and authority by interruption point]] give the evidence and outstanding gates for each increment. |
| Tier-0 efficiency | [[#Context assembly and the unrun efficiency study]] tracks the separate deliverable, comparisons and cost accounting. |
| December Lead-agent plan K/L tasks | The seven packages do not close every K1–K6/L1–L10 acceptance gate. The named `dev.tests_passed`/`dev.typecheck_clean` verifiers and `/api/sandbox/landing` route were not found under those names in the inspected source. Pursuit/weekly-review machinery exists, but that alone is not the L10 dogfood result. Keep unlinked task cards unverified, not automatically complete. |
| Moved files and source continuity | The Parallax package proposes a cross-library relocation repair; this review does not execute it or assert that old missing-path counts are current. |
| Corpus quality and topical organization | Better model routing does not supply missing Frank/AX210 evidence or close the older topic/bootstrap/regrouping requirements. Those require their own corpus and acceptance work. |
| Documentation coverage | 75-model selection is complete against its saved list. The 48 new model stubs are not 48 accepted behavioral records, trained adapters or approved role assignments. Non-text API documentation is outside the expansion. |
| Release and operations | Branch integration, current runtime identity, live reliability and financial bounds remain separate gates. CI for main `0381e25` failed one timing-sensitive Python 3.11 test; six other jobs passed. The review replaces the flaky wall-clock test with a deterministic clock and records its own new verification separately. |

A useful next checkpoint is therefore **safe, attributable autonomous execution**:
finish R6's runtime bounds and independent review path, reconcile the named plan
cards with pinned acceptance evidence, and then measure repeated research/development
tasks. Further UI polish does not substitute for those closures. Back to
[[Librarian History - 2026-12]].
