"""Work-role evidence uses the existing QualificationStore, not another registry."""
from __future__ import annotations

from pathlib import Path

from .work_context import Artifacts
from .work_ledger import WorkError
from .vault import Vault

CONTRACT = "work-role-v1"


def require(store, *, host_id: str, model: str, role: str, fingerprints: dict, effort: str) -> list[str]:
    relevant = [r for r in store.runs_for(host_id, model, role)
                if r.scenario == CONTRACT and r.compatibility_fingerprint == fingerprints["compatibility"]
                and r.behavior_fingerprint == fingerprints["behavior"]
                and r.probe_validation.get("configured_effort", "") == effort]
    if (len(relevant) < 3 or any(r.outcome != "pass" for r in relevant)
            or not {1, 2, 3} <= {r.probe_validation.get("repeat") for r in relevant}):
        raise WorkError(f"WORK_ROLE_QUALIFICATION: {role} needs three passing nontrivial {effort or 'default'} runs")
    evidence = []
    for run in relevant:
        path = Path(run.artifact)
        if len(path.parents) < 4 or path.parent.name != "private" or path.parent.parent.name != "work" or path.parents[2].name != ".librarian":
            raise WorkError("work-role evidence has no valid artifact locator")
        value = Artifacts(Vault(path.parents[3])).get("work:" + path.stem)
        recorded = value.get("qualification", {})
        if (recorded.get("passed") is not True or recorded.get("role") != role or
                recorded.get("model") != model or recorded.get("configured_effort", "") != effort):
            raise WorkError("work-role evidence does not match its qualification record")
        evidence.append(run.id)
    return evidence
