# FND-43 — work-ticket detail hides current-state updates

**Status:** fixed in the isolated candidate; one installed regression journey passed. Repeated release-candidate acceptance remains open.

**Severity:** Major UI defect for the native-ticket journey; no data loss or duplicate action was observed.

## Reproduction

On installed wheel `resource_librarian-2.1.0.dev0`, SHA-256 `94facb5d20811cdc685af1d4e063699c50ffac31f072e401fa082d98b8582442`, open a scratch ticket detail. Apply a valid `work_update` through the same authenticated Core API. The ticket moves from version 1 `draft` to version 2 `planning`, and Core publishes `work_changed`. The open detail continues to show the old title and `draft`; it has no visible event notice or detail refresh action. Navigating back to the list and refreshing reveals the new title and status.

The corrected Playwright run captured the `work_changed` event directly. The stale state was therefore not a missing ledger write or a model outcome. The unauthenticated probe was separately refused for a missing page token, as expected. The first browser attempt used `.work-card`; this build namespaces DOM classes as `.lib-work-card`. That harness selector failure is preserved but is not an application failure.

## Cause and change

`main.ts` routes `work_changed` to `WorkBoard.workChanged()`. In list view, the board's live status span is mounted. `openWork()` replaces the board body but did not mount that span or provide a detail refresh control, so the event changed a detached element.

Commit `59c93ec` updates `ui/src/work.ts` and generated `src/resource_librarian/ui/app.js`. Ticket detail now mounts the accessible status notice and a disabled **Refresh ticket** button. A work event announces that the detail is stale and enables the button. Activating it reloads that ticket in place; it does not close the detail or start work.

## Retest

`npm run build` passed (`tsc --noEmit` plus UI build). A wheel built with the isolated PEP 517 environment was installed into a separate target directory; its SHA-256 is `c9741894845676532f50675a37037a7123a574e0045d2d34dc8226b551511d32`, and its `app.js` member SHA-256 is `62d105fbb0c19bb86d92239838f515995f34cad3d8fae545df336bd8c9fc6416`.

One Playwright journey on Python 3.11.3 / Chrome 158 used a new scratch library and fake, non-actionable source. It observed the version-2 event, visible “Work updated” notice, enabled Refresh ticket, then the current title and `planning` status after refresh. There were no page errors, no model/provider calls, no spend and no live-library writes. The scratch UI closed through its control; the owned process and listener were absent afterward. One EventSource request was aborted during graceful close.

The fix addresses silent stale detail. The user still chooses when to refresh so the open plan and focus are preserved. This one repetition does not satisfy the five-run V3 stability gate. In-app agent completion and substantive native ticket execution remain untested.

Evidence: [JRN-84](JRN-84.md), [EVI-126 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-126-native-work-deterministic/review-increment.md), before/after screenshots and Playwright JSON.
