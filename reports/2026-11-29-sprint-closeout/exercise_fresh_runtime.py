"""Zero-provider installed-wheel exercise; run explicitly with pytest and B3 tests on PYTHONPATH."""
from pathlib import Path
from test_phase8_paper_graph import paper
from test_phase8_paper_publication import READ

def test_real_wheel_publishes_inbox_and_accepts_source_link(paper, monkeypatch):
    from resource_librarian import folder_review, paper_graph, staging
    from resource_librarian.batch import _publish
    from resource_librarian.registry import REGISTRY, Context
    vault, pdf, converted = paper
    assert vault.title != vault.root.name
    runtime = Path('G:/Librarian-work/sprint-closeout-geo-standalone/Scripts/python.exe')
    config = {'enabled': True, 'wheel_version': '0.2.0',
              'command': [str(runtime), '-I', '-m', 'geographer.cli'],
              'log_dir': str(vault.librarian / 'logs')}
    monkeypatch.setattr(folder_review, 'configuration', lambda _: config)
    monkeypatch.setattr(folder_review.FolderReview, 'list', lambda _: [])
    receipts = []
    real_cli = folder_review.cli
    def recording_cli(config, operation, payload):
        result = real_cli(config, operation, payload)
        receipts.append(result)
        return result
    monkeypatch.setattr(folder_review, 'cli', recording_cli)
    item = {'id':'seam-source', 'name':'Installed Inbox Study', 'title':'Installed Inbox Study',
            'kind':'source', 'source_kind':'paper', 'status':'enriched', 'sensitivity':'normal',
            'file':'Inbox/original.pdf', 'clean_file':converted['path'], 'canonical_url':'file:study',
            'fields': {'authors':['Fixture Author'], 'year':2026}, 'sections':{},
            'deep_read':READ, 'history':[]}
    published = _publish(Context(tier='curate', vault=vault), item)
    assert published['status'] == 'complete', published
    publication = published['publication']
    receipt = receipts[0]
    assert receipt['published'] is True
    assert receipt['receipt']['graph_label'] == f'{vault.root.name}-papers-third_party'
    assert receipt['publication_version'] == 1
    assert Path(publication['paper_database']).name == 'papers.sqlite'
    item['processing'] = {'publication':publication}
    store = staging.StagingStore(vault); store.add(item)
    ctx = Context(tier='curate', vault=vault, extras={'caller_kind':'person'})
    accepted = REGISTRY.call('staging_decide', {'item_ids':['seam-source'], 'decision':'accept',
        'bottom_line':'Opening evidence is stated.', 'what_it_solves':'A method with a late detail.'},ctx)
    assert not accepted.get('error'), accepted
    assert store.load('seam-source')['status'] == 'accepted', accepted
    notes = list((vault.root/'Sources').rglob('*.md'))
    assert notes
    assert any(publication['cite_as'] in p.read_text(encoding='utf-8') and 'graph_paper:' in p.read_text(encoding='utf-8') for p in notes)
