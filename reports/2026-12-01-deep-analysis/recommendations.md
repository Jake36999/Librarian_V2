# Recommendations & Organic Expansion Roadmap (`recommendations.md`)

**Branch:** `analysis/2026-12-01-deep-analysis`
**Scope:** Final synthesis phase converting all verified Track 1, Track 2, and Cline case-study findings into prioritized **Now (P1 Blockers)**, **Next (P2 Hardening & Switchover)**, and **Organic Expansion** actions built strictly on Librarian's existing primitives.

---

## 1. Now — P1 Fixes Before Next Release / Live Rollout

| Priority | Action | Exact Target & Seam | Verification Criteria |
|---|---|---|---|
| **1. Reconcile `UPKEEP_TOOLS` with `phases.yaml` & `FOLDER_INTAKE`** (Closes **F-01**) | Stop `loop.py:306` (`working=True`) from stripping tools explicitly declared in a phase's `phases.yaml` bundle/tail or `FOLDER_INTAKE` (especially `run_pipeline`, `run_resume`, `run_status`, `run_list`, `desk_show`, `doctor`, `evaluate`, `list_claim_runs`, `filters`, `provenance_check`). Keep `UPKEEP_TOOLS` only as a filter for legacy `use_tool_bundles=False` mode, or remove those 10 tools from `UPKEEP_TOOLS`. | `src/resource_librarian/loop.py:161-170, 306`, `tests/test_library_status_tools.py:36,59` | Update `test_library_status_tools.py` to assert `bundle_selection(..., working=True)` retains all declared `FOLDER_INTAKE` and `BUNDLE_TAIL` tools; all pass. |
| **2. Resolve `MAX_BUNDLE_TOOLS = 56` vs. G5 Spend Cap Regression** (Closes **F-02**) | Fix `tests/test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent` failing (`1 == 2`). Either slim `BUNDLE_TAIL` / `FOLDER_INTAKE` (moving rarely used vault-status/remedy tools into one `vault_summary` or macro-only surface) so schema overhead returns within the `$0.05` two-turn budget, **or** calibrate `audited` phase bundles (`phases.yaml:286-332`) to exclude non-audited `BUNDLE_TAIL` items unless needed. | `src/resource_librarian/standard/phases.yaml:36`, `src/resource_librarian/agent_runtime.py:29, 496`, `tests/test_g5_readiness.py:287-307` | `pytest tests/test_g5_readiness.py tests/test_library_status_tools.py` passes **100%** with `working=True` and `working=False`. |
| **3. Fix `read_project` Security Leak (`.git/config`) & Hang (`rglob("*")`)** (Closes **F-03, F-04**) | (a) Apply `STRUCTURAL_DOT_DIRS` / dot-segment rejection inside `read_project(path)` (`tools/sessions.py:839-847`) matching `tools/browse.py:30,53`. (b) Replace `root.rglob("*")` in `tools/sessions.py:834` and `projects.py:300` with `os.walk` that prunes `SKIP_DIRS` (`.git`, `.venv`, `node_modules`, `__pycache__`, `dist`, `build`, `librarian-app`) in-place before descending. | `src/resource_librarian/tools/sessions.py:833-847`, `src/resource_librarian/projects.py:300-303` | `read_project(".git/config")` refuses; `read_project("")` on `D:\Librarian_V2` completes in `<1s`. |
| **4. Fix `project_edit(dry_run=True)` Broker Wait & Decouple `projects.sidecar()`** (Closes **F-05, F-06**) | (a) Skip `broker.check()` (and `ALWAYS_ASK`) when `spec.previews and kwargs.get("dry_run") is True` in `registry.py:600-613`, and check `writes` permission before prompting. (b) Store project sidecars under `.librarian/project-sidecars/` unconditionally by default in `projects.py:60-64` (instead of checking `geographer.json`), with explicit opt-in if in-repo `librarian-app/` is ever desired. | `src/resource_librarian/registry.py:600-613`, `src/resource_librarian/projects.py:60-64` | `project_edit(..., dry_run=True)` returns a diff immediately without parking the session; `projects.add_root` never creates `<repo>/librarian-app/` by default. |
| **5. Clean Stray Package Artifact (`app.py.tmp`) & Verify Live MCP/Core Parity** (Closes **F-08, F-13**) | Delete `src/resource_librarian/app.py.tmp`, verify `host status` / `_code_stamp()` before any live test run, and ensure the MCP vault (`ACCEPT-02` or `Resource-Library`) runs the matching Core + `geo-runtime-release` build. | `src/resource_librarian/app.py.tmp`, `host.py` | Zero `.tmp` files under `src/`; `/api/state` `code.commit` matches `git rev-parse --short HEAD`. |

---

## 2. Next — P2 Hardening, Hygiene & Parity

1. **Expose Unreachable Tools Intentionally (`89/178` gap, Closes F-07):** Audit the 89 unreachable `consult`/`contribute` tools (`track1_dogfood_results.json:6340-6437`) and decide explicitly for each: (a) add to the appropriate `phases.yaml` phase (`write_note`/`edit_note`/`task_done`/`desk_pin`/`update_project` in pursuit/checkout; `delegate` in `map`/`search`; `request_envelope` in `frame`/`preflight`; `lens_suggest` in `frame`/`map`), (b) wrap in a YAML workflow/macro, or (c) document as CLI/UI-only.
2. **Fix `macro_run` Card Naming & `plan_adopt` Repo Guard (Closes F-09, F-10):** Update `tools/macros.py:28` to cite `inspect_map_source` and `intake_to_stage` (underscores), and add a `git` warning/stop check in `content_roots.plan_adopt` unless explicitly overridden so code repos aren't accidentally adopted as vaults.
3. **Stabilize `test_the_watcher_stays_within_its_cpu_budget_on_2000_files` (Closes F-15):** Measure process CPU time rather than wall-clock CPU share under parallel pytest contention, or tag it `@pytest.mark.slow` so fast CI stays deterministic.
4. **Decompose `app.py` (5,601 LOC) & `tools/sessions.py` (2,936 LOC) (Closes F-13):** Split `app.py` into route modules (`routes_core.py`, `routes_chat.py`, `routes_staging.py`, `routes_hosts.py`) and extract `tools/projects.py` + `tools/learning.py` out of `tools/sessions.py`. Remove unused imports (23 candidates) and archive/clean root `week-03-*` and `tmp/` clutter.
5. **Update `plugin/` & Docs Drift (Closes F-12, F-14):** Sync `plugin/skills/research-session/SKILL.md` with all 8 `phases.yaml` purposes, update `docs/access-model.md` (remove stale "12-tool cap"), add an `oracle` role assignment control to `ui/src/settings.ts`, and execute the `reports/2026-11-29-sprint-closeout` switchover gate to flip M1b/M4/F `report`-mode guards to `refuse`.

---

## 3. Organic Expansion Roadmap (Reusing Existing Librarian Primitives)

Rather than bolting on external frameworks, Librarian can unlock **Development** and **Long-Horizon Work/University** environments organically using its existing `phases.yaml` + `research_grains.py` + `projects.py` + `workflows.py` + `desk.py` primitives:

1. **Development (`develop` purpose + Tier-A code verifiers):**
   - **Reuse:** `audited` round structure (`manage → preflight → execute → audit → reduce`), `projects.py`, `workbench.py` (`--network none` Docker / Windows Job), `delegate.py`, and `research_grains.py`.
   - **Add:**
     - Add `read_project` and `project_map` to `HELPER_TOOLS` (`tools/delegate.py:17`) for parallel read-only repo exploration.
     - Register `dev.typecheck_clean` and `dev.tests_passed` Tier-A verifiers in `research_grains.py` backed by pinned `workbench`/`sandbox_run` receipts (structural cure for the Cline *"3112 tests passed at 12%"* hallucination).
     - Add a `develop` session purpose in `phases.yaml` exposing `read_project`, `project_map`, `project_edit` (dry-run free, apply brokered), and `verify_grain` in bounded rounds.
2. **Work & University Long-Horizon Logging (`start_pursuit` + `learn` + `weekly-review`):**
   - **Reuse:** `create_project` / `update_project`, `task_add` / `task_done`, `desk_pin` / `desk_show`, `understanding_due` / `review_due_open`, `weekly-review.yaml`, and `write_note` / `edit_note`.
   - **Add:**
     - Wire `desk_pin`, `desk_show`, `task_done`, `update_project`, and `write_note` into `start_pursuit` and `check_out` bundles in `phases.yaml`.
     - Wire `understanding_due` and `review_due_open` into `no_session` and `learn:goal` bundles.
     - Expose `weekly-review` (`gather-agenda` → `gather-activity` → `gather-desk` → `reflection_draft`) as a first-class macro (`weekly_review`) so agents can generate grounded weekly progress logs in one audited step.
3. **Co-Work & Research Polish:**
   - Wire `request_envelope` into `frame` / `preflight` so agents pre-negotiate batch write permissions once per run instead of stalling on 600s `Ask` prompts.
   - Surface `lens_suggest` and `scout_rank` in `map`/`search` so domain assessment lenses and candidate ranking are actively used in standard research threads.
