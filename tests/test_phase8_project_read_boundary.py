"""The project-file entry point shares the central raw-source boundary."""
import json

import pytest

from resource_librarian import access, tools  # noqa: F401
from resource_librarian.read_access import guard, request_raw, bound_raw_result
from resource_librarian.registry import Context, REGISTRY
from resource_librarian.rules import Refusal
from resource_librarian.session import SessionStore


@pytest.fixture
def project_read(vault, tmp_path, monkeypatch):
    from resource_librarian.tools import sessions
    root = tmp_path / 'external-project'
    root.mkdir()
    path = root / 'module.py'
    path.write_text('REFERENCE = 42\n', encoding='utf-8')
    monkeypatch.setattr(sessions, '_project_root', lambda *args: root)
    monkeypatch.setattr(access, '_native_authorship', lambda *args: 'third_party')
    sid = SessionStore(vault).new('explore', question='Read project reference').id
    ctx = Context(tier='contribute', vault=vault, session=sid, extras={'agent_tier': 2,
        'read_route': dict(model='scripted-helper', context_tokens=262144, prompt_tokens=1000,
                           visible_output_tokens=4096, reasoning_reserve_tokens=0)})
    return ctx, path


@pytest.mark.parametrize('authorship', ['third_party', None])
def test_authorized_project_read_does_not_depend_on_source_authorship(project_read, monkeypatch, authorship):
    ctx, _ = project_read
    monkeypatch.setattr(access, '_native_authorship', lambda *args: authorship)
    assert guard(REGISTRY.get('read_project'), {'path': 'module.py'}, ctx) is None
    with pytest.raises(TypeError, match='inside the person-approved project'):
        guard(REGISTRY.get('read_project'), {'path': '../outside.py'}, ctx)


def test_project_listing_is_metadata_and_person_access_is_unchanged(project_read):
    ctx, _ = project_read
    assert guard(REGISTRY.get('read_project'), {'path': ''}, ctx) is None
    ctx.extras['caller_kind'] = 'person'
    assert guard(REGISTRY.get('read_project'), {'path': 'module.py'}, ctx) is None


def test_project_grant_is_one_call_and_pins_original_bytes(project_read):
    from resource_librarian.checkpoints import CheckpointStore
    from resource_librarian.read_access import _raw_grant
    ctx, path = project_read
    args = {'path': 'module.py'}
    spec = REGISTRY.get('read_project')
    request = request_raw(ctx, 'read_project', args)
    CheckpointStore(ctx.vault).resolve(request['checkpoint']['id'], 'approve')
    assert _raw_grant(spec, args, ctx, consume=True)
    assert not _raw_grant(spec, args, ctx, consume=True)
    request = request_raw(ctx, 'read_project', args)
    CheckpointStore(ctx.vault).resolve(request['checkpoint']['id'], 'approve')
    path.write_text('REFERENCE = 43\n', encoding='utf-8')
    assert not _raw_grant(spec, args, ctx, consume=False)
    # Changed source bytes still need no catalogue entry to be read under the
    # already authorized project root; the optional old grant is not authority.
    assert guard(spec, args, ctx) is None


def test_project_result_keeps_the_route_character_cap(project_read):
    from resource_librarian.mcp_client import external_result_limit
    ctx, _ = project_read
    result = bound_raw_result(REGISTRY.get('read_project'), {'text': 'x' * 100000}, ctx, {})
    assert result['truncated']
    assert len(json.dumps(result)) <= external_result_limit(262144)


def test_project_route_that_cannot_fit_text_returns_no_cursor(project_read, monkeypatch):
    ctx, _ = project_read
    monkeypatch.setattr("resource_librarian.tool_result_limits.external_result_limit", lambda _: 2048)
    result = bound_raw_result(REGISTRY.get("read_project"),
                              {"text": "next part", "offset": 77, "next_offset": None}, ctx, {})
    assert result["error"] == "read_allocation_exhausted"
    assert result["offset"] == 77
    assert "next_offset" not in result
