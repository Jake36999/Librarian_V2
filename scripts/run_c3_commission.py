"""Bounded C3 commissioned ingestion against the fixed DataManagement fixture.

The default is read-only preflight. Pass --execute only after the shared-ledger
reservation is clear. This creates a new scratch vault and never writes to the
source folder or the ACCEPT-02/shared intake queue.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

FOLDER = Path(r"E:\DataManagement\03-Retrieval-Routing-and-Graph-Query-Systems")
BASE = Path(os.environ.get("LIBRARIAN_C3_BASE", r"G:\Librarian-work\track-c-c3-run"))
LIBRARY = BASE / "library"
RUNTIME = Path(r"G:\Librarian-work\geo-runtime-g5\env\Scripts\python.exe")
LEDGER = Path(r"G:\Librarian-work\2026-11-28-budget-ledger.json")
POOL = "2026-11-28-tracks"
TOTAL_BUDGET = 15.0
RESERVE_USD = 0.25
MODEL = "google/gemma-4-26B-A4B-it"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def source_inventory() -> list[dict]:
    files = sorted(FOLDER.rglob("*.pdf"), key=lambda p: str(p).casefold())
    return [{"path": str(path), "bytes": path.stat().st_size,
             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} for path in files]


def reserve_app_run(ledger_tools, run_id: str) -> None:
    with ledger_tools.ledger_lock(LEDGER):
        ledger = ledger_tools.read_ledger(LEDGER, POOL, TOTAL_BUDGET)
        calls_spent = ledger_tools.pool_committed(ledger, POOL)
        app_committed = sum(
            float(row.get("spent_usd", row.get("reserved_usd", 0.0)))
            if row.get("status") == "completed" else float(row.get("reserved_usd", 0.0))
            for row in ledger.get("app_runs", [])
            if row.get("pool") == POOL and row.get("status") != "aborted_no_spend")
        if calls_spent + app_committed + RESERVE_USD > TOTAL_BUDGET:
            raise RuntimeError(
                f"budget preflight failed: calls=${calls_spent:.6f} + app_runs="
                f"${app_committed:.6f} + reserve=${RESERVE_USD:.2f} > ${TOTAL_BUDGET:.2f}")
        ledger.setdefault("app_runs", []).append({
            "run_id": run_id, "pool": POOL, "task_id": "track-c-c3-commissioned-ingestion",
            "agent": "track-c-runner", "status": "started", "reserved_usd": RESERVE_USD,
            "spent_usd": 0.0, "started_at": utc_now(), "model": MODEL,
            "summary_path": str(BASE / "summary.json"),
        })
        ledger_tools.atomic_json(LEDGER, ledger)


def settle_app_run(ledger_tools, run_id: str, spent: float, status: str) -> None:
    with ledger_tools.ledger_lock(LEDGER):
        ledger = ledger_tools.read_ledger(LEDGER, POOL, TOTAL_BUDGET)
        for row in ledger.get("app_runs", []):
            if row.get("run_id") == run_id:
                row.update(status=status, spent_usd=round(float(spent), 6),
                           finished_at=utc_now())
                break
        ledger_tools.atomic_json(LEDGER, ledger)


def step(summary: dict, name: str, out: dict, *, redact_commission: bool = False) -> dict:
    fields = ("status", "error", "refused", "detail", "accepted", "queued", "remaining",
              "outcome", "next", "started", "run", "items", "reserved", "handover")
    row = {key: out[key] for key in fields if key in out}
    for key in ("first_queue", "repeated_queue", "staging_rows", "ledger_queued_from_folders",
                "measured_library_is_separate", "manifest_digest_matches", "required_tools",
                "missing_tools", "pipeline_queue_step_remains_in_closure",
                "queued_from_folders", "staged_source_rows"):
        if key in out:
            row[key] = out[key]
    if redact_commission and "commission_ref" in out:
        row["commission_ref"] = out["commission_ref"]
    summary.setdefault("steps", []).append({"step": name, "at": utc_now(), **row})
    (BASE / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(name, json.dumps(row, default=str)[:700], flush=True)
    return out


def unwrap(response: dict) -> dict:
    out = response.get("result", response)
    if not isinstance(out, dict):
        raise RuntimeError(f"unexpected Core response: {type(out).__name__}")
    if out.get("error") or out.get("refused"):
        raise RuntimeError(f"Core refused: {out.get('refused') or out.get('error')}: "
                           f"{out.get('detail', '')}")
    return out


def require_pipeline_finished(run: dict, vault) -> dict:
    """Require both wrapper completion and a successful approval/batch start."""
    if run.get("status") != "finished":
        raise RuntimeError(f"commissioned pipeline did not finish: {run.get('status')}")
    from resource_librarian.workflows import RunStore
    events = RunStore(vault).events(str(run.get("run") or ""))
    begin = next((event for event in reversed(events)
                  if event.get("type") == "done" and event.get("action") == "ingestion_begin"), None)
    result = begin.get("result") if isinstance(begin, dict) else None
    if not isinstance(result, dict) or result.get("started") is not True or \
            result.get("approved") != 8 or not result.get("run") or \
            result.get("refused") or result.get("held"):
        raise RuntimeError(f"pipeline wrapper finished without approving and starting the batch: {result}")
    return result


def preflight() -> dict:
    if not FOLDER.is_dir():
        raise RuntimeError(f"fixed source folder is missing: {FOLDER}")
    inventory = source_inventory()
    if len(inventory) != 8:
        raise RuntimeError(f"expected 8 fixed PDFs; found {len(inventory)}")
    if LIBRARY.exists():
        raise RuntimeError(f"scratch library already exists: {LIBRARY}")
    if not RUNTIME.is_file():
        raise RuntimeError(f"G5 Geo-Grapher runtime is missing: {RUNTIME}")
    from delegate_deepinfra import ledger_lock, pool_committed, read_ledger
    with ledger_lock(LEDGER):
        ledger = read_ledger(LEDGER, POOL, TOTAL_BUDGET)
        calls = pool_committed(ledger, POOL)
        apps = sum(float(row.get("spent_usd", row.get("reserved_usd", 0.0)))
                    if row.get("status") == "completed" else float(row.get("reserved_usd", 0.0))
                    for row in ledger.get("app_runs", [])
                    if row.get("pool") == POOL and row.get("status") != "aborted_no_spend")
    if calls + apps + RESERVE_USD > TOTAL_BUDGET:
        raise RuntimeError(f"ledger preflight failed: calls=${calls:.6f} + app_runs=${apps:.6f} "
                           f"+ C3 reserve=${RESERVE_USD:.2f} > ${TOTAL_BUDGET:.2f}")
    return {"pdf_count": len(inventory), "source_inventory": inventory,
            "calls_committed_usd": calls, "app_runs_committed_usd": apps,
            "c3_reserve_usd": RESERVE_USD, "pool_budget_usd": TOTAL_BUDGET,
            "remaining_after_reserve_usd": round(TOTAL_BUDGET - calls - apps - RESERVE_USD, 6)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="run after printing safe preflight")
    parser.add_argument("--prepare-only", action="store_true",
                        help="prepare an isolated library and prove the 8-row queue and grant; no pipeline")
    args = parser.parse_args()
    check = preflight()
    print("preflight", json.dumps({k: v for k, v in check.items() if k != "source_inventory"}, indent=2))
    if not args.execute and not args.prepare_only:
        print("dry preflight only; no vault created and no model call made")
        return

    from delegate_deepinfra import atomic_json
    import delegate_deepinfra as ledger_tools
    from resource_librarian import tools as _registered_tools  # noqa: F401
    from resource_librarian import usage_log
    from resource_librarian.app import App
    from resource_librarian.call_log import CallLog
    from resource_librarian.commissions import CommissionStore, inputs_digest
    from resource_librarian.folder_sources import SOURCE_PURPOSES
    from resource_librarian.init import init
    from resource_librarian.keys import KeyStore
    from resource_librarian.registry import Context
    from resource_librarian.staging import StagingStore
    from resource_librarian.tickets import TicketStore
    from resource_librarian.vault import Vault, render_config

    if args.execute:
        # Load the key into this process only. Never include it in output or artifacts.
        for line in (Path.home() / ".config" / "resource-librarian" / ".env").read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DEEPINFRA_API_KEY="):
                os.environ["DEEPINFRA_API_KEY"] = line.split("=", 1)[1].strip().strip('"').strip("'")
                break
        if not os.environ.get("DEEPINFRA_API_KEY"):
            raise RuntimeError("DEEPINFRA_API_KEY is unavailable")

    BASE.mkdir(parents=True, exist_ok=False)
    scratch_temp = BASE / "tmp"
    scratch_temp.mkdir()
    os.environ["TMP"] = str(scratch_temp)
    os.environ["TEMP"] = str(scratch_temp)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-c3-" + secrets.token_hex(3)
    if args.execute:
        reserve_app_run(ledger_tools, run_id)
    summary = {"run_id": run_id, "source_folder": str(FOLDER), "source_inventory_before": check["source_inventory"],
               "commission_secret_recorded": False, "tier0_turns": None, "tier0_model_tokens": None,
               "measurement_kind": "scripted_core_phases", "logical_phases_started": 0, "steps": [],
               "preflight_only": bool(args.prepare_only)}
    vault = Vault(LIBRARY)
    app = None
    status = "preflight_only" if args.prepare_only else "failed"
    capability = ""
    started = time.monotonic()
    try:
        init(vault.root, name="Track C3 Commission Measurement")
        config = vault.config()
        config["clerk"] = {"provider": "deepinfra", "model": MODEL}
        config["scribe"] = {"provider": "deepinfra", "model": MODEL}
        config.setdefault("budget", {})["ceiling_usd"] = RESERVE_USD
        config.setdefault("promotion", {})["mode"] = "agent"
        config.setdefault("folders", {})["production_drafting"] = True
        vault.config_path.write_text(render_config(config), encoding="utf-8")
        vault.set_setting("promotion", "mode", "agent")
        (vault.librarian / "geographer.json").write_text(json.dumps(
            {"enabled": True, "command": [str(RUNTIME), "-I", "-m", "geographer"],
             "wheel_version": "0.2.0"}), encoding="utf-8")
        app = App(vault, coordinate=True, keys=KeyStore(use_keyring=False))
        app.set_mode("auto")

        opened = unwrap(app.person_call("open_session", {"purpose": "apply"}))
        session = str(opened["opened"])
        step(summary, "person opened apply session", {"session": session})

        step(summary, "person surveyed fixed folder",
             unwrap(app.person_call("folder_survey", {"path": str(FOLDER)}, session)))
        cards = unwrap(app.person_call("folder_overview", {}, session)).get("cards", [])
        for card in cards:
            if card.get("status") == "accepted" or card.get("inherited"):
                continue
            purpose = card.get("suggested_purpose")
            if purpose not in SOURCE_PURPOSES:
                purpose = "third-party"
            accepted_card = app.person_call("folder_accept", {
                "id": card["id"], "folder_fingerprint": card["folder_fingerprint"],
                "purpose": purpose, "graph": card.get("suggested_graph") or "m5-third-party-papers"},
                session)
            step(summary, f"person accepted folder {card.get('path', '')}", unwrap(accepted_card))

        inputs = {"path": str(FOLDER), "limit": 20,
                  "approve_folder_drafts": True, "start_batch": True}
        grant = unwrap(app.person_call("grant_commission", {
            "process": "ingest-folder", "inputs": inputs,
            "permitted_decisions": ["folder_decision", "approve_folder_drafts",
                                    "approve_staged_sources", "start_batch", "accept_sources"],
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
            "step_budget": 100, "spend_ceiling_usd": RESERVE_USD,
            "caller_kind": "mcp", "caller_label": "C3 tier-0 test harness",
            "folder_root": str(FOLDER)}, session))
        capability = str(grant["commission_id"])
        grant_info = {key: value for key, value in grant.items() if key != "commission_id"}
        summary["commission_ref"] = grant.get("commission_ref", "")
        summary["manifest_digest"] = grant.get("manifest_digest", "")
        summary["commission_secret_recorded"] = False
        step(summary, "person granted commission (capability redacted)", grant_info,
             redact_commission=True)

        required_tools = {"run_pipeline", "folder_queue_accepted", "folder_queue_sources",
                          "ingest", "ingestion_ledger", "process_approved", "staging_decide",
                          "commission_question", "commission_answer"}
        missing_tools = sorted(required_tools - set(grant.get("allowed_tools") or []))
        if missing_tools:
            raise RuntimeError(f"commission closure is missing required tools: {missing_tools}")
        commissioned_ctx = Context(tier="contribute", vault=vault, session=session, extras={
            "caller_kind": "mcp", "commission_id": capability})
        pinned = CommissionStore(vault).authorize(
            commissioned_ctx, tool="run_pipeline", process="ingest-folder",
            inputs_digest=inputs_digest(inputs))
        CommissionStore(vault).authorize(
            commissioned_ctx, tool="commission_answer", decision="accept_sources")
        step(summary, "preflight verified exact pipeline and answer grant", {
            "manifest_digest_matches": pinned["manifest_digest"] == grant["manifest_digest"],
            "required_tools": sorted(required_tools), "missing_tools": missing_tools})

        if args.prepare_only:
            # A separate probe library verifies the no-model queue contract and
            # idempotency. The measured library is never pre-queued: its own
            # commissioned pipeline must create the 8 rows.
            queued = unwrap(app.person_call("folder_queue_accepted", {
                "root": str(FOLDER), "limit": 20}, session))
            repeated = unwrap(app.person_call("folder_queue_accepted", {
                "root": str(FOLDER), "limit": 20}, session))
            queue_rows = [item for item in StagingStore(vault).items("source", "queued")
                          if item.get("ref") and Path(str(item["ref"])).resolve().is_relative_to(FOLDER.resolve())]
            ledger_after_probe = unwrap(app.person_call("ingestion_ledger", {
                "root": str(FOLDER)}, session))
            queued_from_folders = int((ledger_after_probe.get("documents") or {}).get(
                "queued_from_folders", 0))
            if (int(queued.get("queued", 0)) != 8 or int(repeated.get("queued", 0)) != 0
                    or len(queue_rows) != 8 or queued_from_folders != 8):
                raise RuntimeError(
                    "probe queue preflight failed: expected 8 rows once and no duplicates; "
                    f"first={queued.get('queued')}, repeated={repeated.get('queued')}, "
                    f"staging_rows={len(queue_rows)}, ledger={queued_from_folders}")
            step(summary, "probe verified person queue and idempotent repeat", {
                "first_queue": queued.get("queued"), "repeated_queue": repeated.get("queued"),
                "staging_rows": len(queue_rows), "ledger_queued_from_folders": queued_from_folders,
                "measured_library_is_separate": True})
            preflight_spend = usage_log.spent_usd(vault)
            preflight_calls = usage_log.UsageLog(vault).summary()
            if preflight_spend or preflight_calls:
                raise RuntimeError("prepare-only preflight unexpectedly made a model call")
            summary["prepare_only_model_spend_usd"] = preflight_spend
            summary["prepare_only_model_calls"] = preflight_calls
        else:
            ledger_before_run = unwrap(app.person_call("ingestion_ledger", {
                "root": str(FOLDER)}, session))
            queued_before_run = int((ledger_before_run.get("documents") or {}).get(
                "queued_from_folders", 0))
            preexisting_rows = [item for item in StagingStore(vault).items("source")
                                if item.get("ref") and Path(str(item["ref"])).resolve().is_relative_to(FOLDER.resolve())]
            if queued_before_run != 0 or preexisting_rows:
                raise RuntimeError(
                    "measured library is not fresh: expected zero queued/staged rows before pipeline; "
                    f"ledger={queued_before_run}, staging_rows={len(preexisting_rows)}")
            step(summary, "measured library confirmed empty before pipeline", {
                "queued_from_folders": queued_before_run, "staged_source_rows": len(preexisting_rows)})

            # Scripted phase one; no external Tier-0 model is invoked.
            summary["logical_phases_started"] = 1
            run = unwrap(app.mcp_call("run_pipeline", {"name": "ingest-folder", "inputs": inputs,
                                                          "commission_id": capability}, session=session,
                                      tier="contribute"))
            batch_start = require_pipeline_finished(run, vault)
            step(summary, "tier-0 turn 1: commissioned ingest-folder", run)
            batch_result = unwrap(app.person_call("batch_status", {"run": batch_start["run"]}, session))
            if batch_result.get("status") != "finished" or batch_result.get("processed") != 8:
                raise RuntimeError(f"commissioned batch did not finish all 8 sources: {batch_result}")
            step(summary, "commissioned batch read and completed all eight sources", {
                "run": batch_start["run"], "status": batch_result.get("status"),
                "processed": batch_result.get("processed"), "items": batch_result.get("items", [])})
            ledger_after_pipeline = unwrap(app.person_call("ingestion_ledger", {
                "root": str(FOLDER)}, session))
            queued_by_pipeline = int((ledger_after_pipeline.get("documents") or {}).get(
                "queued_from_folders", 0))
            pipeline_rows = [item for item in StagingStore(vault).items("source")
                             if (item.get("ref") or item.get("file_original") or item.get("file"))
                             and Path(str(item.get("ref") or item.get("file_original") or
                                          item.get("file"))).resolve().is_relative_to(FOLDER.resolve())]
            if queued_by_pipeline != 8 or len(pipeline_rows) != 8:
                raise RuntimeError(
                    "commissioned pipeline did not account for exactly 8 source rows; "
                    f"ledger={queued_by_pipeline}, staging_rows={len(pipeline_rows)}")
            not_ready = [item["id"] for item in pipeline_rows
                         if item.get("status") not in ("enriched", "partial")]
            if not_ready:
                raise RuntimeError(f"sources are not ready for the consolidated question: {not_ready}")
            step(summary, "commissioned pipeline verified its own eight queued sources", {
                "queued_from_folders": queued_by_pipeline, "source_rows": len(pipeline_rows)})

            # Scripted phase two; count entry rather than assigning observed model turns.
            summary["logical_phases_started"] = 2
            question = unwrap(app.mcp_call("commission_question", {
                "commission_id": capability}, session=session, tier="contribute"))
            eligible = [str(item["id"]) for item in question.get("items", [])]
            held = [str(item["id"]) for item in question.get("reserved", [])]
            step(summary, "tier-0 turn 2: consolidated question", question)
            summary["eligible_ids"] = eligible
            summary["reserved_ids"] = held
            if question.get("status") == "no_delegable_decisions" or not eligible \
                    or not question.get("question_id"):
                status = "incomplete"
                summary["accepted_ids"] = []
                summary["deferred_ids"] = []
                summary["handover_status"] = "not_handed_over"
                step(summary, "commissioned handover withheld: no eligible decision packet", {
                    "status": "incomplete", "reason": "no_delegable_decisions",
                    "items": eligible, "reserved": held})
                revoke = unwrap(app.person_call("revoke_commission", {
                    "commission_id": capability,
                    "reason": "C3 incomplete: no delegable accepted-source packet"}, session))
                step(summary, "person revoked incomplete C3 commission", revoke,
                     redact_commission=True)
            else:
                answered = unwrap(app.mcp_call("commission_answer", {
                    "commission_id": capability,
                    "question_id": question["question_id"], "accept_ids": eligible,
                    "defer_ids": []}, session=session, tier="contribute"))
                step(summary, "tier-0 turn 2: consolidated answer and handover", answered)
                summary["accepted_ids"] = answered.get("accepted", [])
                summary["deferred_ids"] = answered.get("deferred", [])
                summary["handover_status"] = (answered.get("handover") or {}).get("status", "")
                status = "incomplete"
            capability = ""
            summary["ledger"] = unwrap(app.person_call("ingestion_ledger", {"root": str(FOLDER)}, session))
            summary["tickets"] = [{k: item.get(k) for k in ("class", "scope", "title", "owner")}
                                   for item in TicketStore(vault).all(open_only=True)]
            accepted_count = len(summary["accepted_ids"])
            indexed_accepted = int((summary["ledger"].get("sources") or {}).get("accepted", 0))
            status = ("completed" if summary["handover_status"] == "completed"
                      and accepted_count == 8 and indexed_accepted == 8 else "incomplete")
        summary["source_inventory_after"] = source_inventory()
        if summary["source_inventory_before"] != summary["source_inventory_after"]:
            raise RuntimeError("the fixed source folder changed during the run")
    finally:
        summary["elapsed_seconds"] = round(time.monotonic() - started, 2)
        summary["calls_into_core"] = CallLog(vault).summary()
        summary["spend_usd"] = round(usage_log.spent_usd(vault), 6)
        summary["model_calls"] = usage_log.UsageLog(vault).summary()
        summary["commission_secret_recorded"] = False
        capability = ""
        if args.execute:
            settle_app_run(ledger_tools, run_id, summary["spend_usd"], status)
        (BASE / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
        if app is not None:
            app.close_runtime()
    if status == "preflight_only":
        print("prepared", json.dumps({k: summary.get(k) for k in
              ("preflight_only", "prepare_only_model_spend_usd", "prepare_only_model_calls",
               "source_inventory_after")}))
        return
    if status != "completed":
        raise RuntimeError(f"C3 run ended with status {status}; see {BASE / 'summary.json'}")
    print("done", json.dumps({k: summary.get(k) for k in
                               ("tier0_turns", "logical_phases_started", "measurement_kind", "accepted_ids", "handover_status", "spend_usd",
                                "elapsed_seconds")}))


if __name__ == "__main__":
    main()
