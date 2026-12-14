"""Validate the canonical verification ledger, requirements register, scope map, and Markdown projection."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INVENTORY = ROOT / "source-inventory.json"
SCOPES = ROOT / "scopes.json"
REQUIREMENTS = ROOT / "requirements.json"

VALID_CLASSIFICATIONS = frozenset({
    "retained_and_verified",
    "implemented_pending_qualification",
    "open_implementation_or_gate",
    "accepted_disposition_or_retired",
})
TRIVIAL_DISPOSITIONS = frozenset({
    "old", "archived", "same commit", "paths inventoried", "tbd", "none", "n/a",
})
PROOF_CLASS_REQUIRED_FIELDS = {
    "source": ("commit",),
    "installed": ("commit", "wheel_sha256", "driver", "fixture"),
    "live": ("commit", "wheel_sha256", "driver", "fixture", "cost_usd"),
    "release": ("commit", "wheel_sha256"),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_events(validator) -> list[dict]:
    rows = []
    seen = set()
    for raw in (ROOT / "events.jsonl").read_text(encoding="utf8").splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        validator.validate(row)
        for key, value in row.items():
            if isinstance(value, str) and not value.strip():
                raise ValueError("Incomplete event")
        if row["id"] in seen or not re.fullmatch(r"^[0-9a-f]{64}$", row["sha256"]):
            raise ValueError(f"Duplicate ID or invalid digest: {row['id']}")
        proof_class = row.get("proof_class")
        if proof_class in PROOF_CLASS_REQUIRED_FIELDS:
            for field in PROOF_CLASS_REQUIRED_FIELDS[proof_class]:
                if field not in row:
                    raise ValueError(
                        f"Event {row['id']} with proof_class={proof_class!r} is missing required identity field {field!r}"
                    )
        seen.add(row["id"])
        rows.append(row)
    return rows


def source_digest(source: str, root: Path) -> str | None:
    """SHA-256 of a local file or a blob at an exact Git commit; None if unavailable."""
    if source.startswith("git:"):
        match = re.fullmatch(r"git:([0-9a-f]{40}):(.+)", source)
        if not match or match.group(2).startswith("/"):
            raise ValueError(f"Invalid Git source locator: {source}")
        commit, path = match.groups()
        repo = root.parent.parent

        def git(*args):
            return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=False)

        kind = git("cat-file", "-t", commit)
        if kind.returncode:
            return None
        if kind.stdout.strip() != b"commit":
            raise ValueError(f"Git source identity is not a commit: {commit}")
        blob = git("cat-file", "blob", f"{commit}:{path}")
        return hashlib.sha256(blob.stdout).hexdigest() if blob.returncode == 0 else None
    path = Path(source)
    if not path.is_absolute():
        path = root.parent.parent / path
    return digest(path) if path.is_file() else None


def verify_hashes(rows: list[dict], inventory: dict, root: Path = ROOT, req_doc: dict | None = None) -> dict[str, str]:
    """Check available source bytes; missing external/archive files stay explicit."""
    superseded_by: dict[str, str] = {}
    for row in rows:
        for old_id in row.get("supersedes", []):
            superseded_by[old_id] = row["id"]

    checks: dict[str, str | None] = {}
    source_status: dict[str, str] = {}
    for row in rows:
        key = row["source"]
        if key not in checks:
            checks[key] = source_digest(key, root)
        actual = checks[key]
        if actual is None:
            print(f"SOURCE UNAVAILABLE: {row['id']}\t{row['source']}")
            source_status[row["id"]] = "UNVERIFIABLE; SOURCE UNAVAILABLE"
            continue
        if actual != row["sha256"]:
            if row["id"] == "OWNER-CP1":
                source_status[row["id"]] = "STALE; NON-AUTHORITATIVE"
                print(
                    "STALE OWNER-CP1: NON-AUTHORITATIVE; source hash differs; "
                    "historical event left unchanged",
                    flush=True,
                )
                continue
            if row["id"] in superseded_by:
                newer = superseded_by[row["id"]]
                source_status[row["id"]] = f"SUPERSEDED BY {newer}"
                print(
                    f"SUPERSEDED {row['id']}: superseded by {newer}; historical event left unchanged",
                    flush=True,
                )
                continue
            raise ValueError(
                f"Source hash mismatch for {row['id']}: {row['source']} "
                f"(recorded {row['sha256']}, actual {actual})"
            )
        if row["id"] in superseded_by:
            source_status[row["id"]] = f"SUPERSEDED BY {superseded_by[row['id']]}"

    for item in inventory.get("sources", []):
        actual = source_digest(item["path"], root)
        if actual is None:
            print(f"INVENTORY SOURCE UNAVAILABLE: {item['path']}")
        elif actual != item["sha256"]:
            raise ValueError(
                f"Inventory source hash mismatch: {item['path']} "
                f"(recorded {item['sha256']}, actual {actual})"
            )

    if req_doc is not None:
        for frozen in req_doc.get("frozen_investigations", []):
            actual = source_digest(frozen["path"], root)
            if actual is None:
                print(f"FROZEN SOURCE UNAVAILABLE: {frozen['id']}\t{frozen['path']}")
            elif actual != frozen["sha256"]:
                raise ValueError(
                    f"Frozen investigation hash mismatch for {frozen['id']}: {frozen['path']} "
                    f"(recorded {frozen['sha256']}, actual {actual})"
                )
    return source_status


def validate_requirements(req_doc: dict, rows: list[dict], source_status: dict[str, str], root: Path = ROOT) -> dict[str, int]:
    """Verify canonical 4-class requirements coverage, witnesses, proof_refs, and authority rules."""
    repo = root.parent.parent
    event_by_id = {row["id"]: row for row in rows}
    reqs = req_doc.get("requirements")
    if not isinstance(reqs, list) or not reqs:
        raise ValueError("requirements.json must define a non-empty requirements list")

    seen_ids: set[str] = set()
    family_counts: dict[str, int] = {}
    auth_checks: dict[str, str | None] = {}
    for req in reqs:
        for field in (
            "id", "family", "aliases", "authority", "classification", "disposition",
            "owner", "public_caller", "code_witnesses", "proof_refs", "remaining_work", "milestone",
        ):
            if field not in req:
                raise ValueError(f"Requirement missing required field {field!r}: {req.get('id')}")
        rid = req["id"]
        if rid in seen_ids:
            raise ValueError(f"Duplicate requirement ID: {rid}")
        seen_ids.add(rid)
        family = req["family"]
        family_counts[family] = family_counts.get(family, 0) + 1

        cls = req["classification"]
        if cls not in VALID_CLASSIFICATIONS:
            raise ValueError(f"Invalid classification {cls!r} on {rid}")
        disp = str(req["disposition"]).strip()
        if len(disp) < 12 or disp.casefold() in TRIVIAL_DISPOSITIONS:
            raise ValueError(f"Insufficient semantic disposition on {rid}: {disp!r}")

        wits = req["code_witnesses"]
        if not isinstance(wits, list) or not wits:
            raise ValueError(f"Requirement {rid} must list at least one code_witness")
        for witness in wits:
            if not (repo / witness).exists():
                raise ValueError(f"Missing code witness {witness!r} on {rid}")

        proof_refs = req["proof_refs"]
        if not isinstance(proof_refs, list) or not proof_refs:
            raise ValueError(f"Requirement {rid} must reference at least one proof or authority event")
        for pid in proof_refs:
            if pid not in event_by_id:
                raise ValueError(f"Requirement {rid} references unknown event {pid!r}")
        if all(
            source_status.get(pid, "").startswith(("STALE; NON-AUTHORITATIVE", "SUPERSEDED BY "))
            for pid in proof_refs
        ):
            raise ValueError(
                f"Requirement {rid} relies solely on stale/superseded event(s): {proof_refs}"
            )

        auth = req["authority"]
        src = auth.get("source", "")
        if src not in auth_checks:
            auth_checks[src] = source_digest(src, root) if src else None
        actual = auth_checks[src]
        if actual is not None and actual != auth.get("sha256"):
            raise ValueError(f"Authority hash mismatch for {rid}: {src}")

    expected_counts = req_doc.get("expected_family_counts", {})
    for fam, count in expected_counts.items():
        if family_counts.get(fam, 0) != count:
            raise ValueError(
                f"Requirement family {fam!r} expected {count} entries, found {family_counts.get(fam, 0)}"
            )
    return family_counts


def uncovered(inventory: dict, rows: list[dict], req_doc: dict | None = None) -> int:
    cited = {row["id"] for row in rows}
    cited_sources = {row["source"] for row in rows}
    if req_doc is not None:
        for req in req_doc.get("requirements", []):
            cited.add(req["id"])
            for alias in req.get("aliases", []):
                cited.add(alias)
            src = (req.get("authority") or {}).get("source")
            if src:
                cited_sources.add(src)
        for frozen in req_doc.get("frozen_investigations", []):
            cited_sources.add(frozen["path"])

    misses = 0
    for group in ("ids", "qualified_entries", "contracts"):
        for item in inventory.get(group, []):
            if isinstance(item, dict) and "id" in item and item["id"] not in cited:
                print(f"uncovered ID\t{group}\t{item['id']}\t{item.get('status', 'unknown')}")
                misses += 1
    for source in inventory.get("sources", []):
        if source["path"] not in cited_sources:
            print(f"uncovered source\t{source['path']}")
            misses += 1
    return misses


def _match_scope_entry(norm_path: str, mapping: dict, prefix_list: list[tuple[str, dict]]):
    entry = mapping.get(norm_path)
    if entry is not None:
        return entry
    for prefix, prefix_entry in prefix_list:
        if norm_path.startswith(prefix):
            return prefix_entry
    return None


def impact(paths: list[str], scopes: dict) -> int:
    """Report reviewed mappings (exact path first, then longest prefix); unknown paths fail closed."""
    mapping = {
        path.replace("\\", "/").casefold(): entry
        for path, entry in scopes.get("paths", {}).items()
    }
    prefix_list = sorted(
        (
            (prefix.replace("\\", "/").casefold(), entry)
            for prefix, entry in scopes.get("prefixes", {}).items()
        ),
        key=lambda item: len(item[0]),
        reverse=True,
    )
    uncovered_count = 0
    for changed in sorted({p.replace("\\", "/").casefold() for p in paths}):
        entry = _match_scope_entry(changed, mapping, prefix_list)
        if entry is None:
            print(f"UNCOVERED\t{changed}\tno reviewed scope mapping; impact unknown")
            uncovered_count += 1
            continue
        if entry.get("docs_only"):
            print(f"DOCS ONLY\t{changed}\tNONE\t{entry.get('reason', 'Documentation-only change; retain runtime proofs.')}")
            continue
        for receipt in entry.get("receipts", []):
            print(f"AFFECTED\t{changed}\t{receipt['id']}\t{receipt['reason']}")
        for receipt in entry.get("review_required", []):
            print(f"REVIEW REQUIRED\t{changed}\t{receipt['id']}\t{receipt['reason']}")
    return uncovered_count


def projection_row(row: dict, source_status: dict[str, str]) -> str:
    state = row["state"]
    status = source_status.get(row["id"])
    if status:
        state = f"{state} ({status})"
    return "| " + " | ".join(
        value.replace("|", "&#124;")
        for value in (row["id"], row["summary"], state, row["invalidate_on"])
    ) + " |"


def render_projection(rows: list[dict], source_status: dict[str, str], req_doc: dict | None = None) -> str:
    lines = [
        "# Verification status",
        "",
        "GA-01 through GA-25 describe the frozen baseline investigation; later branch receipts "
        "record subsequent work. A receipt does not by itself close the whole obligation.",
        "",
    ]
    if req_doc is not None:
        counts_by_class: dict[str, int] = {}
        counts_by_ms: dict[str, int] = {}
        for req in req_doc.get("requirements", []):
            cls = req["classification"]
            ms = req["milestone"]
            counts_by_class[cls] = counts_by_class.get(cls, 0) + 1
            counts_by_ms[ms] = counts_by_ms.get(ms, 0) + 1
        lines.extend([
            "## Canonical requirement coverage summary",
            "",
            "| Dimension | Bucket | Count |",
            "|---|---|---:|",
        ])
        for cls in sorted(VALID_CLASSIFICATIONS):
            lines.append(f"| Classification | {cls} | {counts_by_class.get(cls, 0)} |")
        for ms in sorted(counts_by_ms):
            lines.append(f"| Milestone | {ms} | {counts_by_ms[ms]} |")
        lines.extend([
            f"| Total accounted requirements | ALL | {len(req_doc.get('requirements', []))} |",
            "",
            "## Event and receipt ledger",
            "",
        ])
    lines.extend([
        "| ID | Obligation or result | State | Invalidate on |",
        "|---|---|---|---|",
    ])
    for row in rows:
        lines.append(projection_row(row, source_status))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--impact", nargs="*", metavar="PATH", help="report receipt IDs potentially affected by changed paths")
    parser.add_argument("--git-diff", metavar="RANGE", help="inspect changed paths from `git diff --name-only RANGE`")
    parser.add_argument("--require-covered", action="store_true", help="exit non-zero if --impact or --git-diff finds any UNCOVERED path")
    parser.add_argument("--uncovered", action="store_true", help="list inventory IDs and sources not represented by events/requirements")
    args = parser.parse_args()
    schema = json.loads((ROOT / "schema.json").read_text(encoding="utf8"))
    from jsonschema import Draft202012Validator

    validator = Draft202012Validator(schema)
    rows = load_events(validator)
    inventory = json.loads(INVENTORY.read_text(encoding="utf8"))
    req_doc = json.loads(REQUIREMENTS.read_text(encoding="utf8")) if REQUIREMENTS.is_file() else None
    source_status = verify_hashes(rows, inventory, root=ROOT, req_doc=req_doc)
    if req_doc is not None:
        validate_requirements(req_doc, rows, source_status, root=ROOT)

    if args.uncovered:
        misses = uncovered(inventory, rows, req_doc=req_doc)
        if misses:
            sys.exit(1)

    impact_paths = list(args.impact) if args.impact is not None else []
    if args.git_diff:
        repo = ROOT.parent.parent
        proc = subprocess.run(
            ["git", "-C", str(repo), "diff", "--name-only", args.git_diff],
            capture_output=True, text=True, check=True,
        )
        impact_paths.extend(line.strip() for line in proc.stdout.splitlines() if line.strip())

    if args.impact is not None or args.git_diff:
        uncovered_paths = impact(impact_paths, json.loads(SCOPES.read_text(encoding="utf8")))
        if args.require_covered and uncovered_paths:
            sys.exit(1)

    projection = render_projection(rows, source_status, req_doc=req_doc)
    target = ROOT / "STATUS.md"
    if args.render:
        target.write_text(projection, encoding="utf8")
    elif target.read_text(encoding="utf8") != projection:
        raise ValueError("Stale STATUS.md")


if __name__ == "__main__":
    main()
