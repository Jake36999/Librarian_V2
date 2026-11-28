"""Prepare a DELEG-06 admission from an open code-change ticket.

The helper does not choose scope, reviewers, tests or spend. Those are supplied
in ticket evidence by the lead after checking the code graph and the failure
oracle. It verifies that writable files are among the recorded graph
dependants and hashes protected fixtures from the admitted Git revision.
"""
from __future__ import annotations

import hashlib
import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping


def _git(repo: Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(repo), *args], check=True,
                            capture_output=True)
    return result.stdout


def _hash_at(repo: Path, revision: str, path: str) -> str:
    data = _git(repo, "show", f"{revision}:{path}")
    return hashlib.sha256(data).hexdigest()


def build_package(ticket: Mapping[str, Any], repo: Path) -> dict[str, Any]:
    """Build and validate the immutable admission portion of one code-change package."""
    if ticket.get("class") != "code_change" or ticket.get("status") != "open":
        raise ValueError("package preparation requires an open code_change ticket")
    evidence = ticket.get("evidence")
    if not isinstance(evidence, Mapping):
        raise ValueError("ticket evidence must contain the approved code-graph scope and brief")
    required = ("objective", "graph", "write_targets", "read_targets", "forbidden_targets",
                "preserve", "checks", "acceptance_predicates", "budget", "roles",
                "stop_conditions", "documentation_consequence")
    missing = [key for key in required if key not in evidence]
    if missing:
        raise ValueError(f"code_change ticket lacks package evidence: {', '.join(missing)}")
    graph = evidence["graph"]
    if not isinstance(graph, Mapping) or not graph.get("graph_id") or not graph.get("snapshot_id"):
        raise ValueError("code graph evidence must name graph_id and snapshot_id")
    dependants = graph.get("dependants")
    if not isinstance(dependants, list) or not dependants:
        raise ValueError("code graph evidence must include dependant paths")

    def paths(key: str) -> list[str]:
        values = evidence[key]
        if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
            raise ValueError(f"{key} must be a list of repository-relative paths")
        return list(dict.fromkeys(v.replace("\\", "/") for v in values))

    dependants_paths = {str(row.get("path", "")).replace("\\", "/")
                        for row in dependants if isinstance(row, Mapping)}
    writes = paths("write_targets")
    reads = paths("read_targets")
    if not writes or not set(writes) <= dependants_paths:
        raise ValueError("every write target must be an evidenced code-graph dependant")
    if not set(writes) <= set(reads):
        raise ValueError("every write target must also be an explicit read target")
    for path in (*writes, *reads, *paths("forbidden_targets")):
        candidate = Path(path)
        if candidate.is_absolute() or ".." in candidate.parts or "\\" in path:
            raise ValueError(f"unsafe repository path {path!r}")

    base = str(evidence.get("base_revision") or _git(repo, "rev-parse", "HEAD").decode().strip())
    try:
        _git(repo, "cat-file", "-e", f"{base}^{{commit}}")
    except subprocess.CalledProcessError as exc:
        raise ValueError("base_revision is not a commit in the target repository") from exc
    protected = evidence.get("protected_targets")
    if not isinstance(protected, list) or not protected:
        raise ValueError("implementation packages need protected acceptance fixtures")
    protected_targets = []
    for item in protected:
        if not isinstance(item, Mapping) or not item.get("path"):
            raise ValueError("protected targets must name committed fixture paths")
        path = str(item["path"]).replace("\\", "/")
        if Path(path).is_absolute() or ".." in Path(path).parts or "\\" in path:
            raise ValueError(f"unsafe protected path {path!r}")
        protected_targets.append({"path": path, "sha256": _hash_at(repo, base, path)})
    if set(writes) & {item["path"] for item in protected_targets}:
        raise ValueError("a protected target cannot be writable")

    admission = {
        "package_id": str(evidence.get("package_id") or f"{ticket['id']}-wp1"),
        "task_id": str(ticket["id"]),
        "objective": str(evidence["objective"]),
        "class": "implementation",
        "base_revision": base,
        "write_targets": writes,
        "read_targets": reads,
        "forbidden_targets": paths("forbidden_targets"),
        "protected_targets": protected_targets,
        "preserve": list(evidence["preserve"]),
        "checks": list(evidence["checks"]),
        "acceptance_predicates": list(evidence["acceptance_predicates"]),
        "environment": {
            "python": str(evidence.get("python", "3.11")),
            "venv": str(evidence.get("venv", ".venv")),
            "dependency_sha256": _hash_at(repo, base, "pyproject.toml"),
        },
        "owner_host_gate": bool(evidence.get("owner_host_gate", False)),
        "roles": dict(evidence["roles"]),
        "budget": dict(evidence["budget"]),
        "stop_conditions": list(evidence["stop_conditions"]),
        "documentation_consequence": (
            str(evidence["documentation_consequence"])
            + f" Graph scope: {graph['graph_id']} snapshot {graph['snapshot_id']}; "
            + f"dependants: {', '.join(sorted(dependants_paths))}."
        ),
    }
    # Graph provenance is preserved in the ticket history and in the completion
    # report; the DELEG-11 package itself remains schema-exact.
    package = {"schema_version": 1, "admission": admission}

    scripts = Path(__file__).resolve().parent
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    import check_work_package
    errors = check_work_package.check(package)
    if errors:
        raise ValueError("invalid DELEG-06 admission: " + "; ".join(errors))
    return package


def build_from_vault(vault_root: Path, ticket_id: str, repo: Path) -> dict[str, Any]:
    """Read one open ticket from the vault and prepare its admission."""
    src = Path(__file__).resolve().parents[1] / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    from resource_librarian.tickets import TicketStore
    from resource_librarian.vault import Vault

    ticket = TicketStore(Vault(vault_root)).get(ticket_id)
    return build_package(ticket, repo)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True, help="library root containing .librarian/tickets.json")
    parser.add_argument("--ticket-id", required=True, help="open code_change ticket ID")
    parser.add_argument("--repo", type=Path, required=True, help="repository checkout used for graph paths and checks")
    parser.add_argument("--out", type=Path, required=True, help="new admission JSON path")
    args = parser.parse_args(argv)
    package = build_from_vault(args.vault, args.ticket_id, args.repo)
    if args.out.exists():
        raise FileExistsError(f"refusing to overwrite existing admission: {args.out}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"prepared {package['admission']['package_id']} for {args.ticket_id}: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
