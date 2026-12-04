"""Live acceptance demonstrations for work tickets, in an isolated pilot (Phase 4).

Runs through the Core's own WorkService as the person, against the role routes the
pilot's qualification assigned (scripts/work_ticket_trial.py). Every run writes a
receipt under <pilot>/demos/. Spending is capped per invocation and per ticket; the
script never touches a registered library or the person's own repositories (the
development repository is created fresh under the pilot).

  research      one six-source research ticket (real Librarian and Geo Grapher files,
                one of them git-ignored and admitted by an explicit override)
  development   a ticket to candidate, one to landed, and one whose target moves
                before landing (must end blocked, outcome candidate, candidate kept)
  restart-child internal: approve a research ticket and wait to be killed
  restart       kill the Core process after the worker call settles, start a new
                one, and check recovery reused the settled answer (no second charge)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

LIBRARIAN = Path(__file__).resolve().parents[1]
GEO = Path(os.environ.get("GEO_GRAPHER_REPO", "F:/uv-data/Geo_Grapher"))
SETTLED = {"awaiting_approval", "completed", "blocked", "failed", "cancelled"}

# (id, repository, path, reason). The last is copied into an ignored folder.
RESEARCH_SOURCES = [
    ("routing-doc", LIBRARIAN, "docs/role-routing.md", "how Librarian assigns models to roles"),
    ("qualification-code", LIBRARIAN, "src/resource_librarian/work_qualification.py",
     "the evidence a work role needs before it may be used"),
    ("ui-dom", LIBRARIAN, "ui/src/dom.ts", "how the Librarian UI builds elements without HTML strings"),
    ("geo-library-link", GEO, "frontend/src/LibraryLink.tsx", "how Geo Grapher links to a Librarian library"),
    ("geo-workspace-contract", GEO, "contracts/graph-workspace.d.ts", "Geo Grapher's graph workspace contract"),
    ("geo-changelog", GEO, "CHANGELOG.md", "what Geo Grapher changed recently"),
]
OBJECTIVE = ("For each source, give one exact passage that shows how that component constrains, "
             "identifies or verifies what it works with (models, elements, graphs or libraries), "
             "and say in one sentence what the passage establishes.")


def wait(service, ticket_id: str, timeout: float = 900, until=SETTLED) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        ticket = service.get(ticket_id)
        if ticket["status"] in until:
            thread = service._threads.get(ticket_id)
            if thread is None or not thread.is_alive() or ticket["status"] != "queued":
                return ticket
        time.sleep(1)
    raise TimeoutError(f"{ticket_id} did not settle within {timeout}s")


def open_pilot(pilot: Path, budget: float, takeover: bool = False):
    """The pilot's own library ceiling becomes spent-so-far plus this invocation's cap, so the
    Core itself refuses the next call past it (a backstop to the per-ticket budgets)."""
    os.environ["LIBRARIAN_CONFIG_DIR"] = str(pilot / "config")
    from resource_librarian.app import App
    from resource_librarian.keys import KeyStore
    from resource_librarian.registry import Context
    from resource_librarian.vault import Vault, render_config
    keys = KeyStore()
    vault = Vault(pilot / "vault")
    app = App(vault, keys=keys, coordinate=True, takeover=takeover)
    try:
        config = vault.config()
        config.setdefault("budget", {})["ceiling_usd"] = round(app.usage_log.spent() + budget, 4)
        vault.config_path.write_text(render_config(config), encoding="utf-8")
        ctx = Context(tier="curate", vault=vault, extras={**app._extras(), "caller_kind": "person"})
        return app, ctx, app._work_service()
    except BaseException:
        app.close_runtime()
        raise


def receipt(service, ticket: dict, extra: dict | None = None) -> dict:
    events = [e for row in service.ledger.events(ticket["id"], limit=200)["events"] for e in row["events"]]
    result = service.artifacts.get(ticket["result"]) if ticket.get("result") else {}
    return {"ticket_id": ticket["id"], "status": ticket["status"], "outcome": ticket.get("outcome"),
            "reason": ticket.get("reason", ""), "candidate": ticket.get("candidate"),
            "usage": ticket["usage"], "readiness": ticket.get("readiness"),
            "context_reuse": ticket.get("context_reuse"),
            "attempts": [{k: a.get(k) for k in ("role", "model", "observed_model", "status", "cost_usd",
                                                 "model_mismatch", "generation")} for a in ticket["attempts"]],
            "review": result.get("review") if isinstance(result, dict) else None,
            "source_coverage": result.get("source_coverage") if isinstance(result, dict) else None,
            "event_types": sorted({e["type"] for e in events}),
            "finding_ready": sum(e["type"] == "finding_ready" for e in events),
            **(extra or {})}


def write_receipt(pilot: Path, name: str, value: dict) -> Path:
    folder = pilot / "demos"
    folder.mkdir(exist_ok=True)
    path = folder / (name + ".json")
    path.write_text(json.dumps(value, indent=2, default=str) + "\n", encoding="utf-8")
    return path


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "core.autocrlf=false", "-c", "user.name=pilot",
                           "-c", "user.email=pilot@example.invalid", *args],
                          capture_output=True, text=True, check=True).stdout.strip()


def stage_research_sources(vault_root: Path) -> list[dict]:
    """Copy the real files into the pilot library (read_file reads inside the library only)
    and record where each came from, at which commit, with which bytes."""
    folder = vault_root / "demo-sources"
    if not (vault_root / ".git").exists():
        git(vault_root, "init", "-q")
    ignore = vault_root / ".gitignore"
    text = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    if "/demo-sources/ignored/" not in text.splitlines():
        ignore.write_text(text.rstrip("\n") + "\n/demo-sources/ignored/\n", encoding="utf-8")
    sources = []
    for index, (identity, repo, path, reason) in enumerate(RESEARCH_SOURCES):
        data = (repo / path).read_bytes()
        ignored = index == len(RESEARCH_SOURCES) - 1
        target = folder / ("ignored" if ignored else repo.name) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        relative = target.relative_to(vault_root).as_posix()
        source = {"id": identity, "reason": reason, "tool": "read_file", "arguments": {"path": relative},
                  "provenance": {"repository": repo.name, "path": path,
                                 "commit": git(repo, "rev-parse", "HEAD"),
                                 "sha256": hashlib.sha256(data).hexdigest()}}
        if ignored:
            source["ignored_override"] = "a git-ignored local copy, admitted deliberately for this demonstration"
        sources.append(source)
    return sources


def approve_current(service, ctx, planned: dict) -> dict:
    """Approve the proposal the person was shown, at the ticket's current version (the version can
    move once more after planning settles; the proposal's own digest is what approval binds)."""
    for _ in range(5):
        current = service.get(planned["id"])
        if current["status"] != "awaiting_approval" or current["proposal"]["sha256"] != planned["proposal"]["sha256"]:
            raise RuntimeError("the proposal changed before approval")
        try:
            return service.approve(ctx, current["id"], current["version"], planned["proposal"]["sha256"], "approve")
        except Exception as exc:
            if "WORK_VERSION_CONFLICT" not in str(exc):
                raise
            time.sleep(1)
    raise RuntimeError("the ticket version kept moving")


def research_spec(sources: list[dict]) -> dict:
    return {"objective": OBJECTIVE, "owner": "person", "type": "research_extraction",
            "acceptance": ["one useful exact extract from every source, with a verified locator",
                           "each extract says what it establishes"],
            "sources": [{k: v for k, v in s.items() if k != "provenance"} for s in sources],
            "budget": {"usd": 0.40, "seconds": 600, "calls": 12, "output_tokens": 4096}}


def research(pilot: Path, budget: float, runs: int) -> int:
    app, ctx, service = open_pilot(pilot, budget)
    spent_before = app.usage_log.spent()
    outcomes = []
    try:
        sources = stage_research_sources(app.vault.root)
        for run in range(1, runs + 1):
            if app.usage_log.spent() - spent_before + 0.40 > budget:
                print("stopping: the next ticket's budget would exceed this run's cap")
                break
            started = time.monotonic()
            ticket = service.create(ctx, research_spec(sources), f"demo-research-{time.time_ns()}")
            service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
            planned = wait(service, ticket["id"])
            if planned["status"] == "awaiting_approval":
                approve_current(service, ctx, planned)
                done = wait(service, ticket["id"])
            else:
                done = planned
            value = receipt(service, done, {"run": run, "elapsed_seconds": round(time.monotonic() - started, 1),
                                            "sources": sources})
            path = write_receipt(pilot, f"research-{run}-{done['id']}", value)
            print(f"research run {run}: {done['status']} {done.get('outcome','')} "
                  f"${done['usage']['spent_usd']:.4f} -> {path.name}", flush=True)
            if done["status"] != "completed":
                print("   reason:", done.get("reason", "")[:400])
            outcomes.append(done["status"] == "completed")
    finally:
        print(f"spent this invocation: ${app.usage_log.spent() - spent_before:.4f}")
        app.close_runtime()
    return 0 if outcomes and all(outcomes) and len(outcomes) == runs else 1


DURATION = '''"""Parse short duration strings."""


def parse_seconds(text):
    """Return the number of seconds in a duration such as "90s"."""
    if not text.endswith("s"):
        raise ValueError("unsupported duration: " + text)
    return int(text[:-1])
'''
GOLDEN = '''import pytest

from textkit.duration import parse_seconds


def test_hours_minutes_and_seconds_combine():
    assert parse_seconds("1h30m") == 5400
    assert parse_seconds("2m5s") == 125
    assert parse_seconds("1h") == 3600


def test_invalid_input_is_refused():
    for bad in ("", "5x", "h1", "1h1h", "-5s"):
        with pytest.raises(ValueError):
            parse_seconds(bad)
'''
EXISTING = '''from textkit.duration import parse_seconds


def test_seconds_still_work():
    assert parse_seconds("90s") == 90
    assert parse_seconds("0s") == 0
'''


def _make_writable_and_retry(function, path, _excinfo):
    """Git object files are read-only on Windows; clear the flag so a rerun can replace the repository."""
    os.chmod(path, 0o700)
    function(path)


def make_repository(root: Path) -> Path:
    repo = root / "textkit"
    if repo.exists():
        shutil.rmtree(repo, onerror=_make_writable_and_retry)
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    files = {"pyproject.toml": '[project]\nname = "textkit"\nversion = "0"\n',
             "src/textkit/__init__.py": "", "src/textkit/duration.py": DURATION,
             "tests/test_duration.py": GOLDEN, "tests/test_existing.py": EXISTING}
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "textkit base with goldens")
    return repo


def work_package(repo: Path, python: Path, drafter: str, reviewer: str) -> dict:
    def committed(path):
        return hashlib.sha256(subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"],
                                             capture_output=True, check=True).stdout).hexdigest()
    version = subprocess.run([str(python), "-c", "import platform; print(platform.python_version())"],
                             capture_output=True, text=True, check=True).stdout.strip()
    venv = ".venv/Scripts/python.exe"
    return {"schema_version": 1, "admission": {
        "package_id": "TEXTKIT-1-wp1", "task_id": "TEXTKIT-1",
        "objective": "parse_seconds accepts combined hours, minutes and seconds and refuses malformed input",
        "class": "implementation", "base_revision": git(repo, "rev-parse", "HEAD"),
        "write_targets": ["src/textkit/duration.py"],
        "read_targets": ["tests/test_duration.py", "tests/test_existing.py"],
        "forbidden_targets": ["tests/"],
        "protected_targets": [{"path": p, "sha256": committed(p)}
                              for p in ("tests/test_duration.py", "tests/test_existing.py")],
        "preserve": ["plain seconds such as 90s keep working"],
        "checks": [
            {"id": "oracle", "command": f"{venv} -m pytest tests/test_duration.py -q -p no:cacheprovider",
             "kind": "oracle", "expected_before": "fail", "covers": ["P1"]},
            {"id": "existing", "command": f"{venv} -m pytest tests/test_existing.py -q -p no:cacheprovider",
             "kind": "regression", "expected_before": "pass", "covers": ["P2"]}],
        "acceptance_predicates": [
            {"id": "P1", "kind": "behaviour", "text": "1h30m is 5400 seconds; malformed input raises ValueError"},
            {"id": "P2", "kind": "integrates", "text": "existing behaviour is preserved"}],
        "environment": {"python": version, "venv": ".venv", "dependency_sha256": committed("pyproject.toml")},
        "owner_host_gate": False,
        "roles": {"drafter_model": drafter, "reviewer_model": reviewer, "merge_owner": "person"},
        "budget": {"pool": "pilot", "task_usd": 0.3, "max_calls": 4, "max_repair_rounds": 2,
                   "wall_clock_s": 600},
        "stop_conditions": ["a protected test would need to change"],
        "documentation_consequence": "none"}}


def development(pilot: Path, budget: float, python: Path) -> int:
    app, ctx, service = open_pilot(pilot, budget)
    spent_before = app.usage_log.spent()
    outcomes = {}
    try:
        notes = app.vault.root / "demo-sources" / "textkit-task.md"
        notes.parent.mkdir(parents=True, exist_ok=True)
        notes.write_text("# textkit duration task\n\nDurations combine units in the order h, m, s; each unit "
                         "appears at most once; every value is a non-negative integer. Anything else is "
                         "malformed and must raise ValueError.\n", encoding="utf-8")
        try:
            drafter = service._route(ctx, "clerk")["provider"].model
            reviewer = service._route(ctx, "oracle")["provider"].model
        except Exception as exc:
            reason = f"{type(exc).__name__}: {exc}"
            write_receipt(pilot, f"development-blocked-{time.time_ns()}",
                          {"status": "blocked", "reason": reason, "stage": "route check, before any ticket"})
            print("development blocked before any ticket:", reason[:400], flush=True)
            return 1
        for case, target, move in (("candidate", "candidate", False), ("landed", "landed", False),
                                   ("target-moved", "landed", True)):
            if app.usage_log.spent() - spent_before + 0.30 > budget:
                print("stopping: the next ticket's budget would exceed this run's cap")
                break
            repo = make_repository(pilot / "dev" / case)
            spec = {"objective": "Make parse_seconds accept combined h/m/s durations and refuse malformed input",
                    "owner": "person", "type": "implementation", "completion_target": target,
                    "acceptance": ["the protected duration tests pass", "existing behaviour is preserved"],
                    "sources": [{"id": "task", "reason": "the task's rules",
                                 "arguments": {"path": notes.relative_to(app.vault.root).as_posix()}}],
                    "repository": str(repo), "python": str(python), "target_branch": "main",
                    "target_head": git(repo, "rev-parse", "HEAD"),
                    "work_package": work_package(repo, python, drafter, reviewer),
                    "budget": {"usd": 0.30, "seconds": 600, "calls": 10, "output_tokens": 4096}}
            started = time.monotonic()
            ticket = service.create(ctx, spec, f"demo-dev-{case}-{time.time_ns()}")
            service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
            planned = wait(service, ticket["id"])
            moved_head = None
            if planned["status"] == "awaiting_approval":
                if move:
                    (repo / "NOTICE.txt").write_text("someone else's change\n", encoding="utf-8")
                    git(repo, "add", "NOTICE.txt")
                    git(repo, "commit", "-qm", "the target moves before landing")
                    moved_head = git(repo, "rev-parse", "HEAD")
                approve_current(service, ctx, planned)
                done = wait(service, ticket["id"])
            else:
                done = planned
            head = git(repo, "rev-parse", "main")
            kept = bool(done.get("candidate")) and subprocess.run(
                ["git", "-C", str(repo), "cat-file", "-t", done["candidate"]], capture_output=True,
                text=True).stdout.strip() == "commit"
            extra = {"case": case, "repository": str(repo), "target_head_after": head,
                     "moved_head": moved_head, "candidate_kept": kept,
                     "elapsed_seconds": round(time.monotonic() - started, 1)}
            value = receipt(service, done, extra)
            write_receipt(pilot, f"development-{case}-{done['id']}", value)
            if case == "target-moved":
                ok = (done["status"] == "blocked" and done.get("outcome") == "candidate" and kept
                      and head == moved_head)
            elif case == "landed":
                ok = done["status"] == "completed" and done.get("outcome") == "landed" and head == done["candidate"]
            else:
                ok = done["status"] == "completed" and done.get("outcome") == "candidate" and kept
            outcomes[case] = ok
            print(f"development {case}: {'PASS' if ok else 'FAIL'} status={done['status']} "
                  f"outcome={done.get('outcome')} ${done['usage']['spent_usd']:.4f}", flush=True)
            if not ok:
                print("   reason:", done.get("reason", "")[:500])
    finally:
        print(f"spent this invocation: ${app.usage_log.spent() - spent_before:.4f}")
        app.close_runtime()
    return 0 if len(outcomes) == 3 and all(outcomes.values()) else 1


def restart_child(pilot: Path, budget: float) -> int:
    app, ctx, service = open_pilot(pilot, budget)
    try:
        sources = stage_research_sources(app.vault.root)
        ticket = service.create(ctx, research_spec(sources), f"demo-restart-{time.time_ns()}")
        service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
        planned = wait(service, ticket["id"])
        if planned["status"] != "awaiting_approval":
            print(json.dumps({"ticket_id": ticket["id"], "status": planned["status"]}), flush=True)
            return 1
        print(json.dumps({"ticket_id": ticket["id"], "status": "approving"}), flush=True)
        approve_current(service, ctx, planned)
        wait(service, ticket["id"], timeout=900)
        return 0  # normally killed before this
    finally:
        app.close_runtime()


def attempt_rows(ticket: dict) -> list[dict]:
    return [{"id": a.get("id"), "role": a.get("role"), "generation": a.get("generation"),
             "status": a.get("status"), "cost_usd": a.get("cost_usd"), "call_id": a.get("call_id"),
             "input_sha256": a.get("input_sha256"), "round_id": a.get("round_id")}
            for a in ticket["attempts"]]


def restart(pilot: Path, budget: float) -> int:
    from resource_librarian.vault import Vault
    from resource_librarian.work_ledger import WorkLedger
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    child = subprocess.Popen([sys.executable, __file__, "--pilot", str(pilot), "--budget-usd", str(budget),
                              "--confirm-spend", "--scenario", "restart-child"],
                             stdout=subprocess.PIPE, text=True, env=env)
    ticket_id = ""
    for line in child.stdout:
        if line.startswith("{"):
            info = json.loads(line)
            ticket_id = info["ticket_id"]
            if info["status"] == "approving":
                break
            child.wait(60)
            print("the restart ticket was not ready for approval:", info)
            return 1
    ledger = WorkLedger(Vault(pilot / "vault"))
    killed_at = None
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline and child.poll() is None:
        ticket = ledger.query(ticket_id=ticket_id, limit=1)[0]
        workers = [a for a in ticket["attempts"] if a["role"] == "research_helper"]
        if workers and workers[-1]["status"] == "settled" and ticket["status"] in {"running", "validating"}:
            child.kill()
            child.wait(30)
            killed_at = {"status": ticket["status"], "attempts": len(ticket["attempts"]),
                         "worker_attempts": len(workers), "spent_usd": ticket["usage"]["spent_usd"],
                         "attempt_rows": attempt_rows(ticket)}
            break
        time.sleep(0.2)
    if killed_at is None:
        child.kill()
        print("the Core was not caught between the worker call and completion; no restart evidence")
        return 1
    print("killed the Core:", killed_at, flush=True)
    # We killed the child ourselves, so its lease is known stale: the Core's explicit takeover recovers it.
    app, ctx, service = open_pilot(pilot, budget, takeover=True)   # a new Core: recovery runs on start
    try:
        done = wait(service, ticket_id, timeout=600, until={"completed", "blocked", "failed", "cancelled"})
        workers = [a for a in done["attempts"] if a["role"] == "research_helper"]
        ok = done["status"] == "completed" and len(workers) == killed_at["worker_attempts"]
        value = receipt(service, done, {"killed_at": killed_at, "attempt_rows_after": attempt_rows(done),
                                        "killed_at": killed_at, "worker_attempts_after": len(workers),
                                        "no_second_worker_charge": len(workers) == killed_at["worker_attempts"]})
        write_receipt(pilot, f"restart-{ticket_id}", value)
        print(f"restart: {'PASS' if ok else 'FAIL'} status={done['status']} worker attempts "
              f"{killed_at['worker_attempts']} -> {len(workers)}", flush=True)
        if not ok:
            print("   reason:", done.get("reason", "")[:500])
        return 0 if ok else 1
    finally:
        app.close_runtime()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pilot", required=True, type=Path)
    parser.add_argument("--budget-usd", required=True, type=float)
    parser.add_argument("--confirm-spend", action="store_true")
    parser.add_argument("--scenario", required=True,
                        choices=("research", "development", "restart", "restart-child"))
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--python", type=Path, default=Path(sys.executable),
                        help="the interpreter the development checks run with (needs pytest)")
    args = parser.parse_args()
    if not args.confirm_spend or not 0 < args.budget_usd <= 3:
        parser.error("demonstrations require --confirm-spend and a positive budget no greater than $3")
    pilot = args.pilot.resolve()
    if not (pilot / "vault").exists():
        parser.error("qualify the roles in this pilot first (scripts/work_ticket_trial.py)")
    if args.scenario == "research":
        return research(pilot, args.budget_usd, args.runs)
    if args.scenario == "development":
        return development(pilot, args.budget_usd, args.python)
    if args.scenario == "restart-child":
        return restart_child(pilot, args.budget_usd)
    return restart(pilot, args.budget_usd)


if __name__ == "__main__":
    raise SystemExit(main())
