# Adapter and role-configuration proposal from the DeepInfra API docs (2026-12-03)

Owner's request: using the DeepInfra pages (logged in) and the extended API facts on the cards, work out what each role (Lead tier 1, Scribe tier 2, Clerk tier 3, Doctor, Oracle) should be sent, propose how the adapter should change, update the cards in `D:\Resource-Library\10-Models` with tier suggestions and record state, and answer the probe agent's open question.

Owner decisions for this piece of work: record changes go into a **proposal file only** (`core.json` holds the probe agent's uncommitted drafts and is left alone); live checks approved **up to $0.25**, synthetic prompts only. **Update:** the Owner then chose that I make the offline fixes myself ("You, here"); what was implemented is in §14.

**Evidence tags.** *measured* = counted in a capture listed below; *published* = DeepInfra's or the maker's own page; *code reading* = read in `src/`, not run; *unverified* = a guess, kept apart. Models are **assigned** to roles; every statement is about a model on this route, with these settings, on these synthetic prompts, never a property of the model. "Does not fit" means "did not, under this configuration", not "cannot".

---

## 1. Short answer

1. **The probe agent's "headroom on four reasoning models" applied to one.** A record's dialect reaches the wire only if the record is `reviewed` and exact (`model_invocation.py:428-443`). GLM-5.3-Flash, Seed-2.0-code and Qwen3-32B are `draft`, so their declared reserve is ignored, and so are the five new drafts. Today the reserve is sent for three models only: MiMo-V2.6-Flash, gpt-oss-120b and Qwen3.5-397B. *(code reading, confirmed by loading the records through `ExpectationRegistry`.)*
2. **GLM-5.3 cannot be made cheap by switching thinking off on DeepInfra; it can by naming a level.** `none`, `reasoning.enabled: false` and `chat_template_kwargs.enable_thinking: false` all put the model's working into the answer text. `minimal`, `low`, `medium` and `high` gave bare answers. *(measured, n=1 each.)* That is the guard the probe agent called "new dialect field": map `none` to `minimal` for GLM-5.3.
3. **A deprecated model is silently served by its replacement.** Requests for `nvidia/Nemotron-3-Nano-30B-A3B` came back from `nvidia/NVIDIA-Nemotron-3.5-Lightning` (response `model` field) and were billed as Nemotron-3.5-Lightning. `no_replacement: true` turns this into an HTTP 404 that names the replacement. *(measured; billing page.)* Every behaviour row on the Nemotron card describes the replacement; the card now says so.
4. **DeepInfra offers server-side fallback on capacity errors** (`models`, up to 4) and `fail_fast`, which address the Clerk's HTTP 429 problem (Qwen3.8-Flash; DeepSeek-V4-Flash-0731 returned "Model busy" twice today). *(published; measured n=1.)*
5. **The probe's $7.7 is a list-price estimate; billing is lower.** All text models except Qwen3-Coder billed $5.15 for the whole of December so far, including other work; cached input is billed at a fraction of list. *(measured, billing page; the probe cannot be separated from other use.)*
6. **Recommendation on the open question:** finish the offline fixes now (§2), then decide on a rerun. The fixes that matter most are cheap and need no live calls; two need a Core decision (new dialect values).

## 2. Answer to the probe agent's question

> "Should I finish all the open fixes offline now, or only the records and docs?"

Recommend: **all the offline fixes, in this order, tests only, no live calls**; then a small targeted rerun (not a full one), only for the cells the fixes change.

| Open item (probe README, Limits) | What the evidence now says | Size | Recommendation |
|---|---|---|---|
| Records for the five reasoning models | Drafts are inert on the wire. To matter they must be `reviewed`. Proposed patch below makes them reviewed with `structured_output: true` (json_schema enforced n=2; Clerk strict path 3/3 accepted). Tests pass with it (111 in a scratch clone). | small | Do it, on the Owner's word (record = a reviewed claim). |
| GLM-5.3 `none` guard | Cause found: GLM's maker documents `low`/`high`/`max` only; on DeepInfra every "thinking off" switch leaks the working into `content`; named levels do not. | new dialect value (Core) | Add an effort map dialect (P1). Until then, never configure `none` for GLM-5.3. |
| Reasoning-token estimate | Six of the probed routes return no `reasoning_tokens`, but `reasoning_content` is present (gpt-oss 20 to 1,276 characters for the same prompt across efforts). | small | Do it, kept out of the length-cut notice (P4). |
| Clamp to published max output | No clamp exists; catalog has no max-output field. Qwen3-32B and gemma-4-31B-it-turbo publish 16,384; Qwen3-Coder 65,536; Qwen3.5 81,920. | small | Do it (P3). |
| Reasoning replay | The gateway accepts `reasoning_content` on the assistant tool-call message; on a two-step task the answer was right with and without it (3 models, n=2 per mode). Makers differ: DeepSeek-V4's template carries it; Qwen3 says keep thinking out of history. | dialect values exist | Set `never_replay` for Qwen3-family records; keep the default elsewhere (P5). |
| `docs/chat_reasoning.md` "does not exist" | It is DeepInfra's docs page saved in the capture folder (`G:\Librarian-work\api-docs-refresh\captures\docs\chat_reasoning.md`), not a repo file. My report's finding 12 named it without the path. | none | Nothing to fix in the repo. |

## 3. Corrections to earlier claims

| Claim | Where | Correction | Tag |
|---|---|---|---|
| "Four more records got [the reserve]" (GLM-5.3-Flash, Seed-2.0-code, Qwen3-32B, MiMo-V2.6-Flash) | `reports/2026-12-03-adapter-card-alignment/README.md:52` | Only MiMo-V2.6-Flash is reviewed; the other three are draft and their dialect is not applied. | code reading |
| "Applied: the headroom setting on four reasoning models" | the probe agent's message to the Owner | Same: one of four. The probe therefore also ran GLM-5.3-Flash, Seed-2.0-code and Qwen3-32B without a reserve. None hit the 4,096 cap in that probe, which does not show they are unaffected. | code reading |
| The five draft records "with no headroom reserve" until added | probe README Limits | Adding them as drafts changes nothing on the wire; they need `reviewed`. | code reading |
| "GLM-5.3 `none` leaks" as the only GLM issue | api-docs report, item 5 and 10 | Also `enable_thinking: false` leaks; GLM-5.3-Flash only switches off with `none` **and** `enable_thinking: false` together. | measured n=1 |
| Nemotron-3-Nano behaviour rows (reasoning off by default, low/high turn it on) | Nemotron card, api-docs report | Measured on Nemotron-3.5-Lightning, the replacement, not on Nemotron-3-Nano. | measured |
| Seed-2.0-code "Clerk 3/3" | probe summary | Measured with its record at `false`, so no `response_format` was sent: it shows prompted JSON works, not `json_schema` (which returns HTTP 400). | code reading |
| GLM-5.3 picker price $0.45 / $2 unexplained | api-docs report item 14 | It is the Flex tier (0.8 × the discounted price), shown on the logged-in API page; a Flex call cost exactly 0.8× (measured). | published, measured |
| DeepSeek-V4.1-Flash "effort 1 to 100" | maker readme | DeepInfra rejects numbers (`50` and `"50"`: HTTP 422); only the seven names are accepted. | measured |
| Seed-2.0-mini card | my earlier commits | It carried four stacked copies of the generated notice block, two of them older and wrong ("may be private or renamed"); now one block, the deprecation one. | verified |

## 4. What DeepInfra documents that the adapter does not use

Source: the logged-in model API page (`https://deepinfra.com/zai-org/GLM-5.3/api`, "Input fields"), the same fields in each model's chat schema (`captures/pages/schema/*.json`), and `docs.deepinfra.com` (`chat/prompt-cache-retention`, `chat/reasoning`, `account/rate-limits`). The chat schema is the same for every model. *(published)*

| Field | What DeepInfra says | Measured here | Adapter today (`adapters/openai_chat.py:61-98`) |
|---|---|---|---|
| `no_replacement` (bool, default false) | A deprecated model that has a replacement is served by the replacement unless this is true; then HTTP 404 `model_deprecated` naming it. | Default: served by Nemotron-3.5-Lightning. `true`: HTTP 404 naming it. | not sent; the trace records `mismatched` (`model_invocation.py:85-105`) but nothing acts on it |
| `models` (list, up to 4) | Fallback list: tried in order when a model rejects for capacity (429 model-busy / flex no-capacity); billing and `model` follow the one that served; `model` is ignored. | Served the first entry. A non-existent first entry fails the **whole** request (404), it does not fall through. | not sent |
| `fail_fast` (bool) | Reject with 429 immediately when no spare capacity instead of queueing. | used inside the fallback call | not sent |
| `service_tier` | `default`, `priority` (premium), `flex` (discount, only spare capacity, may time out). | Flex on GLM-5.3: 0.8× cost, echoed. `priority` on gemma-3-4b (which lists no priority tier): accepted, echoed, charged 1.5×. | not sent |
| `chat_template_kwargs` | Passed to the chat template. | `enable_thinking: false` works on Qwen3-32B, 30B, 3.5-27B, 3.8-Flash; leaks on GLM-5.3; ignored alone on GLM-5.3-Flash. | not sent |
| `prompt_cache_key`, `prompt_cache_options` (`ttl` 5m / 1h), `cache_salt` | Session-scoped cache key improves hit rate; retention windows bill a write premium. | Billing shows heavy implicit caching already (e.g. MiMo-V2.6-Flash 4.7M cached input tokens in December). | not sent |
| `continue_final_message` | Continue from a final assistant message. | not tested | not sent |
| `reasoning` object (`effort`, `enabled`) | `enabled: false` equals `reasoning_effort: none`. | GLM-5.3: leaks, as `none` (round 2). | not sent |
| `top_p`, `top_k`, `min_p`, `repetition_penalty` | API defaults 1 / 0 / 0 / 1 for every model; the makers publish other values. | not tested whether the maker's `generation_config` applies | `temperature` only, when set |
| response `usage.estimated_cost` | Cost of the call as billed (tier and cache applied). | present on every reply checked | read since 2026-11-16 as `estimated_cost_usd` (`_safe_usage`, `providers.py`); *correction 2026-12-03: this row first said "not read"* |
| response `service_tier` | Echo of the tier used. | present | not read |

## 5. Live checks this round

46 calls, about $0.0015, synthetic prompts, key from the Core key store and never printed. Raw replies: `G:\Librarian-work\api-docs-refresh\captures\probes\*__p3_*.json`; outcomes derived by `audit_probe3.py` into `captures\probe3_summary.json` (the audit's outcomes match the console log row for row).

| Question | Result | Tag |
|---|---|---|
| GLM-5.3: does a non-maker level fall to `max`? | `minimal` and `medium`: bare answer, 0 reasoning tokens; `max`: 8 reasoning tokens. No sign of "anything else means max" on DeepInfra. | measured n=1 |
| GLM-5.3: does `enable_thinking: false` avoid the `none` leak? | No: the working came back in `content` ("17 times 23 = 17 × 23 ... 391391"), also with `none` added. | measured n=1 |
| GLM-5.3-Flash: how to switch reasoning off | `enable_thinking: false` alone: 7 reasoning tokens (ignored); `none` alone (round 2): 3 of 6; both together: 0, bare answer. | measured n=1 |
| gpt-oss (maker levels low/medium/high) | 20b: `none` ≈ `low` (28 reasoning characters each), `medium` 463, `high` 1,276. 120b: `none` 150, `low` 20, `medium` 299, `high` 431. All answered correctly. No `reasoning_tokens` in usage. | measured n=1 |
| DeepSeek-V4.1-Flash numeric effort | HTTP 422 for `50` and `"50"`; `max` worked (59 reasoning tokens). | measured n=1 |
| Qwen3 family `enable_thinking: false` | Bare answers, no reasoning, on Qwen3-32B, Qwen3-30B-A3B, Qwen3.5-27B, Qwen3.8-Flash. | measured n=1 |
| Nemotron-3-Nano `no_replacement` | 404 naming Nemotron-3.5-Lightning; default call served by it. | measured |
| `models` fallback | Served the first available; a non-existent first entry fails the request. | measured n=1 |
| `service_tier` | Flex 0.8× on GLM-5.3; `priority` charged 1.5× on a model that does not list it. | measured n=1 |
| Reasoning replay, turn 2 of a lookup-then-multiply task | Accepted with `reasoning_content`; correct with and without: MiMo-V2.6-Flash 2/2 and 2/2, Qwen3-32B 2/2 and 2/2, DeepSeek-V4-Flash-0731 (effort `high`) 1/1 and 1/1 (the other two calls: HTTP 429 `engine_overloaded`). | measured, trivial task |

## 6. Billing check (logged in, read only)

`https://deepinfra.com/dash/usage`, December 2026, saved as `captures\pages-loggedin\usage-2026-12.csv`. Page total **$12.26** (text $11.94).

- Qwen3-Coder-480B-Turbo is $6.79 of it: 8.9M input and 40.5M **cached** input tokens. That is far more than the probe's share (about 80 calls on this model); the rest is other use on the account, which I did not trace. *(measured; attribution unverified)*
- All other text models: **$5.15** for December 1 to 3, including the api-docs refresh ($0.07), this round ($0.0015) and any other work. The probe's "$7.7 of $10" was computed at list price from reported usage; billing applies cache-read prices (e.g. DeepSeek-V4.1-Flash $0.0042 per 1M cached input against $0.14 per 1M uncached, both as billed), so the billed cost was lower. The probe's own share cannot be separated on this page. *(measured)*
- `NVIDIA-Nemotron-3.5-Lightning` appears (645 in / 1,118 out tokens) and `Nemotron-3-Nano-30B-A3B` does not, although only the latter was requested. *(measured)*
- Proposal P8 (read `usage.estimated_cost`) would let the Core log the billed figure instead of a list-price estimate.

## 7. Adapter proposals, ranked

"Core change" = needs new vocabulary in `model_invocation.py` (record loader rejects unknown fields, `RECORD_FIELDS` 455-461, `DIALECT_VOCABULARY` 262-269). Line numbers are in `D:\Librarian_V2\src\resource_librarian`.

| # | Proposal | Where | Evidence | Risk | Core change |
|---|---|---|---|---|---|
| P1 | **Per-model effort map** (`effort_map` dialect): rewrite the configured effort before sending. GLM-5.3: `none` → `minimal` (never send `none`/`enabled:false`/`enable_thinking:false`). GLM-5.3-Flash: `none` → `none` + `chat_template_kwargs.enable_thinking=false`. gpt-oss: `none` → `low`. DeepSeek-V4.1-Flash: refuse numbers at config time (already: `providers.py:750-755`). | `providers.py:745-774` (`reasoning_effort_for`), `openai_chat.py:96-97`, `apply_dialect` `model_invocation.py:901-932` | §5 (measured n=1); maker readmes (published) | Low: only changes what is sent when a config names `none`. | yes (new dimension) |
| P2 | **Send `no_replacement: true` on every DeepInfra chat call**, and make an observed `mismatched` model verdict a visible event (ticket), not only a trace field. | `openai_chat.py:78-97`; `model_identity_verdict` `model_invocation.py:85-105`, trace at 1004 | Nemotron, §5 and §6 (measured) | A deprecated assignment fails loudly (404 naming the replacement) instead of running another model. That is the intended effect ("assign, not bind"). | no (wire field) |
| P3 | **Clamp `max_tokens` to the published maximum output** (add `max_output_tokens` to the catalog from `GET /models/<id>`; clamp after the reserve is added). | `agent_runtime.py:243, 321`; `standard/model_catalog/deepinfra.json` (no field today) | published limits on the cards | Low. Above the limit, behaviour is untested (may be refused or truncated). | catalog field |
| P4 | **Reasoning-token estimate when usage has none** (`reasoning_content` characters ÷ 4, flagged `estimated`), used for logs and budgets, **not** in the length-cut notice (`loop.py:1468-1479`, which should keep naming hidden reasoning only when reported). | `providers.py:143-150` (`_safe_usage`) | FA-10; gpt-oss, Qwen3-32B/30B, Qwen3.8-Flash, gemma-4-31B-it-turbo, Nemotron report none (measured) | Low; an estimate must never be shown as a count. | no |
| P5 | **Replay dialect per family**: `never_replay` on Qwen3 / Qwen3.5 records (maker: keep thinking out of history); default (replay on the tool-call message) elsewhere. | `apply_dialect` 909-919 (exists); records | maker readmes (published); §5 shows no harm either way on a trivial task | Low. | no (value exists) |
| P6 | **One Clerk request shape.** The `[clerk]` path (`clerk.py:1392-1424`) sends strict `json_schema` but no dialect or reserve; the Host-Registry Clerk (`loop.py:438-482`) gets the reserve but never sends `response_format`. Route both through the invocation runtime with `response_format` when the record says `structured_output: true`. | `clerk.py:1392-1424`, `loop.py:438-482`, `legacy_structured_output_policy` `model_invocation.py:740-775` | code reading (Explore map); json_schema enforced on 27 of 28 models (n=2) | Medium: the runtime's `InvocationPayload` (878-898) holds only `max_tokens`, `temperature`; needs a field. | payload field |
| P7 | **Transport retries on the Clerk path** for 429/5xx (keep schema rejections un-retried), with optional **`models` fallback + `fail_fast`** for Clerk batches; record the served model and cost from the reply. | `clerk.py:1366-1374` (`retries=()`); Lead/Scribe path already retries (`providers.py:416`) | Qwen3.8-Flash 429 on 2 of 3 Clerk calls; DeepSeek-V4-Flash-0731 `engine_overloaded` ×2 (measured) | A fallback model is a different assignment: only list models that are themselves assigned to that role, and log which one served. | config shape |
| P8 | **Read `service_tier` and `prompt_tokens_details.cached_tokens`** into the usage record (`usage.estimated_cost` is already read; correction 2026-12-03). | `providers.py:143-150` | present on every reply (measured) | none | no |
| P9 | **Empty final reply = failure, with a prose retry.** An empty `stop` with no calls is returned as an empty answer today. | `loop.py:1489-1495` (code reading by the probe agent) | probe finding 1: 9 of 16 forced finals at about 50k gave no answer (measured) | Low. | no |
| P10 | **Learn endpoint limits from HTTP 400 `max_num_tokens`** and fit later requests to it. | `app.py:2379-2392` | DeepSeek-V3: 32,768 enforced, 163,840 published (measured) | Low. | route state |
| P11 | **Bounded final context for the Lead**: assemble the evidence into a short context for the final answer rather than a tool-free pass over 45k+ of tool results. | Loop final step (`loop.py:1376-1381`, `1430-1455`) | 20k: 41 of 42 answered; ~50k after a call: 7 of 16 (measured) | Design change; the probe's 44-read script biases this. | no |
| P12 | Optional: **`prompt_cache_key` per Lead session**; **Flex** for background Clerk batches (0.8×, may time out: pair with P7). Never send `priority` (charged 1.5× even where not listed). | `openai_chat.py` render | §4, §5 | Flex adds timeouts. | no |
| P13 | Optional: a `sampling_profile: maker` value that sends the maker's `temperature`/`top_p`/`top_k`. | `apply_dialect` 927-930 | maker advice on cards (published); no evidence yet that sampling changes these failures | Unmeasured benefit; do last. | yes |

Not proposed: `regex` response format (works on 6 of 28 only); numeric effort for DeepSeek-V4.1-Flash (gateway refuses it).

## 8. Role configurations (proposals)

What each role sends today comes from the code map: Lead `loop.py:1227-1235` (profile `output_budget`, no temperature, tools), Scribe `scribe.py:81` (0.2, 2,000 tokens, prompted JSON), Clerk two paths (above), Oracle and repair (`ProviderEndpoint`, profile default 4,096). Oracle must resolve to a different model from the worker (`oracle.py:26-36`). There is no `doctor` role in the code: the Doctor is the `repair` slot (`agent_runtime.py:381-385`). Current Parallax assignments: Lead DeepSeek-V4.1-Flash; Scribe and Clerk gemma-4-26B-A4B-it (wildcard record); Oracle and Doctor unassigned (the plan names GLM-5.3).

### Settings per role

| Setting | Lead (tier 1) | Scribe (tier 2) | Clerk (tier 3) | Oracle | Doctor (`repair`) |
|---|---|---|---|---|---|
| Effort | model default; never `none` on GLM; `low` instead of `none` on gpt-oss | default or off (`none`; Qwen: `enable_thinking: false`) | off where it works cleanly (Qwen `none`/switch; GLM-5.3-Flash both; GLM-5.3 `minimal`); gpt-oss `low` | `high` (GLM: `high` or `max`, named) | `high` |
| `max_tokens` | profile 16,384 (Parallax) + reserve for reasoning-on models; clamp to published max (P3) | 2,000 + reserve for reasoning-on models | per task kind 200-3,000 + reserve when reasoning is on | ≥ 8,192 + reserve; clamp | ≥ 8,192 + reserve; clamp |
| Structured output | none (tools) | prompted JSON today; `json_schema` once P6 lands | strict `json_schema` (records `true`); prompted only for Seed-2.0-code | prompted JSON verdicts; `json_schema` after P6 | n/a |
| Final step | bounded context (P11); empty = failure (P9) | n/a | n/a | bounded claim packet | n/a |
| Transport | retries (exists) + `no_replacement` | same | retries (P7) + optional `models` fallback | same as Lead | same as Lead |
| Independence | n/a | n/a | n/a | a different family from Lead and Scribe | different from the model whose work it repairs |

### Fit per model (from `role_data.py`; reasons on each card)

`cond.` = fits under the condition on the card; `no` = did not fit under the configurations seen; `-` = not tested for that role.

| Model | Sept tier | Lead | Scribe | Clerk | Oracle | Doctor |
|---|---|---|---|---|---|---|
| `ByteDance/Seed-2.0-code` | Tier 1 | cond. | fits | cond. | fits | fits |
| `Qwen/Qwen2.5-72B-Instruct` | Tier 2 | no | cond. | fits | no | no |
| `Qwen/Qwen3-235B-A22B-Instruct-2507` | Tier 2 | cond. | fits | fits | fits | cond. |
| `Qwen/Qwen3-30B-A3B` | Not recommended | no | no | cond. | no | no |
| `Qwen/Qwen3-32B` | Not recommended | no | no | cond. | no | no |
| `Qwen/Qwen3-Coder-480B-A35B-Instruct-Turbo` | Tier 3 | cond. | fits | cond. | fits | fits |
| `Qwen/Qwen3-VL-30B-A3B-Instruct` | Not recommended | - | - | - | - | - |
| `Qwen/Qwen3.5-27B` | Tier 3 | cond. | fits | cond. | cond. | cond. |
| `Qwen/Qwen3.5-397B-A17B` | Tier 3 | cond. | fits | cond. | fits | fits |
| `Qwen/Qwen3.8-Flash` | Tier 2 | cond. | fits | cond. | cond. | - |
| `XiaomiMiMo/MiMo-V2.6-Flash` | Tier 1 | cond. | fits | fits | fits | cond. |
| `XiaomiMiMo/MiMo-V2.6-Pro` | Tier 1 | cond. | fits | cond. | fits | fits |
| `deepseek-ai/DeepSeek-V3` | Tier 3 | no | cond. | fits | no | no |
| `deepseek-ai/DeepSeek-V4-Flash-0731` | Tier 2 | cond. | fits | fits | cond. | cond. |
| `deepseek-ai/DeepSeek-V4-Pro` | Tier 2 | cond. | fits | no | cond. | cond. |
| `deepseek-ai/DeepSeek-V4.1-Flash` | Tier 1 | fits | fits | fits | cond. | cond. |
| `google/gemma-3-12b-it` | Not recommended | no | no | cond. | no | no |
| `google/gemma-3-27b-it` | Not recommended | no | no | cond. | no | no |
| `google/gemma-3-4b-it` | Not recommended | no | no | cond. | no | no |
| `google/gemma-4-26B-A4B-it` | Tier 2 | cond. | fits | fits | fits | cond. |
| `google/gemma-4-31B-it-turbo` | Not recommended | no | cond. | cond. | cond. | no |
| `google/gemma-4-31B-it` | Not recommended | no | cond. | cond. | cond. | no |
| `meta-llama/Llama-4-Scout-17B-16E-Instruct` | Not recommended | no | no | cond. | no | no |
| `nvidia/Nemotron-3-Nano-30B-A3B` | Not recommended | no | no | no | no | no |
| `openai/gpt-oss-120b` | Tier 3 | cond. | cond. | fits | cond. | cond. |
| `openai/gpt-oss-20b` | Tier 2 | no | cond. | fits | no | no |
| `zai-org/GLM-5.3-Flash` | Tier 2 | no | fits | cond. | cond. | no |
| `zai-org/GLM-5.3` | Tier 2 | cond. | fits | no | cond. | cond. |

How the verdicts were reached: the September benchmark's role tier (one run per probe: Tier 1 passed research staging, Tier 2 note writing, Tier 3 small tasks), then the 2026-12-03 probe (chain cleanliness over both runs, refusal recovery, long-context facts and citations, Clerk strict schema), then the API facts (reasoning default, structured output, price, context, endpoint limits). A model "fits" a role only when nothing in those three sources points against it; any open condition makes it `cond.`.

### Suggested assignments (revisable)

| Role | Keep / suggest | Alternatives | Why |
|---|---|---|---|
| Lead | keep **DeepSeek-V4.1-Flash** | MiMo-V2.6-Pro, Seed-2.0-code | Sept Tier 1, chains clean, reasoning off by default (so `[reasoning] lead = none` is a no-op). Needs P9/P11 for the long final step. |
| Scribe | keep **gemma-4-26B-A4B-it**, add its record | Qwen3-235B-Instruct-2507, DeepSeek-V4-Flash-0731 | 11/11 at both sizes, cheap; today on the wildcard record. |
| Clerk | keep **gemma-4-26B-A4B-it** | gpt-oss-120b (reviewed, reserve), DeepSeek-V4-Flash-0731 (cheapest), MiMo-V2.6-Flash | json_schema 3/3; reasoning off by default. |
| Oracle | **GLM-5.3**, as the plan names, *if* P1 lands and its record is reviewed | Qwen3.5-397B (reviewed, reserve), Seed-2.0-code, Qwen3-235B-Instruct-2507 | A different family from DeepSeek and gemma. Until P1, configure GLM-5.3 with a named effort only. |
| Doctor | **GLM-5.3** under the same conditions | Seed-2.0-code, Qwen3-Coder-480B-Turbo | Same; the coding-tuned alternatives were clean in chains. |

## 9. Proposed record changes (applied later the same day, see §14)

File: `proposed-core-records.patch` in this folder: a diff from the current working `core.json` (including the probe agent's five uncommitted drafts) to `G:\Librarian-work\api-docs-refresh\records\core.proposed.json`.

| Record | Change | Effect | Evidence |
|---|---|---|---|
| `deepinfra-glm-53-flash-research`, `deepinfra-seed-20-code-research`, `deepinfra-qwen3-32b-research` | `draft` → `reviewed` | the declared reserve reaches the wire | reasoning on by default (cards; 630 tokens Seed long task; 1,216 Qwen3-32B trivial prompt) |
| the five new drafts (MiMo-V2.6-Pro, GLM-5.3, Qwen3.8-Flash, Qwen3.5-27B, Qwen3-30B-A3B) | `draft` → `reviewed`; `structured_output` `unknown` → `true` | reserve applied; a `response_format` rejection becomes drift (raises) instead of a silent retry | json_schema accepted and enforced (n=2); Clerk strict path accepted 3/3 (Qwen3.8-Flash 2/3, third a 429); GLM-5.3 parsed 2/3 (one malformed: a validation matter, not a rejection) |
| `deepinfra-nemotron3-nano-research` | `draft` → `deprecated` | record no longer offered as a claim | §5, §6 |
| new `deepinfra-gemma4-26b-a4b-scribe-clerk` | reviewed; `structured_output: true`, `native_reasoning: true`; no dialect | the current Scribe and Clerk leave the wildcard | cards; probe Clerk 3/3 |

Validation: the proposed file loads through `ExpectationRegistry.from_payload` (20 records; the reserve applies to 11 instead of 3), and `test_clerk*.py`, `test_model_dialect.py` (with the probe agent's uncommitted edit), `test_model_expectation_authoring.py` and `test_model_invocation.py` pass: **111 passed** in a scratch clone (`G:\Librarian-work\proposal-clone`) with the proposal applied. The full suite was not run.

Needs a Core change, so not in the patch: P1's effort map; P13's `maker` sampling profile; a `max_output_tokens` catalog field (P3).

Applying the patch is the Owner's call: it edits the same file as the probe agent's uncommitted drafts, so whoever applies it should commit the drafts first or apply both together.

## 10. For the registry (not edited: `docs/model-performance-registry.json` belongs to the probe agent's line of work)

- **FA-08, cause:** GLM's maker documents `low`/`high`/`max`; on DeepInfra every disable path leaks the working into `content` on GLM-5.3, while named levels do not; GLM-5.3-Flash needs `none` and `enable_thinking: false` together. Add `tested_on` rows for round 4.
- **New candidate, silent model replacement:** a deprecated id served by its replacement; detection exists (`mismatched` verdict) but no action; fix P2.
- **New candidate, tier surcharge without listing:** `service_tier: priority` accepted and charged 1.5× on a model that lists no priority tier.
- **FA-10, scope:** gpt-oss returns `reasoning_content` but no `reasoning_tokens` at every effort (round 4).
- **FA-13 (Clerk 429):** DeepSeek-V4-Flash-0731 `engine_overloaded` ×2 on 2026-12-03; `models` fallback is a documented remedy.

## 11. Cards updated

Branch `tmp/api-docs-refresh-2026-12-03` in `D:\Resource-Library` (a seventh commit; nothing pushed or merged). For each of the 30 text-generation cards, built by `build_api_facts.py` with the new `role_data.py`:

- new API-facts rows: **Effort levels the maker documents** (where the maker says), **round-4 measurements** (GLM-5.3, GLM-5.3-Flash, gpt-oss, DeepSeek-V4.1-Flash, Qwen3 family, Nemotron, replay on three models, fallback, tiers), **Extra request fields on DeepInfra**, **Core expectation record** (id, status, whether the dialect reaches the wire), **Cross-model probe 2026-12-03** (one line with FA ids), and a narrower **Not yet checked** row;
- a new section **Role suggestions (assignment, revisable; 2026-12-03)** with Lead, Scribe, Clerk, Oracle and Doctor, each fits / conditional / does not fit / untested, with the reason;
- the Nemotron card's **Correction (2026-12-03)** row: its behaviour rows describe Nemotron-3.5-Lightning;
- Seed-2.0-mini: three superseded duplicate generated blocks removed (my own output), the newest kept.

The diff deletes no Owner text: the only removed lines are the 29 old generated "Not yet checked" rows (replaced) and the Seed-2.0-mini duplicates (checked by script). The 50 non-text cards were not touched.

## 12. Not tested (limits)

- Every round-4 behaviour is n=1 or n=2 on a trivial prompt. "Bare answer at `minimal`" on GLM-5.3 says nothing about hard tasks.
- Replay was tested on a two-step trivial task only; the probe's long chains did not compare replay on and off.
- Fallback lists across models that are both busy, Flex timeouts, prompt-cache hit rates, `continue_final_message`, and effort values `xhigh` were not tried.
- Role verdicts rest on one September run per probe and the 2026-12-03 probe's small n (2 light + 1 heavy chain, 3 refusal runs, one long run per size). Repeating a job changed its outcome class in 17 of 60 reruns in that probe.
- The billing page cannot separate the probe from other use.

## 13. Spend

46 calls, about **$0.0015** (estimated at list price; this round's lines in `captures/probes/_spend.jsonl`). The api-docs refresh total is now 404 calls, about $0.070 of its $5. No key was printed, logged or written.

## 14. Implemented after the Owner's "You, here" (2026-12-03)

The Owner chose that I, not the probe agent, make the offline fixes. That reverses this report's first decision ("proposal file only"): the record patch is now applied, together with the probe agent's five uncommitted drafts and its uncommitted edit to `tests/test_model_dialect.py`, which are in the same files. No live calls were made for this step.

| # | What changed | Where | How it differs from the proposal |
|---|---|---|---|
| §9 | All record changes in `proposed-core-records.patch`, plus `reasoning_replay: never_replay` on the five Qwen3 / Qwen3.5 / Qwen3.8 records (P5). Reserve now reaches the wire for 11 models, not 3. | `standard/model_expectations/core.json` | P5 added to the patch. |
| P1 | Effort map: GLM-5.3 `none` → `minimal`; GLM-5.3-Flash `none` → `none` + `chat_template_kwargs.enable_thinking=false`; gpt-oss-20b/120b `none` → `low`. Only an explicitly configured effort is rewritten; unset still sends nothing. Applies on the Lead/Scribe/runtime path and on the `[clerk]` path. | `adapters/openai_chat.py` (`EFFORT_WIRE`, `effort_on_wire`), `clerk.py` `complete` | Built as a measured wire table in the adapter, **not** as a new record dialect: the effort travels on the provider's configuration (`[reasoning]`), not in the invocation payload, so a dialect would need new plumbing and a Core vocabulary change. The table is pinned by tests; moving it into records later remains possible. |
| P2 | `no_replacement: true` on every chat call to `api.deepinfra.com` (host check, so OpenAI proper and local servers never get it). Both paths. | `providers.py` (`is_deepinfra`), `openai_chat.py` `render`, `clerk.py` | The "make `mismatched` a visible event" half is **not done**. |
| P3 | `max_tokens` clamped to the published maximum output (14 of 29 DeepInfra models publish one), after the reserve. Context windows: the published window (and DeepSeek-V3's measured 32,768) now narrows request fitting, which fixes the catalogue's overstated values for Qwen2.5-72B, Qwen3-32B and Qwen3-30B-A3B. | new `standard/model_limits/deepinfra.json`; `providers.py` (`published_limits`, `clamp_output_tokens`); `app.py` `_route_context_limit` | Kept in a separate data file instead of a catalogue field, so adopted Source notes and `suggested_tier` are untouched. The invocation plan's trace still records the unclamped number. |
| P4 | `reasoning_tokens_estimated` (returned reasoning characters ÷ 4) when a reported usage has no `reasoning_tokens`; usage log writes it as `think_est`. The length-cut notice still reads only `reasoning_tokens`. | `openai_chat.py` `parse`, `providers.py` `_safe_usage`, `usage_log.py` | As proposed. |

Tests: new `tests/test_deepinfra_wire_fixes.py` (27 cases); `test_model_dialect.py` now checks the reserve per key (the Qwen records also carry `never_replay`) and that the records are reviewed; one test fake in `test_phase8_read_budgets.py` gained the new `_route_catalogue_key` collaborator.

Not done, still proposals: P2's visible mismatch event, P6 to P13. The catalogue's `suggested_tier` (which drives the picker's "recommended" badge) still disagrees with the evidence in places (GLM-5.3-Flash, DeepSeek-V3, gemma-4-31B and Qwen3.5-27B/397B are `Tier_1`); changing it is an Owner decision, so it is left as is.

## Files

- This report; `proposed-core-records.patch` (now applied, see §14).
- `G:\Librarian-work\api-docs-refresh\`: `probe3.py` (live checks), `audit_probe3.py`, `role_data.py` (role verdicts, records, maker levels: the single source for the cards and §8), `build_api_facts.py` (card builder; `build_api_facts.round3.bak` is the previous version), `records\core.current.json`, `records\core.proposed.json`, `records\fit_matrix.md`.
- `G:\Librarian-work\api-docs-refresh\captures\`: `probe3_summary.json`, `pages-loggedin\usage-2026-12.csv`, `INDEX.md` (round 4 section).
