"""Regression tests for folder-card roll-up, on-demand split, and exclusion safety (FND-40 / D17)."""
from __future__ import annotations

import json
import time

from resource_librarian.folder_review import FolderReview, decision_for
from resource_librarian.init import init
from resource_librarian.staging import StagingStore
from resource_librarian.vault import Vault


def _planner(found):
    return {
        "plan_version": "workspace-init-v1",
        "shared_survey_fingerprint": found.fingerprint,
        "excluded": [
            {"rel": f"pkg/mod_{i}/__pycache__", "reason": "hygiene"}
            for i in range(20)
        ],
        "partitions": [
            {
                "key": "residual",
                "subtrees": [],
                "file_counts": {".md": 1},
                "bytes": 10,
                "suggestion": {"purpose": "own-current", "reasons": ["residual"]},
            },
            {
                "key": "pkg",
                "subtrees": ["pkg"],
                "file_counts": {".py": 200},
                "bytes": 2000,
                "suggestion": {"purpose": "own-current", "reasons": ["code"]},
            },
        ],
    }


def test_200_subfolder_tree_suppresses_over_emission_while_preserving_exclusions(tmp_path) -> None:
    lib_root = tmp_path / "lib"
    init(lib_root)
    vault = Vault(lib_root)
    source = tmp_path / "repo"
    for i in range(200):
        mod = source / "pkg" / f"mod_{i}"
        mod.mkdir(parents=True, exist_ok=True)
        (mod / "mod.py").write_text(f"def fn_{i}(): return {i}\n", encoding="utf-8")
        if i < 20:
            cache = mod / "__pycache__"
            cache.mkdir(parents=True, exist_ok=True)
            (cache / "mod.cpython-313.pyc").write_text("x", encoding="utf-8")

    review = FolderReview(vault, planner=_planner, applier=lambda _: {"graphs": []})
    t0 = time.perf_counter()
    res = review.survey(source)
    staging_load_start = time.perf_counter()
    listed = StagingStore(vault).summaries("folder")
    staging_elapsed = time.perf_counter() - staging_load_start
    total_elapsed = time.perf_counter() - t0

    # 220 subfolders/exclusions collapse to only the 2 root/partition cards (>99% reduction).
    assert len(res["cards"]) == 2
    assert len(listed) == 2
    assert staging_elapsed < 1.0
    assert total_elapsed < 10.0

    # Auto-excluded hygiene folders stay protected without needing staged cards.
    excluded = decision_for(vault, source / "pkg" / "mod_0" / "__pycache__" / "mod.cpython-313.pyc")
    assert excluded is not None and excluded["purpose"] == "exclude"

    # Survey metadata retains inherited subfolders for on-demand inspection and splitting.
    surveys = json.loads((vault.librarian / "folder-surveys.json").read_text(encoding="utf-8"))
    meta = surveys[str(source.resolve())]
    assert len(meta["inherited"]) == 200
    assert len(meta["excluded"]) == 20

    # Explicit on-demand split creates a reviewable card, and resurvey preserves it.
    split_card = review.split_subfolder(source, "pkg/mod_7")
    assert split_card["path"] == "pkg/mod_7"
    assert split_card["inherited"] is False
    assert split_card["split_from"] == "pkg"
    res2 = review.survey(source)
    assert any(c["path"] == "pkg/mod_7" for c in res2["cards"])
