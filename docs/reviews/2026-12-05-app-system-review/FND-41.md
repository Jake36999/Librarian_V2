# FND-41 — folder category count request uses invalid kind

**Status:** candidate fix committed; one installed retest passed; repeated regression pending.

## Reproduction

On the pre-fix UI, open Staging > Folders. The UI sent `staging_list(kind="folder")`. Core returned `invalid_arguments` because `folder` is not a valid `staging_list` kind, and the UI swallowed the error.

## Cause and fix

The folder-review category is available through `/api/folders`, but the count endpoint uses different kinds. The candidate requests all-kind counts with `kind: ""`, uses counts from the source-list response, and guards count updates against stale responses. The change is in [views.ts](../../../ui/src/views.ts) and compiled `src/resource_librarian/ui/app.js`, commit `21c46b74a716bae0917871638cc5ae2ae734f82d`.

## Retest

Installed wheel `94facb5d20811cdc685af1d4e063699c50ffac31f072e401fa082d98b8582442` displayed 3,334 folders. The observed `staging_list` request used `kind: source`; no invalid folder-kind request or browser error occurred. One run only. Repeat after integration and on the final candidate. Pre-fix evidence is `ui-category-contract.json`; post-fix trace is `folder-ui-post-fix-final-wheel.json` in EVI-124.
