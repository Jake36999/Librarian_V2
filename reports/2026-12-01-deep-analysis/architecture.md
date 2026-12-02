# System Architecture Analysis (`architecture.md`)

**Branch:** `analysis/2026-12-01-deep-analysis`
**Scope:** Entry points, Core lifecycle, domain pipeline, external boundaries, concurrency/durability, and trust-boundary inventory across `src/resource_librarian/` (`182` files, `66,405` LOC) and client surfaces (`ui/`, `obsidian/`, `plugin/`).

---

## 1. Architectural Overview & System Diagram

Librarian enforces a **Single-Mutable-Core-per-Vault** architecture (`docs/product-contract.md:14-18`). All client surfaces — the built-in browser SPA (`ui/src/`), the Obsidian desktop plugin (`obsidian/src/`), the Cowork/Claude MCP server (`mcp_server.py`), and CLI commands (`cli.py`) — are thin clients or HTTP/stdio proxies. None of them directly opens the vault's SQLite index or writes durable vault state when a Core is running.

```mermaid
flowchart TB
    subgraph Surfaces["Client Surfaces (No Direct SQLite / No Concurrent Writes)"]
        UI["Browser SPA (ui/src -> ui/app.js)"]
        OBS["Obsidian Plugin (obsidian/src -> dist/main.js)<br/>+ dirty-note heartbeat"]
        MCP["MCP Server (mcp_server.py)<br/>stdio proxy, capped at contribute"]
        CLI["CLI (cli.py)<br/>proxies to active Core or offline"]
    end

    subgraph HostLayer["Host & Process Coordination"]
        HOST["HostManager (host.py / hosts.py)<br/>host status/start/stop/restart"]
        CONN["Owner-only connection record<br/>(connection.py + process_identity.py)"]
        LEASE["VaultCoordinator (coordination.py)<br/>OS file lock + vault.lease.json"]
    end

    subgraph Core["Librarian Core (app.py, HTTP + SSE Hub)"]
        HTTP["make_handler (app.py:4778)<br/>/api/meta, /api/state, /api/mcp/call, /api/chat/*"]
        REG["REGISTRY.call (registry.py:398)<br/>Tier, Profile, Bundle, Plan/Ask/Auto Broker,<br/>WriteIntent CAS, Commission, Publication Guard"]
        WRITER["VaultWriter (coordination.py)<br/>Serialized mutation queue + op log"]
        IDXSVC["IndexService / IndexGateway<br/>(index.py:859, tools/library.py:32)<br/>Single worker thread owning SQLite WAL"]
        DLEASE["DocumentLeases (coordination.py)<br/>Short note-scoped Obsidian edit locks"]
        CHK["CheckpointStore & AuditEvents<br/>(checkpoints.py, audit_events.py)"]
    end

    subgraph Storage["Vault on Disk (Markdown + .librarian/ + .evidence/)"]
        MD["Markdown Notes (Sources, Concepts, Projects, Notes, About)"]
        STATE[".librarian/ (sessions/, staging/, queue/, runs/,<br/>agents/routes.json, index.sqlite, conversions/)"]
        EVID[".evidence/ (Content-addressed evidence records)"]
    end

    subgraph External["External & Execution Boundaries"]
        LLM["LLM Providers (providers.py + model_invocation.py)<br/>OpenAICompatible, Anthropic, KeyStore (keyring)"]
        EXTMCP["External MCP Clients (mcp_client.py)<br/>Geo-Grapher, Semantic Scholar, Playwright"]
        WB["Workbench & Sandbox (workbench.py, containers.py)<br/>Docker --network none --cap-drop ALL / Host fallback"]
        PROJ["Attached Project Roots (projects.py, content_roots.py)<br/>read_project, project_scan, project_edit"]
    end

    UI -->|HTTP + X-Librarian-Token + SSE| HTTP
    OBS -->|Spawns/attaches Core + HTTP + heartbeat| HTTP
    MCP -->|call_core loopback HTTP /api/mcp/call| HTTP
    CLI -->|_call_active_core /api/tool/*| HTTP
    HOST --> CONN
    HOST --> Core
    Core --> LEASE

    HTTP --> REG
    REG -->|Writes| WRITER
    REG -->|Short SQL callbacks| IDXSVC
    WRITER --> DLEASE
    WRITER --> CHK
    WRITER --> MD
    WRITER --> STATE
    WRITER --> EVID
    IDXSVC --> STATE

    REG --> LLM
    REG --> EXTMCP
    REG --> WB
    REG --> PROJ
```

---

## 2. Entry Points & Core Lifecycle

| Entry Point | Source | Startup / Discovery | Runtime Authority & Shutdown |
|---|---|---|---|
| **Desktop / Web Core** | `app.py` (`App` at `:402`, `make_handler` at `:4778`) | `VaultCoordinator` acquires OS file lock (`msvcrt` / `fcntl`) + writes `vault.lease.json`. Publishes private loopback connection record (`connection.publish`) with random `X-Librarian-Token`. | Serves bundled static SPA (`src/resource_librarian/ui/`), SSE event hub (`self.hub`), `/api/meta` handshake, `/api/state` (including `_code_stamp()` at `:4723`), `/api/mcp/call` (`:5217`). Closing browser tab keeps Core running; shutdown via `/api/host/stop` (`request_host_stop` at `:882`) refuses `409` if `busy` unless `force=True`. |
| **Host Supervisor** | `host.py` (`HostManager` at `:102`), `hosts.py` (1,624 LOC) | `python -m resource_librarian host start\|status\|stop\|restart\|doctor`. Checks `process_identity` (PID + start time) to reuse running Core (`host.py:172` semantics). | Supports `LIBRARIAN_VAULT_TAKEOVER=1` for dead-PID stale leases (`stale_vault_lease`). |
| **MCP Server** | `mcp_server.py` (`LibrarianServer` at `:159`, `serve` at `:232`) | Resolves vault via `--vault` → `LIBRARIAN_VAULT` → cwd `Vault.find()`. Holds **zero** vault/SQLite state. | Caps tier at `MCP_TIER_CEILING = "contribute"` (`mcp_server.py:67`). Tracks one session ID per transport connection (`_state`, `:182-193`) and proxies every tool call to `/api/mcp/call` (`call_core`, `:114-156`) with `CALL_TIMEOUT = 660.0` (longer than Broker's 600s Ask timeout). |
| **CLI** | `cli.py` (`_call_active_core` at `:38`, `main` at `:187`) | Checks `connection.load(vault.root)` and `process_identity.is_alive()`. | If Core is live, proxies via `POST /api/tool/<name>` (`cli.py:63`); if Core record exists but is unreachable, **refuses** rather than racing (`cli.py:44-47, 78-79`). Offline fallback runs only when no live Core exists. |
| **Obsidian Plugin** | `obsidian/src/main.ts` (`LibrarianPlugin` at `:21`), `obsidian/src/core.ts` | Spawns or attaches to Core via `core.ts`, checks `/api/meta` protocol compatibility before mounting shared `ui/src/main.ts` (`mount()`), and exposes `dispose()` on view close (`product-contract.md:59-61`). | Sends dirty-markdown heartbeats (`on("modify")` in `main.ts:52-57`) to Core `DocumentLeases`. Unloading Obsidian intentionally leaves the Core running (`main.ts:75-80`). |
| **Claude Cowork Plugin** | `plugin/.mcp.json`, `plugin/README.md` | Launches `resource-librarian mcp --tier contribute` via stdio. | Enforces `contribute` ceiling; relies on Core clerk or `plugin/agents/clerk.md` fallback (`clerk_next`/`clerk_submit`). |

**Observed live mismatch (Track 1):** At analysis time, the configured Antigravity `librarian` MCP points at `C:\Users\jakem\Librarian ACCEPT-02 Vault` (older Core `bdfd834`), while `D:\Librarian_V2` Host is `stopped`. Because `mcp_server.py` proxies strictly to the vault's running Core, tool surfaces and capabilities reflect whatever Core build is running for that vault — which motivated Round 4's `/api/state` `_code_stamp()` addition (`app.py:4723`).

---

## 3. Domain Model & End-to-End Pipelines

### 3.1 Vault Layout & Content Model
- **`vault.py`**: Manages root folders (`Sources/`, `Concepts/`, `Projects/`, `Notes/`, `About/`, `Archive/`, `Inbox/`) and `.librarian/` operational state (`sessions/`, `staging/`, `queue/`, `runs/`, `agents/routes.json`, `derived/`, `conversions/`, `checkpoints.json`, `projects.json`).
- **`schema.py` & `notes.py`**: Enforces the vault's Content Model (`6` shapes, `7` source kinds observed in `doctor`) with frontmatter + ordered sections (`Bottom Line`, `What It Solves`/`What It's For`, `Evidence`, etc.).

### 3.2 Research & Ingestion Pipeline (`intake` → `staging` → `batch` → `promote` → `index` → `search` → `offering`)
1. **Discovery & Folder Intake (`folder_review.py`, `deploy_survey.py`, `tools/folders.py`)**: Surveys external folders without modifying source trees; drafts folder cards via Clerk (`folder_draft`), records person/agent policy decisions (`own-current`, `own-legacy`, `own-docs`, `research-docs`, `third-party`, `data`, `logs/transcripts`, `exclude`), and queues files into `.librarian/queue/`.
2. **Capture & Evidence (`intake.py`, `evidence.py`)**: Fetches GitHub repos, arXiv/DOI papers, URLs, or `Inbox/` files; stores immutable content-addressed bytes under `.evidence/` with hash integrity checks (`EvidenceStore.intact`). *Live probe note:* `doctor` on `ACCEPT-02` reported `190` evidence records edited after storage, whereas a fresh `init` vault reports clean integrity.
3. **Staging Airlock (`staging.py`, `tools/staging.py`)**: Staged JSON items move through `queued → staged → approved → processing → enriched | partial → accepted | rejected | deferred | failed` (`staging.py:81-88`). Rejections move to quarantine rather than being deleted.
4. **Batch Processing (`batch.py` — 1,220 LOC, `standard/stages.yaml`)**: Person-started (`process_approved` at `curate` tier) 9-stage pipeline with Clerk/Scribe tasks (`deep_read`, PDF cleanup/OCR to `.librarian/conversions/<evidence-id>.md`, `dik` Data/Information/Knowledge extraction, metadata proposals, sensitivity check, Geo-Grapher publication).
5. **Promotion (`promote.py` — 757 LOC)**: 6-step deterministic promotion (`promote.py:5-17`): (1) write Source note, (2) upsert into SQLite FTS + optional vectors, (3) link existing Concepts, (4) rewrite Topic & Master Index notes, (5) run **Findability Check** (`title`, `Bottom Line`, and a concept must rank in top `findability_top_k`, else flags `needs_attention`), (6) append session write log.
6. **Search & Offering (`search.py`, `tools/sessions.py`, `verification_receipts.py`)**: Hybrid lexical + optional `model2vec`/`numpy` vector search; offerings require cited verbatim quotes (`EVIDENCE_QUOTE_VERIFIED`) and independent Oracle verification receipts (`docs/access-model.md:67`).

---

## 4. External Boundaries & Isolation

| Boundary | Module(s) | Controls & Observed Behavior | Gaps / Findings |
|---|---|---|---|
| **LLM Providers & Secrets** | `providers.py` (914 LOC), `model_invocation.py` (1,470 LOC), `keys.py` (552 LOC), `credentials.py` (34 LOC) | Secrets stored in OS keyring (`keyring>=25,<27`) or env vars, never inside vault. `providers.py` implements cancellable HTTP (`_CancellableHTTPConnection` at `:504`) and `DispatchGate` (`:617`). `model_invocation.py` isolates immutable, non-secret `InvocationPlan`s from transport and verifies exact `model_identity_verdict` (`:85-105`). `credentials.py` refuses `.env`, `*.key`, `*.pem`, `*.secret`, `credentials.json`. | **Clean credential boundary**, though `read_project` path filtering relies solely on `refuse_credentials` rather than also blocking `.git/` (see F-03). |
| **External MCP Clients** | `mcp_client.py` (648 LOC), `geo_service.py` | Launches stdio MCP servers (`geo-grapher`, `semantic-scholar`, `playwright`) from pinned package/command definitions (`unpinned` check at `:109`); redacts CLI args (`:131`); computes definition `digest` (`:149`); caps external result size (`external_result_limit`, `:55`). | `ACCEPT-02` and `D:\Librarian_V2` live runtimes frequently suffer version/venv skew with `geo-grapher` (`reports/2026-11-29-release-and-handoff/README.md:102`). |
| **Workbench & Code Execution** | `workbench.py` (735 LOC), `tools/workbench.py` (131 LOC), `containers.py` (746 LOC), `tools/sandbox.py` | Person-only (`_require_person` + `checkpoints` at `tools/workbench.py:12-45`). Docker engagements enforce `CONTAINED = ["--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges"]` (`workbench.py:75`), require pinned `image@sha256:...` (`:210-213`), use read-only root + `docker cp` staging volumes, and enforce Windows Job Objects (`_WindowsJob` at `:314`). | `sandbox_run` / `engagement_plan` / `engagement_propose` are **not offered in any chat bundle** (F-07), and agent-driven iterative dev runs (`DEV-01..DEV-14`) remain unimplemented (`docs/development-agent-harness.md:11-13`). |
| **Attached Project Roots & Content Roots** | `projects.py` (331 LOC), `content_roots.py` (365 LOC), `tools/sessions.py:826-1020`, `tools/browse.py` | Projects are off by default (`projects.allowed`). `project_edit` enforces snippet uniqueness, backup creation, and `WriteIntent` checks. `content_roots` enforces compare-and-apply via `survey_fingerprint`. | **F-03:** `read_project(".git/config")` succeeds (`sessions.py:839-847`). **F-04:** `read_project("")` hangs on `root.rglob("*")` (`sessions.py:834`). **F-06:** `projects.sidecar()` writes inside repo unless `geographer.json` enables Geo (`projects.py:60-64`). **F-10:** `content_roots.plan_adopt` allows adopting a git repo (`plan_adopt_repo` returned `ok=True` on `D:\Librarian_V2`). |

---

## 5. Concurrency, SQLite Ownership & Durability

- **Vault Lease (`VaultCoordinator` in `coordination.py`)**: Holds OS-level file lock (`msvcrt`/`fcntl`) plus `vault.lease.json` (`LEASE_SECONDS = 10.0`). Dead PIDs trigger `StaleLeaseError` rather than silent overwrite.
- **Single-Writer Queue (`VaultWriter` in `coordination.py`)**: Serializes Librarian-initiated mutations, logs operation records, and verifies `WriteIntent` preconditions (`revisions.py`) before committing.
- **SQLite Ownership (`IndexService` at `index.py:859` & `IndexGateway` at `tools/library.py:32-93`)**:
  - `IndexService` dedicates one worker thread to the vault's WAL-mode SQLite connection (`index.py:859-987`).
  - `IndexGateway._plain_index_value` (`tools/library.py:70-93`) strictly copies `sqlite3.Row` into plain dicts and raises `TypeError` if a callback attempts to leak `Engine`, `Index`, `Connection`, or `Cursor`.
  - `index_service_for(ctx)` (`tools/library.py:96-111`) refuses (`CORE_REQUIRED`) any serving caller (`caller == "core"`, `caller_kind == "mcp"`, or `vault_writer` present) that tries to open `Index` directly or set `index_access="offline"`.
- **Windows File IO & Human Co-Editing (`file_access.py`, `DocumentLeases`)**:
  - `file_access.py:70-89` retries `os.replace` on Windows (`REPLACE_WAITS` totaling ~1.05s) to ride out transient Defender/indexer `PermissionError` holds, and `read_bytes_snapshot` uses per-path `RLock` + `file_identity` (`st_birthtime_ns` on Windows 3.12+, `file_access.py:39-55`).
  - Obsidian's dirty-note heartbeat populates `DocumentLeases`; a Core write targeting an actively edited note raises `DOCUMENT_ACTIVE` (`coordination.py:58-81`), which `Registry.call` turns into a `write_conflict` checkpoint (`registry.py:673-680`) without locking unrelated notes.
- **Session & Audit Durability (`audit_events.py`, `checkpoints.py`)**:
  - Session logs use append-only JSONL with hash chains (checked by `doctor` → `session records`).
  - `audit_events.py` enforces monotonic `epoch` invalidation: any requirement edit, contract revision, or external file edit (`watcher` or startup `core_check` fingerprint drift) bumps `epoch`, automatically marking prior epoch closures `stale` (`audit_events.py:92-97`).
  - `CheckpointStore` (`checkpoints.py:73-90`) uses per-file locking (`lock_for`) around read-modify-write and distinguishes reusable historical dispositions (`ensure_historical`) from single-use operation approvals (`ensure`).

---

## 6. Trust-Boundary Inventory

| Caller / Actor | Entry Path | Max Registry Tier | Key Structural Ceilings |
|---|---|---|---|
| **Human Owner** | Browser SPA (`ui/src/`), Obsidian Plugin, explicit CLI | `curate` | `caller_kind="person"`, no `actor.kind=="agent"`. Sole authority for `set_requirement`, `accept_artifact`, `grant_commission`, `engagement_start`, `process_approved`, `answer`, `extend_budget`, `vault` promotion (`person` mode), and sensitivity decisions. |
| **In-App Lead Model** | `Loop` (`loop.py`) | `contribute` (or narrowed by `AgentProfile`) | `enforce_active_bundle=True` restricts calls to `bundle_selection()` + `MACROS` expansion. Subject to Broker (`plan`/`ask`/`auto`), phase gates, phase budgets, and `ALWAYS_ASK`. |
| **Tier-0 External Agent (MCP / Cowork)** | `mcp_server.py` → `/api/mcp/call` | `contribute` (`MCP_TIER_CEILING`) | Cannot pass `caller_kind="person"`, cannot exceed `contribute` unless presenting a valid Core-issued `commission_id` scoped to exact `process`, `inputs_digest`, `folder_root`, `step_budget`, and `spend_ceiling_usd`. |
| **Research Helper (`delegate`)** | `tools/delegate.py` | `consult` | Hard-capped by `Loop.only = HELPER_TOOLS` (12 read-only tools), no MCP tools, no sessions, no writes (`tools/delegate.py:17-20, 109-118`). |
| **Clerk / Scribe Background Worker** | `clerk.py` | None (no registry tools) | Closed-shape JSON extraction/screening on unframed text (`DATA_IS_UNFRAMED`); `clerk_next`/`clerk_submit` fallback for external clerk agents. |
| **Declared YAML Workflow / Pipeline** | `workflows.py`, `tools/workflows.py` | Caller's tier (capped) | Closed action registry (`CLOSED_ACTION_REGISTRY`, `NO_ARBITRARY_SHELL`); pinned definition closure (`MF-017`); step-level `dispatch`/`done` journal (`MF-018`); every step still enters `REGISTRY.call`. |
