# Multi-Channel Support Ledger: Librarian Dogfood v2, DeepInfra Second Readers, and Antigravity Validation

This report documents the three independent evidence channels used in Round 2, including exact costs, truncated outputs, and claim-by-claim verification outcomes so no unverified model assertion is treated as fact.

---

## 1. Channel 1 — Librarian Dogfood v2 (Isolated Scratch Vault)

- **Script:** `scratch/run_round2_librarian_dogfood.py`
- **Target:** Disposable temporary vault (`scratch/round2_dogfood_vault`, zero writes to `ACCEPT-02` or `Resource-Library`)
- **Output:** `scratch/round2_dogfood_results.json` (`580` lines, exit `0`)
- **Live MCP Probe (`F-08`):** `librarian_librarian:vault_status` -> `CORE_REQUIRED: the Core recorded for C:\Users\jakem\Librarian ACCEPT-02 Vault is no longer running`.

### Key Measurements Observed Directly
- **F-01 / F-07 Matrix:** `max_bundle_tools = 56`, `total_registered = 213`, `total_contribute_registered = 178`, `offered_working_false_count = 89`, `offered_working_true_count = 79`, `never_offered_even_via_macro_contrib_count = 87`, `never_offered_under_working_true_count = 97`, `stripped_by_working_true_active_phases_count = 37` across `10` distinct tools (`desk_show`, `doctor`, `evaluate`, `filters`, `list_claim_runs`, `provenance_check`, `run_list`, `run_pipeline`, `run_resume`, `run_status`).
- **F-03 / F-04 / F-05 / F-06 / F-09 / F-10 / F-11:**
  - `read_project(".git/config")` succeeded (`660` chars); `read_project(".env")` refused (`CREDENTIAL_REFUSED: .env`).
  - Unpruned `rglob("*")` scan on `D:\Librarian_V2` timed out at `12s`.
  - `project_edit(dry_run=True)` under `Ask` mode timed out `1037.1ms`, refused `PERMISSION_UNANSWERED`, parked session.
  - Default `sidecar()` resolved to `D:\Librarian_V2\librarian-app`.
  - `macro_run("intake-to-stage")` (`12.2ms`) and `macro_run("inspect-map-source")` (`30.6ms`) both succeeded.
  - `plan_adopt` accepted `D:\Librarian_V2` (`git: true`, `15,381` markdown files, `620` excludes).
  - `HELPER_TOOLS` project tool overlap remained `[]`.
- **Search & Option A Probes:**
  - HippoRAG query ranked `EXT_O3_2405.14831_HippoRAG` #1 (`1.0`); `9,422`-char `search` result compacted to `4,649` chars (`<= 4,800`, `9/11` items) and reconstructed byte-identically via `read_result`.
  - `open_session("apply")` -> `advance("find")` exposed `write_note`, `edit_note`, `task_add`; `write_note` and `task_add` succeeded; `learn` emitted its `apply` advisory; `task_add` with `📅 2026-12-10` under `Ask` mode parked after `1050.2ms` before Tasks-signifier validation ran (`R2-O1`).

---

## 2. Channel 2 — DeepInfra Second-Reader Delegations (`DeepSeek-V4.1-Flash`)

Both packets were executed via [`scripts/delegate_deepinfra.py`](file:///d:/Librarian_V2/scripts/delegate_deepinfra.py) with `--allow-stale-prices` (rate cards dated `2026-10-29`) and `--max-output-tokens 4096`. Both hit the `4,096`-token output cap (`truncated: true`) and were recorded in [`tmp/deepinfra-delegation/ledger.json`](file:///d:/Librarian_V2/tmp/deepinfra-delegation/ledger.json) via [`scripts/delegate_ledger.py`](file:///d:/Librarian_V2/scripts/delegate_ledger.py) as `partial`.

| Packet | Run ID | Tokens (In / Out) | Cost (USD) | Ledger State | Output File |
|---|---|---:|---:|---|---|
| `round2-ui-audit` | `20261202T152924-f79269cd` | `139,220 / 4,096` | `$0.0303016` | `partial` | [ui-audit.md](file:///d:/Librarian_V2/tmp/deepinfra-delegation/runs/20261202T152924-f79269cd-round2-ui-audit.md) |
| `round2-backend-audit` | `20261202T152948-8edf0f1f` | `37,964 / 4,096` | `$0.0100504` | `partial` | [backend-audit.md](file:///d:/Librarian_V2/tmp/deepinfra-delegation/runs/20261202T152948-8edf0f1f-round2-backend-audit.md) |
| **Total** | | **`177,184 / 8,192`** | **`$0.0403520`** | | |

### Claim-by-Claim Independent Verification

| DeepInfra Claim | File / Symbol | Independent Verdict | Ground-Truth Explanation |
|---|---|---|---|
| **Backend F1.1** (`_name_qualifies` ratio >= `0.5` on short names) | [`search.py:587-600`](file:///d:/Librarian_V2/src/resource_librarian/search.py#L587-L600) | **Confirmed (`R2-B1`, P2)** | Divides `len(clean_term) / len(flat_name)` with no upper cap or substring check; long matched terms over-qualify short names. |
| **Backend F1.2** (`_rare_terms` `total < 3` / small corpus) | [`search.py:296-309`](file:///d:/Librarian_V2/src/resource_librarian/search.py#L296-L309) | **Nuanced / Mostly Benign** | Confirmed `total < 3` returns `frozenset()`; at `total >= 3`, `count / total <= 0.15 or count <= 1` limits qualifying terms to `count <= 1` in small corpora (`3..13` docs), which is intentional. |
| **Backend F1.5** (`search` resets `_catalogue_rollups`) | [`search.py:635-638,674`](file:///d:/Librarian_V2/src/resource_librarian/search.py#L635-L674) | **Confirmed (`R2-B2`, P2 perf)** | `engine._catalogue_rollups = None` runs on every `search()` entry including recursive calls from `_everything()`. |
| **Backend F2.1** (`_compact_search_items` aborts on 1 bad row) | [`result_handles.py:299-311`](file:///d:/Librarian_V2/src/resource_librarian/result_handles.py#L299-L311) | **Confirmed (`R2-B3`, P2)** | Returns `None` on first non-dict or unnamed row, forcing raw JSON fallback instead of skipping bad rows. |
| **Backend F3.1** (Claimed **P0** Plan-mode bypass via `(arguments or {}).get(...)`) | [`registry.py:526-556`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L526-L556) | **Downgraded to P2 (`R2-B4`)** | Confirmed `AttributeError` when `arguments` is non-dict (`arguments` used before `coerce()` at `:556`), **but NOT a P0 bypass** — `AttributeError` aborts fail-closed before dispatch. |
| **UI `Staging.showTopic`** (missing `staged_revision` / error handling) | [`views.ts:1166-1182`](file:///d:/Librarian_V2/ui/src/views.ts#L1166-L1182) | **Confirmed (`R2-U1`, P2)** | Verified omission of `staged_revision`, omission of `r.refused`, and `clear(status)` instead of `decisionError()`. |
| **UI `Search.searchFor` / `activity`** (`change` fired before setting query) | [`views.ts:1314-1325`](file:///d:/Librarian_V2/ui/src/views.ts#L1314-L1325) | **Confirmed (`R2-U2`, P2)** | `dispatchEvent(new Event("change"))` runs `:1295` (`if (query.value.trim()) void run()`) before `this.queryInput.value = term`. |
| **UI `Search.run` / `runWork` race** (missing epoch guard) | [`views.ts:1329-1384`](file:///d:/Librarian_V2/ui/src/views.ts#L1329-L1384) | **Confirmed (`R2-U3`, P2)** | Confirmed no request-counter guard across async `api.tool` calls. |
| **UI `Views.paintBanner` poll/state ordering** | [`views.ts:586-659`](file:///d:/Librarian_V2/ui/src/views.ts#L586-L659) | **Rejected / Safe** | Checked `:594` (`if (this.stopped) return;` precedes timer scheduling at `:656`) and `:653-658` (`wasRunning` evaluated cleanly before assignment). |

**Takeaway on Channel 2:** DeepInfra's cheap `DeepSeek-V4.1-Flash` pass (`$0.04` total) surfaced real, subtle code-level issues (`R2-U1`, `R2-U2`, `R2-B1`, `R2-B3`), **but required strict code verification**: it inflated a fail-closed `AttributeError` into a P0 security bypass (`F3.1`), misread `paintBanner` timer guards, and missed the actual P1 build-breaking regression (`100vw` failing `test_obsidian_adapter_contract.py`) that Antigravity's pytest execution caught.

---

## 3. Channel 3 — Antigravity Static & Runtime Verification

| Measurement / Check | Round 1 | Round 2 |
|---|---:|---:|
| `src/resource_librarian` Python files / LOC | ~120+ / — | **182 files / 66,698 LOC** (`tools/`: `43` / `9,191` LOC) |
| Typed defs in `src/` | — | **2,859 / 3,109 (92.0%)** |
| `app.py` LOC / `app.py.tmp` present | `5,601` / Yes | **`5,601` / Yes** |
| `unused` imports / `except Exception` / `bare except` | `23` / — / `0` | **`23` / `147` / `0`** |
| `tests/` files / LOC | ~250 / — | **277 files / 50,878 LOC** |
| `ui/src/` TS files / LOC | — | **17 files / 8,467 LOC** |
| `audit_tool_access.py` | Clean (`213`) | **PASS** (`registered: 213, content: 103, conforms: 0, problems: []`) |
| `python -m compileall -q src/resource_librarian` | PASS | **PASS** |
| `npx --prefix ui tsc --noEmit` | — | **PASS** |
| Node/Playwright UI smoke checks (`6` scripts) | — | **6/6 PASS** |
| 23-file `pytest` regression battery (`task-477`) | (`F-02` & `F-15` failing) | **360 passed, 1 failed (`R2-U4` `100vw`), 1 deselected** (`202.13s`) |
