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
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator(schema)
    seen = set()
    lines = ["# Verification status", "",
             "GA-01 through GA-25 describe the frozen baseline investigation; later branch receipts "
             "record subsequent work. A receipt does not by itself close the whole obligation.", "",
             "| ID | Obligation or result | State | Invalidate on |", "|---|---|---|---|"]
    for raw in (ROOT / "events.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(raw)
        validator.validate(row)
        if any(not value.strip() for value in row.values()):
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
