"""Render docs/tracker/TRACKER.md from items.json and the verification ledger.

Usage:
    python docs/tracker/render.py           # write TRACKER.md
    python docs/tracker/render.py --check   # fail if TRACKER.md is stale or items are invalid
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ITEMS = HERE / "items.json"
TARGET = HERE / "TRACKER.md"
REQUIREMENTS = HERE.parent / "verification" / "requirements.json"
OPEN_CLASSES = {
    "open_implementation_or_gate": "open",
    "implemented_pending_qualification": "built, not yet qualified",
}
KIND_TITLES = {
    "milestone": "Milestones",
    "operation": "Operations and held items",
    "flag": "Flags",
    "research": "Research tickets",
}
REQUIRED = ("id", "kind", "title", "status", "milestone", "source", "detail")


def load_items(path: Path = ITEMS) -> dict:
    doc = json.loads(path.read_text(encoding="utf-8"))
    ids = set()
    for item in doc["items"]:
        missing = [k for k in REQUIRED if not str(item.get(k, "")).strip()]
        if missing:
            raise ValueError(f"{item.get('id', '?')}: missing {missing}")
        if item["id"] in ids:
            raise ValueError(f"duplicate id {item['id']}")
        ids.add(item["id"])
        if item["status"] not in doc["statuses"]:
            raise ValueError(f"{item['id']}: unknown status {item['status']}")
        if item["kind"] not in doc["kinds"]:
            raise ValueError(f"{item['id']}: unknown kind {item['kind']}")
    for item in doc["items"]:
        for dep in item.get("blocked_by", []):
            if dep not in ids:
                raise ValueError(f"{item['id']}: blocked_by unknown {dep}")
    return doc


def open_requirements(path: Path = REQUIREMENTS) -> dict[str, list[tuple[str, str]]]:
    rows = json.loads(path.read_text(encoding="utf-8"))["requirements"]
    out: dict[str, list[tuple[str, str]]] = {}
    for row in rows:
        label = OPEN_CLASSES.get(row["classification"])
        if label:
            out.setdefault(row["milestone"], []).append((row["id"], label))
    return out


def render(doc: dict, reqs: dict[str, list[tuple[str, str]]]) -> str:
    lines = [
        "# Work tracker",
        "",
        "Generated from `items.json` and `../verification/requirements.json` by `render.py`; do not edit by hand.",
        "Items record work and flags with their source. Policy lives in [Owner decisions](../verification/owner-decisions.md).",
        "",
    ]
    counts: dict[str, int] = {}
    for item in doc["items"]:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    lines.append("**By status:** " + ", ".join(f"{s.replace('_', ' ')} {counts[s]}" for s in doc["statuses"] if s in counts))
    lines.append("")
    for kind in doc["kinds"]:
        items = [i for i in doc["items"] if i["kind"] == kind]
        if not items:
            continue
        lines += [f"## {KIND_TITLES.get(kind, kind)}", "", "| ID | Item | Status | Milestone | Source |", "|---|---|---|---|---|"]
        for i in items:
            lines.append(f"| {i['id']} | {i['title']} | {i['status'].replace('_', ' ')} | {i['milestone']} | {i['source']} |")
        lines.append("")
        for i in items:
            lines.append(f"- **{i['id']}:** {i['detail']}")
            if i.get("blocked_by"):
                lines.append(f"  Blocked by: {', '.join(i['blocked_by'])}.")
            ms = i.get("requirements_milestone")
            if ms:
                rows = reqs.get(ms, [])
                built = sum(1 for _, label in rows if label != "open")
                lines.append(f"  Ledger requirements still to close at {ms}: {len(rows)} ({len(rows) - built} open, {built} built, not yet qualified).")
                if rows:
                    lines.append("  " + ", ".join(rid for rid, _ in rows) + ".")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    text = render(load_items(), open_requirements())
    if args.check:
        current = TARGET.read_text(encoding="utf-8").replace("\r\n", "\n") if TARGET.exists() else ""
        if current != text:
            print("Stale TRACKER.md: run python docs/tracker/render.py", file=sys.stderr)
            return 1
        print("TRACKER.md is current")
        return 0
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
