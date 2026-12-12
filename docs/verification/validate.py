"""Validate the checkpoint ledger and verify its generated Markdown projection."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    schema = json.loads((ROOT / "schema.json").read_text(encoding="utf8"))
    fields = set(schema["required"])
    seen = set()
    lines = ["# Verification status", "", "| ID | Obligation or result | State | Invalidate on |", "|---|---|---|---|"]
    for raw in (ROOT / "events.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(raw)
        if set(row) != fields or any(not isinstance(v, str) or not v.strip() for v in row.values()):
            raise ValueError("Incomplete event")
        if row["id"] in seen or not re.fullmatch(schema["properties"]["sha256"]["pattern"], row["sha256"]):
            raise ValueError(f"Duplicate ID or invalid digest: {row['id']}")
        seen.add(row["id"])
        lines.append("| " + " | ".join(row[k].replace("|", "&#124;") for k in ("id", "summary", "state", "invalidate_on")) + " |")
    projection = chr(10).join(lines) + chr(10)
    target = ROOT / "STATUS.md"
    if args.render:
        target.write_text(projection, encoding="utf8")
    elif target.read_text(encoding="utf8") != projection:
        raise ValueError("Stale STATUS.md")

if __name__ == "__main__":
    main()
