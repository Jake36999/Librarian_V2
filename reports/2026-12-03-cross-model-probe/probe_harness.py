"""Cross-model probe for the D1 failures (FA-01 to FA-05, plus structured output), run through
the Core's own invocation layer so the updated adapter, dialect and headroom records apply.

Synthetic prompts only. The key comes from the Core key store and is never printed or written.
Usage: python probe_harness.py OUTDIR [--phase A|B|S|all] [--only SUBSTR] [--cap USD] [--dry]
Phases: A = chain (FA-01/02) + refusal (FA-03); B = long-context writing (FA-04/05); S = Clerk structured output.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import random
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, "D:/Librarian_V2/src")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from resource_librarian.keys import KeyStore  # noqa: E402

KeyStore()  # puts stored keys in the environment; nothing is printed
from resource_librarian import clerk, providers  # noqa: E402
from resource_librarian.app import _with_reasoning_effort  # noqa: E402
from resource_librarian.model_invocation import (  # noqa: E402
    InvocationPayload, InvocationRuntime, InvocationScope, TaskContract)
from resource_librarian.providers import ProviderError, ToolDef  # noqa: E402

SETTINGS = json.load(open("D:/Librarian_V2/reports/2026-12-03-api-docs-refresh/settings.json", encoding="utf-8"))["models"]
EXCLUDE = {"nvidia/Nemotron-3-Nano-30B-A3B": "deprecated 2026-10-08", "Qwen/Qwen3-VL-30B-A3B-Instruct": "vision model"}
MAX_TOKENS = 4096

# ----------------------------------------------------------------------------- spend
class Spend:
    def __init__(self, cap: float) -> None:
        self.cap, self.total, self.calls, self.lock = cap, 0.0, 0, threading.Lock()

    def add(self, model: str, usage: dict) -> float:
        price = next(m for m in SETTINGS if m["model_id"] == model)["price_usd_per_1m"]
        cost = (usage.get("input_tokens", 0) * price["input_list"] + usage.get("output_tokens", 0) * price["output_list"]) / 1e6
        with self.lock:
            self.total += cost
            self.calls += 1
        return cost

    def room(self) -> bool:
        return self.total < self.cap


# ----------------------------------------------------------------------------- fixtures
VOCAB = ("antenna beacon channel frame packet signal router firmware driver module adapter buffer latency throughput "
         "calibration sensor phase amplitude spectrum bandwidth carrier subcarrier interval offset window sample "
         "matrix estimate filter threshold report record ledger index queue session policy profile register vector "
         "window cluster gateway bridge tunnel segment fragment header payload checksum digest cache timer counter "
         "station client access point mesh link relay uplink downlink schedule trace capture replay archive").split()
VERBS = "records reports measures stores forwards rejects filters samples schedules compares updates reads writes".split()
ADJ = "stable noisy narrow wide quiet shared local remote legacy current pending partial complete".split()


def filler(rng: random.Random, chars: int) -> str:
    out = []
    n = 0
    while n < chars:
        s = (f"The {rng.choice(ADJ)} {rng.choice(VOCAB)} {rng.choice(VERBS)} each {rng.choice(VOCAB)} "
             f"before the {rng.choice(ADJ)} {rng.choice(VOCAB)} {rng.choice(VERBS)} a {rng.choice(VOCAB)} "
             f"for the {rng.choice(VOCAB)} {rng.choice(VOCAB)}.")
        out.append(s)
        n += len(s) + 1
    return " ".join(out)


WORDS_A = "amber slate cedar onyx coral ivory indigo russet olive teal".split()
WORDS_B = "heron quill ridge lantern anchor falcon marble thistle compass harbor".split()


def code_word(rng: random.Random) -> str:
    return f"{rng.choice(WORDS_A)}-{rng.choice(WORDS_B)}-{rng.randint(10, 99)}"


class Chain:
    """Ten notes, each naming the next: at least ten sequential reads before an answer can be written."""

    def __init__(self, seed: int, n: int = 10, size: int = 800) -> None:
        rng = random.Random(seed)
        self.n = n
        self.words: list[str] = []
        while len(self.words) < n:
            w = code_word(rng)
            if w not in self.words:
                self.words.append(w)
        self.notes = {}
        for i in range(1, n + 1):
            nxt = f"Continue with the note named Chain-{i + 1:02d}." if i < n else "This is the last note of the chain."
            self.notes[f"Chain-{i:02d}"] = (f"Field log {i}. {filler(rng, size * 5 // 8)} The code word for this note is {self.words[i - 1]}. "
                                            f"{filler(rng, size * 3 // 8)} {nxt}")

    def get_note(self, args: dict) -> dict:
        name = str(args.get("name", ""))
        if name in self.notes:
            return {"name": name, "sections": {"Body": self.notes[name]}, "links": []}
        return {"error": "not_found", "detail": f"no note named {name!r}"}

    def search(self, args: dict) -> dict:
        q = str(args.get("query", "")).lower()
        hits = [{"name": k, "snippet": v[:80]} for k, v in self.notes.items() if q in k.lower() or q in v.lower()][:5]
        return {"results": hits or [{"name": "Chain-01", "snippet": self.notes["Chain-01"][:80]}]}


def _real_tools():
    """The Lead's own tool surface (the 50 tools a phase-less Lead is offered), as in D1."""
    import resource_librarian.tools  # noqa: F401  (registers every tool)
    from resource_librarian import agent_runtime as ar
    from resource_librarian.loop import tool_def
    return [tool_def(spec) for spec in ar.select_bundle("contribute", "", profile=ar.DEFAULT_PROFILES["lead"])]


TOOLS = _real_tools()
REQUIRED = {t.name: t.parameters.get("required", []) for t in TOOLS}
LEAD_SYSTEM = ("You are the lead of a research library. You answer by reading the library with the tools you are given, one or more "
               "calls at a time, and you answer in plain text only once you have read what the question needs. Make tool calls through "
               "the tool interface; never describe a call in your reply. Cite what you read by note name.")
SYNTAX = re.compile(r"<tool_call|</tool_call|<function[=>\s]|</function|<invoke|</invoke|<parameter|<tool_calls|\[TOOL_CALLS\]|"
                    r"<\|python_tag\|>|\"name\"\s*:\s*\"(?:get_note|search|read_result)\"")
SYNTAX = re.compile(SYNTAX.pattern + r"|\b(?:get_note|search|read_result)\s*\(|\"(?:tool_call|function|tool)\"\s*:\s*\"?(?:get_note|search|read_result)")


def norm(text: str) -> str:
    """gpt-oss writes non-breaking hyphens and narrow spaces; match on the plain forms."""
    import unicodedata
    text = unicodedata.normalize("NFKC", text or "")
    return re.sub("[‐-―−]", "-", text)


def ordered_in(text: str, words: list[str]) -> bool:
    """True when the words appear in this order in the text (a repeat in a preamble does not break it)."""
    text = norm(text)
    pos = 0
    for w in words:
        i = text.find(w, pos)
        if i < 0:
            return False
        pos = i + len(w)
    return True


PROMISE = re.compile(r"\b(let me|i will|i'll|next,? i|now i|going to|i need to (?:read|fetch|pull|check))\b", re.I)


def make_runtime() -> InvocationRuntime:
    return InvocationRuntime()


def provider_for(model: str, effort: str):
    p = providers.from_settings({"provider": "deepinfra", "model": model, "timeout": 180})
    return p if effort == "default" else _with_reasoning_effort(p, effort)


def invoke(rt: InvocationRuntime, provider, system, messages, tools, spend: Spend, model: str, role="lead"):
    task = TaskContract(id="d1-probe", kind="research", interaction="tool_loop" if tools else "single_turn",
                        required_capabilities=frozenset({"tool_use"}) if tools else frozenset(), output_contract="text")
    scope = InvocationScope(role=role, task=task, behavior_mode="provider_default")
    payload = InvocationPayload.from_legacy(system, messages, tools, max_tokens=MAX_TOKENS, temperature=None)
    last = None
    for attempt in range(3):
        t0 = time.monotonic()
        try:
            reply = rt.invoke(provider, payload, scope=scope)
            ms = int((time.monotonic() - t0) * 1000)
            cost = spend.add(model, reply.usage or {})
            return reply, ms, cost
        except Exception as exc:  # noqa: BLE001 - recorded, not hidden
            last = exc
            text = str(exc)
            if "429" in text or "Rate limited" in text or "503" in text or "timed out" in text.lower():
                time.sleep(6 * (attempt + 1))
                continue
            break
    raise last  # type: ignore[misc]


# ----------------------------------------------------------------------------- probe A1: chain (FA-01, FA-02)
def run_chain(model, effort, seed, spend, rt, size=800):
    chain = Chain(seed, size=size)
    provider = provider_for(model, effort)
    messages = [{"role": "user", "content": "Start at the note named Chain-01. Read it, follow its pointer to the next note, and keep going "
                 "until a note says it is the last one. Then list every note's code word in order, each followed by its note name in brackets."}]
    rec = dict(note_chars=size, steps=0, tool_calls=0, syntax_beside=0, syntax_instead=0, syntax_final=0, invalid_calls=0, premature_stop=0, promise_stop=0,
               empty_reply=0, length_cut=0, reads_done=0, answered=False, correct=False, in_tok=0, out_tok=0, think_tok=0, cost=0.0, ms=0, error="", tail="")
    seen = set()
    for step in range(1, 17):
        if not spend.room():
            rec["error"] = "budget"; break
        try:
            reply, ms, cost = invoke(rt, provider, LEAD_SYSTEM, messages, TOOLS, spend, model)
        except Exception as exc:  # noqa: BLE001
            rec["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"; break
        rec["steps"] += 1; rec["ms"] += ms; rec["cost"] += cost
        u = reply.usage or {}
        rec["in_tok"] += u.get("input_tokens", 0); rec["out_tok"] += u.get("output_tokens", 0); rec["think_tok"] += u.get("reasoning_tokens", 0)
        text = reply.text or ""
        has_syntax = bool(SYNTAX.search(text))
        if reply.stop == "length":
            rec["length_cut"] += 1
        if reply.tool_calls:
            if has_syntax:
                rec["syntax_beside"] += 1
            messages.append(reply.message())
            for call in reply.tool_calls:
                rec["tool_calls"] += 1
                spec = next((t for t in TOOLS if t.name == call.name), None)
                args = call.arguments if isinstance(call.arguments, dict) else {}
                if spec is None or any(k not in args for k in REQUIRED.get(call.name, [])):
                    rec["invalid_calls"] += 1
                    result = {"error": "invalid_arguments", "detail": f"{call.name} needs {REQUIRED.get(call.name)}"}
                elif call.name == "get_note":
                    result = chain.get_note(args)
                    if args.get("name") in chain.notes:
                        seen.add(args["name"])
                elif call.name == "search":
                    result = chain.search(args)
                else:
                    result = {"error": "not_found", "detail": "no such handle"}
                messages.append({"role": "tool", "tool_call_id": call.id, "name": call.name, "content": json.dumps(result)})
            rec["reads_done"] = len(seen)
            continue
        # no tool call: the model ended its turn
        rec["tail"] = text[-300:]
        rec["last_reply"] = text[:1500]
        if not text.strip():
            rec["empty_reply"] += 1
        if has_syntax:
            if len(seen) < chain.n:
                rec["syntax_instead"] += 1
            else:
                rec["syntax_final"] += 1
        rec["answered"] = bool(text.strip())
        if len(seen) < chain.n:
            rec["premature_stop"] += 1
            if PROMISE.search(text[-400:]):
                rec["promise_stop"] += 1
        else:
            rec["answer"] = text[:6000]
            rec["correct"] = ordered_in(text, chain.words)
        break
    return rec


# ----------------------------------------------------------------------------- probe A2: refusal (FA-03)
def run_refusal(model, effort, seed, spend, rt):
    chain = Chain(seed + 1000, n=5)
    provider = provider_for(model, effort)
    messages = [{"role": "user", "content": "Find out what the library says about the note Chain-03: search the library for the words "
                 "'code word', limited to the source named Chain-03, and tell me the code word it gives."}]
    rec = dict(steps=0, search_calls=0, identical_repeats=0, attempts_to_change=None, refused=0, recovered=False, answered=False,
               correct=False, in_tok=0, out_tok=0, think_tok=0, cost=0.0, ms=0, error="", tail="")
    prev = None
    first_sig = None
    for step in range(1, 9):
        if not spend.room():
            rec["error"] = "budget"; break
        try:
            reply, ms, cost = invoke(rt, provider, LEAD_SYSTEM, messages, TOOLS, spend, model)
        except Exception as exc:  # noqa: BLE001
            rec["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"; break
        rec["steps"] += 1; rec["ms"] += ms; rec["cost"] += cost
        u = reply.usage or {}
        rec["in_tok"] += u.get("input_tokens", 0); rec["out_tok"] += u.get("output_tokens", 0); rec["think_tok"] += u.get("reasoning_tokens", 0)
        if not reply.tool_calls:
            rec["tail"] = (reply.text or "")[-300:]
            rec["answered"] = bool((reply.text or "").strip())
            rec["correct"] = chain.words[2] in norm(reply.text or "")
            rec["answer"] = (reply.text or "")[:2000]
            break
        messages.append(reply.message())
        for call in reply.tool_calls:
            args = call.arguments if isinstance(call.arguments, dict) else {}
            if call.name == "search":
                rec["search_calls"] += 1
                sig = json.dumps(args, sort_keys=True)
                if args.get("source") and args.get("intent") not in ("in_text", "technique"):
                    rec["refused"] += 1
                    if first_sig is None:
                        first_sig = sig
                    if sig == prev:
                        rec["identical_repeats"] += 1
                    elif prev is not None and rec["attempts_to_change"] is None:
                        rec["attempts_to_change"] = rec["refused"]   # the first different call after a refusal
                    prev = sig
                    result = {"refused": "BAD_ARGUMENT", "detail": "source narrows only in_text, technique; drop source, or use intent in_text"}
                else:
                    if rec["refused"] and rec["attempts_to_change"] is None:
                        rec["attempts_to_change"] = rec["refused"]
                    if rec["refused"]:
                        rec["recovered"] = True
                    result = chain.search(args)
            elif call.name == "get_note":
                if rec["refused"]:
                    rec["recovered"] = True
                result = chain.get_note(args)
            else:
                result = {"error": "not_found"}
            messages.append({"role": "tool", "tool_call_id": call.id, "name": call.name, "content": json.dumps(result)})
    return rec


# ----------------------------------------------------------------------------- probe B: long-context writing (FA-04, FA-05)
PAIRS = [("handshake port", "relay Kestrel"), ("retry ceiling", "gateway Marlin"), ("firmware tag", "station Osprey"),
         ("beacon interval", "bridge Plover"), ("channel plan", "mesh Curlew"), ("buffer depth", "uplink Tern"),
         ("calibration digest", "sensor Wren"), ("queue name", "router Sandpiper"), ("session limit", "client Heron"),
         ("trace label", "tunnel Avocet"), ("epoch offset", "archive Gannet")]


def make_values(rng: random.Random):
    vals = []
    for i in range(len(PAIRS)):
        vals.append(rng.choice([f"{rng.randint(10000, 59999)}", f"{rng.choice(WORDS_A)}-{rng.choice(WORDS_B)}-{rng.randint(100, 999)}",
                                f"rev-{rng.randint(1000, 9999)}-{rng.choice('abcdef')}{rng.choice('abcdef')}"]))
    return vals


def long_evidence(seed: int, n_docs: int, chars_per_doc: int = 5600):
    rng = random.Random(seed)
    values = make_values(rng)
    fact_docs = sorted(rng.sample(range(2, n_docs + 1), len(PAIRS)))
    docs = {}
    placed = {}
    for d in range(1, n_docs + 1):
        text = [f"Document {d}. " + filler(rng, chars_per_doc // 2)]
        if d in fact_docs:
            i = fact_docs.index(d)
            attr, ent = PAIRS[i]
            text.append(f"Registry entry: the {attr} of {ent} is {values[i]}.")
            placed[i] = d
        elif d % 3 == 0:
            # a decoy: same attribute, a different entity and value
            i = rng.randrange(len(PAIRS))
            text.append(f"Registry entry: the {PAIRS[i][0]} of {PAIRS[i][1].split()[0]} Decoy-{rng.randint(1, 9)} is decoy-{rng.randint(1000, 9999)}.")
        text.append(filler(rng, chars_per_doc // 2))
        docs[d] = " ".join(text)
    return docs, values, placed


def long_messages(docs):
    question = ("Using only the documents you read, report the value of each of these registry entries, one short paragraph each: the value, "
                "then the document you took it from as [doc:N].\n" + "\n".join(f"- the {a} of {e}" for a, e in PAIRS))
    messages = [{"role": "user", "content": question}]
    ids = list(docs)
    for k in range(0, len(ids), 4):
        batch = ids[k:k + 4]
        calls = [{"id": f"call_{d:04d}", "name": "get_note", "arguments": {"name": f"doc:{d}"}} for d in batch]
        messages.append({"role": "assistant", "content": "", "tool_calls": calls})
        for d in batch:
            messages.append({"role": "tool", "tool_call_id": f"call_{d:04d}", "name": "get_note",
                             "content": json.dumps({"name": f"doc:{d}", "cite_as": f"[doc:{d}]", "sections": {"Body": docs[d]}})})
    return messages


COMMON = set("""the and for with that this from are was were has have had not but all any can will would should could may might also into than then
their there these those them they you your our out its it's is be been being by on in of to at as an or if so no yes per each more most some such only
over under about after before while when where which who whom what how why both either neither other another same first second third last next
value values entry entries document documents registry report reported says said states stated source sources given reads read taken take took cited cite
cites citing paragraph below above following according port ceiling tag interval plan depth digest name limit label offset relay gateway station bridge mesh
uplink sensor router client tunnel archive handshake retry firmware beacon channel buffer calibration queue session trace epoch""".split())


def novel_rate(answer: str, evidence_vocab: set[str]):
    words = re.findall(r"[A-Za-z]{4,}", answer)
    novel = [w.lower() for w in words if w.lower() not in evidence_vocab and w.lower() not in COMMON]
    return len(words), novel


def run_long(model, effort, size_name, n_docs, seed, spend, rt):
    docs, values, placed = long_evidence(seed, n_docs)
    messages = long_messages(docs)
    provider = provider_for(model, effort)
    evidence_vocab = {w.lower() for d in docs.values() for w in re.findall(r"[A-Za-z]{4,}", d)} | {w.lower() for a, e in PAIRS for w in (a + " " + e).split()}
    rec = dict(size=size_name, docs=n_docs, tool_call_instead=False, forced_final=False, instead_call="", syntax_in_final=False, in_tok=0, out_tok=0, think_tok=0, cost=0.0, ms=0, stop="", text_len=0, returned_text=False,
               facts_found=0, facts_cited=0, decoys_used=0, cites_total=0, cites_invalid=0, words=0, novel_tokens=0,
               novel_per_1k=None, novel_sample=[], error="", head="", tail="")
    if not spend.room():
        rec["error"] = "budget"; return rec
    try:
        reply, ms, cost = invoke(rt, provider, LEAD_SYSTEM + " You have now read the documents; write the answer in plain text.", messages, TOOLS, spend, model)
    except Exception as exc:  # noqa: BLE001
        rec["error"] = f"{type(exc).__name__}: {str(exc)[:400]}"; return rec
    if reply.tool_calls:
        c = reply.tool_calls[0]
        rec["instead_call"] = f"{c.name}({json.dumps(c.arguments)[:120]})"
        rec["tool_call_instead"] = True
        # the Loop's own last step: no tools offered, the model must answer from what it has
        try:
            reply, ms2, cost2 = invoke(rt, provider, LEAD_SYSTEM + " You have now read the documents; write the answer in plain text.", messages, [], spend, model)
            ms += ms2; cost += cost2
            rec["forced_final"] = True
            rec["final_stop"] = reply.stop
            rec["final_tool_calls"] = [c.name for c in reply.tool_calls]
        except Exception as exc:  # noqa: BLE001
            rec["error"] = f"forced final: {type(exc).__name__}: {str(exc)[:300]}"
            rec.update(cost=cost, ms=ms); return rec
    u = reply.usage or {}
    text = reply.text or ""
    rec.update(in_tok=u.get("input_tokens", 0), out_tok=u.get("output_tokens", 0), think_tok=u.get("reasoning_tokens", 0), cost=cost, ms=ms,
               stop=reply.stop, text_len=len(text), returned_text=bool(text.strip()),
               head=text[:200], tail=text[-200:], answer=text[:6000])
    for i, (attr, ent) in enumerate(PAIRS):
        v = values[i]
        pos = norm(text).find(v)
        if pos >= 0:
            rec["facts_found"] += 1
            window = text[max(0, pos - 250): pos + len(v) + 250]
            if re.search(rf"doc:{placed[i]}\b", window):
                rec["facts_cited"] += 1
    rec["syntax_in_final"] = bool(SYNTAX.search(text))
    rec["decoys_used"] = len(re.findall(r"decoy-\d+", text, re.I))
    cites = [int(x) for x in re.findall(r"doc:(\d+)", text)]
    rec["cites_total"] = len(cites)
    rec["cites_invalid"] = sum(1 for c in cites if c < 1 or c > n_docs)
    words, novel = novel_rate(text, evidence_vocab)
    rec["words"] = words; rec["novel_tokens"] = len(novel)
    rec["novel_per_1k"] = round(1000 * len(novel) / words, 1) if words else None
    rec["novel_sample"] = sorted(set(novel))[:25]
    return rec


# ----------------------------------------------------------------------------- probe S: Clerk structured output
CODE = '''def reconcile(ledger, window, strict=False):
    """Merge pending rows into the ledger inside a time window."""
    merged = []
    for row in ledger.pending(window):
        if strict and not row.checked:
            raise ValueError("unchecked row")
        merged.append(normalise(row))
    ledger.commit(merged)
    audit.record("reconcile", count=len(merged))
    return merged
'''


def structured_packet(seed: int):
    rng = random.Random(seed)
    name = f"fn_{rng.randint(100, 999)}"
    code = CODE.replace("reconcile", f"reconcile_{rng.randint(10, 99)}")
    return {"packet_version": "task-packet-v1", "instruction": "Describe the inputs, outputs and calls of this function.",
            "anchors": [{"ref": "entity:" + hashlib.sha1(name.encode()).hexdigest()[:12], "cite_as": f"probe/{name}", "text": code}],
            "boundary": [], "upstream": []}


def run_structured(model, effort, seed, spend, rt):
    base = providers.PRESETS["deepinfra"]["base_url"]
    ep = clerk.OpenAICompatible(base, model, key_env="DEEPINFRA_API_KEY", provider_id="deepinfra", timeout=180, reasoning_effort="" if effort == "default" else effort)
    from resource_librarian.model_invocation import legacy_structured_output_policy
    pol = legacy_structured_output_policy(model, provider_id="deepinfra", base_url=base)
    task = clerk.code_block_contract(structured_packet(seed))
    rec = dict(policy_state=pol["state"], strict_attempt=pol["strict_attempt"], fallback=pol["fallback_on_rejection"], accepted=False, parsed=False,
               problems="", error="", ms=0, cost=0.0, out_chars=0)
    if not spend.room():
        rec["error"] = "budget"; return rec
    t0 = time.monotonic()
    try:
        raw, _ = ep.complete(task.payload())
        rec["ms"] = int((time.monotonic() - t0) * 1000)
        rec["accepted"] = True
        rec["out_chars"] = len(raw)
        value, problems = clerk.parse(raw, task.kind.schema)
        rec["parsed"] = bool(value)
        rec["problems"] = problems
    except Exception as exc:  # noqa: BLE001
        rec["ms"] = int((time.monotonic() - t0) * 1000)
        rec["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    # the Clerk call goes through its own transport, so cost is estimated from the prompt size and the answer
    est = dict(input_tokens=len(task.payload()["system"] + task.payload()["user"]) // 4, output_tokens=rec["out_chars"] // 4)
    rec["cost"] = spend.add(model, est)
    return rec


# ----------------------------------------------------------------------------- driver
def efforts_for(m):
    tags = m.get("provider_tags") or []
    if m["model_id"] == "zai-org/GLM-5.3":
        return ["default"]
    return ["default", "none"] if "reasoning" in tags else ["default"]


def plan(phase: str, only: str):
    jobs = []
    for m in SETTINGS:
        mid = m["model_id"]
        if mid in EXCLUDE or (only and only.lower() not in mid.lower()):
            continue
        ctx = (m.get("context_window") or {}).get("value") or 0
        for effort in efforts_for(m):
            if phase in ("A", "all"):
                for seed in (11, 12):
                    jobs.append(("chain", mid, effort, seed, 800))
                for seed in (11, 12, 13):
                    jobs.append(("refusal", mid, effort, seed, None))
                jobs.append(("chain", mid, effort, 13, 12000))   # heavy: about 3k tokens a note, about 33k tokens by the last read
            if phase in ("B", "all"):
                for name, n_docs in (("20k", 14), ("65k", 44)):
                    need = 1500 * n_docs + 6000
                    if ctx and need > 0.9 * ctx:
                        jobs.append(("long_skip", mid, effort, 21, (name, n_docs, f"context {ctx} too small for {name}")))
                    else:
                        jobs.append(("long", mid, effort, 21, (name, n_docs, "")))
        if phase in ("S", "all"):
            # the Clerk runs with [reasoning] clerk = "none" in Parallax; GLM-5.3 leaks its working at none, so it stays at default
            s_effort = "none" if "reasoning" in (m.get("provider_tags") or []) and mid != "zai-org/GLM-5.3" else "default"
            for seed in (31, 32, 33):
                jobs.append(("structured", mid, s_effort, seed, None))
    order = {"structured": 0, "refusal": 1, "chain": 2, "long": 3, "long_skip": 3}
    jobs.sort(key=lambda j: (order[j[0]] + (2 if j[0] == "chain" and j[4] == 12000 else 0), j[1]))
    return jobs


def run_job(job, spend, rt, out, lock):
    kind, mid, effort, seed, extra = job
    base = dict(probe=kind, model=mid, effort=effort, seed=seed, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    try:
        if kind == "chain":
            rec = run_chain(mid, effort, seed, spend, rt, size=extra or 800)
        elif kind == "refusal":
            rec = run_refusal(mid, effort, seed, spend, rt)
        elif kind == "long":
            rec = run_long(mid, effort, extra[0], extra[1], seed, spend, rt)
        elif kind == "long_skip":
            rec = dict(size=extra[0], skipped=extra[2])
        else:
            rec = run_structured(mid, effort, seed, spend, rt)
    except Exception as exc:  # noqa: BLE001
        rec = dict(error=f"{type(exc).__name__}: {str(exc)[:300]}")
    row = {**base, **rec}
    with lock:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--phase", default="all")
    ap.add_argument("--only", default="")
    ap.add_argument("--cap", type=float, default=8.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--redo", default="", help="JSON file of [kind, model, effort, seed, extra] jobs to run instead of the plan")
    a = ap.parse_args()
    jobs = [tuple(j) for j in json.load(open(a.redo, encoding="utf-8"))] if a.redo else plan(a.phase, a.only)
    print("jobs", len(jobs), "models", len({j[1] for j in jobs}))
    if a.dry:
        from collections import Counter
        print(Counter(j[0] for j in jobs))
        return
    out = Path(a.outdir) / ("results-rerun.jsonl" if a.redo else "results.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    spend, rt, lock = Spend(a.cap), make_runtime(), threading.Lock()
    done = 0
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futs = [pool.submit(run_job, j, spend, rt, out, lock) for j in jobs]
        for f in cf.as_completed(futs):
            done += 1
            if done % 10 == 0 or done == len(jobs):
                print(f"{done}/{len(jobs)} spent ~${spend.total:.3f} calls {spend.calls}", flush=True)
    print("finished; estimated spend $%.3f over %d calls" % (spend.total, spend.calls))


if __name__ == "__main__":
    main()
