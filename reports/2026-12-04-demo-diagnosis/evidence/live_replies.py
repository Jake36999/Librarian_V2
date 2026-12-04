"""Every development-ticket worker/Doctor reply in the pilot, with features that separate a
model's diff errors from contract/environment problems. No model calls."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "src-b20ff21" / "src"))
from resource_librarian.work_service import reply_object  # noqa: E402
from resource_librarian.development.scope import parse_diff, recount_hunks  # noqa: E402

PILOT = Path("G:/Librarian-work/work-ticket-pilot-20261204/vault/.librarian/work")
tickets = {}
for line in open(PILOT / "events.jsonl", encoding="utf-8"):
    for e in json.loads(line)["events"]:
        t = e.get("ticket")
        if t:
            tickets[t["id"]] = t

rows = []
for tid, t in tickets.items():
    kind = (t.get("spec") or {}).get("profile") or (t.get("spec") or {}).get("kind") or ""
    for a in t.get("attempts") or []:
        if a.get("role") not in ("clerk", "repair"):
            continue
        ref = str(a.get("response_ref") or "")
        path = PILOT / "private" / (ref.split(":", 1)[-1] + ".json")
        text = ""
        if path.is_file():
            text = (json.load(open(path, encoding="utf-8")) or {}).get("text") or ""
        try:
            obj = reply_object(text)
            parsed = "object"
        except Exception as exc:  # noqa: BLE001
            obj, parsed = None, f"refused:{type(exc).__name__}:{str(exc)[:60]}"
        patch = obj.get("patch", "") if isinstance(obj, dict) else ""
        bases = obj.get("bases") if isinstance(obj, dict) else None
        base_ok = isinstance(bases, dict) and all(re.fullmatch(r"[0-9a-f]{64}", str(v)) for v in bases.values())
        try:
            files = parse_diff(recount_hunks(patch)) if patch else None
            scope = sorted(files) if isinstance(files, dict) else type(files).__name__
        except Exception as exc:  # noqa: BLE001
            scope = f"parse_error:{str(exc)[:50]}"
        rows.append({
            "ticket": tid, "status": t.get("status"), "outcome": t.get("outcome"),
            "updated": t.get("updated_at"), "role": a["role"], "model": a.get("model"),
            "attempt_status": a.get("status"), "failure": str(a.get("failure") or "")[:160],
            "cost_usd": a.get("cost_usd"), "output_bound": a.get("output_bound"),
            "reply_chars": len(text), "fenced": text.strip().startswith("```"), "parsed": parsed,
            "has_diff_git_header": "diff --git" in patch, "has_CR": "\r" in patch,
            "bases_are_sha256": base_ok, "hunk_header_without_ranges": bool(re.search(r"^@@\s*$", patch, re.M)),
            "scope_files": scope,
        })

rows.sort(key=lambda r: r["updated"] or "")
(HERE / "live_replies.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
for r in rows:
    print((r["updated"] or "")[11:16], r["role"][:6], r["model"].split("/")[-1][:18].ljust(18), r["attempt_status"][:9],
          "chars", r["reply_chars"], "fence" if r["fenced"] else "", r["parsed"][:30],
          "hdr" if r["has_diff_git_header"] else "NOHDR", "CR" if r["has_CR"] else "",
          "sha" if r["bases_are_sha256"] else "BADBASE", "NORANGE" if r["hunk_header_without_ranges"] else "",
          "|", str(r["scope_files"])[:50], "|", r["failure"][:70])
