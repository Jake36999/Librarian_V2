"""Classify every saved pilot outcome (demo runs, qualification probes, attempts) as
harness / model-under-this-configuration / provider / intended, with counts.
Reads only saved files; no model calls. Inputs: the pilot folder, regrade_probes.json and
live_replies.json (run regrade_probes.py and live_replies.py first).
Usage: python audit_demo.py  ->  audit_demo.json + printed tables."""
import collections
import glob
import json
import statistics
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
PILOT = Path("G:/Librarian-work/work-ticket-pilot-20261204")
LEDGER = PILOT / "vault/.librarian/work/events.jsonl"

# Fix commits on codex/work-tickets-2026-12-03 (times from `git log`, UTC).
FIXES = {
    "rate_card_key": ("96f8e7d", "rate-card key input_per_1m"),
    "oracle_prereq": ("(setup)", "Oracle not yet screened when research ran"),
    "oracle_reader": ("a1ae50e", "Oracle reply read with json.loads; fenced JSON refused"),
}

# Intended outcome per demo case: (status, outcome, reason substring)
INTENDED = {
    "development-candidate": ("completed", "candidate", ""),
    "development-landed": ("completed", "landed", ""),
    "development-target-moved": ("blocked", "candidate", "target moved"),
    "research-1": ("completed", "verified_extracts", ""),
    "research-2": ("completed", "verified_extracts", ""),
    "research-3": ("completed", "verified_extracts", ""),
    "restart": ("completed", "verified_extracts", ""),
}


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


first_seen, tickets = {}, {}
for line in open(LEDGER, encoding="utf-8"):
    rec = json.loads(line)
    for e in rec["events"]:
        t = e.get("ticket")
        if t:
            first_seen.setdefault(t["id"], rec["at"])
            tickets[t["id"]] = t

live = json.load(open(HERE / "live_replies.json", encoding="utf-8"))
live_by_ticket = collections.defaultdict(list)
for r in live:
    live_by_ticket[r["ticket"]].append(r)


def classify_run(case, d, models):
    status, outcome, reason = d.get("status"), d.get("outcome") or "", d.get("reason") or ""
    want = INTENDED[case]
    if status == want[0] and outcome == want[1] and want[2] in reason:
        return "intended", "intended outcome"
    if "input_per_1m" in reason:
        return "harness", "rate-card key (fixed 96f8e7d)"
    if "WORK_PREREQUISITES" in reason:
        return "harness", "Oracle prerequisite / screening order (setup, fixed)"
    if "Expecting value" in reason:
        return "harness", "Oracle reply reader refused fenced JSON (fixed a1ae50e)"
    if "HTTP 429" in reason:
        return "provider", "HTTP 429 rate limit"
    if "did not answer within 120 seconds" in reason:
        who = models.get("repair", "")
        return "model-choice", f"timeout at fixed 120 s, 1 try ({who.split('/')[-1]} as Doctor)"
    if "extract is not present" in reason:
        return "model-or-contract", "extract not found verbatim in source (quote tolerance, takeover Q2)"
    if "WORK_CONTROLLER_REJECTED" in reason:
        replies = [r for r in live_by_ticket.get(d["ticket_id"], []) if r["role"] == "clerk"]
        hdr = sum(r["has_diff_git_header"] for r in replies)
        sha = sum(r["bases_are_sha256"] for r in replies)
        clerk = models.get("clerk", "").split("/")[-1]
        if "gemma" in clerk:
            return "model-choice", f"{clerk} Clerk patch unusable after Doctor repairs"
        return "unresolved", f"{clerk} patch did not apply after 2 Doctor repairs (base file not recoverable; n=1)"
    return "unclassified", reason[:80]


runs = []
for f in sorted(glob.glob(str(PILOT / "demos/*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    case = Path(f).name.split("-work_")[0]
    models = (d.get("readiness") or {}).get("models") or {}
    cls, why = classify_run(case, d, models)
    runs.append({"case": case, "ticket": d["ticket_id"], "created": first_seen.get(d["ticket_id"], ""),
                 "status": d.get("status"), "outcome": d.get("outcome"), "class": cls, "why": why,
                 "clerk": models.get("clerk", ""), "repair": models.get("repair", ""),
                 "oracle": models.get("oracle", ""), "spent_usd": (d.get("usage") or {}).get("spent_usd") or 0})
runs.sort(key=lambda r: r["created"])

# Development runs grouped by Clerk/Doctor pair
pairs = collections.OrderedDict()
for r in runs:
    if not r["case"].startswith("development"):
        continue
    key = (r["clerk"].split("/")[-1], r["repair"].split("/")[-1])
    p = pairs.setdefault(key, {"runs": 0, "intended": 0, "first": r["created"], "last": r["created"],
                               "classes": collections.Counter()})
    p["runs"] += 1
    p["intended"] += r["class"] == "intended"
    p["last"] = r["created"]
    p["classes"][r["why"]] += 1

# Probes
probes = json.load(open(HERE / "regrade_probes.json", encoding="utf-8"))
probe_rows = []
for p in probes:
    rec = bool(p["recorded"])
    cur = p.get("regrade_reply_object") if p["role"] == "oracle" else p.get("regrade_current")
    cur_pass = cur is True or (isinstance(cur, dict) and cur.get("passed")) or cur == "pass"
    if isinstance(cur, (list, tuple)):
        cur_pass = bool(cur and cur[0] is True)
    if rec:
        cls = "pass"
    elif cur_pass:
        cls = "harness (re-grades as pass with current checks)"
    else:
        cls = "model under this configuration"
    probe_rows.append({**p, "class": cls})
probe_counts = collections.Counter((r["role"], r["model"].split("/")[-1], r["class"]) for r in probe_rows)

# Attempts: durations, uncertain, output tokens vs bound, reservation vs cost
att = collections.defaultdict(lambda: {"n": 0, "secs": [], "uncertain": 0, "over_bound": 0,
                                       "out_tokens": [], "under_reserved": 0, "max_under_pct": 0.0})
for t in tickets.values():
    for a in t.get("attempts") or []:
        k = (a.get("role"), a.get("model", "").split("/")[-1])
        s = att[k]
        s["n"] += 1
        if a.get("status") == "uncertain":
            s["uncertain"] += 1
        if a.get("started_at") and a.get("finished_at"):
            s["secs"].append((ts(a["finished_at"]) - ts(a["started_at"])).total_seconds())
        u = a.get("usage") or {}
        out = u.get("output_tokens") or u.get("completion_tokens")
        if out:
            s["out_tokens"].append(out)
            eff = (a.get("effective_request") or {}).get("max_tokens") or a.get("output_bound")
            if eff and out > eff:
                s["over_bound"] += 1
        cost, res = a.get("cost_usd"), a.get("reservation_usd")
        if cost and res and cost > res:
            s["under_reserved"] += 1
            s["max_under_pct"] = max(s["max_under_pct"], round(100 * (cost - res) / res, 1))
att_rows = []
for (role, model), s in sorted(att.items()):
    att_rows.append({"role": role, "model": model, "attempts": s["n"], "uncertain": s["uncertain"],
                     "median_s": round(statistics.median(s["secs"]), 1) if s["secs"] else None,
                     "max_s": max(s["secs"]) if s["secs"] else None,
                     "output_over_max_tokens": s["over_bound"], "with_usage": len(s["out_tokens"]),
                     "max_output_tokens_seen": max(s["out_tokens"]) if s["out_tokens"] else None,
                     "cost_over_reservation": s["under_reserved"], "max_over_reservation_pct": s["max_under_pct"]})

# Structured output requested anywhere?
so_true = so_total = 0
for t in tickets.values():
    for a in t.get("attempts") or []:
        er = a.get("effective_request")
        if er is not None:
            so_total += 1
            so_true += bool(er.get("structured_output"))
for p in probes:
    pass  # probe effective_request checked in regrade_probes.json source files below
probe_so = [((pp.get("effective_request") or {}).get("structured_output")) for f in glob.glob(str(PILOT / "qualification-*.json"))
            for pp in json.load(open(f, encoding="utf-8")).get("probes") or []]

gemma = [r for r in live if r["role"] == "clerk" and "gemma" in r["model"]]
clerk_replies = {"gemma_clerk_replies": len(gemma),
                 "with_diff_git_header": sum(r["has_diff_git_header"] for r in gemma),
                 "bases_sha256": sum(r["bases_are_sha256"] for r in gemma),
                 "not_parseable": sum(r["parsed"] != "object" for r in gemma),
                 "first_at": min(r["updated"] for r in gemma),
                 "clerk_patches_with_CR": f'{sum(r["has_CR"] for r in live if r["role"] == "clerk")}/{sum(1 for r in live if r["role"] == "clerk")}',
                 "doctor_patches_with_CR": f'{sum(r["has_CR"] for r in live if r["role"] == "repair")}/{sum(1 for r in live if r["role"] == "repair")}'}
out = {
    "clerk_replies": clerk_replies,
    "runs": runs,
    "run_class_counts": collections.Counter(r["class"] for r in runs),
    "run_reason_counts": collections.Counter(f'{r["class"]}: {r["why"]}' for r in runs),
    "development_by_pair": {f"{k[0]} / {k[1]}": {**v, "classes": dict(v["classes"])} for k, v in pairs.items()},
    "probe_class_counts": {" | ".join(k): v for k, v in sorted(probe_counts.items())},
    "attempts": att_rows,
    "structured_output_requested": {"ticket_attempts": f"{so_true}/{so_total}",
                                    "probes": f"{sum(bool(x) for x in probe_so)}/{len(probe_so)}"},
}
(HERE / "audit_demo.json").write_text(json.dumps(out, indent=1, default=dict), encoding="utf-8")

print("RUNS", len(runs), dict(out["run_class_counts"]))
for k, v in sorted(out["run_reason_counts"].items(), key=lambda kv: -kv[1]):
    print(f"  {v:3d}  {k}")
print("\nDEVELOPMENT BY PAIR")
for k, v in out["development_by_pair"].items():
    print(f"  {k}: {v['intended']}/{v['runs']} intended, {v['first'][11:16]}-{v['last'][11:16]}  {v['classes']}")
print("\nPROBES", len(probe_rows))
for k, v in out["probe_class_counts"].items():
    print(f"  {v:3d}  {k}")
print("\nATTEMPTS")
for r in att_rows:
    print("  ", r)
print("\nSTRUCTURED OUTPUT REQUESTED", out["structured_output_requested"])
