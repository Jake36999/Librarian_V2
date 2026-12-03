# MCP toolset and role check (2026-12-03)

Probe budget set by the Owner: **$10** (was $5). Nothing has been spent on probes yet.

## MCP servers

| Server | State in this session | Evidence |
|---|---|---|
| `librarian` (bound to `F:\uv-data\Geo_Grapher`, tier contribute) | Connected; every call refused until a Core runs for that vault. With a Core (started with `--takeover` over a stale lease): 153 tools, `doctor` ok, `vault_status`, `list_workflows` (21), `web_search` (Tavily) work | calls made |
| `geo-grapher` (traversal: `search_entities`, `compile_task_packet`, ...) | Connected, working: 4 graphs, `librarian-v2` 33,100 entities; a search returned cited entities | calls made |
| `code-intelligence` (8 tools), `resource-library` (14), `jarvis` (34) | "Connection closed" in the app, but each starts and lists its tools when launched by hand (stdio handshake) | handshake script. Cause in the app not found; the three use a bare `python` command, the connected ones use full paths (unverified guess) |
| `video-pipeline` | Configured path `D:\Librarian_V2\tmp\worktrees\feat-video-plugin\plugin-video\bin\video_mcp.py` does not exist (the worktree has `plugin/`, not `plugin-video/`) | `ls` |

`jarvis` is the Mark XLVIII harness: the Owner's rule is never to depend on it.

## Delegation, research, traversal (the `librarian` set)

- `delegate` (helper agents that read the library and the web): **works on Parallax** (one helper, 3 steps, `search` + `web_search`, cited answer). **Refused on `Geo_Grapher`**: its research_helper route (inherited Scribe, Llama-3.3-70B) is not qualified ("requires screened qualification ... this route is experimental (missing)").
- `dispatch_plan` (task DAG with Geo-Grapher packets; tiers 3 Clerk, 2 synthesis, 1 lead): **blocked twice.**
  1. On `Geo_Grapher`: `PLAN_SERVER_UNAVAILABLE`. That library has no `.librarian/geographer.json`, so its own Geo-Grapher service is "not set up". Parallax, Resource-Library and Nonlinear Field Lab have it (pinned wheel 0.2.0).
  2. On Parallax, after starting its Geo-Grapher service: the plan validated, then the Core asked a person to allow `mcp__geo-grapher__list_graphs` and waited 150 s ("PERMISSION_UNANSWERED"). A person's answer is needed once per session, or a standing allow.
- Not exercised: `research_round`, `scout_*`, `sweep`, `run_pipeline` (they need a session or spend).

## Roles (Parallax; `scripts` in the scratchpad `audit_roles*.py`, read-only)

| Role | Route | Profile | Finding |
|---|---|---|---|
| Lead (tier 1) | DeepSeek-V4.1-Flash, explicit | session + research, ceiling contribute, output 16384 | Record matched. `[reasoning] lead = none` is a no-op for this model |
| Scribe (tier 2) | gemma-4-26B-A4B-it, `legacy_tier` rev 1 | draft bundle, contribute, output 4096 | No gemma-4 record: wildcard, `structured_output` unknown. The Scribe does not send `response_format` at all |
| Clerk (tier 3) | same gemma-4 model, explicit | clerk bundle, consult, concurrency 4, output 4096 | Same wildcard record. Its bundle names `clerk_next` / `clerk_submit`, which are sessionless and never offered in the loop (they are for an external clerk agent over MCP): a documentation mismatch only |
| research_helper | inherits Scribe | read bundle, consult | Qualified on Parallax; unqualified on Geo_Grapher |
| Oracle | **no slot in routes.json** | read bundle, consult | Unassigned, so independence reads `unassigned` |
| Doctor (`repair` slot) | **no slot in routes.json** | read bundle, consult | Unassigned |

The plan says GLM-5.3 is the current revisable Doctor and Oracle assignment, but no vault carries that assignment (the plan itself says it recorded the decision "without remapping runtime configuration"). GLM-5.3 has no expectation record and leaks its working into the answer at `reasoning_effort: none` (FA-08).

Tool surfaces per profile (`bundle_selection`) offer registered tools only; phase-gated tools (`close_session`, `create_project`) drop out of the phase-less "session" bundle by design. `tests/test_phase_bundles.py` is part of the full suite, which was restarted and has not finished.
