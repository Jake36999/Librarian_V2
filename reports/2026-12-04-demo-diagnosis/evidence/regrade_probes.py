"""Re-grade every saved Clerk/Doctor qualification reply with the branch's checks at b20ff21,
with and without the hunk recount (fa95fdb), and the Oracle replies with grade_oracle.
No model calls. Usage: python regrade_probes.py"""
import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "src-b20ff21"
sys.path.insert(0, str(SRC / "src"))
sys.path.insert(0, str(SRC / "scripts"))
import work_ticket_trial as T  # noqa: E402
from resource_librarian.development import scope as S  # noqa: E402

PILOT = Path("G:/Librarian-work/work-ticket-pilot-20261204")


def grade_without_recount(text):
    real = S.recount_hunks
    S.recount_hunks = lambda patch: patch
    try:
        import resource_librarian.development.controller as C
        saved = getattr(C, "recount_hunks", None)
        if saved is not None:
            C.recount_hunks = lambda patch: patch
        return T.grade_clerk(text)
    finally:
        S.recount_hunks = real
        if saved is not None:
            C.recount_hunks = saved


rows = []
for f in sorted(glob.glob(str(PILOT / "qualification-*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    for p in d.get("probes") or []:
        text = p.get("response") or ""
        fmt = "patch_v1" if '"patch"' in text else ("whole_file" if '"content"' in text else "other")
        row = {"file": Path(f).name, "role": p["role"], "model": p.get("model"),
               "effort": (p.get("effective_request") or {}).get("reasoning_effort", ""),
               "repeat": p.get("repeat"), "recorded": p.get("passed"), "format": fmt}
        if p["role"] == "oracle":
            row["regrade_current"] = T.grade_oracle(text)
            row["regrade_reply_object"] = None
            try:
                from resource_librarian.work_service import reply_object
                value = reply_object(text)
                row["regrade_reply_object"] = T.grade_oracle(json.dumps(value))
            except Exception as exc:  # noqa: BLE001
                row["regrade_reply_object"] = f"refused: {type(exc).__name__}"
        elif fmt == "patch_v1":
            row["regrade_current"] = T.grade_clerk(text)
            row["regrade_no_recount"] = grade_without_recount(text)
        else:
            row["regrade_current"] = T.grade_doctor(text)
        rows.append(row)

out = HERE / "regrade_probes.json"
out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
for r in rows:
    print(r["file"][14:-13], r["role"][:6], r["model"].split("/")[-1][:24].ljust(24), r["effort"] or "-",
          r["format"][:8], "rec", r["recorded"], "now", r["regrade_current"],
          "| no-recount", r.get("regrade_no_recount", ""), "| reply_object", r.get("regrade_reply_object", ""))
