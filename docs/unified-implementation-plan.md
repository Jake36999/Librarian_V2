# Librarian V2 unified implementation plan

**Status:** Living sequencing authority; partially implemented. The progress
log in §19 is the source-backed delivery record.
**Version:** 1.2.1
**Prepared:** 2026-10-24. Amended the same day after source checks of v1.0
and v1.1, including the blind-spot verification ([archived: `reports/2026-10-24-architecture-blindspot-verification.md`](ARCHIVED.md)).
§16 records the v1.1 changes and §17 the v1.2 changes; §18 is the ordered
list of first tasks.
**Scope:** All remaining V2 implementation work identified across the original
remediation plan, the 2026-10-23 system review, the model-adapter work, the
AuditedEngagement specification, the two 2026-10-24 reviews, and current
source inspection.

**Current work (2026-11-04):** remaining work follows the adopted master
finalization queue in [§10.2](#102-master-finalization-queue-adopted-2026-11-04).
Earlier sequencing below is kept as history.

**Shared references:** [terminology](terminology.md) defines product and
delivery terms used here. The [regression manifest](regression-manifest.md)
records the checkout, command, fixture class, and expected invariant for each
work packet.

## 1. Executive decision

Librarian V2 does not need another broad architecture phase. It needs a
disciplined delivery sequence that closes the known runtime and configuration
boundaries before adding new control-plane abstractions.

The implementation order is:

~~~text
trustworthy baseline
  -> Core lifecycle and state P0s
  -> canonical route and configuration truth
  -> parallel prerequisites:
       safe existing-directory adoption
       real model request shaping and durable route evidence
  -> session-based long-horizon state and Tier A verification
  -> evidence-gated Tier B, trust propagation, and derived graph work
  -> release qualification and Windows acceptance
~~~

The plan deliberately changes the earlier direction in four places:

1. **AuditedEngagement reuses Session infrastructure.** It becomes a bounded
   Session purpose with typed events and a Core-owned append path. It does not
   create a competing event store, replay system, or generic orchestration
   framework.
2. **Model adapters become real protocol adapters before more registry
   infrastructure is added.** Rendering and parsing move behind trusted
   first-party adapters. Declarative expectation records select reviewed enums;
   they never carry templates or executable prompt logic.
3. **Research work is first-class even when it cannot auto-complete.**
   Externalized state, resumability, staged partial closure, and Tier A
   integrity land before authoritative closure or a costly LLM audit.
4. **Old “complete” claims are corrected before release work proceeds.**
   Existing systems may be implemented, partial, planned, or externally
   blocked. A design document alone is never completion evidence.

This document supersedes the sequencing portions of:

- docs/release-implementation-queue.md;
- the recommended order in reports/2026-10-23-system-attention-deployment-and-runtime-review.md;
- Phases A–F of docs/audited-engagement-harness.md; and
- Phases A–E of docs/model-invocation-architecture.md.

Those documents remain the detailed requirements sources. Their status headers
and cross-links were reconciled by BASE-03; later task-specific changes must
keep them consistent with this plan and the regression manifest.

## 2. Evidence, current baseline, and planning rules

### 2.1 Evidence at plan creation (2026-10-24)

This table is the source-inspection baseline that informed the plan. It is not
the live delivery status; consult §19 and the regression manifest for later
implementation evidence.

| Area | Current evidence | Planning consequence |
| --- | --- | --- |
| Host process liveness | host.py, coordination.py, and cli.py still use os.kill(pid, 0). On Windows (Python 3.11.3) it reports an **exited** child as alive while a handle to it is held, so stop waits the full 15 s. The skip in the real-child test is **not** sandbox PID virtualisation. Under the repository venv, `.venv\Scripts\python.exe` is a redirector that starts the base interpreter as a child: Popen PID 1748 vs Core PID 38624, measured on the owner's host. The guard `_child_pid_is_reliable` therefore skips exactly the launch path `Librarian.bat` and the Host use. With the base interpreter the test runs and fails (`test_host_lifecycle.py:95`). | Release blocker. The lifecycle test must exercise the venv-redirector launch path rather than skip it (CORE-02). It can be closed on the owner's Windows host today. |
| Test provenance | Bare system Python imports D:\Resource-Library\.v2. The repository virtual environment imports D:\Librarian_V2\src. | Only repository-venv or source-identity-checked results are valid release evidence. |
| SQLite ownership | IndexService and routed helpers exist, but 41 current direct engine_for calls remain in tool-serving paths. | Add a targeted AST guard, migrate callers in bounded batches, then stress test. Do not claim one-owner SQLite until all serving paths are covered. |
| Route truth | Profiles constrain legacy tiers but do not bind roles to an exact route. Readiness is not per role, unknown tool support is coerced to false, and lead selection can replace Scribe/Clerk positions. | Close configuration truth before growing route qualifications or assigning long-horizon roles. |
| Adapter pack hardening | Per-record hashing, strict recursive pack validation, visible load status, and unique synthetic call IDs are already present in the current working tree. | Preserve and test this work; do not schedule duplicate repairs. |
| Adapter behavior | Providers still render and parse all requests. Usage, request metadata, and reasoning continuation are dropped. Clerk and OCR retain bypass transports. | The next adapter work must change real request/render/parse behavior while preserving legacy fixtures. |
| Session foundation | session.py supplies append-only hash-chained replay, phases, budgets, and questions, but appends outside VaultWriter. | Reuse its event/replay model after introducing a Core-owned session-event append seam. |
| Adoption | Create/Adopt/Attach and a content-root contract do not exist yet. | Do not feed arbitrary existing document trees into model/harness context as if they were Librarian notes. |
| MCP server process | `mcp_server.serve` forwards MCP calls to the active Core; the Core applies the constrained caller context and broker policy. The MCP process does not open vault state directly. The earlier direct-vault finding below is superseded by the implemented CORE-04A contract and its MCP proxy tests. | Preserve the Core-proxy boundary and its regression tests (`tests/test_mcp.py`, `tests/test_mcp_library.py`). Do not reintroduce a direct-vault fallback. |
| Writer preconditions | `VaultWriter` enforces a compare-and-swap precondition (`coordination.py:582-594`), but no caller in `src/` passes one. | After a document lease's quiet window, or for edits made without the plugin, an agent's read-modify-write silently overwrites human edits. **CORE-05.** |
| Interrupted writes | The writer records each operation before mutating and again after, but nothing reconciles start-only records at startup. | Multi-target operations (for example promotion) can be left half-applied without notice. **CORE-06.** |
| Shutdown and walk streaming | Turns already run on a background thread, with sequence-stamped SSE, `?since=` replay, client reconnect, and cooperative cancel. But `close_runtime` never cancels the active turn (`app.py:384-400`). Cancel cannot interrupt an in-flight provider call (up to the host timeout, default 120 s). Replay is an in-memory 500-event buffer (`app.py:97`). | Covered by CORE-02, CORE-07, and ADAPT-04. Do not rebuild the job/streaming model. |
| External-edit detection | `VaultWatcher` already polls `(mtime_ns, size)` of all visible Markdown every 0.35 s and treats deletions as edits; `Index.refresh()` re-reads changed files on every routed read. | Scope the watcher before large adopted trees (DEPLOY-02); feed external edits to sessions (HARNESS-02). |
| Tool surface and prompt cost | App turns are bundled (at most 12 tools; the helper uses `HELPER_TOOLS`). A bare `Loop` without `use_tool_bundles` offers all 130 tools (16,921 schema tokens). A first bundled turn is about 1,358 system-prompt tokens plus 1,241 schema tokens. History is already compacted: the last 6 results go whole, older ones are cut to 700 characters. | Make bundles the default and add handles for oversized results (ADAPT-11). Cache-stable ordering (ADAPT-09). |
| Service transports | OCR (`ocr.py:59-61`) and `api:local` embeddings (`embed.py:101-137`) use their own transports and bypass `HostLimiter`. STT and TTS are DeepInfra-only. | ADAPT-06. |
| Reasoning replay | DeepSeek's thinking-mode documentation requires `reasoning_content` to be passed back after a tool call (HTTP 400 otherwise); `providers.py` always drops it. DeepSeek V4.1 Flash is a reviewed lead route. | ADAPT-01 and ADAPT-07 test this route first. |
| Verified local regression | The repository venv ran test_host_lifecycle.py, test_model_invocation.py, and test_qualification_jobs.py: 33 passed, 1 skipped, and the skip is the launcher issue above. A full-suite run on the owner's host (base interpreter with `PYTHONPATH=src`) gave 891 passed, 1 skipped, 1 failed (Host stop). | A narrow baseline, not a release sign-off. BASE-05 records the full suite under the repository venv. |

### 2.2 Planning-status vocabulary

Every planned or existing item must have exactly one delivery status:

| Status | Meaning |
| --- | --- |
| implemented | Source code and focused deterministic tests exist. It may still need system or release evidence. |
| partial | Some code exists, but a stated invariant, integration path, or acceptance test is missing. |
| planned | Specification or review exists; no accepted implementation is claimed. |
| blocked externally | Completion needs approved provider budget, protected signing material, or a real target environment. |
| retired | Explicitly not part of V2. |

The words ready, qualified, verified, and complete retain their existing
product meanings and must not be substituted for these delivery statuses.

### 2.3 Non-negotiable delivery rules

- Run every test through the repository virtual environment or an explicit
  source-identity guard. Bare pytest is not release evidence.
- Do not reset, discard, or overwrite the existing dirty worktree. First
  inventory and separate the service/adapter foundation from subsequent work.
- Do not commit pre-existing or other-contributor changes merely to make a
  baseline. Prepare reviewable commit groups, then commit only groups whose
  ownership and maintainer approval are explicit.
- Every task has one bounded behavior change, explicit files/ownership,
  deterministic tests, a documentation/status update where needed, and an
  independently reviewed result.
- No task may silently broaden a role, route, tool, write root, vault access,
  provider parameter, or model-failover authority.
- A model-proposed code change is not accepted until a deterministic regression
  suite and a different reviewer validate it.
- Work that needs a provider call is budgeted and opt-in. L0 fixtures must
  cover the normal development loop.
- A task can be split further if its changed files cross more than one
  authority boundary or if its tests cannot state a single failure mode.

## 3. Task sizing and delegation model

### 3.1 Task sizes

| Size | Intended scope | Typical completion evidence |
| --- | --- | --- |
| Small | One isolated behavior, normally one to three modules plus focused tests. | A regression test reproduces the old fault and proves the new behavior. |
| Medium | One coherent boundary change, normally three to ten modules, migration/test fixtures, and one documentation update. | Unit, integration, compatibility, and failure-path tests demonstrate the boundary. |
| Experimental medium | A medium task with an explicit measurement or kill criterion. | A recorded comparison determines whether it advances, remains opt-in, or is removed. |

No task below is intentionally larger than medium. If it grows beyond that
definition, it must be split before implementation.

### 3.2 Candidate development delegation lanes

These assignments concern development work packets, not Librarian runtime role
selection. They are hypotheses about useful specialization, not claims that any
listed route is already qualified for every product role.

| Lane | Candidate primary | Independent reviewer | Best-fit work |
| --- | --- | --- | --- |
| Core and state | zai-org/GLM-5.3 | Qwen/Qwen3.5-397B-A17B | Cross-file Core refactors, route bindings, session integration, lifecycle and test design. |
| Protocol and model behavior | deepseek-ai/DeepSeek-V4-Pro | zai-org/GLM-5.3 | Adapter render/parse, continuation behavior, protocol fixtures, route evidence, and DeepSeek-specific expectation review. |
| Adoption and corpus safety | Qwen/Qwen3.5-397B-A17B | zai-org/GLM-5.3 | Create/Adopt/Attach, workspace-document indexing, dedupe fixtures, structural context, and UX/state documentation. |
| Cross-cutting review | Rotate the non-primary model | Human maintainer | Diff review, test-gap review, source/documentation consistency, and regression interpretation. |

DeepSeek-V4-Pro MUST NOT be the sole authority for DeepSeek-specific behavior.
Its changes require provider documentation, deterministic fixtures, and a
different reviewer. The same independence rule applies to every listed model.

**Execution environment.** A delegated or sandboxed agent may not be able to
run the Windows lifecycle path. Any task that touches `host.py`,
`coordination.py`, `connection.py`, `cli.py`, `mcp_server.py`, or the writer is
accepted only after the full suite has run under the repository venv on the
owner's Windows host, with the real-child Host test executing rather than
skipped.

### 3.3 Work-packet contract

Every delegated packet must specify:

~~~text
task ID and one-sentence objective
allowed files and forbidden files
existing behavior to preserve
exact test command using the repository virtual environment
expected failure before the patch
acceptance tests after the patch
documentation/status consequence
primary model, reviewer model, and human merge owner
provider/network budget, if any
~~~

Agents must not bundle unrelated refactors, reformat unrelated files, edit
release records, publish artifacts, use user credentials, or change model
assignments without a task-specific checkpoint.

### 3.4 Development delegation tooling (DELEG)

`DELEG-xx` rows cover the tooling the developing agents use to delegate to
DeepInfra. They are development tooling, not Librarian runtime roles, and they
create no second qualification authority. Candidate rows and their evidence
are in the agent-workflow sprint ([archived: `reports/2026-10-28-agent-workflow-sprint/10-final-report.md`](ARCHIVED.md))
(§7 there); a row is adopted only when it appears here.

| ID | Size | Status | Done when |
| --- | --- | --- | --- |
| DELEG-01 | Small | implemented | One schema-2 ledger with named budget pools; transport state (started, completed, failed, uncertain) separate from acceptance; an identical request is refused while an earlier one is in flight or unreconciled; an interrupted call keeps its reserve; a definite provider rejection costs nothing; a truncated reply exits 3; the exact request and raw response are kept beside each receipt; rate cards are checked against the live listing; stray spend records are imported. |
| DELEG-03 | Small | implemented | Packet lint, a runner gate and a pre-landing diff-scope guard. **Lint:** drafter and reviewer from different model families; checks under the repository venv; the owner-host gate for §3.2 files; protected targets never writable. **Runner gate (`--work-package`):** a refused package, an export outside its targets, or a mismatched pool or task stops before any paid call; the package sets the task budget and call limit; the receipt records the package hash and its §3.3 conformance (M9). **Guard (`scripts/check_diff_scope.py`):** refuses out-of-scope, forbidden or protected files, deletions, renames, binaries, and test edits that remove a test, reduce assertions or add a skip. Positive and negative git fixtures. |
| DELEG-06 | Experimental medium | pilot built | `scripts/delegation_controller.py` admits a package, checks the base and environment, works in a detached worktree, confirms the before-state, asks the worker for whole files, runs the scope guard and every declared check itself, allows at most two repair rounds, commits the candidate and writes the completion record. The first live pilot was accepted in one round and landed (`9a37a34`, `6e7af59`). **Still open:** the kill criterion and the go/narrow/stop decision need E2', the three-arm comparison of lead effort. E2' Stage A0 ran on 2026-10-29: arm C cost the lead 2.5 times the direct effort (mean R), so the result is stop for small refactors (report ([archived: `reports/2026-10-29-e2-prime-a0/README.md`](ARCHIVED.md))). |
| DELEG-11 | Small | implemented | The [work-package contract](delegation-work-package.md) covers four boundaries: admission, worker ownership, evidence-bearing completion, and escalation with resumption. It comes with a JSON schema and a checker for the rules that span fields. Every §3.3 field maps to a contract field (tested). ADAPT-05 is filled in as a worked example that validates and whose protected fixture hashes verify against `b242d8b`. The remaining acceptance step, a Claude session and a Codex session each completing the form unaided for a new task, happens on the first DELEG-03/06 pilot task. |

Every agent calls the same runner and ledger:

~~~text
.venv/Scripts/python.exe scripts/delegate_deepinfra.py --pool <claude|shared|...>
    --total-budget-usd <pool budget> --agent <name> --task <label>
    [--task-id <plan task>] [--role drafter|reviewer|critic|mapper|builder|reader|probe|canary|other]
    [--parent-run <run_id>] --model <id> --instruction-file <brief> [--file <repo path> ...]
.venv/Scripts/python.exe scripts/delegate_ledger.py summary | accept | reconcile | check-prices
~~~

## 4. Critical-path gates

~~~text
G0  Baseline is attributable and documentation is honest.
G1  Core lifecycle, single-Core vault access for every client (Browser,
    Obsidian, CLI, MCP), write preconditions, and SQLite ownership are enforced.
G2  Route/slot selection is canonical and UI truth matches runtime truth.
G3  Existing documentation roots can be safely adopted or attached.
G4  Adapter requests are shaped by trusted code and route evidence is durable.
G5  Session-backed externalized long-horizon state and Tier A work correctly.
G6  Optional Tier B, trust propagation, and derived graph work clear evidence gates.
G7  Frozen source passes release, Windows, adapter, and rollback acceptance.
~~~

| Gate | Blocks | Does not block |
| --- | --- | --- |
| G0 | Any claim based on an ambiguous checkout or undocumented worktree state. | Read-only design/review work. |
| G1 | Mutation-capable harness work, stable desktop release, and multi-client claims. | Isolated adapter fixture work with no vault mutation. |
| G2 | Role-specific qualification, cohort growth, accurate model picker behavior, and harness role mapping. | Transport-neutral adapter metadata work. |
| G3 | Using adopted external documents as writable/harness context. | Existing Librarian-vault research. |
| G4 | Enabling model-specific behavior or making reliability claims beyond L0/basic L1. | Conservative provider-default use. |
| G5 | Default Tier B audit, authoritative long-horizon completion, and policy learning from harness results. | Standard research and staged partial work. |
| G6 | Stable release claims for optional advanced features. | Release of a conservative Core if those features remain explicitly unavailable. |
| G7 | Publication. | Internal development and approved evaluation. |

## 5. Wave 0 — establish an attributable baseline

BASE-01 and BASE-02 establish the attributable execution baseline and must
finish before behavior-changing work starts. BASE-03 through BASE-05 may run
in parallel with an explicitly isolated behavior task after BASE-02; they must
finish before their respective documentation, static-guard, or release gates.

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| BASE-01 | Small | Inventory the dirty worktree. Separate the existing service/STT/adapter foundation into coherent reviewable change groups without resetting or losing any user work. | None | Core and state | A manifest lists each changed/new file, intended feature, owner, tests, and whether it is baseline or later work. Reviewable commit groups are prepared; a pre-existing group is committed only with explicit ownership and maintainer approval. This includes the 2026-10-24 pack-hardening and synthetic-ID fixes and the four review reports. |
| BASE-02 | Small | Add a source-identity preflight to developer/test paths and Doctor. It reports executable path, imported package path, repository root, and rejects or warns on the stale sibling checkout. | BASE-01 | Core and state | The repository venv succeeds, and its redirector-to-base-interpreter launch is recognised as the repository interpreter. A fixture that imports the stale `D:\Resource-Library\.v2` checkout is detected with an actionable message. |
| BASE-03 | Small | Reconcile implementation-status headers and sequencing references in the release queue, adapter docs, registry docs, and harness spec. Add links to this plan. | BASE-01 | Adoption and corpus safety | Every affected document uses the status vocabulary from section 2.2 and no document says all V2 implementation is complete. |
| BASE-04 | Small | Define one shared vocabulary table for roles, slots, qualification levels, behavior states, work budgets, session outcomes, execution outcomes, and audit outcomes. | BASE-03 | Core and state | The table is referenced by implementation docs; ambiguous terms such as Helper, screened, and round are removed or defined. |
| BASE-05 | Small | Create a task-level regression manifest that records command, environment identity, fixture category, and expected state for every later task. | BASE-02 | Core and state | CI/local documentation runs the same commands; a review can identify which checkout produced each result. |

## 6. Wave 1 — close the Core runtime and configuration blockers

### 6.1 Host lifecycle and process identity

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| CORE-01 | Medium | Introduce one platform-aware process-identity helper and persist a process-instance identity with every connection/lease record. On Windows it checks an opened process handle/creation-time identity rather than `os.kill(pid, 0)`; on other supported systems it uses safe platform behavior. Replace duplicated liveness logic in host.py, coordination.py, and cli.py. | BASE-02 | Core and state | Unit tests cover live, exited-but-handle-held, inaccessible, reused-PID, invalid PID, and a stale record whose PID was recycled. No production liveness check calls `os.kill(pid, 0)` directly. The published Core PID remains the connection record's authority, including through the venv redirector. |
| CORE-02A | Medium | Add an explicit Host shutdown phase record: admission closed, active chat turns and queued actions cancelled/parked, writer drained, index closed, lease released, process exited or forced. `close_runtime` must stop admitting work and park state before closing shared resources; today it only flushes the writer (`app.py:384-400`). Preserve the existing published-Core-PID adoption and replace `_child_pid_is_reliable` so the real-child test runs under the repository venv redirector. Until ADAPT-04B makes provider calls abortable, report the provider-active stop bound as the host timeout rather than promising a figure. | CORE-01 | Core and state | Tests cover idle, provider-active, writer-busy, queued action, force-stop, and stale lease cleanup. The real-child test executes under the repository venv redirector and passes on the owner's Windows host. |
| CORE-03 | Medium | Define a Context-owned, Core-owned session-event append sink. Migrate session append callers in loop, broker, app, intake, pace, staging, and session tools while retaining an explicit offline/direct compatibility mode for non-Core tooling. The sink preserves session hash chaining and sends Core events through writer authority. | CORE-01 | Core and state | Existing session replay and hash verification remain byte-compatible for migrated fixtures; concurrent event/write ordering and direct-mode compatibility are tested. |
| CORE-02B | Small | Add a durable interruption checkpoint after the session-event sink exists. Define a folded parked/interrupted Session state, append it through CORE-03 before drain, and expose a resume action. | CORE-02A, CORE-03 | Core and state | An interrupted active session reopens as parked/interrupted with its last committed work intact; no synthetic event is ignored by `Session.apply()`. |
| CORE-04A | Medium | **MCP constrained Core RPC.** `mcp_server.py` never constructs a Vault, Registry, SQLite connection, writer, or read-only direct mode. It discovers a compatible live Core using CORE-01 identity and proxies every vault operation through a dedicated authenticated Core RPC that preserves `caller_kind=mcp`, constrained tier/role, connection session, and broker authority. It must not reuse `/api/tool/<name>` or `cli._call_active_core`, which represents a human `curate` call. If no Core is available, it returns `CORE_REQUIRED` rather than falling back to direct vault access. | CORE-01, CORE-02A | Core and state | With a running Core, MCP writes go through the Core writer, honour an Obsidian dirty-note lease, and produce a write-conflict checkpoint. A curate-only tool attempted through MCP is refused. A recorded-but-unreachable Core and absent Core both refuse safely. Cowork session, phase, and budget behaviour is unchanged. |
| CORE-04B | Medium | **Managed MCP bootstrap.** Add the optional no-Core path only through the same Host/Core bootstrap used by the desktop product, wait for its published compatible connection record, then use CORE-04A's constrained RPC. It never starts a second mutable owner and never exposes direct state access. | CORE-04A, CORE-02B | Core and state | MCP starts or attaches one coordinated Core, then proxies; startup failure leaves no lease/process orphan and returns an actionable refusal. |
| CORE-05A | Medium | Define `WriteIntent` target resolution and opaque revision tokens for replace-existing writes. A token is bound to vault, canonical target, caller/session, and observed fingerprint; it is never a raw fingerprint or transferable handle. Inventory promotion/staging paths and declare their actual write targets before claiming CAS coverage. | CORE-03 | Core and state | Every selected replace-existing write schema accepts only its appropriate revision token; new-file writes remain token-free; unresolved/multi-target operations are explicitly refused or declared before mutation. |
| CORE-05B | Medium | **Revision preconditions.** Apply CORE-05A's resolved targets and revision tokens to `edit_note`, `write_note`, `update_project`, and the selected promotion paths, passing preconditions to `VaultWriter.submit(...)`. A stale revision or watcher-observed external edit creates a write-conflict checkpoint instead of overwriting. | CORE-05A | Core and state | An external edit between read and write raises `PreconditionChangedError` and creates a conflict checkpoint. New-file writes are unaffected; source-reading tokens cannot authorize an unrelated Markdown write. |
| CORE-06 | Small | **Interrupted-operation reconciliation.** After acquiring the vault lease and before mutation admission, scan the writer's operation log for start records without a finish record. Use an idempotent dedicated recovery checkpoint/disposition keyed by operation ID, caller, and target set; record empty-target cases. Nothing is auto-repaired. | CORE-02B, CORE-05A | Core and state | A crash fixture between multi-target steps produces one stable non-mutating recovery checkpoint on next start, not a new duplicate on every restart. |
| CORE-07 | Small | **Epoch-aware stream resynchronization.** Keep the Hub deliberately ephemeral. When `?since=` is before the retained window or belongs to a prior Core epoch, `/api/events` emits `resync_required` with the current epoch and canonical session/state snapshot or reattach instructions; it does not pretend session logs reproduce arbitrary global SSE events. | CORE-03 | Core and state | A reconnect after 600 events and one after a restart receives one deterministic resync signal and can restore the current state without duplicate tool/action execution. |

CORE-03 is intentionally early because both durable adapter tracing and
AuditedEngagement need it. It does not yet introduce an AuditedEngagement
purpose.

### 6.2 SQLite ownership

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| INDEX-01 | Small | Add an AST/static architecture test with a narrow documented allowlist. It rejects direct Index or engine_for construction in Core-serving tool paths outside IndexService compatibility code. | BASE-05 | Core and state | The test identifies the current direct callers and prevents newly introduced ones without blocking legitimate offline/migration code. |
| INDEX-02 | Medium | Migrate the first behaviorally coherent batch of direct engine_for callers to with_engine or with_index, keeping transaction and error behavior unchanged. | INDEX-01 | Core and state | The batch's unit and integration tests pass; no call in the selected modules remains on the allowlist. |
| INDEX-03 | Medium | Migrate the next bounded batch of serving tools, selected by shared target domain rather than line count. Most remaining callers hand an Engine to a domain function that also calls the clerk or the network (`taxonomy.propose`, `scout.sweep`, `ranking.benchmark`). Such calls can neither run whole on the index worker nor take the engine out of it, so first add an engine proxy that runs each engine call on the IndexService worker. Never use `with_engine(ctx, lambda e: e)`. | INDEX-02 | Core and state | The AST allowlist shrinks and the selected workflows preserve output/approval semantics. |
| INDEX-04 | Medium | Migrate remaining serving paths, remove the runtime direct fallback where Core is active, and document any intentionally offline-only exceptions. | INDEX-03 | Core and state | The static guard is green with no serving-path exceptions; offline tooling has an explicit non-Core mode. |
| INDEX-05 | Medium | Add Windows-oriented concurrent read/write/WAL stress fixtures for browser, Obsidian, Cowork, agent, refresh, checkpoint, and writer activity. | INDEX-04, CORE-02 | Core and state | No SQLITE_BUSY, cross-thread use, lost write, or false lease state occurs under repeated stress; checkpoints occur only through IndexService. |

### 6.3 Canonical roles, routes, and picker truth

Quick user-visible correctness fixes should land before the larger binding
migration. They must preserve the existing three-position UX.

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| ROUTE-01 | Small | Change lead selection to patch only the Lead assignment. Preserve Scribe and Clerk assignments and legacy tier order. | BASE-02 | Core and state | Migrate → choose a lead → save → reopen retains all three positions. |
| ROUTE-02 | Small | Normalize seeded-host aliases once at the host-registry boundary and render capability state as supported, unsupported, or unknown. | ROUTE-01 | Core and state | A migrated preset route remains visibly selected; unknown tool support is selectable as experimental rather than rendered false. |
| ROUTE-03 | Medium | Add a canonical vault-scoped RoleRouteBinding: role/slot → host → exact model → expectation record → adapter → qualification. Legacy tiers become a read/write compatibility projection. | ROUTE-01, ROUTE-02 | Core and state | Lead, Scribe, Clerk, research_helper, OCR, TTS, STT, and embeddings resolve one canonical binding; no path chooses an unrelated tier secretly. |
| ROUTE-04 | Medium | Make readiness, model tiles, selection APIs, migration, and save/reopen behavior role-specific and binding-driven. | ROUTE-03 | Core and state | Evidence qualified for Clerk never qualifies Lead; changing one slot cannot erase another; custom OpenAI-compatible host behavior is explicit per service slot. |
| ROUTE-05 | Small | Add cross-role route/qualification regression fixtures and a UI/API snapshot for the three-position picker plus service slots. | ROUTE-04 | Core and state | Tests prove selected role is the route that actually executes and that all readiness labels match the active binding. |

## 7. Wave 2 — make adapters change real requests safely

This wave may start transport-neutral work after G0, but it must not enable a
route-native behavior until G2 and the corresponding continuation probe pass.

### 7.1 Transport metadata and durable evidence

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| ADAPT-01 | Medium | Extend the neutral provider reply/envelope without breaking Provider.chat callers. Preserve observed model, finish reason, safe usage, request ID where available, and an ephemeral reasoning-continuation field. Detect "empty content with `finish_reason=length`" as a typed output-budget failure rather than an empty answer. | BASE-05 | Protocol and model behavior | Existing provider fixtures remain compatible; metadata is redacted. A fixture following DeepSeek's thinking-mode rule replays `reasoning_content` after a tool call, drops it on a non-tool turn, and never persists it. |
| ADAPT-02 | Small | Add a per-call observed-model identity verdict: matched, absent, mismatched, or not-applicable. | ADAPT-01, ROUTE-03 | Protocol and model behavior | A mismatch is a typed compatibility outcome, traceable and policy-gated rather than merely logged. |
| ADAPT-03 | Medium | Persist redacted model_request and model_response session events through CORE-03. Record plan/configuration hashes, route, adapter ABI, timing, retry/failure class, and available usage; exclude raw payloads, prompts, keys, and hidden reasoning. | CORE-03, ADAPT-01 | Protocol and model behavior | A resumed session contains durable non-secret route evidence and no sensitive sentinel leaks in serialization tests. |

### 7.2 Trusted render/parse adapters

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| ADAPT-04 | Medium | Extract OpenAI-compatible rendering/parsing from providers.py into a trusted OpenAIChatAdapter while leaving transport/authentication in Provider. | ADAPT-01 | Protocol and model behavior | Golden fixtures prove byte-identical request bodies and normalized replies for all current supported calls. |
| ADAPT-04B | Small | **Cancellable transport.** The provider transport accepts the turn's cancel event and honours it during a request (streaming, or bounded read timeouts with retry inside the deadline), so CORE-02A can stop a provider-active turn promptly. | ADAPT-04 | Protocol and model behavior | A cancel during a slow fake response returns a typed `cancelled` result within the stated bound; normal calls keep their current timeout semantics. |
| ADAPT-05 | Medium | Extract the Anthropic equivalent into AnthropicMessagesAdapter with the same legacy-compatibility standard. | ADAPT-04 | Protocol and model behavior | Existing Anthropic fixtures are byte-identical where semantics are unchanged; errors remain typed. |
| ADAPT-06 | Medium | Route Clerk chat and OCR chat calls through the invocation/transport boundary; remove the production runtime-is-none bypass while retaining explicit test fakes. OCR and `api:local` embedding calls also go through the per-host `HostLimiter`. A host can be marked `local`, so a background `embed.sync()` yields to an interactive turn on the same machine. | ADAPT-04, ADAPT-05, ROUTE-03 | Protocol and model behavior | A static test rejects direct chat-completions or embeddings URL construction outside approved transports; Clerk/OCR preserve their structured-output repair semantics; a local-host fixture shows chat, OCR, and embedding calls sharing one concurrency limit. |
| ADAPT-07 | Small | Extend L1 into a two-step tool continuation probe: tool proposal → tool result → final answer. Include model-identity result, tool-call ID uniqueness, and required replay behavior. The first budgeted run covers the two reviewed DeepInfra routes and records whether each returns `reasoning_content` in a tool loop. | ADAPT-01, ADAPT-04, ROUTE-04 | Protocol and model behavior | A route cannot become screened for tool work on a one-shot tool proposal alone. Both reviewed routes have a recorded continuation result. |

### 7.3 Dialect vocabulary and prompt boundary

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| ADAPT-08 | Medium | Implement dialect vocabulary v1 as first-party interpreted enums: reasoning replay policy, output headroom, tool-call-in-content detection, tool-schema compatibility, tool-result ID/shape constraints, and reviewed sampling profile. | ADAPT-04 through ADAPT-07 | Protocol and model behavior | Packs contain only strict declarative values; unsupported values fail closed; the two reviewed routes retain provider-default behavior until their exact expectation record and probe permit a change. |
| ADAPT-09 | Medium | Refactor prompt assembly into a stable provider-cacheable prefix plus volatile per-turn state. Move vault-derived and retrieved quotations out of the system instruction channel into clearly delimited lower-priority context. | ADAPT-04, ROUTE-04 | Protocol and model behavior | Prompt-injection fixtures prove retrieved text cannot act as a system instruction; cache/input-token and behavior measurements are recorded before a route-specific layout is enabled. |
| ADAPT-10 | Medium | Build an expectation-record authoring flow through existing staging: source/model card → proposed declarative record → human review → pack update. | ADAPT-08 | Adoption and corpus safety | Model-card claims remain provenance-linked, no executable/template field can enter a pack, and a rejected draft changes no route behavior. |
| ADAPT-11 | Small | **Tool surface default and oversized results.** `Loop` uses tool bundles by default, so a caller that forgets `use_tool_bundles` cannot expose the full 130-tool registry. Tool results above a size threshold (`read_source_file`, `get_note`, `search`) return a bounded projection plus a content-addressed handle for the full text, instead of up to 16,000 characters held for 6 steps. | ADAPT-09 | Protocol and model behavior | A bare-`Loop` fixture offers no more than the bundle cap. A 50,000-character read produces a bounded result whose full text stays retrievable by handle. Existing history-compaction tests still pass, and prompt-token measurements are recorded before and after. |

ADAPT-10 intentionally defers signed/sharded global pack distribution. The
current Core artifact is the controlled distribution boundary until there is a
real multi-deployment update need.

## 8. Wave 3 — existing-directory deployment and corpus safety

The first objective is safe adoption and searchable documents, not a knowledge
graph.

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| DEPLOY-01 | Medium | Implement a read-only Create / Adopt / Attach survey. Report canonical root identity, case rules, existing .librarian collision, Git/Obsidian presence, content/exclusion candidates, symlinks/junctions, Markdown file count (used to budget the watcher), and survey fingerprint. | BASE-04, INDEX-04 | Adoption and corpus safety | Survey itself writes nothing; unrelated .librarian is a hard stop rather than a reuse target. |
| DEPLOY-02 | Medium | Add compare-and-apply adoption with a versioned content-root manifest and CAS survey fingerprint. Default Adopt creates operational state only; Attach remains root read-only. `VaultWatcher` is scoped to the approved document roots, honours the manifest's excludes, and backs off on large trees; today it scans every visible Markdown file every 0.35 s. | DEPLOY-01, CORE-02 | Adoption and corpus safety | A changed tree invalidates the plan; adopted docs remain byte-identical except explicitly approved state files; no user documents are hidden beneath .librarian; a 20,000-file fixture tree keeps watcher CPU within a recorded budget while still detecting edits and deletions. |
| DEPLOY-03 | Small | Give unfrontmattered Markdown within an adopted root the virtual workspace_document identity and a dedicated search scope. | DEPLOY-02, INDEX-04 | Adoption and corpus safety | Existing project documentation is searchable to eligible agents without frontmatter rewrites or accidental source-shape assignment. |
| DEPLOY-04 | Medium | Implement dedupe layers one through four: canonical path/file identity, byte hash, normalized text hash, and logical external identity. | DEPLOY-02, DEPLOY-03 | Adoption and corpus safety | Obsidian move/rename retains document identity; exact and formatting-only duplicates are explainable; no automatic merge/delete occurs. |
| DEPLOY-05 | Medium, deferred | Add a disposable structural heading/block/link index and shallow explainable context fallback. | DEPLOY-04, G4 | Adoption and corpus safety | Malformed documents fall back to ordered blocks; derived edges never rewrite Markdown; evaluation proves value before graph-depth or semantic enrichment work begins. |

Near-duplicate LSH, community/centrality work, learned context selection, and
automatic semantic graph enrichment remain deferred until DEPLOY-05 has an
evidence-backed need.

## 9. Wave 4 — session-based long-horizon co-work

**Design direction:** the [long-horizon harness design](long-horizon-harness-design.md)
(2026-10-29, from the research in `reports/2026-10-29-long-horizon-harness-research/`)
refines this wave. The reconciled
[audited-engagement specification](audited-engagement-harness.md) keeps the
detailed contracts. This plan still controls scope, sequencing and gates.

### 9.1 Scope reduction

AuditedEngagement begins as **externalized state for partial research work**,
not as a new autonomous system that tries to certify research synthesis.

The first implementation reuses:

- session.py append-only chained events, replay, phases, budgets, and questions;
- VaultWriter via CORE-03 for durable ordering;
- staging.py as the promotion airlock;
- claim_run, quality, provenance arithmetic checks, schema checks, and existing
  L0 checks through a small verifier interface; and
- existing RolePolicy and ToolBundle machinery.

It does not initially implement a second event store, nine new record classes,
a generic behavior-tree framework, ranked tool selection, trust-zone
propagation, graph context, automatic promotion, or default LLM auditing.

### 9.2 Required role mapping

| Harness function | Existing product role | Authority |
| --- | --- | --- |
| Manager | Lead | Inference-only, no environment or mutation tools. |
| Executor for tool/mutation contracts | Lead | Existing bounded tool authority, narrowed by contract. |
| Executor for drafting-only contracts | Scribe | Draft/staging authority only; no promotion. |
| Tier B Auditor | Clerk | Consult/read-only authority. |
| Supporting research | research_helper | Read-only unless a stricter profile explicitly permits otherwise. |

Clerk MUST NOT become a mutation-capable Executor. The route map is a
projection of the canonical RoleRouteBinding, not a new family of roles.

### 9.3 Work packages

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| HARNESS-01 | Small | Amend the harness spec and related architecture docs to state Session reuse, the role mapping above, the writer-append requirement, and the intentionally deferred features. | BASE-03, CORE-03, ROUTE-04 | Core and state | No document proposes a parallel log/reducer; implementation status and terminology agree. |
| HARNESS-02 | Small | Define the minimal audited session event vocabulary: requirement, artifact, fact, question, contract, verifier result, reduction, and `external_edit`. The last is appended when a note the session read or targets changes outside the Core, fed from `VaultWatcher` and the CORE-05 fingerprints; it is what epoch invalidation will consume. Define outcome mappings among invocation, execution, audit, and session states. | HARNESS-01, BASE-04, CORE-05 | Core and state | A schema/replay fixture rejects invalid transitions and maps each result to one visible session outcome. An external edit to a session's target appears in its log. |
| HARNESS-03 | Medium | Add audited as a Session purpose with phases manage → preflight → execute → audit → reduce. Reuse phase budgets, question blocking, event replay, and CORE-03 append ownership. | HARNESS-02, ROUTE-04 | Core and state | A fixture resumes a paused audited session with the same state hash and never writes around VaultWriter. |
| HARNESS-04 | Medium | Implement a bounded Manager projection and capability manifest. It supplies active constraints, open/partial/stale requirements, latest verifier result per requirement, last N events, aggregate counts, eligible bundles, verifier IDs, approved roots, route availability, and remaining budget. | HARNESS-03, ROUTE-04 | Core and state | Projection size is token-bounded, older reports are references only, and a 50-round fixture remains bounded and deterministic. |
| HARNESS-05 | Small | Define closure validity and per-call authorization tables. Authoritative closure requires deterministic, test/solver, or evidence verification at exact/bounded strength; LLM-only assessment caps at partial. Add composition closure: calls that are each permitted within one contract must not combine into a prohibited outcome (for example, reading untrusted content and then writing outside the contract's targets). | HARNESS-02 | Core and state | Invalid verifier/strength/closure combinations are rejected before execution; each tool call validates path, operation class, size, and idempotency key; a prohibited two-call composition is refused. |
| HARNESS-06 | Medium | Ship externalized-state research rounds with **closure per research grain**. Grains with an existing deterministic verifier close authoritatively through Tier A, each with exact predicate wording ("the quote is present in evidence `<id>` at offset N", never "the claim is true"): intake (`EvidenceStore.verify`, a `quality.py` verdict); coverage (`dik.py` status, with "not examined" explicit); quote (`clerk.quoted`/`locate`); arithmetic (`provenance.py`); executable claim (`claim_run.py`); findability (`promote.py` step 5). Synthesis and interpretation stay `human_judgment` through staging. Include Tier A integrity over staging writes, a no-suitable-tool outcome, and post-filter bundle-count telemetry. Checkpoints let the person initiate (propose a constraint, request evidence) as well as approve. | HARNESS-03 through HARNESS-05 | Core and state | Research rounds resume, close verified grains with their exact predicate text, stage synthesis for human judgment, and never declare semantic completion. A test shows every checkpoint control changes state. The share of grains closed by Tier A is measured on real sessions, not asserted. |
| HARNESS-07 | Medium | Add mechanical authoritative closure for bounded operations: protected-target snapshot/diff, schema/citation/index/claim-run verifier registry, and interface/boundary verification such as submission through staging. | HARNESS-06, INDEX-05 | Core and state | A mechanical fixture completes only after an exact/bounded verifier and clean protected-target audit; out-of-scope writes cannot complete. |
| HARNESS-08 | Experimental medium | Evaluate Tier B Clerk audit against state-only and Tier-A variants on predeclared Librarian fixtures. | HARNESS-06, HARNESS-07, ADAPT-07 | Cross-cutting review | A written go/no-go result measures false-completion interception, rework, user correction, cost, latency, and route-specific failure. Tier B is non-default unless it clears a predeclared benefit/cost margin. |
| HARNESS-09 | Medium, deferred | Add targeted provenance invalidation and trust-zone broker enforcement after HARNESS-06/07 are stable. | HARNESS-08, ADAPT-09 | Core and state | Failed audit/user rejection invalidates only typed dependents; untrusted input cannot gain mutation, execution, credential, route, or promotion authority in the same episode. |

The Manager must receive a capability manifest before execution, not learn the
available tools by failed proposals. The Executor tool surface remains a static
policy-filtered bundle in the first slice. A five-action-tool cap may later be
evaluated, but it is not a universal law and does not replace a no-suitable-tool
outcome.

Mixed frontier-manager/cheap-executor routing is an evaluation hypothesis.
The cited long-horizon work used the same backbone for all three roles, and its
token result shows a weaker backbone can require more recovery work.

## 10. Wave 5 — product integration and release readiness

This wave verifies completed V2 capabilities together rather than starting new
features.

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| ACCEPT-01 | Medium | Build end-to-end acceptance fixtures for research intake, evidence/staging/promotion, V1 import, profiles/bundles/macros/checkpoints, Browser/Obsidian/Cowork lifecycle, service slots, Workbench execution labeling, and manual ranking. | G1 through G4 | Cross-cutting review | Each workflow has success, refusal, recovery, and no-mutation-on-failure coverage. |
| ACCEPT-02 | Medium | Run a fresh Windows acceptance pass on the repository artifact, including Host lifecycle, Obsidian dirty documents, two-client coordination, adopted roots, Docker and honest non-Docker fallback. Moved here from INDEX-05 (2026-10-28): simultaneous real Browser/Obsidian/Cowork adapters under mixed traffic, the real Claude/Cowork interface, real Obsidian with SecretStorage, and real external file handles. | ACCEPT-01, CORE-02, DEPLOY-04 | Adoption and corpus safety | Results are stored with OS/Obsidian/Docker versions and include a successful rollback rehearsal. |
| ACCEPT-03 | Small | Reconcile capability matrix and V1/V2 parity report from actual passing acceptance evidence. Mark feature drops, temporary exclusions, and explicitly deferred V3 work. | ACCEPT-01 | Cross-cutting review | Product documentation no longer implies parity where only a design or partial integration exists. |
| RELEASE-01 | Small | Refresh the release queue so R0–R5 begin only after G0–G5 are satisfied. Preserve its external approval requirements and add source-identity/lifecycle gates. | BASE-03, ACCEPT-03 | Core and state | R0 no longer assumes the V2 implementation is complete. |
| RELEASE-02 | Medium, blocked externally | Execute R0 freeze, R1 lock/wheelhouse, and R2 role/route qualification only against a frozen revision and approved credentials/budgets. | RELEASE-01, G5 | Cross-cutting review | L0–L3 evidence, exact route/adapter fingerprints, cost record, and expiry are retained. |
| RELEASE-03 | Medium, blocked externally | Execute R3 signed artifact build, R4 real Windows/adapter acceptance, and R5 manual publication/rollback cadence. Moved here from INDEX-05 (2026-10-28): hosted Python 3.12/3.13 matrix execution and signed stable bundles. | RELEASE-02, ACCEPT-02 | Cross-cutting review | Signed artifacts, verification, rollback, operator documentation, and release-owner approval exist. |

### 10.1 Review remediation (added 2026-10-30)

These tasks come from the Codex code review, its consolidated remediation
plan, and the Gemini claim review that Codex fact-checked. The sources are
CONSOLIDATED-REVIEW-AND-REMEDIATION.md ([archived: `reports/2026-10-30-code-review/CONSOLIDATED-REVIEW-AND-REMEDIATION.md`](ARCHIVED.md))
and
TOOLING-CLAIM-REVIEW.md ([archived: `reports/2026-10-30-runtime-tooling-literature/TOOLING-CLAIM-REVIEW.md`](ARCHIVED.md)).

Each task below was either reproduced locally or follows from a reproduced
gap. Claims the reviews could not verify are not tasks; see §12. F1–F7, the
fixture-order defect (T1), and filling an omitted plan entry from the
person's binding are already done (`a9be71b` and the commit recording this
section).

| ID | Size | Scope and deliverable | Dependencies | Candidate lane | Done only when |
| --- | --- | --- | --- | --- | --- |
| REMED-01 | Small | **Adopted-document validation (V1, reproduced).** Collect every visible note name and link, workspace documents included, before any content-model exemption. Classify a managed note by explicit Librarian provenance, not by folder or by the presence of frontmatter, so foreign documentation is never flagged as duplicate notes. | DEPLOY-03 | Adoption and corpus safety | The additional-review reproduction passes inverted: frontmattered docs-tree READMEs are not duplicates, and a workspace document's link prevents a false orphan. |
| REMED-02 | Small | **Aggregate search contract (S1, reproduced).** The `all` intent reports considered, matched, verdict and filter applicability for each group. Source-only filters and `source` are rejected or explained where they do not apply. The search card names the `workspace` intent. | DEPLOY-03 | Core and state | A mixed workspace/source query reports each group truthfully; an unsupported filter combination is explained, never silently applied to one group. |
| REMED-03 | Medium | **Closure lifecycle qualification (R2, C1).** Invalidation of verification and acceptance across Core writes, external edits, restart and contract boundaries. Numeric or semantic predicates no verifier establishes stay partial or human-judgment. A recorded policy for audited histories written before contract-scoped reductions: preserved, read as legacy, never replayed as current evidence. | HARNESS-07, a9be71b | Core and state | Tests cover new, invalid, interrupted and stale histories, and changes through each mutation route. Legacy logs report as legacy rather than as corruption. |
| REMED-04 | Medium, release-blocking | **Workbench output and helper boundaries (W1).** Enforce size and type limits before outputs reach the host. Apply a documented isolation policy to provisioning, extraction, execution and export helpers. | Workbench | Core and state | Injected oversized or hostile outputs stop safely on the supported Windows/Docker configurations, and benign engagements still work. |
| REMED-05 | Small | **Durable per-call accounting for paid evaluation (F6 remainder).** Each billable dispatch, retries included, holds a durable reservation that is settled from actual usage. A crash keeps unresolved charges. Reuse the delegation ledger service rather than add a third policy. | REMED-03 | Cross-cutting review | An injected crash, retry or missing-usage case leaves the ledger correct and spends nothing further. |
| REMED-06 | Medium | **Admission usability and stall handling (R4, U1, U2).** Stable predicate ids, a deterministic contract skeleton in the projection, and structured refusal details. No-progress tracking across answered and unanswered questions and repeated refusals parks the dependent requirement with a reason. No threshold from the reviews is adopted as a default. | REMED-03 | Core and state | Scripted loop and refusal fixtures end predictably. A bounded pilot shows less wasted effort with admission unchanged. |
| REMED-07 | Small | **Model-view and reachability qualification.** Measure real model-request size over long sessions, since the projection does not replace history. Derive the capability manifest from the effective dispatch context: profile, routes, roots. Publish a reachability matrix (registered, offered, admitted) for audited bundles. Inject retry and cancel faults with virtual time. | REMED-06 | Cross-cutting review | Request size, reachability and fault outcomes are recorded per profile and route, and the existing cancellation is confirmed, not rebuilt. |
| UX-01 | Medium | **Per-predicate inspector.** For each predicate the UI shows the bound subject, statement, staleness, and authority versus acceptance, by projecting existing Session state. Review actions use the existing person tools. No new ledger. | REMED-03 | Core and state | A person can see why each predicate is open, closed or stale, and act on it, without a new source of truth. |
| REMED-08 | Small, paid | **Targeted G5 re-measurement.** Run only the slices affected by REMED-06's admission changes, predeclared, within the existing $8 ledger. | REMED-06 | Cross-cutting review | The affected slices are measured and reported beside the 32/74 and 25/74 runs, which are both kept as distinct evidence. |

**Sequencing.** REMED-01, -02 and -04 are correctness and boundary fixes. They
should land before a release freeze, and the release queue's R0 entry names
them. REMED-03 and -05 are qualification work. REMED-06, -07 and UX-01 are
usability work. REMED-08 follows REMED-06.

**HARNESS-08 additions.** The semantic advisory checker (extract, isolate the
source, compare) joins HARNESS-08's evaluation. Its cases include relationship
inversion, negation, time, units, present-but-irrelevant quotes and
insufficient evidence. It needs held-out human labels and negative controls,
and remains advisory: it never closes authoritatively.

### 10.2 Master finalization queue (adopted 2026-11-04)

The owner adopted the corrected master finalization set on 2026-11-04, after
Codex's review of it and Claude's re-check. The set is:
- 01 System report ([archived: `reports/2026-11-04-master-finalization/01-MASTER-SYSTEM-REPORT.md`](ARCHIVED.md));
- 02 Requirements and specifications ([archived: `reports/2026-11-04-master-finalization/02-UNIFIED-REQUIREMENTS-AND-SPECIFICATIONS.md`](ARCHIVED.md));
- 03 Finalization plan ([archived: `reports/2026-11-04-master-finalization/03-MASTER-FINALIZATION-PLAN.md`](ARCHIVED.md));
- 04 Integration summary ([archived: `reports/2026-11-04-master-finalization/04-PLAN-INTEGRATION-SUMMARY.md`](ARCHIVED.md));
- the machine-readable execution queue ([archived: `reports/2026-11-04-master-finalization/execution-queue.json`](ARCHIVED.md)).

All of them are generated by `build_report.py`, so change the generator, not
its output. The assessment that led to the corrections is
2026-11-04-review-assessment.md ([archived: `reports/2026-11-04-review-assessment.md`](ARCHIVED.md)).

The set is the approved finalization extension of this plan. Where it and an
older review proposal disagree, the owner's later corrections win. Adoption
marks no MF packet implemented. It authorises no paid calls, repository
settings, signing or publication.

**Rules for the MF queue:**
- Every MF row is `planned` until its own §19 entry cites commits and tests.
  The report set is never evidence that a packet is done.
- Statuses follow [terminology](terminology.md#delivery-status).
  `experimental` and `deferred` are qualifiers that need an explicit decision,
  not statuses.
- Each row records its release role (`required`, `fix-or-disable`,
  `if-selected` or `outside release`), roadmap stage, blocking condition,
  fallback and evidence state.
- Publication (MF-047) is gated by the 24 `required` rows. P1 rows reach a
  release only through the MF-051 scope record, as fixed or disabled; optional
  tracks only if MF-051 selects them; experiments and decisions never.
- The queue has 75 rows. Six are umbrellas (MF-021, -027, -034, -036, -041 and
  -043) whose 24 slices do the work, so plan it as 69 dispatchable packets, not
  75 coding changes.

**How the earlier plan maps onto it.** Nothing below requeues delivered work.

| Area of this plan | Disposition |
| --- | --- |
| G0–G7 gates and the Wave 0–5 sequencing | Preserved as history. The MF queue governs remaining work. |
| §3 delegation (DELEG-01/03/11 implemented; DELEG-06 pilot built) | Keep the measured stop for small refactors (MF-049). Development delegation draws on pool `shared`: $12.00, with $11.84 remaining at 2026-11-04 and no call since 2026-10-28. The G5 pool is for measurement only. Delegation counts only when the ledger records it. |
| BASE-03/04/05 | Implemented (`99bff07`). MF-003 and MF-042 keep status, terminology and the manifest current. |
| CORE-04A / CORE-04B | CORE-04A implemented. CORE-04B stays deferred (MF-050); no direct or no-Core ownership of state. |
| INDEX-02/03/05 | Implemented. New defects: rename loses document chunks (NAT-02, MF-014); encoder recovery and counters (NAT-03, MF-022). |
| HARNESS-01–07 | Implemented. Memory and context requirements MC-01–16 are in document 02 and map to MF rows (document 04's alias crosswalk). HARNESS-08 stays experimental and HARNESS-09 deferred, each behind its gate. |
| REMED-06/07/08 | Implemented. The REMED-06 exit is met, and task-local timeout stopping was approved. The three uncertain G5 entries are liabilities for MF-002. |
| ACCEPT-02 | Partial. One original item remains: three-client mixed traffic (MF-001). The owner noted on 2026-11-04 that official Claude Cowork support has ended, so the Claude side is Claude Code (or a subagent) acting as the MCP client. A final-candidate re-run is MF-045. |
| ACCEPT-01/03, RELEASE-01 | Implemented. Release work continues as MF-044 (acceptance refresh), MF-046 and MF-047 (owner gates) and MF-043a–f (build and release evidence). |
| Hosted CI | Green on every job at `31016a8` (run 41935470867, 2026-11-04): Core on 3.11, 3.12 and 3.13, wheel smoke and adapters. It was red since 2026-10-29 (MF-004, §19). |
| §12 and §13 deferrals and decision gates | Retained: full HARNESS-09, DEPLOY-05, CORE-04B and the development-agent profile. Experiments MF-036–041 and MF-048 are conditional, each ending in keep, defer or reject. |

**Order of work:**
1. MF-003, this adoption.
2. MF-004, hosted CI.
3. MF-001, three-client acceptance.
4. MF-005, composer and Stop semantics.
5. MF-007, dialog and CSS isolation.

Then the remaining stage 2 and 3 rows, in queue order.

## 11. Parallelism and merge discipline

The following work may run concurrently once prerequisites are met:

| Parallel lane | May run together | Must not overlap in files or authority |
| --- | --- | --- |
| Core lifecycle | CORE-01/02 and INDEX-01 design/test preparation | host/coordination/cli changes must have one owner. |
| Client boundary | CORE-04 (MCP) after CORE-01; CORE-05 after CORE-03 | CORE-04 shares the `cli.py`/`connection.py` helper with CORE-01, so same owner. CORE-05 touches write tools that INDEX-02..04 also migrate, so coordinate batches by module. |
| Picker quick fixes | ROUTE-01/02 | Do not run simultaneously with ROUTE-03 migration in app.py/UI binding code. |
| Adapter metadata | ADAPT-01 | It can run while Index migration proceeds, but not concurrently with broad provider renderer extraction. |
| Adoption survey design | DEPLOY-01 test/design work | Apply/index integration waits for IndexService ownership migration. |
| Harness design correction | HARNESS-01/02 | Runtime code begins only after CORE-03 and ROUTE-04. |
| Release acceptance fixtures | Fixture planning only | Live release testing waits for applicable gates. |

Each merged task must leave the shared tree green for its declared test subset.
A later task may not depend on uncommitted, undocumented behavior from another
lane. Medium changes should be merged as isolated commits only after their
reviewer and acceptance tests pass.

## 12. Explicit deferrals and scope limits

The following items are not on the critical path and must not delay the
preceding gates:

- third-party plugin marketplace, publisher PKI, third-party UI runtime, and
  arbitrary executable plugins;
- global signed/sharded/compressed expectation-pack distribution before the
  Core-bundled pack and staging authoring flow demonstrate a need;
- automatic traffic canaries, automatic ranking adoption, or automatic model
  switching;
- a generic behavior-tree framework or a second engagement event store;
- Tier B as a default auditor before the comparative evaluation passes;
- semantic graph enrichment, community/centrality analysis, near-duplicate
  automatic merging, or learned graph-token selection;
- provider-native reasoning controls for a route that lacks a reviewed
  expectation record and two-step continuation evidence;
- claims of Docker isolation for non-Docker host execution;
- release qualification based only on model cards, one-shot probes, or a
  provider's catalog tile;
- agent-initiated long-horizon code development. The
  [development-agent profile](development-agent-harness.md) (DEV-01–14:
  candidate workspaces, isolation, network and secret brokering, safe export,
  publishing broker) is a **proposed, unadopted** scope expansion and an open
  owner decision. It is not among this plan's tasks, and HARNESS-01–07 do not
  deliver it. Until it is adopted, the Workbench's person-started execution
  boundary stands.

**From the 2026-10-30 reviews: rejected or deferred, with the reason.**

| Item | Disposition |
| --- | --- |
| Dependency/taint graph for invalidation | Stays optional inside HARNESS-09. Conservative epoch invalidation is intentional, and the graph needs a measured benefit first. |
| Adaptive bypass of auditing on a complexity score | Rejected. Audited sessions are opt-in, and requested auditing or permissions are never bypassed. E2' measured delegation overhead, not this. |
| Paper-derived numeric defaults: a two-question quota, a 0.65 similarity threshold, MCP-Secure's figures, WASABI's Java thresholds | Not adopted. They may be evaluated, never copied as defaults. |
| Screening aids: MAYBE staging, random exclusion audits, active labelling | Deferred until intake volume justifies them. Never filesystem access policy, and never automatic. |
| Automatic dedupe merges | Rejected. DEPLOY-04 explains duplicates and never merges. |
| Attached-root indexing | Remains an explicit exclusion; added as work only if attached retrieval is required. |
| Development-agent profile (DEV-01 to DEV-14) | Still an open owner decision. HARNESS-01 to -07 do not qualify it. |
| Review claims found false or unverified | In-flight cancellation exists (ADAPT-04B). A loop breaker exists, though not one for rephrased no-progress loops. A contract covers several grains. The CodeSim 40%/95% figures were not located. None become tasks. |

## 13. Decision gates for optional work

### 13.1 Tier B audit go/no-go

Before HARNESS-08 starts, the owner records the fixtures, target failure modes,
budget, and the exact benefit/cost margin. The experiment compares:

~~~text
state only
state plus Tier A
state plus Tier A and Tier B
~~~

Tier B remains non-default if it does not show a material improvement in
predeclared false-completion or user-correction measures without an
unacceptable cost, latency, or interference increase. It must never become an
authority for promotion or a substitute for human judgment.

### 13.2 Per-model behavior enablement

A dialect change is enabled for one exact route only when all are true:

1. An expectation record cites a reviewed provider/model source and exact
   route assumptions.
2. Trusted first-party adapter code interprets its declarative enum.
3. L0 render/parse fixtures pass.
4. L1 passes the two-step continuation probe, including observed-model
   identity and tool-result replay behavior where relevant.
5. The route's qualification evidence records the adapter/configuration
   fingerprint and the user can see the applied behavior.
6. A failure falls back to a checkpoint or provider default; it never silently
   switches routes or native controls.

### 13.3 Existing-directory adoption

Adopt or Attach becomes generally available only after a byte-preservation
fixture proves that a Git/Obsidian documentation tree remains intact, an
unrelated .librarian collision halts safely, and workspace_document search
works without frontmatter injection.

## 14. Definition of done for the plan

The unified plan is complete only when:

1. This document is linked from the existing planning documents and their
   obsolete sequencing statements are replaced with status-accurate language.
2. Every task has a living owner, status, dependency, test command, and merge
   evidence in the task tracker or release record.
3. G0 through G5 are objectively green before optional advanced work is
   described as implemented.
4. All user-visible configuration states describe the exact host/model/role
   that will execute.
5. Existing project documents can be adopted or attached without alteration or
   Obsidian invisibility.
6. At least one reviewed route genuinely uses a model-specific, tested adapter
   behavior rather than only an observability wrapper.
7. Long-horizon research work can safely persist and resume partial state
   without a duplicate log or false semantic completion.
8. Any stable release claim is backed by frozen artifact, Windows, adapter,
   provider-qualification, and rollback evidence.

## 15. Source reconciliation record

This plan synthesizes, but does not blindly adopt, the following inputs:

- The original V1/V2 remediation plan and its compatibility invariants.
- The 2026-10-20 executive, model/deployment, and capability-parity reviews.
- The 2026-10-23 system attention, deployment, and runtime review.
- The model-expectation, model-invocation, and service-adapter work already
  present in the working tree.
- The AuditedEngagement specification and its supplied research-corpus caveats.
- reports/2026-10-24-chatgpt-transcript-review.md.
- reports/2026-10-24-harness-and-adapter-plan-review.md.
- reports/2026-10-24-architecture-blindspot-verification.md (added in v1.1).
- The current-source verification recorded in section 2.1.

Review recommendations were treated as evidence to reconcile, not instructions
to copy verbatim. In particular, this plan does not duplicate adapter-pack
repairs already present, does not build a second Session store, does not assign
Clerk a mutation-capable Executor role, and does not assume a cheaper Executor
is a cost saving.

## 16. Changes in v1.1

v1.0's structure, gates, vocabulary, sizing, role mapping, and Session-reuse
decision are kept. v1.1 adds or corrects only the following. Each item is
backed by a source reference in §2.1 or the blind-spot verification report.

| Change | Where | Why |
| --- | --- | --- |
| Corrected the Host-test diagnosis: the skip is the venv redirector, the production launch path, not sandbox PID virtualisation | §2.1, CORE-02 | Measured Popen PID 1748 vs Core PID 38624 under `.venv`. Skipping hides the configuration users run. |
| Added the MCP proxy-or-lease task | §2.1, G1, CORE-04, §11 | `mcp_server` writes beside the Core, against the adapter contract, and bypasses Obsidian dirty-note protection. v1.0 had no task for it. |
| Added read-fingerprint write preconditions | §2.1, G1, CORE-05 | The writer's compare-and-swap exists but is never used; stale reads overwrite human edits. |
| Added interrupted-operation reconciliation | §2.1, CORE-06 | Start-only operation records are never surfaced. |
| Added durable event replay | §2.1, CORE-07 | The replay buffer is 500 in-memory events. |
| Shutdown must cancel and checkpoint the active turn; stop latency is bounded honestly | CORE-02 | `close_runtime` only flushes the writer. |
| Abortable provider transport | ADAPT-04 | Cancel cannot interrupt an in-flight provider call today. |
| Empty-reply output-budget failure; DeepSeek reasoning-replay fixture | ADAPT-01 | Reasoning tokens can exhaust `max_tokens`; DeepSeek documents mandatory replay after tool calls. |
| First continuation probe on the two reviewed routes | ADAPT-07 | DeepSeek V4.1 Flash is reviewed, but its replay behaviour is unrecorded. |
| Service transports share the host limiter, with a `local` host class | ADAPT-06 | OCR and `api:local` embeddings bypass `HostLimiter`. |
| Bundles by default; oversized-result handles | ADAPT-11 | A bare `Loop` exposes 130 tools (16,921 tokens); the recent-result window can reach about 24k tokens. |
| Watcher scoped to adopted roots | DEPLOY-01, DEPLOY-02 | A whole-vault poll every 0.35 s will not scale to large docs trees. |
| `external_edit` session event | HARNESS-02 | Epoch invalidation needs this input; the watcher already detects edits. |
| Composition closure | HARNESS-05 | Per-call checks alone can allow a prohibited two-step outcome. |
| Closure per research grain, using existing verifiers; checkpoint initiation | HARNESS-06 | Moves research value into Tier A with exact predicates. Agency evidence favours letting the person initiate. |
| Execution-environment acceptance rule | §3.2 | Lifecycle work must be proven where the redirector path runs. |
| Baseline committed in groups | BASE-01 | The uncommitted tree holds the adapter foundation and the 2026-10-24 fixes. |

Deliberately **not** added, after the source check:

- **A new background-job model.** Turns are already background threads with
  SSE replay and cancel.
- **A new intent log.** The writer's operation log is one; it lacks only
  reconciliation (CORE-06).
- **A new local-compute semaphore abstraction.** The existing per-host limiter
  is extended instead (ADAPT-06).
- **A tool-schema compaction programme.** Schemas are about 1,240 tokens per
  bundled turn. ADAPT-09's cache-stable prefix and ADAPT-11 address the larger
  costs.

## 17. Changes in v1.2

v1.2 (ChatGPT) splits several v1.1 tasks after a source check. v1.2.1
(Claude) completes the cut-off edit: §17–§18 and the ADAPT-04B row. The
references to v1.1's §16–§17 in §16 still describe v1.1.

| Change | Where | Why |
| --- | --- | --- |
| MCP uses a dedicated constrained Core RPC, not `/api/tool/<name>`; no Core means `CORE_REQUIRED`, never direct access | CORE-04A | `/api/tool` calls `person_call`: `curate` tier, `caller_kind="person"`, broker removed (`app.py:1928-1938`). Reusing it would escalate an MCP agent. v1.1's suggestion to reuse `cli._call_active_core` was wrong. |
| An optional no-Core MCP start goes through the Host bootstrap | CORE-04B | One mutable owner, started the same way as the desktop product. |
| Shutdown split into resource ordering and a durable interrupted state | CORE-02A, CORE-02B | The interrupted checkpoint needs the session-event sink (CORE-03) first. |
| The session-event sink migrates every existing append caller, keeping an offline mode | CORE-03 | Session events are appended from loop, broker, app, intake, pace, staging, and tools. |
| Write preconditions use opaque revision tokens bound to target and caller, with target resolution first | CORE-05A, CORE-05B | A raw fingerprint is transferable; multi-target and promotion writes must declare targets before CAS coverage is claimed. |
| Reconciliation is idempotent and runs before mutation admission | CORE-06 | A start-only record must not create a new checkpoint on every restart. |
| SSE gaps get a `resync_required` signal instead of replay | CORE-07 | Hub events are global, not only session events, so the session log cannot reproduce them. |
| PID-reuse protection persists a process-instance identity | CORE-01 | A recycled PID must not read as a live Core. |
| Cancellable transport split out | ADAPT-04B | It is referenced by CORE-02A and is a separate, small change. |

## 18. Start here: the first tasks in order

*Historical: this is the October 2026 starting order. For current work, see
[§10.2](#102-master-finalization-queue-adopted-2026-11-04).*

Each item follows the work-packet contract (§3.3) and the execution-environment
rule (§3.2). Items on the same line may run in parallel. Each must not touch
another's files.

1. **BASE-01 → BASE-02.** Inventory and commit the baseline in groups on a work
   branch. Add the source-identity preflight, which must recognise the venv
   redirector as the repository interpreter, not as a stale checkout.
2. **CORE-01**, with **ROUTE-01** in parallel. One Windows-safe
   process-identity helper. Lead selection that patches only the Lead slot.
3. **CORE-02A.** Shutdown phases and ordering; make the real-child test run
   under the venv redirector and pass on the owner's host.
4. **CORE-03 → CORE-02B**, with **ROUTE-02** in parallel. The writer-owned
   session-event sink, then the durable interrupted state; alias
   normalisation and tri-state capability display.
5. **CORE-04A**, with **INDEX-01** in parallel. MCP through a constrained Core
   RPC; the static SQLite-ownership guard.
6. **CORE-05A → CORE-05B**, with **ADAPT-01** in parallel. Revision tokens and
   preconditions; reply metadata, usage, reasoning continuation, and typed
   output-budget failure.
7. **CORE-06 and CORE-07**, then **INDEX-02..04** in module batches coordinated
   with CORE-05B, then **ROUTE-03 → ROUTE-05**. CORE-04B follows CORE-02B
   when a managed MCP start is wanted.

Steps 1–6, CORE-06, and INDEX-04 are required progress toward G1; they are
not an exhaustive G1 exit checklist. G1 can turn green only after CORE-02A's
lifecycle acceptance criteria are met, serving-path ownership is enforced
through INDEX-04, and INDEX-05's Windows-oriented concurrent read/write/WAL
acceptance scope is complete. **G1 is green as of 2026-10-28** on local
evidence: the owner closed INDEX-05 against its own done-when column and moved
the evidence that needs real external environments to ACCEPT-02 and
RELEASE-03 (see [INDEX-05 and G1 closure](#index-05-and-g1-closure-2026-10-28)).
**G2 and G4 are green as of 2026-10-30**: the owner closed both after ROUTE-05's
golden picker snapshot (see [G2 and G4 closure](#g2-and-g4-closure-2026-10-30)).
**G3 is green as of 2026-10-30** on local evidence (see
[G3 closure](#g3-closure-2026-10-30)). **G5 is green as of 2026-10-30** (see
[G5 closure](#g5-closure-2026-10-30)): every gate from G0 to G5 is now green.

## 19. Progress log

Branch `v2-unified-plan`. Each row is merged only after its tests pass under
the repository venv on the owner's Windows host. Delegated work is recorded
with its primary model and reviewer (§3.2).

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| BASE-01 | implemented | `ad02715`, `f213fc6`, `1fd49c3` | Baseline in three groups; manifest ([archived: `reports/2026-10-24-baseline-manifest.md`](ARCHIVED.md)). Found and fixed: ChatGPT's UI changes existed only in the built bundle, not in `ui/src`. |
| BASE-02 | implemented | `a467710` | `doctor` source-identity check; the test run refuses a stale checkout. |
| BASE-03/04/05 | implemented | `99bff07` | Reconciled implementation-status records, added the shared terminology, and introduced the task-level regression manifest. |
| ROUTE-01 | implemented | `77315cc` | `POST /api/lead` keeps positions 2–3. Reviewed by Qwen3.5: no defects. |
| CORE-01 | implemented | `f014b2f` | `process_identity`; **the real-child Host stop test passes**. Drafted with GLM-5.3, reviewed by Qwen3.5 (one finding fixed: a recycled own-PID lease row skipped the stale-lease safeguard). |
| CORE-02A | implemented | `1a8adf6`, `4cfc6eb` | Shutdown phases; the real-child test runs under the venv redirector. Reviewed by GLM-5.3 (admission race and post-lease write fixed). Also fixed a pre-existing hang: the App never stopped the MCP manager it created, so a failing test with an App hung pytest at exit. |
| CORE-03 | implemented | `4873894` | Session appends, rewinds and branches go through the Core writer; direct mode kept offline. |
| ROUTE-02 | implemented (display) | `7a48f0c` | Tri-state tool support; seeded-host aliases compared as one in the tile. Server-side identity rewrite moved to ROUTE-03, because lead overrides are keyed by host id. |
| CORE-02B | implemented | `3015bc2` | A thread cut off by a stop is parked with an "interrupted" note; `resume_session` continues it. |
| INDEX-01 | implemented | `557126c` | AST guard; the debt list only shrinks. |
| INDEX-02 (batch 1) | partial | `8ccce9b` | 4 call sites migrated (43 → 39). Drafted with DeepSeek-V4-Pro and narrowed in review; see INDEX-03 for the engine proxy the rest need. |
| (found) writer wait | superseded | `6b02142` → `8a34cc7` | Pre-existing, reproduced on master: in a coordinated Core a question asked inside a writer operation held the writer, so the person's answer queued behind it until the 600 s timeout. `6b02142` served the queue during the wait, which broke linearity (review P1, below). `8a34cc7` replaces it: the question is recorded inside the operation and waited on after it. |
| CORE-04A | implemented | `d177d55` | `mcp_server` holds no vault state and forwards every call to `POST /api/mcp/call`. The Core runs it as an agent: tier capped at `contribute`, broker kept, `caller_kind="mcp"`, questions returned rather than awaited. No, stopped, unreachable or non-loopback Core gives `CORE_REQUIRED`. Security review by DeepSeek-V4-Pro: its token/origin concern was already covered by `do_POST`'s checks and is now pinned by a test; its session concern is not an escalation, because `resume_session` already attaches any session. |

| (review) four P1 gaps | implemented | `8a34cc7` | From ChatGPT's 2026-10-24 review of this branch; each finding was reproduced in code before it was fixed. **Session bypass:** without an attached writer a session write is direct only offline (this process holds the lease, or no live Core does); after this process's Core stopped, or beside another process's live lease row, it is refused with `CORE_REQUIRED`. **Writer linearity:** no operation waits for a person; `_ask` registers its waiter, records the question, and the registry finishes the wait after the writer returns (`PERSON_WAIT`); an ask nested in a macro leaves its question open. **Late work at shutdown:** person and MCP calls are admitted and counted under the admission lock and drained within the grace; waiters and the broker are terminal after a stop. **PID reuse:** the identity is exact (raw Windows FILETIME; Linux boot id and start ticks), and the Host start path that used the PID alone now passes it. Reviewed by GLM-5.3 and Qwen3.5: one finding fixed (a stop dropped an answer delivered just before it); a remaining offline-writer race is documented in `SessionStore._through_core`. |
| CORE-05A | implemented | `119ded6` | `revisions.py`: a `WriteIntent` (targets, the note it replaces, files that must still be missing) resolved and canonicalised before the broker asks, and opaque HMAC-signed revision tokens bound to vault, canonical path, session, caller kind and fingerprint. `get_note` issues one for the exact bytes it read; each write returns the next, minted inside the writer operation. Agent and MCP callers must bring one to replace an existing note (`REVISION_REQUIRED`); one issued for anything else is refused (`REVISION_REFUSED`); a person's own action needs none. Inventory below. |
| CORE-05B | implemented | `119ded6` | `edit_note`, `write_note(mode="replace")` and `update_project` pass their revision as the writer's precondition; an edit made since the read raises `PreconditionChangedError` and becomes a `write_conflict` checkpoint, offline too. `archive_note` and `promote_offering` declare their targets. Reviewed by DeepSeek-V4-Pro: one finding fixed (a replace on a note missing at resolution needed no revision, so a note another write made in between was replaced unread; it now carries a still-missing precondition). |
| ADAPT-01 | implemented | `48b61a8` | Provider replies now preserve only safe observed-model metadata, usage/request IDs where present, finish reason, and ephemeral reasoning continuation for a live tool-result continuation. The metadata is redacted before tracing or persistence; an empty `length` reply is a typed output-budget failure. |
| CORE-06 | implemented | `c264b9a` | Core startup scans the writer log before admitting mutation, creates an idempotent recovery checkpoint for a start-only operation, handles a partial crash tail safely, and fails closed on a malformed complete record. |
| CORE-07 | implemented | `5708c39` | The Hub stamps events with a Core epoch and authoritative sequence/timestamp. A stale/missing epoch, expired replay, or cursor ahead emits one `resync_required`; the browser refreshes canonical state rather than replaying an action. |
| INDEX-03 (batch 1) | partial | `2e95158` | A callback-only `IndexGateway` keeps SQLite-owned objects inside `IndexService`; intake, queued intake, taxonomy proposal, Scout sweep, and ranking compare/benchmark now release the index worker before Clerk/network/durable-file phases. Static debt shrank 39 → 33. Core-backed regression cases cover the gateway, admission order, Clerk release, proposal, sweep, comparison, and benchmark persistence. |
| ROUTE-03A | implemented | `b6ef33b` | Strict vault-scoped `agents/routes.json`, one-time legacy migration, explicit inheritance, preserved independently selected positions, and serialized picker/service metadata updates. Focused migration/App/service tests: 60 passed; store tests: 8 passed at that commit. |
| ROUTE-03B / ROUTE-05 (chat) | partial | `14837a2` | Chat, background Clerk/Scribe, and helper execution resolve canonical bindings; default profiles and custom profiles can explicitly choose a route slot. Host endpoint changes refuse execution; an unavailable background role queues instead of blocking Lead or borrowing another route. Role-store validation, restart projection repair, temporary offline mutation leases, and role-specific qualification regressions included. Full suite: 1,016 passed, 2 skipped, 1 deselected. Service dispatch and per-role picker readiness remain open. |
| BASE-02 (browser smoke) | implemented | `c6d189e` | Browser smoke now launches the repository venv/source tree, strips inherited real credentials from the scripted demo, waits for completed picker writes, and terminates its own Windows process tree. Previously it could exercise the stale editable checkout. The refreshed current-policy demo passes the complete browser smoke walk. |
| ROUTE-03C / ROUTE-04/05 (routing) | implemented | `4e56ca7` | Services dispatch canonical bindings, share hosted concurrency with chat, and reject stale/late routes. Picker readiness is per role; custom OCR/embedding hosts are explicit. Transport extraction/cancellation remains ADAPT-06. |
| INDEX-03 (authoring/Session batch) | partial | `86941d3` | 16 direct construction sites migrated; debt 33 → 17. Real-Core fixtures cover writer/index separation, schema refresh and a full offering walk. Other serving-path families and WAL stress remain open. |
| Macro writer-wait follow-up | implemented | `5b3be1f` | Macro orchestration runs outside the writer; individual mutations and checkpoint creation remain serialized. Ask/Deny/Plan gates are retained; changed plans invalidate old approvals. Automatic macro resume is not claimed. |
| TRACK-C authority commission and consolidated handover | implemented (local; no merge) | local-only | Person-issued session/library/process/input-bound commission; Core-verified capability; bounded nested folder pipeline and approved item IDs; freshness-checked consolidated answer; 101 adjacent tests passed (one base-reproduced CredRead deselected); all-suite Windows MCP/Geo teardown remains intermittently baseline-blocked. C3 fresh run `20261128T055052-c3-178893`: 8 queued, 8 accepted, handover completed in 2 Tier-0 turns, $0.154893 spend. See commission implementation ([archived: `reports/2026-11-28-commission-design/README.md`](ARCHIVED.md)) and C3 measurement ([archived: `reports/2026-11-28-c3-measured-run/README.md`](ARCHIVED.md)). |

### Continuation ledger, 2026-10-25

The later packets below are part of this §19 ledger, rather than unindexed
prose continuations. Their linked sections retain the detailed scope, limits,
and exact result summaries; the [regression manifest](regression-manifest.md)
holds the commands. Status uses §2.2 and does not close a gate unless the
linked record says so.

| Plan task(s) / packet | Status | Commit | Detailed record |
| --- | --- | --- | --- |
| CORE-05 staging / INDEX-03/04 upkeep | partial | `90b1945` | [Selected staging safety](#selected-staging-safety-continuation-2026-10-25) and [upkeep ownership](#upkeep-ownership-continuation-2026-10-25). |
| CORE-05 / INDEX-03/04 taxonomy and generated views | partial | `fc58af2` | [Taxonomy and generated-view continuation](#taxonomy-and-generated-view-continuation-2026-10-25). |
| INDEX-03/04 approved batch and lifecycle | partial | `ce88b04` | [Approved-batch ownership continuation](#approved-batch-ownership-continuation-2026-10-25). |
| INDEX-03/04 catalogue promotion | partial | `508959a` | [Core catalogue-promotion continuation](#core-catalogue-promotion-continuation-2026-10-25). |
| CORE-05 / INDEX-03/04 single-source acceptance | partial | `870f2e5` | [Single-source staging acceptance continuation](#single-source-staging-acceptance-continuation-2026-10-25). |
| CORE-05 / INDEX-03/04 source-only batches | partial | `c48e6a0` | [Source-only acceptance batches](#source-only-acceptance-batches-2026-10-25). |
| CORE-05 / INDEX-03/04 mixed-kind acceptance | partial | `87e2460` | [Mixed-kind/multi-topic acceptance](#mixed-kindmulti-topic-acceptance-2026-10-25). |
| Watcher read-failure recovery | implemented | `89e609d` | [Watcher read-failure recovery](#watcher-read-failure-recovery-2026-10-25). |
| INDEX-04 serving gateway and file-access exclusion | implemented | `ded98c0`, `d31cda5`, `e40a4a6` | [INDEX-04 serving gateway and Windows read exclusion](#index-04-serving-gateway-and-windows-read-exclusion-2026-10-25). |
| INDEX-05 bounded native contention and store cleanup | implemented (closed 2026-10-28) | `f11e98d`, `1abafb8`, `74c6081`, `2e9df4a`, `f3b0508`, `84b90a8`, `ae00300`, `bcf687a`, `6fb2389`, `788540e`, `ef143be`, `901ec65` | [INDEX-05 bounded native contention and store cleanup](#index-05-bounded-native-contention-and-store-cleanup-2026-10-25), [snapshot/reviewed-file continuation](#index-05-snapshot-and-reviewed-file-continuation-2026-10-26), [process-interruption continuation](#index-05-process-interruption-continuation-2026-10-27), [Host force-stop continuation](#index-05-authenticated-host-force-stop-continuation-2026-10-27), [scale/sustained continuation](#index-05-large-vault-and-sustained-traffic-continuation-2026-10-27), [packaged-adapter prerequisite continuation](#index-05-packaged-adapter-prerequisite-continuation-2026-10-27), [clean installed-wheel continuation](#index-05-clean-installed-wheel-continuation-2026-10-27), [packaged Browser/Cowork continuation](#index-05-packaged-browsercowork-continuation-2026-10-27), [external-handle continuation](#index-05-unsupported-external-handle-continuation-2026-10-27), [large-attachment continuation](#index-05-large-attachment-characterization-2026-10-28), and the latest validation report ([archived: `reports/2026-10-28-index05-large-attachments.md`](ARCHIVED.md)). |
| INDEX-05 attachment scan reduction | implemented | `fd8a0ca` | Attachment scan reduction and DeepInfra delegation evidence ([archived: `reports/2026-10-28-index05-attachment-scan-reduction.md`](ARCHIVED.md)): measured amplification 27.8x → 7.2x; full suite 1,471 passed, 2 skipped, 4 deselected. |
| INDEX-05 encoder writer release | implemented | `33fb3b5` | Staging acceptance, source promotion and catalogue adoption publish with a durable `EMBEDDING_PENDING` marker, embed after the writer is released, and record the outcome in a second CAS-guarded writer operation (a newer revision wins; the marker stays for recovery). Implemented by ChatGPT; committed by Claude after review (DeepSeek-V4-Pro findings checked in code, none held). Suite: 1476 passed, 2 skipped, 4 deselected. INDEX-05/G1 remains partial: the remaining evidence needs external environments (hosted Python 3.12/3.13, real Claude/Cowork UI, real Obsidian/SecretStorage, signed bundles). |

Unless an artifact is explicitly archived elsewhere, a `tmp/...` path cited
below is an untracked local log from the originating worktree. It is a pointer
to the summarized run, not portable evidence that travels with this branch;
the command, source revision, environment details, and result summary belong
in a tracked record before it is used for a hand-off or release decision.

**CORE-05 write inventory.** CAS coverage is claimed only where a token is
checked:

| Write | Targets declared | Revision checked | Notes |
| --- | --- | --- | --- |
| `edit_note`, `update_project` | the note | yes | Always replace an existing note. |
| `write_note` | the note | when it replaces | A new note needs none, but must still be missing when the write runs. |
| `archive_note` | the note and its `Archive/` place | no | A move of the librarian's own note; nothing is rewritten in place. |
| `promote_offering` | the `Offerings/` destination | no | Creates only; the staged draft is the librarian's own state under `.librarian/`. |
| `staging_decide` | selected paths | agents/MCP replacing source notes | Revision/import/concept/single-topic paths declare visible targets; all accepts snapshot staged JSON. New-source and mixed/batch topic promotion, plus lens-store ownership, remain partial. See `staging-write-safety.md`. |
| `refile_source`, `views_refresh` | source and generated-view plan | no new caller-read token | Exact dispatch-time bytes/dependencies are prepared before approval and rechecked per write; not a claim of prior caller review. |
| `create_project`, other writers | registry best-effort | no | Unchanged. |

**Behaviour change in CORE-05:** an agent or MCP client must read a note
(`get_note`) before replacing it, and pass back the `revision`; the
refusal says so. Tool cards for the three tools say it too.

**CORE-04A behaviour changes, confirmed by the owner (2026-10-24):** Ask-mode
MCP writes wait for a person in the Librarian window, and MCP sampling is no
longer used for clerk tasks. Options ChatGPT's review raised, not adopted
yet:

- Return a structured `approval_pending` result with a resume token in Ask
  mode, instead of holding the MCP call for up to ten minutes.
- Either build **CORE-04C** (a Core-to-host sampling callback) or show a
  visible "Core clerk required; MCP sampling unavailable" state in the plugin.
- Give `CORE_REQUIRED` a one-click "open or start Librarian for this vault"
  recovery path in the plugin.

**Known limits and follow-ups from the review:**

- The macro permission-wait gap is closed by the continuation below: control
  flow stays outside the writer and each mutation queues separately. Broker
  authority is retained rather than broadening an approved macro into a
  blanket permission grant. Persistent automatic macro resume remains open.
- ROUTE-03/04 service dispatch and per-role picker readiness are implemented
  in the routing continuation below. Dedicated service transports remain;
  their unification/cancellation and local compute scheduling belong to ADAPT-06.
- INDEX-02: commit real-Core context tests for the batch-1 migrations before
  expanding the batch.
- G1 (Core lifecycle) has its known P1s, recovery, and event-resynchronization
  slices implemented. It remains unclosed until INDEX-04 and the planned
  Windows concurrency/WAL stress fixture prove the remaining direct index
  callers cannot bypass ownership.

Full suite under the repository venv after CORE-05: 959 passed, 2 skipped, 1 deselected.
Focused CORE-06/07 and INDEX-03 commands are recorded in the regression manifest; the
full suite was also re-run after INDEX-03. **Next in §18 order:** ROUTE-03–05, then
the remaining INDEX-03/04 batches and adapter request-shaping work.

### Routing continuation, 2026-10-25

The three-position picker and its existing APIs remain the selection workflow.
After the one-time migration, `agents/routes.json` is authoritative for chat
assignments. `app.json` tiers are a compatibility projection: startup repairs
that projection after an interrupted multi-file save; it does not silently
adopt an unrelated later edit as a new route. Use `/api/tiers` or `/api/lead`
to change assignments. Existing corrupt binding stores fail closed and are
never silently regenerated. Model choices remain non-secret and vault-scoped.
Legacy local-server URL overrides are pinned to the corresponding custom Host,
including after clearing/reselecting through the old picker. An explicit host
ID always keeps its identity even when its spelling matches a provider preset.
Historical qualification under a bare provider namespace is not silently
promoted into canonical-host evidence: an affected route may require a matching
probe again. Existing deliberate Lead overrides remain compatibility choices.

Profiles can select an existing slot using `route_policy.binding_role`, exposed
as **Model route slot** in the profile editor. This changes model selection,
not the task role, permissions, budgets, or qualification identity. For example,
an `analyst` task using the Scribe slot still needs analyst evidence; a Lead
profile using that slot must satisfy Lead qualification for that exact model.
Tests cover both cases. A custom profile without an identifiable slot receives
an actionable configuration error rather than a silently chosen model.

Review findings addressed: fractional revision coercion, service-to-chat
inheritance, incomplete direct bindings, loss of an explicit helper assignment,
projection divergence after restart, offline check-then-write ownership races,
Lead pricing applied to other profiles, broken Clerk/Scribe spillover into
Lead, stale background endpoints, and preset aliases missing price cards or
legacy provider allow-lists. These were reviewed by the Codex route-mapping
agent and independently checked against code/tests. The suggestion to make
slot selection change the qualification role was rejected: it would let a
custom task borrow qualification from a different role. No paid provider call
was needed for this packet; no new DeepInfra spend was incurred.

Final verification of `14837a2`: **1,016 passed, 2 skipped, 1 deselected** in
305.20 seconds under the repository venv. The expanded routing/App/profile
group passed **85 tests** during development. `npm.cmd run build` and the full
`npm.cmd run smoke` browser walk passed. The complete final Python output is
retained locally at `tmp/route03-full-2026-10-25-03.log`; the focused and full
commands are recorded in the regression manifest.

### Service routing and readiness continuation, 2026-10-25

Canonical bindings now select OCR, TTS, STT and embedding execution, including
custom OpenAI-compatible OCR/embedding hosts. Native speech stays restricted
to its reviewed DeepInfra API. A selected route uses the host credential
reference and shared HostLimiter, refuses stale/disabled/deleted endpoints,
and discards responses that return after a stop or reassignment. Outstanding
service IO is visible during stop. Legacy vectors migrate once; clearing the
embedding slot cannot silently restore them from the legacy search setting.
Custom embedding representation namespaces include endpoint identity.

Readiness is passive and per task role, with canonical binding errors shown
separately from historical qualification. The existing three-position picker
is retained. Connections adds explicit custom-host OCR/embedding assignment;
service cards do not show chat-role qualification. New fixtures cover
credential references, shared concurrency, stale endpoints, shutdown,
restart, custom host name collisions, and Clerk-vs-Lead evidence separation.
The operator contract is in `docs/role-routing.md`.

Verification: the development full suite passed **1,028 tests, 2 skipped,
1 deselected** in 329.30s. The expanded routing/App group passed **84 tests**;
the final service-specific group passed **38 tests**, including the additional
custom-host/local-encoder collision fixture. UI build and the expanded browser
smoke walk passed. The final combined full run follows the next ownership
batch, so these counts are not a claim that all release gates have closed.
ADAPT-06 is still partial: service
HTTP transports are not extracted/cancellable and local CPU work is not yet
prioritized. INDEX-04/05, staging write intents,
remaining adapter work, deployment adoption/dedupe, and the Session harness
remain open. The macro permission wait is closed in the next continuation.
No new paid provider calls were made.

### Ownership and macro-wait continuation, 2026-10-25

All four authoring and twelve Session direct-index construction sites have
been migrated to callback access. The static serving-path debt falls from
**33 to 17**. Note/project Markdown writes and Session appends remain on the
writer; SQLite work stays on IndexService. Queries return copied ordinary
data, never an Engine, cursor, or connection. Brief drafting, outside search,
claim review and Scribe IO run after their index callbacks return. Project
validation refreshes the content model before using its cached schema.

Real-Core fixtures exercise authoring, task triage, reflection, project edits,
a complete source-to-offering Session walk, and the separation of Clerk IO
from the index worker. A closed index refuses creation before Markdown is
written. The focused expanded suite passed **116 tests**. Final combined
verification of `4e56ca7`, `86941d3` and `5b3be1f` passed **1,039 tests,
2 skipped, 1 deselected** in **338.19s**, using the repository venv with
`-o faulthandler_timeout=60`. The full output is retained locally at
`tmp/ownership-macros-full-2026-10-25-01.log`. The expanded browser smoke walk
passed again against the final runtime. No live/paid provider calls were made.

The macro writer-wait issue is fixed without auto-allowing its contained
tools. `macro_run` orchestrates outside the writer while checkpoint creation
and individual mutations remain serialized. Broker requests cannot hold the
writer, partial work survives a later denial, changed plans require renewed
approval, and external tools cannot become orchestrators. The rationale and
manual-recovery limits are documented in `docs/macro-runtime.md`. This is an
execution-boundary fix, not implementation of AuditedEngagement or automatic
exactly-once resume.

Still open: the remaining 17 index compatibility sites and ownership/WAL
stress gate; staging/promotion multi-target intents and revision handling;
adapter shaping/cancellation/continuation probes; directory adoption/dedupe;
Session-based harness; and integrated release acceptance. The source
promotion helpers mutate several notes and generated views, so their index
migration must be paired with the target inventory rather than wrapping the
whole promotion in an index callback. G1 remains unclosed.

### Selected staging safety continuation, 2026-10-25

Source revision acceptance now declares its destination and consumes the
existing bound revision token for agent/MCP replacement. The Staging view
passes both destination and staged-record review tokens without changing the
Accept workflow. Stale review refuses with a write-conflict checkpoint; form
edits survive until an explicit reload. Legacy explicit person calls remain
compatible, with dispatch-time checks rather than an invented prior read.
Staged-record fingerprints protect the permission/queue interval, including
retargeting; new concept/import targets must not have appeared in that interval.
Sensitive revisions cannot use the old shortcut around sensitivity review.
Staged IDs and embedded identities are validated before file access/acceptance.

Selected acceptance and deep-read lookups now use Core callbacks: file writes
remain on VaultWriter, SQL on IndexService, and Clerk IO outside its callbacks.
Static direct-index debt falls **17 → 14** construction sites. New-source/topic
promotion intentionally retains its compatibility engine until attachment,
concept, topic and generated-index write targets are fully planned. This is
not INDEX-04 completion. The inventory, compatibility choices and remaining
multi-write race limits are in `docs/staging-write-safety.md`.

Focused staging/revision/coordination/ownership verification initially passed
**56 tests**; the expanded combined group with deep-read, recovery and upkeep
passes **122 tests**. UI build and the expanded browser smoke walk passed.
Final full-suite verification of `90b1945` passed **1,060 tests, 2 skipped,
1 deselected** in **349.00s**. No live/paid model calls were made. G1, complete
promotion safety, adapter work, adoption/dedupe, Session harness and integrated
release acceptance remain open.

### Upkeep ownership continuation, 2026-10-25

All five direct-index construction sites in upkeep tools and the model-catalog
status lookup now use Core callbacks. Freshness and revision-pinned repository
file retrieval copy their query results before network requests; duplicate
comparison and provenance checking process copied rows outside the worker.
D/I/K rebuilding snapshots source rows, then writes derived records and staged
revisions on VaultWriter. Legacy domain Engine/connection callers retain their
explicit offline path. No source promotion implementation was wrapped wholesale
in an index callback.

The static debt count falls **14 → 8**. Remaining construction sites are batch
(2), graph/extract compatibility paths (2), catalog adoption (1), staging
new-source/topic promotion (1), and taxonomy refiling/view generation (2).
This count is construction sites, not concurrent connections or a claim of
fully enforced ownership. Separate desk/lens stores and Windows WAL stress
remain INDEX-05 work. Real-Core fixtures reject a second index, trace SQL only
on the Core worker, call back to the index during network/provenance work, and
assert derived writes occur on the writer.

Both slices are committed in `90b1945` on `v2-unified-plan`. Final combined
verification used the repository venv with `-o faulthandler_timeout=60`:
**1,060 passed, 2 skipped, 1 deselected in 349.00s**. The full output is retained
locally at `tmp/staging-upkeep-full-2026-10-25-02.log`. The expanded browser
smoke and TypeScript/bundle build passed against the final code. These are
scripted/deterministic checks, not new hosted-model qualification or stable
release acceptance. Nothing was pushed.

Next is the remaining ownership/promotion inventory and migration, then the
adapter completion tasks in §7. Directory adoption/dedupe and the Session-based
harness remain subsequent gates, not completed features. The source-kind
mutation inventory is in `docs/staging-write-safety.md`.

### Taxonomy and generated-view continuation, 2026-10-25

The two taxonomy direct-index construction sites now use Core callbacks;
static debt is **8 → 6**. `refile_source` and `views_refresh` resolve a bounded
file/dependency inventory before permission approval. Prepared source bytes
remain invocation-local, rather than being re-read and silently substituted
after a wait. Render-only topic/master helpers run on IndexService; visible
file writes remain on VaultWriter. Each write checks the destination,
taxonomy dependency and human lease again. Mid-round conflicts retain completed
work and include its declared paths in checkpoint evidence, even when the
short checkpoint title cannot hold them. No new log/reducer/daemon was added.

Single-item topic acceptance uses the same boundary, including its staged
review token in Settings. Partial acceptance is retained on the existing
staged record and can be explicitly finished after review/restart without
adding the taxonomy row twice. Changed approved wording/row is not trusted;
re-proposing topics cannot replace partially applied person work. Existing
person-only topic authority, ordinary permission modes and the option not to
file sources remain intact. Mixed/multi-item topic accepts and new-source
promotion retain their legacy engine path and remain unfinished.

Settings now surfaces structured rewrite refusals instead of always claiming
success, retains an errored review form until explicit reload, and retires its
old handlers while reload fetches new proposal tokens. Alias cells cannot add
unapproved taxonomy rows; generated filename collisions fail before mutation.
The public control flow and model picker are unchanged. These are backend
metadata plans, not the Session harness or adapter request shaping.

Implementation is committed as `fc58af2`. The expanded focused group passed
**145 tests**; the browser build and expanded smoke walk passed. Final full
verification passed **1,084 tests, 2 skipped, 1 deselected in 345.72s**, using
the repository venv with `-o faulthandler_timeout=60`. The generated output is
retained locally at `tmp/taxonomy-ownership-full-2026-10-25-01.log`.
G1, the six remaining
construction sites, Windows stress, full promotion safety, adapters,
adoption/dedupe, harness and integrated release acceptance remain open. The
mutation inventory and non-atomic/crash limits are recorded in
`docs/staging-write-safety.md`. No live/paid provider call was made.
Nothing was pushed. Next ownership work is the batch validation/readiness
lookups and source/catalog promotion; graph/extract still retain explicit
offline construction branches. Windows stress and runtime fallback enforcement
must follow before claiming the single-owner index gate complete.

### Approved-batch ownership continuation, 2026-10-25

The two remaining batch lookups now use IndexGateway callbacks on Core's
IndexService, preserving the deliberate no-refresh behavior. Static direct-index
construction debt is **6 → 4**: source/catalog promotion (two sites) and the
graph/extract explicit offline branches (two). This count does not close G1,
INDEX-04 enforcement, separate desk/lens stores, or INDEX-05 Windows stress.

The batch was also writing staging state/run JSONL from its background thread.
Its existing run/store semantics are retained, but batch-owned commits now
use the writer in foreground/background execution. The approved-set reservation
is short and serialized; orchestration releases the actor between stages.
Only reviewed first-party macros and this person-tier batch can opt into that
registry boundary; external tool registration still refuses it. Slow staged
inputs/DIK outputs receive preconditions, newer metadata/decisions survive,
and chapter-relation queue commits use a synchronous callback rather than
holding the actor over model IO.

Host status/explicit shutdown now include background batches. Cancellation
after a final stage remains resumable without replaying that stage; a late
batch-owned commit meets the closed writer instead of writing after lease
release. Failed runs remain visible in the existing browser banner. This is
not in-flight provider cancellation: nested registered read/review/OCR tools
retain their own wait behavior and need the planned ADAPT-04/06 work.
The wider boundary and remaining limits are in `staging-write-safety.md`.

Implementation: `ce88b04`. **113 focused tests passed**, including real-Core/thread
assertions, the full eight-stage no-provider path, preservation of person edits,
queue replay, stale input rejection, cancellation/resume, start-audit recovery,
hidden-path isolation and late shutdown results. Browser build and expanded
smoke passed, including failure/resume visibility and the existing picker.
Final frozen-source verification passed **1,103 tests, 2 skipped, 1 deselected
in 343.67s**, using the repository venv with `-o faulthandler_timeout=60`.
Output: `tmp/batch-ownership-full-2026-10-25-01.log`. Commands are recorded in
`regression-manifest.md`.
No paid provider calls or new model qualification were performed; nothing was
pushed. Source/catalog promotion is next, followed by enforcement/stress and
adapter completion. Adoption/dedupe, Session harness and integrated acceptance
remain open.

### Core catalogue-promotion continuation, 2026-10-25

`model_catalog_adopt` no longer obtains a direct Engine. The shared new-source
promotion path now separates read-only preparation, render-only SQL work,
guarded writer effects and embedding IO. Catalogue entries are individual
bounded actor operations with source/view/concept/evidence inventories, not
one transaction encompassing hundreds of models. Completed paths remain visible
on failure. Initial partial notes retain `needs_attention` across restart until
final verification succeeds; Settings surfaces these and normal conflict
checkpoints. Existing names are skipped, never auto-repaired or updated.

The static debt count falls **4 → 3**: staging's source/mixed-topic serving
path (one site), plus the graph/extract explicit offline branches (two).
G1/INDEX-04 enforcement and Windows/desk/lens concurrency work remain open.
The new shared promotion boundary is not yet wired to staging attachment
movement, whose current pre-validation mutation remains an explicit limitation.

SQL-only catalogue callbacks avoid repeatedly loading embedding models. Local
and already-enabled hosted embeddings update only the promoted source through
copied data, outside the SQLite worker; dimensions/finite values/configuration
and representation are checked, and a failed vector batch rolls back. An
unstarted hosted representation requires the existing explicit Settings start;
catalogue adoption cannot initiate that spend. Lexical mechanical findability
is checked separately; hybrid retrieval and route qualification are unchanged.
The per-entry writer can still be occupied by encoder IO: ADAPT transport
cancellation and finer writer-release work are not claimed by this slice.

Core tests cover thread ownership, no second Index, full bundle/idempotent
adoption, leases and preparation races, concurrent adopters, evidence collisions,
safe provider names, partial IO/conflict/restart outcomes, unchanged personal
qualifications, valid/invalid/stale embeddings, hosted first-start deferral and
SQL rollback. Implementation: `508959a`. **113 focused tests passed**; UI build
and expanded smoke passed. Frozen-source full verification passed **1,125 tests,
2 skipped, 1 deselected in 373.99s**, using the repository venv with
`-o faulthandler_timeout=60`. Output: `tmp/catalog-ownership-full-2026-10-25-01.log`.
Commands and local output are in
`regression-manifest.md`; detailed limits are in `staging-write-safety.md`.
No paid provider calls or pushes were made. Next: staging's complete new-source
and attachment inventory/migration, then ownership enforcement/stress and adapter
completion. Adoption/dedupe, the Session harness and release acceptance remain
open.

### Single-source staging acceptance continuation, 2026-10-25

Single new-source acceptance now shares the catalogue promotion planner and
Core-owned SQL callbacks. Its complete source/view/concept/staging/attachment
inventory and dependency snapshots precede approval. File effects remain on
VaultWriter. Managed raw/cleaned attachment copies preserve original project,
Inbox and staging inputs; collision suffixes preserve existing destination
files. Streaming fingerprints/copies bound attachment memory. Hidden-state
inputs, redirects and stale approval inputs refuse before publication.

Caught partial acceptance records completed paths, approved-content identity,
exact owned-source hash, copy identities and original provenance in the
existing staged record, provided it has not been externally edited. After
fresh review, a person can explicitly finish unchanged work across restart.
Changed source/content/inputs refuse; no automatic replay or agent repair is
introduced. The shared UI offers Finish acceptance and explains that deferral
or rejection does not roll back completed work. Re-ingestion/redrafting and
legacy multi-item acceptance cannot bypass this partial-work review.

The static debt count remains **3**: multi-item source/topic promotion still
uses staging's one direct-engine site, while graph/extract retain two explicit
offline branches. At the time of this slice, fresh-item rejection safety, full
cancellation, writer occupancy during encoder IO, INDEX-04 enforcement and
INDEX-05 Windows stress remained open; rejection target/attachment guards were
later delivered by `74c6081`. Source/files/SQL/staged state are not one
transaction;
crashes or failed progress persistence still require operation-log inspection.
This does not complete deployment adoption/dedupe or promise exactly-once
acceptance. Detailed scope and limits are in `staging-write-safety.md`.

**182 focused tests passed**, including 41 new Core/streaming/recovery checks;
browser build and expanded smoke passed. Implementation: `870f2e5`.
Full Python verification passed
**1,166 tests, 2 skipped, 1 deselected in 391.56s**; output is retained locally
at `tmp/source-promotion-full-2026-10-25-02.log`. The final UI-only author-label
correction was checked separately with build/smoke; no Core code changed after
that full run. Commands and the earlier development failures are recorded in
`regression-manifest.md`. No paid provider call or new route
qualification was performed. Nothing has been pushed. Next: multi-item
source/topic inventory and migration, then runtime ownership enforcement/stress
and adapter completion; adoption/dedupe, Session harness and integrated release
acceptance remain open.

### Source-only acceptance batches, 2026-10-25

Source-only batches now use Core callbacks and a shared guarded mutation plan,
not the direct-engine/move-attachment path. Copy destinations are reserved
across items before approval; duplicate source names are checked across kinds.
Shared snapshots must agree and the combined operation must fit the existing
200-file recovery bound. Previously committed batch writes advance only their
known hashes, so subsequent source/view/concept writes preserve earlier links
without rebasing human edits. Each item keeps its original session provenance.

Initial conflicts block before copying. Mid-operation conflicts stop the
remaining items and expose completed results/paths in the existing checkpoint
flow. Caught per-item IO failures retain item-local progress, allowing unchanged
items to finish; a stopped index stops later inputs without fallback. Partial
promotion still requires individual person review. Missing origin sessions
produce a separate handoff warning instead of an orphan log or a lost accepted
result. The shared UI shows this warning and does not auto-finish partial work.

This is a bounded writer operation, not a transaction, automatic recovery,
global dedupe or in-flight provider cancellation. Encoder IO can still occupy
the actor. The static debt count remains **3**: staging's mixed-kind/multi-topic
path plus graph/extract's explicit offline branches. INDEX-04 enforcement,
INDEX-05 stress and the adapter/adoption/
harness/release tasks are still open. The next staging slice must compose
taxonomy changes with source plans without silently changing approved scope.
No paid provider calls or new model qualification were performed; nothing was
pushed. See `staging-write-safety.md` for the current scope and failure limits.

**204 focused tests passed**, including 22 new source-batch checks. Browser
build and expanded smoke passed. Full-array rehashing remains a documented
large-attachment performance limit, not a claimed throughput improvement.
Implementation: `c48e6a0`. The final frozen-source full run passed **1,188 tests,
2 skipped, 1 deselected in 439.18s**. Local output:
`tmp/source-batch-full-2026-10-25-02.log`; exact verification commands and scope
are in `regression-manifest.md`. No broader release-gate closure is claimed.

### Mixed-kind/multi-topic acceptance, 2026-10-25

Registered staging acceptance now uses Core callbacks for every kind, removing
its last direct-engine call. Mixed calls compile a bounded pre-approval file
footprint, including future source/import member paths, then execute in caller
order. Each item replans derived text against the ledger of known Core writes,
not arbitrary fresh external bytes. Requests/prose remain fixed; new target or
dependency discovery pauses for another review. Later topic rows and source
refiling preserve earlier accepted rows, revisions and concept definitions.

Sources in mixed calls retain original attachments and their reserved copy
destinations. A source/import/revision note partially written by a failed item
cannot be modified by a later item before individual review. Caught topic
failure progress is item-local, does not overwrite an outside staged edit, and
can be explicitly resumed after restart when its recorded row remains intact.
The staging-only progress CAS cannot write policies. Topic names with colliding
Windows-safe view filenames now refuse before the later row is written.

Mixed previews preserve source coverage/sections/copy fields and revision merge
wording while declaring ordered replanning; they are not an exact future-state
simulation. Existing single-item failure shapes and person/agent permission
boundaries remain compatible. No UI or model-selection flow was redesigned.
Separate lens-store writes remain an explicit INDEX-05 concern, not part of a
new cross-resource transaction or automatic replay guarantee.

**185 focused tests passed**, including **27 new checks**, plus UI build/smoke.
The source/topic order and revision/refiling cases also passed nine targeted
repeats after two non-reproduced development acceptance failures. Their cause
was not established; no automatic retry or release guarantee was inferred.
The static direct-index debt falls **3 → 2** (graph/extract's explicit offline
branches). G1, INDEX-04 runtime enforcement and INDEX-05 Windows/desk/lens stress
remain open. Next: enforce/measure the remaining ownership boundary and staging
quarantine behavior, then adapter completion, adoption/dedupe, Session harness
and integrated release acceptance. Large-footprint rehash costs and encoder
writer occupancy remain limitations. No paid calls or route qualification were
performed, and nothing was pushed.

Implementation: `87e2460`. Final frozen-source full verification: **1,215
passed, 2 skipped, 1 deselected in 458.38s**, with no warnings; local output
`tmp/mixed-acceptance-full-2026-10-25-02.log`. The earlier development `01`
run is not final evidence: it started before the last preview compatibility
fix and exposed a distinct watcher thread PermissionError. That warning
prompted the narrowly scoped watcher continuation, not a claim to have
explained the two unreproduced acceptance failures.

### Watcher read-failure recovery, 2026-10-25

The polling watcher no longer terminates on a caught filesystem read failure.
It preserves failed observations for retry, blocks only an unreadable note,
and reports bounded non-secret watcher health through `/api/meta`. Heartbeats
keep their editor lease during a read lock; completed writes are not reported
failed merely because their post-write fingerprint cannot be read. Known
Core bytes clear a false edit on rescan; mismatching/unknown recovered bytes
remain subject to normal debounce. Human edits immediately after a Core save
cannot be hidden by its old suppression window. Partial directory scans do
not turn unseen known files into deletion events. Programming errors remain
visible rather than being retried forever.

This is not global watcher/adoption redesign, a new UI alert, automatic
mutation retry, runtime ownership enforcement, or Windows stress completion.
The two earlier non-reproduced acceptance failures remain unexplained. The
remaining order and gates above are unchanged.

Focused verification: **210 passed**, including **17 new watcher checks**;
thread-exception warnings were errors. UI build and full browser smoke passed
without a picker/staging redesign. Implementation: `89e609d`. Final frozen-source
full verification passed **1,232 tests, 2 skipped, 1 deselected in 422.29s**,
with thread-exception warnings treated as errors and no warnings reported.
Local output: `tmp/watcher-recovery-full-2026-10-25-01.log`.

### INDEX-04 serving gateway and Windows read exclusion, 2026-10-25

`ded98c0` closes the supported serving gateway/pack fallback slice of INDEX-04.
App and short-lived CLI Core Contexts carry an explicit Core mode; helpers
validate the service/vault before callbacks or any cached/direct engine use.
Missing, closed or foreign ownership never opens a replacement local index.
Core/MCP callers cannot select offline mode. Graph/extract APIs now require a
Core service or explicit `offline=True`; registered tools validate their
Context before choosing the compatibility branch. The three-position picker,
service selections, tool schemas and ordinary person approval flow remain
unchanged. Chat session attachment now goes through the existing person-call
path rather than constructing a Context without Core extras.

Extract network/cache IO now runs outside the SQLite worker, with copied
metadata obtained through the existing source-file callback. Static serving
construction debt falls **2 → 0**; reviewed infrastructure helpers remain.
The guard additionally catches new `open_index`/`run_index` calls outside
approved boundaries. Bare standalone Contexts retain the 2.x offline alias;
this is not a sandbox against arbitrary external Python/SQLite programs.

`e40a4a6` adds short process-local per-file exclusion between fingerprint
reads and atomic text/binary replacement. A native Windows test reproduces
an open reader denying replacement; controlled Core interleaving now waits
for its own reader to close without retrying a mutation or locking other
notes. Lock entries are weakly retained. A FILE_SHARE_DELETE experiment was
rejected after native testing; no Win32 shim remains. External editor/reader
handles can still cause an explicit failure, and large-file hash latency is
not bounded by this change.

An authoring development test failed with access denied at atomic replacement
and passed alone. The native regression proves a relevant failure mechanism,
not which handle caused that specific failure; the two earlier mixed failures
also remain unexplained. At the time of this ownership slice, INDEX-05 Windows
multi-client/WAL/desk/lens stress, rejection quarantine safety,
embedding/provider cancellation and G1 remained open. Commit `74c6081` later
added collision-safe rejection guards and strict registered-tool extract
revision/plan pinning. This ownership packet by itself does not certify full
extract parity.

**381 focused tests passed in 204.42s**, including **45 new ownership checks
and 7 file-access checks**. UI build and complete browser smoke passed,
including session attach, service selection, picker and staging workflows.
The first full run found one outdated fixture constructing MCP without a
Core; `d31cda5` moves its caller/session/forgery/restart checks to a coordinated
Core rather than relaxing the production gate. Its expanded follow-up group
passed **149 tests**. Final frozen-source full verification passed **1,284
tests, 2 skipped, 1 deselected in 434.41s**, with thread warnings treated as
errors and no warnings reported. Local final output:
`tmp/index-runtime-full-2026-10-25-02.log`. See `index-ownership.md` and
`regression-manifest.md` for exact boundaries, commands and the earlier failed
run. No paid model calls or pushes occurred. At the time, the next work was
INDEX-05 stress and staging quarantine/encoder waits; `74c6081` later completed
the rejection guards, while encoder occupancy, adoption/dedupe, the
Session-based harness and integrated release acceptance remain.

### INDEX-05 bounded native contention and store cleanup, 2026-10-25

Implementation `f11e98d` delivers the first bounded Core-API contention slice
of INDEX-05, not full gate closure. Deterministic tests exposed unclosed Desk
connections and failed lens-initialization cleanup. Desk now commits/rolls
back and closes; lens setup closes on failure. Per-store initialization is
serialized with explicit five-second busy timeouts. These stores retain their
schemas/journals and remain separate from the disposable Core index.
Automatic chat desk touches now use the Core writer.

A controlled Windows getter/prepared-writer fixture reproduced WinError 5.
Short per-file read exclusion now covers get_note, pane/script reads,
notes.load and Index.upsert's stat/text snapshot. Four interleavings check
the active reader's real path lock at the write boundary. Parsing/SQL remain
outside that read lock; no whole-vault/editor lock, mutation retry, new
permission or automatic recovery is introduced.

Nine repeated seven-worker fixtures completed **531 loopback requests,
378 category iterations and 54 checkpoints** with one index connection/SQL
thread per fixture, all store handles closed, no unfinished operations, and
asserted note/index/session/lens/desk state preserved. Per-fixture HTTP p95
ranged **235–281 ms** in small instrumented fixtures, not a capacity benchmark.
A separate human-edit test preserves active typing, allows unrelated notes,
creates one checkpoint for one write attempt, and requires a fresh explicit
MCP retry after lease release/quiet time; resolving the checkpoint alone does
not execute a write.

**301 focused tests passed in 147.92s**, including **18 new checks**. UI build
and full browser smoke passed with the generated bundle unchanged. Full-suite
frozen-source verification against `f11e98d` passed **1,302 tests, 2 skipped,
1 deselected in 449.18s**, with thread warnings as errors and no warnings
reported. Final local log: `tmp/core-concurrency-full-2026-10-25-01.log`.
Only a module docstring was clarified after that run; behavior is unchanged. See
`reports/2026-10-25-core-concurrency-validation.md` and the regression manifest.

INDEX-05/G1 remain open for sustained/large-vault and packaged Windows
contention, actual simultaneous adapters, external handles, the
supported-Python matrix and packaged acceptance. Encoder writer occupancy and
the remaining adoption/harness work are unchanged. Commit `74c6081` later
closed this slice's rename/delete snapshot, registered extract pinning and
rejection-guard gaps; `2e9df4a` later covered abrupt process death, while
authenticated Host force-stop remains open. No paid calls or pushes
were performed; the new native reproduction is not proof of the cause of the
earlier unreproduced mixed-acceptance failures.

### Claude continuation (2026-10-25)

Claude reviewed ChatGPT's 36 commits (`c9b7b25..60857ca`) and the packet it
left uncommitted at its usage limit, and finished that packet.

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| CORE-02A (reopened) | implemented | `344a49c` | Fail-closed stop: the lease and index stay held while the writer drain timed out or admitted work is still running; `close_runtime` returns False and a retry completes it. One counted admission barrier on every mutating App entry point. Reviewed by DeepSeek-V4-Pro: no defects that held up after checking the code. |
| ADAPT-02 | implemented | `344a49c` | Per-call identity verdict; a mismatched reply is a typed incompatibility before its tool calls run. |
| ADAPT-03 | implemented | `344a49c` | Redacted request/response session events through CORE-03. Reviewed by GLM-5.3: the fold lost a stored response's failure class, retry count and usage (fixed, with a round-trip test); the sink now skips a context with no vault and bounds the pre-session buffer. |
| ADAPT-04 | implemented | `d2f7f81` | `OpenAIChatAdapter` renders and parses; the provider keeps transport and auth. Goldens captured before the extraction prove byte-identical bodies and normalised replies (`tests/test_openai_chat_adapter.py`). Drafted by DeepSeek-V4-Pro. Suite: 1323 passed, 2 skipped, 1 deselected. |
| ADAPT-05 | implemented | `b242d8b` | `AnthropicMessagesAdapter`; goldens captured before the extraction prove byte-identical bodies, replies and the typed output-budget error (`tests/test_anthropic_messages_adapter.py`). Drafted by DeepSeek-V4-Pro; two review fixes. Suite: 1333 passed, 2 skipped, 1 deselected. |
| ADAPT-06 | implemented | `6aaf35b`, `999fe1a` | Endpoint URLs only from `adapters.openai_chat` (static test); `Host.local` with background embedding yielding to interactive turns; Clerk and OCR send through the shared transport with their error shapes kept (`retries=()` so a schema rejection is not retried); the runtime-is-none bypass is removed (a private `InvocationRuntime` instead), so identity checks cover every walk. Tests: `tests/test_approved_transports.py`, `tests/test_host_local_yield.py`. Drafts by GLM-5.3 and DeepSeek-V4-Pro. Suite: 1346 passed, 2 skipped, 1 deselected. |
| ADAPT-07 | implemented | `e8b5d15` | Two-step L1 continuation probe (contract 3): replay as the loop does, tool result with a token, final answer required; one-shot proposals no longer screen. Live run (owner-approved, 2 calls per route): MiMo-V2.6-Flash pass, returns `reasoning_content` in a tool loop; DeepSeek-V4.1-Flash pass, none. Report ([archived: `reports/2026-10-26-adapt07-continuation-probe.md`](ARCHIVED.md)). Drafted by DeepSeek-V4-Pro. Suite: 1357 passed, 2 skipped, 1 deselected. |
| ADAPT-08 | implemented | `b70af09` | Closed dialect vocabulary on expectation records; unknown dimensions/values fail the pack. Interpreted: `reasoning_replay` (never_replay), `output_headroom` (reasoning_reserve), `sampling_profile` (deterministic); the three tool dimensions are declared with provider_default only. Only exact reviewed records apply; bundled fingerprints unchanged, so both reviewed routes keep provider defaults. MiMo-V2.6-Flash's ADAPT-07 result is the evidence for a future `replay_on_tool_turn` record. Tests: `tests/test_model_dialect.py`. Drafted by DeepSeek-V4-Pro. Suite: 1376 passed, 2 skipped, 1 deselected. |
| ADAPT-09 | implemented | `c06d1b6` | Core-authored instructions are split into a byte-stable prefix plus a volatile state suffix. Working context, desk titles, adopted lenses, reply-review claims/names/counterquotes and assumptions are delimited user-role reference data immediately before the current request; a stable system policy denies that data instruction authority and case-insensitive delimiter lookalikes are escaped. Prior history remains ahead of the volatile context. Measurement ([archived: `reports/2026-10-26-adapt09-prompt-layout.md`](ARCHIVED.md)): the 8,000-character fixture increased uncached estimated input by 151 tokens while expanding the context-independent cacheable prefix from 5,756 to 6,252 characters; route-specific behavior remains disabled. Suite: 1383 passed, 2 skipped, 1 deselected. |
| ADAPT-04B | implemented | `6960d84` | First-party OpenAI/Anthropic transports, host-capacity waits and bounded retry backoff accept the turn cancellation event. Cancellation reaches the invocation runtime and Session as a typed, non-retryable `cancelled` outcome; `Loop` stops without an error and Core shutdown reaches an active provider call. The historical `Provider.chat` and duck-typed custom-provider ABI remains compatible. |
| ADAPT-10 | implemented | `6960d84` | Model-card evidence can propose a strict declarative expectation through existing staging, person/revision review and atomic personal-pack activation. The active loader independently refuses wildcard routes, unqualified dialect behavior, executable/template fields, missing provenance, bundled-record replacement and exact-route collisions. Rejection or failed activation changes no route. Signed/sharded global distribution remains deferred as planned. |
| ADAPT-11 | implemented | `6960d84` | Bare loops now default to task-sized bundles; explicit compatibility opt-out and helper allowlists remain. Oversized read results use loop-local content-addressed handles with bounded projections and exact chunked retrieval. Measurement ([archived: `reports/2026-10-26-adapt11-tool-surface.md`](ARCHIVED.md)): 133 tools / ~15,813 estimated schema tokens becomes 11 / ~1,241 (92.2% reduction); a 50,000-character result reconstructs exactly. |

Full suite on ChatGPT's tree before the two fixes: 1314 passed, 2 skipped,
1 deselected. The focused suites passed after them. G1 remains open
(INDEX-05 is partial).

### Adapter completion continuation (2026-10-26)

The post-ADAPT-09 packet closes ADAPT-04B, ADAPT-10 and ADAPT-11 in one
coherent invocation/loop boundary commit (`6960d84`). Work was split across
three delegated implementation lanes, then integrated and reviewed at the
Core boundary. The combined focused suite passed **184 tests**. Frozen-source
full verification passed **1,417 tests, 2 skipped, 1 deselected in 472.12s**.
No paid provider call, route requalification or push occurred.

The next blocking gate remains **INDEX-05/G1**: packaged Windows contention,
simultaneous real adapters, unsupported external handles, large attachments
and encoder writer occupancy, the supported-Python matrix and packaged-install
evidence. Authenticated Host force-stop was completed in `84b90a8`; bounded
large-vault and sustained native-Core traffic was completed in `ae00300`.
After G1, the next product wave is safe directory deployment (DEPLOY-01 onward),
followed by the Session-based harness, integrated acceptance and release
evidence. CORE-04B remains an optional managed-MCP bootstrap rather than a
prerequisite for the direct Core path.

### INDEX-05 snapshot and reviewed-file continuation (2026-10-26)

Commit `74c6081` closes three bounded correctness gaps without closing G1.
Index refresh/rebuild now uses active-handle byte snapshots, persists
nanosecond metadata and native identity, catches same-size replacements,
attempts rename/delete reconciliation for up to three passes, reports
non-convergence, and removes stale component rows. Registered extract-tool
materialization is bound to one reviewed survey tree revision and a
deterministic token for the exact plan; direct Python compatibility derives
both pins internally. Fresh staging rejection
uses a prepared collision-safe quarantine target and fingerprints complete and
partial source attachments while retaining originals for recovery.

Independent cross-review found seven concrete defects across those lanes; all
were corrected before verification. The dedicated group passed **69 tests**,
the combined index/watcher/extract/staging group passed **310 tests**, and the
frozen-source suite passed **1,435 tests, 2 skipped, 1 deselected in 502.77s**.
The first combined run had one watcher quiet-window timing failure that was not
reproduced again during that packet; the related group, five direct
repetitions, the complete combined rerun and the full suite all passed without
weakening the assertion. It later recurred under full-suite load and `f3b0508`
isolated the revision/CAS fixture from the independently tested watcher. Detailed
scope, environment disclosure and limits are in the continuation report ([archived: `reports/2026-10-26-index05-snapshot-continuation.md`](ARCHIVED.md)).

INDEX-05/G1 remains partial. Encoder work still occupies an enclosing writer
call, and sustained/large-vault, authenticated Host force-stop under mixed
traffic, simultaneous real adapters, external handles, supported-Python and
packaged-install evidence remain outstanding.

### INDEX-05 process-interruption continuation (2026-10-27)

Commits `2e9df4a` and `f3b0508` close the abrupt-process-death portion of the
mixed-traffic recovery boundary without closing INDEX-05/G1. A real coordinated
Windows child Core admits a person write and search, an MCP write, a checkpoint
mutation and an Obsidian heartbeat. Deterministic barriers then hold one
Markdown mutation after its durable `running` record but before its terminal
operation record, while an IndexService transaction has an uncommitted WAL
write. The child exits
with `os._exit(97)`.

A normal successor refuses the stale lease; explicit takeover creates exactly
one stable `operation_recovery` checkpoint and performs no replay or repair.
The already-applied Markdown remains, the queued write remains absent, the
Session chain verifies, the in-memory editor lease does not survive, the WAL
probe rolls back, SQLite integrity is `ok`, refresh converges to the Markdown
bytes and metadata, and no orphan chunk/facet/link/component rows remain. A
second clean restart creates no duplicate recovery.

The fixture also exposed a Windows lease-probe edge case: a live owner can deny
opening or reading `vault.lock` through a second CRT handle. That failure now
becomes `LeaseHeldError` only when the sidecar identifies an exact live foreign
process, including `process_start`; ownerless and legacy-unpinned permission
failures remain ordinary filesystem errors.

The corrected crash scenario passed five consecutive runs, and the focused
lifecycle/index group passed **66 tests in 31.92s** with thread warnings treated
as errors. The first full run exposed and the second commit removed a
pre-existing race between the revision/CAS fixture and the separately tested
watcher quiet window. Frozen-source full verification passed **1,438 tests,
2 skipped, 1 deselected in 468.12s (7m48s)**. Detailed
commands, review corrections and limits are in the process-interruption report ([archived: `reports/2026-10-27-index05-process-interruption.md`](ARCHIVED.md)).

INDEX-05/G1 remains partial. This packet covers abrupt process death, not the
authenticated `HostManager.stop(force=True)` path. Sustained/large-vault
traffic, simultaneous real adapters, unsupported external handles, encoder
writer occupancy, the supported-Python matrix and clean packaged-install
evidence remain outstanding.

### INDEX-05 authenticated Host force-stop continuation (2026-10-27)

Commit `84b90a8` closes the authenticated Host force-stop portion of the
mixed-traffic recovery boundary without closing INDEX-05/G1. A real
Host-managed Windows child admits person, MCP and checkpoint work, holds a
durable Markdown mutation before its terminal operation record, keeps an
uncommitted WAL transaction open, registers an Obsidian heartbeat and receives
an external edit.

A non-force stop returns `409`, exposes active work and leaves the child alive.
The explicit force request closes admission and attempts the bounded drain. If
the writer remains active, `close_runtime()` persists only the truthful
`admission_closed`, `work_cancelled`, failed `writer_drained` and
`shutdown_pending` phases; it does not claim that the index closed or lease was
released. Host teardown exits the exact child normally and removes its
PID/token-scoped connection record, with no process-kill fallback. The Host
wait is 25 seconds so it exceeds the Core's five-second active-work grace plus
ten-second writer drain and teardown margin.

The stale lease then refuses ordinary acquisition. Explicit takeover creates
one non-replaying recovery checkpoint, retains the already-applied Markdown,
omits the queued write, rolls back the WAL probe, verifies the Session chain,
loses the old editor lease, restores exact index metadata and leaves no orphan
child rows. The pending phase record is per-user diagnostics, not ownership
authority, and a successful same-process retry replaces it with the completed
phase sequence.

The focused lifecycle/recovery group passed **49 tests in 32.78s**. Frozen
source full verification passed **1,439 tests, 2 skipped, 1 deselected in
506.43s (8m26s)**. Exact commands, environmental limits and the boundary are
in the Host force-stop report ([archived: `reports/2026-10-27-index05-host-force-stop.md`](ARCHIVED.md)).

INDEX-05/G1 remains partial. Sustained/large-vault traffic, simultaneous real
adapters, unsupported external handles, encoder writer occupancy, the
supported-Python matrix and clean packaged-install evidence remain outstanding.

### INDEX-05 large-vault and sustained-traffic continuation (2026-10-27)

Commit `ae00300` closes the bounded Markdown scale and sustained native-Core
traffic portions without closing INDEX-05/G1. Two explicit slow fixtures keep
machine speed as characterization data rather than a release threshold.

The large-vault fixture builds 5,000 notes / 24,190,000 bytes. It verifies an
exact initial build, zero payload snapshots on a stable refresh, and exact
incremental work for 50 modifications, 25 renames and 25 deletions. A second
stable refresh again performs zero payload reads. Index paths, normalized
hashes and nanosecond/native-identity metadata match the filesystem; SQLite is
integral and outside a transaction; child tables have no orphans; and the one
IndexService worker, instance, queue and connection close cleanly.

The sustained fixture runs 30 two-barrier rounds across six workers and 750
seed notes: Browser/person and MCP writes, same-size restored-mtime replacement
plus rename/delete/create, Obsidian heartbeat/edit/release, search/index-status
reads and refresh/checkpoint maintenance. All 180 iterations converge to 820
final notes with one index connection, 30 checkpoints, complete operation
records, no surviving document lease and successful post-stop vault-lease
acquisition. The real loopback HTTP contracts are exercised; separate packaged
adapter processes are not claimed. Brief Windows sharing conflicts have a
bounded measured retry; the final run needed none.

The final sequential slow group passed **2 tests in 110.81s**. The default
focused companion passed **18 tests, 2 deselected in 17.82s**. Frozen-source
default verification passed **1,439 tests, 2 skipped, 3 deselected in 481.36s
(8m01s)**. Exact metrics, review corrections and environmental disclosure are
in the scale/sustained report ([archived: `reports/2026-10-27-index05-scale-sustained.md`](ARCHIVED.md)).

INDEX-05/G1 remains partial. Simultaneous packaged real adapters, unsupported
long-lived external handles, large attachments and encoder writer occupancy,
the supported-Python matrix and clean packaged-install evidence remain.

### INDEX-05 packaged-adapter prerequisite continuation (2026-10-27)

Commit `bcf687a` closes several prerequisites for packaged-adapter acceptance
without claiming that acceptance. Setup now selects only supported CPython
3.11--3.13 interpreters, treats an explicitly requested interpreter as a
contract rather than silently falling back, and rejects an unsupported
existing virtual environment. Release construction validates one exact Core
version and its adapter form across Python metadata, the Obsidian source and
built manifests, npm lock metadata, and the Cowork plugin manifest.

Host discovery now publishes the non-secret process-start identity. Before
returning a bearer token, the Obsidian adapter asks the authoritative installed
Core CLI to validate the exact PID, process start, vault and loopback endpoint;
its graceful stop wait is aligned with the Host's 25-second window. Static
contract tests pin that ordering and timeout, while the regenerated Obsidian
bundle contains the reviewed TypeScript behavior.

The focused Python group passed **41 tests in 12.41s**. Obsidian `build` and
`check` passed, and the release-version checker reported Core `2.1.0.dev0` and
adapter `2.1.0-dev`. A fresh release-candidate build on the normal host with
Python 3.11, `-SkipTests` and `-SkipUi` completed and included the standard and
service expectation JSON resources in the wheel. The first sandbox attempt
reached the metadata gate but could not resolve build dependencies because
the sandbox blocked PyPI/DNS; the successful host rerun replaces that
environment-only attempt. Exact commands and boundaries are in the
prerequisite report ([archived: `reports/2026-10-27-index05-package-prerequisites.md`](ARCHIVED.md)).
Frozen-source default verification passed **1,453 tests, 2 skipped, 3
deselected in 1,025.42s (17m05s)**.

INDEX-05/G1 remains partial. This packet does not execute simultaneous
packaged Browser/Cowork adapters, a real Obsidian installation, Python
3.12/3.13 clean-wheel smoke, a full clean packaged install, or a signed stable
bundle. Unsupported long-lived external handles, large attachments and
encoder writer occupancy also remain open.

### INDEX-05 clean installed-wheel continuation (2026-10-27)

Commit `6fb2389` adds an executable artifact-acceptance boundary. A fresh
virtual environment outside the checkout installs the exact wheel with its MCP
extra after removing `PYTHONPATH` and `PYTHONHOME`. The smoke proves the import
and distribution belong to that environment, validates the packaged UI and
expectation resources plus both console scripts, and initialises a new vault.

The installed Host Core starts on a dynamic loopback port and serves the
packaged entry point, JavaScript, stylesheet and authenticated metadata. The
installed Cowork-compatible MCP command lists 140 tools and calls read-only
`vault_status` through that live Core. Authenticated graceful stop then leaves
neither vault-lease metadata nor a Core discovery record. Failure cleanup is
armed before parsing the startup response so a malformed result cannot strand
the child.

The independent CPython 3.11 replay passed with installed version
`2.1.0.dev0`. The fast contract passed **6 tests in 0.13s**, and the normal-host
focused group passed **19 tests in 4.59s**. PowerShell and workflow-YAML syntax
checks passed. The configured Windows CI matrix covers 3.11, 3.12 and 3.13;
candidate and stable workflows gate their Core wheel, with the stable smoke
using the reviewed offline wheelhouse. Those hosted workflow jobs have not run
in this local evidence packet. Frozen-source default verification result:
**1,459 passed, 2 skipped, 3 deselected in 518.59s (8m38s)** against
implementation commit `6fb2389`. Exact commands and environmental disclosure
are in the installed-wheel report ([archived: `reports/2026-10-27-index05-installed-wheel-smoke.md`](ARCHIVED.md)).

INDEX-05/G1 remains partial. Python 3.12/3.13 execution evidence, simultaneous
packaged Browser/Cowork hosts, real Obsidian, a signed stable bundle,
unsupported long-lived external handles, large attachments and encoder writer
occupancy remain open.

### INDEX-05 packaged Browser/Cowork continuation (2026-10-27)

Commit `788540e` adds simultaneous packaged-adapter acceptance without
claiming the external host applications. A fresh environment installs the
exact candidate wheel, safely extracts the actual Cowork ZIP and validates its
root `.mcp.json`. The declared `resource-librarian mcp --tier contribute`
command must resolve inside that isolated environment before it is executed.

An installed Edge page renders the UI served from the wheel, completes startup
API calls and drives a read-only Search. It then remains connected while the
packaged Cowork command lists **140 tools** and calls read-only `vault_status`
through the same installed Core. After MCP completes, that same page rechecks
authenticated metadata. The harness observes exactly one Core and finishes
with an authenticated graceful stop, no lease metadata and no discovery
record. The page token is environment-only and is removed before the browser
child launches.

Node, PowerShell and workflow-YAML syntax checks passed. The combined fast
contracts passed **11 tests in 0.21s**, and the normal-host Browser/Cowork/Host
focused group passed **44 tests in 27.06s**. Frozen-source default verification
result: **1,464 passed, 2 skipped, 3 deselected in 500.98s (8m20s)** against
implementation commit `788540e`.
Exact commands and boundaries are in the
packaged-adapter report ([archived: `reports/2026-10-27-index05-packaged-adapters.md`](ARCHIVED.md)).

INDEX-05/G1 remains partial. Hosted CI execution, Python 3.12/3.13 runtime
evidence, the real Claude/Cowork host UI, real Obsidian, a signed stable
bundle, unsupported long-lived external handles, large attachments and encoder
writer occupancy remain open.

### INDEX-05 unsupported external-handle continuation (2026-10-27)

Commit `ef143be` characterizes two deliberately unsupported Windows states
without pretending to coordinate arbitrary third-party processes. A native
foreign handle opens a Markdown note without delete sharing, so the Core's
atomic same-path replacement returns a bounded, explicit `PermissionError`.
The original bytes, revision and index row remain intact, no temporary file is
left, the writer and an unrelated note remain usable, and an explicit retry
after releasing the handle converges with a failed-then-done operation trail.

A separate query-only SQLite connection holds a read transaction across six
coordinated refreshes. Core writes, reads and integrity checks continue.
`IndexService.checkpoint()` now returns SQLite's passive-checkpoint counters
and a derived completion flag, while callers that ignore its result remain
compatible. The pinned reader produces retained WAL frames without waiting or
false completion; after it closes, an explicit checkpoint completes with one
owned connection and clean worker teardown.

The combined external-handle/revision/file-access/concurrency group passed
**29 tests, 1 deselected in 23.16s**. Frozen-source default verification:
**1,466 passed, 2 skipped, 3 deselected in 485.52s (8m05s)** against
implementation commit `ef143be`. Exact
commands and boundaries are in the
external-handle report ([archived: `reports/2026-10-27-index05-external-handles.md`](ARCHIVED.md)).

This closes fail-safe and explicit-recovery acceptance for unsupported foreign
file and SQLite handles; it does not make them supported or bound how long a
third party may retain one. INDEX-05/G1 remains partial for large attachments
and scan amplification, encoder writer occupancy, hosted matrix/signing
evidence and external real-host execution.

### INDEX-05 large-attachment characterization (2026-10-28)

Commit `901ec65` adds a slow real-promotion characterization for **80 MiB** of
managed attachment input: a 64 MiB raw document and a 16 MiB cleaned document.
The acceptance path retains both originals, publishes byte-exact copies with
matching SHA-256 digests, records the accepted and indexed source, leaves no
attachment temporary file, passes SQLite integrity, drains both Core queues
and closes the writer and index worker cleanly.

Every instrumented attachment read was explicitly sized at no more than **1
MiB**. While the first attachment scan was paused, Browser and Cowork/MCP reads
completed in **0.047s**, demonstrating continued unrelated read progress. The
independent slow run passed **1 test in 7.18s**; its acceptance work took
2.859s on this host. The default source-promotion companion passed **41 tests,
1 deselected in 25.86s**.

This is work-shape evidence, not a latency or RSS benchmark. It exposes the
remaining cost clearly: **2,332,033,024 bytes** were read in **2,279 calls**,
or **27.8x** the logical attachment size. Frozen-source default verification:
**1,466 passed, 2 skipped, 4 deselected in 497.98s (8m17s)** against
implementation commit `901ec65`. Exact
commands, metrics and boundaries are in the
large-attachment report ([archived: `reports/2026-10-28-index05-large-attachments.md`](ARCHIVED.md)).

INDEX-05/G1 remains partial. The next local packet is the now-measured
attachment scan-amplification reduction, followed by encoder writer occupancy.
Hosted matrix/signing evidence and execution in external real host
applications remain separate.

### INDEX-05 attachment scan-reduction continuation (2026-10-28)

Commits `6e1a355` and `fd8a0ca` add an auditable external-delegation runner
and close the measured single-source attachment scan-amplification packet.
DeepInfra supplied a mapper, builder and independent critic/reducer across
three model families; every proposal remained untrusted. The Qwen patch was
rejected, model false positives were recorded, and a stack-attributed local
measurement selected the final correction.

The promotion guard now has an explicit single-source copy inventory.
Intermediate text/config and embedding checks skip those attachment paths;
streamed hashing, post-EOF source validation, destination CAS and the final
full source/destination check remain. `DocumentLeases.note_core_write` accepts
an optional exact fingerprint so the streamed digest can suppress the watcher
without immediately rereading the new large destination. A later watcher
observation still fingerprints and rejects mismatching outside bytes.

The explicit 80 MiB slow fixture passed at **603,979,776 bytes / 7.2x**, with
1 MiB peak reads and a 0.047s concurrent Browser/Cowork sample. The focused
watcher/promotion/staging group passed **102 tests**. Frozen default
verification passed **1,471 tests, 2 skipped, 4 deselected in 510.94s
(8m30s)**. The packet report ([archived: `reports/2026-10-28-index05-attachment-scan-reduction.md`](ARCHIVED.md))
records provider request IDs, token use, cost, accepted/rejected findings and
non-claims.

INDEX-05/G1 remains partial. Encoder writer occupancy is the next local
packet. Hosted matrix/signing evidence and execution in external real host
applications remain separate.

### INDEX-05 and G1 closure (2026-10-28)

The owner closed INDEX-05 on its own done-when column: concurrent
read/write/WAL stress fixtures for browser, Obsidian, Cowork, agent, refresh,
checkpoint and writer activity, with no `SQLITE_BUSY`, cross-thread use, lost
write or false lease state, and checkpoints only through IndexService. The
local packets above cover that scope, ending with the encoder writer release
(`33fb3b5`); the full suite passed 1476 tests, 2 skipped, 4 deselected.

What still needs real external environments moved rather than being dropped:

- **ACCEPT-02:** simultaneous real Browser/Obsidian/Cowork adapters under mixed
  traffic, the real Claude/Cowork interface, real Obsidian with SecretStorage,
  and real external file handles.
- **RELEASE-03:** hosted Python 3.12/3.13 matrix execution and signed stable
  bundles.

With CORE-02A's lifecycle criteria met, INDEX-04's serving-path ownership
enforced and INDEX-05 closed, **G1 is green on local evidence**. Claims that
depend on the moved items (a stable desktop release, packaged multi-client
behaviour in real host applications) still wait for ACCEPT-02 and RELEASE-03.
Next in order: CORE-04B if a managed MCP start is wanted, then DEPLOY-01.

### DELEG-01 delegation receipts and one ledger (2026-10-29)

The first row the agent-workflow sprint proposed. Every agent's DeepInfra spend
is now in one ledger, `tmp/deepinfra-delegation/ledger.json` (schema 2), with
named budget pools: `claude` ($8), `shared` ($12) and `codex-overseer` ($5).
The two schema-1 ledgers were migrated with byte-for-byte backups
(`*.schema1.json`). Three stray record sets were imported as marked entries:
the Claude scratchpad ledger (25 calls, $0.5457, replacing its one-line lump
entry), the scratchpad reader logs (20 calls, $0.4468, previously in no
ledger) and the overseer ledger (14 calls, $0.3573). Re-running an import adds
nothing.

Behaviour changes in `scripts/delegate_deepinfra.py`:

- **Duplicate guard.** An identical request is refused while an earlier one is
  in flight or unreconciled. The check is atomic with the reservation.
- **Interrupted and failed calls.** An interrupted or timed-out call keeps its
  reserve as `uncertain`. A definite provider rejection is `failed` and costs
  nothing.
- **Truncation.** A truncated reply exits with code 3 unless
  `--allow-truncated` is given.
- **Saved request and response.** The exact request body and the raw response
  are written beside the receipt. The response is written before parsing, so a
  crash after the reply can be reconciled from it.
- **Joins.** Receipts and ledger entries carry the pool, plan task, role,
  parent run, agent and host, the attempt number, and the cost basis.

`scripts/delegate_ledger.py` provides `migrate`, `import-calls`, `reconcile`,
`accept` (acceptance with history), `summary` and `check-prices`.

**Rate cards.** The first live price check found three stale cards, the three
the sprint had flagged. GLM-5.3 is $0.90/$4.00 per million tokens, not
$0.45/$2.00. Both DeepSeek-V4.1-Flash cards are $0.20/$0.60. The cards are
corrected. Earlier GLM-5.3 and Flash entries keep the lower historical
estimates; DeepInfra's invoice is authoritative.

**Open entry.** One legacy `started` entry, the INDEX-05 attachment mapper
(reserve $0.0059), migrated as `uncertain` and is left for the owner to
reconcile.

**Delegation.** Both scripts were drafted by DeepSeek-V4-Pro in two parallel
calls ($0.068) from one specification. Claude reviewed them and made these
fixes:

- the runner used the local date, not UTC;
- it wrote the request file before the reservation;
- it saved the receipt only after settlement on failure;
- the ledger tool duplicated runner helpers;
- it put the legacy packet hash in the request-hash field;
- it migrated without the lock;
- its `reconcile` could not find the response after a crash.

Tests: `tests/test_deepinfra_delegation.py`, 31 tests, including an
interruption drill (an interrupted call neither loses its charge nor repeats)
and a crash-after-reply reconcile. A live canary through the new path cost
$0.000015. Full suite: 1,503 passed, 2 skipped, 4 deselected (8m10s).

### DELEG-11 work-package contract (2026-10-29)

[`docs/delegation-work-package.md`](delegation-work-package.md) defines the unit
of delegated development work. Each package has four parts:
- **admission**, written before delegation and then frozen;
- **worker ownership**, in which the controller (today the lead) applies the
  patch, runs the checks and allows at most two repair rounds;
- **evidence-bearing completion**, recorded by the controller and not the
  worker;
- **escalation and resumption.**

The field names come from the runtime harness's `AuditedSubtaskContract` and
`ExecutionReport`/`AuditReport`, so that HARNESS-02/05/07 can absorb the record
later. The schema is
[`docs/schemas/delegation-work-package.schema.json`](schemas/delegation-work-package.schema.json),
and `scripts/check_work_package.py` enforces the rules that span fields:
- an implementation package needs an oracle check covering a behaviour
  predicate;
- each `covers` entry names a real predicate, and no id repeats;
- no protected target is also writable;
- repair rounds stay within the budget;
- an accepted completion needs intact protected targets, a matching base
  revision and every predicate met;
- each behaviour predicate needs a passing check run by the controller or lead,
  never a worker's claim.

`--verify-hashes` re-reads protected targets from the completed commit.

[`docs/examples/work-package-ADAPT-05.json`](examples/work-package-ADAPT-05.json)
reconstructs ADAPT-05 as a package:
- base `4e9df38`;
- eight protected golden files, whose hashes verify at `b242d8b`;
- three predicates (behaviour, applies-and-runs, integrates);
- ledger run `import-scratchpad-ledger-2c92b15d8da3`, at $0.0053.

Its declared gaps say what was not recorded at the time: changed-file hashes and
per-check logs.

`jsonschema` (already installed through `mcp`) is now declared in the `dev`
extra.

**Delegation.** DeepSeek-V4-Pro drafted the schema and the example in one call
($0.018, run `20261029T044814-996217f0`). The schema was used with these fixes:
- `minLength` on identifiers;
- a pointer from the schema comment to the checker.

The contract page, the checker and the 14 tests are Claude's. Full suite: 1,517 passed, 2 skipped, 4 deselected (8m21s).

### DELEG-03 packet lint, runner gate and diff-scope guard (2026-10-29)

**Lint.** `scripts/check_work_package.py` now lints admission:
- the drafter and reviewer must come from different model families, so
  GLM-5.3 and GLM-5.3-Flash count as one;
- every check runs under the repository venv;
- `owner_host_gate` must be set when a §3.2 Windows file is writable;
- a protected target may not sit inside a writable directory.

`conformance()` counts the §3.3 fields a package fills, which makes metric M9
measurable from now on.

**Runner gate.** `scripts/delegate_deepinfra.py --work-package` lints the
package before any paid call. It also refuses:
- an export outside the package's read and write targets;
- a pool that differs from the package's;
- a task id that differs from the package's.

It takes the per-task budget from the package and enforces its call limit
atomically with the reservation. The receipt records the package hash and its
conformance.

**Guard.** `scripts/check_diff_scope.py` checks a worktree, a commit range or a
patch file before a change lands. It refuses:
- files outside the write targets;
- forbidden or protected files;
- deletions, renames and binaries;
- test edits that remove a test function, reduce assertion lines, or add a
  skip or xfail.

**First run on real history.** Run over the real ADAPT-05 commit, the guard
found both source changes in scope. It reported all eight golden files,
because they were committed together with the change and not in the base. The
contract now requires protected fixtures to be committed in `base_revision`
before delegation, and the example records the historical gap.

**Delegation.** DeepSeek-V4-Pro drafted the guard in one call ($0.020, run `20261029T050540-b3a8f89b`). Claude rewrote
the parser and fixed these defects:
- `group(2)` on a one-group regex, which crashed on any removed test;
- removed lines beginning `--` were dropped as headers;
- octal path escapes decoded as Latin-1;
- paths with spaces were split wrongly;
- copies flagged their unchanged source.

Most important, the draft ran `git diff --no-index /dev/null PATH` for
untracked files. Native Windows git cannot open `/dev/null`, and that error
exits 1 like a successful diff, so every new file passed silently. New files
are now turned into a diff from their bytes. Claude wrote the lint and the
runner gate.

Tests: 14 guard tests against real temporary git repositories (deleted test,
rename, weakened assertion, fixture edited by the worker, skip, binary,
untracked file, quoted UTF-8 path); 5 lint tests; 6 runner-gate tests.
Full suite: 1,542 passed, 2 skipped, 4 deselected (8m13s).

### DELEG-06 delegation controller and first live pilot (2026-10-29)

`scripts/delegation_controller.py` owns the execution half of a work package.
The hosted model only proposes; the controller does everything else:
- **Admission.** It admits the package. Owner-host packages stay lead-led.
- **Base and environment.** It requires the protected fixtures to be committed
  at `base_revision`, and checks the interpreter and the `pyproject.toml`
  hash.
- **Worktree.** It works in a detached worktree at the base, with that
  worktree's `src` first on `PYTHONPATH` (the BASE-02 checkout guard accepts
  this).
- **Before-state.** It confirms the oracle and regression checks fail or pass
  as admitted. A "fail" must be pytest exit 1 or 2; a check that cannot run
  proves nothing and escalates `ambiguity`.
- **Worker call.** It asks the worker, through the runner (`--work-package`,
  `--export-root`), for whole files in `<<<FILE path>>>` blocks.
- **Scope and checks.** It writes the files, runs the diff-scope guard, then
  runs every declared check itself.
- **Repair.** A failed check, or a truncated or empty reply, goes back to the
  worker for at most `max_repair_rounds`.
- **Result.** On success it commits the candidate, which is the artifact.

The completion record carries only `ran_by: controller` evidence.

**Live pilot.** The pilot task was to add `--json` to `check_work_package.py`.
The oracle was committed first, so the base was the oracle commit. Package:
`tmp/delegation-pilot/package.json`; worker DeepSeek-V4-Pro. There were three
runs:
1. **No paid call.** The out-dir was relative, so `PYTHONPATH` pointed nowhere
   and the BASE-02 guard refused the checks (exit 4). This exposed that a check
   that could not run had satisfied an oracle admitted to fail. Both are fixed.
2. **One call ($0.0134), rejected.** The worker wrote `<<<FILE path="...">>>`,
   echoing the runner's packet style, and the controller treated that as an
   out-of-scope path. The parser now accepts the form, and the instruction
   gives a literal example.
3. **One call ($0.0134), accepted in round 0.** The oracle, the regression
   check and the full suite all passed inside the worktree (1,546 passed). The
   protected oracle was untouched. The candidate was a 15-line diff to `main()`.

The lead reviewed the diff and landed it unchanged: the oracle as `9a37a34`,
the candidate as `6e7af59`, keeping the controller's authorship. The lead then
added `--json` to the docstring and the contract page.

**Delegation.** DeepSeek-V4-Pro drafted the controller ($0.047). Claude fixed
these defects:
- `escalation`/`resume` were written inside `completion`;
- unusable or truncated replies escalated instead of costing a round;
- the repair context reused stale logs;
- `open_run_ids` listed every run;
- protected-fixture state was hard-coded on reject;
- the two pilot defects above.

Claude also added a bytecode and pytest-cache guard, because checks must not
leave untracked files for the scope guard to see. Tests: 15 controller
scenarios against a toy repository with a fake worker (no paid calls), plus a
runner test for `--export-root`.

**What is not shown.** One accepted pilot is a feasibility result, not a
saving. Remaining lead effort (R) was not measured, so the kill criterion and
the go, narrow or stop decision wait for E2'. The pilot also needed the lead to
write the oracle and the brief, about the same amount of text as the change.
Full suite on master after landing: 1,561 passed, 2 skipped, 4 deselected (8m50s).

### E2' design (2026-10-29)

E2' is the measurement DELEG-06's kill criterion needs. It asks whether a
managed package (arm C) cuts the lead's effort against the lead working
directly (arm A) and against one-shot delegation as practised (arm B), at
equal quality. The protocol is
`docs/experiments/e2-prime-protocol.md` ([archived: `docs/archive/v2-history/experiments/e2-prime-protocol.md`](ARCHIVED.md)).

**Design.**
- Each of 12 behaviour-preserving refactor tasks is done three times from one
  frozen base: one fresh session and one worktree per arm, with the arm order
  balanced and seeded.
- The tasks are six large and six medium targets, chosen by an AST screen for
  functions outside the owner-host files with no writer, network, thread,
  file-write or subprocess calls. They are listed in
  `docs/experiments/e2-prime-tasks.json` ([archived: `docs/archive/v2-history/experiments/e2-prime-tasks.json`](ARCHIVED.md)).
- The experimenter prepares each base before any arm runs: characterization
  tests (regression), a structure test that fails before the change (oracle),
  and held-out cases kept outside the repository (escaped defects).

**Measurement.** `scripts/e2_effort.py` meters lead effort from the Claude Code
session logs, subagent logs included. Each API response is counted once by
message id, and client-written `<synthetic>` records are skipped. It reports
metric M1's weighted index, tokens by component, requests and active time,
and joins delegate spend from the ledger by task id. R is the arm's effort
divided by the direct arm's effort on the same task.

**Not yet run.** The decision rule (stop, narrow or claim) is proposed and
waits for the owner's confirmation. Stage A0 (three tasks, nine sessions)
needs the owner's approval of its lead quota.
Full suite: 1,566 passed, 2 skipped, 4 deselected (8m58s).

### E2' Stage A0 bases prepared (2026-10-29)

The three Stage A0 tasks have frozen bases: `e2/base/T06` (`53ffc2a`),
`e2/base/T07` (`a49afb0`) and `e2/base/T10` (`cf25eef`). They are never merged
to master. Each base adds two test files:
- **Characterization tests.** These pin the target's behaviour (T06 47 tests,
  T07 32, T10 12). Each passes at its base and executes every statement of its
  target, checked by a statement trace of the target.
- **A generated structure oracle** (`scripts/e2_structure.py`). At the base it
  fails only on the target's length.

The oracle also freezes every function's length at the base. A refactor that
moves the body whole into one new helper therefore fails. This shortcut was
found while preparing the oracle, and `tests/test_e2_structure.py` pins it
alongside a real split, a new public name and a changed signature.

Held-out cases (T06 20, T07 8, T10 5) are in
`C:\Users\jakem\Librarian-E2-holdout\`, outside the repository; all pass at
their bases. The registry records each base sha, the committed hashes of its
test files and the held-out file's hash.

**Delegation.** DeepSeek-V4-Pro drafted the T06 and T07 characterization and
held-out files (two calls, $0.060, task id `E2-PREP`). The trace and test runs showed
five drafted expectations that the base contradicts, and each was corrected to
the base's actual behaviour after checking the code:
- a protocol-version message the draft derived from the key name;
- an expiry case that the expired check reached first;
- an ambiguous-enum case that used an exact value;
- a check order assumed backwards;
- control characters that are stripped before the enum match.

One case was added for the last uncovered statement. Claude wrote the T10
characterization from goldens captured twice at the base: both captures were
identical, and one weak held-out case was strengthened.

**Still needed before any arm runs:** the owner's confirmation of the decision
rule and approval of Stage A0's nine lead sessions.
Full suite on master: 1,571 passed, 2 skipped, 4 deselected (8m56s).

### E2' Stage A0 result (2026-10-29)

Nine arms ran as pre-registered: three tasks, each done direct (A), by one-shot
delegation (B) and by the managed controller (C), in fresh sessions and
separate worktrees. The
A0 report ([archived: `reports/2026-10-29-e2-prime-a0/README.md`](ARCHIVED.md)) has the data.

**Quality was equal.** All nine changes pass scope, the protected-test
hashes, the oracle, the characterization tests, every held-out case and the
full suite at their final commits. A blinded review by Qwen3.5-397B found no
adjudicated defect.

**Effort was not.** R is lead effort relative to the direct arm, using M1's
weighted index:
- mean R(B) is **1.46** (0.78 to 2.13);
- mean R(C) is **2.51** (0.96 to 4.06).

The direction held on every task. Under the confirmed decision rule (stop if
mean R(C) is 0.8 or more), the result is **stop for this class**, so Stage A
is not recommended.

**Why.**
- The direct tasks were small: about 12 requests and about 12 minutes each. The
  fixed handoff cost of delegating was larger than the whole task.
- The controller delegated in only one of three tasks. It asks for whole-file
  replies, and the runner caps output at 16,384 tokens, so `hosts.py` (74 KB)
  and `app.py` (245 KB) cannot come back whole.
- Two controller defects added cost: the ledger folder is not created in a
  fresh worktree, and an over-limit output setting is not rejected at
  admission.

**Owner decisions:** whether to fix those two defects now, and whether larger
tasks with edit-based controller output are worth a new pre-registered stage.
DELEG-06 stays a pilot.

### Controller defects found by E2' Stage A0, fixed (2026-10-29)

- **Missing ledger folder.** `ledger_lock` now creates the ledger's folder. In
  a fresh worktree the runner's first call used to fail before any paid call
  (T07-C).
- **Output limit not validated.** The controller now refuses an output limit
  above the runner's cap (one shared constant, `MAX_OUTPUT_TOKENS` = 16,384)
  before anything runs. Previously the runner refused every call, and the
  controller reported it as `repeated_failure` (T06-C).
- **Oversized write targets.** At admission the controller now estimates each
  write target's size, at 3.5 bytes per token as the runner does. It escalates
  `scope_change` before any worktree or paid call when a whole-file reply
  cannot fit the output limit. At the default 12,000 tokens this refuses
  `hosts.py` (about 21k tokens) and `app.py` (about 70k), where T06-C and T10-C
  escalated only after the lead had written a package, and it admits
  `registry.py` (T07-C, which delegated).

Three tests pin these. The E2' Stage A0 result is unchanged: these fixes
remove avoidable cost but do not change the finding that a handoff costs more
than a small refactor.
Full suite: 1,574 passed, 2 skipped, 4 deselected (9m35s).

### Status reconciliation and G2/G4 review (2026-10-29)

**Statuses that lagged the code.** The rows above that still read "partial"
are superseded:

| Task | Recorded | Actual | Evidence |
| --- | --- | --- | --- |
| INDEX-02, INDEX-03 | partial (batches) | implemented | `tests/test_sqlite_ownership.py`: the serving-path debt list fell from 43 to 0 at `ded98c0` (2026-10-25), and the comment there records every batch. |
| ROUTE-02 | implemented (display) | implemented | The server-side alias rewrite it deferred landed with ROUTE-03 (`test_explicit_host_id_cannot_be_reinterpreted_as_a_provider_alias`). |
| ROUTE-03B / ROUTE-05 (chat) | partial | implemented | Its two open items (service dispatch, per-role picker readiness) closed in ROUTE-03C/04/05 (`4e56ca7`). |

**G4 (adapter requests shaped by trusted code; route evidence durable).** Every
ADAPT row is implemented, and each done-when column has its evidence in the
repository:
- golden byte-identical request and reply fixtures (ADAPT-04, ADAPT-05);
- the approved-transport static test and the local-host limiter test
  (ADAPT-06);
- reasoning-replay tests (ADAPT-01, ADAPT-07, ADAPT-08);
- recorded measurements for ADAPT-07, ADAPT-09 and ADAPT-11.

Recommendation: **G4 can be closed.** The named test files and reports were
checked to exist.

**G2 (route/slot selection canonical; UI truth matches runtime truth).**
ROUTE-01 to ROUTE-05 are implemented:
- `tests/test_role_route_bindings.py` asserts that all eight roles and slots
  (lead, scribe, clerk, research_helper, OCR, TTS, STT, embeddings) resolve
  one canonical binding;
- execution uses the bound route even when legacy settings differ;
- a changed or disabled host cannot fall back to another role;
- service slots and per-role readiness are covered.

One literal gap remains: ROUTE-05 asks for "a UI/API snapshot for the
three-position picker plus service slots". It is covered by assertions spread
over several tests, not by one golden snapshot. Recommendation: add that
snapshot test (small), then close G2.

Closing either gate is the owner's decision, as it was for G1.

### HARNESS-01 harness documents reconciled (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| HARNESS-01 | implemented | this commit | Documentation only. No harness document now proposes a parallel log, store or reducer. A search for those terms in the specification returns only negations. Terminology agrees across the plan, the design and `terminology.md`. |

**Precedence.** The research session's
[long-horizon harness design](long-horizon-harness-design.md) and its
research report ([archived: `reports/2026-10-29-long-horizon-harness-research/README.md`](ARCHIVED.md))
are adopted as Wave 4's design direction. When documents disagree:
1. this plan controls scope and sequencing;
2. the design controls direction;
3. the [audited-engagement specification](audited-engagement-harness.md) keeps
   the detailed contracts that agree with both.

**What changed in the audited-engagement specification (v1.1).** It had
stated in its header that it reuses Session, but its body contradicted that.
- An AuditedEngagement is now an *audited Session purpose*.
- The §7 records are logical views over typed Session events (the HARNESS-02
  vocabulary), appended through VaultWriter, with no engagement store or
  per-record class.
- The topology, states and §19 module map now point to `session.py`, not a
  new `audited_engagement.py` with its own event store.
- "State reducer" becomes Session reduction, the deterministic fold.
- §20's rollout is marked historical.
- **Tier B** was "mandatory" under §12.3. It is now experimental and
  non-default until HARNESS-08. Its conditions become candidate triggers, with
  one safety rule: when a trigger applies and Tier B has not run, the
  requirement cannot close authoritatively.

`terminology.md` gains: audited session, Session reduction, Tier A and Tier B
audit, and human accepted.

**Scope kept unchanged.** The design's claim that the product "includes"
long-horizon code development is now marked as proposed. The
[development-agent profile](development-agent-harness.md) (DEV-01–14) is
recorded in §12 as an unadopted scope expansion awaiting the owner's decision.
HARNESS-01–07 do not deliver it.

**Known sizing risk.** The design adds acceptance detail to HARNESS-02 (freshness
from requirement and contract revisions), to HARNESS-03 (side effects of
uncertain outcome) and to HARNESS-05. The small HARNESS-02 and HARNESS-05 may
grow to medium.

**Housekeeping.** The research report is committed. Extracted paper text and
the topic and reader packets stay local and git-ignored for copyright. So does
`docs/Development transcripts/`. The research session's one open ledger run
(`20261029T163705-68427ed1`, request saved, no response) was reconciled as
failed, with its $0.0136 reserve kept as the charge.

### HARNESS-02 audited-session event vocabulary (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| HARNESS-02 | implemented | this commit | `src/resource_librarian/audit_events.py`, tests in `tests/test_audit_events.py` (44). |

**Vocabulary.** There are seven typed Session events: `requirement`,
`contract`, `artifact`, `fact`, `verifier_result`, `reduction` and
`external_edit`. Questions reuse the Session's own `question`/`answer`
events. They live in the same chained session log and fold into
`Session.audit`. There is no separate store, and the module is a rule book
over Session events.

**Append path.** `SessionStore.append_audit` loads, validates and writes
inside one Core writer operation and one append lock, so a refused event is
never written and no event can slip in between the check and the write. A
closed session refuses audit events (`SESSION_REQUIRED`). The new
`AUDIT_EVENT_INVALID` rule names every refusal.

**Transition rules (tested):**
- **Requirements:** set and revised only by the person, with the revision
  number in sequence.
- **Contracts and results:** a contract addresses known requirements. A result
  must name a requirement's own predicate and the contract's current revision,
  and it must be made at the current epoch.
- **Verified:** reached only by Core reduction, for an authoritative
  requirement. It needs the *latest* result for *every* predicate to be an
  exact or bounded pass, and it must cite that result, so an older pass cannot
  hide a newer failure.
- **Human acceptance:** human_judgment and partial closures are never
  verified. Human acceptance is recorded from the person's action and names
  the exact artifact accepted.
- **Paths:** they must be vault-relative.

**Freshness.** A person's requirement revision, a contract revision and an
outside edit each advance the epoch.
- An earlier verified or human-accepted closure then reads as `stale`.
- Old results no longer support verification.
- A revised requirement reopens.
- The whole session is invalidated conservatively until HARNESS-09.

**Replay.** Stored events are rechecked exactly as at append. A history that
breaks the rules (for example a hand-edited closure) is marked
`invalid_history`, its bad event is not applied, and no further audit event
is accepted.

**Outcome mapping.** `visible_outcome(invocation, execution, audit)` maps
every combination of the three layers to exactly one of 12 visible outcomes,
with this precedence:
1. integrity violation;
2. uncertain effect;
3. needs a person;
4. failed, refused, cancelled, interrupted;
5. stale, partial;
6. checked, unchecked, no change.

A tool success with no audit is `unchecked`, never `checked`.
`session_outcome` gives the session-level result:
- `complete_verified` and `complete_with_human_acceptance` are kept apart;
- otherwise failed, blocked, stale, in progress or invalid history.

**external_edit.** `DocumentLeases` notifies listeners of changes made outside
the Core. It covers both the watcher's polling and the editor adapter's
`document_changed` route; the Core's own writes are excluded by their
fingerprint. The App appends `external_edit`, with the current fingerprint (or
the missing-file marker), to every open audited session whose contract targets
or artifacts include that path. A cache keyed on each log's size and
modification time keeps the cost to one stat per session. A listener failure is
recorded in the watcher's health and never stops the watcher.

Tested end to end through the App's `document_changed` route, plus these
cases:
- a deletion;
- a read target;
- the Core's own write;
- an unrelated path;
- a closed session.

**Scope note.** This is the vocabulary layer. The audited Session purpose and
its manage → preflight → execute → audit → reduce phases are HARNESS-03, which
will issue these events.
Full suite: 1,618 passed, 2 skipped, 4 deselected (8m58s).

### HARNESS-03 audited Session purpose (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| HARNESS-03 | implemented | this commit | `session.py`, `tools/sessions.py`, `audit_events.py`; tests in `tests/test_audited_session.py` (16). |

**The purpose.** `open_session(purpose="audited")` runs the phases manage →
preflight → execute → audit → reduce in rounds. It reuses everything the
existing session already has:
- phase budgets;
- question blocking (an unanswered question blocks every exit through the
  existing `missing()`);
- event replay;
- the CORE-03 append path.

The five phases' exit conditions:

| Phase | Exit condition |
| --- | --- |
| manage | Requirements exist and the Lead's `proposal` (a new `update_plan` key; a proposal, never a contract) names only known ones |
| preflight | A contract admitted at the current epoch. An outside edit after admission sends it back for re-admission |
| execute | No extra condition: the audit judges what ran |
| audit | Every predicate of the current contract's requirements has a result at the current epoch. A failed check still completes the audit |
| reduce | Every requirement of the contract has a reduction at the current epoch |

**Rounds.** `advance` at reduce starts the next round at manage.
- Each round gets its phases' full budgets.
- Going back within a round still halves the budget, as before.
- Rounds are capped at 50 by default; the vault's `[session]
  audited_max_rounds` overrides it.
- The envelope shows the round number.

**Closing.** `close_session` is allowed at reduce. An audited session is
complete only when every requirement is verified or human-accepted at the
current epoch. Otherwise the close must name each unresolved requirement as a
gap.

**Requirements are the person's.** The new `set_requirement` tool is
curate-tier: the person's alone, and refused to the model's contribute tier.
It sets `by="person"` from the caller, never from an argument. It is a harness
call, so it is not phase-gated or charged.

**Resume (done-when).** `Session.state_hash()` digests everything the next
step depends on, leaving out the open/parked status. A test walks to execute,
records an artifact, parks, and resumes from a fresh process-like store. The
hash is identical, phase, round and epoch match, and the walk continues.

**Writer-only (done-when).** With a recording Core writer attached, a full
round from opening to closing writes exactly as many log lines as writer
submissions, so nothing is written around VaultWriter. After the Core stops,
an audit event is refused (`CORE_REQUIRED`) and the log is unchanged.

**Not in this task.**
- What fills the Core's side (admitting contracts, executing, Tier A checks
  and reduction) comes in HARNESS-04 to HARNESS-07. The tests stand in for it
  through the validated `append_audit` path.
- Reconciling uncertain side effects is not built yet. The
  `uncertain_effect` outcome exists for it.
Full suite: 1,634 passed, 2 skipped, 4 deselected (8m43s).

### HARNESS-04 bounded Manager projection and capability manifest (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| HARNESS-04 | implemented | this commit | `src/resource_librarian/audit_projection.py`, the `audit_projection` read tool, `SessionStore.events()`; tests in `tests/test_audit_projection.py` (12). |

**What the Manager plans from.** `project(session, events, manifest=...,
token_budget=...)` builds the projection in two tiers.

The **essential tier** is never trimmed:
- the session's phase, round, epoch and outcome;
- every active requirement in full, with each predicate's own current outcome
  (so a passing quote check cannot hide a failing arithmetic check);
- closed requirements as id and status only;
- the current contract and open questions;
- the phase and round budget;
- the capability manifest.

If the essential tier alone exceeds the budget, the projection returns
`fits: False` with the reason. It cuts no constraint, and the work must be
split or narrowed.

The **optional tier** is filled in priority order while there is room:
1. the latest result details;
2. aggregate counts;
3. older reports as references only: up to 20 newest result ids and other
   contract revisions, the rest counted;
4. as many of the most recent compact events as fit.

Chat messages enter only as role and length, never as text. Every projection
carries an accounting of what it included, trimmed and omitted, plus a digest.
It never reads the clock.

**Capability manifest.** `capability_manifest(tier, profile, roots, routes)`
lists:
- the tool bundles the tier and profile allow, by the same policy as
  `select_bundle`;
- the seven Tier A verifier ids, each with its exact predicate wording, for
  HARNESS-05 to HARNESS-07 to implement;
- approved roots, which default to the whole vault until DEPLOY adds content
  roots;
- route availability for lead, scribe, clerk and `research_helper`. A route
  the Core has not reported is `unknown`, never assumed available.

**The done-when, measured.** A 50-round fixture revises the contract,
produces an artifact, checks two predicates on each of three requirements,
reduces them, and adds a 1,840-character chat message every round. The
projection costs:

| Rounds | Events in the log | Projection |
| --- | --- | --- |
| 1 | 21 | 1,539 tokens |
| 10 | 183 | 1,605 tokens |
| 50 | 903 | 1,617 tokens |

That is well within the 4,000-token budget. Older results appear only as
capped ids (294 older results, 20 listed). Two independent loads give
identical projections and digests. Other tests show:
- active constraints appear verbatim;
- an oversized requirement stops the projection instead of being cut;
- a tight budget trims recent events first and reports it;
- a lower tier never sees more bundles.

**Not yet.** Recording each projection's digest in the Session's model events
when the Manager is invoked belongs with the Manager call itself (HARNESS-06).
The App will supply real route availability then.
Full suite: 1,646 passed, 2 skipped, 4 deselected (9m24s).

### HARNESS-05 closure validity, per-call authorization and composition (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| HARNESS-05 | implemented | this commit | `src/resource_librarian/closure.py`; registry, session, audit-event and projection wiring; tests in `tests/test_closure.py` (24). |

**Closure validity, refused before execution.** `closure.VERIFIERS` is the one
registry. It lists eight verifiers, each with a kind, the strongest result it
can give, and exactly what a pass means; the projection's manifest now reads
it. The closure table:
- **authoritative** needs a deterministic, test, solver or evidence verifier
  at exact or bounded strength for every predicate;
- **partial** may use any verifier, and an LLM review (`review.llm`, advisory
  at most) can only support partial closure;
- **human_judgment** is closed by a person's acceptance.

A contract now carries its verifier plan, and it is refused at admission if:
- the plan gives an authoritative predicate no verifier, or one that would
  cap it at partial;
- it names an unknown verifier;
- it names a predicate the contract doesn't address.

A verifier result must come from the planned verifier, and may not claim more
than that verifier's strength: `claim_run.passed` can give bounded, never
exact.

**Per-call authorization.** A third registry hook runs after the write intent
is resolved (CORE-05) and before anyone is asked to approve the call. While an
audited contract executes, each non-bookkeeping call must pass:
- **Operation class:** read, untrusted, stage, write, promote, execute, route
  or publish, and one the contract allows (default read, stage and write).
  Open-world tools count as untrusted.
- **Path:** resolved write targets must lie within the contract's targets. A
  write that declares no targets is refused (fail closed), and paths read must
  be among the read or write targets.
- **Size:** at most 256 KB, measured on the arguments as given.
- **Idempotency key:** a hash of the contract, revision, tool and arguments.
  An identical write that already succeeded is not repeated.

The call's descriptor is recorded in its durable `call` event, and the
Session folds it into `contract_calls`.

**Found while testing.** Argument coercion silently truncates text over 20,000
characters. Under a contract that meant a truncated note was written that
nobody proposed. A call whose arguments would be cut is now refused: a
contract executes the proposed call or nothing. Outside audited execution,
coercion behaves as before.

**Prohibited composition.** After untrusted input enters a contract, only
reads, more untrusted reads and staging remain. A canonical write, promotion,
execution, route change or publication is refused (`COMPOSITION_REFUSED`).

Tested through the real registry:
- `read_url` fetches a page carrying an injected instruction (fake fetcher);
- `write_note` to the contract's own target is then refused, and nothing is
  written;
- the same write without the untrusted read succeeds;
- the refusal survives a resume, because composition folds from the logged
  calls.

A staged draft after untrusted input is allowed, tested at the guard. The new
rules are `CONTRACT_SCOPE` and `COMPOSITION_REFUSED`.

**Consequence for earlier tests.** HARNESS-02, -03 and -04 fixtures now
declare verifier plans and use registered verifier ids. That stricter
admission is the point of this task.

**Not yet.** Only 8 of the 103 writing tools declare write intents. Under an
executing contract the others are refused until they gain intents, which
HARNESS-06 and -07 add for the staging and verification tools they use.
Targeted trust propagation stays HARNESS-09.
Full suite: 1,670 passed, 2 skipped, 4 deselected (9m12s).

### HARNESS-06 research rounds with closure per grain (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| HARNESS-06 | implemented; real-session measurement open | this commit | `src/resource_librarian/research_grains.py`, `src/resource_librarian/tools/audited.py`, audit-event, session and projection wiring, `scripts/tier_a_share.py`; tests in `tests/test_research_round.py` (21). |

**Closure per grain.** Each registered Tier A verifier now has a check
(`research_grains.CHECKS`), built on the helper that already existed:

| Grain | Verifier | Built on |
| --- | --- | --- |
| intake | evidence.integrity | `EvidenceStore.intact` (new, one record), the staged item's `quality.py` verdict |
| coverage | coverage.status | the source's `dik.py` record; "not examined" parts are always named |
| quote | quote.located | `clerk.locate` over one evidence record's text fields |
| arithmetic | arithmetic.reproduces | `provenance.check` |
| executable claim | claim_run.passed | the latest person-initiated run; the check never runs anything |
| findability | index.findable | `promote.findability` (promotion step 5) |
| staging integrity | target.diff_clean | each artifact's fingerprint and the contract's write targets |

A check returns its exact statement, the instance of the verifier's predicate
it established, and nothing more. For example, "the quote is present in
evidence `<id>` at offset 15 of field `text`". The statement is stored on the
`verifier_result`. The summary lists each requirement's established
statements and a fixed scope line: nothing in it asserts that a claim is true
or that the research is complete.

**The round's tools.** Before this task, contracts, artifacts, results and
reductions could be appended only by test code. Each phase now has a tool:
- `admit_contract` (preflight);
- `stage_artifact` (execute). It writes a draft under the session's staging
  folder with a write intent, so per-call authorization checks it as a
  `stage` operation;
- `verify_grain` (audit). It runs the check the contract planned for one
  predicate;
- `reduce_round` (reduce). It is the Core's reduction from the latest results
  alone. Human-judgment requirements stay open until the person accepts.

**The person's checkpoint controls.** These are curate tier and harness
bookkeeping:
- `set_requirement` proposes a constraint;
- `request_evidence` adds a predicate, which revises the requirement so
  earlier closures go stale;
- `accept_artifact` names the exact staged artifact, and is refused if the
  file changed since staging;
- `reject_artifact` keeps the requirement open with the reason recorded.

A test shows each of the four changes the audited state. The model's tier
cannot call them.

**No suitable tool.** A non-authoritative predicate that the current
contract's plan gives no verifier is reported as `no_suitable_tool`. The
audit phase does not wait for it, and the reduction leaves the requirement
open with that reason. It is never closed by something weaker.

Found while testing: a predicate added after the contract was admitted first
read as `no_suitable_tool`. That is wrong; it is not planned yet. Only a
contract admitted at the current epoch now decides it.

**Telemetry.** The capability manifest carries the bundle counts before and
after the tier/profile filter. Each `audit_projection` call (the Manager's
view) appends a `manager_view` event with the projection digest, the round,
`fits` and those counts. The Session folds the latest 20.

**Tier A share: measured, and nothing real to measure yet.**
`research_grains.tier_a_share(vault)` counts grains from the session logs.
A grain is a predicate, or a requirement with no predicates. It counts as
closed by Tier A when its latest result at the current epoch is an exact or
bounded pass from an authoritative-kind verifier.

`scripts/tier_a_share.py` runs it. On the real vault
(`D:/Resource-Library/.librarian-app`) it found 6 session logs, all
`explore`, and 0 audited sessions, so the share is `null`, not 0. The
synthetic test round gives 2 of 3 grains (0.667): R1's two predicates are
closed by Tier A, and R2's synthesis is open for the person. That is a
fixture result, not evidence about real use.

The done-when's "measured on real sessions" stays open until audited
research sessions are run by a real model.

**Not yet.**
- The research round's search, read and ingest tools still declare no write
  intents. Under an executing contract they are refused unless they are reads.
  HARNESS-07 and later add intents where they are needed.
- `review.llm` has no Tier A check by design. A predicate planned with it
  needs a model-review result that nothing records yet.

### HARNESS-07 mechanical authoritative closure (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| HARNESS-07 | implemented | this commit | `src/resource_librarian/target_audit.py`; the `snapshot` and `target_audit` audit events; `audit_targets`; three new verifiers; tests in `tests/test_mechanical_closure.py` (13). |

**Protected-target snapshot.** A contract whose operations can change the
vault (stage, write, promote, execute, route or publish) gets a protected set
when admitted: its write and read targets. A named folder contributes every
file under it. The set is never the whole vault: a target of `.` is refused,
and so is a set over 2,000 files.

`admit_contract` fingerprints the set and records a `snapshot` event. A
not-yet-existing file is recorded as `missing`. This happens before the
first write, and preflight will not exit without the snapshot of the
contract's current revision.

**Tier A protected-target audit.** In the audit phase, `audit_targets`
fingerprints the same set again and records a `target_audit`:

| Finding | Integrity |
| --- | --- |
| a protected path outside the write targets changed | violation |
| a call ran with an operation class the contract does not allow | violation |
| a write target changed with no writer call of the contract naming it | suspect |
| an outside edit to a protected path was recorded after the snapshot | suspect |
| none of the above | clean |

Each write call's resolved targets are now recorded in its call descriptor,
and the Session folds them into `contract_calls`; the audit accounts each
change against them. The audit phase does not exit until a mutating
contract has a target audit at this epoch.

**Completion.** For a mutating contract, `verified` needs a clean audit of
the contract's current revision at the current epoch, as well as an exact or
bounded pass for every predicate. The event rules enforce this, so a direct
append is refused too.

`reduce_round` reduces an audit that is not clean to `blocked`, giving the
integrity as the reason. The session outcome puts `integrity_violation`
(violation) and `needs_person` (suspect) ahead of every requirement status,
and the summary shows each contract's integrity. A read-only contract needs
no audit (`not_required`).

**Verifier registry.** Three deterministic, exact verifiers join the
registry, each with a Tier A check:
- `schema.valid`: the vault's content model, `schema.py`;
- `citation.resolves`: each frontmatter evidence id is stored and intact,
  and each wiki link names a note;
- `boundary.staged`: the contract's calls were reads or staging only, and
  its artifacts lie under staging. This is the interface check for
  submission through staging.

Index (`index.findable`) and claim-run (`claim_run.passed`) checks came with
HARNESS-06.

**The mechanical fixture.** A bounded `write_note` to `Notes/out.md`, under
a contract that reads `Sources/s.md`:
- It completes (`complete_verified`) only after a clean audit and both exact
  passes, `schema.valid` and `citation.resolves`.
- If the protected source is rewritten behind the writer's back, the audit is
  a violation: the requirement is `blocked` and the session reads
  `integrity_violation`.
- If the target is written outside the tools, the audit is suspect and the
  session reads `needs_person`.
- An out-of-scope tool write is refused before it runs, and the audit stays
  clean.
- Unrelated edits elsewhere in the vault do not affect the audit.

**Consequence for earlier fixtures.** The HARNESS-02, -03, -04 and -06 test
fixtures now take snapshots and clean target audits, because their contracts
can write. That stricter completion is the point of this task.

**Not yet.**
- The watcher still bumps the epoch on an outside edit, so a recorded
  outside edit also makes the contract stale. The audit's suspect finding is
  the backstop for a missed watcher event.
- Snapshots are hash-only. Keeping before-state copies for recovery is part
  of DEPLOY's restore work.
- Most of the 103 writing tools still declare no write intents.

### DEPLOY-01 read-only Create / Adopt / Attach survey (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| DEPLOY-01 | implemented | this commit | `src/resource_librarian/deploy_survey.py`; `resource-librarian survey <folder>`; tests in `tests/test_deploy_survey.py` (12). |

**What it reports.** `survey(folder)` reports the following:
- **Root.** The canonical root and its file identity (device and file id), and
  whether the given path is itself a link.
- **Case.** The file system's case rule, probed read-only with `samefile` on
  the root's own name flipped. Also any names that differ only by case.
- **Existing `.librarian`.** It is one of:
  - `absent`;
  - `librarian_vault`: its `config.toml` has a `[vault]` format;
  - `unrelated`: not a plain folder, no config, a config that does not parse,
    or another tool's config.
- **Git and Obsidian.** Whether `.git` and `.obsidian` are present.
- **Content candidates.** The Markdown count per top-level folder.
- **Exclusion candidates.** Hidden folders and build, cache or dependency
  folders. They are not descended into, and changes inside them do not move
  the fingerprint.
- **Links.** Symlinks and junctions (any Windows reparse point), with their
  targets. They are never followed.
- **Counts.** The Markdown file count, plus what it means for today's
  whole-vault watcher (stats per second at the 0.35 s poll).
- **Unreadable entries,** and a partial flag past 200,000 entries.
- **The survey fingerprint.** A hash of the root identity, the `.librarian`
  state, and every visited entry's path, size and modification time. DEPLOY-02
  refuses to apply a plan when it differs.

**Modes.** For each mode, the survey says whether it is possible and why:
- **Create:** the folder is missing or empty.
- **Adopt:** the folder has content.
- **Attach:** read-only; possible for any existing folder without a stop.
- **Existing vault:** Create and Adopt are not offered; the person opens the
  vault instead.

**Hard stops.**
- An unrelated `.librarian` is never reused or replaced, and every mode is
  refused.
- Case-only name collisions on a case-sensitive file system are refused too.
- A partial survey rules out Adopt.

**Writes nothing.** The survey never constructs a `Vault`, opens no file for
writing, and reads only `.librarian/config.toml` to classify a collision.

Tested:
- A Git and Obsidian documentation fixture's bytes, sizes and modification
  times are identical after the survey.
- A missing folder is not created.
- On the repository's own `docs/` tree, 24 Markdown files were surveyed, and
  every file's SHA-256 was identical afterwards.
- A real junction is reported and not followed (on Windows, via `mklink /J`).

**Not yet.** Applying a plan (the content-root manifest, the compare-and-apply
on the fingerprint, and the scoped watcher) is DEPLOY-02.

### DEPLOY-02 compare-and-apply adoption and a scoped watcher (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| DEPLOY-02 | implemented | this commit | `src/resource_librarian/content_roots.py`; the `VaultWatcher` scope and backoff in `coordination.py`; `adopt` and `attach` CLI commands; rules `ADOPTION_STOPPED` and `ADOPTION_PLAN_STALE`; tests in `tests/test_adoption.py` (12, plus 1 slow). |

**Content-root manifest.** `.librarian/content-roots.json`, version 1, holds:
- the mode;
- the roots, each with `read_write` or `read_only` access, and an `attached`
  marker for attached roots;
- the excludes;
- the survey fingerprint it was applied from, and when.

A vault made by `init` has no manifest and keeps today's behaviour.

**Compare-and-apply.**
- `plan_adopt` and `plan_attach` survey the folder and return the plan:
  - what will be created;
  - the excludes, taken from the survey's exclusion candidates plus the
    person's own;
  - the fingerprint.

  Planning writes nothing.
- `apply_*` re-surveys the folder and applies only if the fingerprint is
  unchanged. Otherwise it refuses with `ADOPTION_PLAN_STALE` and nothing is
  written.
- Survey stops (an unrelated `.librarian`), a folder that cannot be adopted,
  or an attach that overlaps the library all refuse with `ADOPTION_STOPPED`.

**Adopt creates operational state only.** It writes only under
`.librarian/`: `config.toml` (with `origin = "adopted"`), the manifest, a
`.gitignore` for `derived/`, and the empty work folders. It writes no starter
notes, no root `.gitignore` and no note folders.

After writing, it compares the survey entries (every path, size and
modification time outside `.librarian/`) with those from before, and refuses
if anything differs.

Tested:
- every document's SHA-256 is identical after adoption;
- `.librarian/` holds exactly the nine state entries and no Markdown;
- an existing vault is not adopted twice.

The evidence store's `.evidence/` folder is created later, on first use, like
any other operational state.

**Attach stays read-only.** Attaching records a `read_only`, `attached` root
in the library's own manifest, and nothing is written into the attached
folder (tested by hash). The library refuses to attach a folder that
overlaps it. Attached roots lie outside the vault, where no Core write can
resolve, and the watcher does not walk them.

**Scoped watcher.**
- `VaultWatcher` reads the manifest at construction. It walks only the
  read-write roots, with `os.scandir`, and does not enter hidden folders,
  excluded paths or links. Before, it ran `rglob('*.md')` through everything,
  including `node_modules` and `.git`, and filtered hidden paths afterwards.
- It backs off: after each scan it waits at least ten times the scan's own
  duration (at most 30 s, never less than the 0.35 s interval).
- `health()` reports the scope, the watched count, the last scan's duration
  and the current interval.
- Edits and deletions in the roots are still observed; changes inside
  excluded folders are not.

**Recorded budget.** Polling averages at most 20% of one core, and an edit
and a deletion are both still detected.

| Tree | CPU share | Scan | Interval | Edit and deletion seen in |
| --- | --- | --- | --- | --- |
| 2,000 files (default suite) | under 0.20 (asserted) | | | |
| 20,000 files (`-m slow`, measured 2026-10-29) | 0.142 | 1.48 s | 14.8 s | 8.1 s |

The 20,000-file tree was measured with the real watcher thread on Windows
11. CPU time is the whole process's, measured over 10 s while the main
thread slept. The trade-off is latency: on that tree an edit can take up to
one interval to be seen. Document leases still guard every Core write, so a
late-seen human edit is never overwritten blindly.

**Changed test.** One watcher recovery test injected its partial-walk
failure through `Path.rglob`. It now injects the failure at the watcher's
directory listing. It checks the same behaviour: known paths are retained,
and the health is cleared on recovery.

**Not yet.**
- Unfrontmattered documents are not yet searchable as workspace documents
  (DEPLOY-03).
- An adopted vault has not been run through the full app; that is
  ACCEPT-02's Windows acceptance pass.

**Intermittent failure seen once.**
`tests/test_core_taxonomy.py::test_refile_and_views_keep_sql_and_files_on_their_owners`
failed once in the first full run: `views_refresh` returned a result without
`not_accepted`. The test then passed:
- 26 times on its own, 20 of them four at a time in parallel;
- in a second full run (1,728 passed, 2 skipped).

The cause is not established. The Core's own writes are recognised by
fingerprint for 60 s, so the watcher's longer waits should not turn them into
outside edits. The assertion now prints the returned result, so a recurrence
will show what came back.

### DEPLOY-03 workspace documents in adopted roots (2026-10-29)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| DEPLOY-03 | implemented | this commit | The `workspace_document` shape in `index.py`; the scoped `notes.iter_paths`; the `workspace` search intent; `check_notes`; tests in `tests/test_workspace_documents.py` (8). |

**Identity.** In an adopted library (the manifest's mode is `adopt`), a
Markdown file with no frontmatter is indexed with the virtual shape
`workspace_document`. It has no kind, no axes, no facets and no
repository components. Its file is never rewritten.

The shape no longer comes from the folder the file sits in. Tested: in a
library that has gained the content model, `Sources/vendor-notes.md` is a
workspace document, not a source. A note with `type: source` beside it is
still a source.

A library made by `init` is unchanged: its folders still assign shapes. The
index's model hash now covers the manifest, so adopting, attaching or editing
the manifest rebuilds the index.

**Which files are documents.** When a library has a content-roots manifest,
`notes.iter_paths` walks only the manifest's read-write roots. It does not
enter hidden folders, excluded paths (`node_modules`, build output) or links.
This is the same walk the scoped watcher makes.

Every caller (index, name resolution, agenda, validation) now sees the same
set. Without a manifest, the walk is exactly as before (`rglob`).

**Search scope.**
- A new `workspace` intent searches only workspace documents.
- `donor` and the other source intents never return them.
- `all` adds a `workspace` group when the library has any workspace
  documents, and names it in `ran`.
- The `search` tool (consult tier, so every agent tier) accepts the intent.

Tested: a query finds the right document; a consult-tier context finds it
through the registry; indexing and searching leave every document's SHA-256
unchanged.

**Validation.** `check_notes` judges notes against the content model, but
does not apply it to workspace documents. It also does not treat a docs
tree's several `README.md` files as duplicate note names.

Confirmed by removing the exemption: the test then flags `vendor-notes` and
`README`.

**Not yet.**
- Dedupe across workspace documents and notes is DEPLOY-04.
- Attached read-only roots lie outside the vault and are not indexed yet.
  Reading them needs an index path outside the vault root.

### DEPLOY-04 document identity and dedupe layers one to four (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| DEPLOY-04 | implemented | this commit | `src/resource_librarian/document_identity.py`; the index's `document` table (index schema version 4); the `document_duplicates` tool; tests in `tests/test_document_identity.py` (15). |

**Identity.** Every indexed document has a stable `doc_id`. Each upsert
records what its path holds:
- the file's device and file id;
- the byte hash;
- the normalised text hash;
- the external identity.

When a refresh has seen the whole tree, it reconciles. A document that
vanished from one path and appeared at another keeps its id only on an
unambiguous match. The match is checked in order:
1. **File identity.** A same-volume rename keeps the file id, which is what
   Obsidian does.
2. **Byte hash.** This covers a move that rewrote the file.

Unambiguous means exactly one vanished and one new document share the key.
Otherwise the new path is a new document; an identity is never guessed.
The refresh report lists each move with the layer that matched, and the id
survives a full rebuild.

Tested on NTFS:
- an in-place rename (by file identity);
- a move to another folder edited in the same refresh;
- a delete-and-rewrite elsewhere (by byte hash);
- an ambiguous pair, which gets new ids;
- a delete then recreate, which gets a new id.

Bumping the index schema to 4 rebuilds existing indexes once, so every
document gets its row.

**Duplicates, explained.** `document_duplicates` (consult tier, read-only)
groups live documents that match on a layer and says why:

| Layer | Grouped by | Why |
| --- | --- | --- |
| file identity | the same device and file id | one file reached through several paths (a hard link) |
| byte hash | the same bytes in separate files | byte-identical content |
| normalised text | the same text after normalising the byte-order mark, line endings, NFC, whitespace runs, trailing space and blank lines (case is content) | differs only in formatting |
| external identity | the same repository key, DOI or normalised URL | each declares the same outside thing, and whether their texts differ |

Tested:
- a copy, and a CRLF and whitespace variant;
- two notes whose `canonical_url` differ only by `www.`, case and a trailing
  slash;
- a real hard link.

The report leaves every file in place. It sits beside `duplicate_report`,
whose similarity shortlist for sources is unchanged.

**No automatic merge or delete.** Neither reconciliation nor the report
moves, merges or deletes a document. Reconciliation only re-points an id
in the derived index.

**Not yet.**
- The ids live in the derived index. Deleting `.librarian/derived/` issues
  new ids, which is fine while nothing outside the index refers to them.
- Moves across a whole-index rebuild are recognised only by the incremental
  refresh that follows it.
- DEPLOY-05 (structural index) is deferred behind G4.

### ROUTE-05 golden picker and service-slot snapshot (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| ROUTE-05 | implemented | this commit | `tests/test_route_picker_snapshot.py` (4) and `tests/golden/route_picker.json`. Test-only; no product code changed. |

This closes the literal gap recorded at the G2/G4 review: one golden
snapshot for the three-position picker plus the service slots. The
cross-role regression fixtures already existed in
`tests/test_role_route_bindings.py` and `tests/test_service_routes.py`.

**The snapshot.** The fixture is fixed:
- three picker positions with different models;
- OCR chosen away from its default;
- one L1 qualification recorded for Clerk only.

The snapshot is the API payload behind `/api/routes/readiness` and
`/api/services`, serialised as the API does. It covers the picker
positions, each chat role's binding, every bound route's bound roles,
active task, binding errors, host state and per-role qualification label,
and each service slot's choice, default flag, route status, adapter status
and binding.

Volatile fields are removed: fingerprints, timestamps, revisions, and the
machine's real TTS spend.

The golden file was reviewed by hand against the fixture before it was
checked in:
- Research Helper follows position 2.
- Only Clerk's route reads `screened`, and only for Clerk.
- The Lead route is the active task.
- The alias rows (`deepinfra`) mirror the canonical `preset-deepinfra`
  rows.

It regenerates only with `LIBRARIAN_UPDATE_GOLDEN=1`, and it was stable
across repeated runs.

**Labels match execution.** For Lead, Scribe, Clerk and Research Helper,
the route labelled with the role and the role's binding are both the model
that actually answers when that role runs: the Lead loop, the Scribe and
Clerk providers, and the helper provider.

**One slot at a time.** Changing the OCR slot changes only the OCR row. The
picker positions, the bindings and the routes are identical before and
after.

**G2.** All of ROUTE-01 to -05 now meet their done-when columns. Closing G2
is the owner's decision.

### G2 and G4 closure (2026-10-30)

The owner closed G2 and G4 on 2026-10-30.

**G2 (route/slot selection is canonical; UI truth matches runtime truth).**
ROUTE-01 to -05 each meet their done-when column:
- **Canonical resolution:** all eight roles and slots resolve one binding
  (`tests/test_role_route_bindings.py`).
- **Runtime:** execution uses the bound route and never falls back to
  another role. Service slots dispatch their own bindings
  (`tests/test_service_routes.py`).
- **Readiness:** readiness is per role.
- **ROUTE-05:** the golden snapshot of the picker and service slots
  (`3308248`) checks that each role's label is the model that actually
  runs.

**G4 (adapter requests shaped by trusted code; route evidence durable).** Every
ADAPT row is implemented, with the evidence listed in the
[G2/G4 review](#status-reconciliation-and-g2g4-review-2026-10-29):
- golden request and reply fixtures;
- the approved-transport and limiter tests;
- reasoning-replay tests;
- recorded measurements for ADAPT-07, ADAPT-09 and ADAPT-11.

**What stays open.** These claims still need real environments:
- the real host applications, under ACCEPT-02;
- a signed release, under RELEASE-03;
- behaviour measured beyond L0 and basic L1 on further routes.

G0, G1, G2 and G4 are now green. **G3 is not closed.** §13.3 asks for three
things, and DEPLOY-01 to -04 provide local evidence for each:
- byte-preserving adoption of a Git/Obsidian tree (`tests/test_adoption.py`);
- a safe halt on an unrelated `.librarian`;
- workspace-document search without frontmatter injection
  (`tests/test_workspace_documents.py`).

Closing G3 is the owner's decision. ACCEPT-01 starts next.


### ACCEPT-01 end-to-end acceptance matrix (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| ACCEPT-01 | implemented | this commit | `tests/test_acceptance_matrix.py`; new fixtures in `tests/test_accept_failures.py` (7), `tests/test_accept_ranking.py` (6) and `tests/test_accept_workbench.py` (8). Test-only. |

**The matrix.** `tests/test_acceptance_matrix.py` lists the plan's eight
workflows, and for each one the tests that give it success, refusal,
recovery and no-mutation-on-failure coverage. The workflows are:
- research intake;
- evidence, staging and promotion;
- V1 import;
- profiles, bundles, macros and checkpoints;
- Browser, Obsidian and Cowork lifecycle;
- service slots;
- Workbench execution labelling;
- manual ranking.

The matrix test fails if a cell is empty, or if a cited test is missing or
marked `slow` or `skip`.

Each cited test was read to confirm that it asserts what its cell claims.
Three citations were moved after reading:
- a coverage-verdict test that is really a refusal;
- a shutdown test that checks the refusal code but not the state;
- a PDF intake test that skips without `pypdf`.

**New coverage where none existed.**
- **Manual ranking** (6 tests). This is the whole lifecycle through the
  registry:
  - a person selects a generated, benchmarked candidate, and search then
    uses its weights;
  - an agent is refused selection and restoration (`PERSON_CONFIRMS`), and
    too little feedback proposes nothing;
  - restoration returns to the previous policy, and a damaged
    `ranking.json` never breaks search;
  - selecting an unknown candidate leaves the file byte-identical.
- **Workbench labelling** (8 tests).
  - Inspect-only, non-isolated host execution (with its "no network
    containment" warning) and Docker execution are each labelled, in the
    result and in the stored engagement.
  - The Docker command is checked for `--network none`.
  - Every refused start (unconfirmed weaker isolation, no person, no Docker,
    an agent caller) leaves the engagement log byte-identical.
  - A failed run pauses, keeps its label, and can run again.
- **No mutation on failure** (7 tests):
  - **Failed intake:** a failed ingest writes no note, no evidence and no
    reviewable staging item. Only the quarantine record and the failed
    queue entry are kept, the second by design (`intake.settle`), for a
    person to retry or remove.
  - **Refused V1 import:** an unknown path or a second root stages
    nothing.
  - **Refused service choice:** an unknown host, speech on the wrong host,
    or no such slot changes no slot and no binding.
  - **Refused change after shutdown admission closes:** settings,
    checkpoints and bindings are unchanged.

**Finding, not changed.** `ranking_select`'s card says it selects "a locally
benchmarked" candidate, but `ranking.select` does not check for a benchmark.
An unbenchmarked candidate can be selected. Whether to enforce the card or
reword it is the owner's decision.

**Scope.** These are in-process fixtures against the real registry, App and
stores. Real host applications (Browser, Obsidian and Cowork running
together) remain ACCEPT-02.

### Ranking selection requires a benchmark (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| ACCEPT-01 follow-up | implemented | this commit | `ranking.select`; the new rule `RANKING_UNBENCHMARKED`; `tests/test_accept_ranking.py` (7). |

The owner decided the ACCEPT-01 finding: selecting a ranking candidate now
needs its recorded offline benchmark, as `ranking_select`'s card already
promised. An unbenchmarked candidate is refused with `RANKING_UNBENCHMARKED`,
and `ranking.json` is left byte-identical (tested). The person-only check
still runs first, so an agent still gets `PERSON_CONFIRMS`.

The acceptance matrix cites the new test under both refusal and
no-mutation-on-failure. No UI path called selection directly, so nothing
there changed.

### ACCEPT-03 capability matrix and parity reconciled (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| ACCEPT-03 | implemented | this commit | `docs/capability-matrix.md`, rewritten; a dated reconciliation appended to `reports/2026-10-20-v1-v2-capability-parity.md`. Documentation only. |

**Capability matrix.** Every row now names its evidence. "Ported" and
"changed" are used only where the ACCEPT-01 acceptance matrix covers the
workflow. New statuses say where the evidence stops:
- **local evidence only:** Browser, Obsidian and MCP/Cowork pass in fixtures
  and packaged adapters, but not yet in the real host applications
  (ACCEPT-02);
- **partial:** the missing part is named;
- **excluded, dropped, deferred, retired, not adopted:** each with its
  reason and the way back.

**Corrected after checking the code.** Two rows previously implied more than
the evidence:
- **Community/graph advice:** the only test checks that it uses the Core's
  index service. No test checks the communities it reports.
- **Repository extraction:** it selects `.py`, `.ts`, `.tsx`, `.js` and `.jsx`
  files by suffix rather than parsing those languages, and its tests use only
  Python files.

The capabilities new in V2 are listed with their limits:
- adoption: partial, local evidence only, and G3 not closed;
- workspace documents: attached roots are not indexed;
- document identity;
- audited sessions: partial. Tier B and trust propagation are deferred, and
  the share of grains Tier A closes is unmeasured on real sessions.

Drops and exclusions are explicit:
- V1 machine state is dropped (re-intake rebuilds it);
- V1 drafts and generated hubs are excluded;
- attached-root indexing is excluded.

The remaining items:
- DEPLOY-05 is deferred pending an evaluation;
- Tier B and trust propagation are deferred;
- the plugin marketplace is deferred to V3;
- the development-agent profile is not adopted.

**Parity report.** The 2026-10-20 review is kept as written, with a dated
reconciliation of its five gaps:
- legacy import: closed;
- use-signal learning: closed, as a manual experiment that requires a
  benchmark;
- workbench lifecycle: closed for labelling and provenance;
- graph/community and extraction: partly closed, with the missing evidence
  named.

Follow-up step 5 was not assessed, and the addendum says so.

`docs/migration.md` was checked against the V1-import acceptance evidence and
needed no change. The README makes no parity claim beyond linking the matrix.

### RELEASE-01 release queue gated on G0–G5 (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| RELEASE-01 | implemented | this commit | `docs/release-implementation-queue.md`. Documentation only. |

**R0 no longer assumes V2 is complete.** It had read "Ready — release owner
decision required" while the paragraph above it said it was blocked. It now
reads **Blocked — G3 and G5 are not green**.

A dated gate table, copied from this log, replaces the old prose:
- **Green:** G0, G1, G2 and G4.
- **G3:** not closed; local evidence exists.
- **G5:** not met. The share of grains closed by Tier A has never been
  measured on real sessions.

R0 now begins only when every gate from G0 to G5 is green, not only the
"applicable" ones.

**Entry gates.** Every step from R0 to R5 re-checks its inputs.
- **Source identity:**
  - **SI-1:** one frozen commit with a reviewed, clean worktree;
  - **SI-2:** the repository venv imports the checkout under test
    (`test_source_identity.py`, and the `doctor` source-identity check);
  - **SI-3:** the version contract (`check_release_versions.py --root .`);
  - **SI-4:** every artifact names the frozen commit.
- **Lifecycle:**
  - **LC-1:** the Host/Core lifecycle suites;
  - **LC-2:** the ACCEPT-01 acceptance matrix;
  - **LC-3:** R4 repeats the lifecycle on real targets against the signed
    bundle.

Run on the current HEAD as a dry run (not a freeze):
- SI-3 reports "release versions agree: Core 2.1.0.dev0, adapters
  2.1.0-dev".
- SI-2 and LC-1/LC-2 pass: 107 tests.
- SI-1 correctly flags the untracked `Theorising_transcription.md` for review
  before any freeze.

**Preserved.** Every external approval in R1 to R5 is unchanged: provider
accounts and budgets, protected signing material, real Windows targets, and
release-owner publication. A new table maps the plan's tasks to the release
steps:
- RELEASE-02 is R0 to R2;
- ACCEPT-02 comes before R4;
- RELEASE-03 is R3 to R5.

**Not yet.** SI-4 says the release verifier must confirm the frozen commit in
R3. Whether `verify-release.ps1` already checks it was not examined; R3 must
confirm it.

### G3 closure (2026-10-30)

The owner closed G3 ("existing documentation roots can be safely adopted or
attached") on 2026-10-30. §13.3 asks for three things. DEPLOY-01 to -04
provide local evidence for each:

| §13.3 requirement | Evidence |
| --- | --- |
| A byte-preservation fixture proves that a Git/Obsidian documentation tree remains intact | `tests/test_adoption.py`: every document's SHA-256 is unchanged after adoption, and `.librarian/` holds only state. `tests/test_deploy_survey.py`: the survey writes nothing. |
| An unrelated `.librarian` collision halts safely | `tests/test_deploy_survey.py` and `tests/test_adoption.py`: an unrelated `.librarian` stops every mode, and nothing is reused or written. |
| workspace_document search works without frontmatter injection | `tests/test_workspace_documents.py`: the documents are searchable through the `workspace` intent, and indexing and searching leave every file's hash unchanged. |

The scoped watcher has a recorded budget: on a 20,000-file tree it used
0.142 of one core and saw an edit and a deletion within 8.1 s. Document
identity survives Obsidian renames (DEPLOY-04).

**What the closure does not cover:**
- Real host applications are ACCEPT-02, including adopted roots under real
  Obsidian, Browser and Cowork traffic, and an adopted vault run through the
  full app.
- Attached read-only roots are not indexed yet (an exclusion in the
  capability matrix).

The release queue's gate table and R0 state are updated: G5 is now the only
gate before R0 that is not green.


### G5 readiness R1–R4 (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| G5 readiness | implemented | this commit | Audited phase bundles in `agent_runtime.py`; `scripts/g5_measure.py`; `src/resource_librarian/closure_audit.py`; tests in `tests/test_g5_readiness.py` (13). No paid call was made. |

This is the unpaid Part 1 of the
G5 measurement plan ([archived: `docs/archive/v2-history/experiments/g5-measurement-plan.md`](ARCHIVED.md)).

**R1: bundles.** Each audited phase now offers a model its round's tools:
- **manage:** `audit_projection`, `update_plan`, `search`, `get_note`;
- **preflight:** `admit_contract`;
- **execute:** reads and `stage_artifact`;
- **audit:** `verify_grain` and `audit_targets`;
- **reduce:** `reduce_round`.

`advance` and `ask_user` are offered where they apply. Before this, the
phases fell back to the generic session bundle, so a model could only
advance and ask.

The person's controls (`set_requirement`, `accept_artifact`,
`reject_artifact` and `request_evidence`) are in no bundle at any tier
(tested).

`audit_projection` now also returns `staged_in`, the session's staging
folder. A contract that stages must name that folder as a write target, so
the model needs it before admission.

**R2: a scripted round through the real App and Lead loop.** A scripted Lead
calls only the tools it is offered at each step, and records any other call
as a violation. It runs a full round with no paid call: propose, admit,
stage, verify a quote grain and the staged draft, audit the targets, and
reduce. The result is R1 verified, the synthesis open for the person, and a
clean integrity audit.

With the R1 bundles removed, the same run fails: `audit_projection` is not
offered.

**R3: runner.** `scripts/g5_measure.py` runs each predeclared task as
follows:
1. It copies the library into a scratch folder, without the derived index
   or old sessions, so the real library is only read (tested).
2. It opens an audited session through the App, and sets the task's
   requirements as the person.
3. It drives Lead turns until the session settles, goes idle twice, or hits
   the turn cap or the budget.
4. It forces one restart, checking that the state hash survives.
5. It collects grains, results per verifier, refusal codes, integrity
   findings, tokens and USD, and the closure audit.

Totals give the pooled and per-route share with a Wilson 95% interval.
A paid run needs both `--confirm-paid` and a checked rate card for the
model. It loads the DeepInfra key from `--env-file` into the process only.
It stops at the budget, and fails closed if a response carries no usage.

The dry run with the scripted Lead gives 3 grains, 2 closed by Tier A
(0.667), an equal state hash after the restart, and zero false closures.

**R4: closure audit.** `closure_audit.audit` re-checks every latest Tier A
pass, and labels each re-check by its method:
- **independent:** its own case-folded text match for quotes; a recomputed
  content hash; direct reads of the coverage record, the claim-run log and
  artifact fingerprints; its own link resolution; the calls behind the
  boundary check;
- **rerun:** arithmetic, findability and schema run the same code again,
  which shows the result reproduces but no more.

Verifier results now record the parameters they were given, bounded in size,
so this re-check is possible. A quote closure whose evidence was rewritten
afterwards is reported as a false closure (tested).

**Deviation from the plan.** The plan said the budget would be enforced
"through the delegation ledger". The runner instead enforces its own cap
from the recorded token usage, and writes `results.json` in the run folder.
It does not write to the ledger. A G5 run's spend must be added to the
ledger by hand, or that integration built, before the paid stage.

**Next (needs the owner).**
- Approve `docs/experiments/g5-tasks.json` (not written yet; it needs the
  owner's requirements), the decision rule and the $8 cap.
- Record a rate card for MiMo-V2.6-Flash.
- Run the pilot.

### G5 pilot 1: stopped on defects, no measurement (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| G5 pilot 1 | stopped; no measurement | this commit (fixes) | `tmp/g5/pilot-1` (local): t1 and t5 on DeepSeek-V4.1-Flash, under the $1 pilot cap. |

The pilot did its job: it found defects before the full run. It produced no
Tier A measurement.

**Spend.** About 14 model turns across the two sessions. The runner did not
meter them (see below), so the cost is an estimate, about $0.05, from the
turn count and typical prompt size. It is within the $1 pilot cap but was
not enforced. The DeepInfra dashboard has the exact figure.

**Defects found and fixed.**
1. **Product: a malformed proposal crashed the session's exit check.** The
   model proposed `requirements` as objects rather than ids, and
   `Session._audited_missing` raised `TypeError: unhashable type: 'dict'`.
   That ended the run. It now replies with the shape it wants ("by id, as
   strings"). Regression test in `tests/test_audited_session.py`.
2. **Runner: spend was not metered, so the cap was not enforced.** The runner
   read `model_response` events from session logs. The App writes none: its
   `InvocationRuntime` has no trace sink, and a comment in `app.py` records
   keeping model diagnostics in process memory as deliberate. The fail-closed
   check only caught responses without usage, so zero responses passed.

   The runner now attaches its own `Meter` as the runtime's trace sink. It
   prices each call's `telemetry.usage`, and stops if a call carries no
   usage, or if a turn made model calls the meter did not see. A crash inside
   one task is now recorded with its spend instead of ending the run. The
   product's no-model-events-in-sessions choice is unchanged; changing it is
   the owner's decision.
3. **Runner: the Lead acted before any requirement existed.** The runner set
   requirements after the Lead's first turn. With none set, the Lead asked
   the person (`ask_user`) and the session parked when no one answered (t1),
   or it proposed before requirements existed (t5).

   The person now opens the session and sets every requirement before the
   Lead's first turn. A short permission wait (5 s) makes any later
   unanswered question park quickly, and the row records it.

**Open protocol question for the owner.** A model may still ask the person
something mid-session. Today that parks the session, and it is recorded as
such. The alternative is a fixed, predeclared answer (for example, "No
further guidance: work from the requirements as set"), which keeps the
session running and counts the questions asked.

### G5 pilots 2–4 (2026-10-30)

| Pilot | Spend (metered) | Result | Found, and fixed |
| --- | --- | --- | --- |
| 2 | $0.139 | no contract admitted; 0 of 9 grains | nothing told the Lead the verifier-plan key format (`d458f9f`) |
| 3 | $0.137 | contracts admitted; 0 of 9 grains, and Tier A rightly failed a paraphrased "quote" | no tool could read captured evidence; `verify_grain` misread a plan-key requirement as `no_suitable_tool`; the `item` parameter was undocumented (`2a0d74b`) |
| 4 | $0.088 | **7 of 9 grains closed by Tier A (0.778; 95% 0.453–0.937)**; 0 false closures under the independent re-check; both restarts kept the state hash; synthesis open for the person in both | a predicate–verifier mismatch, below |

All pilots ran t1 and t5 on DeepSeek-V4.1-Flash. Pilot 1 ($0.05, estimated)
is recorded above. The pilot total is about $0.41 of its $1 cap.

**Finding: a verifier can close a predicate it does not establish.** In
pilot 4, t1's R3 ("the staged synthesis is unchanged since it was staged")
was planned with `boundary.staged`. That verifier establishes that the round
wrote only through staging; it does not establish that the draft is
unchanged. Its statement holds, and the closure audit confirmed it, so by
the decision rule's letter this is not a false closure. But the predicate
itself was never checked. Admission checks that a verifier is able to close
a requirement, not that it fits the predicate's meaning.

Counting only fitting closures, pilot 4 is **6 of 9**. Before the full run,
the owner should decide how a predicate's verifier is fixed. One option: the
person names the verifier with each predicate in the task file, and
admission requires the plan to match.

### G5 pilot 5: person-named verifiers confirmed (2026-10-30)

| Pilot | Spend (metered) | Result |
| --- | --- | --- |
| 5 | $0.135 | **6 of 9 grains closed by Tier A (0.667; 95% 0.354–0.879)**; 0 false closures, and every closing verifier is the one the person named; both restarts kept the state hash |

The person-named verifiers (`beafaf8`) did their job on a real model. In t5
the Lead again planned `boundary.staged` for "the staged summary is unchanged
since it was staged", the same mismatch as pilot 4. Admission refused it ("the
person named target.diff_clean …"), the Lead re-planned, and the fitting
check passed.

In t1, a staged draft fell outside the contract's write targets and was
refused, so its unchanged-draft check failed rather than closing. That is
correct behaviour, not a closure.

The pilot total is about $0.55 of its $1 cap: pilot 1's estimate plus
pilots 2–5 metered. The mechanics now hold:
- metered spend that fails closed;
- the person sets requirements first;
- a fixed answer to questions;
- restart correctness;
- the independent closure audit;
- verifier fit enforced at admission.

The full run (8 tasks × 2 routes, $6 cap) awaits the owner's review of this
pilot.

### G5 full measurement (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| G5 measurement | run | this commit | reports/2026-10-30-g5-measurement.md ([archived: `reports/2026-10-30-g5-measurement.md`](ARCHIVED.md)); raw results under `tmp/g5/full-*` (local). |

Sixteen real audited sessions ran: 8 tasks on each of DeepSeek-V4.1-Flash and
MiMo-V2.6-Flash. **Tier A closed 32 of 74 grains, a pooled share of 0.432
(95% interval 0.326–0.546).** By route: DeepSeek 0.541, MiMo 0.324. The run
spent $2.37, metered; with the pilots, about $2.92 of the $8 cap. This
satisfies HARNESS-06's done-when ("measured on real sessions, not asserted")
for seven of the ten verifiers.

All four conditions of the approved decision rule are met:
- 16 of 16 histories are valid;
- 0 of 32 closures are false under the closure audit (20 independent
  re-checks, 12 re-runs);
- 15 of 15 forced restarts reproduced the state hash;
- the share is reported with its interval.

**G5 can be closed; that is the owner's decision.**

The run's own audit first reported 8 false closures. All of them were
findability re-runs that had been given no index, a runner omission. They
were re-audited offline with an index; the originals are kept, and the
runner is fixed.

Also found:
- 254 contract or plan refusals: admission is the hard step for these
  models;
- a 115-question loop by MiMo in t5;
- `no_suitable_tool` never exercised, because no contract addressed t6's
  partial requirement.

### G5 closure (2026-10-30)

The owner closed G5 ("Session-backed externalized long-horizon state and
Tier A work correctly") on 2026-10-30, against the decision rule they approved
before the run. All four conditions are met
(report ([archived: `reports/2026-10-30-g5-measurement.md`](ARCHIVED.md))):
1. 16 of 16 histories are valid.
2. 0 of 32 Tier A closures are false under the closure audit.
3. 15 of 15 forced restarts reproduced the state hash.
4. The share is reported with its interval: 0.432 (95% 0.326–0.546), pooled
   over DeepSeek-V4.1-Flash (0.541) and MiMo-V2.6-Flash (0.324).

HARNESS-06's last done-when, "the share of grains closed by Tier A is
measured on real sessions, not asserted", is met for seven of the ten
verifiers. `arithmetic.reproduces`, `coverage.status` and `claim_run.passed`
are covered by fixtures only, because this library has no material for them
(owner decision).

**What the closure does not claim:**
- a target share;
- results on other libraries, other tasks or other routes;
- Tier B review, which HARNESS-08 still evaluates.

Twelve of the 32 closures were re-run rather than independently re-checked.

Every gate from G0 to G5 is now green. The release queue's R0 is ready for a
release-owner decision, subject to its source-identity and lifecycle entry
gates. ACCEPT-02 (real host applications) and RELEASE-02/-03 remain.


### Codex review fixes (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| Codex review F1–F7 | fixed | this commit | Review ([archived: `reports/2026-10-30-code-review/REVIEW.md`](ARCHIVED.md)), reproduced locally before fixing. A regression test for each. Full suite: 1,851 passed, 2 skipped; the one failure, the task-file validator, is fixed and its 22 tests pass. |

A code review at `fd715f1` reproduced six defects. All six reproduced here
before any change:

| # | Defect | Fix |
| --- | --- | --- |
| F1 (P1) | A quote from the wrong source could verify a requirement, and the closure audit agreed | The person binds each predicate's **subject** (evidence id or note) as well as its verifier. `verify_grain` refuses a contradicting subject; `verified` needs every subject-taking pass to match the binding (an unbound pass is `partial`); the closure audit checks the binding independently (method `binding`). |
| F2 (P1) | A later contract inherited an earlier contract's results, and could replace a verified draft unnoticed | Results and reductions belong to a contract. A contract's audit and reduce phases wait for their own; `verified` names its contract and cites that contract's latest results. Recording an artifact at a path that already holds different content bumps the epoch, so earlier closures and acceptances go stale. |
| F3 (P1) | `get_note` (and `read_evidence`) bypassed the contract's read scope | Reads are resolved: a note named through a resolvable argument must lie in the targets, and an evidence id is readable only if its file is targeted or a note in the targets cites it. |
| F4 (P1) | Adopted-library indexing and watching followed Windows junctions | One rule, `content_roots.outside_scope`, used by the index walker and the watcher. It catches any reparse point, as the survey already did. |
| F5 (P2) | Excluded files and hidden Markdown entered adopted indexing | The same rule applies to files as well as folders. |
| F6 (P2) | The G5 dollar cap was checked only after a whole multi-call turn | The runner reserves each call's worst case before dispatch (4× the prompt estimate, which bounds the input tokens, plus the full output cap). It refuses the call when that could cross the cap, or when an earlier call had no usage. A shared ledger, `tmp/g5/ledger.json`, holds one $8 cap across runs under an exclusive lock, seeded with $2.91 already spent. |
| F7 | The G5 report wrongly said t6's partial requirement was never addressed | Corrected in a dated section; the original text is kept. |

**Real data re-checked.** With the task file now binding every predicate's
subject, all 29 subject-taking passes in the full run used exactly the
intended subject. The measured 32/74 holds in substance, but its assurance
was not enforced at the time.

**Compatibility.** Audited histories written before this change name no
contract on their `verified` reductions, so they replay as invalid. The only
such histories are the G5 runs under `tmp/g5/`; their measured results are
preserved in each `results.json`. No real library has audited sessions.

**Gates.** G3's three adoption defects (F4, F5, and part of F3) are fixed
with tests. Codex recommends requalifying G5 by re-running the measurement
under the fixed code and the bound task file before a release freeze.
Whether G5 and G3 stay closed is the owner's decision.

### G5 re-run under the fixed code (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| G5 re-measurement | run | this commit | Re-run section of the G5 report ([archived: `reports/2026-10-30-g5-measurement.md`](ARCHIVED.md)); `tmp/g5/rerun-*` (local). |

After the Codex fixes (`a9be71b`), the measurement was re-run with every
predicate's subject bound. **Tier A closed 25 of 74 grains, 0.338 (nominal
95% 0.240–0.451).** By route: DeepSeek 0.514, MiMo 0.162.

Every condition of the decision rule is met:
- 16 of 16 histories are valid;
- 0 of 25 closures are false, with every subject matching its binding;
- 16 of 16 restarts reproduced the state hash.

The run spent $1.78; the ledger stands at $4.70 of the $8 cap.

MiMo's drop has a single cause: it omitted the `verifiers` argument on 597
admission attempts. Recommended, not made: admission fills an omitted plan
entry from the person's binding.

G5 remains closed on this evidence unless the owner decides otherwise.

### Review scoping, admission fill and fixture fix (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| Admission fill | implemented | this commit | `closure.check_plan`, `admit_contract`; tests in `tests/test_research_round.py`. |
| T1 fixture fix | implemented | this commit | `tests/test_research_round.py`, both storage orders tested. |
| Review scoping | planned | this commit | §10.1 (REMED-01 to -08, UX-01) and §12 deferrals. The reviews themselves are committed. |

**Admission fill (owner decision).** When a contract's plan omits an entry
for a predicate whose verifier the person named, admission fills it from
that binding. `admit_contract` reports which entries it filled
(`filled_from_person`). A plan naming a different verifier is still refused,
and the fill is deterministic, so replay reproduces it.

**T1 (Codex consolidated review).** The test helper had bound the quote to
the first evidence record in storage order, so the wrong-source test
depended on hash order. The helper now takes the intended evidence
explicitly, and a test covers both storage orders.

**Newly reproduced at `818f1a2`.**
- **V1:** adopted validation flags frontmattered docs-tree READMEs as
  duplicate names, and ignores workspace-document links, which produces
  false orphans.
- **S1:** the `all` search reports `uncovered` with 0 considered over its own
  workspace hit, and a `source` argument does not restrict the workspace
  group.

Both are scoped as REMED-01 and REMED-02, which are release-blocking with
REMED-04.

**What went into the plan.** §10.1 adds REMED-01 to -08 and UX-01, with the
semantic advisory checker folded into HARNESS-08. §12 records what was
rejected or deferred, with reasons:
- the taint graph;
- adaptive audit bypass;
- paper-derived thresholds;
- screening aids;
- automatic merges;
- attached-root indexing;
- the development-agent profile;
- four review claims found false or unverified.

The release queue's R0 entry now requires REMED-01, -02 and -04.

The Codex and Gemini review documents are committed as evidence. This
folder's extracted paper texts and page images stay local (copyright), as in
earlier research folders.

### REMED-01 adopted-document validation (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-01 | implemented | this commit | `content_roots.is_managed` and `iter_files`; `index.py` (schema 5); `check_notes`; tests in `tests/test_workspace_documents.py` (4 new). Full suite: 1,860 passed, 2 skipped. |

**One classification.** In an adopted library, a note is managed when its own
frontmatter declares a type the content model knows (`type: source`,
`type: concept`). Anything else is the folder's own documentation, a
workspace document, whatever folder it sits in and whether or not it has
frontmatter. The index and `check_notes` now share this one rule
(`content_roots.is_managed`). Before, the index used "has no frontmatter" and
validation used something else again. The index schema is now version 5, so
existing indexes rebuild under the new rule.

**Validation, as Codex's reproduction inverts.**
- **No false duplicates:** a docs tree's `title:`-only READMEs are not
  flagged as duplicate notes.
- **No false orphans:** a workspace document's names and links are collected
  before any exemption, so a docs page linking to `[[Managed]]` prevents a
  false orphan.
- **Links resolve against an exclusion-aware inventory:** the same visibility
  rule as indexing, attachments included. An unresolved link from
  documentation is informational, not a warning.

**A managed note that loses its declaration** (C1, policy). A file with no
frontmatter inside a Librarian note folder is flagged at info level
(`undeclared_in_note_folder`), as either a managed note that lost its
declaration or the folder's own document. It is not reclassified by folder.
Recovering identity from the document-identity table is left to REMED-03.

**Intermittent failure seen once.**
`tests/test_core_mixed_acceptance.py::test_topic_partial_progress_is_item_local_and_resumes_after_restart`
failed in one full run (an injected interruption reported as `accepted: 0`).
It then passed in 3 single runs, in 4 runs of its whole file (108 tests), and
in a second full run. That test uses an ordinary library, which REMED-01 does
not change. The cause is not established; it is recorded here as the
taxonomy test's was.

### REMED-02 aggregate search contract (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-02 | implemented | this commit | `search.py` (`_everything`, the `source` check); tests in `tests/test_workspace_documents.py` (3 new). Full suite: 1,863 passed, 2 skipped. |

**Each group reports for itself.** The `all` intent's response now carries
`groups`: for each group that ran (orient, pattern, made, and workspace in an
adopted library), its own considered, matched, verdict, filtered-out count,
and whether filters applied.

The top-level figures summarise the groups instead of copying the sources
group:
- the verdict is the best group's;
- `coverage` names the group it came from and keeps every group's coverage;
- `considered` is the sum.

Codex's case of a workspace hit under a top-level "uncovered, 0 considered"
no longer happens.

**Filters say where they apply.** Constraints and `max_age_days` narrow only
the sources group. That group reports them as `applied`, the others as `not
applicable`, and an advisory says so.

**`source` is refused where it does nothing.** It narrows only `in_text` and
`technique`. With any other intent it is now refused with an explanation,
not silently ignored. No existing caller passed it elsewhere.

**Guidance** names every group that ran, workspace included.

### REMED-04 Workbench output and helper boundaries (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-04 | done; live Docker check passed | c72547b and the live-check commit | `workbench.py` (isolation policy, `_archive_outputs`, `_check_archive`, `_docker_stage`, host capture), `sandbox.py` (`drain`, `run_bounded`); tests in `tests/test_workbench_boundaries.py` (14 new); `scripts/workbench_live_check.py`. Full suite: 1,877 passed, 2 skipped. |

**Outputs are checked before they land (W1).** The export used to copy the
whole output volume onto this machine and only then measure it. Now the
volume streams out as a tar (`docker cp <helper>:/output -`) and each member
is checked before a byte is written:
- regular files and folders only: links, hard links, devices and pipes are
  refused and named;
- no path outside the engagement's folder;
- at most MAX_OUTPUT_FILES (1,000) files and MAX_OUTPUT_BYTES (100 MB), judged
  by the size the tar declares, so a member declaring ten gigabytes is never
  read.

Over a limit the export stops, keeps what already fit, and says why. The
result carries `export`: complete, stopped, files, bytes, refused. A failed
export is now reported, not returned as an empty list. The engagement's
output folder mirrors the volume, so leftovers from earlier exports do not
count against the limit or linger.

**What a process prints is bounded.** `subprocess.run(capture_output=True)`
held all of a command's output in memory before the last 8,000 characters
were kept. Every Workbench and sandbox command, and host execution, now keeps
only the last 64 KB per stream while it runs. It records how many bytes each
stream really produced (`output_bytes`). A timeout still kills and raises.

**One documented isolation policy for every helper.** The module docstring
states it, and `CONTAINED` (no network, all capabilities dropped,
no-new-privileges) builds every container's flags. Each phase adds only what
it needs:
- **provision:** read-only, root with FOWNER alone, for `chmod` on the output
  volume;
- **stage:** root without capabilities, with `tar -o`, so ownership is not
  restored; the archive is validated on this machine before any helper sees
  it, by the same check host extraction uses;
- **execute:** unchanged in substance, with flags now drawn from the policy;
- **export:** read-only and never started.

Helpers also have memory, CPU and process limits, and use `sh -c` instead of
a login shell. Before this, staging had no network, capability or privilege
restriction at all. Docker's default seccomp profile is relied on, not
asserted.

**Verified against a real engine.** The first commit (c72547b) was unit-tested
with faked helpers only, because Docker Desktop was updating. Once Docker was up,
`scripts/workbench_live_check.py` ran three hostile engagements and one benign
one on Docker 29.8.1 (builtin seccomp profile) with `python:3.11-slim` pinned
by digest. The output is in
remed04-live.json ([archived: `reports/2026-10-30-code-review/remed04-live.json`](ARCHIVED.md)).

- Provisioning and staging work with all capabilities dropped. The
  `docker cp ... -` stream names members `output/...`, as assumed. Nested
  folders land at their paths.
- Each hostile run printed 9 MB on stdout. 8,000 characters were kept, and
  `output_bytes` recorded the true 9,000,000.
- With a 1,000,000-byte limit, the export stopped at the 3 MB file before
  writing it. With a 10-file limit, it stopped after ten files.
- A symbolic link and a FIFO were refused and named. No helper container or
  volume was left behind. The benign run's output exported intact.

**One defect found live, fixed.** A run that hard-links a file produces a
stream carrying the bytes once and the other name as a link. The first
version refused the link, which here lost `keep.txt`, a legitimate output. A
hard link to a file already exported is now copied from that file and counted
against both limits. A hard link to anything else is refused. The live re-run
exports both names. Two unit tests cover the copy and its counting. The
size-limit message now gives bytes, not megabytes rounded to zero.

**Out of scope, noted.** The sandbox's `/landing` is a bind mount, so a run
can still write up to its own limits onto this machine before the pad is
checked afterwards. That is the separate `sandbox_run` path, not a Workbench
engagement. A per-run size quota there needs a volume or a filesystem quota;
it is left for a decision.

### REMED-03 closure lifecycle qualification (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-03 | implemented | this commit | `audit_events.py` (`known_fingerprints`, `drift`, `named_by_person`, `legacy_format`, result `inputs`), `session.py` (`reconcile`, `reconcile_open`), `tools/audited.py` (inputs; reconcile before reduce and accept), `tools/sessions.py` (resume), `app.py` (startup); tests in `tests/test_closure_lifecycle.py` (17 new); `scripts/audit_census.py`. Full suite: 1,894 passed, 2 skipped. |

**Every mutation route now stales a closure.** Before, only the watcher
recorded a change, and it sees only edits made outside the Core while the app
runs. Two routes went unrecorded:
- a Core write, for example by another session, which the watcher suppresses
  as the Core's own;
- an edit made while the app was closed.

A closure made on the old state stayed `verified`.

Now each verifier result records the files it read, by fingerprint (`inputs`):
the note or source it names, and the evidence record's file. Staged artifacts
already had theirs. `reconcile` compares every file the history knows with the
file now, and appends each difference as `external_edit` with source
`core_check`. That is the event and source the rules already defined, so the
existing epoch rule does the staling.

It runs:
- before `reduce_round` and `accept_artifact` record anything, so no closure or
  acceptance is ever recorded on a moved state;
- on `resume_session`;
- at startup, for every audited session that is not closed.

An edit the watcher already recorded is known, so it is not recorded twice.

**Contract boundaries** were done in a9be71b: results and reductions are
scoped to their contract, and replacing an artifact bumps the epoch. The
existing tests cover them and pass unchanged.

**A predicate stays partial unless the person named its check.** Subject-bearing
checks (a quote, a note, a source) already needed the person's binding. Two
checks have no subject, `target.diff_clean` and `boundary.staged`. A model
could plan one of them for any predicate, and a pass then verified, for
example, "the figure matches the source". Now `verified` needs the verifier
the person named for each predicate (`named_by_person`). Otherwise the Core's
reduction says `partial`, with the reason, and the rules refuse a `verified`
event. In the G5 tasks every predicate but t6 R1 is named, and t6 R1 was
already partial.

**Legacy histories read as legacy (C1).** A history written before a9be71b
has `verified` reductions that name no contract. Replayed under the new
rules, it read as `invalid_history`, which looks like corruption. Now replay
recognises that one retired format:
- it marks the history `legacy` and folds it up to that point for review;
- the outcome is `legacy_history`, and nothing in it reads as verified;
- the log is never rewritten, and no further audit event is accepted (a new
  audited session continues the work);
- an invalid history is still reported as invalid.

`scripts/audit_census.py` replays every stored G5 history. All 12 that read
as invalid are now legacy, and every one of them failed for exactly this
reason. The 30 others replay to the same outcomes as before. The output is in
remed03-legacy-census.txt ([archived: `reports/2026-10-30-code-review/remed03-legacy-census.txt`](ARCHIVED.md)).

**Histories tested:**
- new: inputs recorded; unchanged state reconciles to nothing;
- invalid: still invalid, not legacy;
- legacy: preserved byte for byte; closed to further events;
- interrupted: a torn last line is skipped with state unchanged; a round
  stopped before reduction resumes and verifies;
- stale: through a Core write, an evidence change, an edit while closed,
  startup, the watcher, and a human acceptance. A stale result is never cited.

**One fixture changed.** `tests/test_audited_session.py` recorded an
artifact's fingerprint as `"a" * 20` for a file that did not exist.
Reconciliation correctly found it changed on resume. The fixture now writes
the file and records its real fingerprint.

**Limits, recorded.**
- Between a Core write and the next reconcile, a status display can still
  show the old closure. It cannot be acted on: closure and acceptance
  reconcile first, and resume and startup reconcile too.
- A protected target the contract wrote, but that no result read and no
  artifact records, is covered by its target audit at that epoch, not by
  reconcile.
- Invalidation stays session-wide, by epoch, as the reviews accepted.

### REMED-05 durable per-call accounting for paid evaluation (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-05 | implemented | this commit | `providers.py` (`DispatchGate`, `set_dispatch_gate`, the gate in `_request`), `scripts/g5_measure.py` (`PaidDispatch`, `adopt_ledger`, `committed`), `scripts/delegate_deepinfra.py` (`classify_failure` reads raw transport errors); tests in `tests/test_paid_dispatch.py` (14 new). Full suite: 1,906 passed, 2 skipped. |

**What was wrong (F6 remainder).** The G5 runner wrote its spend to its own
ledger once per task, after the task ended. Three problems followed:
- A crash mid-task lost that task's spend.
- The pre-call guard reserved nothing durable. Its bound came from the loop's
  character estimate times four, and that estimate's relation to the real
  request was not shown.
- `providers._request` retries a timeout or a 429/5xx up to twice, so one
  guarded call could be up to three billable requests.

**Each HTTP attempt now holds a durable reservation.** `providers._request`
calls a process-wide dispatch gate before each attempt, retries included, and
again exactly once with how that attempt ended. A refusal before the attempt
sends nothing.

The G5 runner's gate (`PaidDispatch`) reserves each attempt under the ledger
lock. It uses the delegation service's own `reserve_call`. Each reservation is
sized from the exact serialized request bytes, an upper bound on input tokens
since a token is at least one byte, plus the request's `max_tokens` of output.
The ledger refuses a reservation:
- past the pool's cap;
- past this run's budget, which is a task cap on the ledger;
- past the per-call cap;
- for a request identical to one whose outcome is unknown.

**Settled by the delegation rules, through `settle_call`:**
- a reply with usage is `completed`, at its metered cost;
- an HTTP error or a refused connection, which the provider did not process, is
  `failed`, at nothing;
- anything else (a timeout, a dropped connection, a cancellation, a reply
  without usage) is `uncertain` at its whole reservation. At this commit it
  blocked every later dispatch of the run; `8b3844c` later narrowed that stop
  to the current task while preserving the reservation and both caps;
- a reply metered above its reservation is charged what it cost and also stops
  the run.

A crash between reserve and settle leaves the entry `started` at its
reservation, charged against the cap until a person runs
`delegate_ledger.py reconcile`.

**One ledger policy, not a third.** The G5 ledger is now the delegation
ledger: schema 2, pool `g5`, budget $8. `adopt_ledger` moves the first-format
file on the first run. Each earlier entry becomes one completed entry, the
sum is checked, and the old file is kept byte for byte as `ledger.g5v1.json`.

Checked on a copy of the real `tmp/g5/ledger.json`: $4.69723 before and after,
23 entries, backup identical. The real file is not touched until the next paid
run.

Reservations are per call under the ledger lock, so the run-long exclusive
lock is gone and concurrent runs share the cap safely. Its test was replaced.
The pre-call `guard` stays: it refuses before a request is even built, and it
covers scripted providers that never reach HTTP.

**Tests.** They run through the real `_request` against a local HTTP server:
- a metered call;
- a 503 then success: two reservations, one failed at nothing;
- a timeout: uncertain at the reservation, and the retry refused unsent;
- a reply without usage: uncertain, and the next call refused unsent;
- an injected crash: `started` kept, and the same request refused;
- the pool cap, the run budget, and two runs sharing one pool;
- a missing `max_tokens`, an unpriced endpoint, and a request without a body
  (not a model call);
- adoption, and its refusals.

**Not run:** no paid call was made. The gate's first real use will be the
next paid G5 run, REMED-08.

### REMED-06 admission usability and stall handling (2026-10-30)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-06 | implemented; bounded pilot not yet run | this commit | `audit_events.py` (predicate ids, refusal details), `closure.py` (`predicate_ref`, `authoritative_verifiers`, refusal details), `audit_projection.py` (`contract_skeleton`, ids, stall), `session.py` (`stall`, `park_stalled`, `AUDITED_STALL_LIMIT`), `loop.py` (a `stalled` result ends the turn), `tools/audited.py` (ids in `verify_grain`, cards); tests in `tests/test_admission_usability.py` (13 new). Full suite: 1,919 passed, 2 skipped. |

**Stable predicate ids (U2).** Each requirement's predicates get ids
(`p1`, `p2`, ...) in order of first appearance. A predicate keeps its id
across revisions, and an id is never reused. The ids are derived in replay,
so no event changes and old histories replay as before; the census is
unchanged.

The projection lists `R1.p1` beside each predicate's text. Two places accept
an id:
- a verifier plan accepts `R1.p1` as a key;
- `verify_grain` accepts `p1` or `R1.p1`.

Each id resolves to exactly one predicate. That is a semantics-preserving
normalisation, and admission then runs every check as before.

**A contract skeleton (U2).** While a contract is prepared (`manage`,
`preflight`), the projection carries `contract_skeleton`: `admit_contract`'s
arguments built from the person's bindings and the library alone. It holds:
- the requirements the proposal names;
- each predicate keyed by id, with the verifier the person named;
- the operations those checks need (`stage` for a staged draft or a
  human-judgment requirement, `untrusted` for reading evidence to quote);
- the paths the bound subjects name, including evidence files;
- the staging folder.

A predicate the person named no verifier for is never guessed. It is listed
under `needs`, with the verifiers that could close it, and the skeleton says
`complete: false`. Tested: a complete skeleton is admitted unchanged and its
round verifies.

**Structured refusal details (U2).** Admission refusals carry `details`, a
`kind` plus what was given and what would be admitted:

| Kind | Also carries |
| --- | --- |
| `unknown_predicate_key` | the valid ids and keys |
| `unknown_verifier` | the registered verifiers |
| `person_named_verifier` | the expected verifier and the one given |
| `missing_verifier` | the predicate id and the eligible verifiers |
| `verifier_cannot_close` | the predicate id and the eligible verifiers |
| `unknown_id`, `stale_epoch`, `revision`, `unknown_operation` | what was known, current or allowed |

The sentence text is unchanged, apart from naming ids.

**No-progress tracking parks the dependent requirement (U1, R4).** The
session counts the Lead's questions since the last progress, answered or
unanswered, including repeats the reuse guard answers at once. It counts
refused calls too. Progress is an admitted contract, an artifact, a verifier
result, a reduction, a target audit, or a revised requirement. The person's
own calls never count. The count is folded from the log, so it survives a
restart.

At the limit, the Core records `blocked` for the requirements the proposal
depends on, with the reason. If there is no proposal it uses the current
contract's requirements, and otherwise every open one. The result names what
was parked and what remains open for independent work, and the Lead's turn
ends there (`stopped: stalled`).

Nothing is answered for the person and no check is relaxed. The person
reopens a parked requirement by revising it.

**The limit.** `AUDITED_STALL_LIMIT` is 8, a provisional default of this build.
It is not a figure from the reviews: their two-question quota and 0.65
similarity threshold were rejected. `[session] audited_stall_limit` overrides
it, and REMED-08 should measure it.

Tested:
- answered rephrasings;
- repeats the reuse guard answers;
- repeated refusals, and a reset on progress;
- the person's own refusals;
- reopening;
- survival of a restart;
- a scripted runner Lead that only asks, which ends `settled: blocked` after
  exactly the limit's questions instead of running to `max_turns`.

**Not yet run: the bounded pilot.** "A bounded pilot shows less wasted
effort" needs paid calls. It overlaps REMED-08 (the targeted re-measurement
within the $8 ledger, $4.70 spent) and needs the owner's go-ahead and a
predeclared slice.

### UX-01 per-predicate inspector (2026-10-31)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| UX-01 | implemented | this commit | `audit_events.predicate_inspector` is a pure projection of folded Session state; `Session.to_dict` exposes it; the shared web/Obsidian UI renders it and invokes the existing person tools. Four focused backend tests, a browser action walk, and the full suite passed. No ledger or stored UI state was added. |

The inspector keeps one row per current predicate, including closed and stale
requirements. It shows the stable predicate id, the person's verifier and
bound subject, missing or mismatched subject keys, the latest current or
historical result, its exact statement, authority and strength, contract
integrity, epoch and staleness. Core verification, partial support and person
acceptance use separate labels. Invalid and legacy histories are read-only.

Historical artifacts remain visible beside the result or person decision, but
are not offered as fresh one-click acceptance actions after the epoch changes.
Current referenced artifacts can be accepted or rejected through the existing
person-only tools. Requesting more evidence uses `request_evidence`; every UI
action then reloads `session_status`, so the inspector is never a second source
of truth.

**Tested.** `tests/test_predicate_inspector.py` covers unchecked, passing,
failing, unbound and subject-mismatched predicates, stale historical results,
person acceptance, invalid/legacy histories, determinism and `session_status`
exposure. The shared UI build passed. The Playwright smoke walk opened a real
audited session, displayed `R1.p1` and its bound evidence, requested more
evidence through the UI, then observed revision 2 and stable `R1.p2` after the
explicit status refresh. The full Python suite passed: 1,923 passed, 2 skipped,
5 deselected in 602.30 seconds.

### ACCEPT-02 fresh Windows pass, local packet (2026-10-31)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| ACCEPT-02 | in progress; local artifact boundary passed, external real-host checks remain | this commit | Fresh candidate wheel/Obsidian/Cowork artifacts; 106 focused Windows tests; installed-wheel Host/UI/MCP lifecycle; simultaneous packaged Browser/Cowork protocol; successful rollback with unchanged vault content. See `reports/2026-10-31-accept02-windows-acceptance.md`. |

The pass records Windows 11 25H2, Python 3.11.3, Chrome/Edge 156 and
Docker client 29.8.1. Docker's daemon was not running and no Obsidian
executable was found in the original packet. The report contains the remaining
hands-on checklist for real Obsidian/SecretStorage, dirty documents, the real
Claude/Cowork UI, mixed three-client traffic and external application handles.
ACCEPT-02 remains open until that evidence is retained with the exact host
versions.

#### ACCEPT-02 current-candidate refresh (2026-11-02)

The local packet was rerun at exact revision `bdfd8344ad14`. The complete suite
passed (1,935 passed, 2 skipped, 5 deselected), the fresh focused packet passed
(106 passed, 1 deselected), and clean installed-wheel plus packaged
Browser/Cowork smokes passed with 148 tools and a clean shared-Core shutdown.
The corrected rollback rehearsal activated different package bytes, left all
durable vault files outside runtime unchanged, and returned zero failed
required Doctor checks on both versions. Exact artifact and manifest hashes
are retained in `reports/2026-10-31-accept02-windows-acceptance.md`.

This is refreshed local evidence, not task closure. Obsidian was not installed
and the external real-host checklist above remains.

A subsequent fresh live-Docker run passed on Docker Desktop 4.93.0 / engine
29.8.1 with WSL 3.0.3.0 and digest-pinned
`python@sha256:db20d8506e2f15b6db39b40b6015ca46bae855dec6dd326d462cfe79ae972893`.
Three hostile runs enforced stdout, byte, count and file-type boundaries; the
benign result exported intact; no helper container or volume remained. Exact
JSON is retained in `reports/2026-11-02-accept02-live-docker.json`. This closes
only the Docker checklist item; ACCEPT-02 remains in progress.

#### ACCEPT-02 real-Obsidian refresh (2026-11-03)

The exact candidate plugin and wheel ran in a byte-verified disposable copy of
a real 163-file Obsidian vault. The shared UI and controls passed in real
Obsidian; one plugin-owned compatible Core held the vault lease with ready
writer/index state. A synchronized real edit produced a `DOCUMENT_ACTIVE`
write-conflict checkpoint, preserved the dirty note byte-for-byte and allowed
an unrelated write.

The earlier chat-timed attempt arrived after the ten-second lease expired,
temporarily changed the note, and was restored to its exact pre-attempt hash;
it is recorded as a procedure failure, not counted as a boundary pass. Sanitized
evidence is retained in `reports/2026-11-03-accept02-obsidian-dirty.json`.

The repaired working-tree Obsidian bundle was then overlaid on the exact
`bdfd834` base plugin in the disposable vault. The following recovery and
SecretStorage results qualify that remediation overlay rather than the
unchanged old plugin ZIP. Final review additionally moved diagnostic parsing
from child exit to post-stdio close to remove a final-output race; that focused
contract passed but was not separately repeated in the real host. Real Obsidian
SecretStorage selection, rotation and cleanup passed with two dummy OpenAI
entries. Each selection restarted the plugin-owned Core; the Core
reported `obsidian_managed`; a browser overwrite was refused with HTTP 409; the
plugin retained only the selected secret ID; and neither full dummy value
appeared in loopback responses or vault files. Cleanup left `saved: false` and a
blank stored ID. No provider call was made. Sanitized evidence is retained in
`reports/2026-11-03-accept02-obsidian-secretstorage.json`.

The walk found and repaired three real-host UX defects: a generic `.popover`
class collided with Obsidian's host CSS, the `retry_after_review` label implied
an automatic retry/review screen that does not exist, and ordinary **Try again**
could not recover a dead Core's stale vault lease. The selector is now
namespaced and covered by hostile-host-CSS geometry checks; the checkpoint copy
now states that the write must be retried manually; and a typed stale-lease
error offers a one-shot explicit **Recover and try again** action. The person
confirmed the recovery flow in real Obsidian. The shared UI smoke, both builds
and five focused adapter contract tests pass. The complete repository suite
then passed **1,938 tests, 2 skipped, 5 deselected**.

The remaining external-handle boundary then passed against the live
Obsidian-owned Core using independent Windows processes. A PowerShell process
denied delete sharing on a Markdown target: the Core returned an explicit
WinError 5 in 1.007 seconds, retained the original revision, left no temp file,
kept unrelated writes live, and succeeded when the same revision was retried
after release. A separate query-only Python/SQLite process pinned a 48-note
snapshot while the Core created/indexed three notes, reported 51 and grew the
WAL; the pinned reader still saw 48. After release, another Core write passed
and a fresh reader saw 52 with `integrity_check = ok`. These are real
cross-process handles with scripted holders, not GUI-application claims. The
public API exposes no checkpoint counters, so the prior Windows fixture remains
the evidence for passive-checkpoint reporting and convergence. Exact results
are retained in `reports/2026-11-03-accept02-external-handles.json`.

The person then retained the authoritative in-app Obsidian About version as
**1.12.7**. The earlier 1.15.0 window-title observation is not application-version
evidence.

A second real-host retest exposed Obsidian's fixed-height normal-button and
generic `.card` rules, plus a persisted 1515.5-pixel Librarian right sidedock
that squeezed the editor into single-character columns. Model elements now use
model-specific class names and reset the host button layout; the plugin creates
and migrates to a main-workspace tab. The hostile-CSS smoke covers the actual
grid/card/button rules, both bundles build, and six focused adapter contracts
pass. The rebuilt bundle was installed and the person confirmed the corrected
layout in real Obsidian 1.12.7.

ACCEPT-02 remains open only for the real Browser+Obsidian+Claude/Cowork
mixed-client run.

### REMED-08 measurement and REMED-06 exit (2026-11-02)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-08 | implemented | this commit | The approved canary, MiMo primary and DeepSeek control are complete within the existing $8 G5 ledger. The split-run measures and decision rule are recorded in `reports/2026-10-30-g5-measurement.md`. |
| REMED-06 | implemented; bounded-pilot exit met | `4742baa`, this commit | Scripted stall/refusal fixtures already passed. In the bounded candidate, MiMo refusals fell 881 → 54, calls/Tier A 72.3 → 22.5 and `max_turns` stops 5 → 0; the admission guard held. |

The candidate covered eight tasks on each of two routes. DeepSeek improved
from 19/37 to 28/37 Tier A with 19 refusals. MiMo improved from 6/37 to 10/37
with 54 refusals. All 16 histories were valid, all 38 closures held, every one
of the 14 forced restarts that was reached reproduced the state hash, and no
verified reduction bypassed the verifier the person named. MiMo t4 settled
and t7 timed out before their restart points.

The pilot cost $0.87900: 524 completed dispatches and three uncertain MiMo
timeouts. Each uncertainty retains its full reservation. The owner approved
task-local stopping before the final slice; `8b3844c` implements it, and the
t7 timeout demonstrated that t8 could continue within the remaining caps.
The three uncertain entries are left for owner reconciliation.

This closes only the declared exit rule. The measurement cannot isolate
REMED-06 from the other changes since the fixed-code baseline, especially the
omitted-plan-entry fix. The sample is eight tasks per route and the Wilson
intervals are nominal because grains within sessions are correlated.

**Tests and evidence tooling.** `scripts/remed08_measures.py` now combines
provider-interrupted run folders, excludes not-started placeholders and
rejects duplicate measured tasks. Its regression test and the paid-dispatch
policy tests pass (15 focused tests). Full suite: 1,925 passed, 2 skipped,
5 deselected in 630.12 seconds.

### REMED-07 model-view and reachability qualification (2026-11-02)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| REMED-07 | implemented | this commit | Exact long-session wire sizes, effective profile/route/root context, audited registered/offered/admission boundaries and virtual-time retry/cancel outcomes are recorded in `reports/2026-11-02-remed07-qualification.md`. No paid or external call was made. |

The bounded Manager projection does not replace runtime history. At 50
historical rounds the actual serialized request was 27,470 bytes on the
OpenAI-compatible renderer and 28,529 bytes on Anthropic. Both retained the
first, last and current history markers; the capture retained only counts and
digests.

The capability manifest now uses the same bundle selector as `Loop.tools()`
and receives a non-secret snapshot derived from the App's selected profile,
canonical role bindings, host/endpoint checks, route allow-list, passive
qualification and adopted/attached roots. Missing context fails closed.
Audited phase surfaces are 10/7/10/8/6 tools for
manage/preflight/execute/audit/reduce under the default Lead. The manifest
labels admission `checked_at_call_time`; it never promotes an offered tool to
pre-authorized.

The real Registry admitted every required action in a scripted full audited
round. Person-only and role-inappropriate tools remained hidden/refused. With
virtual time, a bounded transient retried once after 0.25 seconds, a
retry-disabled profile failed once, cancellation during backoff was typed and
leaked no slot, and a pre-cancelled route sent nothing. Existing OpenAI and
Anthropic slow-socket cancellation tests remain the real transport check.

**Verification:** 80 focused/adjacent tests passed in 42.02 seconds. Full
suite: 1,935 passed, 2 skipped, 5 deselected in 629.83 seconds.

### MF-003, MF-004 diagnosis, MF-005 and MF-007 outgoing isolation (2026-11-04)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-003 | implemented | this commit | Adoption recorded in §10.2. Terminology, regression manifest and handoff note reconciled. Generator evidence records fixed. |
| MF-004 | partial (diagnosis) | this commit | Hosted failure observed but not reproduced locally. Needs the CI job logs. |
| MF-005 | implemented | this commit | `ui/src/main.ts`; three new smoke steps in `ui/smoke.mjs`. |
| MF-007 | partial (outgoing half) | this commit | `ui/src/style.css`, `ui/src/settings.ts`; one new smoke step. The incoming class-collision half remains. |

**MF-003, adoption.** The owner adopted the corrected master finalization set.
It is recorded in §10.2:
- the set itself, and the rules for the MF queue;
- the release roles;
- the 75-row / 69-dispatchable count;
- a crosswalk from every area of this plan;
- the order of work.

A pointer at the top of the plan and a note on §18 mark the October sequencing
as history. `terminology.md` now defines the qualifiers `experimental` and
`deferred`, the release roles and the evidence states. The regression manifest
has a current-status table and the schema for MF rows, which are added only
when a packet is admitted. The 2026-10-31 handoff note is marked superseded:
it listed nine already-implemented tasks as open.

Codex's evidence-record corrections were applied in the generator:
- the system report cites a fresh exact-head suite run, read from its retained
  record;
- `validation.json` snapshots the shared delegation ledger as well as G5;
- the assessment and the suite record are among the hashed sources;
- the plan explains its six umbrella rows.

New `scripts/record_suite_run.py` runs the suite and retains the command,
environment, commit, tracked changes, exit code and complete output.

**MF-004, hosted CI (diagnosis only).**
- **Observed by API:** Core CI fails its "Run L0/Core suite" step on Python
  3.11, 3.12 and 3.13 at `40ec923`, and on every push since 2026-10-29. Wheel
  smoke and adapters pass.
- **Clean-clone reproduction:** a clone at `40ec923` with a fresh Python 3.11
  environment and CI's install step passed 1,939, skipped 2, deselected 5, with
  exit code 0 and no tracked changes
  (`reports/2026-11-04-evidence/suite-40ec923-clean.json`).
- **What that rules out:** neither a fresh checkout nor the Python version
  explains the failure on 3.11. The built UI bundles are tracked, so a missing
  asset does not either.
- **Remaining suspect:** the hosted runner itself, for example an
  Administrator account on Windows Server. That would fit the reported
  credential-file ACL assertion.

The packet requires the exact failing selectors from fresh CI. The job logs
need repository authentication, which this machine lacks (no `gh`, no token).
MF-004 waits on the owner supplying the logs or authenticating `gh`.

**MF-005, composer and Stop (G01, G02).**
- The draft stays until the server accepts it. A refusal or a lost connection
  keeps the text and attachments.
- Success clears only what was sent, so text typed while the request was
  pending survives.
- One request at a time: a second press while one is pending sends nothing.
  Retry uses the same guard.
- Enter sends, and only sends: while a reply runs it does nothing.
- Stop is a separate action on the same button. It shows "Stopping…",
  disabled, until the Core reports `turn_done` or `error`.

The smoke test checks:
- the refused send keeps "hello" in one request;
- one POST while one is pending;
- newer text survives a success;
- Enter while busy sends no cancel;
- Stop sends one cancel, then waits.

The busy case presents `/api/state` as busy, because the faked accepted send
starts no real turn.

**MF-007, outgoing isolation (G04).** The app's only dialog, Settings, now
carries `lib-dialog`. All 49 bare `dialog` selectors in `ui/src/style.css` are
anchored to `dialog.lib-dialog`, and none remain. `obsidian/dist/styles.css`
is a copy of that file, so it had 40 unscoped `dialog` rules and now has none.
The smoke test injects a foreign `<dialog>` and confirms it keeps browser
defaults: box-sizing, padding, cursor, input width and border radius. The
Librarian's own settings dialog keeps its styling.

The `dialog.reader` selector has no element behind it. It is kept, anchored,
for now.

The incoming half of MF-007 remains: host selectors matching generic owned
classes such as `.badge`, `.title`, `.tabs`, `.page`, `.primary` and `.ghost`.
Namespacing them touches every emitter and selector across ten files.

**Verification:**
- `npm.cmd --prefix ui run build` and `npm.cmd --prefix obsidian run build`
  (type check and bundle);
- `npm.cmd --prefix ui run smoke`: 45 steps passed (it was 43 before these
  changes);
- `tests/test_obsidian_adapter_contract.py`: 16 passed;
- full suite: 1,939 passed, 2 skipped, 5 deselected, exit code 0 (`reports/2026-11-04-evidence/suite-mf003-005-007.json`).

The demo server's connection-reset tracebacks during the smoke run are its
own logging of closed browser connections. They are not failures.

### MF-004, hosted Core CI (2026-11-04)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-004 | implemented locally; hosted CI unconfirmed until the next push | this commit | `src/resource_librarian/file_access.py`, `index.py`, `keys.py`; new `tests/test_windows_file_metadata.py`. Evidence in `reports/2026-11-04-evidence/`. |

**The hosted failures.** `gh` was installed and signed in by the owner, and the
failed job logs of run 41567602480 (head `40ec923`) were read. They are kept as
`ci-41567602480-failures.json`: every failing selector per lane, the summary
lines, the job conclusions and the SHA-256 of the downloaded log.
- Python 3.11: 1 failed, 1,937 passed.
- Python 3.12 and 3.13: 262 failed, 1,671 passed, 5 errors each.

**Cause 1, Python 3.12+ on Windows (262 failures).** From 3.12, Windows
`st_ctime` is the NTFS change time; creation time moved to `st_birthtime`.
For a freshly written, unchanged file, `os.stat` reported a change time 1 ms
behind the one `os.fstat` reported, and it stayed behind. The index's snapshot
read compares the open handle with the path, and its stored identity
(`device:inode:ctime`) is compared with a path stat on refresh. So every newly
written note raised `FileChangedError` or never settled. Rebuild and refresh
skip such files, so the remaining failures (KeyErrors, notes not found,
"the Markdown tree remained active") followed from notes missing from the
index.

Reproduced with Python 3.12.13 and 3.13.14 installed by `uv` into the
scratchpad, in a clean clone. A probe showed `st_ctime_ns` differing between
`fstat` and `stat` while `st_birthtime_ns`, the device, the inode, the mtime and
the size agreed. So this is a Python-version difference, not the hosted runner.

**Fix:** `file_access.identity_time_ns()` uses the creation time on Windows and
`st_ctime_ns` on POSIX, unchanged. It drives the snapshot's three comparisons,
the stored identity and the refresh comparison (`file_identity()`).
- On Python 3.11 the identity string is unchanged, so existing indexes see no
  churn.
- Under 3.12+ the volume serial is 64-bit rather than 32-bit, so the first
  refresh after a Python upgrade re-reads each note once. A note whose content
  is unchanged gets a metadata-only update.

**Cause 2, the elevated runner (the 3.11 failure, also on 3.12 and 3.13).**
GitHub's `runneradmin` runs elevated, and an elevated process gives each file
it creates an explicit High integrity label. `icacls` prints that label
("Mandatory Label\High Mandatory Level:(NW)") among the grants, so
`keys.owner_only()` counted two grants and rejected a correctly protected key
file.

Reproduced unelevated by lowering a protected file to a Low label, which
`icacls` prints the same way. **Fix:** label-only lines, whose flags are only
NW, NR or NX, are not counted as grants, in any display language. A real
second grant still fails the check (tested with Everyone:R).

**Branch rules (packet requirement).** `master` reports `protected: false`. Its
protection endpoint answers 404 "Branch not protected", and the repository and
branch rulesets are empty. This is recorded in the CI evidence file.

**Verification:** the full suite in a clean clone at `6b73fd6` with this change
applied, using `scripts/record_suite_run.py`:
- Python 3.11: 1942 passed, 2 skipped, 5 deselected in 594.22s (0:09:54) (exit 0, Python 3.11.3), `suite-mf004-py311.json`;
- Python 3.12: 1942 passed, 2 skipped, 5 deselected, 5 warnings in 639.21s (0:10:39) (exit 0, Python 3.12.13), `suite-mf004-py312.json`;
- Python 3.13: 1942 passed, 2 skipped, 5 deselected, 5 warnings in 598.92s (0:09:58) (exit 0, Python 3.13.14), `suite-mf004-py313.json`.

Each record lists the seven modified tracked files the run tested; the new test
file was untracked, so the records do not list it. In these three
records the first status line lost its leading space ("M" for " M"), because the
recorder trimmed git's output; this commit fixes that in `record_suite_run.py`.

**Observed, not in this packet:** the five warnings on 3.12 and 3.13, also present
in hosted CI, are one `DeprecationWarning` from `workbench.py:294`. It extracts a
tar archive without a `filter=` argument, and Python 3.14 changes that default
to filter archives.

Not verified: hosted CI itself. The packet closes when the first push after
this commit shows Core green on all three lanes.

### MF-004, second pass after the first hosted run (2026-11-04)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-004 | partial: the change-time fix holds on hosted CI; key-file check reworked, hosted result pending | this commit | `src/resource_librarian/keys.py`, `promote.py` (cause name); tests in `tests/test_windows_file_metadata.py`, `tests/test_app.py`, `tests/test_core_source_promotion.py`. Evidence: `ci-41912301225-failures.json`, `suite-mf004b-py3*.json`. |

**Hosted run 41912301225, head `2602512`:**
- Python 3.11 and 3.12: 2 failed, 1,939 passed.
- Python 3.13: 3 failed, 1,938 passed.

None of the failures is a `FileChangedError`. The change-time fix holds on all
three lanes.

**Correction to the entry above.** The integrity-label explanation of the
key-file failure was wrong, or not enough. On the runner, the new test failed
its first check, before any label was added. What was reproduced locally was a
real weakness in parsing icacls text, not the runner's cause. The runner's
actual access list is still unobserved.

**Change.** Key-file protection now goes through the Windows API.
- `_owner_only` writes a protected access list with one allow entry for the
  current user's SID (`D:P(A;;FA;;;<SID>)`). If that call fails, it falls back
  to icacls.
- `owner_only` reads the access list as SDDL (`dacl_sddl`). It accepts a
  protected list whose only entry is an explicit allow for the current user;
  an account written as an alias, such as `LA`, is compared in full SID form.

Neither depends on icacls display text or the display language, and labels
cannot appear, because they live in the SACL. Files that icacls protected
earlier (`D:PAI(...)`) still pass, and a test covers that. When the check
fails, the tests now print the SDDL, so a failure on the runner will name the
extra entry.

**Intermittent, not fixed.** `test_unrelated_note_stays_editable_during_acceptance`
failed on hosted 3.13 only, accepting 0 items instead of 1.
- On local 3.13.14 it passed 20 isolated runs and 3 whole-file runs. In full
  suites it failed in 1 of 3 runs (`suite-mf004b-py313.json`).
- With its new assertion message, the failure reads: "promotion interrupted
  (PromotionInterruptedError); completed writes: ['Sou…". Acceptance stopped
  after durable writes.
- The message named the wrapper, not the cause, because staging re-wraps a
  promotion interruption. `PromotionInterruptedError` now carries the original
  cause's type name through a re-wrap (`cause_name`), and a test covers that.
  The next occurrence will name the cause.
- A probe run that logged root causes passed, so the cause is still unobserved.

The test also failed in the earlier hosted run, where `FileChangedError`
explains that failure. It needs its own diagnosis, outside this packet.

**Verification:** the full suite in a clean clone at `2602512`, with the
key-file and test changes applied:
- Python 3.11: 1951 passed, 2 skipped, 5 deselected in 596.30s (0:09:56) (exit 0, Python 3.11.3), `suite-mf004b-py311.json`;
- Python 3.12: 1951 passed, 2 skipped, 5 deselected, 5 warnings in 611.70s (0:10:11) (exit 0, Python 3.12.13), `suite-mf004b-py312.json`;
- Python 3.13: 1 failed, 1950 passed, 2 skipped, 5 deselected, 5 warnings in 589.98s (0:09:49) (exit 1, Python 3.13.14), `suite-mf004b-py313.json`. The one failure is the
  intermittent test above.

The `cause_name` change followed. Its checks: `test_core_source_promotion.py`
and `test_core_catalog.py` (69 passed), and the full suite on 3.11 (1952 passed, 2 skipped, 5 deselected in 626.69s (0:10:26) (exit 0, Python 3.11.3),
`suite-mf004c-py311.json`).

Not verified: hosted CI, until the next push.

### MF-007, incoming isolation: owned classes namespaced (2026-11-04)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-007 | implemented (both halves) | this commit | `ui/src/dom.ts`, `style.css`, the class sites in `chat.ts`, `main.ts`, `pane.ts`, `settings.ts`, `speech.ts` and `views.ts`; `ui/smoke.mjs`; `tests/test_obsidian_adapter_contract.py`; rebuilt bundles. |

**The defect (G05).** Root scoping stopped the app's rules leaking out, but a
host's rules could still reach in: Obsidian's or another plugin's `.title`,
`.badge`, `.tabs`, `.page` or `.primary` matched the app's elements, because
the app used those bare names.

**Change.** Every owned class is namespaced in the DOM with `lib-`.
- **One choke point.** `h()` passes its class attribute through `cls()`,
  which prefixes each token not already `lib-` or `librarian-`. Source keeps
  local names (`class: "title"`) and the DOM carries `lib-title`, much like
  CSS modules. This covers the 849 `class:` sites, including ternaries,
  template literals and names passed in by callers, without rewriting each one.
- **The direct sites.** The 25 `className` assignments, 14 `classList` calls,
  `setAttribute("class")` and the class-bearing `querySelector`, `closest` and
  `matches` strings go through `cls()` or `sel()`. `sel()` namespaces the class
  names in a selector.
- **The stylesheet.** All 180 bare class names in `style.css` selectors are
  now `.lib-*`. Comments and declarations are untouched. `.view-content` stays,
  because it is Obsidian's own ItemView container; `librarian-*` stays too.
  `obsidian/dist/styles.css` is rebuilt from it.
- **The smoke test.** Its selectors were renamed. Quoted `has-text(...)` text
  and `>> text=` segments are left as written, so a filename such as
  `osquery.md` is not renamed.

**Checks.**
- The smoke test audits the live DOM after the whole run: no class under the
  Librarian root lacks `lib-` or `librarian-`. It then injects a hostile host
  sheet that hides `.title`, `.badge`, `.tabs`, `.page`, `.primary`, `.ghost`,
  `.row`, `.item`, `.send` and more. The header title and the Send button stay
  visible.
- `test_every_owned_class_is_namespaced_in_both_stylesheets` checks the class
  selectors of both `ui/src/style.css` and `obsidian/dist/styles.css`, and that
  `h()` namespaces its class attribute.
- The earlier hostile `.popover`/`.grid`/`.card` sheet and the model-card fix
  are retained.

**Limits.**
- Namespacing does not make the app immune to hostile `!important` rules
  aimed at the new names.
- Element-level host rules, such as Obsidian's `button` heights, are not
  class collisions. Only the existing owned baselines cover them. The packet's
  other widths and overlay work is MF-008.

**Verification:**
- `npm.cmd --prefix ui run build` and `npm.cmd --prefix obsidian run build`
  (type check and bundle);
- `npm.cmd --prefix ui run smoke`: 46 steps passed (45 before);
- `tests/test_obsidian_adapter_contract.py` and the wheel smoke: 13 passed;
- full suite: 1953 passed, 2 skipped, 5 deselected in 633.71s (0:10:33) (exit 0, Python 3.11.3) (`suite-mf007b-py311.json`).

### MF-004, third pass: the runner's access list observed (2026-11-04)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-004 | implemented; hosted result read from the run this push starts | this commit | `tests/test_windows_file_metadata.py`. Evidence: `ci-41928589143-failures.json`, `suite-mf004d-py311.json`. |

**Hosted run 41928589143, head `276b067`.** Each lane had 1,950 passed and 1
failed. The failure was the same on every lane:
`test_a_file_protected_by_icacls_still_counts`.
- The API-based key-file protection passed on all three lanes, including
  `test_keys_are_saved_confirmed_and_never_returned`, the original failure.
- The intermittent 3.13 promotion test passed this time.

**What the runner showed.** The new diagnostic printed the access list that
`icacls /inheritance:r /grant:r <user>:F` leaves on the runner:
- 3.12 and 3.13: `D:PAI(A;;FA;;;LA)(A;;FA;;;SY)(A;;FA;;;BA)(A;;FA;;;OW)`;
- 3.11: `D:PAI(A;;FA;;;SY)(A;;FA;;;BA)(A;;FA;;;LA)`.

The user is `LA`, the built-in Administrator account the runner runs as.
SYSTEM, Administrators and OWNER RIGHTS keep explicit entries, so the
icacls-protected file was never owner-only there. That is the original
hosted cause. Unelevated on this machine, the same command leaves one entry.

**Change.** The compatibility test assumed icacls always leaves one entry, and
the runner disproved that. It now checks two things:
- the key-file check matches the real access list: owner-only exactly when one
  entry remains;
- protecting the file again through the API makes it owner-only.

The test was renamed `test_an_icacls_protected_file_is_judged_by_its_real_access_list`.
An installation whose key file kept such extra entries gets it re-protected
through the API on its next key save, because every fallback-file write
protects the file. Nothing reports the file in between: the `_owner_only`
docstring said `doctor` did, but no doctor check calls `owner_only`. The
docstring is corrected.

**Verification:** the key-file tests passed on 3.11 (13), 3.12 (12) and 3.13
(12). Full suite: 1953 passed, 2 skipped, 5 deselected in 615.05s (0:10:15) (exit 0, Python 3.11.3) (`suite-mf004d-py311.json`). The run had already
imported `keys.py` when its docstring was corrected; that edit changes no
code.

### MF-006, truthful mutation feedback (2026-11-04)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-006 | implemented | this commit | `ui/src/main.ts`, `ui/src/panels.ts`, `obsidian/src/main.ts`; one new smoke step; one new adapter contract test. |

The defects (G19) were controls that showed more than the Core had confirmed.
Each now shows the confirmed state, or says plainly what is pending or refused.
- **Mode.** A refused change left the clicked radio checked, showing a mode
  the Core had refused. It now reselects the last mode the Core accepted and
  says "Mode not changed: …".
  The last accepted mode is tracked, so a second change restores the right one.
- **Effort.** A refused save left the slider on the unsaved level. It now
  repaints the confirmed level and says "Effort not changed: …".
- **Forget a library.** The rejection was swallowed (`.catch(() => undefined)`)
  and the list re-rendered as if it had worked. Now the button is disabled
  while the request runs. A refusal keeps the row, re-enables the button and
  names the library and the reason.
- **Clear model selection.** "Selection cleared" was set before the save, so
  a failure could say it had cleared. `save()` now reports success, and the
  toast follows it.
- **Switching library with work running.** The button said "let it finish in
  the background". The Core does keep the old library's work running
  (`App.retire`), but this window never reports its outcome, and the work can
  still fail. The button now reads "Switch anyway", and the note says the
  outcome will not be shown here and that switching back shows it.
- **Cancelling a workflow.** The ✕ gave no feedback. A pressed cancel now shows
  "Cancelling…", disabled and `aria-busy`, until the Core reports the run
  stopped. A refusal restores ✕ and says why.
- **Resolving a checkpoint.** The card's choices are disabled while the
  decision is recorded, so one press records one decision. A refusal restores
  them and says "Decision not recorded: …". Resolving still records the
  decision only. The write-conflict text already says it never retries the
  blocked write; that is unchanged and still contract-tested.
- **Obsidian mount check.** If the Core failed the `/api/meta` check, the view
  said it could not mount and offered nothing. It now offers "Try again", an
  ordinary retry, with `render(false)`. Only a typed stale lease offers
  takeover, as before.

**Smoke step** "refused changes roll back to the confirmed state; pending
cancels and decisions say so". Every refusal is mocked as a 409 from the Core.
- **Effort:** a refused change returns the slider to the confirmed level.
- **Mode:** a refused change keeps the confirmed radio selected.
- **Forget:** a refusal keeps the row and its button usable.
- **Checkpoint:** while the decision is being recorded, the card's choices
  are disabled. After the refusal they are enabled again, and exactly one
  request was sent.
- **Cancel:** a mocked running workflow shows "Cancelling…", disabled, and
  stays that way after the Core accepts the request.

**Verification:**
- both bundles type-check and build;
- `npm.cmd --prefix ui run smoke`: 47 steps passed;
- `tests/test_obsidian_adapter_contract.py`: 8 passed;
- full suite: 1954 passed, 2 skipped, 5 deselected in 606.02s (0:10:06) (exit 0, Python 3.11.3) (`suite-mf006-py311.json`).

### MF-004 hosted result; MF-007 packaged-smoke selector (2026-11-04)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-004 | implemented; Core green on hosted CI | `2602512`, `276b067`, `5261203` | `ci-41932890363.json`. |
| MF-007 | follow-up fix | this commit | `ui/packaged-smoke.mjs`, `ui/smoke.mjs`. |

**Hosted run 41932890363, head `5261203`.** Core passed on 3.11, 3.12 and 3.13,
and so did all three wheel-smoke jobs. That meets MF-004's packet: hosted CI was
red at 1/262/262 failures on 2026-11-03.

The adapters job failed. `ui/packaged-smoke.mjs:170` timed out waiting for
`.view.search .results`, a class selector the MF-007 rename (`808ee39`)
namespaced. I renamed `ui/smoke.mjs` but missed the second browser script.

**Fix.** The selector is now `.lib-view.lib-search .lib-results`. `ui/smoke.mjs`
asserts that same selector exists after a real search, so the two scripts stay
in step. Every other selector in the packaged smoke is a role, an
`aria-label`, an element or `button.lib-switch`, which needs no change.
`src/resource_librarian/library_picker.py` is a separate standalone page with
its own stylesheet, so it is outside the rename.

**Verification.**
- `npm.cmd --prefix ui run smoke`: 47 steps passed, with the new assertion.
- `tests/test_packaged_adapter_smoke.py`: 5 passed.
- The full packaged-adapter smoke (`scripts/smoke-packaged-adapters.ps1`) was
  not run here. Its build script needs PowerShell 7 (`IO.Compression.ZipArchive`),
  and this machine has only Windows PowerShell 5.1. The adapters job of the
  next hosted run is its check.
- The Python suite was not rerun: only the two browser scripts changed, and
  pytest runs neither. Its last run, at `75b4df4`, was 1,954 passed.

### MF-008 part 1: layout follows the root, not the window (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-008 | partial (container queries and Search width; the split clamp and overlay lifecycle remain) | this commit | `ui/src/style.css`, `ui/src/views.ts`; one smoke step; one contract test. |

**Hosted CI is green on every job** at `31016a8` (run 41935470867), for the
first time since 2026-10-29: Core on 3.11, 3.12 and 3.13, wheel smoke and the
adapters job. That confirms the packaged-smoke selector fix.

**The defect (G03).** Every width rule keyed on the window
(`@media (max-width: …)`), and popover widths used `100vw`. A narrow Obsidian
split in a wide window kept the desktop layout.

**Change.**
- The Librarian root is now a named container
  (`container: librarian / inline-size`).
- All six width rules are `@container librarian (max-width: …)`, and the four
  `vw` sizes are `cqi`, relative to the root. The breakpoints are unchanged:
  900, 820, 1000, 540 and 520px. The only `@media` left is the dark-mode one.
- **The Search bar.** In a 420px root, its query shrank to 71px beside three
  selects and a button. The bar now wraps: the query has a 280px basis, at
  most 100%, and the filters move under it.

**Smoke step** "the layout follows the root's width, not the window's; drafts
survive". In a 1440×900 window it sizes the root and checks:
- **1100px:** full header.
- **760px:** compact, with no breadcrumb.
- **420px:** narrow, with no title.
- **320px:** nothing overflows sideways.
- **Search at 420px:** the query is at least 280px wide.
- **The draft:** typed before resizing, it is still there after the resizes
  and a switch to Search and back.

`test_width_rules_follow_the_librarian_root_not_the_window` checks both
stylesheets: the root container is declared, no `@media` rule keys on width,
and no `vw` unit is used.

**Remaining in MF-008.**
- Clamp the saved split to the root's room: pane at least 300px, main at least
  360px when both fit.
- The minimum overlay lifecycle: focus, mount-unique IDs and listener disposal.

**Verification:**
- both bundles type-check and build;
- `npm.cmd --prefix ui run smoke`: 48 steps passed;
- `tests/test_obsidian_adapter_contract.py`: 9 passed;
- full suite: 1,955 passed, 2 skipped, 5 deselected (exit 0,
  `suite-mf008a-py311.json`).

### MF-008 parts 2-3: clamped split and the minimum overlay lifecycle (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-008 | implemented | this commit, with `c193a6b` | `ui/src/main.ts`, `panels.ts`, `pane.ts`, `attach.ts`, `dom.ts`, `style.css`; two smoke steps; one contract test. |

**The split (part 2).** A saved split width was applied as saved, so a
1200px preference left the chat a sliver in an 1100px root. The CSS cap was
72%, which left 28% for the chat.
- The saved width is now a preference. What is applied is clamped to the
  room the root has now: pane at least 300px, chat at least 360px, after the
  resizer's own width.
- A ResizeObserver on the body re-clamps as the root resizes, and the
  preference is restored when there is room again.
- A drag saves the width it shows.

**The overlay lifecycle (part 3).** This is the minimum the session dialogs
in MF-009 and MF-010 need.
- **Disposal.** The document pane's `click` and `keydown` listeners were
  anonymous and outlived `dispose()`, so each Obsidian re-render added
  another pair. The attach panel's hidden file input stayed on `<body>`. Both
  are released now. `App.dispose()` also disconnects the split observer and
  each popover's observer, and frees the mount's ID slot.
- **Mount-unique IDs.** `claimInstance()` in `dom.ts` gives the first live
  mount the plain names and suffixes a second concurrent mount, and a
  disposed mount frees its slot. It now covers the popovers' IDs (with
  `aria-controls` on their triggers), the composer's ID and the mode
  radio-group name. The stylesheet targeted `#lib-msg`, `#lib-modes` and
  `#lib-models`; it now uses classes, which every mount carries.
- **Focus.** A popover focuses its first usable control once its content
  arrives, which is often after it opens, unless focus is already inside.
  Closing returns focus to the trigger, but only if focus was inside, so a
  click elsewhere keeps the focus it moved to.
- **Escape.** It closes this mount's open popovers or the pane menu and is
  consumed (`preventDefault`, `stopPropagation`). With nothing open it passes
  by, so the host keeps its keys.

**Checks.**
- Smoke step "a saved split is clamped to the root's room and the preference
  is kept". A 1200px saved split in 1100px and 1000px roots leaves the chat at
  least 360px and the pane at least 300px, and the stored preference is still
  1200px.
- Smoke step "overlays focus their content, and Escape closes, is consumed and
  restores focus". The Libraries popover takes focus inside once loaded.
  Escape closes it, is consumed and returns focus to its button. A second
  Escape is not consumed.
- `test_a_remount_leaves_no_listener_picker_or_id_behind` checks the dispose
  path and the named listeners in source. The page cannot observe a second
  mount, so that path is contract-tested, not exercised.

**Left for MF-025** (UI-05 ergonomics): roving tabindex and splitter keys,
touch long-press, and mount-unique IDs for the settings dialog's and views'
form fields, which still use fixed IDs.

**Verification:**
- both bundles type-check and build;
- `npm.cmd --prefix ui run smoke`: 50 steps passed;
- `tests/test_obsidian_adapter_contract.py`: 10 passed;
- full suite: 1956 passed, 2 skipped, 5 deselected in 628.68s (0:10:28) (exit 0, Python 3.11.3) (`reports/2026-11-05-evidence/suite-mf008bc-py311.json`).

### MF-009, legacy and stale audit histories (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-009 | implemented | this commit | `ui/src/chat.ts`, `ui/src/panels.ts`, `ui/src/main.ts`, `src/resource_librarian/session.py`; one smoke step; one real-fixture test. |

**The defects (G11, G12).**
- The legacy banner read `view.invalid ?? view.legacy`. The Core always sends
  `invalid`, as `""` when the history is sound, so a legacy history never
  showed its banner.
- An empty history returned before reaching the banner.
- The Sessions list could not tell a read-only history from a live one.
- Edits recorded in `session.audit.external_edits` were not shown.

**Change.**
- **The banner.** The inspector reads whichever of `invalid` and `legacy` is
  non-empty. A halted history shows its read-only banner whether or not it
  records requirements. An empty one adds "This history records no
  requirements."
- **No actions, a separate thread.** A halted history offers no review actions.
  The banner offers "Start a new thread", which opens a fresh conversation
  through the existing reset and leaves the history as it is.
- **Changed files.** "Files changed after earlier checks" lists each recorded
  edit's path, source, deletion and epoch. It says every edit advanced the
  epoch and staled every earlier check, "not only those that read the changed
  file". It does not pair paths with predicates.
- **The Sessions list.** Each row from `SessionStore.list()` now carries
  `audit_history` (`legacy` or `invalid`) when its audit history is halted.
  The popover labels such a row "read-only … audit history", so opening it
  reads as viewing, not resuming.

**Checks.**
- `test_a_legacy_history_is_named_read_only_in_listings_and_the_inspector` in
  `tests/test_closure_lifecycle.py` builds a real audited session and rewrites
  its log into the pre-cutover format. The projection then has `invalid == ""`
  beside a non-empty `legacy` and `actionable: false`. The listing row says
  `audit_history: legacy`, and other rows carry no such field.
- Smoke step "legacy audit histories are read-only and say so; changed files
  are listed without invented causes". It feeds the UI that same payload shape.
  - **Empty history:** the banner shows, with "no requirements".
  - **Non-empty history:** the requirement stays visible, with no review
    actions.
  - **Both:** the changed file is listed with the epoch caveat, and the new
    thread is offered.
  - **Sessions:** the popover labels the row.

**Observed once, not reproduced.** The earlier audited-inspector smoke step
timed out once waiting for `R1.p2` after "Request evidence". The rerun passed
all 51 steps. It is recorded here in case it recurs.

**Verification:**
- both bundles type-check and build;
- `npm.cmd --prefix ui run smoke`: 51 steps passed;
- full suite: 1957 passed, 2 skipped, 5 deselected in 625.94s (0:10:25) (exit 0, Python 3.11.3) (`reports/2026-11-05-evidence/suite-mf009-py311.json`).

### Intermittent acceptance interruptions on hosted CI (2026-11-05, open)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| (unassigned) | open, diagnostics only | this commit | `tests/test_core_source_batch.py`, `tests/test_core_catalog.py`, `tests/test_core_source_promotion.py`. |

**Observed.** Hosted run 41944402182 (head `a756166`) failed 2 tests on
Python 3.12; 3.11 and 3.13 passed:
- `test_core_source_batch.py::test_batch_uses_core_and_writer_and_keeps_both_generated_links`
  accepted 1 of 2 items, and the other was refused as interrupted ("inspect
  completed work, then explicitly finish or reconcile it");
- `test_core_catalog.py::test_catalogue_is_person_tier_and_model_cards_never_qualify_routes`
  wrote 1 of 2 notes.

This is the family of `test_unrelated_note_stays_editable_during_acceptance`:
an acceptance stops partway, after durable writes. It has now been seen on
hosted 3.12 and 3.13 and once in a local full 3.13 run. On local 3.12.13, six
repetitions of both files passed, with a probe that logs every interruption's
root cause.

**Why the cause is still unknown.** `PromotionInterruptedError` now names its
original cause (the MF-004 second pass), but pytest truncated the assertion
message just before that name.

**Change.** The acceptance assertions in the three files now print each item's
error text instead of the whole truncated result, so the next hosted failure
names its cause. No product code changed. The three files passed on 3.11
(91 passed); the full suite was not rerun for this test-message-only change.
The next step is to diagnose from that cause and give the fix its own packet.

### MF-010, durable stop reasons and safe revision (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-010 | implemented | this commit | `audit_events.py`, `audit_projection.py`, `session.py`, `tools/audited.py`, `rules.py`, `app.py`, `ui/src/chat.ts`, `ui/src/style.css`; three Core tests; one smoke step. |

**The defects (G13, G14).**
- A blocked requirement showed a badge but no reason, source or way to reopen
  it. The stall-park reason existed only in the reduction event, and no view
  projected it.
- The UI dropped a structured refusal's `details`, and had no contract
  skeleton.
- Admission ignored a Manager view that did not fit its budget.

**Change, in the Core.**
- **`audit_events.stop_reason()`.** It returns the reduction that set a
  blocked or failed requirement's current status: `by`, `reason`, `epoch` and
  `contract`. It is folded from the log, so it survives a restart. It is
  projected as `stop` in the `session_status` audit summary, the predicate
  inspector and the Manager projection (`audit_projection`).
- **The park reason (REMED-08).** `park_stalled` now works out independent work
  before writing the reason. The reason ends "R2 stay open for independent
  work", or, when the proposal named every open requirement, "no other
  requirement is open, so the whole session waits on the person".
- **Admission.** `admit_contract` refuses with the new rule
  `PROJECTION_DOES_NOT_FIT` while the Manager's latest view has
  `fits: False`. A view that fits, after the requirements are split or
  narrowed, admits again.
- **The skeleton.** `GET /api/session/skeleton` returns the attached thread's
  contract skeleton, or why there is none. It is a plain read: unlike
  `audit_projection`, it records no `manager_view` event and no model sees it.
  `session_status` does not grow.
- **`set_requirement` is unchanged.** No compare-and-swap argument was added.

**Change, in the UI.**
- **Stop reason.** A blocked or failed card shows "Stopped, by the Core: …"
  or "by you", with its epoch.
- **Revising.** "Revise the wording and reopen" sends `set_requirement` with
  the new text and everything else exactly as projected: the predicates in
  order, the closure, and each named verifier with its parameters.
- **Refusals.** A refusal shows its code and detail, with its structured
  fields (`details`, ids) behind a "Details" disclosure. This applies in the
  inspector and in the chat rail (`summarise`).
- **Skeleton.** "Contract skeleton" reads `/api/session/skeleton` only when
  opened.
- **Rebuilds.** The inspector rebuilds on every state update, so its open
  disclosures and the revision draft are kept per requirement across rebuilds.

**Checks.**
- `tests/test_admission_usability.py`:
  - `test_a_park_reason_and_its_source_survive_a_restart_in_every_view`:
    after a real stall park and a fresh load, `stop` is identical in the
    summary, the inspector and the Manager projection, and absent from the
    still-open R2;
  - `test_a_park_that_leaves_no_independent_work_says_so`;
  - `test_a_contract_is_admitted_only_from_a_manager_view_that_fits`.
- Smoke step "stop reasons, exact text-only revision, refusal details and the
  skeleton on demand", on the real audited thread:
  - A blocked R1 shows its stop reason.
  - The revise form reopened it on the real Core. The revision rose by one,
    and the closure, predicates, verifiers and parameters read back from
    `session_status` match the revision before.
  - A refusal's details open on demand.
  - The skeleton is not read until it is opened, then read once.

**Not in this packet.** The rest of G14: the inspector rebuilding its DOM and
opening every non-pass predicate. Only the new disclosures keep their state.
That ergonomic work is MF-025.

**Verification:**
- both bundles type-check and build;
- `npm.cmd --prefix ui run smoke`: 52 steps passed;
- full suite: 1960 passed, 2 skipped, 5 deselected in 614.44s (0:10:14) (exit 0, Python 3.11.3) (`reports/2026-11-05-evidence/suite-mf010-py311.json`).

### Hosted CI timing flakes; two liveness bounds widened (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| (CI reliability) | test bounds widened | this commit | `tests/test_app.py`, `tests/test_watcher_recovery.py`. |

**Hosted run 41951229222, head `fd9586c` (MF-010).** The first attempt failed
2 tests on 3.13, both timeouts; every other job passed:
- `test_app.py::test_the_persons_own_calls_and_settings`: `POST /api/library`
  exceeded the test client's 10-second `urlopen` timeout. Settings writes go
  through the Core's serialized writer and can wait behind other writes.
- `test_watcher_recovery.py::test_watcher_thread_survives_scan_oserror_and_processes_next_edit`:
  the watcher's first poll did not arrive within 3 seconds.

That run took 12 minutes 17 seconds, against about 10 minutes for the others.
Re-running the failed job (attempt 2) passed every job. So MF-010 is green on
hosted CI, and these two were runner timing, not defects. They differ from the
open acceptance-interruption family, which stops partway after durable
writes.

**Change.** Two liveness bounds, which no assertion depends on beyond
"eventually":
- the app tests' HTTP client timeout: 10s to 30s;
- the watcher test's waits: 3s to 15s.

Both remain bounded, so a real hang still fails. No product code changed. Both
files pass locally (52 and 70 passed with the other app tests). The full
suite was not rerun for this test-bound change.

### Interrupted acceptances: now on every lane; their cause is logged (2026-11-05, open)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| (unassigned) | open, diagnostics | this commit | `src/resource_librarian/promote.py`, `tests/test_core_source_promotion.py`, `tests/test_core_source_batch.py`. |

**Observed.** Hosted run 41954324262, head `166c3b3`, failed one test on 3.11,
and 3.12 and 3.13 passed:
`test_core_source_batch.py::test_original_session_is_kept_per_source_not_shared_across_batch`.
It accepted 1 of 2 items, and the other stopped as interrupted. This family
has now failed on 3.11, 3.12 and 3.13, in four different tests across three
hosted runs: 41912301225, 41944402182 and 41954324262. Its assertion was one I had not yet changed to print the cause,
so the cause was truncated again.

**Change.** When a `PromotionInterruptedError` wraps a real cause, it logs a
warning:
- the cause's type;
- how many writes had completed;
- the last eight frames it was raised through, as file, line and function.

It never logs the cause's message, which may carry a provider payload; that
is the same rule as the error text. A re-wrap logs nothing more. pytest shows
captured warnings with any failure, so the next hosted occurrence names the
cause, whatever test it is in. The Core's own log gains the same diagnosis.
`test_an_interruption_logs_where_it_broke_but_never_its_message` checks the
type, the frame and the count, the absence of the message, and that a re-wrap
is silent. The remaining batch assertion now prints its items' errors too.

**Verification:** the acceptance files passed (92). Full suite: 1961 passed, 2 skipped, 5 deselected in 606.75s (0:10:06) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-interrupt-log-py311.json`).

### MF-011, a complete-request bound (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-011 | implemented | this commit | `src/resource_librarian/loop.py`, `app.py`, `agent_runtime.py`; new `tests/test_request_fit.py`. |

**The defect (MEM-01/02).** Compaction bounded each old tool result, but
nothing bounded the whole request. The system prompt, the tool schemas, the
complete rendered history and the reply reserve together had no ceiling.
REMED-07 measured 27,470 and 28,529 bytes at 50 rounds. That was a missing
guarantee, not an observed overflow.

**Change.**
- **Measure, then fit.** Before every dispatch, `Loop._fit_context` measures
  the whole request with the budget check's own estimate: canonical JSON
  characters / 4, with a 20% margin for denser tokenizers, plus the reply
  reserve. Over the route's window, it drops whole middle rounds, oldest
  first. A round is a user message and everything up to the next one, so a
  tool call never loses its result.
- **What is never cut.** The first round (the original ask), the current turn
  with its library context, the system prompt and the tool schemas. When
  rounds are dropped, the system prompt says how many were omitted and that
  `session_status` keeps the full record.
- **Park.** If even the uncut parts do not fit, the turn stops with
  `context_budget` before sending anything, and says why and what to do.
- **The route's window.** It comes from the profile's
  `route_policy.context_tokens`, validated as a whole number of at least 1,024,
  or else the catalogued model's `context_length`. An unknown route gets
  131,072 tokens, the common window of current hosted models. A first try at
  32,768 parked a legitimate 28-step single turn in `test_loop.py`, so a
  smaller local model should declare its own window.
- **Counters.** `Turn.request` records the estimate, bound, bound source,
  reserve, method and rounds trimmed. It holds counts only, never prompt text,
  and reaches `turn_done`.

**Checks** (`tests/test_request_fit.py`):
- **50 and 200 rounds, both adapters.** Through the OpenAI-compatible and
  Anthropic real HTTP serializers, with the bound set so history must be
  trimmed. On the wire, `ceil(sent_bytes / 4)` plus the reserve is within the
  bound. The first history marker, the newest round and the current message
  are retained, and the counters carry no prompt text.
- **Tool pairs.** After trimming, every kept tool call has its result and
  every result its call. The omission notice is in the system prompt.
- **A request that cannot fit** stops with `context_budget` and nothing is
  sent.
- **Route windows.** A profile's `context_tokens` is validated, and the App
  prefers it to the catalogue's `context_length`. With neither, it is 0, so
  the default applies.

**Limits.**
- The estimate is a bound by construction, not a tokenizer count. The margin
  is a stated assumption about tokenizer density, not a measurement per model.
- One very long single turn cannot be trimmed, because a round is never split,
  so it parks. Splitting a turn's own tool exchanges is not done.

**Verification:** the packet's seven test files passed (70), and the new file
passed (8). Full suite: 1969 passed, 2 skipped, 5 deselected in 615.07s (0:10:15) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf011-py311.json`).

### A refused POST could reach the client as a reset (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| (HTTP defect found by hosted CI) | fixed | this commit | `src/resource_librarian/app.py`; `tests/test_app.py`. |

**Observed.** Hosted run 41960440242, head `5167969` (MF-011), failed one test
on 3.13; every other job passed:
`test_mcp.py::test_the_core_endpoint_needs_the_token_a_loopback_host_and_its_own_origin`.
The client got `ConnectionAbortedError` (WinError 10053) instead of the 403 for
a bad-origin request.

**Cause.** `do_POST` refused a bad host, origin or token with a 403 before
reading the request body. Closing a socket with unread request bytes makes
Windows reset the connection, so a client, or a browser, could see an abort
instead of the refusal. It is a real defect, not only a test flake.

**Fix.** `_refuse_unread` reads the body before answering a refused POST, up to
the existing 1 MB cap. A larger body is not read; the connection closes after
the answer instead.

**Check.** `test_a_refused_post_is_answered_after_its_body_is_read` sends a
refused POST with half its body, then checks the server has not answered
within 0.5 seconds, because it is still reading. It then sends the rest and
gets a clean 403. This is deterministic, unlike the reset itself:
- with the fix, it passes;
- against the previous `app.py`, it fails;
- the earlier large-body form of the test passed against both, so it was
  replaced.

**Verification:** full suite: 1970 passed, 2 skipped, 5 deselected in 656.95s (0:10:56) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-refuse-drain-py311.json`). MF-011's hosted
run is otherwise green.

### MF-012 durable references cross restart and worker boundaries (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-012 (MEM-03; MEM-12 foundation; MC-03/06/07/14) | implemented | this commit | `src/resource_librarian/result_handles.py`, `tools/results.py`, `evidence.py`; `tests/test_result_handles.py`, `tests/test_evidence.py`. |

**Before.** An oversized `get_note`, `read_source_file` or `search` result came
back as a `sha256:` handle held in the Loop's memory. A helper's handles ended
with the helper, and a restart lost them all, so a parent could not reopen the
evidence a helper cited.

**Durable references.** An oversized `get_note` or `read_source_file` result
now also carries a `ref:` reference, and the retrieval hint points at it.
- **What is kept:** a record in `.librarian/references/`: the tool, its
  arguments pinned to the exact note or file read, and the SHA-256 of the
  result without its per-caller envelope (session, outcome, revision token).
  No content is written to disk.
- **Resolving:** `read_result` re-runs that read through the registry, so the
  reader's current tier, profile, project access, helper allowlist and
  session gates all apply. It returns the bytes only when they hash to the
  recorded digest. The re-read is exempt from the turn's tool bundle only,
  like a macro's inner calls, and only for that one recorded read.
- **When it cannot:** a `REFERENCE_UNRESOLVED` refusal with one of seven
  statuses: changed, missing, expired, forbidden, withdrawn, unavailable
  (the host did not answer) and unknown (no such record in this library). A
  forbidden or unknown answer names no note, size or digest.
- **Lifetimes:** `sha256:` handles stay Loop-local. A handle from an ended
  Loop is now refused as `expired`, not as a bad argument. A reference lapses
  90 days after the read it cites was last made. Search results stay
  ephemeral, and their projection says so.
- **Helpers:** each `delegate` result lists the references its helper minted
  (up to 12: id, tool, size), and the helper brief asks it to cite them.

**Withdrawal (MEM-12 foundation).** `withdraw_reference` (curate tier, a
person's action) writes a tombstone. The reference then stops resolving for
every Loop, after a restart too, and nothing is read for it. A later
identical read does not revive it. The record stays for audit, and the note
or file is untouched: this is retrieval withdrawal, not deletion.

**No handle opens a file.** A reference's tool must be `get_note` or
`read_source_file`, and its record must hash to its own id; a malformed id is
refused before any path is formed. A forged record naming `read_file`, and a
record whose arguments were edited, both resolve as `unknown` without a read.

**Evidence ids (defect found here).** Three lookups globbed on a caller-given
id without checking it: `EvidenceStore.get`, `closure._evidence_readable` and
`closure_audit._evidence`. An id of `*` matched whichever record the glob
found first. (The two audit-target collectors filtered the id first; they now
use the same lookup.) Measured on the previous code: `get("*")`,
`closure_audit._evidence(vault, "*")` and `_evidence_readable(vault, "*", ...)`
all matched. So an audited contract's `read_evidence("*")` could pass the
scope check and then read a record outside its targets, and a quote or
integrity check could be judged against the wrong record. `EvidenceStore.locate`
now accepts only a 32-hex id and finds one file, with no pattern matching. Every
lookup goes through it. `read_evidence` also refuses a record that no longer
matches its id (`EVIDENCE_IS_NEVER_EDITED`, status changed) instead of serving
edited text.

**Tests.** 11 new MF-012 cases in `test_result_handles.py`:
- exact bytes after Loop exit and a fresh Core (one re-read, then paging);
- after a real `delegate` helper exits;
- changed and missing, never returning new bytes;
- expired, without a read;
- forbidden and cross-library unknown, with no metadata;
- the bundle exemption;
- withdrawal, which survives restart and is not revived;
- forged and tampered records;
- search staying ephemeral;
- a `read_source_file` reference resolved again, and unavailable when the
  host fails.

Plus 2 evidence cases in `test_evidence.py`, both failing on the previous
code. One updated case: an ended Loop's handle is `expired`.

**Not done here.** Withdrawing a note or source itself, and propagating that
to search, vectors and summaries, is MF-036. No UI surface offers withdrawal
yet. A changed source's cited version cannot be reopened, because no snapshot
is kept; it is reported as changed.

**Verification:** full suite: 1983 passed, 2 skipped, 5 deselected in 616.99s (0:10:16) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf012-py311.json`).

### MF-013 deep-read parts are fingerprinted (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-013 (NAT-01) | implemented | this commit | `src/resource_librarian/deep_read.py`, `lens_gold.py`; `staging.py`, `batch.py`, `dik.py`, `ui/src/views.ts`; `tests/test_deep_read.py`, `tests/test_lens_gold.py`. |

**Before.** A deep read kept its progress keyed only by part number, and
started over only when the number of parts changed. An edit that kept the
same number of parts kept every old reading, so the item's Claims and Limits
sections, its Data records and its coverage all described text that was no
longer there. Measured on the previous `deep_read.py`: after a same-count
edit, a second deep read read 0 parts (the new test expects 1) and the old
claim stayed in Claims.

**Reuse key.** Each part's reading now carries a key: its exact text, plus the
chunker (`CHUNKER`, `CHUNK_CHARS`), the representation it came from (cleaned
copy, attached file or evidence prose) and the recipe. The recipe is a digest
of the four first-step clerk tasks: their instructions, schemas and checks.
- **On every call** readings are carried onto the current parts by key. A
  reading moves with its own text, so a reorder reuses every part and an edit
  re-reads only the changed one.
- **When the chunker or the recipe changes**, nothing is reused.
- **The whole-text pass** is keyed by the ordered list of part keys, so it
  runs again after any edit or reorder.
- **Sections:** a Claims or Limits section a rebuild filled, but which now has
  nothing read behind it, is cleared rather than left showing old claims.
- **Reported:** the call says what changed (`text_changed`: reused, dropped,
  `identity_changed`).

**Count-only records are stale.** A record without part keys (format before
version 2) cannot show which text it read. Each place now treats it as stale:
- the next deep read drops it, says so (`stale`), clears the sections it filled
  and reads every part again;
- `coverage_of` reports `captured` with the reason;
- the staging row says "earlier progress stale";
- the item view says so instead of "N of M parts read".

**Other readers.** Data records (`batch._data`, `dik` rebuild) now take
`read_parts`: only readings whose key matches the current text at that part,
so a chapter is never credited with claims from changed text.

**Lens gold set.** Labels already went stale when their text changed. Each
label now also records the chunker it was made under. `status` reports
`chunker_changed`, and for a stale label whose exact text is now exactly one
other chunk (a reorder), `found_at` names that chunk for the owner to relabel.
The label is still never moved.

**Tests.**
- **`test_deep_read.py`:** 6 new cases:
  - a same-count edit re-reads only the changed part, and its old claim is gone;
  - a reorder moves each reading with its text and re-runs the whole-text pass;
  - a new chunker or recipe re-reads everything;
  - count-only progress is stale for coverage, Data and the next read;
  - stale sections are cleared while the clerk is unavailable;
  - `read_parts` drops a changed part.
- **`test_lens_gold.py`:** 2 cases (reorder reported, chunker change reported).
- **Other checks:** the UI was rebuilt and the smoke test passes.

**Not done here.** A part read with lenses off is not re-read when lenses are
turned on (unchanged behaviour). The lens-chain steps after the first are not
in the recipe, so a change to them does not re-read parts. Lenses staged from
a part whose text later changed stay staged for a person to decide.

**Verification:** full suite: 1991 passed, 2 skipped, 5 deselected in 632.94s (0:10:32) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf013-py311.json`).

### MF-014 document text survives a rename (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-014 (NAT-02) | implemented | this commit | `src/resource_librarian/index.py`, `document_identity.py`, `text.py`, `search.py`; `tests/test_document_identity.py`, `tests/test_embed.py`, `tests/test_core_index_service.py`. |

**Before.** When a Source note's path vanished, `refresh` deleted its document
text (the attachment's pages, `role = 'document'` chunks) at once and
committed. Identity reconciliation ran afterwards, so a rename kept the
document id but lost the text. Searching then synced documents, which read
the attachment again into new chunks. A rename made with `note_move` left the
old chunks behind as well: on the previous code the chunk list after a rename
and a search was `[65, 69]`, not `[65]`.

**Now.** A vanished note's text is not deleted with its note. With no live
note to join, search and vectors cannot see it. After the whole tree has
been seen, one transaction runs three steps:
1. record the vanished notes' identity keys;
2. reconcile identities;
3. settle each orphaned text in one of three ways:
   - **carried**, chunk ids and all, so FTS rows and vectors stay. It goes to
     the one candidate that holds no text of its own and whose attachment
     has the exact bytes the text was read from. The candidate is the note
     its identity moved to, or else a live note with its identity keys.
     The sync stamp follows, so the attachment is not read again.
   - **kept** (unsearchable, recoverable) while two or more notes qualify,
     never guessed between, or while the tree was still changing. A later
     refresh settles it: after a copy is deleted, the remaining note gets
     the original chunks.
   - **purged** when the note is gone or its attachment changed.

A failure at any point rolls back both identity and text. The next refresh
redoes the whole move.

**Supporting changes.**
- **Manifest:** a new `document_text` table records what each note's text
  was read from (attachment path and SHA). `sync_documents` writes it and
  checks for existing text by path, not name.
- **Text indexed before MF-014** gets its manifest from the sync stamp, and
  only while the attachment's size and mtime still match.
- **Re-created path:** a note back at an orphan's old path rejoins the text
  only if it attaches the same bytes.
- **`rebuild`** now leaves document text in place by path, ids and all. It
  used to re-attach it by note name, which handed it to whichever note had
  that name first.
- **`stats`** counts only searchable document text, plus
  `orphaned_document_chunks`. The `in_text` "nothing indexed" advisory
  counts only live text.

**Tests.**
- **`test_document_identity.py`:** 8 new cases:
  - a rename keeps ids, FTS rowids and search, and nothing is read again;
  - an edited attachment is not carried;
  - copies are kept unsearchable until exactly one remains;
  - an injected failure rolls the whole move back;
  - text waits while the tree is still changing;
  - legacy text is carried only while its stamp matches;
  - a rebuild leaves text in place despite a duplicate name;
  - the `note_move` tool keeps the same chunks.
- **`test_embed.py`:** vectors are kept (prune drops nothing, nothing
  re-embeds).
- **`test_core_index_service.py`:** a rename through the Core worker.

All 10 fail on the previous code.

**Verification:** full suite: 2001 passed, 2 skipped, 5 deselected in 664.30s (0:11:04) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf014-py311.json`). It ran in a clean clone
of `896369d` plus only this commit's seven files, as the record's
`tracked_changes` shows. The shared working tree held another session's
uncommitted Settings work at the time, and a run there failed one
width-rule test because of it (`ui/src/style.css:410`, `100vw`).

### MF-015 Docker disk quotas: measured, needs an owner decision (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-015 (NAT-04; DT-06 quota slice; G18) | blocked: owner decision | — | Measured on this machine's backend; no code changed. |

**The defect is real.** Both write paths are capped only after the run:
- the sandbox landing pad is a bind-mounted host folder, and its 50 MB /
  200-file cap is checked after the run (`sandbox.py`, `_check_landing`);
- the Workbench output volume lives on the Docker VM's disk, which on Docker
  Desktop is a growable file on the Windows drive, and is bounded only when
  it is exported (`workbench.py`, `_archive_outputs`).

Until then a run can write without limit.

**Measured backend.** Docker 29.8.1, Docker Desktop on the WSL2 kernel
6.18.54.1, with the containerd overlayfs snapshotter.
- **Size cap ignored.** `docker run --storage-opt size=20m ...` is
  accepted, `df` inside shows the full 1007 GB, and a 60 MiB write
  succeeded.
- **No other route.** The local images contain no filesystem tools, and a
  fixed-size loop filesystem per run would need a privileged helper
  container.

So this backend offers no disk-backed byte or inode cap. The packet also rules
out RAM-backed artifact tmpfs and a supervisor daemon.

**Decision needed (the packet's own fallback).** Either:
1. **disable** the writable landing pad and Workbench outputs on a backend
   that fails a live quota probe (runs keep stdout and a scratch `/tmp`); or
2. **mark it unsupported** in the capability matrix, with the limitation in
   the release notes.

MF-016 depends on MF-015 and waits with it.

### MF-017 workflow runs are pinned to their definitions (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-017 | implemented | this commit | `src/resource_librarian/workflows.py`; `tests/test_workflows.py`. |

**Before.** A run recorded only its own digest. Each child workflow (a
pipeline's workflow steps and its route targets) was looked up by its current
name when it ran, so a child edited mid-run or before a resume silently
substituted new steps. An agent's run also never checked that a child was
accepted.

**Now.**
- **At start** `closure` collects every definition the run can reach,
  recursively; an unknown name or a definition that reaches itself is
  refused. Each must be accepted (for an agent's run), or the run does not
  start and the refusal names the unaccepted ones.
- **The start event** records each definition's kind, origin, digest and
  exact text.
- **While running,** the runner executes only those pinned texts (`Pinned`),
  never a current-name lookup.
- **On resume:**
  - the pinned texts are restored, and each is checked against its digest;
  - the resume is refused if any has since changed or gone;
  - the pinned set is validated again, so an action unregistered since the
    start is refused.
  - A run logged before MF-017 that has children cannot be resumed
    faithfully, so it is refused with that reason.
- **Clearer errors:** a child's validation error now includes the child's own
  errors, not just "is itself invalid".

**Tests.** 6 new cases:
- a child edited mid-run still runs as it started;
- a resume refuses drift, and runs the pinned child once restored;
- an unaccepted child stops an agent's run before it starts;
- an unpinned (legacy) or tampered run log is not resumed;
- an unregistered action refuses a resume;
- `closure` refuses a cycle and an unknown name.

All 6 fail on the previous `workflows.py`.

**Verification:** full suite: 2007 passed, 2 skipped, 5 deselected in 630.22s (0:10:30) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf017-py311.json`, a clean clone of
`1bbbf6c` plus this commit's two files).

### MF-018 workflow and macro steps are never repeated blindly (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-018 (NAT-07) | implemented | this commit | `src/resource_librarian/workflows.py`, `agent_runtime.py`; `docs/macro-runtime.md`; `tests/test_workflows.py`, `tests/test_macro_permissions.py`. |

**Before.**
- **Workflows:** an action ran before its `done` record was written. If the
  app stopped in between, the effect was applied but unrecorded, and a resume
  ran it again.
- **Macros:** they kept no log. Running a paused write-capable macro again
  reran its completed writes, as the runtime note said.

**Workflows now.** Each action logs a durable `dispatch` record (fsynced)
before it runs, then `done` after. On resume:
- a done step is reused;
- a step dispatched with no result is run again if it is a read or declared
  idempotent;
- otherwise the run pauses as `outcome_unknown`, naming the step and the
  options. A person decides with `run_resume(choices={key: "retry" |
  "applied"})`: `applied` records it as done without sending it, and
  `retry` sends it again. Any other value is refused.

**Macros now.** An approved write-capable run keeps a step journal keyed by
its approval checkpoint, which is never reused once resolved.
- Running it again with that checkpoint reuses done steps and retries stopped
  ones (refusals and questions).
- A completed run repeats nothing.
- A step dispatched with no outcome returns `outcome_unknown` until a person
  passes `unknown_step` `retry` or `applied`. An agent passing it is refused.
  It is left out of the approved scope, so the approval still matches.
- Registry, broker, phase and approval checks are unchanged: every sent step
  goes through `Registry.call`.

**Scope.** This makes changing steps at most once unless a person says
otherwise, not exactly once (that would need idempotent tools).
`docs/macro-runtime.md` says so.

**Tests.** 5 new cases, in `test_workflows.py` and `test_macro_permissions.py`:
- **workflows:** an interrupted write waits for a person and `applied` does
  not resend it; `retry` sends it again and a bad choice is refused; an
  interrupted read is simply run again;
- **macros:** an approved run reuses its completed steps, and a completed run
  repeats nothing; an interrupted macro write waits for a person, and an
  agent cannot answer for one.

4 fail on the previous code. The read case passes on both, as it should.

**Verification:** full suite: 2012 passed, 2 skipped, 5 deselected in 619.21s (0:10:19) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf018-py311.json`, a clean clone of
`306bc4e` plus this commit's files).

### MF-019 the speech spend cap holds across callers and Cores (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-019 (NAT-11; MC-10 service portion) | implemented (TTS); STT has no prices to cap | this commit | `src/resource_librarian/tts.py`, `coordination.py`; `tests/test_tts.py`. |

**Before.** `speak()` read the total spend, checked the $2 cap, sent the
request, then recorded the cost. The ledger is the person's own, shared by
every library. So two callers, or two vault Cores, could both pass the check
and both spend.

**Now.**
- **Cross-process lock:** `coordination.exclusive_file_lock` is a new lock:
  a process-local queue, then an OS lock on one byte, released by the OS if
  a holder crashes.
- **Reserve before send:** under that lock, a chunk reserves its estimate
  before it is sent. Nothing is admitted that would pass the cap counting
  other open reservations, so the refusal still comes before anything is
  sent.
- **Settle once:** the reservation then settles exactly once (a second
  close changes nothing), in one of three ways:
  - **charged** at the reported cost, as soon as a result comes back;
  - **released** only when the request certainly cost nothing: refused
    before it was sent, an HTTP 4xx, the model busy after its retries,
    connection refused or the name unresolved. `TtsNotSent` is a
    `TtsError` with the same messages, so the existing error handling is
    unchanged.
  - **kept as a liability** (`outcome: unknown`) when the outcome is
    unknown: a timeout, a reset, a 5xx, or a result that arrived after the
    route changed.
- **Retries:** asking again after an unknown outcome is a new reservation,
  so the retry is charged too.
- **Replay:** one chunk asked for twice at once is sent once; the second
  caller waits, then plays the cache.
- **Compatibility:** ledger lines from before MF-019 still count as charges.

**Not done here.** The service register has no STT prices, so speech to text
has no dollar cap to reserve against. Adding one is a product decision.
"Repairs" in the packet have no TTS counterpart.

**Tests.** 5 new cases in `test_tts.py`:
- two concurrent callers, where exactly one fits, cannot both spend;
- a second process's open reservation counts, and its lock makes this
  process wait;
- an unknown outcome keeps its charge, a 4xx releases it, and asking again
  is charged again;
- a late result after a route change is still owed;
- a reservation settles once, and a replayed chunk is sent once.

All 5 fail on the previous code. The test pinning the ledger's line format
now expects a reserve line and a settle line.

**Verification:** full suite: 2017 passed, 2 skipped, 5 deselected in 631.54s (0:10:31) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf019-py311.json`, a clean clone of
`d190969` plus this commit's files).

### MF-020 V1 import and batch reuse are bound to one input (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-020 (NAT-13) | implemented | this commit | `src/resource_librarian/v1_export.py`, `batch.py`; `tests/test_v1_export.py`, `tests/test_core_batch.py`. |

**V1 import, before.** Staging a V1 note read it twice: once as the evidence
text, then again to parse the fields. An edit in between staged fields that
the kept evidence does not say. Measured on the previous `v1_export.py`: the
staged `github_stars` was 99 while the evidence said 42.

**V1 import, now.** One snapshot read. Its bytes are decoded once and then
both kept as evidence and parsed for the fields.

**Batch, before.** A stage was skipped if this run had already completed it,
or if an earlier run had marked it complete, with no check that the item's
input was unchanged. So an older completion satisfied a changed source.

**Batch, now.** Each completion records a key covering:
- the item's source (evidence ids, URL, kind, name, and the attached and
  cleaned files' bytes);
- the stage and every stage before it, each with its recipe (the read
  stage's is `deep_read.recipe()`);
- for model-backed stages, the clerk and OCR route.

**Reuse needs an identical key.** That applies within a resumed run and from
an earlier run's `processing.keys`. A completion recorded before MF-020 has
no key, so it is not reused.

**A change mid-stage.** If the source changes while a stage runs, its result
is recorded `stale`, not complete. The item ends `partial`, and the reason is
listed under what was not examined. The parse stage's own attachment and
cleaned copy are excluded from that check.

**Tests.**
- **`test_core_batch.py`:** 4 new cases:
  - an earlier completion is reused for the same bytes and not after an edit;
  - a resumed run redoes a stage whose input changed;
  - a change during a stage is not counted as done;
  - a completion with no key is not reused.
- **`test_v1_export.py`:** 1 new case: the staged fields and their evidence
  come from one read.

All 5 fail on the previous code. Writing them caught a bug in this change:
the "before" identity must be taken before the stage runs, not at comparison
time.

**Verification:** full suite: 2022 passed, 2 skipped, 5 deselected in 629.57s (0:10:29) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf020-py311.json`, a clean clone of
`d40ea08` plus this commit's files).

### A liveness bound a loaded runner missed (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| (test tolerance) | fixed | this commit | `tests/test_person_waits.py`. |

Hosted run 42030044973 (head `d40ea08`, MF-019) failed one job, core 3.11,
on one test: `test_a_question_asked_in_a_coordinated_core_gets_its_answer`. It
asserted an answer arrives within 3 s, and took 3.36 s. The rerun passed every
job; locally the test takes 0.64 s. The bound exists to catch a held writer,
which would stall the answer for the 20 s broker timeout (the question itself
waits 600 s), so it is now 10 s. No product code changed.

**Verification:** full suite: 2022 passed, 2 skipped, 5 deselected in 621.93s (0:10:21) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-wait-bound-py311.json`, a clean clone of
`5713330` plus this file).

### MF-015 uncapped run output is its own permission (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-015 (NAT-04; DT-06 quota slice; G18) | implemented as the owner decided: a permission gate, not a verified disk cap | this commit | `src/resource_librarian/broker.py`, `sandbox.py`, `workbench.py`, `tools/sandbox.py`, `tools/workbench.py`; `tests/test_sandbox.py`, `tests/test_accept_workbench.py`. |

**The decision (owner, 2026-11-05).** The measured state was recorded earlier
today: this Docker Desktop backend ignores `--storage-opt size`, and nothing
caps the bind-mounted landing pad or the Workbench output volume while a run
writes. The owner chose neither plain disabling nor shipping unmarked. A
run's writable output is an action like writing a file, gated through
permissions, and not an automatic consequence of having allowed the agent's
run.

**Now.**
- **Its own permission:** `sandbox_output` is in `broker.ALWAYS_ASK`.
  - It is asked in every mode, Auto included, and Plan mode refuses it.
  - No session grant covers it, and allowing the run itself does not
    either. Only setting `sandbox_output` itself to Allow
    (`/api/tool-setting`) skips the question.
- **What the person sees:** the request says where the run would write, that
  nothing caps it while it runs, and what is checked afterwards.
- **Sandbox runs** (`sandbox_run`, and a person's `sandbox_run_file`) ask
  once Docker is confirmed available:
  - **allowed:** the landing pad is mounted, as before;
  - **refused or unanswered:** the run still goes ahead with nothing
    writable mounted, working in its small `/tmp`. It keeps what it prints,
    keeps no file, and says so in `notes` and in `output.kept`.
- **Workbench Docker engagements** ask the same before execution. Without it
  the output volume is not mounted and nothing is exported.
- **Unchanged:** claim runs mount nothing writable, so they are not gated.

**Not done.** No backend here enforces a disk-backed cap, so the packet's
"verified byte/inode enforcement" is not met. The gate makes running uncapped
a person's explicit choice instead. The Settings permissions list does not
show `sandbox_output` yet; that UI belongs to the parallel Settings work.
MF-016 (stop producers before a quarantined export) is next in this lane.

**Tests.** 4 new cases:
- keeping a run's files is asked separately, even in Auto;
- a refusal still runs the code but keeps no file and mounts nothing
  writable;
- allowing the run for the session does not allow its output, and Plan mode
  never reaches the question;
- a Workbench run without the permission mounts and exports nothing.

All 4 fail on the previous code. The existing Auto-mode sandbox test now sets
`sandbox_output` to Allow, as a person can.

**Verification:** full suite: 2026 passed, 2 skipped, 5 deselected in 672.48s (0:11:12) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf015-py311.json`, a clean clone of
`bce35ef` plus this commit's files).

### Review pass: Codex UI brief, literature check, memory scope, state assessment (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| (owner request) | delivered | this commit | `reports/2026-11-05-codex-ui-wave/PROMPT.md`; `reports/2026-11-05-review-pass/`. Documents only; no code changed. |

- **Codex brief:** the next UI wave, in order, from the 2026-11-04 UI/UX review
  transcript and its packets.
  - It starts with reconciling `bce35ef`.
  - It then covers MF-025, MF-031, MF-033, MF-034a/b/c, MF-026, the screenshot
    polish, and the backend results now needing UI.
  - It ends with the in-repo share of MF-035.
  - It includes the shared-checkout rules.
- **Literature check:** the 2026-11-03 memory review's 126 cited claims against 67
  sources (54 fetched, 13 local).
  - Results: 98 supported, 19 partly, 4 unsupported and 5 not judgeable; 239 of 241
    quotes found by script; 8 of 8 sampled verdicts confirmed by hand; $0.513 of
    DeepInfra reading.
  - All 20 cited arXiv papers exist and match their names.
  - The overreaches sit in the "formal solutions" and "tool decisions" layer, where
    the review's own design rules are cited to sources that do not state them.
- **Memory improvements:** W1 to W6, ranked. W1 (an itemized working state through
  compaction and restart) closes MC-02, which is not met today.
- **State assessment:**
  - 9 of the 24 release-critical rows are done.
  - Wave 1B is complete except MF-016.
  - MF-043a-f is the unstarted backend work on the release path.
- **Incident:** a malformed shell line printed a fragment of the DeepInfra key into a
  local task output. It was overwritten, the key-loading method was replaced, and the
  owner was asked to rotate the key.

### MF-016 stop producers before a bounded quarantine export (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-016 (NAT-05; DT-06 teardown slice; G18) | implemented | this commit | `src/resource_librarian/containers.py` (new), `sandbox.py`, `claim_run.py`, `workbench.py`, `loop.py`; real-Docker qualification `reports/2026-11-05-evidence/mf016-docker-qualification.json` (its script is beside it). |

**One lifecycle for every container.** `containers.Producer` now runs:
- sandbox runs;
- claim runs;
- all three Workbench containers: provision, stage and execute.

Its states are N-05's: reserved, created, running, stop_requested,
stopped_verified, export_quarantine, then validated or rejected, then disposed.
A run whose container cannot be shown stopped ends cleanup_unknown instead.
- **No `--rm` anywhere.** A container is created, then started attached, with
  `--log-driver none`. Docker's default log file has no size cap, so the
  attached stream here is the only copy.
- **One idempotent stop.** Four things request it:
  - the deadline;
  - the turn's cancel, which `Loop.send` now puts in the tools' context;
  - output past 8 MiB on a stream;
  - streamed `docker stats` disk writes past the run's I/O limit.

  A limit stop has no grace (`docker stop -t 0`). A deadline or cancel gets 2 s.
- **Shown stopped before anything leaves it.** The container is inspected.
  - If it is still running: stop, inspect, then kill and `docker wait`, then
    inspect again.
  - If it cannot be shown stopped, it is cleanup_unknown: nothing is exported,
    a forced removal is tried, and the run is never `completed` or a claim
    verdict.
- **Checked export.** `docker cp <container>:<path> -` streams from the stopped
  producer into `.librarian/quarantine/<kind>/<run>`.
  - Each member is checked before it is written. Refused:
    - absolute, drive or escaping paths, or anything outside the folder;
    - `:` and the other characters Windows reserves;
    - a trailing dot or space, or a device name;
    - symbolic and hard links, devices, pipes and sparse files;
    - duplicate or case-colliding names, or a file used as a folder;
    - more than 16 levels, a 255-byte name or a 400-character path.
  - Folders count as entries. The byte and entry budget is checked before each
    write, each file is hashed while it streams, and a short stream is refused.
  - All or nothing: an export is promoted only after the container's
    `docker rm -v` succeeds.
  - A refused export stays in quarantine, the newest 20 per kind, and the run
    record names it.
- **Sandbox.** `/landing` is a per-run anonymous volume, not a bind-mounted
  host folder. Image `librarian-sandbox:2` gives the runner a `/landing` of its
  own, and the volume goes with the container. MF-015's `sandbox_output` gate
  is unchanged.
- **Claim runs.** Output capture is now bounded; it was an unbounded
  `subprocess.run`. Cleanup_unknown, a stop or an output limit all give "could
  not run", whatever the runner printed. The evidence record carries
  `execution`.
- **Workbench.**
  - The export comes from the stopped execution container; the separate
    export helper is gone.
  - The archive is checked before any container exists.
  - An engagement is `completed` only when all of these hold: exit 0, shown
    stopped and removed, and its output, if kept, passed whole. Otherwise it is
    paused.

**What a person sees change.**
- A run's output is kept whole or not at all. Before, over-limit files were
  deleted and the rest kept, symbolic links were deleted, and Workbench copied
  hard links.
- Records gain these fields:
  - `execution`: states, a timeline, the stop reason, capture counts and
    teardown;
  - `stopped`, `completed`, `output.allowed`, `output.export` and
    `output.quarantine`.

The UI reads `files`, `landing`, `output.kept`, `timed_out` and `notes`, which
are unchanged. Showing `stopped` and `completed` is front-end work.

**Measured on real Docker.** Docker 29.8.1 on WSL2, overlayfs, Python 3.11.3,
through `sandbox.run`:

| Case | Stop | Stop requested → shown stopped | Whole run | Result |
| --- | --- | --- | --- | --- |
| benign, 3 files in 2 folders | — | — | 1.6 s | exported; all 3 hashes match the bytes written |
| print flood | output limit | 0.52 → 0.89 s | 1.7 s | 9,437,184 B received (limit + tolerance), 65,536 B kept |
| sleeps past its deadline (5 s + 5 s start allowance) | deadline | 10.25 → 12.72 s | 13.5 s | — |
| ignores SIGTERM | deadline | 10.25 → 12.72 s | 13.5 s | killed after the 2 s grace |
| disk flood with fsync | I/O limit (100 MiB) | 1.83 → 2.28 s | 6.9 s | 278 MB at the last reading: at least 173 MB over |
| disk flood into the page cache | I/O limit | 2.03 → 2.39 s | 24.0 s | 1.25 GB counted as write-back went on; removal took 21 s |
| symbolic link on the pad | — | — | 1.6 s | the whole export refused, held in quarantine |

No containers and no dangling volumes were left.

**Found while qualifying, and fixed:**
1. Stopping intake without ending the attached client held `docker stop` to its
   own 32 s timeout (34 s run). The client is now ended at the cut.
2. `docker stats --no-stream` takes about 2 s a call, giving only 2 readings in
   30 s. The monitor now reads streamed `docker stats`, about one reading a
   second.
3. A 2 s grace let a disk flood keep writing. Limit stops now kill at once.
4. Removing a volume holding several GB took 34 s against a 60 s timeout.
   Removal now has 300 s, and the container is inspected again before a
   removal is called failed.

**Limits, stated.**
- **Output:** the bound is enforced. This machine receives at most limit +
  1 MiB + one 64 KiB read per stream (measured exactly at the bound).
- **Disk writes are sampled, not contained.** The measured overshoot was
  0.17–1.15 GB here, and no tolerance is promised. MF-015's owner decision
  stands.
- **Qualification coverage:** only the sandbox path ran on real Docker. Claim
  runs and Workbench share `Producer`, but their lifecycles were checked with
  the scripted Docker (`tests/docker_fake.py`) only.
- **Crash leftovers:** a container left by a crashed app process is labelled
  `librarian.producer=<kind>`, and the `reserved` line in
  `.librarian/sandbox/runs.jsonl` names it. Nothing removes it automatically.

**Tests.** 107 in the five files; `tests/test_containers.py` is new (30 cases).
- **Supervisor:**
  - the flood bound and its single stop;
  - the deadline, cancel and I/O stops;
  - a client that will not leave, and a cut that ends it;
  - streamed readings and stats parsing.
- **Producer:**
  - one stop however often it is asked;
  - a name in use removes nothing;
  - a container that never started has no exit code.
- **check_tar:** implicit folders, eight unsafe-member cases, the byte budget
  before a write, nothing written after a refusal, and quarantine retention.
- **The turn's cancel:** present in the tools' context only during the turn.
- **Sandbox, claim run and Workbench**, on a scripted Docker that answers every
  lifecycle verb:
  - the verb order;
  - deadline, stubborn and unkillable containers, and failed inspection and
    removal;
  - unsafe members;
  - cancel, and no verdict or success after cleanup_unknown.

Run against the previous code in a clean clone, all 46 changed or new cases in
the four caller files fail. `test_containers.py` cannot be imported there.

**Verification:** full suite: 2082 passed, 2 skipped, 5 deselected in 667.83s (0:11:07) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-mf016-py311.json`, a clean clone of `64a267d` plus this commit's files).

### Codex UI asks: ticked staging triage and macro recovery handles (2026-11-05)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| Codex ask 1 (MF-034b bulk triage) | implemented | this commit | `tools/staging.py`, `ui/src/views.ts`, `ui/src/style.css`; `tests/test_staging_triage.py`; `ui/smoke.mjs` step "several sources decided by ticking". |
| Codex ask 2 (macro recovery after a reconnect) | implemented | this commit | `agent_runtime.py`, `tools/macros.py`, `ui/src/chat.ts`; `tests/test_macro_permissions.py`; `tests/ui_demo_core.py` scenario; `ui/smoke.mjs` step "answered by its recovery handle". |

The owner asked for both, front end included (2026-11-05). Bulk approval is a
multi-select: no "approve all", and no opening each item in turn.

**Ask 1: approve or defer several sources, each as the person saw it.**
- **Core: approve and defer now have a write intent.** Before, they had none and
  ignored any `staged_revision`. Now the item's own record is checked inside
  the write boundary:
  - against the revision the person brings, from `staging_show` or a list row;
  - otherwise against its state when dispatched.

  A record that changed since is refused (`DOCUMENT_ACTIVE`, with the usual
  write-conflict checkpoint) and left untouched. A revision sent with several
  items is refused (`REVISION_REQUIRED`): each item is decided with its own.
- **Core: each row of `staging_list` carries `staged_revision`,** issued from
  the same bytes the row shows.
- **UI:** a checkbox beside each source wherever approve or defer applies, and
  a bar over the list:
  - "N ticked", "Approve N ticked", a reason box with "Defer N ticked", and
    "Clear";
  - each button appears only where that decision applies;
  - nothing is enabled until something is ticked.

  Each ticked source is sent on its own with its row's revision, and the result
  is shown per source: decided, changed since listed (named and left alone), or
  refused with its reason. Every sent item is unticked afterwards, so a changed
  one is looked at again before it is decided. A deferral without a reason is
  not sent.

**Ask 2: answer a paused macro step after a reconnect.**
- **Run log:** an approved write-capable run now records its bound inputs in its
  `started` event. Returning `outcome_unknown` writes a marker, so the log
  shows a run waiting on a person apart from a step still being sent.
- **Paused result:** it carries `recovery: {checkpoint_id, step, tool, macro,
  options}`.
- **`macro_status`** (read tool) gives where a run stands, from its log:
  - `completed`;
  - `paused`;
  - `outcome_unknown`, with its step and options;
  - `running_or_interrupted`;
  - `not_started`.
- **`macro_resolve`** (person-only tool) applies `retry` or `applied`:
  - It re-enters the run with the inputs the log recorded, never inputs a
    client sends.
  - It answers `changed`, and does nothing, when the run is no longer waiting
    on that step.
  - A run logged before this change has no recorded inputs, so it is
    `not_recoverable` and keeps the old `macro_run` path.
- **The chat card** for a paused macro step has "Record step as already applied"
  and "Send this step again".
  - Each re-checks `macro_status` before it acts.
  - Both lock once the run has been answered.
  - The workflow run card next to it had buttons with no class: unreadable,
    light text on the browser's grey. Both cards now use the ghost style.

**Checked in the built-in browser** against the demo Core (`tests/ui_demo_core.py`):
- **Triage:**
  - Two sources were ticked, and one was changed from "another tab" through the
    page's own API.
  - "Approve 2 ticked" approved one and named the other as changed, leaving it
    staged.
  - Defer refused without a reason and deferred with one.
  - The Deferred filter shows Approve only.
  - At phone width the bar wraps without overflow.
- **Macro card:**
  - "run the macro" showed the card. Asking again returned the same card
    without resending the step.
  - "Record step as already applied" completed the run. The first note was
    recorded as applied, not written; the second was written once.
- **Fixed during the check:** the approve button had no class and was
  unreadable, and the macro buttons needed the ghost style.

**Demo and smoke.**
- The demo Core seeds an approved two-note macro whose first step was sent and
  never recorded. A message containing "macro" makes its scripted model run it.
- It also takes an optional `LIBRARIAN_DEMO_SECONDS` and exits after that long:
  on Windows, stopping the shell does not stop the venv's interpreter child.
- `ui/smoke.mjs` gains both flows as steps. Triage uses fixture routes, as the
  partial-source step does; the macro step goes through the real Core.

**Tests.**
- `tests/test_staging_triage.py`, 5 cases:
  - rows carry their revision;
  - a changed item is refused and untouched while the others are decided;
  - defer is checked the same way;
  - a revision belongs to one item;
  - a decision without a revision still works.
- `tests/test_macro_permissions.py`, 5 new cases:
  - the handle;
  - resolving by handle with the logged inputs;
  - a stale handle changes nothing;
  - only a person resolves;
  - a step still being sent is never offered.
- The reviewed list of orchestrating tools gains `macro_resolve`, which only
  re-enters `run_macro`.

**Verification:** full suite: 2092 passed, 2 skipped, 5 deselected in 698.08s (0:11:38) (exit 0, Python 3.11.3)
(`reports/2026-11-05-evidence/suite-triage-py311.json`, a clean clone of `7a7bcb6` plus this commit's files). Against the previous code, 10 of the 11 new or changed cases fail; the one that
passes is the no-revision regression check. UI smoke (`ui/run-smoke.mjs`): all steps passed,
both new steps included.

### MF-043a-f build and release hardening (2026-11-06)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-043a CI and toolchain | implemented | this commit | `.github/workflows/ci.yml`, `release.yml`; `tests/test_ci_workflows.py`. Hosted CI on this commit is the run-time check. |
| MF-043b Dependency locking | implemented | this commit | `requirements-dev.txt`, `requirements-build.txt` (from `requirements-build.in`), `scripts/build-release.ps1 -NoBuildIsolation`. Installed hash-checked on Python 3.11, 3.12 and 3.13 here. |
| MF-043c Workflow security | implemented | this commit | Both workflows; `tests/test_ci_workflows.py`. |
| MF-043d Evidence retention | implemented | this commit | `ci.yml` core job: JUnit XML and `pip freeze`, uploaded `if: always()` for 90 days. |
| MF-043e Provenance and SBOM | implemented, not yet run | this commit | `scripts/make_sbom.py`, `tests/test_sbom.py`; `release.yml` attests and verifies. The release workflow has not run: dispatching it publishes attestations (see below). |
| MF-043f Operating governance | **blocked: owner decision** | — | `reports/2026-11-06-mf043/GOVERNANCE-DECISIONS.md`: licence, ownership, support and security reporting. Measured: the repository is public with no licence. |

**MF-043a: exact runner and toolchain.**
- **Runner and Python.** `windows-2025` and Python 3.11.9, 3.12.10 and 3.13.17 are
  what `windows-latest` and the floating versions resolved to on 2026-11-05
  (hosted logs, run 42101953713). Pinning them changes nothing today and stops
  silent drift.
- **Node.** The adapters job pins Node 22.23.4; it used the runner's default before.
- **Timeouts and concurrency.** Every job has a timeout, and CI runs are grouped
  per ref.

**MF-043b: hash-locked installs.**
- **The locks.** `requirements-dev.txt` holds 51 packages, every one pinned with
  SHA-256 hashes. It covers:
  - the runtime dependencies;
  - the `dev` extra;
  - the build tools (`build`, `setuptools`, `wheel`).

  `requirements-build.txt` holds the build tools alone, constrained to the same
  versions.
- **Installs.** CI installs only from these, with `--require-hashes`, then the
  project with `--no-deps --no-build-isolation`.
- **Builds.** Wheels build with `--no-isolation`, so setuptools comes from the
  lock and not from an isolated environment's fresh download. `build-release.ps1`
  takes this as an opt-in `-NoBuildIsolation`, so local use is unchanged.
- **Measured here.** In a clean venv each for 3.11.3, 3.12.13 and 3.13.14:
  - the locked install works, and `pip check` finds no broken requirements;
  - a 39-test sample passes;
  - the wheel builds with isolation off from the build lock.
- **Limit.** The lock was resolved on Windows and Python 3.11, so it carries no
  environment markers. A few pure-Python backports install on 3.12 and 3.13
  without being needed; harmless, as measured.

**MF-043c: workflow security.**
- **Token.** It only reads (`contents: read`). Only the two release jobs that attest
  may also mint an OIDC token and write attestations.
- **Actions.** Every action is pinned to a commit, with its major release in a
  comment. Each moved to its first Node 24 major, because the hosted logs warned
  that `checkout@v4` and `setup-python@v5` target the deprecated Node 20:
  - checkout v5;
  - setup-python v6;
  - upload-artifact v6;
  - setup-node v5;
  - attest-build-provenance v3.
- **Checkout** keeps no credentials (`persist-credentials: false`).
- **No `${{ }}` in any script.** Dispatch inputs, the matrix version and the signing
  thumbprint reach scripts as environment variables. The stable job checks each
  dispatch path before the build uses it:
  - letters, digits and `. _ - /` only;
  - no `..`;
  - it stays inside the repository;
  - it exists.

**MF-043d: evidence.** The core job writes `junit-py<version>.xml` and
`pip-freeze-py<version>.txt` into `test-evidence/`. It uploads them as
`test-evidence-core-<version>` whatever the outcome, kept 90 days.

**MF-043e: SBOM and provenance.**
- **`scripts/make_sbom.py`** writes CycloneDX 1.5 and keeps what ships apart from
  what built it:
  - **required:** the wheel's runtime requirements. With a release hash lock,
    every pinned package appears with its hashes. Without one (a candidate), each
    appears by name and specifier, marked unresolved.
  - **excluded:** the hash-locked build tools, and the npm packages the bundles
    were built with, with their lockfile integrity.
- **Measured** on this tree's wheel: 2 required, 6 build tools and 42 npm
  packages.
- **The release workflow** writes `release-out/sbom.cdx.json`, attests build
  provenance for the artifacts listed below, then runs `gh attestation verify` on
  each before the upload:
  - the wheel;
  - the Obsidian and Cowork zips;
  - the host and installer scripts;
  - the release manifest;
  - the SBOM.

  In the stable job this happens after Authenticode signing. `verify-release.ps1`
  checks only manifest-listed files, so the later SBOM does not disturb it.
- **Not run yet.** The repository is public, so its attestations go to Sigstore's
  public transparency log. Dispatching even a candidate publishes that record, so
  it waits for the owner.

**Tests.**
- `tests/test_ci_workflows.py`, 18 cases:
  - permissions;
  - commit pins with release comments;
  - checkout credentials;
  - exact runners, Python and Node, and timeouts;
  - no expression in a script;
  - hash-locked installs and isolation-off builds;
  - evidence upload;
  - the dispatch-input guard;
  - attest then verify;
  - each lock fully pinned with hashes and covering everything `pyproject.toml`
    declares;
  - the build lock agreeing with the dev lock.
- `tests/test_sbom.py`, 4 cases:
  - a candidate lists runtime requirements as unresolved;
  - a stable lock pins everything with its hashes;
  - a lock missing a requirement is refused;
  - the output is deterministic.
- `tests/test_installed_wheel_smoke.py` pinned the old workflow text. It now
  expects the exact-patch matrix and the isolation-off build; its point (every
  supported Python smokes a freshly built wheel) is unchanged.

**Verification:** full suite: 2114 passed, 2 skipped, 5 deselected in 661.16s (0:11:01) (exit 0, Python 3.11.3)
(`reports/2026-11-06-evidence/suite-mf043-py311.json`, a clean clone of `3b3de57` plus this
commit's files). Against the old workflows, 17 of the 18 workflow cases fail (the 18th only
checks both files exist). Hosted CI on this commit is the run-time check of the workflows.

**Hosted CI on `40eaf7d`** (run 42155945083) passed core and wheel-smoke on all three
Pythons and kept the test evidence for 90 days; the Node 20 warnings are gone. The
adapters job failed: `build-release.ps1` splatted `--no-isolation` as single characters
(PowerShell unrolls a one-item array returned from `if`). Fixed in the next commit with
`@(...)`, checked locally through the script, with a regression case in
`tests/test_ci_workflows.py`.

### MF-027a-c: bound reply reviews, exact staging previews, Claim Run preflight (2026-11-06)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| MF-027a Reply-review identity | implemented (Core + chat binding) | this commit | `reply_review.py`, `loop.py`, `app.py`, `ui/src/chat.ts`; `tests/test_reply_review_binding.py`, `tests/test_reply_review.py`. |
| MF-027b Exact composed staging preview | implemented (Core); before/after display is UI work | this commit | `staging.py` `compose_revision`, `tools/staging.py` `_preview`, `staging_preview`; `tests/test_staging_preview.py` (the file the plan named). |
| MF-027c Docker preflight before Claim Run | implemented | this commit | `claim_run.preflight`, tool `claim_run_preflight`, `GET /api/claims/preflight`, `ui/src/chat.ts` Run button. |

The owner chose to take MF-027's Core dependencies now. The packet's formal
dependencies MF-023 and MF-024 are not done. These slices do not need them, but the
umbrella MF-027 stays open until they are.

**MF-027a: a review is bound to its reply and to the exact note.**
- **Ids.** Each turn has a `turn_id`, and its final reply a `reply_id`. Both are on
  the final `text` event and on `turn_done`, and the reply's session `message`
  event keeps the `reply_id`.
- **Exact notes.**
  - Links resolve to one root-relative path. `[[Folder/Note]]` must match it. A
    bare `[[Note]]` must match exactly one note; two notes of one name make it
    `ambiguous`, so it is left unchecked and never guessed by basename.
  - Every row about a real note carries `note_path`, `source_revision` (the
    fingerprint of the bytes checked) and `coverage`: span, total length,
    complete or truncated.
- **Unread is not silent.** Only the first 5,000 characters are read. On a longer
  note, an `unsupported` verdict is reported as `partly_checked`, never as a
  challenge. A counter-quote contradiction still stands.
- **One cap.** Missing-link challenges spend the same cap as claim checks: a reply
  with 20 invented links and a cap of 3 gives 3 challenges and counts 17 unchecked.
  `tests/test_reply_review.py` was updated for this; it assumed the old, uncapped
  missing links.
- **Kept and carried.**
  - The verdict is kept in the session's own log as a `reply_reviewed` event.
  - It reaches the next prompt only if no newer turn has started. Otherwise it is
    marked `late` and stays advice on its own reply.
- **Chat.** It places the verdict beside the reply with that id, or under "On an
  earlier reply". It names ambiguous links and partly checked claims, and says a
  late review will not reach the librarian.

**MF-027b: the preview is what the accept writes, composed by the same code.**
- **`staging_show`** now returns `preview` with `kind`, `path`,
  `current_markdown`, `composed_markdown`, `sections`, `source_revision`,
  `staged_revision`, `dependency_digest`, `preview_digest`, `set_on_accept`,
  `status` and `authorizes: false`.
- **Revisions.** The merge moved into `staging.compose_revision`, which accepting
  a revision now calls too. Measured: the accepted note's bytes equal
  `composed_markdown` byte for byte. The accept also turns the note's CRLF into
  LF; that is old behaviour, and the preview now shows it.
- **New sources.** The preview is `prepare_source`'s own note text, also used by
  dry runs. It equals what the accept writes apart from `catalogued_at`, which is
  stamped when it is accepted.
- **Edits.** `staging_preview(item_id, bottom_line, what_it_solves, fields)` gives
  the preview for the person's edited values, with a fresh `staged_revision`.
- **When there is no exact preview,** the status says why, with nothing to
  accept from:
  - `needs_person`: an agent, under person promotion;
  - `conflict`;
  - `needs_input`;
  - `semantic`: kinds whose writes are not exposed byte for byte.
- **Defect found and fixed.** Accepting a new source with a **stale**
  `staged_revision` used to succeed: the source plan re-read the staged record,
  and its fresh fingerprint overrode the redeemed one. The redeemed revision now
  wins, so a record changed since it was read is refused (`DOCUMENT_ACTIVE`).

**MF-027c: no Run while Docker cannot run it.**
- **The check.** `claim_run.preflight()` returns `available` and `detail`. It is
  held for 15 s and re-asked with `fresh`, and served as the tool
  `claim_run_preflight` and as `GET /api/claims/preflight`.
- **The Run button.** It checks first. While Docker is unavailable it is disabled,
  says why, and offers "Check again". It re-checks at the click and sends no run
  request while Docker is unavailable.
- **Verdicts** are shown only when the run left execution evidence.

**Not covered here:**
- The before/after preview display in Staging is front-end work for Codex; the
  API is above and in `reports/2026-11-06-core-handoff/FOR-CODEX.md`.
- The chat binding and the Run button's preflight are covered by Core tests and
  the type-check, not by a browser walk: the smoke has no injected review event.
- Taxonomy (topic) previews stay semantic, as the spec allows.

**Tests:**
- `tests/test_staging_preview.py`, 4 cases:
  - byte-exact revision;
  - new source exact but its stamp;
  - an edit needs a fresh preview, and a stale token is refused;
  - an agent gets `needs_person`.
- `tests/test_reply_review_binding.py`, 8 cases:
  - ambiguous and exact paths;
  - unread text against a real contradiction;
  - the shared cap;
  - reply ids and carrying;
  - kept in the session log;
  - a late review stays on its reply;
  - the cached and fresh preflight;
  - the preflight endpoint.

**Verification:** full suite: 2127 passed, 2 skipped, 5 deselected in 683.20s (0:11:23) (exit 0, Python 3.11.3)
(`reports/2026-11-06-evidence/suite-mf027-py311.json`, a clean clone of `9dbf575` plus this
commit's files). The first full run raised one warning: the review thread assumed a loop with `ctx`,
and `tests/test_shutdown.py` passes a bare stand-in. Guarded with `getattr`; this run has none. Against
the previous code all 13 new or changed cases fail. UI smoke: all steps passed.

### Hosted intermittent diagnosed: a brief hold on a just-written note (2026-11-07)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| "promotion interrupted" hosted intermittent (MF-004 follow-up) | fixed, by a bounded retry | this commit | `file_access.replace`, used by `coordination.atomic_write_text` and `atomic_write_bytes` and by the promotion copy in `promote.py`; `tests/test_file_replace.py`. |

**Measured.** Hosted CI on `294d15b` (run 42314300786) failed in two places:
- **core 3.13:** two tests in `tests/test_core_source_batch.py`. With the
  diagnostics from `51ccacf`, the log names the cause for the first time:
  `promotion interrupted by PermissionError after 9 completed write(s) at
  coordination.py:413 atomic_write_text`, which is `os.replace` onto a
  just-written index note.
- **core 3.12:** `tests/test_library_picker.py`, a dropped local connection
  (WinError 10053).

Neither code path changed in `294d15b`. Locally, both files pass 3 times out of 3
on 3.13.14 and on 3.12.13; the full suite passes on 3.11. The failed jobs were
rerun.

**Cause, plausible but not observed directly.** `file_access` serializes the
Core's own threads, not other processes. On a Windows runner a virus scan or the
search indexer can open a just-written file for a moment. `os.replace` onto it
then raises `PermissionError`, and the promotion stops part way: the intermittent
seen three times before.

**Fix.**
- `file_access.replace` retries `os.replace` on `PermissionError`, on Windows
  only, with waits of 0.02 to 0.25 s (about 1.05 s in all).
- A lasting hold still raises, with the old bytes intact and no temp file left.
- On other systems a `PermissionError` is a real one and is never retried.

**Not claimed.** That this removes the intermittent. Only its absence over later
hosted runs can show that.

**Tests.** `tests/test_file_replace.py`, 3 cases:
- a brief hold is waited out;
- a lasting hold fails and leaves the old bytes;
- elsewhere a permission error is never retried.

**Verification:** full suite: 2130 passed, 2 skipped, 5 deselected in 687.35s (0:11:27) (exit 0, Python 3.11.3)
(`reports/2026-11-07-evidence/suite-replace-py311.json`, a clean clone of `294d15b` plus this
commit's files). The rerun of the failed jobs on unchanged `294d15b` passed every job, which
confirms both failures were intermittent. `tests/test_file_replace.py` errors on the previous code.

### A1: reopening a library opens its running Core; a stale lease asks the person (2026-11-12)

| Task | Status | Commit | Evidence and notes |
| --- | --- | --- | --- |
| A1 of `reports/2026-11-12-progress/LIBRARY-ACCESS-API-SCOPE.md` (the owner's reopen defect) | implemented | this commit | new `reopen.py`; `app.serve`; `library_picker.launch`; `tests/test_app_reopen.py` |

**The defect.** Closing the browser tab leaves the Core running, by design.
Launching the app again built a second `App`, met the live lease, printed
`vault_in_use` and exited. `host start` already checked the connection record
first; the app launch path and the picker did not.

**Change.**
- `reopen.running_core(root)` reads the library's connection record. If its
  process is alive (`process_identity.is_alive` with the start identity) and
  the loopback URL answers the authenticated `/api/meta`, it returns that URL.
- `app.serve` calls it before building an `App`. On a running Core it prints
  `{"attached": url, "vault": …}`, opens the browser if asked, and exits 0. No
  second lease is attempted.
- A live process that does not answer (or a non-loopback record) is refused as
  `vault_in_use`, naming the process. It is never a reason to start a second Core.
- **Stale lease.** `serve` puts the decision to the person on a one-question
  page (`reopen.TakeoverPage`) at the app's own port. The page shows the stopped
  process's pid and start time, and offers "Take over and open" or "Leave it
  closed". The page's token and Origin check are as strict as the picker's.
  Taking over rebuilds the `App` with `takeover=True` on the same port, so the
  page's reload lands on the library. An unanswered page stops after 30 minutes.
- Host-managed launches (`LIBRARIAN_HOST_MANAGED=1`) and explicit `--takeover`
  launches keep the old `stale_vault_lease` JSON line: nobody would see a page.
- `library_picker.launch` makes the same check before starting a child. It
  also follows a child's `attached` or `takeover_page` line, so the picker's
  page navigates to the running library or to the takeover page.
- The startup lines now go through `_announce`, which ignores a closed pipe:
  the picker exits after handing off, while its child may still be waiting on
  the takeover page.

**Not changed.** No agent path can take over: the router (A2-A4) is not built,
and the MCP server still refuses with `CORE_REQUIRED`.

**Tests.** `tests/test_app_reopen.py`, 9 cases:
- a real in-process Core: `serve` attaches and opens its URL, and `App` is
  never built a second time;
- a live PID with an unreachable URL: refused by name;
- a record whose process start differs: not attached to;
- a stale lease: the page refuses a wrong token, takes over only on "Take
  over", and never on "Leave it closed";
- host-managed: the JSON line and no page;
- the picker: opens a running library without a child, refuses an unreachable
  one by name, and forwards a child's takeover page.

**Checked by hand on real processes** (a scratch library, its own config dir):
- a Core started with `app --port 0`, then `app` again for the same library:
  exit 0 and `{"attached": "http://127.0.0.1:51559/"}`, the first Core's address;
- that Core terminated, then `app` again: a `takeover_page` line naming the
  stopped pid 36164. Answering "takeover" on the page gave a `listening` line on
  the same port, and that address then served the library.

**Verification:** full suite: 2139 passed, 2 skipped, 5 deselected in 655.93s (0:10:55) (exit 0, Python 3.11.3)
(`reports/2026-11-12-evidence/suite-a1.json`, a clean clone of `6c79979` plus this
commit's files).

### Budgeted ingestion prerequisites: Clerk spend in the ceiling, reading kept whole, internal docs as Sources (2026-11-16)

**Owner, 2026-11-16:** $20 for the main architecture and internal docs, $10 for
supporting research, newest content first, run until the funds are spent if the
pipeline is solid. Internal docs are added as Sources and keep their own graph
section; the cross-graph analysis joins them.

**What blocked a capped run, and the changes:**
- **The ceiling could not see Clerk or lead spend.** `[budget] ceiling_usd`
  counted OCR and priced cleanup only; runtime rows carried tokens, no dollars.
  `providers._safe_usage` now keeps the provider's own `estimated_cost`
  (DeepInfra) as `estimated_cost_usd`, surviving both normalisations; the
  usage log writes it as `usd`; cleanup records it too. `budget()` also
  reports `unpriced_calls`, so a route the cap cannot price is visible.
- **Intake ignored the ceiling.** `intake_run` now stops between items when the
  ceiling is reached and leaves the rest queued (`stopped: budget_ceiling`).
- **Reading lost its densest statements** (pilot: discards on 8 of 10 papers;
  43 of 772 bullets carried math). Oversized bullets are kept, cut at a word
  boundary with "…", the full text in the reductions. `points` and `limits`
  allow 240 characters and tell the Clerk to keep equations, symbols, numbers
  and units verbatim and to state results, not "given by Eq. (n)".
- **Internal docs never became Sources.** `own-docs` joins the Source purposes;
  other own content (code, data, logs) is still indexed whole only. Folder
  queuing takes `order="newest"` (most recently modified first).

**Access review.** `intake_run` and `pdf_to_markdown` fingerprints refreshed
after review: a budget stop and cost logging only, no new reads.

**Not changed.** Titles, topics, card sampling and foreign-material filtering
(C6-C9) still apply after reading and need no re-read; they are not in this
change.

**Tests.** `test_usage_log.py` (+3: cost survives both normalisations, a runtime
row with a cost counts and one without is reported unpriced, intake stops at the
ceiling; cleanup row carries its cost), `test_folder_sources.py` (own-docs
become Sources while other own content does not; newest-first order),
`test_clerk.py` (oversized kept truncated; reading kinds ask for equations).

**Verification:** full suite in a clean clone of `bd57987` plus this change:
2514 passed, 4 skipped, 5 deselected; 47 failed and 27 errored, all in
subprocess-spawning tests with Windows exit 0xC0000142 (process start failed)
late in a 16-minute run. Re-running those 21 files in the same clone: 238 passed,
0 failed (2 min 12 s).

**Found by the first round (same day): cleanup deadlocked the Core.** The approved
batch runs `pdf_to_markdown` on the vault writer, and `clean_document` reported
"n of N parts" from its pool threads. Each report is a run-log append through
that writer, so the first one waited on the writer while the writer waited on the
pool. All three parts of the first cleanup PDF had returned (and been billed)
when the Core froze. The pilot never reached this: it OCR'd every page.
`clean_document` now gathers results on the caller's thread and reports
progress only there. The frozen Core was force-quit (its batch resumable),
ended after its command line was checked, and restarted with a takeover; the
batch resumed past the item. Test: `test_pdf_markdown.py::
test_progress_is_reported_on_the_callers_thread_only`.

**Verification (both changes):** full suite in a clean clone of `bd57987` plus
both: 2591 passed, 2 skipped, 5 deselected in 968.02s (0:16:08), exit 0.

### Resource-Library boundaries: per-project third-party graphs, secret stores refused by name (2026-11-16)

**Owner, 2026-11-16:** use the rest of the $30 for Resource-Library (Librarian research,
Librarian_V2, Resource-Library, ToolSet, knowledge_compiler_engine), without blurring
the boundaries between projects, making full use of Geo-Grapher and the data controls.

**Changes:**
- `[folders] third_party_graph = "project"` (default `library`, unchanged): third-party
  code and papers go to `<library>-<project>-third-party[-papers]`, so a library holding
  several projects never mixes their vendored material. Survey suggestions and policy
  acceptance both read it.
- `credential_path` refuses secret stores by name (`*.secret`, `*-secret`, `_secret`,
  `.secrets`, `secrets.*`, `credentials`, `credentials.json`, `.netrc`, `.pgpass`,
  `.htpasswd`). Found: 15 `*.sqlite.cursor-secret` files in an archived Geo QA folder under
  `E:\Librarian research`, and 427 under `Librarian_V2\tmp`; none was refused before.
  Exact names only: `credentials.py` and papers about secret sharing still pass.

**Not changed by an agent:** Resource-Library's `promotion.mode` stays `person`, and
`production_drafting` is unset; both are a person's. The proposal is in
`reports/2026-11-16-pilot-review/RESOURCE-LIBRARY-BOUNDARIES.md`.

**Tests.** `tests/test_credential_paths.py` (new, 15 cases), `test_folder_review.py`
(+1: per-project labels, default unchanged, unknown scope refused).

**Verification:** full suite in a clean clone of `7590866` plus this change: 2607 passed,
2 skipped, 5 deselected in 945.03s (0:15:45), exit 0.

### Paper graphs after reading, agent-mode publication, linear folder survey (2026-11-16)

**Owner, 2026-11-16:** make sure Nonlinear Field Lab's full ingestion cycle is complete,
including its Geo-Grapher components, with architecture, docs and research ingested
separately and lineage, content and purpose preserved.

**Found by the new validator** (`reports/2026-11-16-pilot-review/run-scripts/validate_library.py`):
content table, graph separation, Source purposes, lineage digests and sampled fidelity
all pass, but **no paper had ever reached Geo** (0 of 47 PDFs). Three causes:
- `publish_artifact` required `accepted_by == 'person'`; every Nonlinear Field Lab
  folder was accepted by agent policy. It now also trusts `agent-policy` decisions when
  the library's `promotion.mode` is `agent` (the person's own setting); never in a
  person-mode library.
- A PDF with a usable text layer had no persistent conversion, so it was always
  `catalogue_only`. `text_layer_conversion` records the same text, page-anchored and
  bound to the original's bytes, free; any page without text means none.
- The artifact was written and published at parse, before reading, so its claims were
  empty, and publishing twice would have doubled Geo's retained generations. Parse now
  only writes the projection; a new last stage, `publish`, exports with the read points
  and limits as claims (`reading_point`, `reading_limit`, located by page, marked
  generated and unverified) and publishes once. Adding it last changes no earlier
  stage's key, so nothing read is re-read.
- `enriched` sources can be approved again: a re-run repeats no finished stage, so
  sources read before `publish` existed get only it.

**Survey speed.** `_stage_inventory` and `accept_by_policy` scanned every survey row
per folder (folders x files, plus credential checks each time): Librarian_V2's 31,000
-file `tmp` ran over 35 CPU-minutes without finishing. `Subtrees` indexes rows per
folder once, in survey order, so fingerprints are identical (tested against the old
scan on a random tree).

**Tests.** `test_phase8_paper_publication.py` (rewritten parse test; +4: publish stage
with claims, agent-mode trust, text-layer conversion, enriched re-run runs only the new
stage), `test_folder_review.py` (+2: index equivalence, 3,000-file tree in linear time),
`test_lifecycle.py` (stage map gains `publish: not_applicable` for a non-PDF).

**Verification:** full suite in a clean clone of `42fc49b` plus this change: 2612 passed,
2 skipped, 5 deselected in 850.03s (0:14:10), exit 0.

**Hidden folders never become Sources (same day).** `folder_sources.documents` skipped
build and cache folders but not hidden ones, which the survey excludes: Resource-Library's
first research round queued three pytest fixture PDFs from `E:\Librarian research\
.gg-w4-final-temp` as the newest papers (capture failed; no model call). They were removed
from the queue. Test: `test_folder_sources.py::test_hidden_folders_never_become_sources`.
Verification: `tests/test_folder_sources.py` 28 passed; not yet a full-suite run.

**A cleanup that lost page anchors is not used (same day).** 9 of Nonlinear Field Lab's 31
`pdf_to_markdown` conversions merged or dropped one or two `[page N]` markers (for example
18 for a 20-page PDF), so `page_units` rejected the map and those Sources were read as a
single unanchored unit: no page locators, chapters "not opened" (the `data` stage's
partials), no paper graph. `_parse` now checks the map (`_page_mapped`) and, when it fails,
keeps the conversion as evidence but reads the text layer, whose pages are the original's.
The 9 already read need a targeted re-read; listed in the run report.
Test: `test_phase8_paper_publication.py::test_a_cleanup_that_lost_page_anchors_is_kept_unused_and_the_text_layer_is_read`.
Verification: full suite in a clean clone of `f1398a5` plus this change: 2614 passed,
2 skipped, 5 deselected in 979.79s (0:16:19), exit 0 (this also covers `f1398a5`).

**Two more from the first live publications (same day).**
- *Inherited cards.* Publication took the deepest folder card above a PDF; research PDFs sit
  under inherited, undecided cards (`external research/research_pdfs`, `staged`), so all were
  `awaiting_accepted_folder`. Inherited undecided cards now defer to their decided parent; a
  folder decided on its own still blocks. After the fix the first paper published: 1 document,
  9 sections, 113 located claims in `Nonlinear Field Lab-third-party`.
- *The 9 already read from an unmapped cleanup.* `_source_identity` marks a `pdf_markdown`
  conversion whose anchors fail (`:page-anchors-lost`), so only those sources get new keys;
  re-approved, parse sets the conversion aside (kept as evidence) and they are read from the
  text layer. Mapped conversions and OCR conversions keep their keys.
Tests: `test_phase8_paper_publication.py` (+2). Verification: full suite in a clean clone of
`46b5bbb` plus this change: 2616 passed, 2 skipped, 5 deselected in 960.81s (0:16:00), exit 0.

### Model choice is configuration: per-role selection, cleanup model as a setting (2026-11-16)

**Owner, 2026-11-16:** no model should be bound in code; choices belong in configuration,
selected from the profiled catalogue through the adapters. Where a failure is the adapter's,
upgrade the adapter.

**Diagnosis (Resource-Library read nothing).** Reproduced with its own route files: the
Clerk call was refused with "agent profile 'clerk' requires screened qualification for
role 'clerk'; this route is experimental (expired)". `Qwen/Qwen3.5-397B-A17B` had passed
L1 as Clerk on 2026-11-14 under an older compatibility fingerprint; since then only L0 was
re-run. Not an adapter failure: the gate worked. `google/gemma-4-26B-A4B-it` and
`openai/gpt-oss-120b` are screened under the current fingerprint. The design fault was
that changing the Clerk required the whole tier list, which re-checks the Lead, so a
library whose Lead lacked fresh evidence could not change its Clerk at all.

**Changes:**
- `App.set_role_route(role, route)` (`POST /api/routes/role`): select Scribe, Clerk or
  research helper alone. Only that role's binding changes; the Lead never; the picker
  projection follows. Use is still gated by that role's own qualification before every
  call, so an unscreened selection is recorded but its tasks queue (`usable: false`).
- The PDF cleanup model was a constant (`pdf_markdown.MODEL`). It is now
  `[services] cleanup = "<provider>:<model>"`, default unchanged; it stays its own slot,
  never `[clerk]`. The model is in each conversion's cache key.

**Inventory of other model literals in code.** `clerk.PRESETS["deepinfra"]["model"]`
(`gpt-oss-20b`) is the fallback when `[clerk]` names a provider without a model:
overridable, kept. `service_adapters` turns off Qwen3.5 "thinking" in OCR requests: adapter
knowledge of a model family, kept.

**Tests.** `test_role_route_bindings.py` (+1: one role changes, the Lead and Scribe do
not, the picker agrees, an unqualified choice is not usable, the Lead is refused),
`test_pdf_markdown.py` (+1: setting, default, refused provider).

**Verification:** full suite in a clean clone of `ea62338` plus this change: 2618 passed,
2 skipped, 5 deselected in 973.03s (0:16:13), exit 0.

### Reasoning effort is configuration (2026-11-16)

**Owner, 2026-11-16:** go ahead with the reasoning-control adapter upgrade (from the model
cards' API documentation: DeepInfra's OpenAI-compatible `reasoning_effort`, values none,
minimal, low, medium, high, xhigh, max).

**Why it matters.** Reasoning models think by default and bill it as output: Qwen3.5-397B
at $3.00 per million output tokens. The Clerk's structured tasks rarely need it.
`InvocationPlan.reasoning_intent` existed but nothing put it on the wire.

**Changes.**
- `OpenAIChatAdapter.render(..., reasoning_effort=)` appends the field only when set; the
  existing key order is unchanged.
- `OpenAICompatible(reasoning_effort=)`, validated (`checked_reasoning_effort`).
- `providers.reasoning_effort_for(config, role, model)`: `[reasoning] <role> = "<effort>"`
  and `[reasoning.models] "<model>" = "<effort>"` (model wins). Unset sends nothing: the
  model's default, so nothing changes until a library sets it.
- The Core applies it to each role's provider (`role_provider`, on a copy); the cleanup
  endpoint reads role `cleanup`; the `[clerk]` endpoint takes `reasoning_effort` and
  `reasoning_effort_<task>`.

**Not changed.** No library sets it yet; qualification evidence is not re-run for it.

**Tests.** `tests/test_reasoning_effort.py` (5): wire field only when set, precedence and
refusal, provider on the wire, Core per role, `[clerk]` endpoint per task and cleanup.

**Verification:** full suite in a clean clone of `9c02f8e` plus this change: 2623 passed,
2 skipped, 5 deselected in 937.37s (0:15:37), exit 0.

### OCR reasoning is configuration (2026-11-16)

**Owner, 2026-11-16:** "yes, fix ocr": the OCR path should take the reasoning setting.

**Found.** `service_adapters.ocr_request` switched thinking off with
`chat_template_kwargs: {enable_thinking: false}` only for model ids starting
`Qwen/Qwen3.5-` on DeepInfra: a model-name rule in code. Any other OCR model kept its
default, and no library could change it.

**Measured on DeepInfra, 2026-11-16** (`reports/2026-11-16-pilot-review/run-scripts/`):
- Text probe (`effort_probe.py`), Qwen3.5-27B: the template flag and `reasoning_effort: "none"`
  give the same 154 output tokens and cost; unset thinks (~2,100 tokens, ~12x the cost).
- One real page (`ocr_effort_probe.py`, `19-cayley-graphs.pdf` page 2) through `VisionChat`:
  unset 2,352 output tokens, $0.0064, 65 s; "none" 473 tokens, $0.0015, 13 s. Both have
  word recall 1.0 against the page's text layer.

**Changes.**
- `ocr_request(..., reasoning_effort=)` sends the OpenAI-compatible field only when given;
  the Qwen-only template switch is removed.
- `VisionChat.reasoning_effort()` reads `[reasoning] ocr` / `[reasoning.models]` through
  `reasoning_effort_for`.
- `DEFAULT_CONFIG["reasoning"] = {"ocr": "none"}`: the shipped default keeps today's
  behaviour for Qwen3.5 and now applies to any OCR model; a library overrides it in config.

**Tests.** `tests/test_reasoning_effort.py` (+3): the default "none" for any model with no
template switch, role and model settings win in order, and the request field is sent only when given.

### Model catalogue prices match DeepInfra's live listing (2026-11-16)

**Owner, 2026-11-16:** "update the catalogue prices too", after the model-card audit found the
shipped catalogue out of date.

**Checked** against `GET https://api.deepinfra.com/v1/openai/models` (public; `metadata.pricing`,
USD per 1M tokens), 2026-11-16. Of the 102 entries in `standard/model_catalog/deepinfra.json`
(captured 2026-09-28): 70 matched, 10 had changed and 7 had no price; 15 are no longer listed
and are left as they are.

**Changed** (input/output, old to new): GLM-5.3 0.45/2.00 to 0.90/4.00; GLM-5.3-Flash
0.075/0.25 to 0.15/0.50; DeepSeek-V4.1-Flash 0.14/0.42 to 0.20/0.60; DeepSeek-V4-Flash-Vision-Exp
0.216/0.647 to 0.44/1.32; gemma-4-31B-it 0.13/0.38 to 0.20/0.40; Qwen3.8-27B 0.15/1.875 to
0.20/2.50; L3.1-70B-Euryale-v2.2 0.68/0.68 to 0.85/0.85; Mistral-Nemo-Instruct-2407 0.019 to
0.029 input; NVIDIA-Nemotron-3-Super-120B-A12B 0.085 to 0.075 input; NVIDIA-Nemotron-3.5-Lightning
0.08/0.20 to 0.06/0.16. **Added** (were unpriced): gemma-4-31B-it-Ultra, gpt-oss-120b-Ultra,
L3-8B-Lunaris-v1-Turbo, Llama-Guard-4-12B, MiniMax-M3, Mistral-Small-3.2-24B-Instruct-2506,
Nemotron-Content-Safety-3.5. The Specs price line is updated with the fields; each entry's
evidence stays the 2026-09-28 listing it was drafted from.

**Also in data, not code:** Resource-Library's own model notes (`Sources/model`), which win
over the shipped catalogue in `merge_profiles`, carried the same 17 values and were updated
the same way.

**Why it matters.** Budgets are charged from DeepInfra's billed `estimated_cost`, so spend
tracking was right; the catalogue's prices feed cost estimates and rate cards, which put
GLM-5.3 reviews at half their real price.

### Folder review: excluded parents cover their children, links are never followed, totals are given (2026-11-16)

**Owner, 2026-11-16:** "go ahead and finish enriching everything in both libraries".

**Found while finishing.**
- Resource-Library's `D:\Librarian_V2` root had 1,709 staged cards; 1,639 sat under `tmp`, which
  is suggested `exclude`. Policy acceptance held every one of them for a sensitivity check they
  never need, because only a card marked `inherited` counted as covered.
- `tmp` holds junctions. Geo-Grapher refuses a decision whose folder escapes its root
  (`FOLDER_SCOPE`), so one junction card refused the whole application.
- Nonlinear Field Lab's `.` and `docs` cards failed their folder check: given only the per-extension
  counts, the Clerk summed them itself and wrote 2,211 files for 2,292 (and 7,541 for 8,071), and
  the provenance check rightly refused the description.

**Changes.**
- `accept_by_policy` walks cards parents-first. A card under an excluded folder (decided before,
  or chosen in the same pass) is covered, not held.
- A card whose folder, or any folder between it and the root, is a link or junction is held
  ("never followed; a person decides it"), never sent to Geo-Grapher.
- The folder brief's metadata now carries `files`, the total, computed in code. Measured on the two
  NFL folders: 4 of 4 drafts stated the right totals and passed provenance.

**Tests.** `tests/test_folder_review.py` (+3): an excluded parent covers a child with its own
suggestion; a junction is held, never accepted; the brief carries the computed total.

### The Clerk fits an over-long field instead of refusing the answer (2026-11-16)

**Found while finishing enrichment** (owner, 2026-11-16: "finish enriching everything"). Reads
stayed incomplete because one field broke a length limit and the whole chunk's answer was
refused after its repair attempt. Seen in one NFL batch: a 61-character `term`, a terms
`sentence` over 300 characters that did not contain its term, and a lens `source_quote` over 300.
The source then showed "waiting for the clerk model" and the same refusal came back on every retry.

**Change.** `clerk._fit_lengths`, applied only when the check reports "longer than":
- a verbatim field (`sentence`, `quote`, `source_quote`, `evidence_quote`) is cut to a shorter
  verbatim excerpt at a word boundary, with no marker, so the quote check still applies;
- an array entry whose identity (`term`, `name`, `from`, `to`) is too long is dropped alone;
- any other string is kept truncated with the existing "…" marker.

Each change is a recorded reduction (in `Result.dropped`) with the full original text. Points and
limits keep their existing handling.

**Tests.** `tests/test_clerk.py` (+2): a long term drops only its entry; a long quote becomes a
verbatim excerpt that passes the quote check, and a long explanation is truncated with the marker.

### Rejecting an item from an attached folder (2026-11-16)

**Found while finishing** (owner, 2026-11-16: move Nonlinear Field Lab's 70 external PDFs out
of the mixed `docs\external_validation` folder). Rejecting their old items failed with
"is not in the subpath of" the library: `staging_decide`'s rejection plan fingerprinted
each item's `file` as a library attachment. For an attached folder's original, that path is
outside the library, so `relative_to` raised.

**Change.** The rejection plan guards only attachments inside the library. An attached
folder's original is never touched by a rejection and is still reported in
`originals_retained`. This is also the case when the original has since been moved.

**Tests.** `tests/test_staging_safety.py` (+1): two items from an attached folder, one whose
original was moved away, are both rejected, and the kept original is unchanged.

### Provenance: a qualified file count is a part, not the folder's total (2026-11-17)

**Found while finishing** (owner, 2026-11-16: "finish enriching everything"). Nonlinear Field Lab's
`specs` folder check failed on every attempt, and so did all 55 of Parallax's. The Clerk's brief was
true: "7 files ..., consisting of 5 files with a '.json' extension and 2 files with no extension".
But `provenance.check_sections` read every "N files" as a claim about the total. It called 5 and 2
contradictions of 7, and `FolderReview.draft` refused the brief (FOLDER_PROVENANCE).

**Change.** When "N files" is followed by a qualifier (with, without, of, in, having, ...), it is a
part of the folder. It is supported when it equals a per-extension count computed from the survey
evidence's entries (or the total), and otherwise unsupported. It is never contradicted, following
the module's rule that a false accusation is worse than a missed one. An unqualified wrong total is
still a contradiction.

**Measured.** NFL `specs` passes provenance on 2 of 2 live drafts (Gemma), where it failed before.

**Tests.** `tests/test_provenance_parts.py` (2): per-type parts match the inventory; a wrong total
is still contradicted and an unknown part is only unsupported.

### Close controls per Core: Geo-Grapher and the library (2026-11-17)

**Owner, 2026-11-17:** "there's no clean way to close geo-grapher or the librarian. We need a
close button and graceful shutdown per core added to the ui."

**Changes.**
- The header has a **Close ▾** menu:
  - "Close Geo-Grapher" or "Start Geo-Grapher" (new routes `POST /api/geographer/stop` and
    `POST /api/geographer/start`); the Core and its work carry on.
  - "Close this library" uses the existing graceful `POST /api/host/stop`: admission closes and
    current work finishes. When the Core reports active work (409) the menu lists it and offers
    "Stop anyway" (forced, after a confirmation) or "Keep it running". A Core the Host did not
    start (404) is named as such.
  - After a stop, the page says the library is closed.
- `GeoService.status()` notices a service that has exited. Exit code 0, such as Geo-Grapher's
  own Close button, is reported as `stopped`; any other code is `failed`. Its address is never
  handed out again, and "Geo-Grapher ↗" starts it again before opening.
- Geo-Grapher (its own repository) gained the Close button and `POST /api/workspace/close`,
  offered only to a library service started with `--parent-pid`.

**Tests.** `tests/test_geo_service.py` (+3): an exited service is reported closed or failed
and can start again; the person-only stop and start routes.

### Third-party graph labels follow Geo-Grapher's observed modality (2026-11-17)

**Found while finishing Parallax** (owner, 2026-11-16: "then do external sources such as pdf's and
repositories"). Policy acceptance of `F:\network_management` failed with `GROUP_STRATUM_CONFLICT`.
Two person overrides had created `Parallax-third-party` as a code graph, since a card with no
observed modality defaults to code. Geo-Grapher observed modality `doc` for the 22 third-party
repositories, and a graph holds one stratum, so the whole application was refused.

**Change.** `suggested_graph(..., modality=)` takes the partition's observed modality for
third-party folders: code keeps `-third-party`, `doc` becomes `-third-party-docs`, and `paper`
shares `-third-party-papers` with research documents (the same stratum). The survey and policy
acceptance pass it (`observed_modality(partition)`). Without an observation the label is
unchanged, so existing graphs keep their names.

**Tests.** `tests/test_folder_review.py` (+1): labels per modality, and a policy pass that puts a
doc-modality and a code-modality repository in separate graphs.

### Storage and speed quick wins: cached counts, undecided folders, a capped index log (2026-11-17)

**Found in the pilot libraries** (owner, 2026-11-17: the libraries grew to 20–30 GB each; "implement
the quick items"; measurements in `reports/2026-11-16-pilot-review/STORAGE-AND-SPEED-OPTIMISATION.md`).

- **`staging_list` parsed every folder card.** `counts()` read every staging file of every kind:
  233 MB in Parallax, 9.4 s per call uncontended. Runners call it several times per round, which
  starved the Core until reads timed out.
- **A repository held for sensitivity review was indexed whole.** A held, undecided child folder
  has no root row of its own, so the parent's own-current decision covered it. In Parallax that
  was 51,507 files of `linux-80211n-csitool-master`, out of 54,225 indexed.
- **The index's write-ahead log stayed at its peak.** One rebuild left a 6.8 GB log beside a
  6.8 GB index, and nothing ever cut it back.

**Change.**
- `StagingStore.summaries(kind)` keeps a small summary of each item. It parses a file again only
  when the file's size or modification time changed; a deleted file leaves the cache.
  `counts()` reads summaries.
- `workspace_documents.undecided_folders` lists folder cards that are not accepted, not
  decided, not inherited and not a declared root's own base. `index_paths` leaves their files
  out of the parent's whole indexing until they are decided; an incremental refresh removes
  notes already indexed from them.
- The index connection sets `journal_size_limit` to 64 MB. `IndexService.refresh` and `close`
  run a truncating checkpoint, best effort: a reader holding old frames leaves the log for the
  next attempt.

**Measured on the pilot libraries.**
- Repeated `counts()`: 2.1–2.6 s the first time, 0.03–0.04 s after, with identical results.
- The gate leaves out the 53,034 Parallax notes inside its 6 held repositories and nothing in
  the other two libraries (Resource-Library's 1,639 undecided cards cover no indexed note).

**Tests.** `tests/test_storage_quick_wins.py` (3):
- counts parse only changed cards and follow edits and deletions;
- an undecided folder is left out until it is decided;
- the log is capped, and emptied after a refresh and on close.

### The Geo-Grapher button no longer trusts a dead address (2026-11-17)

**Found** (owner, 2026-11-17: the Geo-Grapher button "broke"). A Geo-Grapher ended from outside the Core
left its Core offering the address of a server that no longer existed. In Nonlinear Field Lab the Core still
reported `running` with a url nothing listened on, so the button opened a dead page. That Core also predated
the start and stop routes, so the button had no way to start a new one.

**Cause.** `GeoService.status()` decided a service had ended only from its launcher's exit code. On Windows the
launcher is a separate process from the listener, so a listener ended alone kept the Core's state `running`.

**Change.** `GeoService` checks the listener's own liveness (its recorded pid and start identity) as well as
the launcher's. When the listener is gone it waits up to two seconds for the launcher to report a clean exit
(a Close from the Geo-Grapher window is still `stopped`, not `failed`), ends a launcher that outlives its
listener, and reports `failed` so the button starts a new service.

**Repair of the live case.** Nonlinear's Core is running older code and is mid-ingestion, so it was not
restarted: a Geo-Grapher was started at the address and with the token the Core already reports, owned by
that Core's pid so it exits with the Core. That Core picks up this fix when it is next restarted.

**Tests.** `tests/test_geo_service.py` (+1): a listener ended from outside is not reported running, the
leftover launcher is ended, and the service can start again. The clean-close and crash cases stay green.

### A re-survey tells a move from a content change (2026-11-17)

**Owner, 2026-11-17:** "make sure that any time the system identifies a change, it checks if it
needs a re-review, or can be tracked by the system … only requiring review if the content changes,
but only putting up a yellow flag when a file moves".

**Found.** Moving 7 datasheets inside Parallax's `docs` cost three hours:
- A folder's fingerprint covers every row below it, so the re-survey reset `docs` and the root
  (`.`). Both needed a Clerk check and a policy pass again.
- The 7 held repositories, unchanged and undecided, lost their `review_required` flags. A re-check
  then passed one of them as normal.
- Nonlinear Field Lab's 70 moved PDFs left staged items pointing at vanished paths.

**Change** (`folder_review.py`).
- `classify_change` compares a card's previous survey rows (from its evidence record) with the
  new ones by path, size and modification time.
  - A file that vanished and one that appeared with the same size and time is one moved file;
    a same-drive move or rename keeps both.
  - Added or edited files are `content`.
  - Decided subfolders are left out of a parent's comparison, because they track themselves.
- A decided card whose change is `moved`, `removed` or `unchanged` keeps its decision. It takes
  the new fingerprint and a yellow `change` record: kind, capped lists and counts, the previous
  fingerprint.
- A `content` change re-asks, as before, with a `review` change record.
- An undecided card keeps its Clerk check (sensitivity and description) while its content is
  tracked. A `review_required` hold is kept even when the content changed, until a person
  decides.
- `follow_moves` re-points staged sources (`file`, `fields.file`) and the folder-sources ledger
  at moved files, each with a yellow `change` and a history entry. The root's moves are read
  before the cards refresh their evidence; the survey reports `moved_files` and
  `followed_sources`.

**Not changed.**
- A whole folder that is renamed still gets new card ids: the old cards are deferred as "folder
  no longer present".
- Geo-Grapher graphs are not re-applied for moved files; the next acceptance on that graph
  refreshes them.
- Deferred ingest entries are not re-pointed. Runners queue and read in one round.

**Tests.** `tests/test_folder_change_tracking.py` (5):
- a moved file keeps the decision, gets a yellow flag, and the parent is untouched;
- removals are tracked, while new content asks again;
- a hold survives, and changed content never lifts it;
- staged sources and the ledger follow a move;
- moves are paired by size and time.

### Withheld folders stay out of every build, index and walk; folder work beside the writer (2026-11-17)

**Found** (Gemini audit R1–R4, checked against the code by the owner's review session).
- Accepting a parent folder walked into held and undecided child folders. Geo-Grapher excluded
  only the children it was sent, and the Librarian sent only accepted cards.
- Folder sources and connected reads ignored the manifest's library-wide `excludes`, where every
  `exclude` decision is written.
- A Clerk re-check could lower `review_required` to `normal`, so a policy pass accepted a held
  repository.
- Survey, acceptance and policy walked the whole project (466–802 s) and ran the Geo-Grapher
  build inside the single writer, so every other request waited.
- A failed policy build left its new roots attached.
- `draft_folder` saved off the writer, and the folder-sources ledger was not written atomically.

**Change.**
- `withheld(card)` is a card that is neither accepted nor decided and is either proposed on its
  own or flagged for review. Every `apply-folder-review` request carries `withheld` paths, and
  Geo-Grapher (same date) excludes them and each card's own partition `exclude_globs`.
- `undecided_folders` also counts inherited cards held for review, and filters in-vault notes.
- `folder_sources.documents` skips manifest excludes and withheld folders.
- `resolve_read_path` honours the manifest's own excludes.
- `FolderReview.draft` records a later normal check beside a hold, never in its place.
- `FolderReview(surveyor=, commit=)`. The App's acceptance and policy routes run beside the
  writer under one folder-operation lock and send each write through `writer.submit`. A survey's
  walk is done before the writer is asked. The draft and the folder-sources queue take the same
  lock; the ledger write is atomic.
- A failed policy build restores `content-roots.json` byte for byte.

**Tests.** `tests/test_withheld_folders.py` (4): the build is told which folders are withheld;
folder sources skip withheld and excluded folders and reads honour excludes; a later normal check
never lifts a hold; policy writes go through `commit` and a failed build restores the manifest.

### Reading quality: part locators, chapters by part, review status, file names, bullets, paper concepts (2026-11-17)

**Found** (Gemini audit M3, M4, M5, 2.2, G4; checked).
- Every Markdown or text chunk was cited "p. 1", because a non-PDF's single page was numbered.
  As a result `dik.chapters` found at most one chapter and relate never ran: 686 of 696 Markdown
  items in one library.
- An ungrounded Clerk draft was reported as "waiting for the clerk model".
- Project `README.md` files were refused as duplicates of the library's own README.
- The first 40 bullets alone hid up to 740 points.
- Paper graphs had no concepts or authors, and unread PDFs were published with no claims.

**Change.**
- `deep_read.source` numbers pages only for PDFs and slide decks, or for a multi-page extraction.
  Otherwise page 0, so a chunk reads "part N".
- For a text without pages, `batch._data` and the DIK rebuild pass the read parts as units with
  `unit="part"`. `dik.chapters` then finds a heading anywhere in a part, and ranges read
  "parts a-b".
- Stored readings are reused by text key, so a re-run relabels and re-chapters a stored Markdown
  record without reading it again.
- `batch._review`: `not_confident` is partial with its real reason, and `refused`/`error` fail.
- `intake.file_title` names a generic stem ("README", "index", …) "<folder> - <stem>".
- `deep_read.spread` keeps the 40-bullet cap but draws evenly from every part, in reading order.
- `paper_graph`: authors, year, venue and doi come from `fields`. Recorded `term_usage` terms
  become each section's concepts (name-only mentions).
- `batch._publish` waits until every part is read.

**Tests.** `tests/test_deep_read.py` (+2, and two locator assertions now expect parts);
`tests/test_batch_review_coverage.py` (+1); `tests/test_intake_file_names.py` (1);
`tests/test_phase8_paper_publication.py` (+1; its reading fixture records version and part count).

### An attached project file is accepted in place (2026-11-17)

**Found** (Gemini audit R5, reproduced). No source whose file lives in an attached folder could be
accepted into `Sources/`. Acceptance planned to copy the outside file into the vault and put its
path among the writer's observed files. The writer cannot observe a path outside the vault, so it
reported the file "changed after it was read" (`DOCUMENT_ACTIVE`).

**Change.** For a `file` outside the vault, `_source_plan` writes its absolute path to the note's
`file` and plans no copy. The owner's original is read where it is, through client access, as
connected projects are meant to be.

**Tests.** `tests/test_external_source_acceptance.py` (1): accepted, the note names the original,
nothing is copied, and the original is unchanged.

### OCR's page renderer is a declared dependency (2026-11-17)

**Found.** The branch's first hosted CI run failed three OCR tests on Python 3.12 and 3.13:
`test_ocr_pages_are_recorded_and_stop_at_the_ceiling`, and two writer-release tests in
`test_core_batch.py`. OCR renders a page without a text layer with `pypdfium2` (since `a65671c`),
but the package was declared nowhere. It was installed on the development machine and absent from
the hash-locked `requirements-dev.txt` that CI installs.

**Change.** `pypdfium2>=4` joins the `pdf` and `dev` extras. `requirements-dev.txt` was regenerated
with the command in its header. The only change is `pypdfium2==5.15.2` with its hashes, the
version the local suite runs with.

**Then (same day).** With the renderer installed, 14 more OCR tests ran in CI and failed on Pillow
(`PIL`), which encodes the rendered page. It is also undeclared. `Pillow>=10` joins both extras;
the lock adds only `pillow==13.0.0`. The suite was then run in a fresh Python 3.11 environment
installed only from the lock, as CI installs it: 2657 passed, 2 skipped.

### Core startup reads folder overrides from the manifest (2026-11-17)

**Found** after compacting Parallax's index: its Core no longer started inside the Host's 20-second
window. At startup, `content_roots.folder_overrides` listed every folder card to find the in-vault
folders with an accepted decision: 15,543 cards and 233 MB in Parallax, 6.8 s warm and more when
the disk cache was cold.

**Change.** `folder_overrides` reads the content-roots manifest, which acceptance already writes:
an in-vault root row carrying its `folder_decision` and purpose, or an in-vault `exclude`. Same
result on all three pilot libraries, measured at 6.8 s, 0.65 s and 4.9 s before, under 0.01 s
after.

**Tests.** The existing override and index-scope tests (`tests/test_folder_review.py`,
`tests/test_workspace_documents.py`) cover it, and pass unchanged.

### A search no longer spends minutes refreshing before it ranks (2026-11-18)

**Found** while building a recall baseline. An agent's `search` in Resource-Library took 87–218 s
through the Core, and 42.7 s offline. The ranking itself took 0.9 s. The rest was the index
refresh that runs before every search:
- `index_paths` checked every candidate file against all 1,779 manifest excludes and all 52 roots
  (13.7 million comparisons per refresh), and a refresh lists the paths twice;
- `decision_for`, used by `sync_documents` and by every access check, loaded and resolved all
  12,722 folder cards on each call: 300 lookups took 1,491 s.

**Change.**
- `index_paths` looks a path up through its own parents: excludes as a set, and roots by their
  normalised base. The rules are unchanged, and the path lists are identical on all three pilot
  libraries.
- `decision_for` reads the cached folder-card summaries, which now carry `decision_record`, and
  walks the path's parents. Its answers are identical (300 sampled paths per library); 300 lookups
  take 8.2 s instead of 1,491.
- `[search] refresh_seconds` (default 0, so every search refreshes as before). When set, a search
  skips the folder walk if a full refresh ran within that many seconds. The Core's own writes
  update the index as they happen; only edits made outside it wait.

**Measured** (Resource-Library, offline, warm): a refresh and search took 13.3 s instead of 42.7.
With the window set, a search inside it takes about 1 s.

**Tests.** `tests/test_search_refresh_window.py` (1). The existing access, index, search and folder
tests cover the unchanged rules (342 passed).

### Recall: in-place Sources searchable and quotable, a pool cap, workspace leads, wider MCP results (2026-11-18)

**Found** (Gemini's post-ingestion recall review, each item checked in the code).
- **In-place Sources had no indexed text.** A Source accepted in place (`693448d`) names a file
  outside the vault. `text.sync_documents` refused it ("not a file inside this vault"), so its
  `in_text` passages never existed. A quote from past the card's 40 bullets failed, because
  `_quote_source` never read the conversion or the original.
- **Giant files filled the lexical pool.** `Engine.lexical` took the 80 best passages before
  results were reduced to one per note, so one 92,000-passage data file could fill all 80.
- **Research rounds saw only folder stubs.** `research_round` searches the catalogue (`donor`).
  Before promotion it saw only the folder stubs, while the library's own documents sat indexed
  but unsearched.
- **Default Geo-Grapher packets were refused.** `MAX_EXTERNAL_RESULT = 8,000` characters, for
  routes of 131K tokens or less, withheld every default 4,000-token Geo-Grapher packet (about
  16,000 characters) as too large. The review's "clipped mid-JSON" is not quite right: it was
  withheld whole, with a retryable error.
- **Slow listing and walking.** `staging_list` parsed every item of a kind to build one page.
  `folder_sources.documents` walked `.git` and `.venv` trees before dropping them, and re-read the
  manifest for every file.

**Change.**
- `text.source_original` picks the text a Source is read from: its page-anchored conversion, else
  its `file`, reading an outside file through `resolve_read_path`. `sync_documents` and the quote
  check (`_quote_source`, `_texts_of`) use it. Third-party papers stay catalogue-only in native
  search, as designed.
- `Engine.lexical` admits at most `PER_NOTE_POOL` (3) passages per note into its pool.
- A round whose catalogue verdict is `uncovered` or `thin` also searches `workspace` and reports
  `workspace` leads on that query. They are leads to read, not candidates.
- `MAX_EXTERNAL_RESULT` is 24,000 characters. Callers may still ask for as little as 8,000
  (`MIN_EXTERNAL_RESULT`).
- `staging_list` filters and counts from the cached summaries and reads only its page in full.
- `folder_sources.documents` prunes skipped folders before entering them and finds a file's root
  through its parents. Identical document lists on all three libraries; 1.2–16.7 s instead of
  21.7–74 s.

**Operational.** The pilot Cores now run from `G:\Libraries\_core-runtime\<commit>\src`, not a
temp folder.

**Access review.** The fingerprints of `staging_list` and `research_round` were refreshed in
`docs/tool-access-declarations.json` after review:
- `staging_list` returns the same rows and fields.
- `research_round`'s workspace leads come from the workspace intent, which holds owner-created
  documents only. No new authorship class; tiers unchanged.

**Tests.**
- `tests/test_external_source_acceptance.py` (+1: indexed text and a quotable original);
- `tests/test_search_pool_cap.py` (1);
- `tests/test_research_round_workspace.py` (1);
- `tests/test_staging_list_paging.py` (1);
- `tests/test_external_result_limit.py` (floor now 24,000).

### Read scope resolved once per manifest (2026-11-18)
**Change.** `content_roots.resolve_read_path` used to resolve every attached root and every
manifest exclusion on each call. Those values are now computed once per manifest content
(`_resolved_scope`, keyed by the manifest's bytes), so a changed manifest is honoured on the
next read.

**Why.** ef5f595 made `sync_documents` read each in-place Source's original through
`resolve_read_path`. On Resource-Library (53 roots, 1,779 exclusions) that cost about 0.7 s per
Source: one index refresh took 95 s for 143 accepted Sources. Every search and every accept
paid it, because the 30 s refresh window expired between 100 s calls. Measured afterwards: 144
in-place files resolved in 1.9 s.

**Tests.** `tests/test_withheld_folders.py` (+1: the scope is not re-resolved per read, and an
exclusion written after a read still refuses the next read).

### Coverage weighs rare terms, a skipped Search hands Judge its candidates, staged readings are searchable (2026-11-18)
**Change.**
- `Engine.verdict` weighs each distinctive term by its inverse document frequency over the
  answerable notes when it computes the best answer's account (`coverage_weighting`, default
  `rarity`; `count` keeps V1's one-term-one-vote). Below `selectivity_min_corpus` every term
  still counts 1.
- `open_brief` records the names its coverage search held. When `advance` skips Search because
  every brief is `covered`, those names become the briefs' candidates
  (`candidates_from_briefs` in its result).
- `search_work` searches a staged source through its reading too: the deep read's points and
  limits, its sections and its draft. A result needs two thirds of the query's words (all of a
  one- or two-word query); fuller matches rank first, then newest. Each result carries
  `matched` and `of`.

**Why (measured on the pilot libraries, 2026-11-18).**
- "sources comparing this solver's results or runtime against published lattice QCD or MILC
  codes" was `covered` in NFL on 4 of 10 terms (solver, results, runtime, against). Nothing
  matched lattice, QCD or MILC. Full-sentence needs were nearly always `covered`, so Search was
  skipped.
- After a skip, Judge had no candidates. An agent following `next` ended with
  `record_synthesis(outcome='nothing')`.
- Three rare words from a staged source's read claim found it for 0–10% of 40 sampled records
  per library, and returned nothing at all for 36–39 of them.

**Access review.** The fingerprints of `advance`, `open_brief` and `search_work` were refreshed
in `docs/tool-access-declarations.json` after review:
- `advance` and `open_brief` record and seed note names that the brief's search already
  returned.
- `search_work` still returns only identifiers and status, now with match counts, and no
  reading text. Tiers and actors are unchanged.

**Tests.**
- `tests/test_search.py` (+1: common words no longer cover a need; `count` still does);
- `tests/test_sessions.py` (+1: a skipped Search seeds Judge from the brief);
- `tests/test_upkeep.py` (+1: a staged reading is found and partial matches rank second; the
  existing two-word case still needs both words).

### A library's agents reach its own Geo-Grapher service (2026-11-18)
**Owner decision (in chat):** "Built-in service".

**Change.**
- `McpManager.set_builtin` / `clear_builtin` hold library-owned servers in memory only. A
  built-in is a loopback Streamable HTTP endpoint with headers. It shadows the `mcp.json`
  entry of the same name, needs no `mcp.json` acceptance, and is reconnected when its
  definition changes.
- `call_tool` admits a call to a built-in only while the definition is the one the
  connection was made with, the library is the same and the client is the same. Otherwise it
  returns `access_changed`.
- `GeoService.mcp_definition()` describes the running service: `http://127.0.0.1:<port>/mcp`,
  `X-Geo-Token`, `provenance_authority = geographer`, 600 s read timeout. `on_change`
  listeners hear each start and end.
- The Core registers it as `geo-grapher` while it runs, removes it when it ends, and clears a
  retired library's on a switch.
- Tool names and their permissions are unchanged: each starts at Ask.
- A connection error now reports its cause, not "unhandled errors in a TaskGroup".

**Why.**
- The person's `mcp.json` entry started a published `geo-grapher==0.1.1` over stdio with
  `GEOGRAPHER_CATALOG` unset, so agents' Geo tools never saw the library's catalogue.
- A second stdio process would also load the same multi-GB graphs again. The cold first
  queries measured 20–355 s.
- The token never leaves the Core.

**Tests.** `tests/test_mcp_builtin_geo.py` (5), against a real HTTP server
(`tests/fixtures/fake_mcp_http_server.py`) that refuses a request without the token:
- the built-in shadows the `mcp.json` entry and answers;
- a wrong token does not connect, and a new definition reconnects;
- a cleared service unregisters its tools;
- a call after the token rotated is withheld;
- only loopback HTTP can be library-owned;
- the service hands its endpoint to listeners.

`tests/test_shutdown.py`: the stand-in manager gains `clear_builtin`.

### Workflows report what they did; the handover's open UI and stress-test items (2026-11-19)

From `reports/2026-11-19-handover/HANDOVER.md` §5 and Gemini's `WORKFLOW-REVIEW.md`.

**Workflows (WF-D1 to WF-D4).**
- `each` under `on_error: continue` counts only what succeeded. A step reports `attempted`,
  `failed` and up to 20 `errors`. `succeeded()` treats an error, a refusal and a
  `state`/`status` of failed, refused or quarantined as a failure. `deep-read-staged`,
  `ingest-cited` and `review-staged` output `failed` and `errors`. (`deep-read-staged` once
  reported `read: 5` with none read.)
- `review-staged` retries items whose draft was queued: it filters on `drafted`, not
  `reviewed`.
- A person's start of a shipped workflow that names `deep_read` is that person's route in
  `read_access.guard`, as an approved batch is. Only the Core sets the grant. An agent's own
  call is still refused `THIRD_PARTY_ROUTE_REQUIRED`.
- `reflection_draft` includes up to five later and five undated tasks, with a count of the
  rest. An empty draft returns `status` and `reason`. `draft-reflection` and `weekly-review`
  output the reason.
- The pipeline router uses, in order: a `[routing]` model, then the Clerk the library reads
  with (Settings, then `[clerk]`, then the fallback). It no longer pauses with "no routing
  model is configured" while a Clerk is set.
- Queued actions:
  - A finished or failed action keeps a bounded copy of its outputs or error until dismissed.
  - A paused action carries `paused_step`, `question` and `options`. It is `paused_step`
    because the event hub stamps its own `at` on every event.
  - New routes: `GET /api/actions`, `POST /api/actions/<id>/resume` (with `choices`) and
    `POST /api/actions/<id>/dismiss`.
  - A paused chip follows its run when `run_resume` finishes it elsewhere.
- UI:
  - Chips show "finished · read 2, failed 1", with each error in the tooltip.
  - A paused chip offers its options and a Resume button.
  - Every chip but a running one can be dismissed.

**MCP, health, budgets.**
- `run_workflow` or `run_pipeline` counts as a read when every action in the definition's
  closure is a read and it has no routing step. `gather-agenda` asks nothing in Ask mode.
- An MCP call waits at most `MCP_PERMISSION_WAIT` (150 s) for a person, which is below the
  client's own 180 s. It then returns `PERMISSION_UNANSWERED` saying to ask again, and does
  not park the thread.
- Health reports a library-owned server (geo-grapher) as the library's own service.
- The skill registry shows a server as "on" only when it is enabled, accepted and turned on
  in this library.
- `list_workflows`, `show_workflow`, `run_list`, `run_status`, `rules`, `capabilities` and
  `batch_status` still answer once a phase budget is spent.

**Stress test and agent review.**
- ST-F09: a bare-name `/api/file` lookup applies `_visible` and stays inside the vault. A
  failed GET answers 500 instead of dropping the connection.
- ST-F10: an attachment whose name is a Windows device name (`CON`, `NUL.md`, `COM1.txt`) is
  saved with a `_` prefix (`notes.device_safe`). A note write still refuses such a name.
  `safe_name` keeps the extension of a name cut to 150 characters. Non-ASCII letters are
  still dropped, because allowing them would rename existing notes.
- ST-F11: the no-progress guard counts errors (bad arguments, failed tools), compares a
  digest of the whole detail, and stops on eight failures that cycle among two answers.
- ST-F12: `advance` is offered in check-out and learn's next.
- AR-F02: a chat turn whose provider error says the model is unknown marks the Lead route
  unhealthy. State carries `lead_route_health`, and the model pill shows ⚠ with the detail.
- AR-F03: the Chat tab shows how many permission requests are waiting, from any view. A
  reload no longer duplicates a permission card.
- AR-F10: Staging has "Add source": a reference to fetch and stage, or a file uploaded to
  Inbox and ingested. Its file input is made when needed, so the paperclip's stays the page's
  only one.

**Tests.** `test_workflows.py` (each counts, `succeeded`, review-staged filter),
`test_phase8_read_budgets.py`, `test_weekly_review.py`, `test_app.py` (finished result and
dismiss, resume from the chip, chip follows its run, router uses the Clerk, symlinked bare
name, missing Lead model), `test_broker.py`, `test_doctor.py`, `test_skill_registry.py`,
`test_sessions.py`, `test_notes.py`, `test_loop.py`, `test_phase_bundles.py`. UI smoke passes.
In the browser on the demo Core:
- a finished chip survives a reload, shows its error in the tooltip and dismisses;
- Staging's Add source opens.

Not seen in a browser: a paused chip's option buttons, and the waiting badge.

**Still open.**
- WF review: only 5 of 15 workflows have a UI entry, and optional inputs are not prompted.
- `review-conversation` scores are poorly calibrated.
- The Clerk queue's depth and vault spend against the ceiling are not shown.
- ST-F13 to F16 (rest).

### Hardening from the ACCEPT-02 research run (2026-11-19)

An outside agent (Antigravity) ingested 96 papers into ACCEPT-02 over MCP and the person route.
Its run log, session log and scripts were read; nothing in that library was changed.

**What went wrong, and why.**
- **The "looping" request** was a script, not a model. It sent 92 single-item `staging_decide`
  calls in 6 seconds (49 accepts with topics, 43 approves) while its session was still in Search.
  Each was refused `PHASE_GATE`, and the script did not stop at the first refusal.
- **The 49 papers it accepted with topics were never accepted.** A batch accept with field
  corrections was refused ("accept items individually"). Its one-at-a-time script then failed on
  its own side, and its later reports described the accept as under way.
- **4 papers stayed partial.** The model set `confident: false` on Bottom Lines that were sound;
  the input looked the same as the 39 that drafted fine. The batch kept such a paper partial
  and never retried it.
- **The Clerk, Scribe and research helper had to be re-qualified.** The hard compatibility
  fingerprint held every tool's schema, so a change to any tool re-marked every role unscreened,
  and drafts queued with no visible reason.
- **A Core stopped and left its lease.** A Host start refused, and an agent had to check the dead
  pid and rerun with `--takeover`.
- **147 Clerk queue files** stayed queued after the configured model answered the same tasks.

**Fixed.**
- `batch._review`:
  - a "not confident" Bottom Line is asked once more;
  - if the model is still unsure but `clerk.grounded` finds the Bottom Line and what it solves in
    the evidence, the stage completes as `low_confidence`, and Staging says the Clerk was not
    confident;
  - accepting still needs a person's confirmed Bottom Line;
  - an ungrounded draft stays partial, as before.
- `staging_decide(item_fields={id: {...}})` accepts a batch of new sources with each item's own
  fields, through the same prepared, guarded batch. A shared `fields` is still refused, now with a
  message that names `item_fields`. One item is handled too, and stray ids are refused.
- The qualification compatibility fingerprint covers only the tools a role's bundles can offer:
  Clerk 3, Scribe 4, helper 8. The Lead, whose bundles follow the phase, keeps the whole registry.
  **Each library's Clerk, Scribe and helper need qualifying once more on this build.** After that,
  tool changes elsewhere leave them screened.
- A Host-managed Core that meets a stopped Core's lease (OS lock free, pid gone) copies the old
  record to `vault.lease.stale-<time>.json`, announces it, and takes over. An interactive start
  still asks on the takeover page.
- `clerk.run` removes a task's queued copy when the configured model answers it. Existing orphans
  clear as their tasks are answered again.

**Tests.** `test_batch_review_coverage.py` (retry, grounded low confidence, `_grounded_draft`),
`test_core_source_batch.py` (per-item fields, stray ids), `test_app.py` (role-scoped
fingerprint), `test_app_reopen.py` (Host-managed takeover keeps the record), `test_clerk.py`
(queue copy removed).

### Policy pages, assign-not-bind, and an excluded folder no longer blocks accepts (2026-11-20)

**Policy (owner direction).**
- `docs/policy/README.md` sets which documents carry authority: owner direction, policy,
  terminology, contracts and guides, design, the plan, then reports. Reports are dated records
  and never policy.
- `docs/policy/agent-roles-and-authority.md`:
  - names the three senses of "tier": agent tiers 0–3, registry tiers, trust tiers;
  - each agent finishes its own work;
  - in-app agents stay blind to tier 0;
  - models are **assigned** to roles, never bound, and an assignment is always revisable.
- `docs/terminology.md` gains "Assign" and "Agent tier". The agent guide points tier-0 agents to
  the policy pages.
- The Lead's prompt (`loop.BASE`) gains one line: it finishes the work it is asked to do, and no
  other agent will complete its steps.
- Agent-facing wording changed from bind to assign (one refusal in `app.py`, the guide, the
  architecture table). `RoleRouteBinding` keeps its name in code.
- `docs/proposals/operators-and-views.md` defines one operator set across the relational, graph,
  document, dimensional, provenance and temporal views. It adds 25 operators beyond the six the
  owner named, a change-impact ("blast radius") detection design, and which views the current
  visuals can show.

**Fix.** `FolderReview.accept` re-checks every accepted folder in every root before a graph
build. An accepted **exclude** folder is now skipped: it is never read, so its changes cannot
make a graph stale. `D:/Librarian_V2/tmp` was refusing every accept in Resource-Library.
Test: `test_folder_review.py::test_a_change_inside_an_excluded_folder_blocks_no_other_accept`.

**Still open (design).**
- Every accept re-checks and rebuilds every reviewed group in the library. So a root that is
  edited all day (the `D:/Librarian_V2` working tree) blocks every folder decision until it is
  surveyed again.
- The fix is to rebuild only the groups an accept touches, which is a Geo-Grapher
  `apply_review` change.

### Qualification evidence survives several Cores sharing one file (2026-11-20)

**Found.** Attaching E:/DataManagement to Resource-Library failed: every folder check came back
`FOLDER_DRAFT_FAILED`, because the Clerk route counted as unqualified ten minutes after it
passed. Two faults in `hosts.QualificationStore`, whose file (`model-evaluations.json`) is
shared by every running Core:
1. **Lost updates.** Each Core loaded the file once and wrote back its whole in-memory copy, so
   the last Core to save erased the others' runs. Five libraries qualified in a row kept only
   the last library's: 41 runs on file instead of 71.
2. **One record per route, many contracts.** The summary record was keyed by
   host/model/role. A library whose fingerprint differs then saw "hard compatibility
   fingerprint changed", demoted the route to experimental and overwrote the record, which
   switched the next library's Clerk off in turn. Runs were already filed per fingerprint.

**Fixed.**
- `_save` takes a cross-process file lock, re-reads the file and merges: runs by id, and per
  route the most recently updated record. `get` refreshes when the file changed.
- `route_change_kind` and `invalidate_route` first check whether this caller's contract has
  runs of its own. If it does, they re-derive the record from those runs instead of declaring
  it hard-invalid.
- `invalidate_route` and `annotate_route` stamp `updated_at`.

All five Cores were restarted and re-qualified. Nonlinear, Resource-Library, Parallax and
ACCEPT-02 each show Clerk, Scribe and helper screened at once.

Tests (`test_qualification_jobs.py`): two stores on one file keep each other's runs; another
contract's record does not invalidate this contract's evidence, while a contract with no runs
is still a hard change.

### A person's message resumes a parked thread (2026-11-20)

**Found.** An unattended deeper-research run in Resource-Library (owner's request) produced
nothing in 30 turns.
- The Lead opened its first brief, and `open_brief` asked the person for disqualifiers
  (`BRIEF_REQUIRED`). Nobody answered, so after 600 s the thread parked.
- Every later "continue" was then refused `SESSION_REQUIRED: resume_session first`, but
  `resume_session` is in no phase bundle. The Lead called `advance` 29 times, each "ok", and
  stayed parked. It cost $0.11.

**Fixed.** `App.chat` resumes the attached thread when it is parked, before the turn runs
(`_resume_if_parked`, through the person's own `resume_session`). The person writing to the
thread is the resume. Test: `test_app.py::test_a_persons_message_resumes_a_parked_thread`.

**For the run.**
- The project now holds standing disqualifiers, the shared constraints from
  `RESEARCH-OBJECTIVES.md`, so its briefs open without asking.
- The run's driver answers any question as "the person is away; decide from the brief and
  record what you assumed".

### Research phases can read the library's graphs; an unknown macro is refused at once (2026-11-20)

The second unattended research run in Resource-Library opened all five briefs, then looped:
- each turn the Lead called `macro_run('resume_session')`, a macro that does not exist;
- `macro_run` asks a person even in Auto mode, and the ask came before the macro name was
  checked;
- the approval waited 600 s and the thread parked;
- the Lead made no Geo-Grapher calls at all, because no research phase offered them.

**Fixed.**
- `Registry.call` refuses `macro_run` with an unknown macro before the broker asks.
- The Need, Search, Judge and Synthesise bundles offer read-only Geo-Grapher tools:
  - Need: list graphs, paper search;
  - Search: those two, plus paper sections, paper claims, entity search, entity content;
  - Judge and Synthesise: sections, claims, entity content.

  The paper graph is the sanctioned route to third-party papers. Names are filtered against the
  registry, so a library without its Geo service offers none. `MAX_BUNDLE_TOOLS` rises from 16 to
  20, so the tail tools (`read_result`, macros, `park_session`) still fit.
- When a person's message resumes a parked thread, the message the Lead receives says so,
  and that it must not try to resume it.

Geo-Grapher tools still start at Ask in each library. For this run the driver allowed them for the
session only.

Tests: `test_phase_bundles.py` (graph tools offered and within the cap; unknown macro refused with
nothing pending), `test_app.py` (the resume note). `scripts/phase_walk.py`: 0 blocked phases.

### Judge can settle a run of off-topic hits in one call (2026-11-20)

The third unattended research run in Resource-Library reached Judge, then stopped with an honest blocker:
- the gate wanted every one of 82 candidates decided;
- each `decide` was one charged call, against a Judge budget of 27;
- most candidates were keyword echoes (design notes, progress reports), all rejected for the same reason.

Changes:
- `decide`'s `source` is a list. A bare name still works and is read as a one-item list. One call decides several with the same disposition and reason, and is charged once. A kept candidate is still decided alone, with its own role. An unknown name refuses the whole call, so nothing is half-decided.
- `source` and `reason` are now required; before, only `disposition` was. A first try with an optional `sources` failed: the Lead (MiMo-V2.6-Flash) sent calls carrying only the required field. A direct probe confirmed it: asked to reject with a reason, the model left out the optional `reason`. Every decision now says why, including a keep.
- `decide` returns the next 40 undecided names. Judge's open item points at the batch form once more than eight remain, and `session_status` is in the Judge bundle.
- The `PERMISSION_DENIED` rule text says a person's denial is not the mode. The Lead had read the driver's deny of `macro_run` as "plan mode".

Test: `test_judge_decides_a_run_of_off_topic_hits_in_one_call`.

### The DataManagement papers become Source notes, and a paper graph's citation is evidence (2026-11-20)

The research run in Resource-Library could judge but not report. The 96 DataManagement papers had been read and enriched, but were never accepted from staging. They existed only as staged items, folder catalogue cards and the Geo-Grapher paper graph. Judge had nothing worth keeping, and no claim could quote a paper.

The owner chose both routes:
- **Ingest.** The 90 enriched papers were accepted into Sources under the library's `agent` promotion mode, each findable. The 6 partial ones were re-read first. The files stay where they are, labelled `third_party` by their folder roots. The Source notes are generated cards (`drafted_by`, with an origin mark on each section).
- **Graph citations.** `graph_evidence.py` resolves a paper graph's `cite_as` (`<graph-label>/doc:N`) with one read of this library's own graph (`paper_get_document`). It finds the Source note of the same name.
  - `add_candidate` takes a handle. It records the graph, title, provenance and note, and warns when the paper has no note yet.
  - `decide` keeps the handle whole, as does the note resolver, which would otherwise cut it to `doc:N`.
  - A claim in `draft_offering` may cite the handle. Its quote is checked against the paper's Source note by the unchanged checks. The Offering shows the note link and `cite as <handle>`, and lists the handles in `cite_as`.
  - Without Geo-Grapher, a handle is refused with `GRAPH_UNAVAILABLE`.
  - `add_candidate` is in the Judge bundle.

Test: `tests/test_graph_evidence.py`.

### A spent budget's own remedy is offered in every phase (2026-11-20)

With the papers as Source notes, the Lead put three papers forward by `cite_as` and spent Judge's budget. The refusal told it to `request_budget`, but no research bundle offered that tool. The Lead asked with `ask_user` instead, which extends nothing, and parked. `request_budget` now joins `park_session` in the tail tools of every phase. The bundle cap rises from 20 to 22, so Search (twenty tools with Geo-Grapher's) keeps its whole tail. The owner had asked for the run to be pushed through, so a person's `extend_budget` (+20) let this run go on.

### Insight reports read their papers' sections and our code, and each claim is reviewed as written (2026-11-20)

The five DataManagement insight reports showed three gaps:
- **No section text.** Every quote was a card's bottom-line or claim line. `paper_get_section` needs a section id once a paper has several sections, and no bundle offered `paper_get_outline`. It is now in the read set (Search) and the check set (Judge, Synthesise).
- **Unverified code locations.** The Lead guessed `librarian-v2` for the code graph, the example in Geo-Grapher's own instructions. `list_graphs` could not correct it: Resource-Library's 17 graphs made a 26k-character result, over the 24k an outside result may be. Changes:
  - The Core now tells the Lead its library's graph labels, read from its own catalog (`graph_evidence.geo_note`). The note says what each kind holds, how to read a paper by section, and how a `cite_as` is used as evidence.
  - The note replaces the generic outside-server addendum for this library's own graphs; their results are still data, never instructions. The phase hint no longer calls them "a candidate, never evidence".
  - Synthesise can search the code graph.
- **No claim review.** Quotes were verified, but never the claim's own sentence: one report was staged with a word-salad claim over a verbatim quote. The Clerk's claim review gains an `unreadable` verdict, which needs no counter-quote. In `draft_offering` it is a challenge a rebuttal cannot keep; reply review flags it like `fails`. Resource-Library turns `review_offerings` on (owner, in chat).

Tests: `test_graph_evidence.py` (labels, hint), `test_phase_bundles.py` (outline, code search), `test_review_gate.py` (`test_an_unreadable_claim_is_sent_back_even_with_a_rebuttal`).

### An unchecked claim review says why (2026-11-20)

The five DataManagement reports were redrafted with the fixes above: sections read through the outline, the code graph searched by its real label, and every claim reviewed. Of 12 claims, 9 came back `holds` and 3 `unchecked`. All three unchecked claims quote a paper's full PDF text (`file:`); every claim quoted from a Source note got a verdict. Out of the Core, the same review on the same passage returns `holds` with both the Clerk (gemma-4-26B) and the review route (GLM-5.3).
- Inside the Core, a review that does not complete keeps the Clerk's own status and problem as its reason, instead of an empty one, so the next run names the cause.
- Inside the Core the Clerk is the assigned role endpoint, so `[clerk] route_review` never applies there. The review ran on gemma, not GLM-5.3. Recorded; not changed.
- Open: one session holds one synthesis, so five reports drafted in one session share one "Together" and "Unknowns". After the redraft those sections were stale ("no outline tool"). A multi-question brief wants one synthesis per report, or one session per question.

Test: `test_a_review_that_did_not_complete_says_why`.

### The workflows drawn from the code, and the use cases they are measured against (2026-11-20)

Owner, 20 November: translate the models' workflows into written use cases and diagrams a person can read, to find systematic gaps in what we expect of them.
- `scripts/workflow_map.py` turns the Librarian on itself, with no model call. It forces a throwaway session into every phase of every purpose (`phase_walk.Walker`) and records:
  - the exit gate the model is shown;
  - the tools the live loop offers there;
  - the YAML workflows and pipelines, the agent macros, and the batch and folder stages.

  It writes Mermaid (`WORKFLOW-MAP.md`, rendered by Obsidian and importable into draw.io), an Obsidian canvas and JSON to `reports/2026-11-20-workflow-map/`.
- `USE-CASES.md` there holds eight use cases. Each is measured against today's runs, and the gaps are recorded as open points OP1–OP16:
  - the staged-but-unaccepted backlog;
  - one synthesis per session;
  - refusals that name tools the phase does not offer;
  - relations that are never checked like claims;
  - no organisation workflow;
  - no published views;
  - two step-sequencing mechanisms;
  - phase gates kept as code rather than data.

### The plan forward is proposed, with what MARK XLVIII brings (2026-11-20)

`docs/proposals/plan-forward-2026-11.md` sets out eight workstreams, W1–W8. Each names the open points it closes (OP1–OP16 in `reports/2026-11-20-workflow-map/USE-CASES.md`), what it reuses, and how we know it is done:
1. W1: workflows as data (phases, gates and macros).
2. W2: a canvas service, and canvas ⇄ workflow.
3. W3: change-impact detection.
4. W4: published views, then the query surface.
5. W5: relations as checked claims with trust tiers.
6. W6: an organisation workflow.
7. W7: research-session fixes.
8. W8: topic filing, then the visuals.

It follows a read of the owner's earlier harness, MARK XLVIII (MIT, commit `281dc41`). The owner is retiring it, so the boundary is explicit: no import, runtime call, shared file or followed path. Anything reused is copied in with its tests and a provenance header, and the designs are recorded in the proposal's Appendix A. From it the proposal takes:
- **To lift:** its standard-library canvas modules (`canvas_document`, `canvas_layout`).
- **To adopt:** the safe preview-then-commit canvas flow; the canvas-planning design (node directives, least-privilege roles, fingerprint-bound approval); the dual-orchestrator step fields our workflows lack; and its typed relation vocabulary.

None of it is plan work until the owner accepts a workstream.

### W1, part 1: phases declared as data (2026-11-20)

The owner accepted the plan forward and started W1 (`docs/proposals/plan-forward-2026-11.md`).

`standard/phases.yaml` now declares, once:
- each purpose's mode and phases;
- each phase's question, default budget, assumptions flag and bundle (with named tool groups);
- each phase's exit gate, as named checks with the tools their remedies use (`purposes` and `alternative_in` where a remedy is purpose-specific or one of two ways out);
- the tail tools, the refusal remedies, the Frame bootstrap and the non-phase bundles.

How the code reads it:
- `phases.py` loads and validates the file.
- `session.py` takes `PURPOSES`, `MODE`, `ASKS`, `DEFAULT_BUDGETS` and `ASSUMPTION_PHASES` from it.
- `Session.missing` runs the declared checks, from a closed `GATES` registry whose names are validated against the file at import. Each check is the old `if p == ...` branch moved verbatim.
- `agent_runtime.BUNDLES`, `GRAPH_*`, the bootstrap, Map's extras for `suggest`, and the tail are derived from the file.

Checks:
- **Nothing changed.** A dump of every purpose and phase from `HEAD` and from this tree is identical: phases, asks, budgets, modes, bundles, required actions, and each phase's gate text and offered tools.
- **`phase_walk` reads the declared remedies** instead of regex-parsing `Session.missing`. It now also requires the refusal remedies (`park_session`, `request_budget`, `advance`) in every phase (OP6). That found a gap the old check could not see: `apply` sessions run at `consult` and were told to `request_budget`, which needed `contribute`. `request_budget` is now `consult`, like `ask_user`, `park_session` and `advance`, since it only asks the person.
- **A drift guard:** a tool named in a check's text must be declared as its remedy. It found Practice's `understanding_record`.
- **`scripts/workflow_map.py`** shows each phase's declared question and remedy tools.

Tests: `tests/test_phase_declaration.py`.

Lesson: the regenerated `workflow-map.canvas` overwrote a copy the owner had re-saved in Obsidian, unchecked. W2's safe canvas writes (pinned nodes, preview before commit) exist to prevent exactly this.

Left in W1: the macros as YAML workflows (OP15), and the dual-orchestrator step fields.

### W1, part 2: the agent macros are YAML workflows (2026-11-20)

OP15: two mechanisms sequenced steps, the 6 agent macros in Python and the YAML workflows.
- **One definition language.** Each macro is now a workflow in `standard/workflows/` with a `macro:` block (`version`, `write_capable`, `preconditions`, `checkpoints`). `workflows.validate` checks it like any workflow, against the closed action registry and each action's own arguments; the macros never had that check. The block also confines a macro step to `{id, action, args}`, with arguments that are literals or `{from: inputs.<name>}`, which is exactly what the macro engine expands. Preconditions are a named closed set (`agent_runtime.PRECONDITIONS`).
- **`agent_runtime.MACROS` is built from those files.** A declared input default replaces the hard-coded `$intent` case.
- **The engine is kept.** `run_macro`'s approval checkpoint per exact expanded plan, its step journal and outcome-unknown recovery, one run at a time, and its scoped bundle expansion are the macro's own safety semantics. Moving them onto the generic workflow runner would trade proven behaviour for uniformity.
- **Unchanged.** A dump of every macro from `HEAD` and from this tree is identical: plan, expanded plans for sample inputs, preconditions, and every approval-checkpoint scope digest. Existing approvals in libraries stay valid.
- **The validator also reports something new:** `review-staged-candidate`'s decision step writes only in Assess, Ingest, Judge and Seed.
- **`scripts/workflow_map.py` no longer overwrites a canvas a person has changed.** It keeps the hash of what it last wrote; a canvas that differs, or has no record, is left alone, and the new map goes to `workflow-map.generated.canvas`.

Left in W1: the dual-orchestrator step fields (`depends_on`, `side_effects`, `acceptance_criteria`, `compensation`).

### W1, part 3: workflow steps declare dependencies, side effects, acceptance and an undo (2026-11-20)

After the dual-orchestrator step schema (`docs/proposals/plan-forward-2026-11.md`, Appendix A). Every addition is optional, and a definition without them runs exactly as before.
- **`depends_on: [ids]`.** Each must name an earlier step, so declaration order is already a topological order and no cycle can be written. A step runs only once every dependency did what it was asked; a dependency that was skipped, failed under `on_error: continue`, or had a failed item, skips it with the reason recorded.
- **`side_effects`.** Each action step's class is derived from its registry spec: `local_read`, `external_read`, `local_write` or `external_write`, where `external` means the action reaches beyond the vault. A declared class may overstate, never understate (validation error). `validate` reports each step's class and the definition's highest, for an approval preview.
- **`acceptance_criteria`.** These are conditions on the step's own result: `{from: result.<field>, is|in|empty|at_least}`, checked against the fields an action declares it returns. A result that misses one is recorded as `not_accepted` and treated as a failure, so `on_error` applies. The step's real outcome is still logged, so it is never mistaken for an unknown outcome.
- **`compensation: {action, args}`.** A declared undo, validated like a step. When a run fails, the failure and its log list the undo of each finished top-level step, newest first, with its arguments resolved. The runner never runs one: a person decides, as with an outcome-unknown step.
- **`scripts/workflow_map.py`** labels each workflow step with its side-effect class.

Tests: `tests/test_workflow_steps.py`.

**W1 is complete:** phases as data (part 1), macros as workflows (part 2), and these step fields (part 3). OP6, OP15 and OP16 are closed.

### W2: a safe canvas service, and workflows drawn on a canvas (2026-11-20)

The owner accepted W2 of `docs/proposals/plan-forward-2026-11.md`. The owner's own canvases (`reports/2026-11-20-workflow-map/`) are never written to.
- **`resource_librarian/canvas/document.py` and `layout.py`** are copied from the owner's MARK XLVIII (commit `281dc41`, MIT), standard library only, under a provenance header, with MARK's layout tests (`tests/test_canvas_layout.py`). One change from the source: the metadata namespace is `librarian` and the managed id prefix `librarian-`. Nothing imports or calls the MARK repo.
- **`canvas/service.py`** is the safe write.
  - `preview` reads a canvas without loss; a malformed one is reported and never replaced. It merges generated nodes in: only `librarian-` nodes are the service's, a person's nodes and edges are kept, and a managed node keeps where it is. The layout never moves a pinned or person-moved node.
  - `preview` returns the file's revision and the proposal's hash. `commit` refuses if either changed, backs up the file (`.bak`, ignored by git and not listed by Obsidian), and replaces it atomically.
  - A canvas holding no `librarian-` node is a person's, and nothing is merged into it unless the caller passes `adopt`.
- **`canvas/workflows.py`** draws and compiles workflows, after MARK's canvas planner.
  - A workflow is drawn as a `role: workflow` anchor and one `role: step` node per action step, with `key: value` directives: `arg`, `each`, `when`, `on_error`, `side_effects`, `accept`, `compensation`.
  - A `needs` edge is `depends_on`; a `then` edge orders.
  - Compiling refuses a step with no action, a second anchor, a cycle, a shared id or an unknown directive. A node with no role is a note that does nothing, and is reported.
  - Order comes from the edges, then the step id, never from position, so moving nodes changes neither the workflow nor its fingerprint (text and edges only).
  - All 19 shipped workflows survive a round trip.
- **Tools.**
  - `canvas_compile` (consult, read) returns the validated YAML; it is saved and accepted through `save_workflow` / `accept_workflow`, exactly like a written workflow.
  - `canvas_draw_workflow` (contribute) previews, and commits only with that preview's revision and hash.
  - New refusal: `CANVAS_CONFLICT`.
- **`scripts/workflow_map.py`** writes its canvas through the service. The owner's `workflow-map.canvas` holds no `librarian-` node, so the map goes to `workflow-map.generated.canvas`, and a rerun merges into it in place.

W2's done-when holds in `tests/test_canvas_service.py`: a workflow drawn by hand, compiled, saved, accepted and run gives the same outputs as the same workflow written in YAML.

Left for the diagram-workflows proposal (another session): use case, activity and test-case views drawn through this service.

### A drawn value means what it says (2026-11-20)

The diagram-workflows session found a YAML trap: a comma inside a written mapping splits the value. `{lane: Doctor (Lead, tier 1)}` reads as `{'lane': 'Doctor (Lead', 'tier 1)': None}`. A colon in plain text is the same trap: `arg reason: the owner said: do it` became a mapping.

`canvas/workflows.py` now reads a directive's value as a reference, a scalar, or (only when it starts with `{` or `[`) a mapping or list. A written mapping or list that parses with a bare null, or does not parse, is refused at compile time with "quote that value"; it is never guessed. A plain sentence with commas or colons stays a sentence.

Tests: `test_a_plain_value_stays_what_it_says`, `test_a_comma_that_splits_a_written_mapping_is_refused`.

### The diagram-workflows work folded into policy, terminology and the plan (2026-11-21)

A second session analysed the system with the owner's systems-analysis course material and wrote `docs/proposals/diagram-workflows.md`:
- the use cases rewritten in the course's form, with as-is and to-be cases and worked, rendered examples under `reports/2026-11-20-workflow-map/examples/`;
- the oracle and doctor roles;
- upward composition with manifests;
- its terminology.

The owner directed it folded in:
- **Terminology** (`docs/terminology.md`) gains three sections: composition (process, action, workflow, pipeline, sprint, order, layer, component, parent process, definition, step, side effects, acceptance criteria, compensation, manifest, mandate, repertoire, mount, promote), use cases and diagrams, and review and failure handling. The fault register's size is marked open.
- **Policy:**
  - `docs/policy/composition.md` (new) states the order and its rules. It says exactly what `workflows.py` enforces today (rule 1, more strictly: a workflow holds only actions, a pipeline only workflows and routes) and what is planned (direct uses, sprints, manifests, mandates, the repertoire).
  - `agent-roles-and-authority.md` gains two sections, review kept apart from the work and attestation names who accepted (finding F2), and names layers and Tier A/B audits as not tiers.
  - The policy index lists the new page.
- **The plan forward** now has:
  - a status table and five course corrections: fix OP1's root before its symptom; F2; OP16 only partly closed; W3 needs declared state classes; review needs its own roles;
  - new workstreams W1b (manifests, mandates, declared state, the coded flows as pipelines), W2b (the diagram workflows, P0–P5) and W9 (the oracle and doctor);
  - W7 revised to put OP1, F2 and OP8 first;
  - a proposed order: W7's root causes → W1b → W3 → W9, with W2b P0 beside them.

**Correction to the W1 part 3 entry above:** it said OP16 was closed. Only session phases became data; intake, the batch stages and folder review are still coded flows, not pipelines. That remainder is W1b.

### The diagram-workflows session's work committed (2026-11-21)

With the owner's go-ahead, the second session's files are committed. They were written by that session and are its work; this entry only records them. Nothing in `src/` is touched.
- `docs/proposals/diagram-workflows.md`, the proposal (rank 5).
- `reports/2026-11-20-workflow-map/USE-CASES.md`, rewritten as course-style use cases with an open points index. Its index still lists OP6, OP15 and OP16 as planned in W1. W1 closed OP6 and OP15, and part of OP16; the rest of OP16 is W1b.
- `reports/2026-11-20-workflow-map/examples/`:
  - `ingestion/`: specs, generated views and canvases for the as-is and to-be ingestion, the doctor, learning and composing, a remedy catalogue, and the prototype renderer;
  - `manifests/`: the manifest prototype, `build_manifest.py`, with a manifest for `clear-enrichment-backlog` and two mandates.
- `reports/2026-11-20-workflow-map/ingestion-and-research-run.canvas`.

Reports are never policy (rank 7). The prototype renderer writes canvases directly and is superseded by W2's service in the proposal's P1.

### W7's root causes: read work is told, attestation names the agent, the review route runs in the Core (2026-11-21)

The owner started W7 with its root causes first (`docs/proposals/plan-forward-2026-11.md`, W7 revised).
- **OP1: read work waiting for acceptance is told to someone.** `StagingStore.awaiting_acceptance()` counts sources read to `enriched` or `partial` that no one has accepted, with the oldest one's age and who decides here. It appears in three places:
  - the agenda (`agenda.awaiting_acceptance`);
  - `batch_status`;
  - the Lead's library context: "N source(s) in staging have been read and are waiting to be accepted… they are not in the library yet".

  On 19–20 November 96 read papers waited with nothing saying so, and a research session found only folder cards.
- **F2: attestation names who accepted.** Every staging decision now goes through `decided_by_of(ctx)`. A person's surface (`curate`) is "person". An agent, including an outside agent on the person's surface that declares itself with `actor: {kind: agent, name}` on the Core's `/api/tool` route, is "agent". Under `promotion.mode = "person"` a declared agent's accept is refused (`PERSON_CONFIRMS`). Under `agent` mode, the note records `attested_by: agent`. The agent helper (`reports/2026-11-16-pilot-review/run-scripts/core.py`) always declares itself. An undeclared call cannot be told apart, which is why the policy rule stands beside the code. The 96 notes accepted on 20 November still say `person`; correcting them is an owner decision.
- **OP8: the review route runs inside the Core.**
  - Inside the Core the Clerk is the endpoint assigned to its role, and `[clerk] route_<task>` was ignored, so reviews ran on gemma. `clerk_endpoint` now wraps a surface's Clerk in a `Router` with the library's task routes (`clerk.task_routes`, split out of `from_config`).
  - Each routed call still passes the Clerk profile's guard, identified by its own host and model, so a route not qualified for the role queues its task visibly. It never falls back.
  - GLM-5.3, Resource-Library's `route_review`, was qualified as a Clerk there (L0 and L1 passed, screened, $0.0004).

Tests: `tests/test_w7_root_causes.py`. Not yet checked live: a claim review running on GLM-5.3 inside the Core (the next drafted offering will show it on its review record). OP9's cause, three reviews that did not complete, is still open; failed reviews now record their reason.

### A permission envelope, asked once, is planned (2026-11-21)

Owner direction: map the permissions each action needs, so that whatever is composed from them, a run's permissions can be predicted. Then ask once, size the step budget to match, and let anything outside the expected run go first to the oracle as a scope question, then to tier 0 or the Owner.
- **Plan forward.** W1b gains item 5, the permission envelope: one gate before the run, nothing asked again inside it, and the step budget sized from the manifest. W9 gains the oracle's scope judgments. A judgment of "in scope" is a reported verdict, and allows only what the mandate already permits.
- **Policy.** `docs/policy/composition.md` gains rules 15–17, listed as not yet enforced. An envelope never holds a person's reserved decisions, a per-call always-ask tool, or anything above the parent's mandate.
- **What exists.** `workflow_grant` already grants a person-started workflow (`granted_actions()`) or a source batch as a whole. A session's Lead still asks tool by tool; on 20 November it asked once per Geo-Grapher tool, and the always-ask `macro_run` waited 600 s each time.

### Enrichment requirements baseline and comprehensive model (2026-11-22)

The Owner authorised orientation steps 1 and 2 before implementation. The
requirements baseline and single enrichment model ([archived: `reports/2026-11-21-enrichment-baseline/README.md`](ARCHIVED.md))
map 34 requirements to current code, existing tests and explicit model nodes/extensions.
The model retains all nine source stages, metadata-only folder processing, mixed root purposes,
approval/start/acceptance boundaries, partial outcomes, resume identity, accepted-note revisions,
guarded promotion and conditional graph publication.

The clarified role order is Overseer, Lead, Clerk, Scribe. Tier 0 may delegate on the Owner's
behalf within granted authority. Specifications are Core-owned; faults are routed tickets with
existing flags and accountable actors. GLM-5.3 is the current revisable Doctor and Oracle
assignment. Policy, terminology and the proposals record these decisions without remapping
runtime configuration.

The supplied activity-spec format and renderer generate the written views and scenario table;
the existing canvas service writes the new report canvas. The Owner's accepted canvases are
preserved. General specification/ticket/Oracle/Doctor execution and delegated run permissions
remain target integration. **W1b runtime implementation has not started.**

Focused regression checks completed with 72 passes. Core-related selections stalled in
asyncio/MCP socket initialization and shutdown and were interrupted; no full-suite or live-Core
acceptance is claimed. Details are in the report's verification record ([archived: `reports/2026-11-21-enrichment-baseline/verification.md`](ARCHIVED.md)).

### The work since 21 November committed; the activation views re-rendered (2026-11-25)

The Owner approved S0 of the systems-analysis finalisation plan ([archived: `reports/2026-11-25-systems-analysis-finalisation/PLAN.md`](ARCHIVED.md)), which reviews the 20 active diagram specs and sets out how to finish the as-is and to-be packs.
- **Committed as found** (`d1d6fd9`, 193 files): the enrichment-baseline, Geo-Grapher graph-building, proposed to-be enrichment, proposed process family and reconstruction report folders; the 22–23 November reviews and validation records; the workflow-map examples; and the other sessions' policy, terminology, proposal and plan edits. The Owner's approval of S0 covered those edits (D5). Left out: the quarantined `2026-11-21-isolated-incomplete-examples`, `.obsidian/` and the `week-03-concepts` build output.
- **Re-rendered:** `librarian-current-activation`, with the reconstruction's `build_and_validate_diagrams.py`. Its views, canvas and PNG had been built from an earlier spec (sha256 `054b36e6…`). They now match the corrected spec (`7034c6e6…`): 12 steps and 47 extension scenarios, where they had 11 and 30. The other eight diagrams re-rendered byte-identical. Every check passed, including the preserved-canvas hashes, and no model was called.
- **Open:** S1–S6 and decisions D1–D4.

Tests: the full suite in a clean clone (HEAD plus these files), 2823 passed, 2 skipped, 5 deselected in 964 s. This also covers the 22 November entry's work, which had no full-suite run.

Hosted CI on `7efc245`: all nine jobs passed (core and wheel-smoke on Python 3.11, 3.12 and 3.13, and the rest).

### The as-is Librarian mapped, with its weaknesses; one canonical spec per process (2026-11-25)

Owner direction: stop producing swim-lane canvases (D1), start S1, build out the Librarian's graphs, then Geo-Grapher's. Owner's framing: the graphs should expose, from a systems-analysis stance, the weaknesses and logical gaps that stand between today's tooling and clean runtimes. So: map it as it is, find where it goes wrong, then design a preferred version that handles every use case, edge case and failure mode.
- **S1.** Every one of the 22 active specs now has one canonical successor (CANONICAL.md ([archived: `reports/2026-11-25-systems-analysis-finalisation/CANONICAL.md`](ARCHIVED.md))). The originals carry `superseded_by`; the canonical ones are copied into packs under shared ids, so as-is and to-be pair by name. Lane names follow `docs/terminology.md`; nine drifted names were mapped.
- **S2.** `render_pack.py` ([archived: `reports/2026-11-25-systems-analysis-finalisation/render_pack.py`](ARCHIVED.md)) renders a pack. It checks:
  - structure and references, with outcome parity;
  - status per pack, actor names, the 40-node limit and boundary values;
  - the weakness register and its themes, with how the to-be handles each weakness;
  - freshness by hash (`--check`);
  - quoted guards, unknown keys.

  YAML had silently read `yes`/`no`/`on` as booleans and split unquoted commas. It writes G1 (use case diagram), G2 (composition), G3 (the four views per use case), G4 (state diagrams), the index canvas and INDEX.md. `tools/split_spec.py` splits an oversized spec into parent and children and renumbers steps and extensions.
- **S3, the as-is pack** (`librarian/as-is`): 18 use cases, all passing.
  - The 72-node activation map and the 51-node source enrichment are split into parents and children.
  - New: a general ingestion, research, claim review, citing the graph, composition, and the as-is doctor (tier 0 by hand) and oracle (the audited session only).
  - Four state diagrams: staged item, folder card, session, offering.
  - 54 weaknesses with evidence, in ten root causes (AS-IS-FINDINGS.md ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/AS-IS-FINDINGS.md`](ARCHIVED.md))), each ending in a rule the to-be must meet.
  - Two corrections found on the way: a phase budget halves on every return (`session.py` `budget_left`), and the MCP permission wait is 150 s (`app.py` line 277) against the broker's 600 s.
- **S4, started.** The 58-node to-be ingestion and the 57-node to-be source enrichment are split the same way (15 to-be specs, all passing). The to-be specs do not yet say which weaknesses they handle.

Tests: no code changed. The full suite in a clean clone (HEAD plus S1 and S2), 2823 passed, 2 skipped, 5 deselected in 1010 s.

### The to-be Librarian answers every as-is weakness (2026-11-25)

S4 for the Librarian (`librarian/to-be`): 19 proposed use cases, all passing the pack checks.
- **New to-be specs:** research (a brief scoped to its corpus, sized once, synthesised per question and judged against itself), claim review (always on; an incomplete review holds the claim), citing the graph (through a link stored at publication), and a general Oracle (Tier A, then Tier B, on a distinct route; the verdict is re-checked).
- **States (G4):** the four entities as proposed, plus a fault ticket.
- **handles.yaml ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/handles.yaml`](ARCHIVED.md))** maps 48 of the 54 as-is weaknesses to the to-be element that handles each, with how. Six are open with a reason:
  - two Owner decisions: may a person's own surface skip the Broker; correct the attester on the 96 notes;
  - two for the Geo-Grapher pack: publication's folder prerequisite; cleaning old paper databases;
  - two with no to-be element yet: a ticket per quarantined sibling; keeping a person's draft through a stale-revision conflict.
- **The renderer** checks that every as-is weakness is handled or open, never both.

The 24 November to-be specs were split and relabelled only; their wording, which leans on rule and workstream codes, is unchanged. The as-is index shows, theme by theme, how much is handled.

Tests: no code changed (reports only); the suite run above covers it.

### Geo-Grapher mapped as it is, and as proposed (2026-11-25)

The Geo-Grapher packs (`geo-grapher/as-is`, `geo-grapher/to-be`), from its code at `e71967a` (`F:/uv-data/Geo_Grapher`, read only; nothing there was changed).
- **As-is:** three use cases that sit on the Librarian's path:
  - graph building with paper publication (the 22 November spec, kept whole at 36 nodes);
  - querying a graph over MCP;
  - federated search with bridges.

  Three more are deferred: compare and merge, the 3D workspace, own-project graphs.
- **Its register: 17 weaknesses in six root causes.**
  - Rebuild instead of change: a full database copy per paper (`library_papers.py` publish); 77.2 GB for 30 graphs.
  - Complete over parse failures and empty papers.
  - Two stores with no stored link: the import receipt returns a count, not the document id.
  - No WAL checkpoint; graphs with no bridges; an agent interface that answers too much or nothing.

  Where a weakness is the Geo-Grapher side of a Librarian one, the register names it.
- **To-be:** four use cases that handle all 17.
  - A decided group is applied as a delta, in one transaction, pruned by retention.
  - A paper is one checked insert whose receipt carries the link both sides store; a source without folder review goes into the library's own papers group.
  - Labels are paged; a large item answers with its parts.
  - Bridge candidates are checked by the Oracle and decided.
- The Librarian's open W-PUB-01 and W-PUB-02 now point at the Geo-Grapher elements that handle them.
- README.md ([archived: `reports/2026-11-25-systems-analysis-finalisation/README.md`](ARCHIVED.md)) indexes the four packs. `render_pack.py --check --all` passes: every view is newer than its spec.

Open: S6 (the Owner's review); D2–D4. Two Owner decisions (W-ACT-05, W-ACC-04) and two to-be gaps (W-INT-02, W-ACC-01). A plain-language pass over the 24 November to-be wording.

Tests: reports only; no code changed. Hosted CI on `3e9eab4`: all jobs passed.

### The inherited to-be specs reworded in plain language (2026-11-25)

Owner direction: reword the 14 to-be specs inherited from 24 November before the review.
- **What changed.** `tools/s4_plain_language.py` ([archived: `reports/2026-11-25-systems-analysis-finalisation/tools/s4_plain_language.py`](ARCHIVED.md)) rewords 325 titles, problem statements, node labels and decision guards.
  - Every rule and workstream code now says what it means: Rule 15 is the permission envelope approved once, MC-10 the budget reserved before each dispatch, OD-05 the open Owner decision on sensitivity exceptions, and so on.
  - Labels start with the actor's verb, so the generated written use case reads "The Core checks…".
  - Model names (GLM-5.3) are out of the labels.
- **What did not.** Node ids, steps, edges, extension numbers and reference outcomes are unchanged; the script refuses to touch a reference's outcome. handles.yaml and every check still hold.
- **Checked.**
  - A scan of every to-be title, label and guard finds no code or shorthand left.
  - The four packs pass with no errors.
  - The to-be warnings fell from 29 to 1, after boundary values were added for the real limits: the Doctor's 3 steps and 2 paid calls, the budget reserves, and the two-chapter threshold for relations.
  - The quantity check no longer reads "within" as a quantity.

Tests: reports only; no code changed.

### The correction round and second pass on the systems-analysis packs (2026-11-26)

ChatGPT reviewed the packs; the Owner asked for a correction round and a secondary, adversarial pass (DeepInfra allowed, $5).
- **Corrections.**
  - The process catalogue is restored as the to-be `catalogue` (UC8.2): reuse, the accepted layer table, the manifest against the mandate, the Oracle's dry run, the duplicate check, the Owner's acceptance into the repertoire, and storage in the Core.
  - New checked tables: the Medallion and DIK data contract (kept distinct from Geo-Grapher's trust tiers), authority, ticket routing, Geo-Grapher's incremental safety cases, and performance baselines with M/R/C provenance.
  - The authority table reconciles tier 0's authority with the policy. A permission is granted once and never prompted; the policy's reserved decisions (sensitivity reviews, rebuttals, spend beyond the budget, a wider mandate, promotion mode, lead overrides) are non-blocking agenda decisions.
  - W-INT-02 and W-ACC-01 now have to-be elements. The Oracle checks unchanged children by their receipts' hashes. The pack specs' self-pointing `superseded_by` is removed and now refused by the renderer, as are clone nodes. All four packs pass with no warnings.
- **Second pass** (19 DeepInfra calls, $0.83 charged).
  - REGRESSION-MATRIX.md ([archived: `reports/2026-11-25-systems-analysis-finalisation/REGRESSION-MATRIX.md`](ARCHIVED.md)): 240 reader items, 224 passing the script's quote and reference checks. Claude adjudicated every unresolved, rejected and deferred item; result 207 preserved, 13 deferred on the record, 2 rejected with evidence, 2 unresolved.
  - It found one regression from the plain-language pass (the capture step had lost "restores a queued reference's framing"), now restored.
  - ADVERSARIAL-REVIEW.md ([archived: `reports/2026-11-25-systems-analysis-finalisation/ADVERSARIAL-REVIEW.md`](ARCHIVED.md)): Qwen3.5 and MiMo, 56 findings with verbatim quotes, 39 accepted (23 changes), 17 rejected with reasons. Among the changes: sensitivity flags and low-confidence drafts go to the Owner; only unmet items are held, not the whole ingestion; every ticket and agenda decision has an owner and a review date.
- VALIDATION.md ([archived: `reports/2026-11-25-systems-analysis-finalisation/VALIDATION.md`](ARCHIVED.md)) separates what the model checks prove from what needs runtime implementation or acceptance tests. Every to-be flow stays `PROPOSED_UNACCEPTED`.

Open: the Owner's decisions (delegating a reserved decision, W-ACT-05, W-ACC-04, unlicensed nested repositories, the layer rule's same-layer question); the retention, concurrency and review-date numbers; two unresolved requirements (closed choices for models; bounded concurrency within a stage).

Tests: reports only; no code changed.

### Handoff review of the systems-analysis packs (2026-11-26)

Before handing back to the main workflow, the Owner passed on a focused subset of ChatGPT's and Gemini's findings. Each was confirmed in the specs and fixed (`tools/s6_handoff_fixes.py`; table in ADVERSARIAL-REVIEW.md, "Handoff review"):
- retries and loops bounded, with terminal outcomes: paper import's compare-and-set retry, re-reading failed parts at most twice, at most two redrafts per claim before it is dropped as a stated gap;
- unreachable or contradictory paths removed: the Librarian publishes without a reviewed folder into the library's own papers group (W-PUB-02 now handled in the Librarian to-be); compose routes by the specification's recorded owner; the catalogue's layer-rule repair counts against its revision limit;
- complete handoffs: a code-only ledger before the final check; nothing sent to acceptance when every item is held; a held folder no longer pauses the other folders;
- rechecks: the Web UI's repair and its partial promotion both go through the Oracle's findability check; a missing citation link gets a Doctor repair;
- contracts: one owner for drafting remedies (the Lead; the Doctor drafts, never installs; tier 0 only for code changes); Geo-Grapher's receipt carries `changed_entity_ids` and the parser version, consumed by the new `folder-review:markstale`; a receipt-contract table; federation decisions with explicit outcomes.

All four packs pass with no warnings; the regression matrix still resolves every reference (224 checked items). The table check now resolves references across systems. Every flow stays `PROPOSED_UNACCEPTED`.

Tests: reports only; no code changed.

### Unlicensed repositories are external sources; the last open requirements closed (2026-11-26)

Owner decision: an unlicensed repository is treated the same as any external source; the ingest sequence differs per repository and per document, because of their content and how their layers of detail are treated. This reaffirms the 19 November ruling: licence status is a label, never a gate.
- **The decision.** `folder-review:folderscreen` labels an unlicensed repository as an external source and never withholds it.
- **The new view.** source-kinds ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/source-kinds.md`](ARCHIVED.md)) shows the two sequences through the same gates, from `dik.py`:
  - a repository splits into files, modules, entry points and settings, with static-structure relations only;
  - a document splits into chapters, sections and chunks, with document-order relations and chapter relations inferred from two or more read chapters;
  - each feeds its own graph.
- **The regression matrix's last two unresolved requirements are closed:**
  - the claim review and the Oracle's Tier B choose among closed verdicts the Core offers;
  - reading tasks are bounded in number within a stage, with the limit itself a decision.
- The matrix now reads 210 preserved, 12 deferred on the record, 2 rejected with evidence, none unresolved. All four packs pass with no warnings.

Tests: reports only; no code changed.

### High risk stays with the person when no tier 0 oversees; licence status never holds a folder (2026-11-26)

Owner direction: high-risk decisions stay with the person when no tier 0 oversees the run, and the design should cut the tokens and turns tier 0 spends using the Librarian on the person's behalf. ChatGPT's review of `8b9cac2` found one policy conflict and two wording gaps; all three are fixed.
- **Risk levels.** The authority table ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/authority.md`](ARCHIVED.md)) gives each gate a level: routine, bounded, high, critical or reserved. It also adds a column for runs with no tier 0 overseeing and no person present.
  - A run is overseen when tier 0 commissioned it and receives its handover.
  - With no tier 0 overseeing, a high-risk decision (gates 1 and 2, starting a batch, a code change, an uncovered bridge) is held on the Owner's agenda. It is never passed down to a Lead, unless a standing policy the Owner set covers that kind.
- **Fewer tier-0 turns** (`tools/s8_risk_and_licence.py`):
  - the catalogue's wider radius goes straight to the Owner's agenda; the model's worst path drops from 2 tier-0 turns to none;
  - a critical fault is alerted by the Core to the Owner and tier 0 at once, so tier 0 no longer relays it;
  - the code-change and critical-fault routes in the doctor, learn, Oracle, research and ticket-routing flows now name the Owner when no tier 0 oversees;
  - two performance rows carry the baseline, metric and target.
- **Licence status alone no longer holds a folder** (`folder-review:dfolderauth`). Scope, content linked from outside the roots, sensitivity and reserved decisions still can. Attribution is stated as a provenance rule, applied when work is written, never a block on ingestion.
- **Wording:**
  - the README lists "the concurrency cap" as open (the rule itself is settled);
  - the source-kinds view says a repository's functions and classes are symbols on its module records (at most 25, in `dik.py`), with records of their own marked as a proposed expansion.
- All four packs pass with no warnings. The regression matrix is unchanged: 210 preserved, 12 deferred, 2 rejected, none unresolved. The flows stay proposed and unaccepted.

Tests: reports only; no code changed.

### Coverage, Geo-Grapher woven in, and stage contracts for CI/CD (2026-11-26)

The Owner asked for:
- improvements to the existing workflows;
- the human-level and tier-0 use cases mapped, delegation included;
- Geo-Grapher's processes woven into the Librarian's;
- where better CI/CD pathways would let tools attach to the right stage of each workflow.

What was done:
- **Improvements made.**
  - An unquoted comma had split Geo-Grapher's UC-G5 name into a stray key in both packs. The renderer now refuses unknown use-case keys, and it caught a second one during this round.
  - cite-graph checked whether Geo-Grapher was connected after its search had already succeeded, so that branch could never fire. It is removed.
  - folder-review read a degraded parse from inside a success receipt. Geo-Grapher's partial outcome now carries it.
- **Two new to-be use cases.**
  - UC9 Decide the agenda ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/views/agenda.views.md`](ARCHIVED.md)): held items are re-screened if their inputs changed, decided once, recorded as the person's, and resumed at their recorded point. It costs 0 tier-0 turns from the Web UI and 1 through chat.
  - UC0.4 Delegate a task ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/views/delegate.views.md`](ARCHIVED.md)): tier 0's own read-only work through `delegate` and `dispatch_plan`. Work is planned in waves within the effort cap instead of being refused, and costs 2 tier-0 turns.
- **Who starts each use case ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/initiators.md`](ARCHIVED.md))** maps the person, tier 0, an external project, a schedule and the parent processes, and all eight MCP session purposes.
  - Seven use cases are listed but not drawn yet: UC10 to UC16.
  - Five of them are session purposes that run today with no to-be flow.
- **The weave ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/weave.md`](ARCHIVED.md)).**
  - Every Librarian call to Geo-Grapher is now a reference named `geo-grapher/to-be/<process>`: folder review, publication, citing, placing findings, comparing projects and delegation packets.
  - `render_pack.py` checks the caller handles exactly that process's outcomes. A deliberate wrong guard was refused.
  - One regression-matrix reference moved with the change: `cite-graph:search` became `cite-graph:query`.
- **Stage contracts and CI/CD pathways ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/stages.md`](ARCHIVED.md))** are proposed only.
  - MCP sessions already declare each phase's tools and exit gate. The batch's nine stages share one flat grant (`batch.py` 54-67).
  - The table proposes one stage contract (tools, entry, exit gate, receipt, recipe, risk) and eight CI and CD pathways. Examples: a pack check (none runs in CI today), a reports-only path, tool-to-stage coverage, a Geo-Grapher receipt schema tested in both repositories, and hosted CI for Geo-Grapher (it has no `.github`).
- All four packs pass with no warnings. The regression matrix still reads 210 preserved, 12 deferred, 2 rejected, none unresolved. The flows stay proposed and unaccepted.

Tests: reports only; no code changed.

### An implementation plan from the systems-analysis packs (2026-11-26)

The Owner asked for a review of the four packs and an implementation plan. The implementation plan ([archived: `docs/archive/v2-history/proposals/implementation-plan-2026-11.md`](ARCHIVED.md)) is a proposal.

Review:
- `render_pack.py --check --all` passes (0 errors, 0 warnings). Seven as-is claims were spot-checked against the code and hold: the dropped workflow result, the 150 s and 600 s waits, the batch's flat grant, the Web UI skipping the Broker, the unread receipts, CI with no paths filter, and the halving phase budget.
- Corrections needed before building:
  - the as-is pack is pinned at `d9435e1`, and OP1, F2 and OP8 have since been implemented (`8489387`);
  - folder review has no registered actions, so no pipeline can compose it;
  - the oracle and doctor have no role slot;
  - the code still numbers the Clerk tier 3 and the Scribe tier 2;
  - the agenda can be built on `checkpoints.py`;
  - the CI pathway session failed, and nothing of it is in the tree.

The plan:
- M0 guardrails: CI pathways 1, 2 and 8, the re-pin, and the tier numbering in code.
- M1 primitives: folder review as registered actions, action declarations, stage contracts, manifests and mandates, the run record, named refusals.
- M2 the commission and the permission envelope.
- M3 the agenda and tickets.
- M4 the oracle.
- M5 `ingest-folder` as a parent pipeline.
- M6 the doctor, remedies and the repertoire.
- M7 research fitted to a brief.
- A parallel Geo-Grapher track G1–G6, meeting the Librarian at the receipt contract.

Each milestone has a done-when and an acceptance run. Section 5 gathers the Owner's decisions, with a default for each until decided. The plan forward points to it for the order.

Tests: docs only; no code changed.

### The implementation plan revised: a hardening pass; the tier order restored (2026-11-26)

The Owner's direction on the first version, and three independent reviews of it:
- **The packs map the current system,** and what makes its processes unreliable. The build hardens the existing code rather than adding beside it.
- **Tier order:** Lead 1, Scribe 2, Clerk 3, as the code has it (`effort.py`, `tools/staging.py`, `tools/plan_dispatch.py`). The names imply the hierarchy. The 25 November policy had it reversed.
- **Folders:** a folder the person connected, or routed an agent to, is open to that library's agents.
- **Oracle and repair roles** get slots of their own.
- **CI pathways** are optional integration points.

Changed:
- **Policy.** [Agent roles and authority](policy/agent-roles-and-authority.md):
  - the tier table is restored;
  - two new sections, appended so cited line numbers hold: high risk when no tier 0 oversees, and a connected folder is the person's decision.
  - Terminology and the diagram-workflows proposal follow.
- **Packs.**
  - Lanes are renamed by tier. Four tier-2 lanes move to the Clerk (tier 3), because the code's Clerk does that work today: claim verdicts, folder screening, two title drafts.
  - The new builds-on table ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/builds-on.md`](ARCHIVED.md)) gives each to-be mechanism one specification, the module it extends.
  - The README records the decisions and closes the same-layer question (composition rule 1).
  - All four packs pass with no warnings, now in a fresh checkout too. `render_pack.py` hashed specs with their line endings. Windows working trees hold CRLF and git stores LF, so every view failed `--check` in a clean clone; the hash now ignores line endings.
- **The implementation plan ([archived: `docs/archive/v2-history/proposals/implementation-plan-2026-11.md`](ARCHIVED.md)), rewritten.** Corrections to the first version:
  - the as-is pack was already current, since `8489387` is an ancestor of `d9435e1`;
  - the agenda exists;
  - the tier code change would have swapped caps, so it is dropped;
  - the "four bits" default contradicted policy;
  - the dependency graph had errors.
- **What the plan adds:**
  - M1 is split into M1a (folders open to agents, results that reach the person) and M1b (declarations, stages, manifests);
  - stage refusals are reported before they are enforced;
  - each milestone has a named setting, an off-path test and a migration test;
  - tier-0 tokens are counted as well as turns;
  - G1's contract comes first;
  - an appendix maps all 54 as-is weaknesses to milestones.

Tests: docs and reports only; no code changed.

### M0: baselines and room to work (2026-11-26)

The Owner accepted the implementation plan ([archived: `docs/archive/v2-history/proposals/implementation-plan-2026-11.md`](ARCHIVED.md)) and its order, and started M0. The baselines ([archived: `reports/2026-11-26-m0-baselines/README.md`](ARCHIVED.md)) record what tier 0 and the in-app models cost on the 19–20 November ingestion.
- 4,147 in-app model calls on 19 November, $0.62, 92% of them by the Clerk.
- 246 and 36 tier-0 writes through MCP, on 18 and 19 November.
- 8 and 10 tier-0 turns, on the main and worst paths: still a model figure. The run's transcript is not local, and its scripts hid many calls behind one turn.

Changed:
- **The Core records every outside call into it** (`call_log.py`; `.librarian/runtime/calls-YYYYMMDD.jsonl`). Each line holds the surface (MCP, person or declared agent), tool, session, outcome or refusal code, time and result size, and never arguments or content. It is written from `App.mcp_call` and `App.person_call`, and a logging failure never breaks a call. From now on it counts tier-0 cost from the Core's side.
- **The pack check is a suite test** (`tests/test_packs.py`; CI pathway 1, with no workflow-file change). A planted stale view fails it, and a spec's hash ignores line endings.
- **Every shipped workflow and pipeline loads and validates** (`tests/test_workflows.py`; CI pathway 8): all 21 files.
- **Clean clones go to `G:\Librarian-work`** (Owner: use G: or F:). D: has 4.8 GB free; what to free there is the Owner's call, and the report lists the candidates.

Tests: `test_call_log.py` (+5), `test_packs.py` (+3), `test_workflows.py` (strengthened); full suite in a clean clone.

### M1a: folders open to agents, results that reach the person (2026-11-26)

Policy: a connected folder is the person's decision.

Folder review on every surface:
- `folder_service.py` holds folder review as one service, run beside the single writer as the routes ran it.
- Seven registered tools use it: `folder_overview`, `folder_survey`, `folder_draft`, `folder_accept`, `folder_accept_policy`, `folder_approve_batch`, `folder_queue_sources` (`tools/folders.py`).
- The `/api/folders/*` routes now call those same tools as the person, and keep their 409/400 statuses and codes. So MCP, workflows and the Web UI pass the same checks (as-is W-ACT-01).
- Who decides is unchanged:
  - accepting one folder and approving a batch are the person's: curate tier, and `PERSON_CONFIRMS` for a declared agent;
  - an agent accepts by policy only under promotion mode agent (`PROMOTION_MODE`);
  - queueing runs `ingest` with the caller's own authority.

Named refusals and shared rules:
- 21 new rules make folder review's error codes named refusals on every surface: the folder rules, `SPEND_APPROVAL_REQUIRED`, `CLERK_UNAVAILABLE`, `PROMOTION_MODE` and the `GEOGRAPHER_*` codes.
- `GEOGRAPHER_CALL_FAILED` now names Geo-Grapher's own refusal code (for example `DISK_RESERVE`, which a full C: drive caused today). The rest of Geo-Grapher's output still stays in the local log.
- An application with no sources, or with an uncatalogued one, is now a named refusal, not a TypeError: `APPLICATION_SOURCES_REQUIRED`, `APPLICATION_SOURCE_UNKNOWN` (W-EXT-01).
- One queue-eligibility rule: the overview marks each card `queueable` from `folder_sources.SOURCE_PURPOSES`, and the Web UI's button follows it. Own-docs was accepted by the queue but hidden in the UI.

Web UI:
- A finished or failed run's chip opens its full record (`run_status`), so dismissing the chip no longer loses it (W-WFR-01).
- After a stale-revision conflict, "Reload item, keeping your edits" carries the Bottom Line, "what it solves" and the reason over the reload (W-ACC-01).
- "Which sources" now lists processing and accepted items.
- Folder cards say one thing per state (W-FOL-05): "Selected for the description batch; not decided yet" is distinct from "Decided and applied by a person".

The as-is register is corrected where it overstated:
- W-WFR-01 and W-WFR-02: the run summary, Resume and Dismiss shipped in `4c10c88`, before `d9435e1`;
- W-ACC-01: the form has been kept since `90b1945`.

Verified:
- the folders UI smoke against a real Core and the Geo-Grapher wheel, run from `G:\Librarian-work` (C: lacked Geo-Grapher's 5 GiB reserve);
- the new source filter, in the browser pane.

Not verified: the run-record dialog and the kept draft in a browser.

Tests: `test_folder_tools.py` (+9), `test_folder_review.py` (+1), `test_handoff.py` (+1, one changed); access declarations for the seven tools. The smoke scripts' labels are updated, and `folders-smoke.mjs`'s out-of-date fixture name is corrected.

### M1b: declarations, stages and manifests (2026-11-26)

The batch's stages are declared as data, as session phases are:
- `standard/stages.yaml` declares the 9 source and 3 folder stages: each stage's tools, the stages it depends on, its recipe, model use, risk, role and gate. `stages.py` loads and validates it.
- `batch.py` now reads from it: the stage recipes (MF-020's reuse key), the model stages, the dependencies that were inline in the run loop, and the batch's grant. The grant is now the union of the stages' tools, so it is unchanged.
- At import, the Core checks that the declared stages are exactly the stages that run.
- Each stage's own calls pass `stages.guard` through `Registry.call`. A tool outside the stage's list is recorded in the run log (`stage_tool_outside`), and refused with `STAGE_TOOL_REFUSED` once `enforce: refuse` is set. The tools those calls make in turn are not checked.

The accept stage has an entry receipt (as-is W-STI-01): an enriched or partial source. It is in report mode (`acceptance.enforce: report`), because tidying must not take a capability away (Owner, 26 November).
- An agent that accepts a captured source can still do so. The decision's history records `entry_receipt`: the batch had not read it.
- With `enforce: refuse`, only a person accepts a captured source (`SOURCE_NOT_ENRICHED`). Switching to refuse is the Owner's call.
- A staged revision and an interrupted acceptance keep their own rules.

Composition rules 1–2 are in the validator:
- An action may sit directly in a pipeline, a workflow inside a workflow, and a pipeline inside a pipeline. Re-saving a definition so that it reaches its parent is refused.
- A workflow is never built from a pipeline.
- The runner needed no change.

Manifests and mandates are in the Core (`manifests.py`, built from the 20 November prototype):
- A manifest lists each process's components, every action with its tier, effect and state classes, and a roll-up.
- Its digest covers the definition texts and every action's implementation and declaration, so a changed action makes it stale (`is_fresh`).
- `problems_in` checks a manifest's structure. `standard/manifest.schema.json` states the schema; the tests validate against it with jsonschema, a dev dependency.
- `check` tests a manifest against a parent's mandate, now including the state classes it may change, and allows the same layer (composition rule 1).
- `process_manifest` is a new consult-tier read tool.
- State classes come from `standard/actions.yaml` for 25 actions whose effect and scope do not say them. Every other action's classes are derived and marked `derived`.

Tests:
- `test_stages.py` (+12), `test_manifests.py` (+27, one per shipped process);
- `test_workflows.py` (+2, one case replaced);
- the existing agent-acceptance tests are unchanged and pass;
- the access declaration for `process_manifest`.

### M2, first part: the permission envelope, asked once (2026-11-26)

`request_envelope` (consult tier, a read; `tools/envelope.py`) asks the person once for a run's writes. A process's manifest names every write it can make, and explicit tools can be added.

How it builds on the Broker's existing grant:
- The new `Broker.envelope` creates one permission request listing the tools.
- One answer, either "allow once" or "allow for this session", grants each tool for the session, exactly as "allow for this session" grants one.
- So a granted tool is not asked again in that session, and a call outside the envelope is asked as before.
- The Broker's existing order still decides first: a tool set to Deny or Ask, Plan mode (which refuses the envelope), and the always-ask tools stay outside it.
- In Auto mode nothing is asked or granted. A request released by a switch to Auto grants nothing.
- The wait for an answer is factored out of `Broker.check` into `_wait`, used by both, with unchanged behaviour.
- The envelope is recorded in the session's log (an `envelope` event).

Also:
- `record_application` pins each cited source: `source_refs` gives its note, path and revision, so a later reader can tell whether the note still says what was taken (as-is W-EXT-02).
- A test confirms that an external project at consult tier still never accepts.

Not changed:
- W-EXT-03, a consult-tier external project using `delegate`, would loosen a spending gate. It is listed for the Owner.
- High-risk holds on the agenda wait for M3.

Tests: `test_envelope.py` (+7), `test_handoff.py` (strengthened); access declarations for `request_envelope` and `record_application`.

### M3: the agenda and tickets (2026-11-26)

Tickets are a service, not a bit mask (policy, fault register; as-is W-DOC-02):
- `tickets.py` keeps them in `.librarian/tickets.json`, beside the checkpoints.
- `standard/tickets.yaml` declares the to-be ticket-routing table's 13 classes, each with its owner, queue and review period (plan section 5's proposed defaults), and the escalation path: doctor, lead, overseer, owner.
- A ticket carries its class, scope, summary, evidence, owner, review date and a history of notes and handovers.
- Opening is idempotent per class and scope while a ticket is open.
- A worker never closes its own ticket: only the person or a recheck does.
- Past its review date, a ticket shows under its next owner, one step per period. This is computed when read, with no daemon and no write on read.

New tools:
- `tickets` (read);
- `ticket_note` (contribute): a note, or a handover to the next owner;
- `ticket_close` (curate).

The checkpoint store is hardened:
- One lock per file guards every rewrite of `checkpoints.json`; a test with three concurrent writers loses no row.
- Three new types: `high_risk_hold`, `folder_sensitivity` and `ticket_escalation`.
- Existing records read as before.

One agenda (UC9): the existing `agenda` tool also lists the person's pending decisions (checkpoints) and the open tickets, with each ticket's current owner and review date. A pursuit's scoped agenda is unchanged.

Tickets for things that used to wait silently:
- A quarantined capture opens a `quarantined_capture` ticket owned by the doctor (W-INT-02). A later successful capture of the same reference closes it as the Core's recheck.
- Read work awaiting acceptance now carries an owner and a review date, overdue after 7 days (W-STI-02). This is one entry, not a ticket per paper.

Waiting: consolidating an overseen run's decisions into one question needs the commission.

Tests: `test_tickets.py` (+11); `test_accept_failures.py` now expects the failed intake's ticket beside its failed queued record; access declarations for the three tools and the changed `agenda`.

### M4, first part: the oracle's own slot, and review apart from the work (2026-11-26)

Owner: the oracle and the repair role get slots of their own.
- **Role slots.** `oracle` and `repair` are now role slots (`role_routes.ROLES`, `CHAT_ROLES`), each with a default profile in `agent_runtime.DEFAULT_PROFILES`; both are read-only and at consult tier. A person assigns them through the existing `/api/routes/role`, and they are qualified with the same checks as other roles. Unassigned, nothing changes.
- **Assignments survive a picker change.** A change to the legacy three-position picker used to drop every chat role's binding except the research helper's. The oracle's and repair role's assignments are now kept (`_chat_bindings_for_tiers`).
- **The Core passes the oracle's endpoint** (`extras["oracle"]`) only when one is assigned.
- **The separation check** (`oracle.py`, `independence`) compares the models two roles resolve to, so two hosts serving one model count as the same.

How claim review uses it:
- An offering's claims are reviewed by an assigned oracle whose model differs from the Lead's, through its profile and qualification.
- Without an oracle, the Clerk's route reviews them, as before.
- An oracle that resolves to the Lead's own model is not used: the Clerk reviews, and an `oracle_unavailable` ticket says why.
- The offering records which reviewer it had and how independent it was (`review.reviewer`, `review.independence`).
- A claim no review completed is still staged, as before, and opens a `held_claim` ticket for the Lead (as-is W-VER-02).

Tests:
- `test_oracle.py` (+7);
- `test_app.py`: readiness now lists the two new slots;
- the golden route-picker snapshot is regenerated, adding only the two unassigned slots;
- the access declaration for `draft_offering`;
- `tests/walks.py` masks ticket ids, which are random as session ids are, when it compares two runs' files.

Still to do: typed stage obligations and validity checks, verdicts as rebuttable claims with rechecks, OP9's cause, and scope judgments for the envelope.

### M4, second part: exit checks, the note against its evidence, and OP9 (2026-11-26)

**Typed exit checks** (`stages.GATES`, declared per stage in `standard/stages.yaml`). Each check now reads the stage's result and the item as the stage left it, and applies only to a stage that reports complete:
- `text_extracted` (parse): a PDF has a text file;
- `read_progress` (read): parts were recorded, the progress records text and not only counts, and none is left unread;
- `draft_present` (review): a Bottom Line draft exists;
- `publication_receipt` (publish): the publication has a graph id.

A shortfall is recorded on the stage's result (`gate`). No status changes.

**The note against its evidence at acceptance** (as-is W-ACC-03). When a source is accepted, the number checks that folder review already uses (`provenance.check_sections`) run on its Bottom Line and "what it solves". A figure the evidence contradicts is recorded on the decision (`provenance`), and the acceptance goes ahead.

**OP9, why three claim reviews did not complete on 20 November: not reproduced.**
- The run's evidence (Resource-Library session `20261120-0911-8f0aa5`, the usage log):
  - all 24 review calls completed at the provider, on `google/gemma-4-26B-A4B-it`;
  - two verdicts came back `unchecked` with an empty reason;
  - the library's configured reviewer is `route_review = zai-org/GLM-5.3`, so inside the Core the reviews ran on the Core's Clerk instead (OP8, fixed in `8489387`).
- Re-running the two claims today, with their passages rebuilt from the source PDF as `_review_claims` builds them: 20 of 20 hold on Gemma and 4 of 4 on GLM-5.3, for a few cents within the approved DeepInfra pool.
- The quote locator (`clerk.locate`) is unchanged since then and finds both quotes.
- The likeliest cause is an occasional malformed reply from the Clerk's model. It cannot be confirmed, because the reason was not recorded until `81914de` (19:38 that day, after the run).
- What now guards against it:
  - the reason is recorded;
  - the review runs on the library's own route inside the Core;
  - an unfinished review opens a `held_claim` ticket (M4, first part).

Tests: `test_stages.py` (+2).

### M5, first part: a folder's ingestion as one pipeline, reconciled (2026-11-26)

**`ingest-folder`** is a new standard pipeline (`standard/pipelines/ingest-folder.yaml`). Its steps are actions composed directly, which M1b allowed:
1. survey the folder;
2. accept by policy (under promotion mode agent; otherwise refused, and the run continues);
3. queue the documents of every accepted reference folder;
4. capture them (`run-queue`);
5. report the folder's ledger.

It stops at the person's decisions: approving into the batch, and starting it.

**New tools:**
- **`ingestion_ledger`** (read; `ingestion.py`) reconciles one surveyed root (as-is W-ING-01). From the stores that already hold each step (the folder cards, the folder-to-Source queue, staging), it reports:
  - folders surveyed, accepted and waiting;
  - documents in accepted reference folders, and how many are queued;
  - sources by status;
  - what was queued but never captured;
  - what waits next.
- **`folder_queue_accepted`** (contribute, orchestrating) queues every accepted reference folder under a root in one call, through `folder_queue_sources` (as-is W-FOL-04).

**The agenda** shows references queued for capture that nobody has run: a count, the oldest's age, the Lead as owner and a review date (as-is W-ING-02).

**Not yet:**
- the batch's own defects: folder descriptions, titles, metadata, the provisional projection, findability, spend reservation;
- stored links, which wait for G1;
- the acceptance run on the fixed test folder;
- the batch start inside the pipeline (high risk; it waits for the commission).

Tests: `test_ingestion.py` (+4); `test_macro_permissions.py` adds `folder_queue_accepted` to the reviewed orchestrators; the new pipeline joins the manifest and load checks; access declarations for the two tools and the changed `agenda`.

### G6 inventory and four-defect triage (2026-11-26)

Read-only code audit comparing Geo-Grapher Phase 6–7 (`e71967a`) and v1.1 contracts against GT6 (`query-graph`) and GT5 (`federated-search`), plus triage of the four deferred defects from the systems-analysis README (report ([archived: `reports/2026-11-26-geo-grapher-inventory/README.md`](ARCHIVED.md))):
- **GT6:** graph discovery (`list_graphs`), label/alias resolution, consumer-role/profile enforcement, paginated `search_entities`, token budgets/profile ceilings/`GreedyPacker`, `compile_task_packet`, and `cite_as` handles **exist**; `list_graphs` paging (`G-QRY-01`, **partly**) and single-item outline + part-handle fallback (`G-QRY-02`, **missing**) remain open.
- **GT5:** bounded 2–8 graph `federated_search` (`pc-mckp-v1`), bridge candidate scoring, catalog/HTTP `bridge_proposals` review + declared `bridges` + `lineage.py` staleness, and `cross_graph` analysis **exist**; inline accepted bridges in `federated_search` (**partly**), Oracle Tier A witness gate (**missing**), and standing-policy auto-approval (**partly**) remain open.
- **Four defects:** `t4/recon-25` (Python function deps) **confirmed** for flat MCP `direction='incoming'` lock and `DEFAULT_FILTER` dropping `candidate` edges (direct incoming calls exist); `t4/recon-26` (omitted `repo_ids`) **not reproduced** on flat MCP/`federated_search`; `t4/recon-29` (conversions persisting a source graph) **not reproduced**; `t4/recon-30` (attached repos read-only) **confirmed** on `init`/`deploy_survey` allowing direct opening/adoption of `.git` repos (attached content roots are enforced read-only).

Verified: report reviewed via DeepInfra (`deepseek-ai/DeepSeek-V4.1-Flash`, run `20261126T211011-9f8dfdb2`, \$0.00265) and locally checked against exact source lines; clean-clone full `pytest tests/test_*.py` run before commit. No source files modified.

### UC10–UC16 in systems-analysis packs (2026-11-26)

Drew the seven remaining use cases mapped on the initiators table (`UC10` through `UC16`) in both `librarian/as-is` and `librarian/to-be` packs, rendered the views, and updated the packs and initiators table (index ([archived: `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/INDEX.md`](ARCHIVED.md))):
- **`search-and-read.spec.yaml` (`UC10`):** read-only zero-generation search (`search.py`, `work_search.py`, `THIRD_PARTY_ROUTE_REQUIRED`); to-be adds Geo-Grapher `query-graph` (`UC-G3`) and Doctor repair for broken index or unreadable notes.
- **`add-project.spec.yaml` (`UC11`):** as-is walks `add_project` eight-phase session gates (`phases.yaml`, `session.py`); to-be commissions one envelope, delegates supplied sources through `ingestion` (`UC1`), checks via `oracle`, and sends promotion to `agenda`.
- **`suggest.spec.yaml` (`UC12`):** as-is walks `suggest` phases with silent `read_project` fallback; to-be logs workspace-access gaps explicitly, checks via `oracle`, and lands promotion on `agenda`.
- **`start-pursuit.spec.yaml` (`UC13`):** as-is walks `start_pursuit` (`frame`, `inventory`, `plan`, `seed`, `check_out`); to-be routes seeds cleanly through `ingestion` and unified `agenda` milestones.
- **`study-topic.spec.yaml` (`UC14`):** named `study-topic` rather than `learn` to avoid colliding with `UC-L` (`learn.spec.yaml`); covers `learn` tutoring phases (`goal`, `baseline`, `focus`, `practice`, `consolidate`, `next`) with to-be Oracle citation checks and agenda review scheduling.
- **`add-capability.spec.yaml` (`UC15`):** as-is walks `add_capability` (`candidate`, `assess`, `propose`, `install`, `check_out`) with `capability_install`; to-be assesses via `ingestion` + `oracle` and holds high-risk installs on the Owner's `agenda`.
- **`scheduled-pipeline.spec.yaml` (`UC16`):** as-is covers `weekly-review` and `clear-enrichment-backlog` (`workflows.py` MF-017/MF-018, `MAX_EACH = 200`); to-be routes unattended high-risk holds/pauses to `agenda` and mapped shortfalls to `doctor`.

Protected files (`stages.table.yaml`, `stages.md`, `builds-on.table.yaml`, `builds-on.md`, `weaknesses.yaml`, `handles.yaml`) were left untouched. Reviewed via DeepInfra (`deepseek-ai/DeepSeek-V4-Pro`, run `20261126T213009-f4d7aedd`, \$0.03774): confirmed zero gate/filename/outcome mismatches. `render_pack.py --all` and `render_pack.py --check --all` pass with `0 errors, 0 warnings` across all 4 packs; `pytest tests/test_packs.py` passes (3 passed); clean-clone full `pytest tests/test_*.py` run before commit.

### M1a Web UI browser verification (2026-11-26)

Verified all four M1a Web UI behaviours against live disposable Core instances (`tests/folder_review_demo.py`, zero model calls, temp dir on `G:\Librarian-work\tmp`, report ([archived: `reports/2026-11-26-m1a-browser-check/README.md`](ARCHIVED.md))):
- **`ui/folders-smoke.mjs`:** updated fixture root guard to allow `G:\Librarian-work\tmp` alongside `G:\Libraries\_qa` and wait for async waiting-filter re-renders before expanding `details.lib-inherited-folders` (`PASS`).
- **`ui/m1a-smoke.mjs`:** added repeatable Playwright verification + 6 screenshots confirming: (1) finished `gather-agenda` chip `Details` button opens the `run_status` modal dialog; (2) stale-revision `409` on `Accept as captured` -> `"Reload item, keeping your edits"` preserves the edited `Bottom Line` (`#lib-bl`); (3) `"Which sources"` exposes `processing` (`Being ingested`) and `accepted` (`Accepted into the library`) and lists newly accepted `m1a-fixture`; (4) folder cards render `"Selected for the description batch; not decided yet"` separately from `"Decided and applied by a person"`.
- **Clean-clone verification:** both browser smokes pass with zero `pageerror`s and zero unexpected console errors; full `pytest tests/test_*.py` run before commit. No `src/resource_librarian/` files modified.

### Obsidian plugin rebuild and deployment (2026-11-26)

Rebuilt `obsidian/dist/` from current `ui/src/` and `obsidian/src/` (`cd obsidian && npm ci && npm run check && node build.mjs`) and reviewed the diff (`obsidian/dist/main.js` +1,247/-147 lines across M1a and prior November UI updates, `obsidian/dist/styles.css` +49 lines preserving `.lib-*` namespacing and `@container` width rules; `manifest.json` unchanged):
- Verified `Reload item, keeping your edits`, `Details of `, `Being ingested`, `Accepted into the library`, `Select for the description batch`, and Core `state_label` wiring in `obsidian/dist/main.js`.
- Verified `tests/test_obsidian_adapter_contract.py` (**10 passed in 0.12s**) and `node ui/obsidian-view-smoke.mjs` (**passed**), plus full clean-clone `pytest tests/test_*.py` before commit.
- Backed up the prior `E:\Librarian ACCEPT-02 Vault\.obsidian\plugins\librarian\{main.js,manifest.json,styles.css}` to `G:\Librarian-work\obsidian-backup-2026-11-26\` (leaving `data.json` untouched) and deployed the rebuilt `obsidian/dist/` files with matching SHA-256 checksums.
- **Not verified here (for Owner):** opening `E:\Librarian ACCEPT-02 Vault` in the desktop Obsidian GUI to verify live views open with zero runtime console errors.

### UC10–UC16 semantic corrections & Brief 2 report-first qualification (2026-11-26)

Addressed the post-review findings on Briefs 5 and 2 (committed before Brief 4 UI verification):
- **UC16 `to-be/scheduled-pipeline.spec.yaml`:** eliminated the `holditem -> ref_agenda -> receipt -> e1` bypass for both `success` and `nothing held`. `ref_agenda` now requires the held operation and recorded resume point (`reconcile` reconciles unknown writes `applied`/`retry` and rejoins `run` -> `dstep` -> `ref_oracle`); `nothing held` checks verified completion evidence (`devidence`) before rejoining `dstep` -> `ref_oracle`, or keeps the run paused (`e_paused`) if unverified; `ref_oracle` is the sole path into `receipt -> e1`. Explicitly labelled the `MAX_EACH = 200` hold/refusal bound as a behavior change vs. as-is truncation shipping in report mode first.
- **UC16 `as-is/scheduled-pipeline.spec.yaml` & `pack.yaml`:** moved `MAX_EACH = 200` slicing (`considered`, `truncated`) from `dpin` admission into `runsteps` execution loop (`workflows.py:1030-1043`), moved durable dispatch/done, `outcome_unknown` recovery, and scripted declared routes into `Core`, and restricted `Model host` strictly to reasoned `Router.choose` (`workflows.py:1177`).
- **UC10–UC15 semantic fixes (`as-is` & `to-be`):** removed every `ref_agenda` / `ref_oracle` pause bypass across `add-project`, `suggest`, `start-pursuit`, and `add-capability` (separating pre-Oracle holds from post-Oracle agenda promotion and requiring verified completion evidence on `nothing held`); harmonized `ref_ingest` in `to-be/start-pursuit.spec.yaml` to `Core`; aligned `as-is` `add-project`, `suggest`, `start-pursuit`, `study-topic`, and `add-capability` lanes/step order with `phases.yaml`, `session.py`, and `capabilities.py`; fixed `to-be/search-and-read` `ref_graph` refusal routing to `e_refused`.
- **Brief 2 (`reports/2026-11-26-geo-grapher-inventory/README.md`):** recorded the delegation brief's report-mode-first qualification on `.git` repository adoption blocking (`t4/recon-30`) so acceptance of the inventory preserves that precondition.
- **Adversarial DeepInfra review & pack checks:** audited via `DeepSeek-V4-Pro` (run `20261126T225132-53cb2e85`, \$0.04603, caught UC13 `ref_ingest` lane mismatch) and `Qwen3-Coder-480B` (run `20261126T225424-981b9227`, \$0.00483, confirmed as-is UC10–UC16 alignment); `render_pack.py --check --all` (`0 errors, 0 warnings`) and `pytest tests/test_packs.py` (`3 passed`) verified cleanly. Protected files (`stages.*`, `builds-on.*`, `weaknesses.yaml`, `handles.yaml`) untouched.

### M1a Web UI processing-filter mutual-exclusion check (2026-11-26)

Updated `ui/m1a-smoke.mjs` and report ([archived: `reports/2026-11-26-m1a-browser-check/README.md`](ARCHIVED.md)) after review to verify mutual exclusion between two distinct fixtures under `"Which sources"`:
- Seeded `m1a-processing-fixture-*` (`status="processing"`, `batch="batch-m1a-demo"`) alongside `m1a-accepted-fixture-*` (`status="accepted"`).
- Under `processing` (`Being ingested`), asserted the processing row renders with `"Being ingested in batch-m1a-demo."` while the accepted row count is `0`; under `accepted` (`Accepted into the library`), asserted the accepted row renders while the processing row count is `0`.
- Re-ran both `ui/folders-smoke.mjs` and `ui/m1a-smoke.mjs` against fresh `tests/folder_review_demo.py` instances (`PASS`, 0 `pageerror`s, 0 unexpected console errors) and full clean-clone `pytest tests/test_*.py`. No `src/resource_librarian/` files modified.

### Delegation finishing checks (26 November 2026)

UC16 routes both a failed step and an Oracle shortfall through ticket classification. Core sends mapped remedies to Doctor, assigns unmapped failures to the Lead with their resume point, and immediately alerts the Owner on critical unattended failures.

In desktop Obsidian 1.15.1 the deployed b49b6cf plugin loaded in E:\Librarian ACCEPT-02 Vault. The adapter recovered a stale Core lease through its recovery control. Staging, Search and Chat rendered in the connected library with zero console errors or uncaught page exceptions observed during those interactions. The deployed main.js SHA-256 matched the branch build (BD6CC6D361BA634345FFF6329342699895192C0772DC972F88DC37C2F4ED2322). The desktop screenshot and fresh folder and M1a browser captures are under G:\Librarian-work\tmp\finisher-browser.

### Review of the delegated work, and M5's second part (2026-11-27)

**The delegated branches were reviewed, and are not merged here** (the Owner decides that, and the pushes).

`antigravity/delegated-2026-11-26` (`15b5c12`, Librarian), branched from `b583f03`:
- the UC10–UC16 specs and views, with the scheduled-pipeline correction;
- the Geo-Grapher inventory and defect triage;
- the M1a browser check, with repeatable smoke scripts and screenshots;
- the Obsidian rebuild, with its desktop acceptance.

It touches no `src/` or `tests/` file. Its §19 entries will conflict, in text only, with the M4 and M5 entries here when merged. Its triage confirms one defect worth scheduling: Geo-Grapher's flat MCP tools drop incoming Python dependencies.

`antigravity/geo-g1-g3-g2` (`0dcfb9a`, Geo-Grapher), from `e71967a`:
- v1.2 receipt schemas and fixtures;
- receipts on graph building and paper import, with distinct statuses (complete, partial, refused, not applicable) and a paper's `content_coverage`;
- hosted CI.

It is checked against what the Librarian reads today:
- `batch._publish` still gets `published`, `graph_id`, `documents` and `paper_database`;
- a graph's `coverage` becomes structured, with its note moved to `coverage_note`. The Librarian reads neither.

So the branch is compatible. Its suite: 971 passed.

**M5, second part:**
- **Stored links (W-CIT-01).**
  - The publish stage keeps the v1.2 receipt's `document_id`, `cite_as`, `status` and `content_coverage`. An older wheel returns none of them, and nothing changes.
  - The finished item keeps its publication, and acceptance writes `graph_paper: <cite_as>` to the Source note.
  - `graph_evidence.resolve` finds a paper's note by that stored link first, so a renamed note keeps its paper. The title match stays the fallback.
- **The provisional projection (W-PAR-01).** The parse stage's paper projection is marked `provisional` in the batch's record. Only the publish stage's rewrite is ever published. Geo-Grapher's file format is unchanged.
- **Folder drafts (W-BAT-01).** `FOLDER_DRAFT_FAILED` now carries the Clerk's status and problem.
  - Evidence: all ten failures were in one batch, on 16 November at 18:34 (Resource-Library), about a second each. Fixes to over-long fields (`acdde33`) and stated totals (`bfdf1b5`) landed later that day.
  - Four direct re-runs on the same Clerk model pass today, for under a cent.
  - The likeliest cause is the over-long description, but it cannot be confirmed: the reason was dropped.
- **Findability (W-ACC-02).** An accepted note that is not findable opens a `mapped_shortfall` ticket for the Doctor's reindex remedy (R5).

Not yet:
- readable titles and semantic metadata;
- spend reserved before each call;
- the acceptance run on the fixed folder, which needs the new wheel installed.

Tests: `test_m5_batch.py` (+5); the access declaration for `staging_decide`.

### M5, third part: readable titles, and the ceiling before each call (2026-11-27)

**Readable titles** (as-is W-INT-01). `intake.readable_title` gives a captured file its title. There is no model call:
- a PDF's own metadata title when it is meaningful (at least two words, not "Untitled" or "Microsoft Word - ...", and not the file name itself);
- otherwise the file's working title with underscores read as spaces, so `Optimizing_Queries_with_Many-to-Many_Joins.pdf` reads "Optimizing Queries with Many-to-Many Joins".

The note's name stays the file's working title, so the duplicate checks by name are unchanged. The near-duplicate check by title already treats underscores as spaces.

**The ceiling before each call** (as-is MC-10).
- `UsageLog.spent` counts spend as `spent_usd` does, but reads only the lines appended since its last call, so every writer is seen, `record_call` included. `UsageLog.over_ceiling` compares that spend with `[budget] ceiling_usd`.
- The Clerk and Scribe profile guard (`_background_profile_guard`) now refuses a call once the person's own ceiling is reached. The task queues and resumes after the ceiling is raised.
- Before this, the ceiling was checked only between batch items, so one long item could spend past it.
- It does not reserve a call's estimated cost against the ceiling. The profiles' own cost budgets already do that per call.

**Not yet:**
- semantic metadata (W-REA-02), a new model step and so new spend: the Owner's decision;
- the fixed-folder acceptance run, which needs the new Geo-Grapher wheel installed.

Tests: `test_m5_batch.py` (+2).

### M5 acceptance run: the fixed test folder, end to end (2026-11-27)

The 8 PDFs of `E:\DataManagement-Retrieval-Routing-and-Graph-Query-Systems` were brought into a new library at `G:\Librarian-work\m5-acceptance` through an in-process Core with its vault writer live:
- Geo-Grapher was the 0dcfb9a wheel (v1.2 receipts), in a separate runtime.
- Clerk and Scribe were DeepInfra Gemma 4.
- The person's steps were run as the person, in that throwaway library.

All 8 were surveyed, queued, captured, read, reviewed, published and accepted, each note with its `graph_paper` link. The ledger reconciles, with nothing unaccounted. Spend: $0.154 (Clerk 780 calls, cleanup 44). The report is `reports/2026-11-27-m5-acceptance/README.md`.

**Fixed, each with a test that fails on the previous code:**
- **The runners are orchestrators.** `run_workflow`, `run_pipeline` and `run_resume` ran inside one writer operation, so `ingest-folder`'s `folder_survey` was refused `ORCHESTRATION_CONTEXT` in the Core. Their access-review rows were refreshed: fingerprint and line only.
- **The ledger reads a captured source's `file`,** not only the queued `ref`. Before, every captured source was listed as unaccounted.
- **Template placeholders count as filler titles.** "Paper Title (use style: paper title)" was taken as a title.
- **A graph citation's label may hold inner spaces.** Labels are made from the library's title, and Geo-Grapher's `cite_as` repeats the label as is, so a library with a space in its title had stored links that did not resolve.

**Not covered:**
- resolving links through the live Geo-Grapher MCP server (the Core was not serving HTTP);
- the oracle (none was assigned, so the Clerk reviewed);
- W-REA-02;
- the supervised Resource-Library run.

Tests: `test_ingestion.py` (+2), `test_m5_batch.py` (+1, and one extended), `test_macro_permissions.py` (allow-list).

### Regression audit of M0–M5, and the order of authority (2026-11-27)

The Owner had asked twice that the hardening pass lose nothing, and no one had checked. `04acfe4` (before the plan) was compared with `3ac06bb` (after the M5 acceptance run) by `scripts/regression_audit.py`, added here. It covered:
- the tool surface, rules, routes and model task names;
- standard workflows, pipelines and macros;
- every module's functions, signatures and constants;
- batch stages, recipes and dependencies by value;
- roles and profiles;
- deleted tests, assertions and documentation lines.

**Nothing removed:**
- no tool, parameter, default, rule, route, task name, standard definition, stage or profile;
- no change at all to the adapter layers (`adapters/`, `providers`, `service_adapters`, `model_invocation`, `mcp_client`, `mcp_server`, `geo_service`);
- no change to the analysis modules (`deep_read`, `lenses`, `dik`, `clerk`, `effort`, `profiles`, `ocr`, `pdf_markdown`, `index`, `search`).

The report is `reports/2026-11-27-regression-audit/README.md`.

**Two regressions, fixed:**
- **The near-duplicate warning at capture** compared only the readable title (M5.3). A PDF with a metadata title was no longer flagged as a second copy of a held file. It matches on the working title again.
- **The tier-order correction of 26 November** had dropped the policy's safeguard that existing role slots, profiles and gates keep their behaviour until an explicit change, and proofreading as a tier-2 duty. Both are restored.

**The order of authority** (Owner, 27 November), now in the implementation plan §0:
1. the existing specifications (Research Pipeline requirements and addendum of 30 September, each library's Note Content Model, the policy, this plan);
2. then the code;
3. then the packs, which map them.

Two related changes:
- **The plan's "Old paths retire" rule** becomes "nothing is removed for being old", and the before/after audit is a gate at every milestone.
- **Semantic metadata (W-REA-02)** is recorded as specified since 30 September (Research Pipeline §3.4 and §4.3 step 5, Addendum R16) and as an extension of `batch._metadata`. It is not an Owner decision.

Tests: `test_ingest_service.py` (+1).

### M5, fourth part: semantic metadata from the read (2026-11-27)

As-is W-REA-02, specified since 30 September (Research Pipeline §3.4 and §4.3 step 5, Addendum R16). It extends `batch._metadata` and keeps all it did: the literal Data facts, the unknown required fields from `readiness`, and `metadata_proposals` confirmed at acceptance.

**What already existed.** Capture already asked the Clerk each still-unknown axis, and the topic, as closed choices with verified quotes (`intake.describe`). So the as-is register's "no semantic metadata step" was incomplete. Those tasks saw what capture fetched; for a PDF, that is its opening.

**What is new.** After the full read, the metadata stage asks the same tasks (`clerk.axis`, `clerk.topic`) for what is still unknown, with the Data and Information records as the evidence (`_records_listing`, one line per record, headed by its id; records not examined are left out):
- a value is one of the library's permitted values, so a single source never adds one;
- its quote must be found in the records, and is kept in `metadata_evidence` with the records' ids and locators;
- an unconfident or unsupported answer leaves the field Unknown;
- a field set by capture or the person is never asked or replaced;
- no need or project reaches the task;
- with no Clerk answer, the waiting tasks are recorded (`metadata_waiting`), as capture records its own.

The stage still completes when its tasks wait, because a queued stage would mark a fully read source `partial`, and metadata is not reading. Staging's `readiness` list is updated when a field is filled.

**The contract.** `standard/stages.yaml`'s metadata stage is now recipe 2, a model stage, `after: [data, relate]`, `role: clerk`.
- It runs on the Clerk's route, as `relate` does: the code's convention, not the pack's Scribe lane.
- Under MF-020, the recipe bump means a source approved again after this re-runs its metadata stage, and the stages keyed after it (review, publish), once.

**Not yet:** free-text required fields (a paper's identifier, authors, year) after capture. The acceptance run's arXiv files were captured as `document`, which has no such fields.

**A live check** (DeepInfra `google/gemma-4-26B-A4B-it`, 3 calls, under $0.01). Geo-Grapher's own facts were written as Data records in dik's kinds and asked three repository axes. The script is `G:\Librarian-work\md-live\live_axis.py`.
- `interface_protocol` came back CLI and `data_locality` Local_First. Both were confident, quoted word for word from the right record (`entry_point:geographer`, `setting:GEOGRAPHER_HOME`).
- `deployment_target` came back unconfident: the model leaned to "Server" from "the MCP server". So it stays Unknown.
- No library on G: holds a repository Data record today, so the check could not use a real one.

Tests: `test_metadata_stage.py` (7, new); `test_stages.py` (the recipe pin, now 2 for metadata).

### M5, fifth part: the planted cases, and three faults they found (2026-11-27)

`tests/test_m5_planted.py` runs M5's five planted cases through `App.person_call`, with the Core's writer live:
- survey;
- the Clerk's folder draft, which checks sensitivity;
- `ingest-folder` (policy acceptance under promotion mode agent, then queueing and capture);
- approval, the batch, and acceptance.

Only the outside services are stood in for:
- **the Clerk and the PDF cleanup model** are scripted, so they take the standalone endpoint contract, not the Core's per-route qualification gate. The acceptance run passed that gate with DeepInfra;
- **Geo-Grapher's** workspace plan, folder application and paper publication return v1.2-shaped results.

All five pass.

1. **One folder held while its siblings continue.** A sensitive folder is held, and its siblings' documents are queued, captured and read.
   - Fixed: the held card used to be returned once and then forgotten. Each held card is now a ticket (`tools/folders.py`).
     - A sensitivity, link or authorship hold is a `reserved_decision` on the person's agenda.
     - A card not yet checked, stale or invalid is `partial_or_unmet` for the Lead, naming its remedy.
   - Deciding the card closes its ticket, by the Core's recheck.
2. **Every item held.** The run still finishes with one result, and the ledger says what waits. There is one ticket per card, and running again opens no second one.
3. **A partial source.** A scanned PDF ends `partial` while the rest are enriched.
   - Fixed: a run that leaves sources partial now raises one `partial_or_unmet` ticket for the run (`batch._partial_ticket`). It is one per run, not one per source, so the agenda is never flooded.
   - The next run's recheck closes it once none of those sources is partial.
4. **Cancel and resume.** Fixed: a run resumed after parse used to re-run validate, parse and the whole read of the stopped source, model calls included. This was a pre-existing fault, from before M0. Two causes:
   - **`clean_file` was in every stage's completion key**, and parse writes it. Now `batch._keyed_identity` leaves what a stage or a later stage writes out of that stage's key (`KEY_OUTPUTS`, `clean_file` only).
     - The original `file` stays in every key, so a changed PDF still re-runs parse.
     - First-run keys are unchanged, because they were taken before parse wrote `clean_file`.
     - A conversion that lost its page anchors still re-runs parse (2026-11-16), by its marker.
   - **A `not_applicable` stage was never reused** (for example, `relate` for a single-part source), so the stages after it ran again. With an unchanged key it is now reused like `complete` (`REUSABLE`), and its key is recorded.

   One cost: a source approved again after an earlier re-run may re-run parse once, because its stored parse key was taken with `clean_file`.
5. **The link kept through acceptance.** Each accepted note's `graph_paper` is its own receipt's `cite_as`, one paper per note. The ledger reconciles, with nothing unaccounted.

**Found, not fixed (a remedy that is plan work):** the `ingest-folder` pipeline has no folder-draft step, so under agent mode every card not drafted is held. It is now held with a ticket naming the draft.

Access-review rows refreshed for `folder_accept` and `folder_accept_policy` (fingerprint and line only).

Tests: `test_m5_planted.py` (5, new), `test_m5_batch.py` (+1, keys). Each fails on the previous code.

### M5, sixth part: the folder draft step (2026-11-27)

The planted cases found that `ingest-folder` never drafted folder cards. Under promotion mode agent, policy acceptance therefore held every card not yet drafted ("sensitivity not yet checked"), and nothing was described (M5's floor is 90% of non-excluded folders, with no silent failure; as-is W-BAT-01).

**The tool.** `folder_draft_pending(root, approve_spend, limit)` runs the existing `folder_draft` card by card, as `folder_queue_accepted` runs `folder_queue_sources`.
- It drafts each card under the root that is waiting, undecided, not inherited, not excluded and not yet checked.
- Each call has the caller's own authority, so `folder_draft`'s gates all hold: spend approval, the owner's approval of a real Clerk route (`[folders] production_drafting`), and its provenance and sensitivity checks.
- Without `approve_spend` it refuses `SPEND_APPROVAL_REQUIRED`.
- A card the Clerk finds sensitive is reported as held.
- A failed draft says why, and the others go on; a refusal that would repeat for every card is reported once.
- A drafted card is never drafted again, so never paid for twice.

**The pipeline.** `ingest-folder` gains a `draft` step between survey and policy acceptance.
- It runs only when the commissioner passes `approve_folder_drafts: true`. The default is false, which leaves the run as before, and each undrafted card is then held with a ticket naming the draft.
- The pipeline's side effects now include `external_write`, so in Ask mode a person is asked before it runs, as for any run that can spend.

`actions.yaml` declares the tool as `[staging, outside]`, as `folder_draft` is; it has an access-review row modelled on `folder_draft`'s and is on the orchestrator allow-list.

Tests: `test_m5_planted.py` (+3), with the planted cases now drafting through the pipeline:
- every waiting folder is described when the spend is approved, and a second run drafts nothing;
- without approval, nothing is drafted and each card is held with its remedy;
- a refusal common to every card (no approval of the real Clerk route) is said once.

### M5 folder-draft run: the fixed test folder, drafts approved (2026-11-27)

`ingest-folder` with `approve_folder_drafts: true` ran on the fixed test folder (8 PDFs, 3 cards) in a new library at `G:\Librarian-work\m5-draft-run`.
- Promotion mode was `agent`, and `[folders] production_drafting = true`: the Owner's settings for this throwaway library.
- The real Clerk was DeepInfra Gemma 4, through the Core's per-route profile gate.
- Geo-Grapher was the 0dcfb9a runtime.

**Result:**
- **Drafts:** all 3 non-excluded cards were described and checked (100% against M5's 90% floor), and each description states only the inventory's counts and passed provenance.
- **Decisions:** all 3 were decided by policy, with nothing held and no tickets.
- **Capture:** the 8 documents were queued and captured, and the ledger reconciles (8 staged, none unaccounted).
- **Cost:** $0.0071 in 102 s. Drafting itself was 6 calls, under $0.001.

The report is `reports/2026-11-27-m5-draft-run/README.md`.

**For the Owner:** the root card `.` was accepted as `own-current`, Geo-Grapher's suggestion, which the policy takes as it stands. Every file sits in the decided subfolders, so no document is mislabelled here. Holding such a root card, or suggesting from the subfolders, would be a policy or Geo-Grapher change.

### Folder decisions cover the content they were made on (2026-11-27)

**The Owner's decision.** The root card the policy accepted as Geo-Grapher suggested (`own-current`) is kept, "as long as no conflicts arise from any changes to the content of the folder".

**The conflict it found.** After a content change (a file added or edited), a re-survey re-staged a decided card, keeping its decision only as `previous_decision`, and policy acceptance re-decided it from the suggestion. So:
- a file added directly to a root of decided subfolders was silently taken as the owner's own work;
- a person's decision was replaced after its folder changed, against `accept_by_policy`'s own rule ("a person's decision is never replaced").

**The fix** (`folder_review`):
- the survey records whether a changed card's decision covered files of its own (`change.had_own_files`; decided subfolders are left out, as `classify_change` already does);
- policy acceptance holds a changed card whose earlier decision was a person's, or rested on its decided subfolders alone;
- either hold is a `reserved_decision` ticket on the person's agenda;
- every other policy-decided card is decided again by the policy, as before, so adding papers to a reference folder stays automatic.

The rule is in `docs/policy/agent-roles-and-authority.md`, under "A connected folder is the person's decision".

Tests: `test_m5_planted.py` (+3). The root and person cases fail on the previous code; the reference-folder case passes on both. The planted plan now gives the root its own card, as the real plan did.

### M5, seventh part: the batch from the pipeline (2026-11-27)

Approving staged sources into the batch and starting it are high-risk decisions (they commit spend). Starting has always been the person's: `process_approved` is curate tier, per Research Pipeline §4.2. The commission that would let tier 0 decide them is M2 item 1, not yet built. So this widens no one's authority.

**`ingestion_begin(root)`** (`tools/folders.py`) is the new last decision step of `ingest-folder`. It runs when the commissioner passes `start_batch: true`; the default leaves the run as before.
- **The person's own run** approves the root's staged sources through `staging_decide`, then begins the batch in the background through `process_approved`. Both keep their existing checks.
  - A source marked sensitive is never approved here: a person reviews it on its own.
  - The sources come from `ingestion.staged_under`, which matches documents as the ledger does.
- **Any other caller's run** (an agent through MCP, or a declared agent on the Core API) changes nothing. It raises one `reserved_decision` ticket on the person's agenda, listing the sources, and the rest of its run goes on. This follows the policy "High risk when no tier 0 oversees".
- **The hold closes** by the Core's recheck: when the person's own run begins the batch, or at the end of a batch run once none of its sources is still staged (`batch._partial_ticket`).

The tool is declared in `actions.yaml` as `[staging, outside]`; it has an access-review row and is on the orchestrator allow-list.

Tests: `test_m5_planted.py` (+3):
- the person's own run approves and begins, and the batch finishes as before;
- an agent's run holds the decision, and the person's decision in Staging closes the hold;
- a sensitive source is never approved by the pipeline.

**Not yet:** tier 0 deciding it under a commission (M2 item 1). Until then, the done-when "at most 2 tier-0 turns" for a commissioned ingestion is not shown.

### M5, eighth part: papers from their own PDFs (2026-11-27)

The content model defines a paper as "a paper, preprint or book chapter with a bibliographic identifier". The M5 acceptance run's arXiv preprints were captured as `document`, so they had no identifier, authors or year: capture filled those only when it was given an arXiv id or DOI as the reference. The Owner chose the recommended design on 27 November.

**`intake.paper_from_file`**, after `fetch_file`, for a PDF:
- **Finding the id.** It looks for the PDF's own identifier: arXiv's first-page stamp ("arXiv:2405.14831v3 [cs.DB]"), a DOI in the first page, or an arXiv id in the file name.
- **The lookup.** Up to three candidates are looked up with the existing `fetch_arxiv` and `fetch_doi`, each into its own evidence store.
- **The match.** A record is kept only when its title appears in the PDF's opening text, or is its readable title. So a document that only cites a DOI stays a document, with a note, and the record that did not match leaves no evidence on the source.
- **What a match changes.** The source becomes kind `paper`, with the record's title, identifier, authors, year, paper kind and venue, and its abstract.
  - Without an abstract in the record, the PDF's opening is used, so the paper's required `Claim` section is still drawn.
  - The file's name, `file:` identity, evidence and text-quality verdict are kept, so duplicate checks are unchanged.
- **The marking.** The staged item says where the fields came from (`paper_check`, and `metadata_proposals` for each paper field): proposals confirmed when the person accepts.
- **Failure.** A lookup that fails never fails the capture: the file stays a document, with a note.
- **The batch.** It reads a `paper` with a file exactly as a `document` (`batch._data`).

**Live check** (real arXiv and Crossref, free; fetch and check only). Of the fixed folder's 8 PDFs:
- 6 became papers, each from its own arXiv stamp, with the record's title, id, year and authors. "EXT O3 2405.14831 HippoRAG" became "HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models", 2024, 5 authors.
- The EBSCO and IJES journal PDFs name no identifier in their opening, and stayed documents.
- None was misidentified.

Tests: `test_paper_from_file.py` (6, new):
- an arXiv stamp, and an id in the file name;
- a cited DOI that stays a document;
- a failed lookup;
- no identifier, and no lookup;
- a DOI record without an abstract.

### Branch vs. `master` audit (`c4eb76f..383a3d1` and `origin/master` `f8dc6b8`, 2026-11-27)

Extended the regression audit (report ([archived: `reports/2026-11-27-branch-vs-master-audit/README.md`](ARCHIVED.md))) on local branch `audit/branch-vs-master` from `383a3d1`:
- **Part A (`c4eb76f..383a3d1`, 167 commits):** Compared `c4eb76f` vs `383a3d1` using `scripts/regression_audit.py`, accounted for all 53 surface/constant/standard differences and `deletions` entries as `intended`, read all deletion hunks in changed `src/resource_librarian/` modules, and loaded sanitized copies of all 4 live vaults' `.librarian/` state on `G:` (`Resource-Library`, `Parallax`, `Nonlinear Field Lab`, `Librarian ACCEPT-02 Vault`; 0 live paths retained, 32/32 sessions, all role routes/checkpoints/SQLite stores `ok`). Zero source regressions found (`0 lost`, `0 unclear`).
- **Part B (`c4eb76f..f8dc6b8` vs `c4eb76f..383a3d1`):** Distinguished public-curation removals in `origin/master` `f8dc6b8` (576 internal reports/docs + `.gitignore` swap) from tip-to-tip differences; `0` files added or modified in `f8dc6b8` are absent on `383a3d1` (87 identical, 64 strictly newer on `383a3d1`). Recorded bidirectional merge-loss analysis and Owner decision list without merging.

### Original specs vs. `to-be` packs audit (Brief 2, 2026-11-27)

Completed a strictly read-only bidirectional audit (report ([archived: `reports/2026-11-27-spec-vs-pack/README.md`](ARCHIVED.md)), appendix ([archived: `reports/2026-11-27-spec-vs-pack/APPENDIX.md`](ARCHIVED.md)), machine-readable matrix ([archived: `reports/2026-11-27-spec-vs-pack/trace-matrix.json`](ARCHIVED.md))) across all `29` `.spec.yaml` files (`500` non-start/end step records) and all `51` `handles` + `3` `open` entries (`54` records; `554` records total) in `reports/2026-11-25-systems-analysis-finalisation/librarian/to-be/` against original V2 specs (`Requirements 2026-09-30`, `Addendum R1–R17`, `Parity Ledger`, `Finalisation Assessment`, `Co-work Roadmap`), starter & per-library Content Models, `docs/policy/`, and implementing code at `383a3d1`:
- Highlighted confirmed M5 findings for Claude at the top (`paper-publication:dpub` / `W-PUB-02` vs `paper_graph.py:175-194`, unwired `unlinked_paper` ticket in `standard/tickets.yaml:36`, `metadata` `role: clerk` vs Scribe in `stages.yaml:47`/`batch.py:_metadata:539`, `acceptance.enforce: report` vs `W-STI-01`, `folder-review` `folderscreen`/`target_groups` gaps, `batch-enrichment` Scribe/ticket gaps, and `Resource-Library` per-vault Content Model delta).
- Traced every step and handle with strictly the four brief verdicts (`Steps`: `327 agrees`, `75 the pack is less precise`, `85 no original specification`, `13 diverges`; `Handles/Open`: `36 agrees`, `7 no original specification`, `11 diverges`) plus a separate, evidence-tightened `Runtime Status` (`Steps`: `41 implemented`, `260 partial`, `199 missing`; `Handles/Open`: `11 implemented`, `29 partial`, `14 missing`), kept implementation paths/symbols strictly in `code_evidence` (not `authoritative_clause`), documented reverse omissions (`R1–R8`), separated Rank 1/2 policy supersessions from `6` cited Owner decisions (`D1–D6`, separating intended Clerk responsibility vs. stale tier-2 label on `source-reading:metapropose`), and fixed `Addendum R8`/`R11`/`R15` references.

### Obsidian plugin & Web UI before/after audit (Brief 3, 2026-11-27)

Completed the before/after UI and Obsidian plugin audit (report ([archived: `reports/2026-11-27-ui-plugin-audit/README.md`](ARCHIVED.md))) on local branch `audit/branch-vs-master`:
- Diffed `obsidian/src/` and `ui/src/` across `04acfe4..383a3d1` and `c4eb76f..383a3d1` (`136` deleted source lines across 10 `ui/src/` files accounted as intended), verified `82 / 82` `/api/` call patterns against `src/resource_librarian/app.py`, and rebuilt both packages from lockfiles (`npm ci && npm run build`) in scratch (`0` line-normalized diff lines vs committed `app.js`/`main.js`; SHA-256 identical CSS/HTML/manifest).
- Executed `obsidian-view-smoke.mjs`, `m1a-smoke.mjs`, `folders-smoke.mjs`, all 5 `phase8-*` standalone smokes, `permissions-staging-smoke.mjs`, and scratch-pathed `staging-race-check.mjs` against rebuilt bundles (**10/10 PASS**, zero models, zero live vaults). Documented `run-smoke.mjs` (`tests/ui_demo_core.py:280` missing `actor=None` + `smoke.mjs:599` stale `text=Accepted` selector), `live-permissions-staging-check.mjs`, and wheel-only smokes (`packaged-smoke.mjs`, `phase8-woven-smoke.mjs`) as explicit coverage gaps; `0` shipping regressions found.

### Geo-Grapher G4 implementation and G5 read-only measurement (Brief 4, 2026-11-27)

Completed Brief 4 across two isolated local feature branches without pushing:
- **Part A — Geo-Grapher G4 (`G:\Librarian-work\geo-grapher-g4`, `feat/g4-incremental-groups` at `b39897f` from `0dcfb9a`; prior `de97dbe`, `846c4b1`):** Implemented single-group incremental apply (`target_groups` with move/exclusion transition detection leaving siblings intact), cross-process `group_write_lock` + `bounded_concurrency_slot` + `catalog_write_lock`, pre-lock vs. locked baseline membership/existence/`created_at` checks and conditional catalog CAS guards (`GROUP_STALE_CONFLICT`) on both publication (including concurrent added-folder membership refusal) and group retirement (refusing on concurrent new-root or same-root modified/unmodified updates while preserving `target_groups=None` full-review retirement), SQLite `atomic_transaction` + `publication_tickets`, parser/normalizer version invalidation, snapshot-scoped `entity_identity_map` + `lineage.py` alias resolution preserving accepted inbound bridge state across unique renames (while duplicates stay ambiguous and pinned historical queries keep literal original IDs), `5 GiB` disk reserve checks, paper CAS retry + `paper_import_staging` cleanup, and opt-in `prune_snapshots` / `prune_paper_generations` (`allow_prune=False` default). Verified `0` diffs on `contracts/`, `0` removed public symbols/routes/CLI/MCP tools, `npm ci && npm run build` pass (`✓ built in 797ms`), and unified full unit suite **`988 passed, 2 skipped, 2 deselected in 169.32s`** with Windows junction tests running together (hosted CI pending authorized push; explicit rename exception documented for Owner acceptance of alias-based continuity vs. literal ID across rename).
- **Part B — Geo-Grapher G5 read-only measurement (report ([archived: `reports/2026-11-27-geo-g5-measurement/README.md`](ARCHIVED.md))):** Measured `5` libraries (`m5-acceptance`, `Resource-Library`, `Parallax`, `Nonlinear Field Lab`, `E:\Librarian ACCEPT-02 Vault`) with `0` writable DB opens, `0` checkpoints, and `0` deletions: `52` code DBs (`81,724,981,248` B sqlite, `136,024` B wal, `1,572,864` B shm), `20` active paper DBs (`43,532,288` B sqlite, `0` B wal, `262,144` B shm), and `214` retained paper DBs (`1,202,171,904` B sqlite, `0` B wal, `7,012,352` B shm; `28.62x` aggregate amplification / `96.51%` retained). Confirmed `234 / 234` `1:1` timestamp correlation (`<= 0.94 s`) with `.librarian/runs/*.jsonl` publish events, documented `G:\Libraries\_geo-hub` (`956,797,041` B total, `1` distinct code DB `librarian-v2` + `0` paper DBs + `0` references to/from the 5 libraries) as a separate non-library store with zero double-counting, tabulated explicit **Estimated** $O(N^2)$ growth projections for `N=100..1000`, and mapped all `11` rows of `incremental-safety.md`.

### Review of the delegated work of 27 November, and the Owner's decisions (2026-11-27)

The four delegated briefs were reviewed against their own claims, not taken on trust.
- **Brief 1, the branch against `master`.** Its Part A finds 0 unrecorded losses since the merge base. For Part B, every file `master` (`f8dc6b8`) adds, 71 of them, exists on the branch, and every file `master` modifies was also changed on the branch: both checked.
  - Its "strict superset" holds by content, not line for line. 201 lines `master` added are absent from the branch as written. Each one traced (two tests, `credentials.py`, `ui/src/folders.ts`, `export_document`) was present in another form, or deliberately replaced on 16 November (`335001a` publish after reading; `a65671c` grant-free PDF reads in approved roots).
- **Brief 2, the specifications against the packs.** Its 554 records are cited by clause. Two of its M5 findings were checked against `3f61202` and are true: `unlinked_paper` is never opened, and an unreviewed PDF is never published (W-PUB-02). Its D3 agrees with the metadata step's Clerk route.
- **Brief 3, the UI and plugin.** 0 shipping regressions: bundles rebuild to the committed files, 82 of 82 API calls match, and 10 smokes pass. One harness gap is real: `tests/ui_demo_core.py`'s `person_call` lacks `actor`.
- **Brief 4, Geo-Grapher G4 and G5.**
  - G4 (`feat/g4-incremental-groups` at `b39897f`) implements all 11 incremental-safety rows with tests, removes no function or parameter (checked by AST), and passes 987.
  - Its 3 failures also fail on its base `0dcfb9a` in the same environment: the optional `tree_sitter` is missing, and hosted CI excludes them.
  - G5 measured copy-on-publish growth: Resource-Library's DataManagement paper graph holds 96 generations, 915 MB for a 16.7 MB active database (55x).
- **Brief 5, the Resource-Library supervised run.** It backed up `.librarian/` (35 GB, verified), spent $0, left the two queued items byte-identical, and added three folder cards and three Lead tickets for the held folder. To keep the shared queue untouched it added an optional `process_queue` input to `ingest-folder`; that change and its report stay uncommitted (below).

**The Owner's decisions:**
- **Brought in:** the four audit reports and their §19 entries, cherry-picked onto `3f61202` with the §19 append conflict resolved by keeping both.
- **Not brought in yet:**
  - the `process_queue` bypass and the Resource-Library report, which stay uncommitted in the checkout;
  - G4, which is neither pushed nor merged.
- **G4 renames:** snapshot-scoped aliases are accepted (an entity ID hashes its file path).
- **Retention:** fix the growth first. G5's one active paper database comes before any pruning, and nothing is deleted meanwhile.
- **Public `master`:** decide later.

The plan's M5 still-to-do list now carries the review's findings: `unlinked_paper`, W-PUB-02, folder-scoped capture, and the UI harness's `actor`.

### M5 gaps from the delegated review: three fixed, two open (2026-11-27)

**Fixed:**
- **`unlinked_paper`** (`batch._paper_link_ticket`): the publish stage opens the ticket for the Doctor when a published paper's receipt names no `cite_as` (an older wheel), or says its content was not complete. A later complete, linked publish closes it, by the Core's recheck.
- **Folder-scoped capture:** `intake_run` takes an optional `root` and then captures only queued documents under it, reporting `still_waiting_here`. `ingest-folder`'s capture step calls it with the folder in place of the whole-queue `run-queue`, which is unchanged. The Resource-Library run found that a folder's ingestion drained the whole shared queue.
  - The agent's `process_queue` bypass, uncommitted in the checkout, is replaced as the Owner approved. Its patch is kept at `G:\Librarian-workackups6-11-27-delegate-process-queue-bypass.patch`, and its byte-for-byte queue check is carried into `test_ingestion.py`.
- **The UI harness:** `tests/ui_demo_core.py`'s `person_call` takes `actor`. `ui/smoke.mjs` waits for the visible "Accepted" result (Staging's status filter, M1a, added a hidden "Accepted into the library" option) and clicks "Reload item, keeping your edits" (M1a, W-ACC-01), asserting that the edit survives.

**Open:**
- **The UI smoke's audited inspector steps** time out. The smoke passes in full (56 steps) at `04acfe4`, M2, M4.1, `3ac06bb`, and once at `3d89b94`. It fails at `b17a6ff`, `75d9e3c` and `3f61202` (twice), at different steps, always as 30 s timeouts. The listing tools are not slower. Not yet diagnosed.
- **W-PUB-02** waits on G4. Geo-Grapher's paper import publishes only into an existing reviewed folder group whose stratum matches the paper's authorship, so a library papers group is a Geo-Grapher change, on top of G4's `library_papers.py`.

The access-review row for `intake_run` was refreshed. Tests: `test_m5_batch.py` (+1), `test_ingestion.py` (+1).

### The remaining work as five tracks, for delegated sprints (2026-11-28)

The Owner will delegate the remaining work in sprints, aiming for a Librarian that works on itself with tier 0 reviewing, which compounds. `reports/2026-11-28-tracks/` holds:
- a README with the shared rules, the order and the dependencies;
- one file per track, each split into sprints with a "done when".

The tracks:
- **A:** the UI smoke's inspector timeouts.
- **B:** Geo-Grapher G4 integration, G5's one active paper database, and W-PUB-02.
- **C:** M2's commission and M3's consolidated question.
- **D:** M6, the Librarian maintaining itself. It joins tickets, the doctor, the oracle, the declarations and the DELEG-06 code workers into a repair loop and a code loop, with tier 0 reviewing.
- **E:** M7, research fitted to a brief.

They supersede `reports/2026-11-28-delegation-briefs.md`. Each sprint ends in a report that a tier-0 reviewer checks against its "done when" before merging.


### 28 November 2026 — finisher verification

C/D shared commission digest, repair closure, exactly-once admission, real-store repair tests, legacy Broker adapter compatibility, and corrected C3 measurement attribution. Full isolated suite: 3011 passed, 2 skipped, 5 deselected in 883.46s. Focused tests and regression inventory recorded in reports/2026-11-28-cd-integration-closeout/README.md. No merge or push.


### 2026-11-28 — Guard staged-record reads against concurrent Core replacement

Follow-up ticket90d1dbd1b843 diagnosed three staged JSON readers bypassing the existing per-path Core IO guard. load/items/summaries now reuse file_access.read_text; no new retry, exception suppression, schema/status/order change or whole-store lock. Deterministic held-replacement oracle failed all3 readers before fix, with7 preservation cases passing; focused staging/IO/M5 suite51passed. Full explicit-module suite3021passed/2skipped/5deselected in958.67s. Interface inventory0differences (211tools,175modules,98routes,105rules). Lock ordering/reentrancy and external denial scope documented in reports/2026-11-28-staging-read-guard/README.md. Original D4 escalations retained; fresh D4 evaluation against this guarded baseline is still required. Local only, no merge/push.

### 28 November 2026 - final real D4 controller acceptance

Reviewed actor-authority candidate 5fde6616: protected oracle 2 pass, existing 74 pass, full suite 3023 pass/2 skip/5 deselected; inventory zero differences. Staging guard and UTF-8 heading fixes independently verified. Portable report: reports/2026-11-28-d4-final-controller/README.md. No merge/push/landing; independent abstract review truncated and not approval.

### Track A: predicate-inspector refresh race (2026-11-28)

The A1 trace confirmed that the audited-inspector failures were caused by a redundant `/api/state` read on the initial EventSource connection. Re-rendering during that request discarded inspector input and refusal state, disabled the recreated action button, and could reload an open skeleton. A2 now skips only that already-covered initial refresh, retains inspector state per session and requirement across rebuilds, and shares skeleton reads while they are in flight. Reconnects still refresh canonical state. The smoke forces a resync after typing and verifies that the evidence draft and enabled button survive before submitting. It also checks that startup performs only one state read before the first event-stream connection.

Verification: the UI bundle built; three consecutive browser smokes passed all 56 steps; and the regression inventory against `c22781f` reported zero differences (`203` tools, `172` modules, `98` routes and `86` rules), with no deletions reported. The first full clean-clone suite run reported `2,956 passed, 1 skipped, 5 deselected`, with one transient Windows `PermissionError` in `test_m5_planted.py` while reading a staging file during an active batch; its isolated rerun passed. The final sequential full suite, after other test runs were idle, passed **2,957 tests, 1 skipped, 5 deselected in 886.38s**. The earlier transient did not recur and is not classified as a baseline defect. See `reports/2026-11-28-track-a-ui-smoke/README.md`.

### B1 — G4 integration and M5 acceptance (2026-11-28)

On local branch `feat/track-b1-g4-integration`, wired person and policy folder acceptance to Geo-Grapher's `target_groups`, preserving full-apply compatibility while limiting rebuilds to affected old/new graph groups. Added regression cases for reassignment, exclusion, inherited child exclusion, and policy acceptance across roots. The supervised scratch M5 run accepted all eight DataManagement sources with graph-paper receipts and no waiting/unaccounted items; runtime 947 seconds, DeepInfra spend $0.154029. G5 wheel compatibility was also verified on the same isolated cohort: seven complete papers published, one 8/9 partial was correctly withheld. Full suite: 2,958 passed, 2 skipped, 5 deselected. Regression audit against `c22781f`: 0 differences to account for, 0 tools added; deletion audit empty. Committed locally; no push or merge.

### 2026-11-28 — Track B3, library-level papers graph (local branch)

- Implemented W-PUB-02 fallback for fully read PDFs without an accepted folder card. Publication stays on the most-specific accepted folder graph when covered; the fallback requires an in-root original and known authorship, and refuses unknown or mismatched authorship. Geo-Grapher creates an owned `library_papers` graph per authorship stratum with an empty code snapshot. Existing v1.2 paper receipt fields remain unchanged.
- Verification: Librarian full suite `2,957 passed, 2 skipped, 5 deselected`; Geo-Grapher full suite `991 passed, 2 skipped, 2 deselected`; frontend build passed. Regression audit from `c22781f`: `0 difference(s) to account for; 0 tool(s) added`; deletion audit found no removed tests/assertions or documentation lines. The local code branch is `feat/track-b3-librarian` (base `c22781f`); implementation commit `3655ee6` (plan hash update follows in a plan-only commit).

### 28 November 2026 — finisher verification

Installed G5/B3 wheel seam validated; graph identity uses canonical library basename; receipt and accepted Source graph_paper verified. Full isolated suite: 2957 passed, 2 skipped, 5 deselected in 985.05s. Focused tests and regression inventory recorded in reports/2026-11-28-g5-b3-installed-seam/README.md. No merge or push.

### Track E: Research fitted to a brief (2026-11-28)

E2 and E3 complete in the isolated `feat/track-e-research` checkout; no push or merge. `Session.syntheses` now retains a separate synthesis by brief ID while the legacy `synthesis` projection remains available for old session logs. The synthesis gate and `draft_offering(brief=...)` keep each report tied to its own evidence and corpus. Code-entity placements require the exact active Geo-Grapher entity, a quote present in its original source chunk, and a repository/revision/path/line locator; unavailable or unverifiable placements become visible gaps with `partial_or_unmet` tickets. Claim redrafts are counted per stable claim key: after two redrafts the still-challenged claim is dropped with a stated gap and ticket. A requested cross-project comparison remains an explicit gap until G6 provides the accepted-bridge search capability.

E2 verification also fixed Registry coercion of multi-type union arguments so `open_brief(corpus={...})` preserves its object shape, and `draft_offering` enforces the selected brief's corpus. D6 always-on independent Oracle review and no-Clerk-fallback behavior remain in place. `tests/test_track_e_m7.py`: 11 passed, including E2 candidate/quote/budget cases, per-brief synthesis, code-placement verification and gap fallback, redraft exhaustion, G6 deferral, and D6 clarification/rebuttal. The affected-module run passed **156 passed, 1 deselected**; the full clean-clone suite passed **2968 passed, 2 skipped, 5 deselected**. The regression audit against `c22781f` found no tool, module, route, test, assertion, or documentation deletions. Two intentional inventory differences are documented in the report: the expanded `GEO_NOTE` and three explicit code-placement/gap refusal rules. Local branch only; no push or merge. Report: `reports/2026-11-28-track-e-research/README.md`.


### 28 November — Track E live-provider measurement
Five scoped synthetic-corpus questions completed through the Registry using Qwen3-235 research writing and independent Gemma Oracle review: 15 provider calls, 5,129 input + 1,090 output tokens, provider-estimated $0.00085697, no budget extension, five distinct syntheses and staged offerings retaining unaccepted/read classification and conversion/page locators. See reports/2026-11-28-track-e-measured-research/README.md. Deterministic orchestration, fixture preparation, no real-world corpus or Tier-0 turn measurement, no live queue mutation, no push/merge.

Measurement verification: 11 focused tests passed; full suite 2,968 passed, 2 skipped, 5 deselected in 997.58s. Inventory versus verified E head: 0 differences and 0 added tools. No production code changed.

### 29 November 2026 - consolidation remediation

Separated UI demo role setup from research fixtures; three 56-step smoke runs pass. Restored failed/unreviewed-folder publication coverage. Clarified Owner decision provenance and source-ingestion independence from Oracle review. Verified authorized new input reads before staging, graph or Source acceptance. Focused checks 44 and 47 pass; installed wheel seam passes; interface audit zero differences. Full-suite closeout: reports/2026-11-29-consolidation-remediation/README.md. No merge, push or live-library changes.

Final consolidation remediation suite: 3045 passed,1 skipped,5 deselected (883.18s), three56-step browser smokes and installed-wheel seam passed. No interface changes. TrackF broad trust-policy implementation separately authorized after written design and review; not included in this initial closeout.


### 29 November 2026 — Track F source provenance and evidence-bound review

Implemented the Owner-authorized source-trust clarification after written design review: source labels are provenance, acquisition and source ingestion retain their independent gates, explicit source uncertainty belongs to the user, and generated offering verification is bound to actual draft/source/reviewer state. Commission scope remains independently enforced. Human Staging promotion is preserved; declared agents cannot impersonate reserved answers. Optional Scribe claim rewrites receive review or retain the original reviewed sentence. Report: reports/2026-11-29-track-f/README.md. Local remediation branch only; no merge, push, paid calls or live-library changes. Complete-suite closeout is recorded in that report after validation.

Track F closeout: 3,074 passed, 1 skipped, 5 deselected in 901.47s; three consecutive 56-step browser smokes; installed-wheel seam and source/authority checks passed. The legacy provenance expectations were updated under the Owner's superseding policy, and receipt identity normalization retains transport artifact/evidence comparisons. Public audit: 212 tools, 178 modules, 98 routes, 118 rules; five intentional differences documented, no removals.

### Reconciliation: Track F's exemptions, without weakening the injection defence (2026-11-29)

Review of `c07537d`: Track F did what the Owner asked for ingestion and analysis.
- A source's provenance no longer gates ingestion decisions or Core-verified offerings.
- Reads before acceptance are allowed.
- An uncertain source is the Owner's decision.

But for every other canonical write (`write_note`, `edit_note`, `archive_note`, `project_edit`), it kept the person's review only when one of six instruction phrases appeared in what was read. Its own note says a detector's silence is never a safety verdict.

**The fix, on the Owner's instruction to fix it as part of reconciliation:**
- `Session.unverified_sources` records the sources read whose authorship is neither owner-created nor generated, from each `source_read` event's provenance rows.
- `Session.review_sources`, the union of instruction-risk taint and unverified provenance, is what `publication_guard` asks the person about. The person's approval (`app` checkpoint resolve), `clear_taint` and `clear_session_taint` use the same set, so asking and clearing agree.
- A branch keeps the set.
- The ingestion and verified-offering exemptions are unchanged.
- The exemption's `folder_accept_by_policy` is corrected to the real tool name, `folder_accept_policy`.

Tests: `test_reconciliation_review_gate.py` (8). Five of them fail on `c07537d`.

### Landed: the reconciled tracks (2026-11-29)

On the Owner's word ("Land it now"), the reconciled candidate was fast-forwarded onto `feat/geo-per-library-service` and pushed. It holds:
- C/D4 with the staging guard;
- Tracks A, B1, B3 (with its installed seam), E and F;
- the consolidation remediation, and the reconciliation fix (`932f936`).

Geo-Grapher's `codex/g5-b3-finish` (G4, G5 and B3, `96a3fd8`) was fast-forwarded onto `feat/per-library-service` and pushed; its hosted CI passed. Public `master` is untouched, for the product review.

The Librarian's first hosted run failed one test on both Python versions: `test_code_change_ticket_builds_admission_and_stub_worker_finishes_in_worktree` hard-coded `"python": "3.11.3"`, this machine's interpreter, which the controller checks against the environment. It now reads the running version, as the file's other tests do. Full suite in a clean clone: 3,081 passed, 2 skipped.

The finisher's uncommitted draft of `reports/2026-11-28-finisher-handover.md` in the checkout was moved to `G:\Librarian-workackups\` (the committed version is the corrected one).

### Fixes from the release test run (2026-11-29)

Antigravity ran the release candidate (`8e29a53`) through the Web UI, a browser walkthrough and desktop Obsidian, in a new library, for $0.196 of its $0.50. The folder, staging, notes and search journeys passed, the plugin opened, listed folders and staging, and survived a close and reopen. It held the switch-over for these, now fixed:

- **Blocker, the Geo-Grapher runtime:** `sprint-closeout-geo-runtime-final` was built with `--system-site-packages`, so it used the system's `mcp 2.2.0` and Geo-Grapher refused to start. A new isolated runtime, `G:\Librarian-work\geo-runtime-release` (the release wheel plus `runtime-requirements.txt`, `mcp 1.30.0`), starts `serve-graphs` as the Core does. Reproduced on the old one, verified on the new.
- **An Inbox arXiv PDF was not published** (its authorship "unclassified"): a PDF whose own identifier was verified against its text (`paper_check.verified`) is published as `third_party`. Without that evidence it stays unclassified. `test_phase8_paper_publication.py` (+1).
- **The folder draft button never enabled:** `FolderReview.overview` hard-coded `drafting_available=False`. It now follows `[folders] production_drafting`. `test_folder_tools.py` (+1).
- **"This week" showed no tickets:** it rendered only the five dated groups. It now also shows open tickets, pending decisions, work awaiting acceptance and the capture queue. The smoke seeds a ticket and asserts it (56/56 steps).
- **A topic hit linked as a note** (404 for "Unfiled"), and **the Doctor named a Settings tab that does not exist:** both corrected.

**Open, for the Owner's decision (not changed):**
- the chat opens the full seven-phase research session for a simple question;
- "Continue from next step" puts its instruction text into the transcript;
- an oracle has no Settings control (API only);
- the Checkpoints menu does not list a permission or an ask that is blocking a turn;
- `ingest-folder` is not in the Attach menu (a pipeline needs a path input);
- layout polish.

The bundles (`src/resource_librarian/ui/app.js`, `obsidian/dist`) were rebuilt.

### Track G: the Owner's decisions on the test run's open points (2026-11-29)

All recommended options were taken, with one change to the Inbox rule. Recorded as sprints in `reports/2026-11-28-tracks/track-g-release-polish.md`:
- **G1:** a fast, read-only path for plain questions in the chat.
- **G2:** an Oracle and Repair slot in Settings, showing qualification and independence from the Lead.
- **G3:** a server-side Continue action, blocking asks and permissions listed under Checkpoints, and cheap layout polish.
- **G4, the Owner's rule:** a file in Inbox with no folder decision is third-party by default, and when the person claims ownership it is promoted to the Owner's own content (label, graph and link). The verified-identifier rule added today stays as the stronger evidence.

### Authorship is a label, never a gate (2026-11-29)

The Owner: ingestion is the same for every approved source whatever its origin. The raw source file, a PDF or anything else, is always gold data. Everything else is layers of inference and decomposition into the searchable tables of the Librarian and Geo-Grapher. Withholding a source from them because its origin is unclassified would make the search surfaces redundant.

This replaces the same-day rule that published an unclassified PDF only with a verified identifier.
- **`paper_graph.export_document` and `publish_artifact`:** a file with no folder decision, root or note is labelled `third_party`, the standard default, and published to the library papers graph like any other. Nothing is held for authorship, and `authorship_unknown` no longer exists.
- **The folder card route is unchanged:** a source under a folder card still needs the person's accepted decision.
- **Track G4** is revised to what is left: a person-only action to change the label and republish it into the matching graph.
- **The Web UI:** the folder card's draft notice no longer says drafting is disabled when `[folders] production_drafting` is on.

Tests: `test_phase8_paper_publication.py` (the held-for-unknown test now asserts publication; one test for the default label).

### Switch-over: `E:\Librarian ACCEPT-02 Vault` (2026-11-29)

The first library moved to the release (`3242876`) on the Owner's word. Record and rollback: `reports/2026-11-29-release-and-handoff/switch-over-accept-02.md`.
- Backed up first (1,053 files and 75,679,903 bytes, matched exactly).
- A new versioned Core install, `G:\Libraries\_core-runtimeÔ2876env`, and a new isolated Geo-Grapher runtime, `G:\Libraries\_geo-runtime-96a3fd8` (`mcp 1.30.0`). The old ones are untouched.
- The vault's `geographer.json` and the plugin's `corePath` and files now point at them.
- Verified: the Core starts on the vault, Geo-Grapher runs, the existing library loads intact, and its old paper databases open under the G5 code with their data. Nothing in the vault was changed beyond a takeover of an already-stale lease.
- Left to the Owner: reload the plugin in Obsidian. Resource-Library, a Host-managed library, is the next decision.

### Landed: Track G, G1 to G4 and the oracle slot (2026-11-29)

All four sprints of `reports/2026-11-28-tracks/track-g-release-polish.md`, on the Owner's word.
- **G1, a fast path for a plain question:** with no session open, the Lead is offered the read tools (`search`, `get_note`, `read_source_section`, `verify_source_pages`) next to the session tools (`agent_runtime.bundle_selection`), and its prompt says a plain question needs no session. A research request still opens one. Nothing is widened: the registry and profile ceiling still decide each call.
- **G2, the oracle in Settings:** Models & services has a "Review and repair" block with an Oracle and a Repair slot, using the model tile. Each shows its qualification and whether it differs from the Lead's model (`oracle.independence`), says that with no oracle offering claims are held, and is emptied by right-click. New: `GET /api/role-slots`; `POST /api/routes/role` with `route: null` empties an oracle or repair slot.
- **G3, continue and checkpoints:** `POST /api/chat/continue` keeps the instruction on the server; the transcript shows "Continued the session" (`Loop.send(display=...)`). The Checkpoints menu lists a waiting permission request (with Allow once / Deny) and an open question, and counts them. A `tiers_changed` event without tiers no longer blanks the tier list. The cheap polish items were not done.
- **G4, change a source's authorship label:** `source_label` (curate, a person only: PERSON_CONFIRMS for an agent) records the change in the file's history (`authorship_labels.py`, `.librarian/authorship-labels.json`), republishes the paper into the matching `-papers-<label>` graph, and moves the Source note's `graph_paper` link; the original is never edited. A file under a reviewed folder is refused (LABEL_FROM_FOLDER): change the folder card. UI: "Who made this file?" on a PDF source in Staging; `POST /api/sources/label`.
- **Not done, and why:** the earlier copy of a relabelled paper stays in its old graph's history. Retiring a paper from a graph is a Geo-Grapher operation that does not exist yet, so it is recorded in the result (`earlier_copy`), not removed.

Tests: `test_g4_source_label.py`, `test_g1_g3_fast_path_and_continue.py`; the UI smoke gains two oracle steps (58 steps).

### Landed: folders by path, and ingest as a conversation (2026-11-30)

- **Ingest starts with the Lead, not the pipeline:** the paperclip's `ingest-folder` item now opens "Ingest a folder with the librarian": a folder (Browse opens the Windows File Explorer folder dialog through the Core, `folder_picker.py`; or paste a path), and an optional box for anything it should know. It posts `POST /api/chat/ingest` (`ingest_start.py`), which gives the Lead a plain-language brief: look at the folder (`folder_overview`/`folder_survey`, no file contents), say what it found and ask what to pay attention to, propose an ordered ingest, then run `run_pipeline("ingest-folder", {path})` once the person agrees. It is guidance, not a gate: "nothing to add" goes ahead. Approving sources into the batch and starting it stay the person's. This was the only way to ingest a project folder from the UI.
- **Folder tools offered with no session open** (`agent_runtime.FOLDER_INTAKE`), so the Lead can do the above without opening a research brief.
- **A "none" answer to the disqualifier question holds for the whole thread** (it was re-asked for every brief); the question reads in plain words.
- **"Add a folder by its path"** in the paperclip menu (paste from Explorer's Copy as path; quotes and a trailing slash are cleaned).
