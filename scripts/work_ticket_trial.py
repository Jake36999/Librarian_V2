"""Isolated, explicitly budgeted Core-routed work qualification.

Uses existing credentials without copying them; all assignments and evidence go
to the supplied pilot directory. Never changes a registered production library.
"""
from __future__ import annotations

import argparse
import ast
import copy
import json
import os
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from resource_librarian.app import App
from resource_librarian.init import init
from resource_librarian.keys import KeyStore, config_dir
from resource_librarian.model_invocation import InvocationPayload, InvocationScope, TaskContract
from resource_librarian.registry import Context
from resource_librarian.vault import Vault, render_config
from resource_librarian.work_ledger import canonical
from resource_librarian.work_service import WorkService
from resource_librarian.work_context import Artifacts
from resource_librarian.work_qualification import CONTRACT


# The work-role probes and graders live in the Core (work_qualification), where the Doctor's
# role_requalify action uses them too; the names stay importable from here.
from resource_librarian.work_qualification import (  # noqa: E402,F401
    CLERK_BASE, CLERK_FORMAT, DOCTOR_PROMPT, EXPECTED_ORACLE, ORACLE_PROMPT, PROBED,
    clerk_prompt, diagnose_oracle, grade_clerk, grade_doctor, grade_oracle, run_probe)


def probe_efforts(role: str, configured_effort: dict) -> tuple[str, ...]:
    """Probe a role only at the effort it will run at. Every recorded L2 failure makes the
    Core mark the route experimental, so a side experiment at another effort (the earlier
    effort-none runs, graded on the adapter's effort mapping rather than the answer) must
    not be recorded against the route. The effort mapping is still kept in each probe's
    effective_request."""
    return (configured_effort.get(role, ""),)


def probe_reply_format(role: str, route: dict, config: dict):
    """The same decision WorkService.call makes, so a model is qualified in the format the work
    will use (the Clerk and Doctor failures of the pilot were format failures)."""
    from resource_librarian.reply_format import reply_format_for
    return reply_format_for(role, route, config)


def assign_from_reports(app, pilot: Path, configured_effort: dict) -> dict:
    """Assign, in this pilot only, every role whose recorded evidence meets the Core's rule.

    Oracle, Doctor and Clerk (development worker): a passing L1 screen (the Core's profile guard requires one for every
    role) and three passing work-role probes at the role's configured effort (the rule
    work_qualification.require enforces before every use). Contributors: a passing L1.
    The Lead is chosen with set_lead; every other role with set_role_route. Evidence from
    every report in the pilot counts, and the Core's derived status must be screened or better."""
    l1, probes = {}, {}
    # Newest report first: a model qualified later for a role replaces the earlier choice.
    for path in sorted(pilot.glob("qualification-*.json"), reverse=True):
        report = json.loads(path.read_text(encoding="utf-8"))
        for row in report.get("l1", []):
            l1.setdefault((row["role"], row["model"]), row["result"]["run"]["outcome"] == "pass")
        for row in report.get("probes", []):
            if row["configured_effort"] == configured_effort.get(row["role"], ""):
                probes.setdefault((row["role"], row["model"]), []).append(row["passed"])
    def core_screened(role, model):
        # The Core's own verdict decides: any recorded failed run makes a route experimental,
        # whatever an older report says (gpt-oss-120b, 2026-12-04).
        from resource_librarian.hosts import QUALIFICATION_STATES
        q = app.qualifications.get("preset-deepinfra", model, role)
        return bool(q) and QUALIFICATION_STATES.index(q.status) >= QUALIFICATION_STATES.index("screened")
    chosen = {}
    for (role, model), passes in probes.items():
        # The Core's profile guard also requires a passing L1 screen for every role.
        if (role in PROBED and len(passes) >= 3 and all(passes) and l1.get((role, model))
                and core_screened(role, model)):
            chosen.setdefault(role, model)
    for (role, model), passed in l1.items():
        if role not in PROBED and passed and core_screened(role, model):
            chosen.setdefault(role, model)
    # The Lead is not assigned here: selecting a Lead without the lead qualification suite
    # needs the person's own override (a host_model_override checkpoint). It is reported.
    lead = chosen.pop("lead", None)
    warnings = []
    for role, model in chosen.items():
        assigned = app.set_role_route(role, {"host_id": "preset-deepinfra", "model": model})
        # A route whose recorded runs are slow against the role's timeout is a warning, never a block (H2).
        warnings += (assigned or {}).get("warnings") or [] if isinstance(assigned, dict) else []
    for warning in warnings:
        print("WARNING:", json.dumps(warning), flush=True)
    if lead:
        chosen["lead_needs_person_override"] = lead
    if warnings:
        chosen["warnings"] = warnings
    return chosen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", required=True, type=Path)
    parser.add_argument("--budget-usd", required=True, type=float)
    parser.add_argument("--confirm-spend", action="store_true")
    parser.add_argument("--roles", choices=("all", "oracle", "repair", "clerk"), default="all")
    parser.add_argument("--repair-model", default="ByteDance/Seed-2.0-code",
                        help="the Doctor candidate; repair rounds answer in patch_v1, so it is probed as the Clerk is")
    parser.add_argument("--clerk-model", default="google/gemma-4-26B-A4B-it",
                        help="the development worker candidate, probed with patch_v1 repairs")
    parser.add_argument("--oracle-model", default="zai-org/GLM-5.3",
                        help="the Oracle candidate (the Owner's fallback is Qwen/Qwen3.5-397B-A17B)")
    parser.add_argument("--assign-only", action="store_true",
                        help="make no model calls; assign from the evidence already recorded in this pilot")
    parser.add_argument("--add", action="store_true",
                        help="add evidence to an existing pilot; earlier evidence is kept, never overwritten")
    args = parser.parse_args()
    if args.assign_only:
        args.add = True
    elif not args.confirm_spend or not 0 < args.budget_usd <= 2:
        parser.error("qualification requires --confirm-spend and a positive budget no greater than $2")
    original_config = config_dir()
    keys = KeyStore()
    if not os.environ.get("DEEPINFRA_API_KEY"):
        print("No configured DeepInfra credential; no calls made.")
        return 2
    pilot = args.pilot.resolve()
    private_config = pilot / "config"
    if (pilot / "vault").exists() and not args.add:
        parser.error("use a fresh pilot directory, or --add to add evidence to this one")
    if not (pilot / "vault").exists():
        private_config.mkdir(parents=True)
        for filename in ("hosts.json", "model-profiles.json"):
            path = original_config / filename
            if path.exists():
                shutil.copyfile(path, private_config / filename)
    os.environ["LIBRARIAN_CONFIG_DIR"] = str(private_config)
    if not (pilot / "vault").exists():
        init(pilot / "vault", name="Work ticket qualification pilot")
    vault = Vault(pilot / "vault")
    from datetime import datetime, timezone
    report_path = pilot / ("qualification-" + args.roles + "-" +
                           datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
    config = vault.config()
    config["reasoning"] = {"oracle": "high"}
    if not args.assign_only:
        # The pilot's ceiling backs this invocation's cap (cumulative spend plus the cap).
        from resource_librarian.usage_log import UsageLog
        config.setdefault("budget", {})["ceiling_usd"] = round(UsageLog(vault).spent() + args.budget_usd, 4)
    vault.config_path.write_text(render_config(config), encoding="utf-8")
    report = {"kind": "work-ticket-qualification", "budget_usd": args.budget_usd, "l1": [], "probes": [],
              "assignments": {}, "oracle_model": args.oracle_model}
    app = App(vault, keys=keys, coordinate=True)
    assignments = {"lead": "deepseek-ai/DeepSeek-V4.1-Flash",
                   "research_helper": "google/gemma-4-26B-A4B-it",
                   "clerk": args.clerk_model,
                   "oracle": args.oracle_model, "repair": args.repair_model}
    configured_effort = {"oracle": config["reasoning"]["oracle"], "repair": "", "clerk": ""}
    spent_before = app.usage_log.spent()
    selected_roles = ("oracle", "repair") if args.roles == "all" else (args.roles,)
    if args.assign_only:
        try:
            report["assignments"] = assign_from_reports(app, pilot, configured_effort)
            report["passed"] = all(role in report["assignments"] for role in assignments if role != "lead")
            print("assigned:", report["assignments"], flush=True)
            return 0 if report["passed"] else 1
        finally:
            report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
            app.close_runtime()
    try:
        for role, model in assignments.items():
            if args.roles != "all" and role not in selected_roles:
                continue
            print("Core qualification:", role, model, flush=True)
            app.run_qualification("preset-deepinfra", model, role, level="L0")
            result = app.run_qualification("preset-deepinfra", model, role, level="L1", confirm_spend=True)
            report["l1"].append({"role": role, "model": model, "result": result})
            report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
            if app.usage_log.spent() - spent_before >= args.budget_usd:
                raise RuntimeError("qualification budget exhausted")

        for role in selected_roles:
            model = assignments[role]
            route = {"host_id": "preset-deepinfra", "provider": "preset-deepinfra", "model": model}
            provider = app._provider_for(route)
            for effort in probe_efforts(role, configured_effort):
                if effort:
                    from resource_librarian.app import _with_reasoning_effort
                    selected = _with_reasoning_effort(provider, effort)
                else:
                    selected = provider
                for repeat in range(3):
                    if app.usage_log.spent() - spent_before + .15 > args.budget_usd:
                        raise RuntimeError("insufficient budget for the next qualification reservation")
                    print("Nontrivial probe:", role, effort or "default", repeat + 1, flush=True)
                    # One probe through the Core (work_qualification.run_probe): the reply format the
                    # work will use, graded, and recorded as an L2 run with scenario CONTRACT.
                    measured = run_probe(app, role, model, repeat + 1, effort=effort, provider=selected)
                    report["probes"].append(measured)
                    report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        report["assignments"] = assign_from_reports(app, pilot, configured_effort)
        report["passed"] = all(role in report["assignments"] for role in selected_roles)
        report["spent_usd"] = app.usage_log.spent() - spent_before
        return 0 if report["passed"] else 1
    except Exception as exc:
        report["error"] = type(exc).__name__ + ": " + str(exc)[:500]
        report["passed"] = False
        report["spent_usd"] = app.usage_log.spent() - spent_before
        print("Qualification stopped:", report["error"], flush=True)
        return 1
    finally:
        report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        app.close_runtime()


if __name__ == "__main__":
    raise SystemExit(main())
