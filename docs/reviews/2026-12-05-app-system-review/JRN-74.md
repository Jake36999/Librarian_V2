# JRN-74 — plugin compatibility as part of stable UI acceptance

**Status:** PARTIAL. This matrix is a release gate for stable UI. Its partial passes contribute evidence for the named plugin states; they do not certify the complete UI or agent workflows.

## Shared acceptance rules

For each optional plugin and each supported state, the installed Librarian UI must:

- display the authoritative state (healthy, absent/disabled, unavailable, incompatible or interrupted) within the proposed five-second startup/failure screen;
- show a usable next action for states that can recover;
- keep native Librarian features, including Search, usable when an optional plugin is absent or unhealthy;
- retain visible errors and correct state across reload/reconnect; and
- identify the exact Librarian build, plugin artifact/version and protocol contract used.

Healthy-path evidence must show the plugin UI and Core-mediated operation returning a useful result under the declared permission boundary. Failure-path evidence must include startup, failure, visible status and recovery or safe degraded behavior. Run the supported final-candidate scenarios at the campaign's repeated-acceptance threshold. A plugin check contributes to the stable UI gate only for the states and artifacts it actually exercised.

## Evidence disposition

| Plugin and state | Current evidence | Result and remaining work |
| --- | --- | --- |
| Geo Grapher absent | JRN-65 / EVI-92 installed UI; EVI-94 deterministic disabled-service checks | Bounded pass. Repeat on the immutable final candidate. |
| Geo Grapher unavailable | EVI-97, five installed UI runs | State/recovery display passed for the tested candidate; repeat after final integration. |
| Geo Grapher incompatible | EVI-94 pinned-version rejection; EVI-97, five installed UI runs | Bounded pass. Official supported artifact/version contract remains unapproved. |
| Geo Grapher interrupted | EVI-94 process-exit/restart tests; EVI-97, five installed UI runs; EVI-99 permission/reconnect lifecycle | Bounded degraded/recovery evidence. EVI-99 has two successful recovery cycles plus one pending request denied for cleanup, not five successful cycles. Repeat the healthy/reconnect path on the final candidate. |
| Geo Grapher healthy | JRN-68 / EVI-98 one healthy UI/MCP pass | Bounded demonstration only; Geo wheel is an untagged local candidate. Repeat against the selected release artifact. |
| Digital Studio healthy/absent/unavailable/incompatible/interrupted | EVI-103 branch ownership; EVI-112 ran 20 Studio Track tests on the selected Librarian source (three media-dependent cases deselected). The Studio video MCP test module failed during collection because the candidate lacks resource_librarian.media_client. | No Studio UI matrix or runtime test body ran. The selected candidate does not claim Studio support, so this is a release-boundary blocker rather than a regression in its current supported UI. Identify a release artifact/protocol and resolve the AM-01/02/03 scope decisions before cross-app acceptance. |

### Studio boundary diagnostic — EVI-112

The Studio-owned Track code passed 20 selected tests using scratch libraries and the selected Librarian source; the three deselected tests depend on modules absent from that candidate. Running the Studio video MCP test module against the same source failed at collection with ImportError for resource_librarian.media_client from mcp_server.py. No test body or media request ran. The selected candidate also lacks review_router.py and media_router.py. This proves that the current candidate cannot host the Studio video MCP surface; it does not establish a defect in the candidate's declared native feature set. Studio release and UI compatibility remain blocked on the exact AM-01/02/03 integration and version-contract decisions documented in the external integration decisions. The separate native in-app conversational task gate remains open.

## Separate task gate

These plugin journeys are part of stable UI acceptance and REX-18. They do not prove that the in-app Librarian Lead can complete ordinary conversation, research, development or ingestion. Native short- and sustained long-horizon conversational work remains explicitly outstanding under the task-family gate.
