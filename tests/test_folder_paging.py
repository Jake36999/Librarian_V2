"""Stable, scoped paging for the folder review queue."""
import pytest

from resource_librarian.staging import StagingStore
from resource_librarian.vault import Vault


@pytest.fixture
def reviewed_folders(tmp_path):
    from resource_librarian.folder_review import FolderReview

    vault = Vault(tmp_path / "library")
    source = tmp_path / "source"
    for rel in ("src/a.py", "third_party_alpha/a.py", "third_party_beta/b.py", "docs/note.md"):
        path = source / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic fixture\n", encoding="utf-8")

    def planner(surveyed):
        return {
            "plan_version": "workspace-init-v1",
            "shared_survey_fingerprint": surveyed.fingerprint,
            "partitions": [
                dict(key=name, subtrees=[name], file_counts={".py": 1}, bytes=18,
                     suggestion=dict(purpose="third-party" if name.startswith("third_party") else "own-current",
                                     reasons=["synthetic metadata signal"]))
                for name in ("src", "third_party_alpha", "third_party_beta", "docs")
            ],
            "excluded": [],
            "credential_refusals": {"count": 0, "paths": []},
        }

    review = FolderReview(vault, planner=planner, applier=lambda _: {"graphs": []})
    cards = review.survey(source)["cards"]
    assert len(cards) == 4
    return review, cards, source


def test_fresh_pages_traverse_every_folder_once_and_report_exact_counts(reviewed_folders):
    review, cards, _ = reviewed_folders
    out = review.page(limit=2, cursor="", status="waiting")
    seen = [card["id"] for card in out["cards"]]
    assert out["counts"] == {"total": 4, "waiting": 4, "accepted": 0}
    assert out["population_id"]
    while out["next_cursor"]:
        out = review.page(limit=2, cursor=out["next_cursor"], status="waiting")
        seen.extend(card["id"] for card in out["cards"])
    assert seen == sorted(card["id"] for card in cards)
    assert len(seen) == len(set(seen))


def test_filter_counts_and_returned_cards_keep_folder_kind_and_checked_provenance(reviewed_folders):
    review, cards, _ = reviewed_folders
    card = next(card for card in cards if card["path"] == "src")
    review.accept(card["id"], card["folder_fingerprint"], purpose="own-current",
                  graph="library-code", person=True)

    waiting = review.page(limit=10, cursor="", status="waiting")
    accepted = review.page(limit=10, cursor="", status="accepted")
    all_cards = review.page(limit=10, cursor="", status="all")
    assert waiting["counts"] == accepted["counts"] == all_cards["counts"] == {
        "total": 4, "waiting": 3, "accepted": 1
    }
    assert [item["id"] for item in waiting["cards"]] == sorted(c["id"] for c in cards if c["id"] != card["id"])
    assert [item["id"] for item in accepted["cards"]] == [card["id"]]
    returned = all_cards["cards"]
    assert all(item["kind"] == "folder" for item in returned)
    for item in returned:
        assert item["provenance"]["checked"] is True
        assert item["evidence"] and item["inventory_evidence"] == item["evidence"][0]["id"]


@pytest.mark.parametrize("mutation", ["addition", "update", "removal"])
def test_cursor_is_stale_when_folder_population_changes(reviewed_folders, mutation):
    review, cards, _ = reviewed_folders
    first = review.page(limit=2, cursor="", status="waiting")
    assert first["next_cursor"]
    store = StagingStore(review.vault)
    if mutation == "addition":
        extra = dict(cards[0], id="folder-extra", path="extra", name="extra")
        store.add(extra)
    elif mutation == "update":
        changed = store.load(cards[0]["id"])
        changed["description"] = dict(state="model_draft", text="Updated synthetic description", draft=True)
        store.save(changed)
    else:
        store.path(cards[0]["id"]).unlink()
    with pytest.raises(ValueError, match="FOLDER_PAGE_STALE"):
        review.page(limit=2, cursor=first["next_cursor"], status="waiting")


def test_cursor_is_bound_to_filter_page_size_and_vault(reviewed_folders, tmp_path):
    review, _, _ = reviewed_folders
    first = review.page(limit=2, cursor="", status="waiting")
    with pytest.raises(ValueError, match="FOLDER_PAGE_CURSOR"):
        review.page(limit=2, cursor=first["next_cursor"], status="accepted")
    with pytest.raises(ValueError, match="FOLDER_PAGE_CURSOR"):
        review.page(limit=1, cursor=first["next_cursor"], status="waiting")

    from resource_librarian.folder_review import FolderReview
    other = FolderReview(Vault(tmp_path / "other"))
    with pytest.raises(ValueError, match="FOLDER_PAGE_STALE"):
        other.page(limit=2, cursor=first["next_cursor"], status="waiting")


@pytest.mark.parametrize("cursor", ["not-json", "{}", "eyJmb28iOiJiYXIifQ"])
def test_malformed_or_incomplete_cursor_is_rejected(reviewed_folders, cursor):
    review, _, _ = reviewed_folders
    with pytest.raises(ValueError, match="FOLDER_PAGE_CURSOR"):
        review.page(limit=2, cursor=cursor, status="waiting")


@pytest.mark.parametrize("limit", [0, -1, 1.5, "2", 10001])
def test_invalid_page_limits_are_rejected(reviewed_folders, limit):
    review, _, _ = reviewed_folders
    with pytest.raises(ValueError, match="FOLDER_PAGE_CURSOR"):
        review.page(limit=limit, cursor="", status="waiting")


def test_page_checks_only_returned_descriptions_and_refuses_contradictions(reviewed_folders, monkeypatch):
    from resource_librarian import provenance

    review, cards, _ = reviewed_folders
    store = StagingStore(review.vault)
    for card in cards:
        record = store.load_kind('folder', card['id'])
        record['description'] = {'state': 'model_draft', 'text': record['id'], 'draft': True}
        store.save(record)
    checked = []

    def check(_vault, sections, _evidence):
        checked.append(sections['Description'])
        return [{'outcome': 'contradicted'}]

    monkeypatch.setattr(provenance, 'check_sections', check)
    page = review.page(limit=2, status='waiting')
    assert checked == [card['id'] for card in page['cards']]
    assert all(card['description']['state'] == 'provenance_refused' and
               card['description']['text'] == '' for card in page['cards'])


def test_cursor_and_summary_reject_same_size_edit_with_restored_mtime(reviewed_folders):
    import os

    review, cards, _ = reviewed_folders
    first = review.page(limit=2, status='waiting')
    target = StagingStore(review.vault).folder('folder') / (cards[0]['id'] + '.json')
    before = target.stat()
    raw = target.read_bytes()
    old = b'"path": "src"'
    if old not in raw:
        target = next((StagingStore(review.vault).folder('folder') / (c['id'] + '.json')
                       for c in cards if c['path'] == 'src'))
        before = target.stat()
        raw = target.read_bytes()
    assert old in raw
    target.write_bytes(raw.replace(old, b'"path": "xyz"', 1))
    os.utime(target, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert target.stat().st_size == before.st_size
    with pytest.raises(ValueError, match='FOLDER_PAGE_STALE'):
        review.page(limit=2, cursor=first['next_cursor'], status='waiting')
    refreshed = review.page(limit=100, status='waiting')
    assert 'xyz' in [row['path'] for row in refreshed['cards']]
    assert any(row['path'] == 'xyz' for row in StagingStore(review.vault).summaries('folder'))


def test_page_rejects_population_change_during_summary_scan(reviewed_folders, monkeypatch):
    review, cards, _ = reviewed_folders
    original = review.store.summaries

    def mutate_after_read(kind, **kwargs):
        result = original(kind, **kwargs)
        changed = review.store.load_kind('folder', cards[0]['id'])
        changed['name'] = 'changed during page creation'
        review.store.save(changed)
        return result

    monkeypatch.setattr(review.store, 'summaries', mutate_after_read)
    with pytest.raises(ValueError, match='FOLDER_PAGE_STALE'):
        review.page(limit=2, status='waiting')
