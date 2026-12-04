# Work-ticket service and MCP assessment — 4 December 2026

## Finding

The ticket service has a shared Core-owned execution path and substantial deterministic
coverage. The remaining MCP consolidation gap was discovery: a separately launched
adapter listed its own static registry, missing tools connected dynamically inside the
Core. This pass makes discovery and execution use the same library's Core.

This is a service/MCP readiness assessment. It does not establish that the current live
model assignments reliably complete development work, and it does not merge the branch
or begin UI implementation.

## Completed implementation

- Added authenticated `GET /api/mcp/tools?tier=...`, with the same contribute ceiling
  as calls. The existing person-facing tools endpoint remains available.
- Shared transport-neutral descriptors between the Core and MCP adapter, without
  introducing an optional MCP dependency into Core descriptor generation.
- MCP list requests now fetch the Core inventory, including connected installed
  servers and library-owned services such as Geo-Grapher. Existing names, schemas,
  annotations and execution routing are preserved.
- Discovery excludes other managers' connected tools. An unavailable Core produces
  built-in-only discovery with an explicit stderr diagnostic; calls still refuse.
- Added the work discovery group and agent instructions for commissions, pinned
  approvals, polling, result retrieval and blockers.
- Added real stdio-process tests for discovery, built-in Geo-Grapher, research and
  development execution. These use deterministic providers, temporary repositories
  and a real HTTP Core; they make no paid provider calls.

The ticket interface has eleven registered operations, ten available to contribute
agents. `work_reconcile` remains curate/person-only. Fault tickets, direct research
helpers and DAG dispatch retain their distinct contracts. Standalone tools and the
desktop's other MCP connections are unchanged.

## Assessment of the earlier implementation

| Area | Evidence and limits |
| --- | --- |
| Ledger and authority | Hash-chained JSONL is authoritative; SQLite is rebuildable. Tests cover corruption, rewind, idempotency, concurrent requests and commissioned authority. |
| Context | Native assembly supports existing source-reading surfaces and Geo packets, records source gaps and hashes, and reuses unchanged context. TS/TSX text is retained with an explicit no-parser status; this is not TypeScript structural parsing. |
| Invocation and accounting | Tests cover bounded retry, empty-final recovery, model mismatch, reservations, unknown costs, fallback independence and restored durable results. |
| Development | Deterministic tests apply hash-verified patches, run protected checks, review independently, preserve candidates and enforce landing boundaries. The previous long-path recovery fix is commit `335585f`. |
| Research | Deterministic tests verify passages, locators, source coverage and repeated multi-source extraction. They do not demonstrate live-model reliability. |
| MCP | Existing registry forwarding was shared, but cross-process discovery was incomplete. The new tests exercise the boundary instead of relying solely on in-process registry equality. |

Saved pilot evidence in `G:/Librarian-work/work-ticket-pilot-20261204` remains separate:
the latest inspected research results were two successes and one rejected source
extract; restart recovery succeeded; inspected development trials had no successful
live candidate. The latest saved Clerk patch probe
`qualification-clerk-20261204T035939Z.json` passed one of three and did not assign a
new Clerk. These failures are retained, not replaced by deterministic test results.
No new qualification, role assignment, paid trial or 72-run efficiency study was run.

## Verification

Baseline: `335585f` on `codex/work-tickets-2026-12-03`, based on `25d6def`.

- Before implementation: 166 targeted service/controller/invocation/MCP tests passed.
- New boundary tests: nine passed before the additional built-in Geo-Grapher case;
  that additional case then passed independently.
- Focused existing/new MCP and commission suites: 94 passed in 109.70 seconds.
  JUnit: `G:/Librarian-work/mcp-surface-focused-20261204.xml`.
- Final boundary tests, after strengthening research to six distinct sources,
  multi-chunk retrieval, HTTP authentication/host/tier checks and approval invalidation:
  **10 passed in 66.84 seconds**. JUnit:
  `G:/Librarian-work/mcp-final-boundary-20261204.xml`. This rerun covers the final
  test assertions added while the full suite was already running; production code
  was unchanged during the full run.
- Full Core suite: **3,395 passed, 2 skipped, 5 deselected in 1,046.82 seconds**
  (17 minutes 26 seconds), on Python 3.11.3. JUnit and log:
  `G:/Librarian-work/mcp-full-20261204.{xml,log}`. The skips are the Windows symlink
  privilege test and an absent recorded Gemini trace; the five deselections use the
  existing default non-slow marker selection.
- Installed-wheel smoke: **passed**, version `2.1.0.dev0`, 189 contribute-tier
  MCP tools. Built in a separate environment using hash-locked
  `requirements-build.txt`, then installed into a fresh environment outside the
  checkout. Console entry points, packaged UI, authenticated API, real stdio MCP,
  Core routing and clean Host shutdown passed.
  Log: `G:/Librarian-work/mcp-smoke-20261204.log`.
  Wheel SHA-256: `fe1ff4776ab6248e7db0f2e65c0038813650330bbe43897efa9e3faa36ffbd9c`.
- Hosted CI is run after this report is committed and the feature branch is pushed.
  [Core CI runs for this branch](https://github.com/Jake36999/Librarian_V2/actions/workflows/ci.yml?query=branch%3Acodex%2Fwork-tickets-2026-12-03)
  provide the authoritative hosted verdict and revision, without a stale in-progress
  status frozen into this pre-push report. The final handoff links the exact run.

Full-suite command, with source imports explicitly selected and all temporary evidence
outside the checkout:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
$ticketTestFiles = @(Get-ChildItem tests -Filter 'test_*.py' -File |
    Sort-Object Name | ForEach-Object FullName)
python -m pytest $ticketTestFiles -q --basetemp G:/Librarian-work/mcp-full-20261204 `
    --junitxml G:/Librarian-work/mcp-full-20261204.xml
```

Regression inventory: 225 tools and 119 refusal rules before and after, with 194 → 195
modules and 107 → 108 API routes. The inventory comparison flags two intentional
differences: `GROUPS` is defined in the shared descriptor module and remains imported
at its previous module location; `INSTRUCTIONS` adds the ticket and discovery flow.
No existing tools, callable signatures, runtime roles or checks were removed.
The staged deletion audit found no removed test files, test functions, assertions,
new test skips or documentation lines. Existing tests were left unchanged; boundary
coverage is added in a new test module.

## UI handoff

Use [the shared work-service contract](../../docs/work-tickets.md). Keep status and
outcome distinct, retrieve artifacts through the existing result reader, and treat
events as refresh hints. Expose unqualified or unavailable routes as explicit blockers.
Service/MCP acceptance and hosted CI gate UI work; live model qualification and the
efficiency study remain separately reported work.
