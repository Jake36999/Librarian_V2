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
| Digital Studio healthy/absent/unavailable/incompatible/interrupted | Branch ownership and compatibility assessment in EVI-103; no full installed runtime matrix | Untested. Identify a release artifact/protocol, then run the complete scratch UI matrix. |

## Separate task gate

These plugin journeys are part of stable UI acceptance and REX-18. They do not prove that the in-app Librarian Lead can complete ordinary conversation, research, development or ingestion. Native short- and sustained long-horizon conversational work remains explicitly outstanding under the task-family gate.
