from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


def _harness():
    path = Path(__file__).resolve().parents[1] / "scripts" / "run_c3_commission.py"
    spec = importlib.util.spec_from_file_location("run_c3_commission_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_failed_c3_pipeline_stops_before_question_or_answer(vault):
    harness = _harness()
    with pytest.raises(RuntimeError, match="commissioned pipeline did not finish: failed"):
        harness.require_pipeline_finished({"status": "failed"}, vault)


def test_finished_wrapper_requires_successful_ingestion_begin(vault):
    from resource_librarian.workflows import RunStore

    harness = _harness()
    runs = RunStore(vault)
    runs.append("finished-with-refusal", {"type": "started", "name": "ingest-folder", "kind": "pipeline"})
    runs.append("finished-with-refusal", {"type": "done", "key": "begin", "action": "ingestion_begin",
                "result": {"approved": 0, "started": False, "refused": "PERMISSION_UNANSWERED"}})
    runs.append("finished-with-refusal", {"type": "finished"})
    with pytest.raises(RuntimeError, match="without approving and starting"):
        harness.require_pipeline_finished({"status": "finished", "run": "finished-with-refusal"}, vault)

    runs.append("finished-with-success", {"type": "started", "name": "ingest-folder", "kind": "pipeline"})
    runs.append("finished-with-success", {"type": "done", "key": "begin", "action": "ingestion_begin",
                "result": {"approved": 8, "started": True, "run": "batch-1"}})
    runs.append("finished-with-success", {"type": "finished"})
    result = harness.require_pipeline_finished({"status": "finished", "run": "finished-with-success"}, vault)
    assert result["approved"] == 8 and result["run"] == "batch-1"
