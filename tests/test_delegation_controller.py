"""DELEG-06: the controller applies, checks and repairs; the worker only proposes."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import platform
import subprocess
import sys
from pathlib import Path

import pytest


REPOSITORY = Path(__file__).parents[1]
SCRIPTS = REPOSITORY / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("delegation_controller",
                                              SCRIPTS / "delegation_controller.py")
assert SPEC is not None and SPEC.loader is not None
controller = importlib.util.module_from_spec(SPEC)
sys.modules["delegation_controller"] = controller
SPEC.loader.exec_module(controller)
import check_work_package  # noqa: E402  (on the path through the controller)
from resource_librarian.tickets import TicketStore  # noqa: E402
from resource_librarian.vault import Vault  # noqa: E402
PACKAGE_BUILDER_SPEC = importlib.util.spec_from_file_location(
    "code_change_package", SCRIPTS / "code_change_package.py")
assert PACKAGE_BUILDER_SPEC is not None and PACKAGE_BUILDER_SPEC.loader is not None
package_builder = importlib.util.module_from_spec(PACKAGE_BUILDER_SPEC)
sys.modules["code_change_package"] = package_builder
PACKAGE_BUILDER_SPEC.loader.exec_module(package_builder)

VENV_PYTHON = Path(sys.executable)
CALC = "def double(x):\n    return x + x\n"
GOOD = ("<<<FILE src/toy/calc.py>>>\ndef double(x):\n    return x + x\n\n\n"
        "def triple(x):\n    return 3 * x\n<<<END FILE>>>")
WRONG = ("<<<FILE src/toy/calc.py>>>\ndef double(x):\n    return x + x\n\n\n"
         "def triple(x):\n    return 2 * x\n<<<END FILE>>>")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "core.autocrlf=false",
                           "-c", "user.email=t@example.invalid", "-c", "user.name=t", *args],
                          capture_output=True, check=True, text=True).stdout


def write(root: Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def committed(repo: Path, path: str) -> str:
    data = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"],
                          capture_output=True, check=True).stdout
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def toy(tmp_path):
    """A tiny repository whose goldens are committed in the base, as the contract requires."""
    repo = tmp_path / "toy"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "pyproject.toml", "[project]\nname = \"toy\"\nversion = \"0\"\n")
    write(repo, "src/toy/__init__.py", "")
    write(repo, "src/toy/calc.py", CALC)
    write(repo, "tests/test_calc.py",
          "from toy.calc import triple\n\n\ndef test_triple():\n    assert triple(3) == 9\n")
    write(repo, "tests/test_existing.py",
          "from toy.calc import double\n\n\ndef test_double():\n    assert double(4) == 8\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "base with goldens")
    return repo


def package(repo: Path, tmp_path: Path, **admission) -> Path:
    python = subprocess.run([str(VENV_PYTHON), "-c",
                             "import platform; print(platform.python_version())"],
                            capture_output=True, text=True, check=True).stdout.strip()
    venv = ".venv/Scripts/python.exe"
    wp = {"schema_version": 1, "admission": {
        "package_id": "TOY-1-wp1", "task_id": "TOY-1",
        "objective": "Add triple(x) to toy.calc without changing double.",
        "class": "implementation", "base_revision": git(repo, "rev-parse", "HEAD").strip(),
        "write_targets": ["src/toy/calc.py"],
        "read_targets": ["tests/test_calc.py", "tests/test_existing.py"],
        "forbidden_targets": ["tests/"],
        "protected_targets": [{"path": p, "sha256": committed(repo, p)}
                              for p in ("tests/test_calc.py", "tests/test_existing.py")],
        "preserve": ["double keeps its behaviour"],
        "checks": [
            {"id": "oracle", "command": f"{venv} -m pytest tests/test_calc.py -q -p no:cacheprovider",
             "kind": "oracle", "expected_before": "fail", "covers": ["P1"]},
            {"id": "existing", "command": f"{venv} -m pytest tests/test_existing.py -q -p no:cacheprovider",
             "kind": "regression", "expected_before": "pass", "covers": ["P2"]},
            {"id": "suite", "command": f"{venv} -m pytest tests -q -p no:cacheprovider",
             "kind": "suite", "expected_before": "pass", "covers": ["P2"]}],
        "acceptance_predicates": [
            {"id": "P1", "kind": "behaviour", "text": "triple(3) == 9"},
            {"id": "P2", "kind": "integrates", "text": "existing tests still pass"}],
        "environment": {"python": python, "venv": ".venv",
                        "dependency_sha256": committed(repo, "pyproject.toml")},
        "owner_host_gate": False,
        "roles": {"drafter_model": "deepseek-ai/DeepSeek-V4-Pro",
                  "reviewer_model": "anthropic/claude", "merge_owner": "owner"},
        "budget": {"pool": "claude", "task_usd": 0.2, "max_calls": 3,
                   "max_repair_rounds": 2, "wall_clock_s": 600},
        "stop_conditions": ["a protected test would need to change"],
        "documentation_consequence": "none"}}
    wp["admission"].update(admission)
    path = tmp_path / "package.json"
    path.write_text(json.dumps(wp), encoding="utf-8")
    return path


class FakeWorker:
    """Replies in order; records what the controller sent."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, instruction, files, worktree, parent_run, round_no):
        self.calls.append({"instruction": instruction, "files": files, "worktree": worktree,
                           "parent_run": parent_run, "round": round_no})
        reply = self.replies.pop(0)
        if isinstance(reply, controller.WorkerResult):
            return reply
        return controller.WorkerResult(f"run-{round_no}", reply, 0, "")


def test_packaged_controller_accepts_hash_verified_patch(toy, tmp_path):
    import difflib
    from resource_librarian.development import controller as native
    path = package(toy, tmp_path)
    value = json.loads(path.read_text(encoding="utf-8"))
    value.update(schema_version=2, context_artifact="work:" + "a" * 64, output_mode="patch_v1")
    path.write_text(json.dumps(value), encoding="utf-8")
    before = CALC
    after = CALC + "\n\ndef triple(x):\n    return 3 * x\n"
    patch = "diff --git a/src/toy/calc.py b/src/toy/calc.py\n" + "".join(difflib.unified_diff(
        before.splitlines(keepends=True), after.splitlines(keepends=True),
        fromfile="a/src/toy/calc.py", tofile="b/src/toy/calc.py"))
    def worker(*args):
        return native.WorkerResult("core-attempt", json.dumps({
            "bases": {"src/toy/calc.py": hashlib.sha256((args[2] / "src/toy/calc.py").read_bytes()).hexdigest()},
            "patch": patch}), 0, "")
    brief = tmp_path / "brief.txt"
    brief.write_text("Add triple")
    result = native.run_package(path, brief, worker=worker, repository=toy,
                                venv_python=VENV_PYTHON, out_dir=tmp_path / "native-run",
                                max_reply_tokens=1, output_mode="patch_v1")
    assert result["completion"]["proposed_disposition"] == "accept", result
    assert result["completion"]["protected_targets_intact"]
    assert result["completion"]["artifact"]["kind"] == "commit"


def test_patch_wrong_base_and_outside_scope_never_apply(toy):
    from resource_librarian.development.controller import patch_files
    patch = "diff --git a/src/toy/calc.py b/src/toy/calc.py\n--- a/src/toy/calc.py\n+++ b/src/toy/calc.py\n@@ -1,2 +1,2 @@\n def double(x):\n-    return x + x\n+    return 2 * x\n"
    value = {"admission": {"write_targets": ["src/toy/calc.py"], "forbidden_targets": ["tests/"],
                            "protected_targets": []}}
    with pytest.raises(ValueError, match="base hash"):
        patch_files(json.dumps({"bases": {"src/toy/calc.py": "0" * 64}, "patch": patch}), value, toy)
    assert (toy / "src/toy/calc.py").read_text() == CALC


def test_work_ticket_uses_core_invocation_checks_review_and_local_landing(toy, tmp_path):
    import difflib
    from test_work_service import configured, spec as work_spec, wait, Worker
    from resource_librarian.init import init
    from resource_librarian.vault import Vault
    from resource_librarian.providers import Reply
    init(tmp_path / "work-vault", name="Work")
    vault = Vault(tmp_path / "work-vault")
    service, ctx, workers = configured(vault)
    class PatchWorker(Worker):
        def chat_cancellable(self, system, messages, tools, **kwargs):
            self.calls += 1
            payload = json.loads(messages[0]["content"])
            after = CALC + "\n\ndef triple(x):\n    return 3 * x\n"
            patch = "diff --git a/src/toy/calc.py b/src/toy/calc.py\n" + "".join(difflib.unified_diff(
                CALC.splitlines(keepends=True), after.splitlines(keepends=True),
                fromfile="a/src/toy/calc.py", tofile="b/src/toy/calc.py"))
            return Reply(model=self.model, text=json.dumps({"bases": {"src/toy/calc.py":
                payload["files"]["src/toy/calc.py"]["base_sha256"]}, "patch": patch}),
                usage={"input_tokens": 100, "output_tokens": 100, "estimated_cost_usd": .001})
    workers["clerk"] = PatchWorker("worker-test", [])
    package_path = package(toy, tmp_path, roles={"drafter_model": "worker-test", "reviewer_model": "oracle-test", "merge_owner": "person"})
    request = {**work_spec(), "type": "implementation", "completion_target": "landed",
               "repository": str(toy), "python": str(VENV_PYTHON),
               "target_branch": git(toy, "branch", "--show-current").strip(),
               "target_head": git(toy, "rev-parse", "HEAD").strip(),
               "work_package": json.loads(package_path.read_text()),
               "budget": {"usd": 1, "seconds": 120, "calls": 10, "output_tokens": 2048}}
    ticket = service.create(ctx, request, "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "awaiting_approval", ticket
    service.approve(ctx, ticket["id"], ticket["version"], ticket["proposal"]["sha256"], "approve")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "completed" and ticket["outcome"] == "landed", ticket
    assert workers["clerk"].calls == 1
    assert git(toy, "rev-parse", "HEAD").strip() == ticket["candidate"]


def implementation_ticket(toy, tmp_path, replies, doctor_replies=(), target="landed"):
    """A configured work service whose Clerk and Doctor answer with patches in order.

    A reply is "good" (triple = 3x), "wrong" (triple = 2x) or an exception to raise."""
    import difflib
    from test_work_service import configured, spec as work_spec, Worker
    from resource_librarian.init import init
    from resource_librarian.providers import Reply
    init(tmp_path / "work-vault", name="Work")
    vault = Vault(tmp_path / "work-vault")
    service, ctx, workers = configured(vault)

    class PatchWorker(Worker):
        def chat_cancellable(self, system, messages, tools, **kwargs):
            self.calls += 1
            reply = next(self.answers)
            if isinstance(reply, Exception):
                raise reply
            payload = json.loads(messages[0]["content"])
            factor = "3" if reply == "good" else "2"
            base = payload["files"]["src/toy/calc.py"]
            source = base["text"]
            # The worker sees the worktree as checked out (CRLF under Windows autocrlf).
            newline = "\r\n" if "\r\n" in source else "\n"
            after = (CALC + f"\n\ndef triple(x):\n    return {factor} * x\n").replace("\n", newline)
            patch = "diff --git a/src/toy/calc.py b/src/toy/calc.py\n" + "".join(difflib.unified_diff(
                source.splitlines(keepends=True), after.splitlines(keepends=True),
                fromfile="a/src/toy/calc.py", tofile="b/src/toy/calc.py"))
            # The person's checkout is never the worker's worktree.
            assert (toy / "src/toy/calc.py").read_text(encoding="utf-8") == CALC
            return Reply(model=self.model, text=json.dumps({"bases": {"src/toy/calc.py":
                base["base_sha256"]}, "patch": patch}),
                usage={"input_tokens": 100, "output_tokens": 100, "estimated_cost_usd": .001})

    workers["clerk"] = PatchWorker("worker-test", list(replies))
    workers["repair"] = PatchWorker("doctor-test", list(doctor_replies))
    package_path = package(toy, tmp_path, roles={"drafter_model": "worker-test",
                                                 "reviewer_model": "oracle-test", "merge_owner": "person"})
    request = {**work_spec(), "type": "implementation", "completion_target": target,
               "repository": str(toy), "python": str(VENV_PYTHON),
               "target_branch": git(toy, "branch", "--show-current").strip(),
               "target_head": git(toy, "rev-parse", "HEAD").strip(),
               "work_package": json.loads(package_path.read_text()),
               "budget": {"usd": 1, "seconds": 120, "calls": 12, "output_tokens": 2048}}
    ticket = service.create(ctx, request, "new")
    return service, ctx, workers, ticket


def prepared_and_approved(service, ctx, ticket, before_approval=None):
    from test_work_service import wait
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "awaiting_approval", ticket
    if before_approval:
        before_approval()
    service.approve(ctx, ticket["id"], ticket["version"], ticket["proposal"]["sha256"], "approve")
    return wait(service, ticket["id"])


def test_repair_rounds_go_to_the_doctor_not_the_worker(toy, tmp_path):
    service, ctx, workers, ticket = implementation_ticket(toy, tmp_path, ["wrong"], ["good"])
    ticket = prepared_and_approved(service, ctx, ticket)
    assert ticket["status"] == "completed" and ticket["outcome"] == "landed", ticket
    assert workers["clerk"].calls == 1 and workers["repair"].calls == 1
    roles = [a["role"] for a in ticket["attempts"]]
    assert "repair" in roles and roles.index("clerk") < roles.index("repair")


def test_a_doctor_matching_the_worker_is_refused_before_any_call(toy, tmp_path):
    from test_work_service import Worker
    service, ctx, workers, ticket = implementation_ticket(toy, tmp_path, ["good"])
    workers["repair"] = Worker("worker-test", [])
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    from test_work_service import wait
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "blocked" and "Doctor" in ticket["reason"], ticket
    assert workers["clerk"].calls == 0


def test_target_moved_before_landing_blocks_and_keeps_the_candidate(toy, tmp_path):
    service, ctx, workers, ticket = implementation_ticket(toy, tmp_path, ["good"])
    def move():
        write(toy, "README.md", "someone else's change\n")
        git(toy, "add", "README.md")
        git(toy, "commit", "-qm", "moved")
    ticket = prepared_and_approved(service, ctx, ticket, before_approval=move)
    moved_head = git(toy, "rev-parse", "HEAD").strip()
    assert ticket["status"] == "blocked" and "target moved" in ticket["reason"], ticket
    assert ticket["outcome"] == "candidate" and ticket["candidate"]
    assert ticket["candidate"] != moved_head
    assert git(toy, "cat-file", "-t", ticket["candidate"]).strip() == "commit"


def test_checks_failing_after_the_last_repair_round_end_failed(toy, tmp_path):
    service, ctx, workers, ticket = implementation_ticket(
        toy, tmp_path, ["wrong"], ["wrong", "wrong"], target="candidate")
    ticket = prepared_and_approved(service, ctx, ticket)
    assert ticket["status"] == "failed" and ticket["reason"].startswith("WORK_CONTROLLER_REJECTED"), ticket


def test_resume_continues_an_interrupted_implementation_run(toy, tmp_path):
    from resource_librarian.providers import ProviderError
    from test_work_service import wait
    busy = []
    for _ in range(3):
        error = ProviderError("rate limited", category="provider_rate_limited")
        error.status_code, error.retry_after = 429, 0
        busy.append(error)
    service, ctx, workers, ticket = implementation_ticket(toy, tmp_path, [*busy, "good"],
                                                          target="candidate")
    ticket = prepared_and_approved(service, ctx, ticket)
    assert ticket["status"] == "blocked", ticket
    run_folder = service.ledger.root / "private" / "runs" / ticket["id"]
    assert run_folder.exists()
    service.resume(ctx, ticket["id"], ticket["version"], "provider free again", "resume")
    ticket = wait(service, ticket["id"])
    # Name the blocker first: pytest truncates the ticket, and CI once failed here unexplained.
    assert ticket["status"] == "completed" and ticket["outcome"] == "candidate", (
        ticket.get("status"), ticket.get("reason"), ticket.get("blockers"), ticket.get("usage"))
    assert workers["clerk"].calls == 4
    generation = run_folder / f"g{ticket.get('generation', 1)}"
    recovery = [p for p in generation.iterdir() if p.is_dir() and p.name.startswith("r")]
    assert len(recovery) == 1
    assert len(recovery[0].name) <= len("controller")


def run(toy, tmp_path, worker, **admission):
    brief = tmp_path / "brief.txt"
    brief.write_text("Add triple(x) returning three times x.", encoding="utf-8")
    return controller.run_package(package(toy, tmp_path, **admission), brief, worker=worker,
                                  repository=toy, venv_python=VENV_PYTHON,
                                  out_dir=tmp_path / "out")


def test_a_correct_first_reply_is_applied_checked_and_committed(toy, tmp_path):
    worker = FakeWorker(GOOD)
    record = run(toy, tmp_path, worker)
    done = record["completion"]
    assert done["proposed_disposition"] == "accept"
    assert done["predicates"] == {"P1": "met", "P2": "met"}
    assert {r["id"] for r in done["check_results"]} == {"oracle", "existing", "suite"}
    assert all(r["ran_by"] == "controller" and r["exit_code"] == 0 for r in done["check_results"])
    assert done["protected_targets_intact"] is True
    assert [f["path"] for f in done["changed_files"]] == ["src/toy/calc.py"]
    worktree = Path(record["execution"]["worktree"])
    assert git(worktree, "rev-parse", "HEAD").strip() == done["artifact"]["ref"]
    assert "def triple" in (worktree / "src/toy/calc.py").read_text(encoding="utf-8")
    assert (toy / "src/toy/calc.py").read_text(encoding="utf-8") == CALC  # base untouched
    assert check_work_package.schema_errors(record) == []
    assert check_work_package.rule_errors(record) == []
    assert json.loads((tmp_path / "out" / "package.json").read_text(encoding="utf-8")) == record
    sent = worker.calls[0]
    assert sorted(sent["files"]) == ["src/toy/calc.py", "tests/test_calc.py", "tests/test_existing.py"]
    assert "<<<FILE" in sent["instruction"] and "src/toy/calc.py" in sent["instruction"]


def test_code_change_ticket_builds_admission_and_stub_worker_finishes_in_worktree(toy, tmp_path):
    """D4: ticket evidence carries graph dependants; controller owns checks; stub costs nothing."""
    base = git(toy, "rev-parse", "HEAD").strip()
    vault = Vault(tmp_path / "vault")
    ticket = TicketStore(vault).ensure(
        "code_change", "toy:triple", summary="add triple to toy calculator",
        evidence={
            "objective": "Add triple(x) to the toy calculator while preserving double(x).",
            "graph": {"graph_id": "toy-code", "snapshot_id": "snap-1", "dependants": [
                {"path": "src/toy/calc.py", "symbol": "double"},
                {"path": "tests/test_calc.py", "symbol": "test_triple"},
                {"path": "tests/test_existing.py", "symbol": "test_double"},
            ]},
            "base_revision": base,
            "write_targets": ["src/toy/calc.py"],
            "read_targets": ["src/toy/calc.py", "tests/test_calc.py", "tests/test_existing.py"],
            "forbidden_targets": ["tests/"],
            "protected_targets": [{"path": "tests/test_calc.py"},
                                  {"path": "tests/test_existing.py"}],
            "preserve": ["double(x) remains unchanged"],
            "checks": [
                {"id": "oracle", "command": ".venv/Scripts/python.exe -m pytest tests/test_calc.py -q",
                 "kind": "oracle", "expected_before": "fail", "covers": ["P1"]},
                {"id": "existing", "command": ".venv/Scripts/python.exe -m pytest tests/test_existing.py -q",
                 "kind": "regression", "expected_before": "pass", "covers": ["P2"]},
                {"id": "suite", "command": ".venv/Scripts/python.exe -m pytest tests -q",
                 "kind": "suite", "expected_before": "pass", "covers": ["P2"]},
            ],
            "acceptance_predicates": [
                {"id": "P1", "kind": "behaviour", "text": "triple(3) == 9"},
                {"id": "P2", "kind": "integrates", "text": "the existing double test still passes"},
            ],
            "python": platform.python_version(), "venv": ".venv", "owner_host_gate": False,
            "roles": {"drafter_model": "deepseek-ai/DeepSeek-V4-Pro",
                      "reviewer_model": "anthropic/claude", "merge_owner": "tier-0"},
            "budget": {"pool": "2026-11-28-tracks", "task_usd": 0.05,
                       "max_calls": 1, "max_repair_rounds": 0, "wall_clock_s": 120},
            "stop_conditions": ["a protected test would need to change"],
            "documentation_consequence": "update the code-change ticket with the landed commit",
        },
    )
    package_data = package_builder.build_from_vault(vault.root, ticket["id"], toy)
    assert check_work_package.check(package_data) == []
    assert package_data["admission"]["write_targets"] == ["src/toy/calc.py"]
    assert package_data["admission"]["protected_targets"] == [
        {"path": "tests/test_calc.py", "sha256": committed(toy, "tests/test_calc.py")},
        {"path": "tests/test_existing.py", "sha256": committed(toy, "tests/test_existing.py")},
    ]
    pkg_path = tmp_path / "d4-ticket-package.json"
    pkg_path.write_text(json.dumps(package_data), encoding="utf-8")
    brief = tmp_path / "d4-ticket-brief.txt"
    brief.write_text(package_data["admission"]["objective"], encoding="utf-8")
    record = controller.run_package(
        pkg_path, brief, worker=FakeWorker(GOOD), repository=toy,
        venv_python=VENV_PYTHON, out_dir=tmp_path / "d4-ticket-out",
    )
    assert record["completion"]["proposed_disposition"] == "accept"
    assert record["completion"]["cost_usd"] == 0.0
    assert record["completion"]["protected_targets_intact"] is True
    assert {result["id"] for result in record["completion"]["check_results"]} == {
        "oracle", "existing", "suite",
    }
    assert record["execution"]["controller"] == "controller"
    assert check_work_package.check(record) == []


def test_runner_worker_forwards_shared_ledger_and_call_cap(toy, tmp_path, monkeypatch):
    """DELEG-06 workers reserve each call in the shared pool, not a private default ledger."""
    package_path = package(toy, tmp_path)
    out_dir = tmp_path / "runner-out"
    ledger = tmp_path / "shared-ledger.json"
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 1, stdout="", stderr="stub")

    monkeypatch.setattr(controller.subprocess, "run", fake_run)
    worker = controller.runner_worker(
        model="Qwen/Qwen3-Coder-480B-A35B-Instruct-Turbo",
        pool="2026-11-28-tracks", budget_usd=15, agent="test-worker",
        package_path=package_path, out_dir=out_dir, max_output_tokens=2048,
        timeout_s=60, venv_python=VENV_PYTHON,
        runner_path=Path("G:/Librarian-work/codex-track-coordination/scripts/delegate_deepinfra.py"),
        ledger_path=ledger, call_cap_usd=0.15, no_thinking=True,
    )
    result = worker("Add triple", ["src/toy/calc.py"], tmp_path / "tree", "", 0)
    command = captured["command"]
    assert result.exit_code == 1
    assert command[command.index("--ledger") + 1] == str(ledger)
    assert command[command.index("--call-cap-usd") + 1] == "0.15"
    assert command[command.index("--total-budget-usd") + 1] == "15"
    assert "--no-thinking" in command


def test_a_failing_check_is_fed_back_for_a_repair_round(toy, tmp_path):
    worker = FakeWorker(WRONG, GOOD)
    record = run(toy, tmp_path, worker)
    assert record["completion"]["proposed_disposition"] == "accept"
    assert record["execution"]["repair_rounds"] == 1 == record["completion"]["repair_rounds"]
    repair = worker.calls[1]
    assert repair["parent_run"] == "run-0" and repair["round"] == 1
    assert "oracle" in repair["instruction"] and "assert" in repair["instruction"]
    assert record["completion"]["run_ids"] == ["run-0", "run-1"]


def test_repairs_stop_at_the_admitted_limit_and_escalate(toy, tmp_path):
    budget = {"pool": "claude", "task_usd": 0.2, "max_calls": 3,
              "max_repair_rounds": 1, "wall_clock_s": 600}
    worker = FakeWorker(WRONG, WRONG)
    record = run(toy, tmp_path, worker, budget=budget)
    assert len(worker.calls) == 2
    assert record["escalation"]["reason"] == "repeated_failure"
    assert record["completion"]["proposed_disposition"] == "escalate"
    assert record["completion"]["predicates"]["P1"] == "unmet"
    assert record["resume"]["last_good_artifact"] == record["admission"]["base_revision"]
    assert record["resume"]["open_run_ids"] == []  # both calls answered
    assert record["completion"]["protected_targets_intact"] is True
    assert check_work_package.schema_errors(record) == []
    assert not any(g.startswith("record check") for g in record["completion"]["declared_gaps"])


def test_a_file_outside_the_write_targets_is_rejected_without_repair(toy, tmp_path):
    reply = GOOD + "\n<<<FILE tests/test_calc.py>>>\ndef test_triple():\n    pass\n<<<END FILE>>>"
    worker = FakeWorker(reply, GOOD)
    record = run(toy, tmp_path, worker)
    assert len(worker.calls) == 1
    assert record["completion"]["proposed_disposition"] == "reject"
    assert any("tests/test_calc.py" in f for f in record["completion"]["unresolved_findings"])


def test_a_truncated_reply_costs_a_round(toy, tmp_path):
    worker = FakeWorker(controller.WorkerResult("run-0", "<<<FILE src/toy/calc.py>>>\ndef", 3, ""),
                        GOOD)
    record = run(toy, tmp_path, worker)
    assert record["completion"]["proposed_disposition"] == "accept"
    assert record["execution"]["repair_rounds"] == 1
    assert "truncated" in worker.calls[1]["instruction"].lower()


def test_a_refused_call_escalates_with_its_reason(toy, tmp_path):
    refused = controller.WorkerResult("", "", 1, "task call limit reached: 3 of 3 calls")
    record = run(toy, tmp_path, FakeWorker(refused))
    assert record["escalation"]["reason"] == "budget_exhausted"
    assert record["completion"]["proposed_disposition"] == "escalate"


def test_an_oracle_that_already_passes_is_ambiguous(toy, tmp_path):
    write(toy, "src/toy/calc.py", CALC + "\n\ndef triple(x):\n    return 3 * x\n")
    git(toy, "commit", "-qam", "triple already exists")
    worker = FakeWorker()
    record = run(toy, tmp_path, worker)
    assert worker.calls == []
    assert record["escalation"]["reason"] == "ambiguity"
    assert "oracle" in record["escalation"]["detail"]


def test_an_oracle_that_cannot_run_is_not_a_failing_oracle(toy, tmp_path):
    checks = json.loads(package(toy, tmp_path).read_text(encoding="utf-8"))["admission"]["checks"]
    checks[0]["command"] = ".venv/Scripts/python.exe -m pytest tests/test_missing.py -q"
    worker = FakeWorker()
    record = run(toy, tmp_path, worker, checks=checks)
    assert worker.calls == []
    assert record["escalation"]["reason"] == "ambiguity"
    assert "could not run" in record["escalation"]["detail"]
    assert record["completion"]["check_results"] == []
    assert check_work_package.schema_errors(record) == []


def test_a_relative_out_dir_still_tests_the_worktree(toy, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    brief = tmp_path / "brief.txt"
    brief.write_text("Add triple(x).", encoding="utf-8")
    record = controller.run_package(package(toy, tmp_path).relative_to(tmp_path), brief,
                                    worker=FakeWorker(GOOD), repository=toy,
                                    venv_python=VENV_PYTHON, out_dir=Path("out"))
    assert record["completion"]["proposed_disposition"] == "accept"
    assert Path(record["execution"]["worktree"]).is_absolute()


def test_an_environment_mismatch_stops_before_any_call(toy, tmp_path):
    worker = FakeWorker()
    record = run(toy, tmp_path, worker, environment={
        "python": "2.7.18", "venv": ".venv", "dependency_sha256": "0" * 64})
    assert worker.calls == []
    assert record["escalation"]["reason"] == "environment_mismatch"


def test_fixtures_must_be_committed_in_the_base(toy, tmp_path):
    wp = package(toy, tmp_path)
    data = json.loads(wp.read_text(encoding="utf-8"))
    data["admission"]["protected_targets"][0]["sha256"] = "0" * 64
    wp.write_text(json.dumps(data), encoding="utf-8")
    brief = tmp_path / "brief.txt"
    brief.write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit, match="committed in base_revision"):
        controller.run_package(wp, brief, worker=FakeWorker(), repository=toy,
                               venv_python=VENV_PYTHON, out_dir=tmp_path / "out")


def test_a_target_too_large_for_a_whole_file_reply_escalates_at_admission(toy, tmp_path):
    """E2' A0: hosts.py and app.py could not come back whole; refuse before any work."""
    worker = FakeWorker()
    brief = tmp_path / "brief.txt"
    brief.write_text("Add triple(x).", encoding="utf-8")
    record = controller.run_package(package(toy, tmp_path), brief, worker=worker, repository=toy,
                                    venv_python=VENV_PYTHON, out_dir=tmp_path / "out",
                                    max_reply_tokens=5)  # calc.py is about 11 tokens
    assert worker.calls == []
    assert record["escalation"]["reason"] == "scope_change"
    assert "src/toy/calc.py" in record["escalation"]["detail"]
    assert not (tmp_path / "out" / "worktree").exists()
    assert check_work_package.schema_errors(record) == []


def test_an_output_limit_above_the_runner_cap_is_refused_before_anything_runs(tmp_path):
    with pytest.raises(SystemExit, match="--max-output-tokens must be between 1 and 16384"):
        controller.main([str(tmp_path / "missing.json"), str(tmp_path / "brief.txt"),
                         "--model", "m", "--pool", "claude", "--total-budget-usd", "8",
                         "--max-output-tokens", "20000"])


def test_owner_host_packages_stay_lead_led(toy, tmp_path):
    with pytest.raises(SystemExit, match="lead-led"):
        run(toy, tmp_path, FakeWorker(), owner_host_gate=True)


def test_reply_parsing():
    files = controller.parse_files("intro\n<<<FILE a/b.py>>>\nx = 1\n<<<END FILE>>>\ntail")
    assert files == {"a/b.py": "x = 1\n"}
    assert controller.parse_files("no blocks") == {}
    # A worker that echoes the packet's <file path="..."> style is still in scope.
    assert controller.parse_files('<<<FILE path="a/b.py">>>\nx\n<<<END FILE>>>') == {"a/b.py": "x\n"}
    with pytest.raises(ValueError):
        controller.parse_files("<<<FILE a.py>>>\n1\n<<<END FILE>>>\n<<<FILE a.py>>>\n2\n<<<END FILE>>>")


def test_checks_must_use_the_venv():
    assert controller.venv_command(".venv\\Scripts\\python.exe -m pytest -q", VENV_PYTHON)[0] == str(VENV_PYTHON)
    with pytest.raises(ValueError):
        controller.venv_command("pytest -q", VENV_PYTHON)
