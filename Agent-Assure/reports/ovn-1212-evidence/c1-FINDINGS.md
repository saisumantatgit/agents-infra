# OVN-1212 C1 findings

Trace and repository conventions read before implementation.

## Initial red run on C1 HEAD dee5695

```
FFFFFFF                                                                  [100%]
=================================== FAILURES ===================================
_ test_foreign_citation_refused_and_current_twin_passes[The observatory published a detailed report about its new telescope.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_0')
sentence = 'The observatory published a detailed report about its new telescope.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence), record('S2', 'B', sentence)]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_j38_scoped_support.py:43: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_0')
draft = 'The observatory published a detailed report about its new telescope [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

tests/test_j38_scoped_support.py:28: AssertionError
_ test_foreign_citation_refused_and_current_twin_passes[The library opened a new reading room for local residents.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_1')
sentence = 'The library opened a new reading room for local residents.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence), record('S2', 'B', sentence)]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_j38_scoped_support.py:43: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_1')
draft = 'The library opened a new reading room for local residents [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

tests/test_j38_scoped_support.py:28: AssertionError
_ test_foreign_citation_refused_and_current_twin_passes[The research team published the results of its clinical survey.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_2')
sentence = 'The research team published the results of its clinical survey.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence), record('S2', 'B', sentence)]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_j38_scoped_support.py:43: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_2')
draft = 'The research team published the results of its clinical survey [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

tests/test_j38_scoped_support.py:28: AssertionError
_ test_foreign_citation_refused_and_current_twin_passes[The museum displayed a collection of ancient ceramic vessels.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_3')
sentence = 'The museum displayed a collection of ancient ceramic vessels.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence), record('S2', 'B', sentence)]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_j38_scoped_support.py:43: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_foreign_citation_refused_3')
draft = 'The museum displayed a collection of ancient ceramic vessels [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

tests/test_j38_scoped_support.py:28: AssertionError
_____________________ test_blank_session_citation_refused ______________________

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_blank_session_citation_re0')

    def test_blank_session_citation_refused(tmp_path):
        sentence = SENTENCES[0]
>       report = run(tmp_path, sentence[:-1] + ' [S1].', [record('S1', '', sentence)], 'B')
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_j38_scoped_support.py:51: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_blank_session_citation_re0')
draft = 'The observatory published a detailed report about its new telescope [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': <no session_id>. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

tests/test_j38_scoped_support.py:28: AssertionError
__________________ test_absence_mixed_store_and_pure_control ___________________

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_absence_mixed_store_and_p0')

    def test_absence_mixed_store_and_pure_control(tmp_path):
        draft = 'We found no evidence of a product recall.'
        records = [record('S1', 'B', 'A search for product recall found no results.'),
                   record('S2', 'A', 'Another search for product recall found no results.')]
>       mixed = run(tmp_path, draft, records, 'B')
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_j38_scoped_support.py:59: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5347/test_absence_mixed_store_and_p0')
draft = 'We found no evidence of a product recall.'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

tests/test_j38_scoped_support.py:28: AssertionError
_________________________ test_skill_passes_session_id _________________________

    def test_skill_passes_session_id():
        skill = (ROOT / 'skills/verify-grounding/SKILL.md').read_text()
>       assert '--session-id "${CLAUDE_CODE_SESSION_ID}"' in skill
E       assert '--session-id "${CLAUDE_CODE_SESSION_ID}"' in '---\nname: verify-grounding\ndescription: >\n  Verify that every factual claim in a draft can be traced, mechanically... a clearance. The word "verified" is deliberately absent from this\ntool\'s output: it checks provenance, not truth.\n'

tests/test_j38_scoped_support.py:68: AssertionError
=========================== short test summary info ============================
FAILED tests/test_j38_scoped_support.py::test_foreign_citation_refused_and_current_twin_passes[The observatory published a detailed report about its new telescope.]
FAILED tests/test_j38_scoped_support.py::test_foreign_citation_refused_and_current_twin_passes[The library opened a new reading room for local residents.]
FAILED tests/test_j38_scoped_support.py::test_foreign_citation_refused_and_current_twin_passes[The research team published the results of its clinical survey.]
FAILED tests/test_j38_scoped_support.py::test_foreign_citation_refused_and_current_twin_passes[The museum displayed a collection of ancient ceramic vessels.]
FAILED tests/test_j38_scoped_support.py::test_blank_session_citation_refused
FAILED tests/test_j38_scoped_support.py::test_absence_mixed_store_and_pure_control
FAILED tests/test_j38_scoped_support.py::test_skill_passes_session_id - asser...
7 failed in 2.14s

```

Current checker has ADR-009/J-97: absence support is demoted; the pure-store control must compare the actual existing verdict. Dependencies copied from local main virtual environment after network installation failed.

## Main 572aa4a red run

```
FFFFFFF                                                                  [100%]
=================================== FAILURES ===================================
_ test_foreign_citation_refused_and_current_twin_passes[The observatory published a detailed report about its new telescope.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_0')
sentence = 'The observatory published a detailed report about its new telescope.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence + ' Additional information appears in the report.'),
                   record('S2', 'B', sentence + ' Additional information appears in the report.')]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

/tmp/ovn-c1-proof/test_main.py:44: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_0')
draft = 'The observatory published a detailed report about its new telescope [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

/tmp/ovn-c1-proof/test_main.py:28: AssertionError
_ test_foreign_citation_refused_and_current_twin_passes[The library opened a new reading room for local residents.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_1')
sentence = 'The library opened a new reading room for local residents.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence + ' Additional information appears in the report.'),
                   record('S2', 'B', sentence + ' Additional information appears in the report.')]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

/tmp/ovn-c1-proof/test_main.py:44: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_1')
draft = 'The library opened a new reading room for local residents [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

/tmp/ovn-c1-proof/test_main.py:28: AssertionError
_ test_foreign_citation_refused_and_current_twin_passes[The research team published the results of its clinical survey.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_2')
sentence = 'The research team published the results of its clinical survey.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence + ' Additional information appears in the report.'),
                   record('S2', 'B', sentence + ' Additional information appears in the report.')]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

/tmp/ovn-c1-proof/test_main.py:44: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_2')
draft = 'The research team published the results of its clinical survey [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

/tmp/ovn-c1-proof/test_main.py:28: AssertionError
_ test_foreign_citation_refused_and_current_twin_passes[The museum displayed a collection of ancient ceramic vessels.] _

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_3')
sentence = 'The museum displayed a collection of ancient ceramic vessels.'

    @pytest.mark.parametrize('sentence', SENTENCES)
    def test_foreign_citation_refused_and_current_twin_passes(tmp_path, sentence):
        records = [record('S1', 'A', sentence + ' Additional information appears in the report.'),
                   record('S2', 'B', sentence + ' Additional information appears in the report.')]
>       foreign = run(tmp_path, sentence[:-1] + ' [S1].', records, 'B')
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

/tmp/ovn-c1-proof/test_main.py:44: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_foreign_citation_refused_3')
draft = 'The museum displayed a collection of ancient ceramic vessels [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

/tmp/ovn-c1-proof/test_main.py:28: AssertionError
_____________________ test_blank_session_citation_refused ______________________

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_blank_session_citation_re0')

    def test_blank_session_citation_refused(tmp_path):
        sentence = SENTENCES[0]
>       report = run(tmp_path, sentence[:-1] + ' [S1].', [record('S1', '', sentence)], 'B')
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

/tmp/ovn-c1-proof/test_main.py:52: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_blank_session_citation_re0')
draft = 'The observatory published a detailed report about its new telescope [S1].'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': <no session_id>. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

/tmp/ovn-c1-proof/test_main.py:28: AssertionError
__________________ test_absence_mixed_store_and_pure_control ___________________

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_absence_mixed_store_and_p0')

    def test_absence_mixed_store_and_pure_control(tmp_path):
        draft = 'We found no evidence of a product recall.'
        records = [record('S1', 'B', 'A search for product recall found no results.'),
                   record('S2', 'A', 'Another search for product recall found no results.')]
>       mixed = run(tmp_path, draft, records, 'B')
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

/tmp/ovn-c1-proof/test_main.py:60: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5356/test_absence_mixed_store_and_p0')
draft = 'We found no evidence of a product recall.'
records = [{'source_id': 'S1', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}, {'source_id': 'S2', 'url': None, 'file_path': '/tmp/source', 'fetched_at': '1970-01-01T00:00:00Z', ...}]
session = 'B'

    def run(tmp_path, draft, records, session=None):
        (tmp_path / 'draft.md').write_text(draft)
        (tmp_path / 'store.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        cmd = [sys.executable, str(ROOT / 'scripts/ground_check.py'), '--draft',
               str(tmp_path / 'draft.md'), '--store', str(tmp_path / 'store.jsonl'), '--json']
        if session is not None:
            cmd += ['--session-id', session]
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
>       assert proc.stdout, proc.stderr
E       AssertionError: REFUSED: evidence store holds records from outside this session 'B': A. The store is append-only and is never rotated, so this is the expected state of a reused store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.
E         
E       assert ''
E        +  where '' = CompletedProcess(args=['/Users/saisumanth/vibe-coding/Agents/ai-ovn1212-c1/Agent-Assure/.venv/bin/python3', '/Users/sa...d store. Point --store at a fresh file for this session, or omit --session-id to score without session enforcement.\n").stdout

/tmp/ovn-c1-proof/test_main.py:28: AssertionError
_________________________ test_skill_passes_session_id _________________________

    def test_skill_passes_session_id():
        skill = (ROOT / 'skills/verify-grounding/SKILL.md').read_text()
>       assert '--session-id "${CLAUDE_CODE_SESSION_ID}"' in skill
E       assert '--session-id "${CLAUDE_CODE_SESSION_ID}"' in '---\nname: verify-grounding\ndescription: >\n  Verify that every factual claim in a draft can be traced, mechanically... a clearance. The word "verified" is deliberately absent from this\ntool\'s output: it checks provenance, not truth.\n'

/tmp/ovn-c1-proof/test_main.py:69: AssertionError
=========================== short test summary info ============================
FAILED ../../../../../../tmp/ovn-c1-proof/test_main.py::test_foreign_citation_refused_and_current_twin_passes[The observatory published a detailed report about its new telescope.]
FAILED ../../../../../../tmp/ovn-c1-proof/test_main.py::test_foreign_citation_refused_and_current_twin_passes[The library opened a new reading room for local residents.]
FAILED ../../../../../../tmp/ovn-c1-proof/test_main.py::test_foreign_citation_refused_and_current_twin_passes[The research team published the results of its clinical survey.]
FAILED ../../../../../../tmp/ovn-c1-proof/test_main.py::test_foreign_citation_refused_and_current_twin_passes[The museum displayed a collection of ancient ceramic vessels.]
FAILED ../../../../../../tmp/ovn-c1-proof/test_main.py::test_blank_session_citation_refused
FAILED ../../../../../../tmp/ovn-c1-proof/test_main.py::test_absence_mixed_store_and_pure_control
FAILED ../../../../../../tmp/ovn-c1-proof/test_main.py::test_skill_passes_session_id
7 failed in 1.81s

```

## Focused green run

```
.......                                                                  [100%]
7 passed in 4.00s

```

## Continuation: scope, calibration, and verification

Reviewed the existing diff and trace. The unscoped CLI retains the requested CEILING comment. Corrected the CLI's stale whole-store-refusal usage text and a stale `RetrievedSource` session comment. The skill, command, and alpha guide now distinguish scoped support from the unscoped CLI. The plugin-hook environment-variable identity remains unverified as disclosed in the guide.

Read-only `uv run --offline python -m calibration.measure_rates`: n=52, Error-A 12/25 = 0.480, Error-B 0/27 = 0.000 (single ratifier; no known escapes, not proof of zero). This is the live unscoped measurement, not the older CR-007 0.400 Error-A. A separate scratch script stamped each of the 52 calibration-case stores with one session, ran both score paths, and found every claim verdict identical, so the stamped scoped delta is 0. Neither command writes calibration records or labels.

The four cited factual honest twins are in `tests/test_j38_scoped_support.py`. The pure-store absence control compares its existing unscoped verdict; current ADR-009/J-97 demotes absence support, so it cannot honestly be described as a passing absence twin.

### Monotonicity contract on HEAD (red)

```
F                                                                        [100%]
=================================== FAILURES ===================================
____________________ test_scoped_scoring_property_contract _____________________

    def test_scoped_scoring_property_contract():
>       assert g.score_report([], {}, session_id='current')['per_claim'] == g.score_report([], {})['per_claim']
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       TypeError: score_report() got an unexpected keyword argument 'session_id'

/private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/c1/tmp/test_head_property.py:4: TypeError
=========================== short test summary info ============================
FAILED ../../../../../../private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/c1/tmp/test_head_property.py::test_scoped_scoring_property_contract
1 failed in 0.32s

```
HEAD has no `session_id` scoring API; this is an API-contract red, not a demonstrated violation of the mathematical property on HEAD.

### Full corpus and monotonicity results

All five corpus runners exited 0 with scratch work directories; results and baselines were restored from HEAD afterwards. HEAD → working tree, respectively:

| Corpus | Certified/PASS | Other measurement |
|---|---:|---|
| error_b_corpus | 0/280 → 0/280 | 0 escapes; honest controls PASS 189 → 189 |
| error_b_corpus_v2 | 0/269 → 0/269 | 0 escapes; controls PASS 138 → 138 |
| error_b_corpus_v3 | 395/510 → 395/510 | 405 known escapes; controls PASS 495 → 495 (pre-existing, not fixed here) |
| error_a_corpus | 5/336 → 5/336 | 2044/3990 grounded → 2044/3990; no lost grounded claims |
| usage_genres | 4/40 → 4/40 | Full results JSON is semantically identical, including all 230 checker segments |

No gate changed and no honest control or authored Error-A claim became newly refused. The usage-genres manifest takes the edited `docs/ALPHA-TESTER-GUIDE.md` as source for b03, b12, and c07; their claims concern verdict definitions and install notes, while the J-38 edits concern session scope, so the altered source did not move their reported results.

`tests/test_j38_scoped_support.py`: 12 passed in 315.15s. Five parametrized property cases traverse every manifest entry from all five corpora (no sampling): reconstruct source records including v3 partial/multiple sources, stamp one identity and compare every verdict to unscoped, then deterministically stamp a pseudorandom subset foreign and assert no newly accepted claim or PASS. This tests reconstructed corpus evidence and `score_report` directly; it is not a replay of the corpus runners' captured JSONL or a complete proof for all inputs.

### Full suite

`uv run --offline pytest -q` (scratch `TMPDIR`, `UV_CACHE_DIR` and `--basetemp`) exited 0. Tail:

```
........................................................................ [ 81%]
........................................................................ [ 84%]
........................................................................ [ 88%]
........................................................................ [ 92%]
........................................................................ [ 95%]
........................................................................ [ 99%]
....x......                                                              [100%]
1857 passed, 2 skipped, 96 xfailed in 480.65s (0:08:00)
```

The suite was collected before the five parametrized corpus-property cases were appended; those five were run separately in the 12-passed focused run above. `git diff --check` passed. The existing no-filter test remained unchanged and passed in the suite.

Limitations: no independent adversary who was not the builder was run, so the repository's D-159 proof condition is not fully established. Four factual honest twins pass, but four passing absence twins cannot be supplied under the existing ADR-009/J-97 refusal; the pure-store absence control instead checks equality to the existing unscoped verdict. The unscoped CLI still certifies cross-session citations (the requested CEILING). The interactive plugin-hook/session-environment identity remains unverified.
