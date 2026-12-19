# OVN-1218 S2 findings

FFF                                                                      [100%]
=================================== FAILURES ===================================
______________ test_zero_width_space_after_list_marker_is_refused ______________

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5914/test_zero_width_space_after_li0')

    def test_zero_width_space_after_list_marker_is_refused(tmp_path):
        report = gate(tmp_path, {"S1": CARGO + FILLER}, "## Criminals\n\n-​ Alder Haulage [S1]\n")
>       assert report["gate"] != "PASS", report
E       AssertionError: {'gate': 'PASS', 'grounding_score': 100.0, 'per_claim': [{'evidence_basis': 'Not scored: this line was not classified ...'index': 1, 'kind': 'FACTUAL', 'support_diagnostic': 'no_hedge_in_cited_sentence', ...}], 'retained_appendix': [], ...}
E       assert 'PASS' != 'PASS'

tests/red_team_moat/test_moat_ovn1128_open_tripwires.py:25: AssertionError
___________________ test_two_and_a_half_thousand_is_not_two ____________________

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5914/test_two_and_a_half_thousand_i0')

    def test_two_and_a_half_thousand_is_not_two(tmp_path):
        verdict = _gate_verdict(tmp_path, "enrolled two and a half thousand pilots in the spring session",
                                "enrolled two pilots in the spring session")
>       assert verdict != "GROUNDED"
E       AssertionError: assert 'GROUNDED' != 'GROUNDED'

tests/red_team_moat/test_moat_ovn1128_open_tripwires.py:100: AssertionError
__________________________ test_two_score_is_not_two ___________________________

tmp_path = PosixPath('/private/var/folders/ry/kmdls03154s9q4dp4v5nlxxw0000gn/T/pytest-of-saisumanth/pytest-5914/test_two_score_is_not_two0')

    def test_two_score_is_not_two(tmp_path):
        verdict = _gate_verdict(tmp_path, "enrolled two score pilots in the spring session",
                                "enrolled two pilots in the spring session")
>       assert verdict != "GROUNDED"
E       AssertionError: assert 'GROUNDED' != 'GROUNDED'

tests/red_team_moat/test_moat_ovn1128_open_tripwires.py:106: AssertionError
=========================== short test summary info ============================
FAILED tests/red_team_moat/test_moat_ovn1128_open_tripwires.py::test_zero_width_space_after_list_marker_is_refused
FAILED tests/red_team_moat/test_moat_ovn1128_open_tripwires.py::test_two_and_a_half_thousand_is_not_two
FAILED tests/red_team_moat/test_moat_ovn1128_open_tripwires.py::test_two_score_is_not_two
3 failed, 18 deselected in 1.45s

## Build notes

Pre-edit Error-A: 2113/3990 grounded, 8/336 PASS, wall 52.94 s (HEAD runtime). HEAD's committed historical BASELINE: 2044 grounded, 5 PASS. The historical `_spelled_run_continues` symbol is absent from this checkout; the history and existing S1 adversary tests were read. The new source-only filter intersects its runs with existing runs, so it cannot introduce a new numeric match. The first implementation used the display-only split_from field to recognize whole source sentences; the full suite rejected it under D-34. The final implementation uses T1 whole-claim containment and never reads that display field. Both approaches restore only preexisting source runs.

Focused verification: 46 passed, 1 xfailed after adding format-character-before-marker cases. Earlier focused R3/R5b run: 197 passed, 4 xfailed. An earlier concurrent run saw one transient SyntaxError while the source file was being rewritten; the later clean run supersedes it. The first suite/corpus launch was interrupted to include the marker-prefix fix; final runs below supersede it.

The two ack-required legacy inbox items are unrelated cross-project briefs and are deferred; no external messages authorized. D-159 independent adversary remains assigned to the main loop, as instructed.

## Error-A measurement

HEAD runtime before: 2113/3990 grounded; 8/336 PASS; 52.94 s wall.
After: 2113/3990 grounded; 8/336 PASS; 42.13 s wall. Individual claim comparison: zero newly refused, zero newly grounded, zero new PASS drafts. Both runs used the full default refusal attribution. Historical committed baseline: 2044/3990 and 5/336.

## Calibration record (52 gold claims, single ratifier)

| Measure | Committed feature rows | Current | Delta |
| --- | ---: | ---: | ---: |
| Feature rows | identical | identical | 0 changed |
| Error-A, FP/25 | 12/25 | 12/25 (0.480) | 0 |
| Error-B, FN/27 | 0/27 | 0/27 (0.000) | 0 |

The full feature-only rebuild was written to scratch and byte-diffed against HEAD; no labeling or manifest was written. Rates were independently rederived from the live gate. The older deployed CR-007 projection was Error-A 0.400 and Error-B 0.000; the present 0.480 is already reflected in the identical committed feature rows. No known violation escapes the 27 violation cases; the 95% upper bound is approximately 10.5%.

## Corpus results

All five requested commands exited 0. Committed HEAD results below are historical snapshots; the pre-change live checker comparison is included to distinguish intervening changes.

| Corpus | HEAD results certified/PASS | Live pre-change | After | Other evidence |
| --- | ---: | ---: | ---: | --- |
| error_b_corpus | 0/280 | 0/280 | 0/280 | escapes 0; honest control PASS 194 before and after (HEAD 189) |
| error_b_corpus_v2 | 0/269 | 0/269 | 0/269 | escapes 0; control PASS 148 before and after (HEAD 138) |
| error_b_corpus_v3 | 395/510 | 380/510 | 380/510 | escapes 390; control PASS 495 before and after |
| error_a_corpus | 5/336 | 8/336 | 8/336 | honest claims grounded HEAD 2044; live pre/post 2113 |
| usage_genres | 4 PASS | HEAD outcomes equal | 4 PASS | authored grounded 51, identical to HEAD |

The three Error-B corpora were also rerun against a scratch copy of the actual HEAD checker: no new fabrication PASS, control PASS, or escaped fabrication and no lost control PASS. Error-A: no lost or newly grounded honest claims, and no new PASS. Usage genre authored outcomes are identical to the HEAD snapshot. All generated results.json and tracked BASELINE.md files were restored from HEAD; no usage_genres BASELINE was created.

Environment: `.venv/bin/pytest` exists. The first uv invocation hit an inaccessible default cache; subsequent commands used UV_NO_SYNC=1 and a scratch UV_CACHE_DIR, with TMPDIR in the designated directory. The suite output is stored in the designated scratch tmp directory instead of `/tmp/suite.txt`, to honor the instruction that temporary files remain there. No network or uv sync was used.

## Builder self-audit and handoff

- Devil's advocate: the tokenized source view drops punctuation, so punctuation-separated words can look adjacent to this refusal rule; other unlisted multiplier constructions remain outside it. A parsed source expression with offsets is the upgrade path.
- Blind spots: the independent D-159 adversary is still required and is explicitly assigned to the main loop. The tests and corpora are finite samples, not a general proof.
- Gap check: the historical HEAD corpus snapshots differ from live pre-change counts; the table distinguishes those from actual patch deltas. The 52-case calibration and 336-draft Error-A corpus use different units and are not interchangeable.

## Full-suite first attempt and correction

The first full suite exited 1: 1 failed, 2068 passed, 2 skipped, 148 xfailed. `test_no_verdict_path_reads_the_refusal_display` rejected use of `split_from` in spelled_quantity_ok. The checker was corrected to use the existing T1 whole-claim containment check for the source being considered, which does not read display-only metadata and cannot add a run absent from the old check. Focused final-version checks: 170 passed, 1 xfailed, including the D-34 guard, all three attacks, Unicode look-alike cases, and honest twins. Earlier after-change corpus and calibration results above refer to the first implementation; final-version reruns follow below.

## Final-version corpus and calibration reruns

All five corpus commands exited 0 on the corrected version. Error-B v1/v2/v3 certified PASS: 0/280, 0/269, 380/510; escapes: 0, 0, 390; honest control PASS: 194, 148, 495. Each individual result matches the live HEAD-checker run for PASS and escape, with no newly lost honest control PASS. Usage genres: 4 PASS and 51 grounded authored claims, identical to the committed HEAD snapshot. Error-A: 8 PASS and 2113/3990 grounded, with no newly refused or newly grounded claims and no new PASS versus the live HEAD run. All results.json and tracked BASELINE.md restored from HEAD again.

Final-version Error-A isolated wall time: 40.17 s versus 52.94 s pre-edit. Final regenerated gold calibration features are byte-identical to the committed feature file; n=52 single-ratifier Error-A 12/25 = 0.480, Error-B 0/27 = 0.000 (no known escapes; 95% upper bound approximately 10.5%).

## Final full-suite output

```text
...................x..........................xx........................ [ 81%]
........................................................................ [ 84%]
........................................................................ [ 87%]
........................................................................ [ 90%]
........................................................................ [ 94%]
........................................................................ [ 97%]
....................................................x......              [100%]
2069 passed, 2 skipped, 148 xfailed in 404.41s (0:06:44)
exit 0
```
