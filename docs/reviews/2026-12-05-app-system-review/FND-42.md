# FND-42 — folder review rendered the complete card set at once

**Status:** first-page pagination committed; one installed retest passed; latency stability remains open.

## Reproduction

The prior UI rendered all 3,334 valid synthetic folder cards in one pass. A separate pre-fix run reported 41.62 seconds until all headings rendered. Different wheel/cache state means this is not a controlled before/after comparison.

## Change and retest

The review branch now renders 50 cards, adds 50 on demand, exposes progress through `aria-live`, and retains checked selection. One installed run rendered 50 then 100; first card appeared in 4.984 seconds. The API still returns all 3,334 card records in 4.853 seconds, so this change bounds DOM creation but not backend payload size.

The source fix is [folders.ts](../../../ui/src/folders.ts), compiled into `src/resource_librarian/ui/app.js`, commit `21c46b74a716bae0917871638cc5ae2ae734f82d`. One run cannot clear the proposed five-second p95 target. FND-40 remains open for cold summary population and representative-scale latency; a persistent index needs an explicit freshness/recovery contract.

Evidence: [JRN-82](JRN-82.md) and EVI-124 result/screenshot.
