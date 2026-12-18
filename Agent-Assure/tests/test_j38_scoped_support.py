"""J-38: scope support without removing refutation evidence."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def record(sid, session, text):
    return dict(source_id=sid, url=None, file_path='/tmp/source',
                fetched_at='1970-01-01T00:00:00Z', tool='Read',
                content_sha256='a' * 64, text=text, full_text_source='verbatim',
                captured_via='inline', query_provenance='a search for evidence',
                session_id=session)


def run(tmp_path, draft, records, session=None):
    (tmp_path / 'draft.md').write_text(draft)
    (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
    cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
           str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
    if session is not None:
        cmd += ['--session-id', session]
    proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
    assert proc.stdout, proc.stderr
    return json.loads(proc.stdout)


SENTENCES = [
    'The observatory published a detailed report about its new telescope.',
    'The library opened a new reading room for local residents.',
    'The research team published the results of its clinical survey.',
    'The museum displayed a collection of ancient ceramic vessels.',
]


@pytest.mark.parametrize('sentence', SENTENCES)
def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
    records = [record('S1', 'A', sentence + ' Additional information appears in the report.'),
               record('S2', 'B', sentence + ' Additional information appears in the report.')]
    foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
    assert foreign['per_claim'][0]['verdict'] == 'UNVERIFIED_CITATION'
    assert 'different session' in foreign['per_claim'][0]['evidence_basis']
    assert run(tmp_path, sentence[:-1] + ' [S2].', records, 'B')['gate'] == 'PASS'


def test_blank_session_citation_refused(tmp_path):
    sentence = SENTENCES[0]
    records = [record('S1', '', sentence + ' Additional information appears in the report.')]
    draft = sentence[:-1] + ' [S1].'
    assert run(tmp_path, draft, records)['per_claim'][0]['verdict'] == 'GROUNDED'
    report = run(tmp_path, draft, records, 'B')
    assert report['per_claim'][0]['verdict'] == 'UNVERIFIED_CITATION'
    assert report['gate'] != 'PASS'


def test_absence_mixed_store_and_pure_control(tmp_path):
    draft = 'We found no evidence of a product recall.'
    records = [record('S1', 'B', 'A search for product recall found no results.'),
               record('S2', 'A', 'Another search for product recall found no results.')]
    mixed = run(tmp_path, draft, records, 'B')
    # CEILING: no absence claim reaches ABSENCE_SUPPORTED in this harness (the
    # 2-query rule refuses first), so the mixed-store conjunction is only shown
    # not to lift anything; a positive case needs a store whose absence claim
    # certifies unscoped. Upgrade: build one from tests/test_absence.py fixtures.
    assert mixed['per_claim'][0]['verdict'] != 'ABSENCE_SUPPORTED'
    assert mixed['gate'] != 'PASS'
    records[1]['session_id'] = 'B'
    assert run(tmp_path, draft, records, 'B')['per_claim'][0]['verdict'] == run(tmp_path, draft, records)['per_claim'][0]['verdict']


def test_skill_passes_session_id():
    skill = (ROOT / 'skills/verify-grounding/SKILL.md').read_text()
    assert '--session-id "${CLAUDE_CODE_SESSION_ID}"' in skill


@pytest.mark.parametrize('corpus', [
    'error_b_corpus', 'error_b_corpus_v2', 'error_b_corpus_v3',
    'error_a_corpus', 'usage_genres',
])
def test_corpus_session_monotonicity(corpus):
    """Stamp corpus evidence, then compare each claim under both scopes."""
    import dataclasses
    import hashlib
    import unicodedata
    from scripts import ground_check as g

    folder = ROOT / 'tests' / corpus
    entries = json.loads((folder / 'manifest.json').read_text())
    for entry in entries:
        sources = entry.get('sources', [entry.get('source')])
        if entry.get('source2'):
            sources.append(entry['source2'])
        store = {}
        for index, source_path in enumerate(sources, 1):
            path = folder / source_path if source_path.startswith('sources/') else ROOT / source_path
            text = path.read_text()
            if entry.get('partial'):
                text = ''.join(text.splitlines(keepends=True)[:2])
            text = unicodedata.normalize('NFKC', text)
            sid = f'S{index}'
            store[sid] = g.RetrievedSource(
                source_id=sid, url=None, file_path=str(path), fetched_at='1970-01-01T00:00:00Z',
                tool='Read', content_sha256=hashlib.sha256(text.encode()).hexdigest(),
                text=text, full_text_source='verbatim', captured_via='inline',
                query_provenance='a search for evidence', session_id='current',
                retrieval_status='ok', read_extent='partial' if entry.get('partial') else 'whole')
        draft = (folder / 'drafts' / f"{entry['id']}.md").read_text()
        claims = [g.classify(c) for c in g.decompose(draft)]
        unscoped = g.score_report(claims, store)
        scoped = g.score_report(claims, store, session_id='current')
        assert [c['verdict'] for c in scoped['per_claim']] == [c['verdict'] for c in unscoped['per_claim']], entry['id']
        # A deterministic pseudorandom subset, including single-source stores.
        mixed = {sid: dataclasses.replace(src, session_id=('foreign' if
                 hashlib.sha256(f"{entry['id']}:{sid}".encode()).digest()[0] % 2 == 0
                 else 'current')) for sid, src in store.items()}
        before = g.score_report(claims, mixed)
        after = g.score_report(claims, mixed, session_id='current')
        accepted = {'GROUNDED', 'ABSENCE_SUPPORTED'}
        for old, new in zip(before['per_claim'], after['per_claim'], strict=True):
            assert new['verdict'] not in accepted or old['verdict'] in accepted, (entry['id'], old, new)
        assert after['gate'] != 'PASS' or before['gate'] == 'PASS', entry['id']
