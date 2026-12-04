"""The study plan keeps the Owner's caps; the Oracle diagnosis separates format from substance."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def workloads():
    return [{"id": f"{kind[0]}{i}", "kind": kind} for kind in ("development", "research") for i in range(3)]


def test_study_plan_uses_the_owner_caps_and_rotates_conditions():
    study = load("work_ticket_study").plan(workloads())
    assert study["budgets_usd"] == {"qualification": 2, "demonstrations": 3, "study": 15, "total": 20}
    assert len(study["runs"]) == 72 and all(r["status"] == "not_run" for r in study["runs"])
    assert sum(r["provider_budget_usd"] for r in study["runs"]) <= 15 + 1e-6
    first = [r["condition"] for r in study["runs"][:4]]
    second = [r["condition"] for r in study["runs"][4:8]]
    assert sorted(first) == sorted(second) and first != second


def test_study_caps_must_fit_inside_the_total():
    with pytest.raises(ValueError, match="fit inside the total"):
        load("work_ticket_study").plan(workloads(), study_usd=16)


def test_oracle_diagnosis_names_format_and_substance_failures():
    trial = load("work_ticket_trial")
    right = {"accepted": False, "supported": ["C4", "C1"], "unsupported": ["C2", "C3"], "omitted_sources": ["S6"]}
    assert trial.grade_oracle(json.dumps(right)) and trial.diagnose_oracle(json.dumps(right))["kind"] == "pass"
    fenced = "```json\n" + json.dumps(right) + "\n```"
    assert not trial.grade_oracle(fenced)
    assert trial.diagnose_oracle(fenced) == {"kind": "format", "detail": "fenced JSON", "starts_with": fenced[:40]}
    wrong = {**right, "accepted": True}
    diagnosis = trial.diagnose_oracle(json.dumps(wrong))
    assert diagnosis["kind"] == "substance" and set(diagnosis["differences"]) == {"accepted"}


def test_roles_are_probed_only_at_their_configured_effort():
    trial = load("work_ticket_trial")
    assert trial.probe_efforts("oracle", {"oracle": "high", "repair": ""}) == ("high",)
    assert trial.probe_efforts("repair", {"oracle": "high", "repair": ""}) == ("",)


def test_assignment_follows_the_cores_status_not_an_older_report(tmp_path):
    trial = load("work_ticket_trial")
    row = lambda model, passed: {"role": "oracle", "model": model, "configured_effort": "high", "passed": passed}
    report = {"l1": [{"role": "oracle", "model": m, "result": {"run": {"outcome": "pass"}}} for m in ("old", "new")],
              "probes": [row("old", True)] * 3 + [row("new", True)] * 3}
    (tmp_path / "qualification-oracle-1.json").write_text(json.dumps(report), encoding="utf-8")

    class Q:
        def __init__(self, status): self.status = status

    class App:
        assigned = {}
        class qualifications:
            @staticmethod
            def get(host, model, role):
                return Q("experimental" if model == "old" else "screened")
        def set_role_route(self, role, route): self.assigned[role] = route["model"]

    app = App()
    assert trial.assign_from_reports(app, tmp_path, {"oracle": "high"}) == {"oracle": "new"}
    assert app.assigned == {"oracle": "new"}


def test_assignment_carries_the_latency_warning_through(tmp_path, capsys):
    trial = load("work_ticket_trial")
    report = {"l1": [{"role": "oracle", "model": "slow", "result": {"run": {"outcome": "pass"}}}],
              "probes": [{"role": "oracle", "model": "slow", "configured_effort": "high", "passed": True}] * 3}
    (tmp_path / "qualification-oracle-1.json").write_text(json.dumps(report), encoding="utf-8")
    warning = {"code": "latency_near_timeout", "role": "oracle", "median_seconds": 88.0}

    class Q:
        status = "screened"

    class App:
        class qualifications:
            @staticmethod
            def get(host, model, role):
                return Q()
        def set_role_route(self, role, route): return {"role": role, "warnings": [warning]}

    assigned = trial.assign_from_reports(App(), tmp_path, {"oracle": "high"})
    assert assigned == {"oracle": "slow", "warnings": [warning]}      # visible, and nothing was blocked
    assert "latency_near_timeout" in capsys.readouterr().out


def clerk_reply(trial, content, header=True):
    import difflib
    import hashlib
    diff = "".join(difflib.unified_diff(trial.CLERK_BASE.splitlines(keepends=True), content.splitlines(keepends=True),
                                        fromfile="a/stats.py", tofile="b/stats.py"))
    patch = ("diff --git a/stats.py b/stats.py\n" if header else "") + diff
    return json.dumps({"bases": {"stats.py": hashlib.sha256(trial.CLERK_BASE.encode()).hexdigest()}, "patch": patch})


def test_clerk_probe_is_graded_by_the_cores_patch_check_and_the_repair_cases():
    trial = load("work_ticket_trial")
    fixed = ("def median(values):\n    ordered = sorted(values)\n    if len(ordered) == 0:\n"
             "        raise ValueError('empty')\n    middle = len(ordered) // 2\n    if len(ordered) % 2:\n"
             "        return ordered[middle]\n    return (ordered[middle - 1] + ordered[middle]) / 2\n")
    assert trial.grade_clerk(clerk_reply(trial, fixed))
    assert not trial.grade_clerk(clerk_reply(trial, fixed, header=False))       # no diff --git line
    assert not trial.grade_clerk(clerk_reply(trial, trial.CLERK_BASE + "\n"))    # applies, still wrong
    assert not trial.grade_clerk("```json\n" + clerk_reply(trial, fixed) + "\n```")
    assert "diff --git a/stats.py b/stats.py" in trial.clerk_prompt()


def test_a_model_qualified_later_replaces_the_earlier_choice(tmp_path):
    trial = load("work_ticket_trial")
    for stamp, model in (("1", "old"), ("2", "new")):
        report = {"l1": [{"role": "research_helper", "model": model, "result": {"run": {"outcome": "pass"}}}], "probes": []}
        (tmp_path / f"qualification-x-{stamp}.json").write_text(json.dumps(report), encoding="utf-8")

    class App:
        assigned = {}
        class qualifications:
            @staticmethod
            def get(host, model, role):
                return type("Q", (), {"status": "screened"})()
        def set_role_route(self, role, route): self.assigned[role] = route["model"]

    assert trial.assign_from_reports(App(), tmp_path, {}) == {"research_helper": "new"}
