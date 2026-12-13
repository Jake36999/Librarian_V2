"""Focused tests for verification-ledger hash and scope reporting."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import validate


def event(event_id, source, sha256):
    return {
        "id": event_id,
        "source": source,
        "sha256": sha256,
        "summary": "test event",
        "state": "recorded",
        "invalidate_on": "test changes",
    }


class LedgerChecks(unittest.TestCase):
    def test_changed_owner_source_is_stale_without_mutating_event(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "docs" / "verification"
            source = root / "owner-decisions.md"
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text("new owner decision\n", encoding="utf8")
            row = event("OWNER-CP1", "docs/verification/owner-decisions.md", "0" * 64)
            original = dict(row)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                stale = validate.verify_hashes([row], {"sources": []}, root=root)
            self.assertEqual(stale, {"OWNER-CP1": "STALE; NON-AUTHORITATIVE"})
            self.assertEqual(row, original)
            self.assertIn("NON-AUTHORITATIVE", output.getvalue())
            self.assertIn("STALE; NON-AUTHORITATIVE", validate.projection_row(row, stale))

    def test_changed_non_owner_source_fails_hash_check(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "docs" / "verification"
            source = Path(directory) / "fixture.md"
            source.write_text("changed", encoding="utf8")
            row = event("R1", str(source), "0" * 64)
            with self.assertRaisesRegex(ValueError, "Source hash mismatch for R1"):
                validate.verify_hashes([row], {"sources": []}, root=root)

    def test_missing_source_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "docs" / "verification"
            row = event("R1", str(Path(directory) / "missing.md"), "0" * 64)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                stale = validate.verify_hashes([row], {"sources": []}, root=root)
            self.assertEqual(stale, {"R1": "UNVERIFIABLE; SOURCE UNAVAILABLE"})
            self.assertIn("SOURCE UNAVAILABLE: R1", output.getvalue())
            rendered = validate.projection_row(row, stale)
            self.assertIn("UNVERIFIABLE; SOURCE UNAVAILABLE", rendered)
            self.assertNotIn("STALE", rendered)

    def test_work_ui_scope_and_unknown_path(self):
        scopes = {"paths": {"ui/src/work.ts": {"receipts": [
            {"id": "BRANCH-WORK-PAGING", "reason": "paging"}
        ]}}}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            validate.impact(["ui/src/work.ts", "src/other.py"], scopes)
        text = output.getvalue()
        self.assertIn("AFFECTED\tui/src/work.ts\tBRANCH-WORK-PAGING\tpaging", text)
        self.assertIn("UNCOVERED\tsrc/other.py", text)
        self.assertNotIn("NO_MATCHING_RECEIPT", text)

    def test_shared_agent_runtime_scope_requires_applicability_review(self):
        scopes = json.loads(validate.SCOPES.read_text(encoding="utf8"))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            validate.impact(["src/resource_librarian/agent_runtime.py"], scopes)
        text = output.getvalue()
        for receipt_id in ("CHAT", "RESEARCH", "INGEST", "BRANCH-BUNDLE-CAP"):
            self.assertIn(f"REVIEW REQUIRED\tsrc/resource_librarian/agent_runtime.py\t{receipt_id}", text)
        self.assertNotIn("AFFECTED", text)
        self.assertIn("not a finding of failure", text)


if __name__ == "__main__":
    unittest.main()


def test_git_source_is_bound_to_exact_commit_not_working_tree(tmp_path):
    import hashlib
    import subprocess

    repo = tmp_path / "repo"
    repo.mkdir()
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
    git("init", "-q")
    (repo / "proof.txt").write_bytes(b"frozen proof\n")
    git("add", "proof.txt")
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture")
    commit = git("rev-parse", "HEAD").stdout.decode().strip()
    (repo / "proof.txt").write_bytes(b"changed worktree\n")
    root = repo / "docs" / "verification"
    locator = f"git:{commit}:proof.txt"
    expected = hashlib.sha256(b"frozen proof\n").hexdigest()
    assert validate.verify_hashes([event("GIT-PROOF", locator, expected)], {"sources": []}, root=root) == {}
    with unittest.TestCase().assertRaisesRegex(ValueError, "Source hash mismatch"):
        validate.verify_hashes([event("GIT-PROOF", locator, "0" * 64)], {"sources": []}, root=root)
    assert validate.source_digest(f"git:{commit}:missing.txt", root) is None
    assert validate.source_digest(f"git:{'0' * 40}:proof.txt", root) is None
    with unittest.TestCase().assertRaisesRegex(ValueError, "Invalid Git source locator"):
        validate.source_digest("git:HEAD:proof.txt", root)
    blob = git("rev-parse", f"{commit}:proof.txt").stdout.decode().strip()
    with unittest.TestCase().assertRaisesRegex(ValueError, "not a commit"):
        validate.source_digest(f"git:{blob}:proof.txt", root)


def test_relative_inventory_source_resolves_against_repository(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "proof.txt").write_text("changed", encoding="utf8")
    root = repo / "docs" / "verification"
    inventory = {"sources": [{"path": "proof.txt", "sha256": "0" * 64}]}
    with unittest.TestCase().assertRaisesRegex(ValueError, "Inventory source hash mismatch"):
        validate.verify_hashes([], inventory, root=root)
