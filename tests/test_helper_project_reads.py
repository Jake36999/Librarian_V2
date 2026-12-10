"""K7: a project can be read by name, without a session, and by helper agents.

`read_project` took no `project` and needed an open session, so a read-only helper (which opens no
session) could never reach a project's files even though helpers exist to read in parallel.
Both reads stay person-allowlisted (Settings -> Projects), refuse VCS/credential paths, and write nothing.
"""
from __future__ import annotations

import pytest

from resource_librarian import projects
from resource_librarian.loop import narrowed
from resource_librarian.registry import REGISTRY, Context
from resource_librarian.tools.delegate import HELPER_TOOLS

from test_projects import codebase, session  # noqa: F401  (fixtures and helper)


def _allowed(vault, codebase):
    session(vault, codebase)                       # creates the Project note and a session we then ignore
    projects.set_enabled(vault, True)
    projects.add_root(vault, str(codebase), project="HostWatch")
    return Context(tier="consult", vault=vault)    # no session: how a helper agent calls


def test_a_named_project_reads_without_a_session(vault, codebase):
    c = _allowed(vault, codebase)
    listing = REGISTRY.call("read_project", {"project": "HostWatch"}, c)
    assert "hostwatch/core.py" in listing["files"], listing
    one = REGISTRY.call("read_project", {"project": "HostWatch", "path": "hostwatch/core.py"}, c)
    assert "text" in one, one
    assert "def collect" in one["text"] and one["cite_as"] == "project:hostwatch/core.py", one


def test_no_session_and_no_project_is_still_a_refusal(vault, codebase):
    c = _allowed(vault, codebase)
    assert REGISTRY.call("read_project", {}, c)["refused"] == "SESSION_REQUIRED"


def test_an_unlisted_project_is_refused(vault, codebase):
    c = _allowed(vault, codebase)
    out = REGISTRY.call("read_project", {"project": "Nope"}, c)
    assert out.get("refused") or out.get("error"), out


def test_the_boundary_holds_for_a_named_project(vault, codebase):
    (codebase / ".git" / "config").write_text("[remote]\nurl = https://u:tok@example.com/r.git\n")
    c = _allowed(vault, codebase)
    out = REGISTRY.call("read_project", {"project": "HostWatch", "path": ".git/config"}, c)
    assert (out.get("refused") or out.get("error")) and "tok" not in str(out), out


def test_project_access_off_still_refuses(vault, codebase):
    c = _allowed(vault, codebase)
    projects.set_enabled(vault, False)
    assert REGISTRY.call("read_project", {"project": "HostWatch"}, c)["refused"] == "PROJECT_ACCESS_OFF"


def test_a_named_project_read_is_logged(vault, codebase):
    c = _allowed(vault, codebase)
    REGISTRY.call("read_project", {"project": "HostWatch", "path": "hostwatch/util.py"}, c)
    log = projects.sidecar(vault, codebase) / "logs" / "access.jsonl"
    assert "hostwatch/util.py" in log.read_text(encoding="utf-8")


def test_helpers_may_read_projects_but_never_edit_them():
    assert {"read_project", "project_map"} <= HELPER_TOOLS
    assert not HELPER_TOOLS & {"project_edit", "project_scan"}
    for name in HELPER_TOOLS:
        assert REGISTRY._tools[name].effect == "read", name


def test_helpers_are_offered_the_project_reads_only_while_access_is_on():
    on = {s.name for s in narrowed("consult", projects_on=True, working=False)} & HELPER_TOOLS
    off = {s.name for s in narrowed("consult", projects_on=False, working=False)} & HELPER_TOOLS
    assert {"read_project", "project_map"} <= on
    assert not {"read_project", "project_map"} & off


def test_a_project_is_read_by_its_alias_or_any_case_of_its_name(vault, codebase):
    # Gate 2 B4 2026-12-10: read_project('aletheia_toolchain') said "no Project note yet" beside
    # Projects/Aletheia Toolchain.md, whose aliases (written by create_project) name it.
    c = _allowed(vault, codebase)
    note = vault.root / "Projects" / "HostWatch.md"
    text = note.read_text(encoding="utf-8")
    note.write_text(text.replace("type: project", "type: project\naliases:\n- hostwatch_repo", 1), encoding="utf-8")
    for name in ("hostwatch_repo", "hostwatch", "HOSTWATCH"):
        listing = REGISTRY.call("read_project", {"project": name}, c)
        assert "hostwatch/core.py" in listing.get("files", []), (name, listing)
    assert vault.project_note("hostwatch_repo") == note
    assert vault.project_note("Nope") == vault.root / "Projects" / "Nope.md"   # where a new note goes


def test_a_path_with_no_project_and_no_session_says_to_name_the_project(vault, codebase):
    # Gate 2 B4 2026-12-10 (F-B4-19): read_project(path=...) with no session crashed in the read
    # guard ("'NoneType' object is not iterable"), and the tool's own refusal sent the Lead to
    # open_session, where no research phase offers read_project.
    c = _allowed(vault, codebase)
    for tool, args in (("read_project", {"path": "hostwatch/core.py"}), ("read_project", {}),
                       ("project_map", {})):
        out = REGISTRY.call(tool, args, c)
        assert out.get("refused") == "SESSION_REQUIRED", (tool, out)
        assert "project=" in out["detail"] and "HostWatch" in out["detail"], out
        assert "NoneType" not in str(out)
