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
