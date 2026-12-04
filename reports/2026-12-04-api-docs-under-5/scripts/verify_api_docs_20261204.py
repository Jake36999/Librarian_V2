"""Check the 2026-12-04 API-documentation pass: captures complete for all 75 models, every model has at
least one card with exactly one section, and tracked cards lost no lines against git HEAD."""
import glob
import json
import os
import re
import subprocess

CAP = "G:/Librarian-work/api-docs-refresh/captures/2026-12-04"
REPO = "D:/Resource-Library"
HEAD = "## API documentation (DeepInfra, 2026-12-04)"
ids = json.load(open(f"{CAP}/under5.json", encoding="utf-8"))
problems = []
for mid in ids:
    f = mid.replace("/", "__")
    for p in (f"{CAP}/pages/{f}.json", f"{CAP}/schema/{f}.json", f"{CAP}/docs/{f}/openai-http.md"):
        if not os.path.exists(p):
            problems.append(f"missing capture {p}")
cards = {}
for c in glob.glob(f"{REPO}/10-Models/*.md"):
    t = open(c, encoding="utf-8").read()
    n = t.count(HEAD)
    if n > 1:
        problems.append(f"{os.path.basename(c)}: section {n} times")
    m = re.search(r"^\| Model id / status \| `([^`]+)`", t, re.M)
    if n == 1 and m:
        cards.setdefault(m.group(1), []).append(os.path.basename(c))
missing = [m for m in ids if m not in cards]
problems += [f"no card section for {m}" for m in missing]
diff = subprocess.run(["git", "-C", REPO, "diff", "--numstat", "--", "10-Models"], capture_output=True, text=True).stdout
deleted = [line for line in diff.splitlines() if line.split("\t")[1] != "0"]
problems += [f"lines deleted: {d}" for d in deleted]
print(f"{len(ids)} models; {sum(len(v) for v in cards.values())} card sections; tracked files changed: {len(diff.splitlines())}")
print("PROBLEMS:", problems or "none")
