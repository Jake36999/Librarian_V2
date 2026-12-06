# JRN-82 — installed staging folder list at synthetic 2× scale

## Purpose

Verify folder counts and review usability on an identified installed candidate with 3,334 display-only synthetic folder cards. No source is accepted and no model is invoked.

## Preconditions

- Wheel `resource_librarian-2.1.0.dev0`, SHA-256 `94facb5d20811cdc685af1d4e063699c50ffac31f072e401fa082d98b8582442`.
- Python 3.11.3 isolated environment and scratch library `scratch-vault-valid-folder-ui`.
- Fixture copied from EVI-91 synthetic 2× corpus: 28,368 files, 160,963,509 bytes, 3,334 schema-complete non-actionable folder cards.
- No live library, Accept, Draft, model or paid call.

## Actions and expectations

1. Open Staging > Folders; the count is correct and no invalid `staging_list` category is sent.
2. Show 50 folder cards with an accessible status.
3. Select one card, load the next 50, and verify selection remains.
4. Confirm no UI errors and leave decisions untouched.

## Observed result

One Playwright run passed the functional checks. Folder count was 3,334; 50 cards rendered first, “Show next 50 folders” appended 50, and the first checkbox remained selected. Zero page errors and failed requests. The only `staging_list` call used `kind: source` and returned all-kind counts; the invalid `kind: folder` call was absent.

`/api/folders` returned all cards in 4.853 seconds; first card appeared in 4.984 seconds after folder click. The source-list response took 2.623 seconds on a Core already in use. One local lab run is not p95 or cold-start acceptance, and the 5-second target is not cleared.

## Disposition

- Functional journey: PASS once on this named build/fixture.
- FND-41 count request: candidate fix verified once; repeat after integration.
- FND-42 card paging: candidate fix verified once; latency repetition remains open.
- FND-40 representative/cold summary scan: OPEN.
- V3 stable UI and native in-app task gates: NOT CLEARED.
- Cleanup: owned process/listener are absent; exact UI close receipt was not captured after a harness selector timeout.

Evidence: [EVI-124 report](file:///G:/Librarian-work/2026-12-05-system-review/EVI-124-installed-staging-ui-2x/review-increment.md), raw result and screenshot, candidate commit `21c46b74a716bae0917871638cc5ae2ae734f82d`.
