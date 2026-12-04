# DeepInfra API documentation for every live text model under $5 per 1M output (4 December 2026)

**Request:** add the API documentation for every text-completion model under $5 per 1M output tokens to the model cards in `D:\Resource-Library\10-Models`. The documentation is what the model's API tab shows, for example `https://deepinfra.com/dash/models/details?model=tencent%2FHy4-flash&tab=api`.

**Result:** all **75** models now have the section "API documentation (DeepInfra, 2026-12-04)":

- **28 existing cards** gained the section. That is 27 models; DeepSeek-V4-Flash-0731 has two cards.
- **48 new cards** were created, one per model that had none (the Owner's choice).
- **One shared reference card** holds the chat request schema, which is identical for all 75 models.

Nothing was removed from any card. The Resource-Library commit is `a61973a` on `tmp/api-docs-refresh-2026-12-03`. It is not pushed and not merged.

The Core's `standard/model_limits/deepinfra.json` gained the published context and output limits for the 48 new models. Existing entries were left unchanged, including DeepSeek-V3's measured 32,768.

## Sources

No API key was used and no model calls were made.

| What | Source | Saved under `G:/Librarian-work/api-docs-refresh/captures/2026-12-04/` |
|---|---|---|
| Model list (413 models; 75 live, public, text-generation models with output under $5 per 1M) | `GET https://api.deepinfra.com/models/list` | `models-list-2026-12-04.json`, `under5.json` |
| Per-model record: pricing (with cached, cache-write, flex and priority rates, discount, tiers), context, maximum output, quantization, data retention, tags, deprecation, doc and readme links | `GET https://api.deepinfra.com/models/<id>` | `pages/` (75) |
| Chat request schema | `GET https://api.deepinfra.com/models/<id>/schema/openai-chat-completions` | `schema/` (75) |
| The API tab's documentation blocks (OpenAI HTTP, Python and JS; AI SDK; native HTTP; JS) | the record's `doc_blocks` URLs | `docs/<model>/` (75 × up to 6) |
| The logged-in API tab, as a spot-check | built-in browser, read only | `api-tab/` (2 headers) |

**How the logged-in tab relates to the public record.** The tab's model-specific content is its header line:

- price, with the cached rate;
- tier support;
- quantization;
- context;
- the JSON / Function / Multimodal badges.

The rest of the tab is the same generic examples on every model. For Hy4-flash and GLM-5.2, the header matched the public record field for field.

Partway through, the dashboard stopped rendering: Seed-2.0-pro and Kimi-K2.6 showed blank pages, and `_buildManifest.js` returned 404, which looks like a site deploy. So the remaining facts come from the public record, which carries the same data.

## What is in each section, and what is not

**Each model's section** gives:

- endpoints;
- the published price;
- tiered and explicit cache-write pricing where published;
- service tiers;
- context and maximum output;
- quantization and zero data retention;
- tags (badges);
- the native prompt format and stop tokens from the native-API example;
- links to the generic doc blocks and the maker readme.

The generic examples are linked, not copied. The OpenAI-compatible examples come in only two variants: a text one, and an image/OCR one used for 11 models.

**Values are as published, not tested.** Four points to note:

- The schema lists every `reasoning_effort` value and every `response_format` type for every model, so it does not show what a model honours. Measured behaviour stays in each card's "API facts (verified 2026-12-03)" section, where one exists.
- A published `discount` (9 models) is shown as published. The dashboard header shows the undiscounted list figures, so how the discount is billed is unverified.
- 36 of the 75 models publish no separate maximum output.
- The 48 new cards are stubs. Each says it is untested and has no role.

## Counts (from the saved records)

- **Tags:**
  - `tools`: 73
  - `json`: 73
  - `structured-output`: 70
  - `reasoning`: 55
  - `non-reasoning`: 24
  - `can-disable-reasoning`: 21
  - `multimodal`: 43
  - `flex`: 49
  - `priority`: 34
- **Quantization:**
  - fp8: 38
  - fp4: 20
  - bfloat16: 8
  - not stated: 9
- **Zero data retention:** 65 of 75.

## Verification

- `scripts/verify_api_docs_20261204.py` finds:
  - all 75 models have their captures;
  - all 75 have a card with exactly one section (76 sections in all);
  - no tracked card lost a line against git HEAD (78 files, 2,565 lines added, 0 removed).
- `scripts/build_api_docs_20261204.py` is idempotent: a second and a third run give identical card hashes. A first version collapsed some blank lines in the pasted card text. The cards were restored from git and rebuilt; removal now matches only the section's own shape.
- `model_limits`:
  - `tests/test_deepinfra_wire_fixes.py`, `test_model_recommendation_rank.py` and `test_model_dialect.py`: 51 passed;
  - full suite: see the commit message.

## Files

- `models-under-5.json`: the 75 model ids.
- `scripts/build_api_docs_20261204.py`: the builder. Run from anywhere; it writes to `D:/Resource-Library/10-Models`.
- `scripts/verify_api_docs_20261204.py`: the checks above.
