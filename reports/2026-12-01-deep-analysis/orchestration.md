# Orchestration & Policy Drift Deep-Dive (`orchestration.md`)

**Branch:** `analysis/2026-12-01-deep-analysis`
**Scope:** End-to-end trace and assessment of Librarian's permission boundary, session phase state machine, model-facing loops/bundles/macros/workflows, multi-agent orchestration, failure/adversarial handling, and docs/forward-plan drift.

---

## 1. Permission Architecture — Is `Registry.call` Truly the Final Boundary?

**Verdict: Mostly Yes — with two specific edge-case ordering defects.**
Tracing `REGISTRY.call()` (`src/resource_librarian/registry.py:398-680`) confirms that every surface (Browser, Obsidian, MCP, CLI, `Loop`, `workflows`, `macros`, `plan_dispatch`) routes through `Registry.call` in this exact order:

1. **Batch stage guard (`registry.py:403-412`)**: Enforces `stages.yaml` tool allowlists per stage (currently in `report` mode unless `enforce: refuse` is configured, per `reports/2026-11-29-progress-assessment/README.md:31`).
2. **Commission & effective tier resolution (`registry.py:425-459`)**: Resolves `_profile_tier(ctx)` and validates any `commission_id` via `CommissionStore.authorize(..., consume_step=False)`. Only if a valid commission authorizes a specific `curate` decision (`process_approved`, `staging_decide` accept/approve, `repair_ticket`, `commission_answer`) does `effective` elevate for that call.
3. **Orchestrator / post-write context checks (`registry.py:460-468`)**: Refuses (`ORCHESTRATION_CONTEXT` / `POST_WRITE_CONTEXT`) nested orchestrators inside `VaultWriter`.
4. **Plan mode check (`registry.py:480-490`)**: In `plan` mode, refuses non-`read` tools (except `harness` tools and `previews`/`staging_decide` `dry_run=True` calls) *before* bundle refusal — verified passing by `test_plan_mode_write_returns_plain_permission_denied_before_bundle_refusal` (`tests/test_round5_ux_and_agent_fixes.py:60`).
5. **Active bundle enforcement (`registry.py:491-503`)**: When `enforce_active_bundle=True` and `caller_kind != "person"`, refuses any tool outside `active_bundle` unless `macro_expansion_depth > 0`, `reference_rehydration == name`, or allowlisted `plan_packet_fetch`.
6. **Vault & Project gates (`registry.py:504-510`)**: `VAULT_REQUIRED`, `PROJECT_ACCESS_OFF`.
7. **Argument coercion & commission step consumption check (`registry.py:511-529`)**: Coerces types, consumes commission step budget if `commission_step_required(...)`, and checks `_commission_allows_publication`.
8. **Session phase gate & budget hook (`registry.py:530-531`)**: `hooks[0]` enforces `PHASE_GATE` and `BUDGET_SPENT` *before* asking the Broker (so nobody is prompted for a phase-refused write).
9. **WriteIntent CAS & Audited Contract authorization (`registry.py:534-544`)**: Resolves `WriteIntent` targets + `revisions.preconditions`, then calls `hooks[2]` (`session.authorize_call` → `closure.authorize` at `session.py:2015-2028`) to verify the call fits the admitted audited contract.
10. **Read/Publication/Folder guards (`registry.py:546-558`)**: `read_access.guard`, `access.publication_guard`, and `folder_review.refuse_write` (blocks writes to read-only folders).
11. **Broker preview & approval wait (`registry.py:600-617`)**: Runs `dry_run=True` preview if `spec.previews`, calls `broker.check(...)` (which blocks up to 600s in `ask` mode or for `ALWAYS_ASK` tools `{"project_edit", "sandbox_output"}` at `broker.py:86`).
12. **Commission step debit & VaultWriter submission (`registry.py:618-645`)**: Consumes commission step before execution, then dispatches through `VaultWriter.submit` (or directly if offline/orchestrator), issuing revision tokens inside `invoke()` (`:590`).

### Verified Seam Fixes & Remaining Ordering Bugs
- **Fixed — Nov 28 Track C/D Commission Digest & Double-Consume Seam:** Cross-checking `reports/2026-11-28-track-progress-review.md:11-18` against current code confirms **this P1 seam is fixed**:
  - `tools/envelope.py:99-100` explicitly adds `repair_ticket` to `tools_wanted` when `"repair_ticket"` is in `permitted_decisions`.
  - `repair.py:202` now compares against `process_manifest_digest(ctx, str(remedy["workflow"]))` (matching Track C's contract) and no longer calls `store.consume` redundantly (step debit lives solely at `registry.py:622`).
- **Bug (F-05) — `project_edit(dry_run=True)` triggers `ALWAYS_ASK` Broker wait:** At `registry.py:600-613`, `broker.check()` runs unconditionally for `spec.effect != "read"`, even when `kwargs.get("dry_run") is True` and even before `projects.edit()` checks `writes=False` on read-only project roots (`projects.py:130`). In Track 1 live testing, calling `project_edit(..., dry_run=True)` on a read-only root hung for the broker timeout, returned `PERMISSION_UNANSWERED`, and **parked the active session** (`track1_dogfood_results.json:1380-1435`), breaking every subsequent session call with `SESSION_REQUIRED`.
- **Nuance — `stage_guard` recursion (`registry.py:403-412`)**: Clearing `ctx.extras["stage_guard"] = None` before recursing prevents inner tool calls from being blocked by the outer stage guard (intended by M1b), but means stage guards are strictly top-level per stage step, not transitive.

---

## 2. Session Phase Orchestration — Data vs. Code Drift

Session phases are declared in `src/resource_librarian/standard/phases.yaml` (353 lines) and loaded by `phases.py` (184 lines), covering **8 purposes**:
`add_project` (8 phases), `explore` (7), `suggest` (6), `apply` (3), `start_pursuit` (5), `learn` (6), `add_capability` (5), and `audited` (5).

### 2.1 Critical Finding (F-01): `UPKEEP_TOOLS` + `working=True` Silently Strips 10 Declared Tools
- `loop.py:893-894` sets `working = session is not None and session.status == "open" and session.phase != session.phases[-1]` — i.e., `working=True` in **every non-terminal phase of every open session**.
- `loop.py:306-307` (`narrowed()`) unconditionally drops any tool in `UPKEEP_TOOLS` (`loop.py:161-170`) whenever `working=True`.
- `agent_runtime.py:569` builds `by_name` from `narrowed(..., working=working)`, **before** applying `phases.yaml` bundles, `FOLDER_INTAKE`, or `BUNDLE_TAIL`.
- **Live verified result (`track1_dogfood_results.json:6438-6738`)**: **36 active phases** lose tools that `phases.yaml` or `FOLDER_INTAKE` explicitly try to offer:
  - `run_pipeline`, `run_resume`, `run_status`: stripped in **all 11 active phases** of `add_project` and `start_pursuit` (directly breaking Round 1's `FOLDER_INTAKE` promise!).
  - `run_list`, `desk_show`, `doctor`, `evaluate`, `list_claim_runs`: stripped from `BUNDLE_TAIL` in **all 36 active phases** (directly contradicting `reports/2026-11-30-agent-tool-availability/final_summary.md:38`, *"Library status tools are now properly offered in all contexts"*).
  - `filters`: stripped in `frame` (`add_project`, `explore`, `suggest`, `start_pursuit`).
  - `provenance_check`: stripped in `judge` (`add_project`, `explore`, `suggest`).
- **Why tests missed it:** `tests/test_library_status_tools.py:36,59` tests `bundle_selection()` with default `working=False` (and `narrowed(..., working=False)`), never testing `working=True` as `Loop.tools()` actually runs!

### 2.2 Critical Finding (F-02): `MAX_BUNDLE_TOOLS = 56` Breaks G5 Spend Cap
- `agent_runtime.py:29` raised `MAX_BUNDLE_TOOLS` from `22` → `40` → `56` after expanding `FOLDER_INTAKE` (18 tools) and `BUNDLE_TAIL` (19 tools in `phases.yaml:36`).
- Meanwhile, `docs/access-model.md:134` still documents a 12-tool compact cap, and `reports/2026-11-30-agent-tool-availability/round-4-summary.md:20` explicitly warned about wider tool-schema prompts.
- **Live verified impact:** `tests/test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent` now fails deterministically (`1 == 2`) because the enlarged tool definitions increase the pre-call token/cost calculation, causing the `$0.05` cap to stop after 1 call instead of 2.

### 2.3 Reachability & Rewind Safety
- **50.0% Tool Unreachability (F-07):** Across all 8 purposes × all phases (`working=False` and `working=True`) + no-session fast path + all `MACROS`, only **89 of 178** `consult`/`contribute` tools can ever be offered to an in-app `Loop` agent (`87` via bundles + `2` via `MACROS`, leaving **89 unreachable** — `track1_dogfood_results.json:6340-6437`).
- **YAML vs. Code Gates:** `phases.yaml` declares gate names (`frame`, `ingest`, `map`, `need`, `search`, `judge`, `synthesise`, `check_out`, `check_in`, `find`, `inventory`, `plan`, `seed`, `goal`, `baseline`, `focus`, `practice`, `consolidate`, `next`, `candidate`, `assess`, `propose`, `install`, `audited`) which dispatch into `session.GATES` (`session.py:923`). The data/code separation is clean, though `ASSUMPTION_PHASES` and `session._event` still retain some imperative branching.
- **Rewind & Branch Safety:** `Session.min_rewind_index` (`session.py:572, 763, 1172`) advances past any vault-writing event so `rewind_session` cannot roll back conversation history across committed library mutations. No-session `/api/conversation/rewind` (`app.py:5063`) enforces `409` when `app.busy` and synchronizes disk `conversation.json` + in-memory `loop.messages` (`tests/test_round4_fixes.py:83-125`).

---

## 3. Model-Facing Orchestration (`loop.py`, `agent_runtime.py`, `workflows.py`, `plan_dispatch.py`)

- **Turn Loop (`loop.py` — 1,498 LOC):**
  - Enforces `max_steps`, `turn_seconds`, no-progress loop detection (`NO_PROGRESS_REPEATS = 4`, `NO_PROGRESS_CYCLE = 8` at `loop.py:315-317`), and `_workflow_preflight()` (`loop.py:935`) which aborts before a provider call if `bundle_required_actions` were clipped.
  - Round 5 added persistent per-turn denial tracking in `volatile_state()` so `Loop` cannot forget a `PERMISSION_DENIED` tool call earlier in the same turn (`tests/test_round5_ux_and_agent_fixes.py:80-113`).
- **Macros (`agent_runtime.py:646-1071`, `tools/macros.py`):**
  - 6 YAML-defined macros (`evidence_to_claim_check`, `inspect_map_source`, `intake_to_stage`, `review_staged_candidate`, `search_and_judge`, `source_pages_to_claim_check`).
  - Write-capable macros require a `macro_expansion` checkpoint bound to the expanded step list + version + inputs (`docs/macro-runtime.md:26-29`), keep an idempotent `dispatch`/`done`/`outcome_unknown` journal (`MF-018`), and increment `macro_expansion_depth` so inner steps bypass `active_bundle` while still passing `Registry.call` and `Broker`.
  - **Defect (F-09):** `tools/macros.py:28` card names `inspect-map-source` / `intake-to-stage` (hyphens), whereas `MACROS` keys use underscores; live `macro_plan(macro="intake-to-stage")` failed with `ValueError`.
- **Declarative Workflows & Pipelines (`workflows.py` — 1,198 LOC, `tools/workflows.py`):**
  - Supports DAG dependencies via `depends_on` + `dependency_met()` (`workflows.py:106-115`), `side_effects` classification (`none` .. `external_write` derived from `REGISTRY` at `:77-81`), `acceptance_criteria` (`is`, `in`, `empty`, `at_least` at `:84-103`), optional `compensation`, `each` bounded to `MAX_EACH = 200`, definition closure pinning (`MF-017`), and crash-safe `run_resume` (`MF-018`).
  - `run_pipeline` and `run_resume` (`tools/workflows.py`) run with `orchestrates=True` outside `VaultWriter` and set `macro_expansion_depth` (Round 1 fix) so pipeline steps execute without bundle blocking.
- **Task DAG Dispatch (`tools/plan_dispatch.py` — 306 LOC):**
  - Dispatches read-only Geo-Grapher / project snapshot packets across Tier 1 (`tier1_lead`), Tier 2 (`tier2_forager`), and Tier 3 (`tier3_leaf` via `clerk.code_block_contract`), preflighting input + output token budgets (`_contract_allocation`, `:60-80`) and verifying citations (`packet_checks.verify_citations`).

---

## 4. Multi-Agent, Audited & Self-Maintenance Orchestration

| Mechanism | Modules | Assessment |
|---|---|---|
| **Parallel Read Helpers (`delegate`)** | `tools/delegate.py` (136 LOC) | Spawns thread-pooled Tier 1/2 `Loop` instances capped by `effort.py` and `research_helper` profile (`concurrency_limit`, `guard`, `gate`). Fixed read-only `HELPER_TOOLS` (12 tools), no writes, no MCP, `_publication_session` provenance forwarding. **Gap (F-11):** No `project_*` or `extract_plan` tools in `HELPER_TOOLS`, and `delegate` itself is not in any chat `bundle_selection()`. |
| **Clerk & Scribe** | `clerk.py` (1,757 LOC), `tools/staging.py` | Unframed closed-shape extraction/classification (`DATA_IS_UNFRAMED`). Supports external fallback via `clerk_next`/`clerk_submit`. Round 4 unblocked person-triggered `clerk`/`scribe` experimental routes (`_require_profile_qualification` at `app.py:2505`) while keeping `lead`/`oracle` strictly gated (`test_round4_fixes.py:147-189`). |
| **Audited Sessions & Tier-A Verifiers** | `tools/audited.py` (448 LOC), `audit_events.py`, `closure.py`, `research_grains.py` (418 LOC) | **Live verified in Track 1:** `manage → preflight → execute → audit → reduce` cleanly blocks agent `set_requirement` (`TIER_REFUSED`), blocks `admit_contract` when an authoritative predicate has no registered verifier (`AUDIT_EVENT_INVALID: missing_verifier`), snapshots protected targets, verifies `boundary.staged`, and reduces `R1` to `verified` while keeping `R2` `open`. **11 registered Tier-A verifiers** (`track1_dogfood_results.json:6774-6786`). |
| **Oracle & Supervised Repair** | `repair.py` (692 LOC), `tools/repair.py`, `tickets.py`, `standard/remedies.yaml` | Separates Worker, Oracle, and Doctor contexts (`repair_ticket` refuses Oracle model collision). Currently ships 1 mapped remedy (`R5` `reindex-note`). Track C/D commission digest & step-accounting seam is fixed. **Gap:** Not offered in any chat bundle; `D5` repertoire (`docs/proposals/plan-forward-2026-11.md`) not yet built. |
| **Long-Horizon & Pursuit Desk** | `desk.py`, `agenda.py`, `tools/desk.py`, `tools/sessions.py` | Clean primitives (`desk_pin`, `desk_show`, `task_add`, `task_done`, `agenda`, `reflection_draft`), **but** `desk_show` and `reflection_draft` are in `UPKEEP_TOOLS` (`loop.py:169-170`) and `desk_pin`/`task_done`/`reflection_draft`/`write_note` are absent from chat bundles. |

---

## 5. Failure, Adversarial Handling & Forward-Plan Gaps

- **Loop & Policy-Trap Defenses:** `loop.py:315-327` catches repeated identical errors (`NO_PROGRESS_REPEATS = 4`) and 2-step oscillation (`NO_PROGRESS_CYCLE = 8`). Round 2–5 improved `SESSION_REQUIRED` and `FOLDER_SOURCES` error guidance and eliminated the stale `"copy to Inbox"` trap.
- **Unfinished Enforcement (`report` vs `refuse`):** Per `reports/2026-11-29-progress-assessment/README.md:31` and verified in `session.py:2077-2088` (`research_envelope_status` `budget_report`), stage tool guards, acceptance entry checks, provenance comparisons, and non-ingestion composition checks still run in `report` mode pending Owner switchover.
- **Forward-Plan (`plan-forward-2026-11.md`) Gaps:**
  - **W1 / W1b:** `phases.yaml` and `manifests.py` + `request_envelope` + `grant_commission` + `ingest-folder` pipeline are implemented, **but** `request_envelope` is unreachable in chat bundles, and `W1b` out-of-envelope Oracle scope judgment (`W9` item 3) is unimplemented.
  - **W2 / W2b:** `canvas/` modules exist (`canvas_compile`, `canvas_draw_workflow`), **not** offered in chat bundles.
  - **W3 (Change-impact) / W4 (Published relational query surface) / W5 (Checked claim relations) / W6 (Reorganisation pipeline) / D5 (Repertoire):** Not yet implemented (`reports/2026-11-29-progress-assessment/README.md:14, 62-64`).
