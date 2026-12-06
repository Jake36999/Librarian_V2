# JRN-84 — installed Work board update and detail refresh

## Preconditions

- Before-fix build: wheel SHA-256 `94facb5d20811cdc685af1d4e063699c50ffac31f072e401fa082d98b8582442`.
- Fixed build: wheel SHA-256 `c9741894845676532f50675a37037a7123a574e0045d2d34dc8226b551511d32`; packaged UI asset SHA-256 `62d105fbb0c19bb86d92239838f515995f34cad3d8fae545df336bd8c9fc6416`.
- Python 3.11.3, Node 24.13.0, Chrome 158.0.8127.89. Installed packages imported from isolated `--target` directories; no source-checkout import.
- Separate scratch vault and user config; a synthetic ticket and synthetic evidence file. No commissioned route was configured. No real library or provider call.

## Before-fix observation

The ticket list and detail rendered. An authenticated `work_update` changed the ticket from version 3 / `blocked` to version 4 / `planning`. The observer captured the matching `work_changed` SSE event. The open detail retained the previous title and status and displayed no update notice. Returning to the work list showed the new title and `planning` state. No model call occurred.

A first attempt timed out because the harness used the unprefixed `.work-card` selector. The served UI namespaces it as `.lib-work-card`; after correcting the selector, the ticket rendered. The direct API probe without the page token returned the expected security refusal and was not counted as an app failure.

## Fixed-build journey

1. Open Staging → Work and select the synthetic draft ticket.
2. Observe the initial detail and disabled Refresh ticket control.
3. Submit `work_update` through the authenticated page token; capture `work_changed` version 2, status `planning`.
4. Verify the live status notice is visible and Refresh ticket is enabled; the old detail remains open until requested.
5. Click Refresh ticket and verify the updated objective, `planning` status, and zero calls/spend.
6. Close the scratch library using its UI control and verify the Core/listener stop.

## Result and disposition

One installed regression journey passed. No browser page errors occurred. The only failed request was the EventSource being aborted by the deliberate graceful close. Paid calls and model calls: zero. The fix is commit `59c93ec`; details are in [FND-43](FND-43.md) and [EVI-126](file:///G:/Librarian-work/2026-12-05-system-review/EVI-126-native-work-deterministic/review-increment.md).

This proves one ticket-board state-refresh journey, not overall board stability, installed application acceptance, agent completion, or native-ticket execution. REX-11 and V3 native conversational task gates remain open.
