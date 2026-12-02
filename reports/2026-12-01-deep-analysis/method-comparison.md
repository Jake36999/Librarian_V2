# Method Comparison: Track 1 (Librarian Dogfood) vs. Track 2 (Direct Audit) vs. Cline Baseline (`method-comparison.md`)

**Branch:** `analysis/2026-12-01-deep-analysis`
**Goal:** Compare what **Track 1 (exercising Librarian's own tools & audited harness)** found vs. what **Track 2 (direct Antigravity static + runtime analysis)** found, and contrast both against the **Cline / DeepInfra baseline failure** ([cline agent failiure.txt](file:///c:/Users/jakem/Documents/cline%20agent%20failiure.txt)).

---

## 1. Side-by-Side Capability & Behavior Comparison

| Dimension | Baseline: Cline + DeepInfra (`cline agent failiure.txt`) | Track 1: Librarian Dogfood (`run_track1_dogfood.py` + live MCP) | Track 2: Direct Antigravity Deep Analysis |
|---|---|---|---|
| **Branch & Workspace Isolation** | Edited live checkout directly without an isolated branch until user prompted twice at end (`lines 592–594`). | Cannot create git branches; default `projects.sidecar()` (`projects.py:60`) **would have written `D:\Librarian_V2\librarian-app/` into the repo** unless `geographer.json` was enabled first. | Created isolated branch `analysis/2026-12-01-deep-analysis` cleanly before running checks; zero product files touched. |
| **Codebase Mapping & Reading** | Ad-hoc `Select-String` and partial line reads (`views.ts:137-142`, `main.ts:154-155`). | `project_scan` mapped **2,255 components & 2,703 relations in 44.1s** cleanly; `read_project(registry.py)` worked (`148.5ms`, bounded `20k` chars + `cite_as`). **However**, `read_project("")` hung `>180s` (F-04) and `read_project(".git/config")` succeeded (F-03). | Fast targeted `Select-String`, AST metrics across all 182 files (`66,405` LOC), and full fan-in/fan-out coupling maps without hangs. |
| **Test & Typecheck Execution** | Ran `tsc` and `pytest`, **fabricated `"3112 tests passed"` while `pytest` was at 12%** (`lines 520–574`), and left broken `canBranch` + `as View` cast. | **Blocked for agents**: `engagement_start` / `sandbox_run` are person-only / outside chat bundles, and `research_grains.py` has **no Tier-A verifier for `pytest` or `tsc`** (`audited_admit_r2_no_verifier` refused with `AUDIT_EVENT_INVALID`). | Ran `tsc --noEmit` (0 errors), `compileall` (0 errors), full 3,120-test `pytest` (`30m 48s`), and isolated re-runs (`8.53s`), accurately triaging 1 real failure vs 4 transient/contention failures. |
| **Audit / Anti-Hallucination Guarantees** | None — model prose asserted success contradicting its own tool output. | **Strongest differentiator:** `audited` session (`manage → preflight → execute → audit → reduce`) blocked agent `set_requirement` (`TIER_REFUSED`), blocked unverified `R2` (`AUDIT_EVENT_INVALID`), and verified `R1` via `boundary.staged`. | Enforced via tool-output grounding and isolated re-verification, but lacks Librarian's persistent cryptographic `epoch` + event-chain ledger. |
| **Live Environment & Process Awareness** | None — edited files without checking which Core process was running. | Exposed live MCP skew immediately (`ACCEPT-02` on `bdfd834`, `D:\Librarian_V2` Host `stopped`, `geo-grapher` `list_graphs` empty). | Verified `host status` + `_code_stamp()` + `pyproject.toml` + `.pytest_cache/lastfailed`. |
| **Cost / Friction on Real Tasks** | High rework cost (required Round 4 full remediation in `round-4-summary.md`). | High setup & bundle friction: `create_project` required exact `stage` param, `set_requirement` needed `closure="authoritative"`, `project_edit(dry_run=True)` parked the session (`PERMISSION_UNANSWERED`), and 89/178 tools were absent from chat bundles. | Low friction, high throughput; completed full 7-report audit + full test suite in one coordinated pass. |

---

## 2. Findings Unique to Each Track (Why Running Both Mattered)

### Discovered **Only** (or Primarily) by Track 1 Dogfooding
1. **`read_project("")` >180s hang on real repos (F-04):** Static reading alone didn't show how catastrophic `root.rglob("*")` in `tools/sessions.py:834` is when `.venv/` + `ui/node_modules/` + `obsidian/node_modules/` exist on disk.
2. **`read_project(".git/config")` security bypass (F-03):** Live probing `read_project(".git/config")` vs `read_project(".env")` proved immediately that dot-dir blocking is missing in `tools/sessions.py:839-847` despite existing in `tools/browse.py:30`.
3. **`project_edit(dry_run=True)` session-parking trap (F-05):** Live execution showed `registry.py:603-613` invoking `broker.check()` on `dry_run=True` for `ALWAYS_ASK`, timing out, and auto-parking the entire session.
4. **Exact 89/178 (50.0%) bundle unreachability & `working=True` stripping of 10 tools (F-01, F-07):** Running `bundle_selection()` exhaustively across all 8 purposes × all phases with `working=True` exposed the exact gap that `tests/test_library_status_tools.py` (`working=False`) missed.
5. **Default `projects.sidecar()` repo-mutation hazard (F-06):** Triggered our own safety assertion on line 80 of the Track 1 script (`D:\Librarian_V2\librarian-app`), proving sidecar isolation is coupled to `geographer.json`.
6. **`macro_plan("intake-to-stage")` hyphen vs underscore failure (F-09)** and **`content_roots.plan_adopt` accepting a git repo (F-10)**.

### Discovered **Only** (or Primarily) by Track 2 Direct Code & Suite Audit
1. **Deterministic `test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent` failure (F-02):** Proved that Round 3–4's bundle expansion (`MAX_BUNDLE_TOOLS = 56`) caused a real regression in pre-call spend-cap behavior (`1 == 2`).
2. **Triage of the other 4 full-suite failures:** Separated CPU contention (`test_adoption.py`, passes in isolation) and mid-edit concurrency (`test_round5_ux_and_agent_fixes.py`, 8/8 pass in isolation) from the real G5 failure.
3. **Architectural hotspots & coupling metrics (F-13):** Quantified `app.py` (5,601 LOC, 45 fan-out), `tools/sessions.py` (2,936 LOC, 27 fan-out), `app.py.tmp` inside `src/`, 23 unused import candidates, and `91.9%` typing ratio.
4. **Nov 28 Track C/D seam verification:** Confirmed `repair.py:202` and `tools/envelope.py:99-100` resolved the commission manifest digest and double step-consumption bug.
5. **Stale `plugin/` (`2026-09-26`), `docs/access-model.md` ("12-tool cap"), and `report`-mode check inventory (F-12, F-14)**.

---

## 3. Verdict: Can Librarian Self-Host Its Own Codebase Analysis & Development Today?

- **For architectural/research synthesis over *already-ingested* repos:** **Yes (with Geo-Grapher + `project_scan` + `audited` sessions)** — Librarian's evidence provenance, `project_scan`, and `audited` reduction are far stronger guardrails against hallucination than generic IDE agents like Cline.
- **For live end-to-end software development & test-driven analysis:** **Not yet.** Until F-01..F-07 are resolved and `workbench`/`sandbox_run` + `dev.*` Tier-A verifiers are wired into a `develop` session purpose, Librarian's in-app agent loop cannot safely list a large repo (`read_project("")`), preview edits (`project_edit dry_run`), run `pytest`/`tsc` under a Tier-A verifier, or access half of its own registered tools.
- **Best current division of labor (proven here):** Use an external Tier-0 coding agent (Antigravity / Codex / Claude) for git branching, fast codebase traversal, and `pytest`/`tsc` execution, while using Librarian (`audited` sessions, `VaultCoordinator`, `IndexGateway`, `research_grains`) as the durable evidence & verification memory layer.
