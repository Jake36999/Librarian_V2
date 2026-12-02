# Deep Analysis Round 2 — Executive Summary (`2026-12-02`)

**Repository:** [D:\Librarian_V2](file:///d:/Librarian_V2) (`resource-librarian` `2.1.0.dev0`)
**Branch / State:** `analysis/2026-12-01-deep-analysis` (`1b69e50` plus uncommitted Round 4–7 working-tree edits across 42 tracked files, 4 untracked Round 4–6 test files, and Round 1 reports)
**Scope & Method:** Strict read-only re-audit combining (1) **Librarian Dogfood v2** against an isolated scratch vault, (2) two bounded **DeepInfra `DeepSeek-V4.1-Flash` second-reader calls** (`$0.040352` total; every cited claim independently checked against code), and (3) **Antigravity static/runtime verification** (AST metrics, `compileall`, `tsc --noEmit`, `audit_tool_access.py`, 6 Playwright/Node UI smoke scripts, and a 23-file `pytest` regression battery).

---

## Executive Verdict

Rounds 5, 6, Option A, and Round 7 delivered **real, verified user-facing and agent-facing progress**:
- **Hard-cap budget bug fixed (F-02):** `tests/test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent` now **passes**, aided by `_permission_mode_note()` returning `""` inside `audited` sessions so budget-sensitive runs stay byte-identical.
- **Macro naming friction fixed (F-09):** `macro_run("intake-to-stage")` and `macro_run("inspect-map-source")` now normalize cleanly via [`macros.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/macros.py) and [`registry.py`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L643-L646).
- **Rare-entity search recall, oversized result projection, and `apply`/`find` authoring work end-to-end:** Rare-entity queries rank target sources (`EXT_O3_2405.14831_HippoRAG` rank `1.0`), `result_handles` compacts oversized search payloads to `4,649` chars (`<= 4,800`) while `read_result` reconstructs exact bytes, `open_session(purpose="apply")` -> `advance("find")` unlocks `write_note`, `edit_note`, and `task_add`, and `learn` emits its Option A advisory when asked for a summary/note rather than coaching.
- **UI type-safety & all 6 browser smoke suites pass:** `tsc --noEmit` exits `0`, build artifacts (`src/resource_librarian/ui/` and `obsidian/dist/`) match `ui/src/`, and all 6 Node/Playwright smoke scripts exit `0`.

However, **several structural issues from Round 1 remain untouched, and Round 7 introduced one concrete CSS contract regression**:
1. **New P1 regression — Obsidian viewport-width contract broken:** Round 7's Settings dialog sizing in [`ui/src/style.css`](file:///d:/Librarian_V2/ui/src/style.css#L442-L444) (and built [`obsidian/dist/styles.css`](file:///d:/Librarian_V2/obsidian/dist/styles.css)) uses `100vw`, causing [`tests/test_obsidian_adapter_contract.py::test_width_rules_follow_the_librarian_root_not_the_window`](file:///d:/Librarian_V2/tests/test_obsidian_adapter_contract.py#L85-L95) to **fail** in the 23-file `pytest` battery (`360 passed, 1 failed, 1 deselected`).
2. **Core Round 1 structural issues remain open:** `working=True` strips `10` tools across **37** active phases (**F-01**); `87/178` (`48.9%`) `contribute` tools are still never offered (**F-07**); `read_project(".git/config")` still succeeds (**F-03**); `read_project("")` still stalls >12s on `rglob("*")` (**F-04**); `project_edit(dry_run=True)` and `task_add` with `📅` under `Ask` mode stall 1s on `PERMISSION_UNANSWERED` and park the session (**F-05**, **R2-O1**); default `sidecar()` still points inside `D:\Librarian_V2\librarian-app` (**F-06**); live MCP vault Core (`C:\Users\jakem\Librarian ACCEPT-02 Vault`) is down (`CORE_REQUIRED`) (**F-08**); `plan_adopt` permits git repos (**F-10**); `HELPER_TOOLS` exposes zero project tools (**F-11**); `src/resource_librarian/app.py.tmp` still sits in `src/` (**F-13**).

---

## Round 1 Findings Status (`F-01` .. `F-15`)

| ID | Area | Round 1 Verdict | Round 2 Status | Evidence |
|---|---|---|---|---|
| **F-01** | `working=True` phase stripping | Open (P0) | **Still Open** (expanded: `36` -> `37` phases) | [Dogfood v2](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-02** | `test_the_cap_stops_a_call_before_it_is_sent` failure | Open (P0) | **Fixed** | `23 passed in 7.45s` + 23-file battery (`test_g5_readiness.py` pass) |
| **F-03** | `read_project` reads `.git/config` | Open (P0) | **Still Open** (`dotgit_ok: true`, `660` chars) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-04** | `read_project("")` unpruned `rglob("*")` hang | Open (P1) | **Still Open** (`timed_out: true` at `12s`) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-05** | `project_edit(dry_run=True)` parks Ask session | Open (P1) | **Still Open** (`1037.1ms`, `PERMISSION_UNANSWERED`, `parked`) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-06** | Default `sidecar()` writes inside repo | Open (P1) | **Still Open** (`D:\Librarian_V2\librarian-app`) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-07** | `89/178` unreachable `contribute` tools | Open (P1) | **Partially Improved** (`89` -> `87` unreachable) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-08** | Live MCP Core unavailable | Open (P1) | **Still Open** (`CORE_REQUIRED` on `ACCEPT-02`) | `librarian_librarian:vault_status` live probe |
| **F-09** | `macro_run` hyphen vs underscore card trap | Open (P1) | **Fixed** | [macros.py](file:///d:/Librarian_V2/src/resource_librarian/tools/macros.py), [registry.py](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L643-L646) |
| **F-10** | `plan_adopt` permits active git repo (`15,381` md) | Open (P1) | **Still Open** (`ok: true`, `git: true`, `620` excludes) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-11** | `HELPER_TOOLS` lacks project tools | Open (P1) | **Still Open** (`[]`) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-12** | Claude Code `plugin/` parity lag | Open (P2) | **Not targeted / Assumed Open** (unchanged scope) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-13** | `app.py` (`5,601` LOC), `app.py.tmp`, `23` unused imports | Open (P2) | **Still Open** (`app.py.tmp` present; `23` unused imports) | [new-areas-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/new-areas-audit.md) |
| **F-14** | `docs/access-model.md` still cites 12-tool cap | Open (P2) | **Still Open** (`MAX_BUNDLE_TOOLS = 56`) | [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) |
| **F-15** | Prior `test_adoption.py` failure in `.pytest_cache` | Open (P2) | **Passing now** (inside 23-file battery) | `task-477` (`360 passed, 1 failed, 1 deselected`) |

---

## New Round 2 Findings

| ID | Severity | Component | Summary | Evidence |
|---|---|---|---|---|
| **R2-U4** | **P1** | UI / Obsidian CSS | `dialog.lib-dialog.lib-settings` uses `100vw` (`ui/src/style.css:442,444` & `obsidian/dist/styles.css`), breaking MF-008 Obsidian width contract test | [`test_obsidian_adapter_contract.py`](file:///d:/Librarian_V2/tests/test_obsidian_adapter_contract.py#L85-L95) (`FAILED` in `task-477`) |
| **R2-O1** | **P1** | Tool validation vs Broker | `task_add` validates Tasks signifiers (`📅`) *after* `broker.check`, so malformed calls wait `1s` for Ask approval and park the session (`1050.2ms`) | [`library.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/library.py#L497-L505), [`registry.py`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L600) |
| **R2-B1** | **P2** | Search name matching | `_name_qualifies` divides `len(clean_term) / len(flat_name)` without upper-bounding against substrings, over-qualifying long query terms on tiny names | [`search.py`](file:///d:/Librarian_V2/src/resource_librarian/search.py#L587-L600) |
| **R2-U1** | **P2** | UI Staging Topics | `Staging.showTopic` omits `staged_revision`, omits `r.refused` from error text, and bypasses `this.decisionError` | [`views.ts`](file:///d:/Librarian_V2/ui/src/views.ts#L1166-L1182) |
| **R2-B2** | **P2** | Search `all` rollup perf | `search()` resets `engine._catalogue_rollups = None` on each recursive call from `_everything()` | [`search.py`](file:///d:/Librarian_V2/src/resource_librarian/search.py#L674) |
| **R2-B3** | **P2** | Result projection fallback | `_compact_search_items` aborts on the first non-dict or unnamed row (`return None`), falling back to raw JSON truncation | [`result_handles.py`](file:///d:/Librarian_V2/src/resource_librarian/result_handles.py#L299-L311) |
| **R2-B4** | **P2** | Registry Plan-mode typing | `broker_early` reads `(arguments or {}).get("dry_run")` *before* `coerce()`, raising unhandled `AttributeError` on non-dict `arguments` (not a bypass; fails closed) | [`registry.py`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L526-L556) |
| **R2-U2** | **P2** | UI Search event order | `Search.searchFor` dispatches `scopeSelect` `change` *before* setting `queryInput.value`, firing a stale query if `queryInput` is non-empty | [`views.ts`](file:///d:/Librarian_V2/ui/src/views.ts#L1314-L1325) |
| **R2-U3** | **P2** | UI Search race condition | `Search.run` and `Search.runWork` lack monotonic epoch guards against out-of-order async responses | [`views.ts`](file:///d:/Librarian_V2/ui/src/views.ts#L1329-L1384) |
| **R2-U5** | **P2** | Round 7 carry-over gaps | `Catalogue` (`<summary>`) still unrendered; 0 waiting folders / 0 Oracle tickets tested; long due-date tokens (`📅 2026-12-09`) wrap mid-token in narrow viewports | [Notes](file:///c:/Users/jakem/Documents/librarian%20ui%20fix%20and%20improvment%20rounds..txt#L508-L509) |

---

## Scorecard (Round 1 -> Round 2)

| Dimension | Round 1 | Round 2 | Delta & Rationale |
|---|---:|---:|---|
| Architecture & Trust Boundaries | 6.5 / 10 | **6.5 / 10** | Unchanged: single-writer Core solid, but F-03/F-04/F-06/F-10 remain open. |
| Orchestration & Session Integrity | 6.0 / 10 | **6.8 / 10** | `+0.8`: `F-02` & `F-09` fixed, `TOOL_BUNDLE_REFUSED`, Option A `apply`/`find`, `_permission_mode_note` all verified; `F-01` (`37` phases) & `R2-O1` hold it back. |
| Search & Context Projection | *(new)* | **8.0 / 10** | Rare-entity recall (`1.0` rank), advisories, and exact `4,649 <= 4,800` compact `result_handles` projection work cleanly; minor `R2-B1..B3` polish left. |
| Permissions & Security | 7.0 / 10 | **7.0 / 10** | Access declarations (`213/213`) clean and fail-closed (`R2-B4` is not a bypass), offset by `F-03` (`.git/config`) & `F-05`/`R2-O1` early Ask parking. |
| Web UI / Obsidian Parity & UX | *(new)* | **7.5 / 10** | Round 7 fixes landed cleanly, `tsc` + all 6 Node smoke checks pass, and bundles match `ui/src/`, **minus `-1` for the `100vw` contract regression (`R2-U4`)** and `showTopic` (`R2-U1`). |
| Test Health & Verification | 7.0 / 10 | **7.8 / 10** | `F-02` & `F-15` fixed; `360/361` targeted/regression tests pass, only `test_width_rules_follow_the_librarian_root_not_the_window` failing. |
| Maintainability & Docs Alignment | 6.0 / 10 | **6.0 / 10** | Still `66,698` LOC across `182` Python modules (`app.py` `5,601` LOC), `app.py.tmp` present, `23` unused imports, `12`-tool doc drift (`F-14`). |

---

## Validation Commands Executed in Round 2

| Check | Scope / Command | Outcome | Notes |
|---|---|---|---|
| Python bytecode compile | `.venv\Scripts\python.exe -m compileall -q src/resource_librarian` | **PASS** (exit `0`) | Zero syntax errors |
| Tool access conformance | `.venv\Scripts\python.exe scripts/audit_tool_access.py` | **PASS** (exit `0`) | `registered: 213, content: 103, conforms: 0, problems: []` |
| Targeted Round 5–6 tests | `pytest` on `test_g5_readiness::test_the_cap...`, `test_round6...`, `test_library_status_tools`, `test_round5...` | **PASS** (`23 passed in 7.45s`) | Confirms **F-02 fixed**, HippoRAG recall, `result_handles`, `TOOL_BUNDLE_REFUSED` |
| 23-file regression battery | `pytest -q --tb=short` across 23 core/UI/orchestration files (`task-477`) | **1 FAIL / 360 PASS** (`1 deselected`, `202.13s`) | Single fail: `tests/test_obsidian_adapter_contract.py::test_width_rules_follow_the_librarian_root_not_the_window` (`100vw`) |
| TypeScript typecheck | `npx --prefix ui tsc --noEmit -p ui/tsconfig.json` | **PASS** (exit `0`) | Zero type errors |
| Node/Playwright UI smokes | All 6 `ui/*.mjs` smoke scripts (`obsidian-view`, `folder-intake`, `model-card`, `catalogue`, `workspace`, `permissions-staging`) | **PASS** (all 6 exit `0`) | `LIBRARIAN_PHASE8_QA` / `QA_OUT` directed to scratch dir |
| Codebase metrics | AST/regex scan via `scratch/collect_code_metrics.py` | **PASS** (exit `0`) | `182` `src/` files (`66,698` LOC), `277` test files (`50,878` LOC), `17` `ui/src` TS files (`8,467` LOC) |
| Librarian Dogfood v2 | `scratch/run_round2_librarian_dogfood.py` on disposable scratch vault | **PASS** (exit `0`) | `580`-line JSON report (`scratch/round2_dogfood_results.json`) |
| DeepInfra 2nd-reader runs | `round2-ui-audit` (`20261202T152924-f79269cd`) + `round2-backend-audit` (`20261202T152948-8edf0f1f`) | **PARTIAL** (`$0.040352`) | Both hit `max_output_tokens=4096`; verified claims logged as `partial` |

---

## Companion Reports

1. [remediation-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/remediation-audit.md) — Item-by-item audit of `F-01`..`F-15` plus Round 5/6/Option A/Round 7 deliverables.
2. [new-areas-audit.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/new-areas-audit.md) — Deep dive into search recall & projection, `apply`/`learn` truthfulness, workflow & folder UX, and Web UI / Obsidian parity.
3. [deepinfra-and-librarian-support.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/deepinfra-and-librarian-support.md) — Channel 1 Dogfood v2, Channel 2 DeepInfra claim-by-claim verification ledger, and Channel 3 validation runs.
4. [recommendations-round2.md](file:///d:/Librarian_V2/reports/2026-12-02-deep-analysis-round2/recommendations-round2.md) — Updated prioritized Now / Next / Later remediation & expansion roadmap.
