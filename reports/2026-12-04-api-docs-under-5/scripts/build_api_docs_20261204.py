"""Add '## API documentation (DeepInfra, 2026-12-04)' to every model card for the 75 live
text-generation models under $5 per 1M output tokens, create one card per model that has none,
and write one shared chat-API reference card. Idempotent: the section and the index block are
replaced, new cards are only created when absent (later edits to them are kept).
Inputs: captures/2026-12-04/ (public endpoints, no key). Usage: python build_api_docs_20261204.py"""
import datetime
import glob
import json
import os
import re
import uuid

CAP = "G:/Librarian-work/api-docs-refresh/captures/2026-12-04"
CARDS = "D:/Resource-Library/10-Models"
DATE = "2026-12-04"
HEAD = f"## API documentation (DeepInfra, {DATE})"
SHARED = f"DeepInfra Chat API - shared reference ({DATE})"
NL = "\n"
IDS = json.load(open(f"{CAP}/under5.json", encoding="utf-8"))
LIST = {m["model_name"]: m for m in json.load(open(f"{CAP}/models-list-{DATE}.json", encoding="utf-8"))}
BADGE = {"json": "JSON", "tools": "Function", "multimodal": "Multimodal"}


def fn(mid):
    return mid.replace("/", "__")


def load(kind, mid):
    return json.load(open(f"{CAP}/{kind}/{fn(mid)}.json", encoding="utf-8"))


def usd(cents_per_token):
    return f"${cents_per_token * 1e4:.4g}"


def native_template(mid):
    p = f"{CAP}/docs/{fn(mid)}/http.md"
    if not os.path.exists(p):
        return None, None
    t = open(p, encoding="utf-8").read()
    m = re.search(r'"input":\s*"((?:[^"\\]|\\.)*)"', t)
    s = re.search(r'"stop":\s*\[([^\]]*)\]', t)
    stops = re.findall(r'"((?:[^"\\]|\\.)*)"', s.group(1)) if s else []
    return (m.group(1) if m else None), stops


def row(item, value, source):
    return f"| {item} | {value} | {source} |"


def section(mid):
    pg, sc = load("pages", mid), load("schema", mid)
    pr = pg.get("pricing") or {}
    f = fn(mid)
    rows = []
    status = "live, public" if pg.get("public") else "live"
    if pg.get("deprecated"):
        status = f"deprecated since {datetime.datetime.utcfromtimestamp(pg['deprecated']).date()}; replaced_by {pg.get('replaced_by')}"
    imp = (pg.get("import_time") or "")[:10]
    rows.append(row("Model id / status", f"`{mid}`; {status}" + (f"; listed since {imp}" if imp else ""), f"`pages/{f}.json`"))
    schema_keys = [s["key"] for s in pg.get("schemas") or []]
    eps = ["`POST https://api.deepinfra.com/v1/openai/chat/completions` with `\"model\": \"" + mid + "\"`"]
    if "openai-completions" in schema_keys:
        eps.append("`POST https://api.deepinfra.com/v1/openai/completions`")
    eps.append(f"native `POST https://api.deepinfra.com/v1/inference/{mid}`")
    rows.append(row("Endpoints", "; ".join(eps), f"`pages/{f}.json` (`schemas`: {', '.join(schema_keys)})"))
    ci, co = pr.get("cents_per_input_token"), pr.get("cents_per_output_token")
    price = f"{usd(ci)} in / {usd(co)} out per 1M tokens"
    if pr.get("rate_per_input_token_cached"):
        price += f"; cached input {usd(ci * pr['rate_per_input_token_cached'])} (x{pr['rate_per_input_token_cached']:.4g} of input)"
    if pr.get("discount"):
        price += f"; published `discount` {pr['discount']:g}" + (f" until {pr['discount_ends_at']}" if pr.get("discount_ends_at") else " (no end date)") + \
                 " — the dashboard header shows the undiscounted figures, so how it is billed is not shown (unverified)"
    rows.append(row("Price (as published)", price, f"`pages/{f}.json` `pricing`; header matched on the logged-in API tab for 2 of 2 models checked"))
    if pr.get("full"):
        rows.append(row("Tiered price", pr["full"], "`pricing.full`; the single price above is the first tier only"))
    cw = pr.get("rate_per_explicit_cache_write_token")
    if cw:
        rows.append(row("Explicit prompt-cache writes", ", ".join(f"{k} retention x{v:g} of input" for k, v in cw.items()) +
                        f"; granularity {pr.get('explicit_cache_granularity_tokens')} tokens", "`pricing.rate_per_explicit_cache_write_token`"))
    tiers = [f"{n} x{pr[k]:g}" for n, k in (("flex", "rate_per_service_tier_flex"), ("priority", "rate_per_service_tier_priority")) if pr.get(k)]
    rows.append(row("Service tiers (`service_tier`)", ", ".join(tiers) + " of list price" if tiers else "none published (standard only)", "`pricing.rate_per_service_tier_*`; dashboard shows 'Supports … Tier'"))
    ctx, mo = pg.get("max_tokens"), pg.get("max_output_tokens")
    rows.append(row("Context / maximum output", f"{ctx:,} tokens / " + (f"{mo:,} tokens" if mo else "no separate output limit published"), "`max_tokens`, `max_output_tokens`"))
    rows.append(row("Hosting", f"quantization {pg.get('quantization') or 'not stated'}; zero data retention {pg.get('zdr')}", "`quantization`, `zdr`"))
    tags = pg.get("tags") or []
    badges = [BADGE[t] for t in ("json", "tools", "multimodal") if t in tags]
    rows.append(row("Tags (dashboard badges)", ", ".join(f"`{t}`" for t in tags) + (f" (badges: {', '.join(badges)})" if badges else ""), "`tags`"))
    props = sc["schema_in"]["properties"]
    rows.append(row("Chat request fields", f"{len(props)} fields, the same schema as every model in this set: see [[{SHARED}]]. "
                    "The schema lists every `reasoning_effort` value and `response_format` type for every model, so it does not say what this model honours",
                    f"`schema/{f}.json` (`GET /models/{mid}/schema/openai-chat-completions`)"))
    tpl, stops = native_template(mid)
    if tpl:
        short = tpl if len(tpl) <= 140 else tpl[:140] + "…"
        rows.append(row("Native API prompt format", f"`{short.replace('|', '&#124;')}`; stop {', '.join('`' + s.replace('|', '&#124;') + '`' for s in stops) or 'none listed'}",
                        f"`docs/{f}/http.md` (the native `/v1/inference` example; the OpenAI endpoint applies the template itself)"))
    else:
        rows.append(row("Native API prompt format", "no native-API example published for this model", "`doc_blocks`"))
    oh = open(f"{CAP}/docs/{f}/openai-http.md", encoding="utf-8").read() if os.path.exists(f"{CAP}/docs/{f}/openai-http.md") else ""
    if "image_url" in oh:
        rows.append(row("Published example", "the OpenAI-HTTP example is an image (OCR) request", f"`docs/{f}/openai-http.md`"))
    links = [f"[{b['key']}](https://api.deepinfra.com{b['url']})" for b in pg.get("doc_blocks") or []]
    meta = pg.get("meta") or {}
    for k, lab in (("readme", "maker readme"), ("license_url", "licence"), ("github_url", "source repo")):
        if meta.get(k):
            links.append(f"[{lab}]({meta[k]})")
    rows.append(row("Published docs (generic examples, linked not copied)", ", ".join(links), "`doc_blocks`, `meta`"))
    rows.append(row("Not checked here", "no live call was made for this section: tool use, JSON mode, reasoning control and limits are as published, not tested", "-"))
    return (HEAD + NL + f"Source: DeepInfra's published model record, chat schema and API doc blocks (public endpoints, no key), fetched {DATE}; "
            f"captures under `G:/Librarian-work/api-docs-refresh/captures/{DATE}/`. Values are as published (tag: verified (published)) unless marked." + NL + NL +
            "| Item | Value | Source |" + NL + "|---|---|---|" + NL + NL.join(rows) + NL)


SEC_RE = re.compile(re.escape(HEAD) + r"\nSource:[^\n]*\n\n(?:\|[^\n]*\n)+\n")


def put_section(text, sec):
    # Removal matches only this section's own shape (heading, Source line, blank, table, one blank),
    # and every insertion below is "sec + NL" at one point, so removing it restores the card exactly.
    text = SEC_RE.sub("", text)
    for anchor in ("\n## Role suggestions (", "\n## Role suggestions\n", "\n## Specs", "\n## Bottom Line"):
        i = text.find(anchor)
        if i >= 0:
            return text[:i + 1] + sec + NL + text[i + 1:]
    if text.startswith("---\n"):
        j = text.index("\n---\n", 4) + 5
        return text[:j] + sec + NL + text[j:]
    return sec + NL + text


def new_card(mid):
    pg = load("pages", mid)
    pr = pg["pricing"]
    name = mid.split("/")[-1]
    desc = (pg.get("mf_description") or LIST.get(mid, {}).get("description") or "").strip()
    first = re.split(r"(?<=[.!?])\s", desc, 1)[0] if desc else ""
    fm = [
        "---",
        f'uuid: "{uuid.uuid5(uuid.NAMESPACE_URL, "deepinfra:" + mid)}"',
        'type: "ai_model"', 'provider: "DeepInfra"', f'model_id: "{mid}"',
        f'canonical_url: "https://deepinfra.com/{mid}"', 'status: "stub"', 'modality: "Text_Generation"',
        f"context_length: {pg.get('max_tokens')}",
        f"price_input_per_1m: {pr['cents_per_input_token'] * 1e4:.4g}",
        f"price_output_per_1m: {pr['cents_per_output_token'] * 1e4:.4g}",
        'price_unit: "per 1M tokens"', f'metadata_captured_at: "{DATE}"', 'api_status: "live"',
        f'card_origin: "generated {DATE} from DeepInfra\'s published record; Owner text may be added below"',
        "---", "", f"# {name} - DeepInfra", "",
        "## Bottom Line",
        (f"Provider's description, first sentence: \"{first}\"" if first else "No provider description published.") +
        " Not qualified or probed in the Librarian; no role is assigned.", "",
    ]
    tail = ["", "## Role suggestions", "Untested: no qualification, probe or assignment exists for this model as of " + DATE + ".", ""]
    return NL.join(fm) + NL + section(mid) + NL.join(tail)


def shared_card():
    sc = load("schema", IDS[0])["schema_in"]
    rows = []
    for k, v in sc["properties"].items():
        typ = v.get("type") or ("ref " + v["$ref"].split("/")[-1] if "$ref" in v else "any of " + ", ".join(
            (x.get("$ref", "").split("/")[-1] or x.get("type", "?")) for x in v.get("anyOf", [])))
        extra = []
        for key in ("default", "minimum", "maximum", "enum"):
            if key in v:
                extra.append(f"{key} {v[key]}")
        d = re.sub(r"\s+", " ", v.get("description") or "")
        d = d if len(d) <= 220 else d[:220] + "…"
        rows.append(f"| `{k}` | {typ} | {'; '.join(extra).replace('|', '/')} | {d.replace('|', '/')} |")
    body = [
        "---", 'type: "api_reference"', 'provider: "DeepInfra"', f'metadata_captured_at: "{DATE}"', "---", "",
        f"# {SHARED}", "",
        f"The OpenAI chat-completions request schema DeepInfra publishes for each model. On {DATE} it was **identical for all "
        f"{len(IDS)} live text-generation models under $5 per 1M output tokens** (one property set, one set of defaults), so it is "
        "kept here once and each model card links to it.", "",
        f"Source: `GET https://api.deepinfra.com/models/<id>/schema/openai-chat-completions`, saved per model under "
        f"`G:/Librarian-work/api-docs-refresh/captures/{DATE}/schema/`. Tag: verified (published). The schema is generic: it lists every "
        "`reasoning_effort` value and every `response_format` type (text, json_object, json_schema, regex) for every model, so it does not "
        "say which a model honours. For measured behaviour see each card's 'API facts (verified 2026-12-03)' section where one exists.", "",
        "| Field | Type | Default / range | Description (published, shortened) |", "|---|---|---|---|", *rows, "",
        "Gateway extras beyond the OpenAI API: `service_tier`, `fail_fast`, `no_replacement`, `models`, `min_p`, `top_k`, "
        "`repetition_penalty`, `stop_token_ids`, `prompt_cache_key`, `prompt_cache_options`, `cache_salt`, `chat_template_kwargs`, "
        "`media_io_kwargs`, `continue_final_message`, `ignore_eos`. The response's `usage` carries `estimated_cost`.", "",
    ]
    return NL.join(body)


def cards_for(mid):
    name = mid.split("/")[-1].lower()
    out = []
    for f in glob.glob(f"{CARDS}/*.md"):
        base = os.path.basename(f)[:-3]
        t = open(f, encoding="utf-8").read()
        m = re.search(r'^model_id:\s*"?([^"\n]+)', t, re.M)
        if (m and m.group(1).strip() == mid) or base.replace(" - DeepInfra", "").lower() == name:
            out.append(f)
    return sorted(out)


updated, created = [], []
for mid in IDS:
    fs = cards_for(mid)
    if not fs:
        p = f"{CARDS}/{mid.split('/')[-1]} - DeepInfra.md"
        open(p, "w", encoding="utf-8", newline="").write(new_card(mid))
        created.append(os.path.basename(p))
        continue
    for f in fs:
        t = open(f, encoding="utf-8").read()
        n = put_section(t, section(mid))
        if n != t:
            open(f, "w", encoding="utf-8", newline="").write(n)
        updated.append(os.path.basename(f))
open(f"{CARDS}/{SHARED}.md", "w", encoding="utf-8", newline="").write(shared_card())

# Model Index: one generated block listing every card created by this run (replaced on rerun)
idx = f"{CARDS}/Model Index.md"
t = open(idx, encoding="utf-8").read()
B, E = f"<!-- api-docs-{DATE}:start -->", f"<!-- api-docs-{DATE}:end -->"
t = re.sub(re.escape(B) + r".*?" + re.escape(E) + r"\n?", "", t, flags=re.S)
lines = [B, f"### Added {DATE}: API documentation only (untested, no role)", "", f"Shared request schema: [[{SHARED}]]", ""]
for mid in IDS:
    p = f"{CARDS}/{mid.split('/')[-1]} - DeepInfra.md"
    if os.path.basename(p) in created or (os.path.exists(p) and 'card_origin: "generated' in open(p, encoding="utf-8").read()):
        pg = load("pages", mid)
        pr = pg["pricing"]
        lines.append(f"- [[{mid.split('/')[-1]} - DeepInfra]] — {pg['max_tokens']:,} ctx, {usd(pr['cents_per_input_token'])} / {usd(pr['cents_per_output_token'])} per 1M")
lines += [E, ""]
t = t.rstrip("\n") + "\n\n" + NL.join(lines)
open(idx, "w", encoding="utf-8", newline="").write(t)
print(f"{len(IDS)} models; {len(set(updated))} existing cards updated; {len(created)} cards created; shared reference written")
