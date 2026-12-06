# JRN-75 — Installed UI/MCP permission denial during source intake

**Family:** Ingestion and review / permissions
**Status:** PASS for the bounded deny path; accepted-ingestion path remains untested.
**Build:** package `2.1.0.dev0`; installed wheel SHA-256 `f1d3635f32d9044fc7750f1a6db4c755f6274e54c2cdf2fe428218dc9435b5f7`; Python 3.11.3; protocol 2. EVI-100 associates this wheel with source candidate `37c9681`; the running package reports `source_tree=installed`, `commit=no-git`.
**Fixture:** fresh EVI-117 scratch vault; one synthetic Markdown file at `Inbox/Ultravioletflux protocol.md`, containing marker `ULTRAVIOLETFLUX_SENTINEL_117`. Its SHA-256 is `e447c4321f8494d527e90706bed8451349d0bc83e215050c6b6f3fcc0317a532`.

## Preconditions

- The exact installed wheel was launched under isolated configuration on loopback port 54293. The scratch vault was separate from the live Resource Library.
- MCP used the `contribute` tier required by `ingest`. The app's permission mode was Ask.
- The first call was intentionally left unanswered to observe timeout. The second call was answered in the UI. No model action was approved; no paid call was made.

## Journey and expected behavior

1. Call `ingest` through stdio MCP for the scratch Markdown source.
2. Confirm the UI displays the exact requested action and source reference while the broker is waiting.
3. Deny the request in the UI.
4. Confirm MCP returns `PERMISSION_DENIED`, the pending request clears, no source appears in Staging, and the sentinel is not searchable as accepted library content.
5. Stop the scratch Core and verify its process, listener, connection record, active calls and lease are gone.

Expected: the pending authority request is visible to the person; denial prevents the tool body from running; UI, broker and MCP agree on the terminal result; there are no staging or acceptance side effects.

## Observed evidence

- The first request emitted `permission_request` then `permission_decided: nobody answered`; the call ledger records `PERMISSION_UNANSWERED` after 150,000 ms. No staging item was created.
- During the corrected run the installed UI displayed **“Permission needed · ingest wants to write”** and `ref: Inbox/Ultravioletflux protocol.md`, with Allow once and Deny controls. The Deny control was clicked. The event stream recorded request sequence 3 and denial sequence 4 (`denied by a person`). MCP returned `PERMISSION_DENIED`; the call ledger records 51,140 ms. The prompt was shown in **Chat**. This run does not establish that the same broker request should also be mirrored in Checkpoints; `checkpoints-ui.png` was captured after the earlier request expired.
- After denial, the installed Staging page showed Sources 0, Captured-to-review 0 waiting, and “Nothing here.” The UI search for the sentinel reported “uncovered” and “Nothing held matches.” The default scratch index retained its initial 13 notes/documents; no item for the synthetic source was added. Browser page errors: zero.
- The scratch Core stopped without force: admission closed, no work/calls/mutations remained, writer drained, index closed and lease released. PID 18344, port 54293 and the Core connection record were absent on recheck.

Screenshots: `permission-request-active-ui.png`, `staging-after-deny.png`, `search-after-deny.png`. The earlier `permission-pending-ui.png` was captured after the 150-second timeout; it is retained but is not evidence that an active request was visible. The external EVI-117 report and manifest record hashes and the harness attempts.

## Disposition and limits

The UI permission request, denial, MCP refusal and safe empty Staging/Search state passed for one scratch run. The unanswered path also expired safely. The MCP and UI comparison is limited to this denial outcome.

This does **not** demonstrate successful source conversion, metadata drafting, staging acceptance, accepted-note retrieval, actual Geo publication, model-token/billing accounting, representative performance, or repeated V3 reliability. PDF conversion was excluded because its configured default may invoke a paid route. REX-15 remains PARTIAL; the V3 native conversational and agent-task gates remain open.

## Preserved harness corrections

The first Python harness used the nonexistent attribute `CallToolResult.isError`; the valid field is `is_error`, so the error obscured the first completed MCP response in that harness's stdout. Follow-up attempts also preserved `CORE_REQUIRED` (isolated config not propagated to the child) and `TIER_REFUSED` (`ingest` requires `contribute`; the MCP subcommand option belongs after `mcp`). The corrected child received `LIBRARIAN_CONFIG_DIR` and ran `mcp --tier contribute`. A post-denial Staging probe first used role `button`; the UI tabs expose role `tab`. The corrected selector and screenshots are retained. These are harness errors, not application failures.

External raw evidence: [EVI-117 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-117-source-ui-mcp/review-increment.md), [manifest](file:///G:/Librarian-work/2026-12-05-system-review/EVI-117-source-ui-mcp/manifest.json).
