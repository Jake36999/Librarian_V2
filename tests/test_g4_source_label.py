"""Track G4: authorship is a label a person can change; it moves the label, the graph and the link."""
import pytest

from resource_librarian import access, authorship_labels, folder_review, notes, paper_graph, tools  # noqa: F401
from resource_librarian.conversions import ConversionStore
from resource_librarian.coordination import atomic_write_text
from resource_librarian.registry import REGISTRY, Context
from resource_librarian.staging import StagingStore
from resource_librarian.init import init
from resource_librarian.vault import Vault

PAGES = ('[page 1]\n# Introduction\nOpening evidence.\n\n[page 2]\n# Method\nA method.\n\n'
         '[page 3]\nClosing evidence.')


@pytest.fixture
def lib(tmp_path, monkeypatch):
    monkeypatch.setenv('LIBRARIAN_CONFIG_DIR', str(tmp_path / 'config'))
    init(tmp_path / 'library', name='Label fixture')
    vault = Vault(tmp_path / 'library')
    pdf = vault.root / 'Inbox/original.pdf'
    pdf.write_bytes(b'PDF fixture for a label change')
    converted = ConversionStore(vault).save(ConversionStore(vault).request(pdf, 'scripted-page-conversion:v1'),
                                            PAGES, pages=3)
    return vault, pdf, converted


def _publishing(monkeypatch):
    monkeypatch.setattr(folder_review, 'configuration', lambda _: {'enabled': True})
    monkeypatch.setattr(folder_review.FolderReview, 'list', lambda _: [])
    calls = []
    monkeypatch.setattr(folder_review, 'cli', lambda config, operation, payload:
                        calls.append(payload) or {'geographer_version': '0.2.0', 'published': True})
    return calls


def test_a_claimed_file_is_labelled_and_published_to_the_matching_graph(lib, monkeypatch):
    vault, pdf, converted = lib
    calls = _publishing(monkeypatch)
    item = {'name': 'Study', 'file': 'Inbox/original.pdf', 'clean_file': converted['path']}
    before = paper_graph.write_artifact(vault, item)
    assert before['authorship'] == 'third_party'                       # the standard default
    authorship_labels.record(vault, pdf, 'third_party', 'owner_created', reason='mine')
    after = paper_graph.write_artifact(vault, item)
    assert after['authorship'] == 'owner_created'
    assert paper_graph.publish_artifact(vault, item, after)['published']
    assert calls[0]['graph_label'] == f'{vault.root.name}-papers-owner_created'
    # The original is untouched and the change is in the file's own history.
    assert pdf.read_bytes() == b'PDF fixture for a label change'
    history = authorship_labels.history_for(vault, pdf)
    assert [(h['from'], h['to'], h['by']) for h in history] == [('third_party', 'owner_created', 'person')]


def _person(vault):
    return Context(tier='curate', vault=vault, extras={'caller_kind': 'person'})


def _staged(vault, converted):
    note = vault.source_folder('repository') / 'Study.md'
    note.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(note, notes.render({'type': 'source', 'graph_paper': 'lib-papers-third_party/doc:1'}, '# Study\n'))
    StagingStore(vault).add({'id': 'src-study', 'kind': 'source', 'name': 'Study', 'source_kind': 'repository',
                             'file': 'Inbox/original.pdf', 'clean_file': converted['path'], 'status': 'accepted',
                             'processing': {'publication': {'cite_as': 'lib-papers-third_party/doc:1'}}})
    return note


def test_only_a_person_changes_the_label_and_the_link_follows(lib, monkeypatch):
    vault, pdf, converted = lib
    note = _staged(vault, converted)
    monkeypatch.setattr('resource_librarian.batch._publish', lambda ctx, item: {
        'status': 'complete', 'publication': {'cite_as': 'lib-papers-owner_created/doc:1', 'graph_id': 'g2'}})
    agent = Context(tier='curate', vault=vault, extras={'caller_kind': 'agent'})
    assert REGISTRY.call('source_label', {'id': 'src-study', 'label': 'owner_created'}, agent)['refused'] == 'PERSON_CONFIRMS'
    declared = Context(tier='curate', vault=vault, extras={'caller_kind': 'person', 'actor': {'kind': 'agent', 'name': 't0'}})
    assert REGISTRY.call('source_label', {'id': 'src-study', 'label': 'owner_created'}, declared)['refused'] == 'PERSON_CONFIRMS'
    out = REGISTRY.call('source_label', {'id': 'src-study', 'label': 'owner_created', 'reason': 'I wrote it'}, _person(vault))
    assert out['label'] == 'owner_created' and out['previous'] == 'third_party' and out['published'] == 'complete'
    assert out['graph_paper'] == 'lib-papers-owner_created/doc:1'
    assert notes.load(note).frontmatter['graph_paper'] == 'lib-papers-owner_created/doc:1'
    item = next(StagingStore(vault).items('source'))
    assert item['processing']['publication']['cite_as'] == 'lib-papers-owner_created/doc:1'
    assert item['history'][-1]['event'] == 'authorship_label'
    assert out['earlier_copy']['cite_as'] == 'lib-papers-third_party/doc:1'
    # Asking again for the same label changes nothing.
    again = REGISTRY.call('source_label', {'id': 'src-study', 'label': 'owner_created'}, _person(vault))
    assert again['unchanged'] is True and len(authorship_labels.history_for(vault, pdf)) == 1
    assert access._native_authorship(Context(vault=vault), str(pdf)) == 'owner_created'


def test_a_file_under_a_reviewed_folder_takes_its_label_from_the_folder(lib, monkeypatch):
    vault, pdf, converted = lib
    _staged(vault, converted)
    monkeypatch.setattr('resource_librarian.folder_review.decision_for',
                        lambda v, p: {'purpose': 'research-docs', 'authorship': 'third_party'})
    out = REGISTRY.call('source_label', {'id': 'src-study', 'label': 'owner_created'}, _person(vault))
    assert out.get('refused') == 'LABEL_FROM_FOLDER', out
    assert authorship_labels.history_for(vault, pdf) == []
