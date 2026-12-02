# Code Quality, Testing, Security & Hygiene (`code-quality.md`)

**Branch:** `analysis/2026-12-01-deep-analysis`
**Measurement Basis:** Quantitative AST scan (`code_metrics.json`), `tsc --noEmit`, `python -m compileall`, full fast `pytest` run, isolated re-verification of all failures, and manual inspection of security/surface code.

---

## 1. Quantitative Codebase Metrics

| Metric | Value | Notes |
|---|---|---|
| **Python source (`src/resource_librarian/`)** | **182 files, 66,405 LOC** | Includes `tools/`: **43 files, 9,151 LOC** |
| **Test suite (`tests/`)** | **276 files, 50,591 LOC** | 0.76 test-to-source LOC ratio |
| **Web UI TypeScript (`ui/src/`)** | **17 files, 8,113 LOC** | No JS framework; compiled via `esbuild` (`ui/build.mjs`) |
| **Type annotation coverage (`src/`)** | **2,851 / 3,101 defs (91.9%)** | Strong typing discipline |
| **Syntax errors (`compileall` + AST)** | **0** | Clean compilation across all 182 Python files |
| **Bare `except:` clauses** | **0** | All broad catches are typed (`145` `except Exception`) |
| **`TODO` / `FIXME` / `XXX` / `HACK`** | **0** | Technical debt is tracked in `docs/` & `reports/`, not stray comments |
| **Unused import candidates** | **23** | E.g. `Path` in `checkpoints.py:8`, `target_audit.py:22`; `REGISTRY` in `repair.py:29`; `urllib` in `clerk.py:45-46` |
| **Registered tools vs `tool-access-declarations.json`** | **213 / 213 exact match** | 0 undeclared tools, 0 stale declarations (`94` consult, `84` contribute, `35` curate) |

### Top 10 Module Hotspots & Import Coupling

| Module | LOC | Fan-out (internal imports) | Concern |
|---|---:|---:|---|
| `src/resource_librarian/app.py` | **5,601** | **45** | God-object HTTP server, routes, SSE hub, profile/route guards, state projection, host stop, and lifecycle. Needs decomposition (`routes_*.py`, `readiness.py`). |
| `src/resource_librarian/tools/sessions.py` | **2,936** | **27** | Bundles session CRUD, project tools (`read_project`, `project_scan`, `project_edit`, `project_map`), learning tools, briefs, offerings, and activity into one file. |
| `src/resource_librarian/session.py` | **2,164** | 9 | Session event log, state fold, `GATES`, envelopes, rewind, `authorize_call`, `after_call`. |
| `src/resource_librarian/clerk.py` | **1,757** | 7 | Clerk task schemas, queue, prompts, response parsing, quote location. |
| `src/resource_librarian/hosts.py` | **1,624** | 6 | Host registry, presets, discovery, health probes. |
| `src/resource_librarian/loop.py` | **1,498** | **19** | Chat turn loop, `UPKEEP_TOOLS`, `narrowed()`, `volatile_state()`, loop detector. |
| `src/resource_librarian/model_invocation.py` | **1,470** | 1 | Immutable invocation plans, adapters, traces (low coupling — well isolated). |
| `src/resource_librarian/staging.py` | **1,359** | **14** | Airlock lifecycle, summary cache, assisted review, acceptance. |
| `src/resource_librarian/coordination.py` | **1,236** | 4 | VaultCoordinator, VaultWriter, DocumentLeases, fingerprints. |
| `src/resource_librarian/batch.py` | **1,220** | **17** | 9-stage enrichment batch runner. |

**Highest fan-in modules:** `resource_librarian` (`102`), `vault` (`70`), `rules` (`66`), `registry` (`64`), `coordination` (`62`), `staging` (`31`), `evidence` (`28`).

**UI TypeScript hotspots (`ui/src/`, 8,113 LOC):** `settings.ts` (1,686), `views.ts` (1,455), `main.ts` (1,261), `chat.ts` (1,227), `panels.ts` (853), `pane.ts` (530).

---

## 2. Live Static & Test Validation Results

| Check | Command | Outcome | Notes |
|---|---|---|---|
| **TypeScript typecheck** | `npx --prefix ui tsc --noEmit -p ui/tsconfig.json` | **PASS (exit 0, 0 errors)** | Confirms Round 4 UI changes typecheck cleanly (unlike Cline's `as View` cast workaround). |
| **Python bytecode compile** | `D:\Librarian_V2\.venv\Scripts\python.exe -m compileall -q src/resource_librarian` | **PASS (exit 0)** | All 182 Python files compile cleanly. |
| **Full fast `pytest` suite** | `D:\Librarian_V2\.venv\Scripts\python.exe -m pytest -q --tb=short --durations=15` | **3,115 passed, 5 failed, 1 skipped, 5 deselected** (`1,848.63s` / `30m 48s`) | Slowest test: `test_audit_projection.py::test_every_projection_fits_its_token_budget` (`44.54s` setup), `test_foreign_reader_pins_wal_without_blocking_core_progress` (`33.10s`). |
| **Isolated failure re-run** | `pytest tests/test_round5_ux_and_agent_fixes.py tests/test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent tests/test_adoption.py::test_the_watcher_stays_within_its_cpu_budget_on_2000_files` | **9 passed, 1 failed (`8.53s`)** | Separates real regression from transient/contention failures (table below). |

### Triage of the 5 Full-Suite Failures

| Test                                                                                                                                     | Full-Suite Result                    | Isolated Re-run                      | Root Cause                                                                                                                                                                                                                                                      |
| ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------ | ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tests/test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent`                                                                | **FAIL** (`0.02 <= 0.05 and 1 == 2`) | **FAIL** (`0.02 <= 0.05 and 1 == 2`) | **Real deterministic regression (F-02):** Widening `BUNDLE_TAIL` to 19 tools / `MAX_BUNDLE_TOOLS=56` increased tool-schema token overhead in the pre-call cap check, so the `$0.05` cap stops after 1 call instead of 2 (`tests/test_g5_readiness.py:287-307`). |
| `tests/test_adoption.py::test_the_watcher_stays_within_its_cpu_budget_on_2000_files`                                                     | **FAIL** (`cpu_share: 0.255 <= 0.2`) | **PASS**                             | CPU-contention timing sensitivity during the 30-minute run (`tests/test_adoption.py:212`).                                                                                                                                                                      |
| `tests/test_round5_ux_and_agent_fixes.py` (3 tests: `test_loop_turn_denials_...`, `test_geo_outage_note_...`, `test_folder_service_...`) | **FAIL** (mid-edit mismatch)         | **PASS (all 8/8 tests pass)**        | External working-tree updates to `test_round5_ux_and_agent_fixes.py` / `loop.py` occurred while the 30-minute suite was running (`16:41`–`22:27`); all 8 pass cleanly on final disk state.                                                                      |

**Test coverage blind spots observed:**
- `tests/test_library_status_tools.py:36,59` tests `bundle_selection(..., working=False)` and therefore missed `UPKEEP_TOOLS` stripping 10 tools when `Loop.tools()` passes `working=True` (F-01).
- `read_project` lacked a negative test for `.git/config` and a large-repo `node_modules`/`.venv` directory-listing test (F-03, F-04).

---

## 3. Security & Robustness Audit

- **F-03 (P1) — `read_project` dot-dir / `.git/config` exposure (`tools/sessions.py:839-847`):**
  - `read_project("")` filters out dot-dirs in its listing (`tools/sessions.py:835`), **but** `read_project(path)` only checks `refuse_credentials(target)` and `root not in target.parents`. Unlike `tools/browse.py:30,53` (`STRUCTURAL_DOT_DIRS = {".git", ".hg", ".svn", ".librarian"}`), `read_project` does not reject `.git/*`. **Live verified:** `read_project(".git/config")` returned the repository's `.git/config` contents verbatim. (Credential risk if remote URLs embed PATs/tokens, as explicitly noted in `tools/browse.py:28-29`).
- **F-04 (P1) — Unpruned `rglob("*")` DoS in `read_project("")` & `projects.revision()`:**
  - `tools/sessions.py:834` and `projects.py:300` walk every file in `.venv/`, `.git/`, and `node_modules/` before discarding them in a generator expression. Timed out `>12s` in benchmark and hung `>180s` in Track 1 on `D:\Librarian_V2`.
- **F-06 (P1) — `projects.sidecar()` defaults to mutating the target repo (`projects.py:60-64`):**
  - Writes `<repo>/librarian-app/` inside the target codebase unless `.librarian/geographer.json` enables Geo-Grapher (`folder_review.py:163-165`), silently violating read-only expectations on libraries without Geo enabled.
- **Strong security controls verified:**
  - `credentials.py:13-27` reliably refused `.env` (`CREDENTIAL_REFUSED`).
  - `model_invocation.py` & `session.py:2157` (`_SECRET_NAME` regex) redact keys/tokens/commission IDs from session traces and model plans.
  - `workbench.py:75,210-213` enforces `--network none --cap-drop ALL --security-opt no-new-privileges` and `image@sha256:` pinning for Docker engagements.
  - `registry.py` enforces `CLOSED_ACTION_REGISTRY` and `TIER_REFUSED` (`grant_commission`, `engagement_start`, `set_requirement` all refused at `contribute` tier in Track 1).

---

## 4. Repository Hygiene & Docs-vs-Code Drift

- **Package & Repo Clutter:**
  - `src/resource_librarian/app.py.tmp` (`309,059` bytes, mtime `2026-12-01 01:06`) sits directly inside the shipped Python package tree (`src/resource_librarian/`).
  - Repo root contains untracked/temporary artifacts: `week-03-concepts/`, `week-03-.51a2c990/`, `test-prog/`, `tmp/` (25+ old sprint/QA/pytest directories), `uv.lock`, and 50+ `.canvas.*.bak` backup files under `reports/`.
- **Surface Parity (`ui/`, `obsidian/`, `plugin/`):**
  - `ui/src/` (`tsc` clean) and `obsidian/dist/` (`main.js` rebuilt `2026-12-01 21:52`) were audited cleanly in `reports/2026-11-27-ui-plugin-audit/README.md` (`82/82` `/api/` routes match `app.py`), though desktop Obsidian itself remains un-driven (`reports/2026-11-29-sprint-closeout/README.md:36`).
  - `plugin/` (Cowork plugin) has not been updated since `2026-09-26` and documents only 4/8 session purposes (`plugin/skills/research-session/SKILL.md:15-20`).
- **Docs-vs-Code Drift:**
  - `docs/tool-access-declarations.json`: **213/213 exact match** with live `REGISTRY`.
  - `docs/access-model.md:134`: still states a `"12-tool cap"` while `MAX_BUNDLE_TOOLS = 56` (`agent_runtime.py:29`).
  - `docs/access-conformance-sweep.md`: still records the pre-S1 180-tool census (`0/98`).
