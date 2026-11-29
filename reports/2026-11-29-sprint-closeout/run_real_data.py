"""M5 acceptance run: ingest the fixed test folder into a fresh library, end to end.

The folder: E:\\DataManagement\\03-Retrieval-Routing-and-Graph-Query-Systems (8 PDFs).
The library: a new one under G:\\Librarian-work\\m5-acceptance, never an existing vault.
Geo-Grapher: the wheel built from feat/per-library-service (0dcfb9a) in a separate runtime.
Models: DeepInfra, the key loaded into this process only, never printed.
The person-only steps (folder acceptance, approval into the batch, starting it, acceptance) are run
here as the person, in this throwaway library (Owner, 27 November: "Run it").
Prints and saves a JSON summary; no source content.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, r"G:\Librarian-work\sprint-closeout-2026-11-29\src")
for line in Path(r"D:\Resource-Library\.utility\.env").read_text(encoding="utf-8").splitlines():
    if line.strip().startswith("DEEPINFRA_API_KEY="):
        os.environ["DEEPINFRA_API_KEY"] = line.split("=", 1)[1].strip().strip('"').strip("'")
        break

from resource_librarian import tools  # noqa: E402,F401
from resource_librarian.app import App  # noqa: E402
from resource_librarian.call_log import CallLog  # noqa: E402
from resource_librarian.init import init  # noqa: E402
from resource_librarian.keys import KeyStore  # noqa: E402
from resource_librarian import usage_log  # noqa: E402
from resource_librarian.vault import Vault, render_config  # noqa: E402
from resource_librarian.tickets import TicketStore  # noqa: E402
from resource_librarian.folder_sources import SOURCE_PURPOSES  # noqa: E402

FOLDER = r"E:\DataManagement\03-Retrieval-Routing-and-Graph-Query-Systems"
BASE = Path(r"G:\Librarian-work\sprint-closeout-real-data-qualified")
RUNTIME = r"G:\Librarian-work\sprint-closeout-geo-runtime\Scripts\python.exe"
MODEL = "google/gemma-4-26B-A4B-it"
summary: dict = {"folder": FOLDER, "steps": [], "orchestration":"scripted Core acceptance; no native Tier-0 turn/token measurement or real-data browser proof"}


def save():
    (BASE / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")


def step(name, out):
    keep = {k: out.get(k) for k in ("status", "error", "refused", "detail", "accepted", "queued",
                                    "remaining", "outcome", "next", "started", "run", "failed", "held", "drafted") if isinstance(out, dict) and k in out}
    summary["steps"].append({"step": name, "at": time.strftime("%H:%M:%S"), **keep})
    print(name, json.dumps(keep, default=str)[:400], flush=True)
    save()
    return out


library = BASE / "library"
if library.exists():
    raise SystemExit("the test library already exists; remove it for a fresh run")
vault = Vault(library)
init(vault.root, name="M5 Acceptance")
config = vault.config()
config["clerk"] = {"provider": "deepinfra", "model": MODEL}
config["scribe"] = {"provider": "deepinfra", "model": MODEL}
config.setdefault("budget", {})["ceiling_usd"] = 0.50         # bounded closeout acceptance spend
config.setdefault("promotion", {})["mode"] = "agent"
config.setdefault("folders", {})["production_drafting"] = True
vault.config_path.write_text(render_config(config))
(vault.librarian / "geographer.json").write_text(json.dumps(
    {"enabled": True, "command": [RUNTIME, "-I", "-m", "geographer"], "wheel_version": "0.2.0"}))

app = App(vault, coordinate=True, keys=KeyStore(use_keyring=False))
app.set_mode("auto")
started = time.monotonic()
try:
    def call(name, arguments):
        return app.person_call(name, arguments, actor={"kind":"agent", "name":"Codex sprint closeout"})
    step("survey", call("folder_survey", {"path": FOLDER}))
    cards = call("folder_overview", {})["cards"]
    summary["cards"] = [{"path": c["path"], "suggested": c.get("suggested_purpose"), "status": c.get("status"), "inherited": c.get("inherited")} for c in cards]
    print("cards", summary["cards"], flush=True)
    step("folder-draft", call("folder_draft_pending", {"root": FOLDER, "approve_spend": True}))
    step("folder-policy", call("folder_accept_policy", {"root": FOLDER}))
    step("ingest-folder", call("run_pipeline", {"name": "ingest-folder", "inputs": {"path": FOLDER, "limit": 20}}))
    staged = [i["id"] for i in call("staging_list", {"kind": "source", "status": "staged", "limit": 50})["items"]]
    summary["staged"] = len(staged)
    if staged:
        step("approve", call("staging_decide", {"item_ids": staged, "decision": "approve",
                                                "reason": "M5 acceptance run"}))
    step("process_approved", call("process_approved", {}))
    for _ in range(360):                                         # up to an hour
        status = call("batch_status", {})
        pending = call("staging_list", {"kind":"source", "status":"approved", "limit":50})["items"]
        active = call("staging_list", {"kind":"source", "status":"processing", "limit":50})["items"]
        if not pending and not active:
            break
        time.sleep(10)
    summary["batch"] = {k: status.get(k) for k in ("waiting", "running", "status")}
    read = [i["id"] for kind in ("enriched", "partial")
            for i in call("staging_list", {"kind": "source", "status": kind, "limit": 50})["items"]]
    summary["read"] = len(read)
    for item_id in read:
        step(f"accept {item_id}", call("staging_decide", {"item_ids": [item_id], "decision": "accept",
                                                          "reason": "M5 acceptance run"}))
    summary["ledger"] = call("ingestion_ledger", {"root": FOLDER})
    linked = []
    for note in sorted((vault.root / "Sources").rglob("*.md")):
        text = note.read_text(encoding="utf-8")
        linked.append({"note": note.stem, "graph_paper": next((l.split(":", 1)[1].strip().strip('"') for l in
                                                               text.splitlines() if l.startswith("graph_paper:")), "")})
    summary["notes"] = linked
    summary["tickets"] = [{k: t.get(k) for k in ("class", "scope", "title", "owner")} for t in
                          TicketStore(vault).all(open_only=True)]
finally:
    summary["seconds"] = round(time.monotonic() - started)
    summary["calls_into_core"] = CallLog(vault).summary()
    summary["spend_usd"] = round(usage_log.spent_usd(vault), 4)
    summary["model_calls"] = usage_log.UsageLog(vault).summary()
    save()
    app.close_runtime()
print("done", json.dumps({k: summary.get(k) for k in ("staged", "read", "spend_usd", "seconds")}))
