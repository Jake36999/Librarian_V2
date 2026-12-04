"""Plan the 72-run study and aggregate observed receipts without inventing savings."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import statistics

CONDITIONS = ("direct", "interactive", "prepared_cold", "prepared_reused")


def plan(workloads: list[dict], *, study_usd: float = 15, qualification_usd: float = 2,
         demonstrations_usd: float = 3, total_usd: float = 20) -> dict:
    """Budgets are the Owner's (2026-12-04: study $15, total $20). The study stops at its
    cap; runs it cannot afford stay not_run and are never extrapolated."""
    if not 0 < study_usd <= total_usd or qualification_usd + demonstrations_usd + study_usd > total_usd:
        raise ValueError("the study, qualification and demonstration caps must fit inside the total")
    if (len(workloads) != 6 or len({w["id"] for w in workloads}) != 6 or
            any(sum(w["kind"] == kind for w in workloads) != 3 for kind in ("development", "research"))):
        raise ValueError("select three development and three research workloads with unique ids")
    digest = hashlib.sha256(json.dumps(workloads, sort_keys=True).encode()).hexdigest()
    runs = []
    for task_index, task in enumerate(workloads):
        for repeat in range(3):
            start = (task_index + repeat) % len(CONDITIONS)
            for condition in (*CONDITIONS[start:], *CONDITIONS[:start]):
                runs.append({"id": f"{task['id']}:{condition}:{repeat + 1}", "task_id": task["id"],
                             "kind": task["kind"], "condition": condition, "repeat": repeat + 1,
                             "provider_budget_usd": round(study_usd / 72, 6), "status": "not_run"})
    return {"schema_version": 1, "workload_sha256": digest, "workloads": workloads, "runs": runs,
            "budgets_usd": {"qualification": qualification_usd, "demonstrations": demonstrations_usd,
                            "study": study_usd, "total": total_usd},
            "outside_tier0_cost": "separate; unknown unless measured"}


def summarize(study: dict, receipts: list[dict]) -> dict:
    expected = {r["id"]: r for r in study["runs"]}
    observed = {}
    for receipt in receipts:
        identity = receipt["id"]
        if identity not in expected or identity in observed:
            raise ValueError("unknown or duplicate study receipt: " + identity)
        if receipt.get("workload_sha256") != study["workload_sha256"]:
            raise ValueError("receipt was measured against different workloads")
        if receipt.get("status") == "accepted" and not (
                receipt.get("oracle_accepted") is True and receipt.get("oracle_independent") is True
                and receipt.get("oracle_evidence") and receipt.get("acceptance_evidence")):
            raise ValueError("accepted results require independent review and acceptance evidence")
        observed[identity] = receipt
    output = {"expected_runs": len(expected), "observed_runs": len(observed),
              "not_run": len(expected) - len(observed), "conditions": {},
              "efficiency_claim": "not established by incomplete or unmetered observations"}
    for kind in ("development", "research"):
        for condition in CONDITIONS:
            rows = [r for identity, r in observed.items() if expected[identity]["kind"] == kind
                    and expected[identity]["condition"] == condition]
            def median(field):
                values = [r.get(field) for r in rows]
                return statistics.median(values) if values and all(type(v) in (int, float) for v in values) else None
            output["conditions"][kind + ":" + condition] = {
                "runs": len(rows), "accepted": sum(r.get("status") == "accepted" for r in rows),
                "tier0_active_seconds_median": median("tier0_active_seconds"),
                "tier0_tokens_median": median("tier0_tokens"),
                "provider_attempts_median": median("provider_attempts"), "model_rounds_median": median("model_rounds"),
                "preparation_seconds_median": median("preparation_seconds"),
                "elapsed_seconds_median": median("elapsed_seconds"),
                "provider_cost_known_subtotal_usd": sum(r.get("provider_cost_usd") or 0 for r in rows),
                "provider_cost_unknown_runs": sum(r.get("provider_cost_usd") is None for r in rows)}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workloads", type=Path)
    parser.add_argument("--study", type=Path)
    parser.add_argument("--receipts", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--study-usd", type=float, default=15)
    parser.add_argument("--total-usd", type=float, default=20)
    args = parser.parse_args()
    if args.workloads:
        result = plan(json.loads(args.workloads.read_text(encoding="utf-8")),
                      study_usd=args.study_usd, total_usd=args.total_usd)
    elif args.study and args.receipts:
        result = summarize(json.loads(args.study.read_text(encoding="utf-8")),
                           [json.loads(p.read_text(encoding="utf-8")) for p in args.receipts.glob("*.json")])
    else:
        parser.error("provide --workloads or both --study and --receipts")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
