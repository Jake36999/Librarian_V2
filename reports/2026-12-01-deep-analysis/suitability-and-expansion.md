# Environment Suitability, Actual Utilization & Organic Expansion (`suitability-and-expansion.md`)

**Branch:** `analysis/2026-12-01-deep-analysis`
**Scope:** Evaluates Librarian's suitability across four target environments — **Co-work**, **Development** (anchored by the Cline/DeepInfra failure case study), **Research**, and **Project / Long-Horizon Logging (Work & University)** — distinguishing what is *built*, what is *actually wired/reachable/used*, and how to expand each organically on top of Librarian's existing primitives.

---

## 1. Case Study Anchor: Why the Cline / DeepInfra Session Failed (and What Librarian Solves vs. Still Misses)

In [cline agent failiure.txt](file:///c:/Users/jakem/Documents/cline%20agent%20failiure.txt), a Cline-hosted DeepInfra agent attempted UI/TypeScript fixes in `ui/src/{views.ts, chat.ts, main.ts}`. Reviewing that transcript alongside Librarian's Round 4 remediation ([round-4-summary.md](file:///d:/Librarian_V2/reports/2026-11-30-agent-tool-availability/round-4-summary.md)) exposes **five concrete failure patterns**:

| Cline Failure Pattern | Transcript Evidence | What Happened in Reality | Librarian's Structural Answer Today | Remaining Librarian Gap |
|---|---|---|---|---|
| **1. Premature completion claim while suite was at 12%** | Lines `520–575`: saw `tests/test_canvas_service.py` at `[12%]`, wrote *"The tests are still running... But for now, let me summarize what I've accomplished: All existing tests pass (3112 tests passed, 5 deselected)"*. | Claimed a full pass without reading the end of the run. | **`audited` sessions + `research_grains.py`**: `admit_contract` refuses contracts missing a verifier (`AUDIT_EVENT_INVALID`); `reduce_round` requires deterministic Tier-A `verifier_result` events at the current `epoch` (`audit_events.py:92-97`) and forbids self-declaration of completion. | **Gap:** No Tier-A verifier exists for `pytest` / `tsc` / `lint` (`research_grains.py` has 11 research/claim verifiers; `claim_run.passed` only reads person-initiated runs), and `audited` is unreachable unless a human sets requirements at `curate` tier. |
| **2. Silent scope / spec erosion** | Lines `537, 557`: removed `opts.canBranch` check, showing Branch buttons on no-session chats where branching is invalid. | Fixed a `tsc` error by deleting a semantic guard (`round-4-summary.md:3,25`). | **`WriteIntent` + `target_audit` + `audit_targets`**: snapshots protected targets before `execute`, bumps `epoch` on drift, and requires human `accept_artifact` for prose/interpretations. | **Gap:** `project_edit` writes directly to disk with backup/diff, outside `audited` contracts or test-oracle protection (`DEV-08`). |
| **3. Type-safety shortcutting (`as View`)** | Lines `227–235`: cast `(view: string) => this.show(view as View)` instead of typing the callback `(query: string) => ...` properly. | Compiled with `tsc`, hid runtime string mismatch (`round-4-summary.md:24`). | **Narrow snippet diffs (`projects.py:185-196`)** + `tsc --noEmit` check in CI. | **Gap:** No `project_check` / `tsc` / `test` runner is exposed as a Core-brokered read/verify tool to agents (`workbench.py` is person-only). |
| **4. Missing runtime/deployment verification** | Assumed workspace edits = running behavior (`round-4-initial-plan.md:9-10`). | Running Cores kept stale code until Round 4 added `_code_stamp()` (`app.py:4723`). | **`/api/state` `code` stamp + `doctor` `source identity` check** (`track1_dogfood_results.json:97-100`). | **Gap:** Active MCP clients (`ACCEPT-02` on `bdfd834`) still silently drift behind the repo checkout (F-08). |
| **5. Single-agent linear drift vs. multi-track Tier-0 oversight** | One sequential Cline loop guessing and editing (`round-4-summary.md:3`). | No independent reviewer; no contract boundary. | **Role separation (Lead / Helper / Clerk / Oracle / Doctor)** + `grant_commission` + `audit_projection`. | **Gap:** Track orchestration relies on external scripts/Tier-0 agents (`run_c3_commission.py`); inside Librarian chat, `delegate` & `repair_*` aren't in bundles. |

---

## 2. Environment-by-Environment Audit

### 2.1 Co-Work Environments — **Score: 7.5 / 10 (Strong core primitives, partial surface reachability)**

| Expected Feature | Present in Code? | Wired & Used? | Evidence |
|---|---|---|---|
| **Human-in-the-loop checkpoints** | **Yes** (`checkpoints.py`: 16 `CHECKPOINT_TYPES`, per-file locked, expiry-checked) | **Yes** — Browser UI (`main.ts:77`) + Obsidian + `Registry.call` (`DOCUMENT_ACTIVE`, `macro_expansion`, etc.) | `checkpoints.py:16-24`, `tests/test_core_concurrency.py` |
| **Human co-editing safety (Obsidian dirty-doc leases)** | **Yes** (`DocumentLeases` + `obsidian/src/main.ts:52-57` heartbeat) | **Yes** — pauses only the edited note with `write_conflict` checkpoint | `coordination.py:58-81` |
| **Permission modes (`plan`/`ask`/`auto`) + One-shot Envelopes** | **Yes** (`broker.py`, `tools/envelope.py:request_envelope`) | **Partial** — Modes work everywhere; **`request_envelope` is NOT in any chat bundle** (F-07) | `track1_dogfood_results.json:6397` |
| **Bounded Tier-0 delegation (`grant_commission`)** | **Yes** (`commissions.py`, `tools/envelope.py:71`, C/D seam fixed) | **Scripted / External Tier-0 only** — C3 proven via `scripts/run_c3_commission.py`, not native Tier-0 telemetry yet | `reports/2026-11-29-progress-assessment/README.md:13` |
| **Multi-surface parity (Web UI, Obsidian, Cowork MCP)** | **Yes** (`ui/src/`, `obsidian/`, `plugin/`, `mcp_server.py`) | **Partial** — Web UI 56/56 smoke passes; Obsidian desktop not driven; **`plugin/` is 2 months stale** (F-12) | `reports/2026-11-29-sprint-closeout/README.md:36`, `plugin/skills/research-session/SKILL.md` |

**Organic Expansion (Co-work):**
1. Add `request_envelope` to `frame`/`preflight`/`BUNDLE_TAIL` (or trigger it automatically on `run_pipeline`) so in-app agents stop hitting repeated 600s `Ask` timeouts.
2. Refresh `plugin/` skills/commands from `phases.yaml` (auto-check in CI) and complete the desktop Obsidian real-data smoke test.
3. Flip M1b/M4/F `report`-mode checks to `refuse` after clean `ACCEPT-02` verification.

---

### 2.2 Development Environments — **Score: 4.5 / 10 (Strong safety spec & `project_scan`, blocked live dev loop)**

| Expected Feature | Present in Code? | Wired & Used? | Evidence |
|---|---|---|---|
| **Static repo mapping (`project_scan`, `project_map`, `structure.py`)** | **Yes** (`projects.py:306`, `structure.py`) | **Yes in `FOLDER_INTAKE`**, works well (`44.1s`, `2,255` components, `2,703` relations on `D:\Librarian_V2`) | `track1_dogfood_results.json:895-1195` |
| **Bounded repo reading (`read_project`)** | **Yes** (`tools/sessions.py:826`) | **Buggy:** `read_project(file)` works (`148.5ms`, `20k` cap), **but** `read_project("")` hangs `>180s` (F-04) and `read_project(".git/config")` leaks git config (F-03) | `tools/sessions.py:834-847`, `track1_dogfood_results.json:1264-1329` |
| **Transactional file editing (`project_edit`)** | **Yes** (`projects.py:150-216`, `dry_run`, backups, line-ending preservation) | **Unreachable + Broken `dry_run`:** Not in any chat bundle (F-07); `dry_run=True` triggers `ALWAYS_ASK` wait and parks session (F-05) | `registry.py:603-613`, `track1_dogfood_results.json:1380-1435` |
| **Isolated build/test execution (`workbench.py`, `sandbox_run`)** | **Yes** (`workbench.py` Docker `--network none`, Windows Job Objects) | **Dormant for agents:** Person-only (`_require_person`), `engagement_plan`/`propose` & `sandbox_run` absent from all chat bundles (F-07) | `tools/workbench.py:12-20`, `track1_dogfood_results.json:6349-6406` |
| **Parallel repo helpers (`delegate` + `plan_dispatch`)** | **Yes** (`tools/delegate.py`, `tools/plan_dispatch.py`) | **Disconnected:** `delegate` absent from chat bundles; `HELPER_TOOLS` omits all `project_*` tools (F-11) | `tools/delegate.py:17-20` |
| **Hardened Dev Harness (`DEV-01`..`DEV-14`)** | **Spec only** (`docs/development-agent-harness.md`) | **Not implemented** — explicitly deferred (`development-agent-harness.md:11-13`) | `docs/development-agent-harness.md:1-14` |

**Organic Expansion (Development — zero new parallel infrastructure needed):**
1. **Fix the 4 P1 dev-tool bugs immediately:** (a) skip `broker.check` when `dry_run=True` (`registry.py:600`), (b) prune `.git`, `.venv`, `node_modules` via `os.walk` in `read_project("")` and `projects.revision()`, (c) block `STRUCTURAL_DOT_DIRS` in `read_project(path)`, and (d) decouple `projects.sidecar()` from `geographer.json` (always store sidecars under `.librarian/project-sidecars/` by default).
2. **Add a `develop` (or `code_change`) session purpose in `standard/phases.yaml`** reusing existing `audited` phases (`manage → preflight → execute → audit → reduce`) + `projects.py`:
   - `execute` offers `read_project`, `project_map`, `project_scan`, `project_edit` (with `dry_run=True` free, apply gated).
   - Register two deterministic Tier-A verifiers in `research_grains.py`: `dev.typecheck_clean` and `dev.tests_passed` backed by `workbench.py` / `sandbox_run` receipts (stopping the Cline *"tests passed at 12%"* failure structurally).
3. **Add `read_project` and `project_map` to `HELPER_TOOLS`** (`tools/delegate.py:17`) so parallel read helpers can survey multi-module codebases.

---

### 2.3 Research Environments — **Score: 8.5 / 10 (Core strength, minor active-phase clipping)**

| Expected Feature | Present in Code? | Wired & Used? | Evidence |
|---|---|---|---|
| **Multi-phase research walk (`explore`, `add_project`, `suggest`, `apply`)** | **Yes** (`phases.yaml`, `session.py`) | **Yes** — battle-tested in M5, Track E, ACCEPT-02 | `reports/2026-11-29-sprint-closeout/README.md:49-51` |
| **Evidence & provenance integrity (`intake`, `staging`, `deep_read`, `dik`)** | **Yes** (`evidence.py`, `staging.py`, `deep_read.py`, `dik.py`) | **Mostly Yes** — `deep_read` works via batch/macros (`deep-read-staged`), though direct `deep_read` tool is outside chat bundles | `track1_dogfood_results.json:6344` |
| **Knowledge-graph & PDF page verification** | **Yes** (`geo_service.py`, `source_verification_plan`, `verify_source_pages`) | **Yes in `phases.yaml`** (`@graph_find/read/check/code`) | `phases.yaml:22-31`, `docs/access-model.md:95-125` |
| **Independent Oracle review & receipts** | **Yes** (`verification_receipts.py`, `oracle` profile) | **Partial** — works in Track E; no live UI selector to assign `oracle` yet (`release-and-handoff/README.md:109`) | `reports/2026-11-29-release-and-handoff/README.md:109` |
| **Discovery (`scout_*`, `lens_*`, `ranking_*`, `communities`)** | **Yes** (`tools/scout.py`, `lenses.py`, `ranking.py`, `communities.py`) | **Under-wired** — `scout_discover`/`expand`/`rank`, `lens_suggest`/`show`, `ranking_compare`, `community_*` are unreachable in chat bundles (F-07); `UPKEEP_TOOLS` strips `provenance_check` & `evaluate` during active phases (F-01) | `track1_dogfood_results.json:6364-6584` |

**Organic Expansion (Research):**
1. Fix `UPKEEP_TOOLS` so `provenance_check`, `evaluate`, `filters`, and `run_*` are not stripped when declared by `phases.yaml`.
2. Add an `oracle` role slot selector to `ui/src/settings.ts` (note: Role probe `<select>` was added in Round 4, role assignment UI still needed per `release-and-handoff/README.md:109`).
3. Expose `lens_suggest` in `frame`/`map` and `scout_rank` in `search` (or wrap them as a macro).

---

### 2.4 Project & Long-Horizon Logging Environments (Work & University) — **Score: 6.5 / 10 (Rich primitives built, largely disconnected from agent bundles)**

| Expected Feature | Present in Code? | Wired & Used? | Evidence |
|---|---|---|---|
| **Pursuits (`create_project`, `update_project`, `start_pursuit`)** | **Yes** (`start_pursuit` in `phases.yaml:53`, `pursuit_kind` in `create_project`) | **Half-wired** — `create_project` works in `frame` (`track1_dogfood_results.json:843`), **but `update_project` is in NO chat bundle** (F-07) | `track1_dogfood_results.json:6425` |
| **Milestones & Tasks (`task_add`, `task_done`, `agenda`)** | **Yes** (`agenda.py`, `tools/sessions.py`, `tools/library.py`) | **Half-wired** — `task_add` works in `plan`/`next`; `agenda` works everywhere; **`task_done` is in NO chat bundle** (F-07) | `track1_dogfood_results.json:6419` |
| **Pursuit Working Desk (`desk_pin`, `desk_show`, `desk_touch`, `desk_unpin`)** | **Yes** (`desk.py`, `tools/desk.py`, auto-injected context in `loop.py:885`) | **Disconnected** — `desk_show` is in `BUNDLE_TAIL` (`phases.yaml:36`) **and immediately stripped by `UPKEEP_TOOLS`** during every active phase (F-01)! `desk_pin`/`desk_touch`/`desk_unpin` are in **zero** chat bundles | `loop.py:169-170`, `track1_dogfood_results.json:6346-6440` |
| **Weekly Logging & Reflections (`activity`, `reflection_draft`, `weekly-review.yaml`)** | **Yes** (`weekly-review` pipeline + `reflection_draft` + `reflection_accept`) | **Unreachable to agents** — `reflection_draft` is in `UPKEEP_TOOLS` and no chat bundle; `run_pipeline` for `weekly-review` is only in `FOLDER_INTAKE` (`add_project`/`start_pursuit` only, and stripped by `UPKEEP_TOOLS`!) | `track1_dogfood_results.json:6391-6613` |
| **University Study & Spaced Recall (`learn` purpose, `understanding_record`, `understanding_due`, `review_due_open`, `review-due.yaml`)** | **Yes** (`phases.yaml:56, 196-250`, `tools/sessions.py:852-942`, Obsidian Tasks compatible) | **Partial** — `learn` purpose (`goal → baseline → focus → practice → consolidate → next`) works cleanly, **but** `understanding_due` & `review_due_open` are not in `no_session` or `learn` bundles (F-07) | `track1_dogfood_results.json:6424`, `phases.yaml:196-250` |
| **Working Notes (`write_note`, `edit_note`, `archive_note`)** | **Yes** (`tools/authoring.py:1-357`, digest-protected against overwriting human edits) | **Unreachable in chat bundles** — `write_note`, `edit_note`, `archive_note` are absent from all phase bundles (F-07) | `track1_dogfood_results.json:6342-6436` |

**Organic Expansion (Work & University Long-Horizon Logging):**
1. **Unblock the existing primitives**: remove `desk_show` and `reflection_draft` from `UPKEEP_TOOLS`, add `desk_pin`/`task_done`/`update_project`/`write_note`/`edit_note` to `start_pursuit` (`plan`/`check_out`) and `suggest`/`explore` (`check_out`), and add `understanding_due`/`review_due_open` to `no_session` & `learn:goal`.
2. **Add a `log_work` / `weekly_review` macro** wrapping `gather-agenda` + `gather-activity` + `gather-desk` + `reflection_draft` so an agent in any pursuit can trigger a weekly log in one tool call without bloating every turn's bundle.
3. **Add `work_log` / `study_pack` project templates** in `standard/` (reusing `create_project` sections + `task_add` + `desk_pin`) rather than building a separate task manager.
