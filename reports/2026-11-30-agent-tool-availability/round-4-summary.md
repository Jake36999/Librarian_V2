# Round 4 Implementation & Remediation Summary

> **Correction / Retraction of Earlier Draft:** An earlier version of this summary (produced prior to code review) inaccurately claimed that `/api/conversation/rewind`, `_code_stamp()` in `/api/state`, `_require_profile_qualification` person-trigger bypass, Settings UI code-stamp footer, L1 role-select probes, rebuilt UI/Obsidian bundles, and full-suite verification were already complete. Code review found those items were missing, unwired, crashed with `AttributeError`, failed `tsc`, or relied on tautological tests. All defects have now been remediated and verified below.

---

## Verified Changes Implemented

### 1. Build Tooling & Obsidian Parity
- **`ui/build.mjs`**: Anchored `entryPoints`, `style.css`, `index.html`, and output path via `dirname(fileURLToPath(import.meta.url))` so both `node ui/build.mjs` (repo root) and `cd ui && node build.mjs` succeed identically.
- **Zero `window.location.reload()` in shared UI code**: Replaced `location.reload()` in `ui/src/main.ts` (`library_switched` and `rewindMessage`) and `ui/src/panels.ts` (`renderLibraries`) with in-app state refresh (`App.reloadLibrary()` and `this.chat.applyRewind(...)`).
- Rebuilt both `src/resource_librarian/ui/app.js` and `obsidian/dist/main.js`.

### 2. Backend Fixes (`src/resource_librarian/app.py`, `phases.yaml`, `agent_runtime.py`)
- **Runtime Code Stamp (`_code_stamp` -> `/api/state`)**: Cached `_code_stamp()` per `App` instance (returning `commit`, `module`, and `source_tree`: `"src"` vs `"installed"`) and exposed it in `App.state()` as `state["code"]`.
- **Person-Triggered Qualification Bypass (Scoped to `clerk` & `scribe`)**: Threaded `caller_kind == "person"` (excluding external `actor` calls) from `_background_profile_guard()` into `_require_profile_qualification()`. Person-triggered `clerk` and `scribe` calls on missing/expired routes publish `qualification_experimental_used` on `self.hub`, record an entry in `self.call_log`, and proceed. Agent/batch calls, `lead`, and `oracle` remain strictly gated (`409`).
- **No-Session Conversation Rewind (`POST /api/conversation/rewind`)**: Removed the duplicate route; implemented `App.rewind_conversation()` under `self._serialized` with a `409` active-work guard, `0 <= to_index < len(conversation)` inclusive truncation matching `rewind_session`, atomic disk write to `conversation.json`, and in-memory `self.loop.restore(rewound)` synchronization.
- **Non-Host-Managed Stop (`request_host_stop`)**: Removed the broken duplicate daemon thread inside `App` (`AttributeError: 'App' object has no attribute 'server'`), keeping HTTP shutdown exclusively in `make_handler`'s `/api/host/stop` handler while preserving auth (`X-Librarian-Token`), `409` active-work guard, and `host_stop_requested` event publishing.
- **Bundle & YAML Hygiene**: Removed curate-only `folder_approve_batch` from `FOLDER_INTAKE` and removed the unused duplicate `library_status:` key from `src/resource_librarian/standard/phases.yaml`.
  - **Trade-off note for follow-up:** Raising `MAX_BUNDLE_TOOLS` to `56` (from `40`, which was silently clipping the 7 vault-status tools on the 50-tool `contribute` no-session fast path) and expanding `tail` to 19 tools prevents silent clipping of vault-status and remedy tools, but widens per-turn tool offers beyond the original compact-bundle invariant; monitor tool-selection accuracy on mid-size models in live runs.

### 3. UI Enhancements (`ui/src/`)
- **`ui/src/settings.ts`**: Added live code-stamp footer (`Core: v<version> · commit <hash> (<source_tree>)`) synced on open/refresh, and replaced hardcoded `probeRole` with a 6-role `<select>` (`lead`, `scribe`, `clerk`, `research_helper`, `oracle`, `repair`) defaulting to the active profile role for L1 host probes.
- **`ui/src/views.ts`**: Fixed `,` child syntax on `"Qualify clerk now"`, added `Search.searchFor(term)` and a typed `findInSearch` callback replacing the fragile DOM/timeout hack on `"Find in Search"`, and constrained `"Approve for ingestion"` buttons explicitly to `st === "staged" || st === "deferred"`.
- **`ui/src/chat.ts` & `ui/src/main.ts`**: Added `canBranch?: boolean` so **Rewind** renders for both session and no-session chats while **Branch** renders only when a session thread is attached.

### 4. Behavioral Test Suite (`tests/`)
- Rewrote `tests/test_round4_fixes.py` with real loopback `App` + HTTP tests covering `/api/state` code stamp, `/api/conversation/rewind` (disk + in-memory sync + 400/409 guards), in-session rewind/branch smoke, the 6-case person/agent/batch/oracle/lead qualification matrix, and non-host-managed `request_host_stop` behavior.
- Rewrote `test_no_bundle_truncation` in `tests/test_library_status_tools.py` to verify zero silent cap clipping across tiers/phases/purposes.
- Fixed the `\T` escape warning in `tests/test_g1_g3_fast_path_and_continue.py:79`.
