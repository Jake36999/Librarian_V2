"""Validate the checkpoint ledger and verify its generated Markdown projection."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INVENTORY = ROOT / "source-inventory.json"
SCOPES = ROOT / "scopes.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_events(validator):
    rows = []
    seen = set()
    for raw in (ROOT / "events.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(raw)
        validator.validate(row)
        if any(not value.strip() for value in row.values()):
            raise ValueError("Incomplete event")
        if row["id"] in seen or not re.fullmatch(
            r"^[0-9a-f]{64}$", row["sha256"]
        ):
            raise ValueError(f"Duplicate ID or invalid digest: {row['id']}")
        seen.add(row["id"])
        rows.append(row)
    return rows


def source_digest(source, root):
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


def verify_hashes(rows, inventory, root=ROOT):
    """Check available source bytes; missing external/archive files stay explicit."""
    checks = {}
    source_status = {}
    for row in rows:
        key = row["source"]
        if key not in checks:
            checks[key] = source_digest(key, root)
        actual = checks[key]
        if actual is None:
            print(f"SOURCE UNAVAILABLE: {row['id']}\t{row['source']}")
            source_status[row["id"]] = "UNVERIFIABLE; SOURCE UNAVAILABLE"
            continue
        if actual is not None and actual != row["sha256"]:
            if row["id"] == "OWNER-CP1":
                source_status[row["id"]] = "STALE; NON-AUTHORITATIVE"
                print(
                    "STALE OWNER-CP1: NON-AUTHORITATIVE; source hash differs; "
                    "historical event left unchanged",
                    flush=True,
                )
                continue
            raise ValueError(
                f"Source hash mismatch for {row['id']}: {row['source']} "
                f"(recorded {row['sha256']}, actual {actual})"
            )

    # Inventory digests are independent of event receipts and must agree when
    # their source bytes are available.
    for item in inventory.get("sources", []):
        actual = source_digest(item["path"], root)
        if actual is None:
            print(f"INVENTORY SOURCE UNAVAILABLE: {item['path']}")
        elif actual != item["sha256"]:
            raise ValueError(
                f"Inventory source hash mismatch: {item['path']} "
                f"(recorded {item['sha256']}, actual {actual})"
            )
    return source_status

def uncovered(inventory):
    events = [json.loads(line) for line in (ROOT / "events.jsonl").read_text(encoding="utf8").splitlines()]
    cited = {row["id"] for row in events}
    for group, items in inventory.items():
        if not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict) and "id" in item and item["id"] not in cited:
                print(f"uncovered ID\t{group}\t{item['id']}\t{item.get('status', 'unknown')}")
    cited_sources = {row["source"] for row in events}
    for source in inventory.get("sources", []):
        if source["path"] not in cited_sources:
            print(f"uncovered source\t{source['path']}")


def impact(paths, scopes):
    """Report only reviewed mappings; unknown paths stay uncovered."""
    mapping = {
        path.replace("\\", "/").casefold(): entry
        for path, entry in scopes.get("paths", {}).items()
    }
    for changed in sorted({p.replace("\\", "/").casefold() for p in paths}):
        entry = mapping.get(changed)
        if entry is None:
            print(f"UNCOVERED\t{changed}\tno reviewed scope mapping; impact unknown")
            continue
        for receipt in entry.get("receipts", []):
            print(f"AFFECTED\t{changed}\t{receipt['id']}\t{receipt['reason']}")
        for receipt in entry.get("review_required", []):
            print(f"REVIEW REQUIRED\t{changed}\t{receipt['id']}\t{receipt['reason']}")


def projection_row(row, source_status):
    state = row["state"]
    status = source_status.get(row["id"])
    if status:
        state = f"{state} ({status})"
    return "| " + " | ".join(
        value.replace("|", "&#124;")
        for value in (row["id"], row["summary"], state, row["invalidate_on"])
    ) + " |"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--impact", nargs="*", metavar="PATH", help="report receipt IDs potentially affected by changed paths")
    parser.add_argument("--uncovered", action="store_true", help="list inventory IDs and sources not represented by events")
    args = parser.parse_args()
    schema = json.loads((ROOT / "schema.json").read_text(encoding="utf8"))
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator(schema)
    rows = load_events(validator)
    inventory = json.loads(INVENTORY.read_text(encoding="utf8"))
    source_status = verify_hashes(rows, inventory)
    if args.uncovered:
        uncovered(inventory)
    if args.impact is not None:
        impact(args.impact, json.loads(SCOPES.read_text(encoding="utf8")))
    lines = ["# Verification status", "",
             "GA-01 through GA-25 describe the frozen baseline investigation; later branch receipts "
             "record subsequent work. A receipt does not by itself close the whole obligation.", "",
             "| ID | Obligation or result | State | Invalidate on |", "|---|---|---|---|"]
    for row in rows:
        lines.append(projection_row(row, source_status))
    projection = chr(10).join(lines) + chr(10)
    target = ROOT / "STATUS.md"
    if args.render:
        target.write_text(projection, encoding="utf8")
    elif target.read_text(encoding="utf8") != projection:
        raise ValueError("Stale STATUS.md")

if __name__ == "__main__":
    main()
