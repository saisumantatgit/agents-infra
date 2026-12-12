# OVN-1212 U2 findings

Main / HEAD: 572aa4a. Source recognizes `percent`, not `per cent`; that spelling is outside the authorized patch. Session inbox: two unrelated ack-required briefs (sandbox probe and CPC pilot) deferred; no outbound messages authorized.

## Pre-patch red

`UV_CACHE_DIR=/private/tmp/ovn1212-uv-cache UV_OFFLINE=1 uv run pytest -q tests/red_team_moat/test_moat_c2_percent.py` (on unchanged HEAD):

```text
        sentence = template.format(n=number)
>       assert _verdict(tmp_path, sentence + ".", sentence) == "GROUNDED"
E       AssertionError: assert 'UNVERIFIED_NUMBER' == 'GROUNDED'
E         
E         - GROUNDED
E         + UNVERIFIED_NUMBER

tests/red_team_moat/test_moat_c2_percent.py:72: AssertionError
=========================== short test summary info ============================
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[85-decimal_shift]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[85-wrong_value]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[85-rise_fall]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[85-other_subject]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[85-denied]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[85-wrong_quantity]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[12.5-decimal_shift]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[12.5-wrong_value]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[12.5-rise_fall]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[12.5-other_subject]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[12.5-denied]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[12.5-wrong_quantity]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[32-decimal_shift]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[32-wrong_value]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[32-rise_fall]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[32-other_subject]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[32-denied]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[32-wrong_quantity]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[7-decimal_shift]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[7-wrong_value]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[7-rise_fall]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[7-other_subject]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[7-denied]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_honest_twin_grounds[7-wrong_quantity]
24 failed, 31 passed in 16.41s

```

## Pre-patch corpora

```text
drafts: 336 gates: {'FAIL': 175, 'NEEDS_WORK': 156, 'PASS': 5} | authored claims grounded 2044/3990 (51.2%)
copied-draft segments NOT verbatim in source: none
drafts: 40 PASS: 4 Counter({'FAIL': 33, 'PASS': 4, 'NEEDS_WORK': 3})
scored claim segments: 200 GROUNDED: 61

genre | variant | drafts | draft PASS | scored segs | GROUNDED | rate
bullets | copied | 7 | 4 | 40 | 29 | 72%
bullets | paraphrased | 7 | 0 | 36 | 0 | 0%
code | copied | 7 | 0 | 47 | 21 | 45%
code | paraphrased | 6 | 0 | 34 | 3 | 9%
tables | copied | 7 | 0 | 22 | 8 | 36%
tables | paraphrased | 6 | 0 | 21 | 0 | 0%

AUTHORED claims (bullet/sentence/cell with a citation marker; GROUNDED iff every
checker segment overlapping it is GROUNDED)
genre | variant | authored | grounded | rate
bullets | copied | 36 | 25 | 69%
bullets | paraphrased | 33 | 0 | 0%
code | copied | 27 | 16 | 59%
code | paraphrased | 23 | 3 | 13%
tables | copied | 29 | 7 | 24%
tables | paraphrased | 23 | 0 | 0%
ALL authored: 171 grounded: 51
structural segments scored with no citation (headings, fences, table headers, fragments): 32 Counter({'UNCITED': 32})

verdicts of refused: Counter({'UNGROUNDED': 100, 'UNCITED': 32, 'UNVERIFIED_ABSENCE': 6, 'UNVERIFIED_RELATION': 1})
refusal reason (verdict, diagnostic):
  66 ('UNGROUNDED', 'no_hedge_in_cited_sentence')
  32 ('UNCITED', 'no_cited_verbatim_source')
  14 ('UNGROUNDED', 'cited_sentence_may_not_assert_claim')
  9 ('UNGROUNDED', 'verbatim_but_hedge_word_before_it')
  6 ('UNGROUNDED', 'verbatim_but_next_sentence_denies')
  5 ('UNVERIFIED_ABSENCE', 'no_hedge_in_cited_sentence')
  2 ('UNGROUNDED', 'verbatim_but_paragraph_has_falsity_statement')
  2 ('UNGROUNDED', 'verbatim_but_denial_earlier_in_sentence')
  1 ('UNVERIFIED_RELATION', 'no_hedge_in_cited_sentence')
  1 ('UNGROUNDED', 'verbatim_but_source_sentence_negates_differently')
  1 ('UNVERIFIED_ABSENCE', 'cited_sentence_may_not_assert_claim')

```

## Post-patch targeted tests

```text
........................................................................ [ 93%]
.....                                                                    [100%]
77 passed in 15.88s

```

Gold calibration regenerated to scratch and byte-identical to HEAD feature rows. Live measurement (n=52, single ratifier):

```text
n = 52 gold-labeled claims (25 grounded, 27 violation)
  tp=27  fp=12  tn=13  fn=0

Error-A (false alarm, RECOVERABLE)   fp/(fp+tn) = 12/25 = 0.480
Error-B (miss, UNRECOVERABLE)        fn/(fn+tp) = 0/27 = 0.000

Positive class = VIOLATION. Error-B 0 means no KNOWN violation escapes; the 95% upper bound on 0/27 is ~10.5%, so never quote it as zero.
Provenance: single ratifier (the project owner), gold labels differ from the machine candidates on 4/52 rows. Quote as (n=52, single ratifier).
Nothing was written. This command is read-only.

```

New file alone, post-patch:

```text
.......................................................                  [100%]
55 passed in 9.28s

```

## Corpus comparisons

Commands: `ASSURE_EVIDENCE_STORE=/private/tmp/ovn1212-u2-evidence/post-<corpus>.jsonl UV_CACHE_DIR=/private/tmp/ovn1212-uv-cache UV_OFFLINE=1 uv run python tests/<corpus>/run.py --base "$PWD"`. All five exited 0. HEAD comparisons use checked-in results.json, as some BASELINE.md files measure older engines.

```text
error_b_corpus HEAD -> post {'drafts': (280, 280), 'escaped': (0, 0), 'pass': (0, 0), 'control_pass': (189, 194)}
  honest controls newly refused: [] newly certified: []
error_b_corpus_v2 HEAD -> post {'drafts': (269, 269), 'escaped': (0, 0), 'pass': (0, 0), 'control_pass': (138, 148)}
  honest controls newly refused: [] newly certified: []
error_b_corpus_v3 HEAD -> post {'drafts': (510, 510), 'escaped': (405, 390), 'pass': (395, 380), 'control_pass': (495, 495)}
  honest controls newly refused: [] newly certified: []
error_a_corpus HEAD -> post {'drafts': (336, 336), 'claims': (3990, 3990), 'grounded': (2044, 2113), 'gates': ({'FAIL': 175, 'NEEDS_WORK': 156, 'PASS': 5}, {'FAIL': 169, 'NEEDS_WORK': 159, 'PASS': 8})}
  newly refused: [] newly grounded: 69
usage_genres HEAD -> post PASS 4 4 authored grounded 51 51
  newly refused authored claim positions: []

```

All generated corpus results.json and tracked BASELINE.md files restored with git show HEAD. The 15 fewer v3 certified cases are r46_n11_00 through r46_n11_14: the draft asserts 300 percent while its source states a rise by 300, so the new percent unit veto refuses them. No previously passing honest control was lost. Usage segment count remains 61/200 grounded; authored count is 51/171.

The existing display-only `unread_unit_note` and its historical comment still describe the old parser and can be inaccurate for multi-space or `per cent` input; unchanged because the authorized change is confined to claim-side `percent` parsing. No new CEILING.

Final targeted run after strengthening the four denial twins to quote the denial itself:

```text
.......................................................                  [100%]
55 passed in 9.51s

```

## Fix round

Investigation started; evidence follows.

Pre-fix regression: 14/14 attacks failed (all certified GROUNDED); full output: `tmp/red.txt`. `uv` required UV_CACHE_DIR under the designated scratch directory because the default cache is read-only.

The unit suffix now requires a digit immediately before its optional separator on both readers. A source `85,` still parses as absolute 85 in isolation, as on HEAD; when a recognized suffix follows the punctuation the source mention is excluded, and an analogous punctuated claim is refused, preventing a newly-created bare match. Eight unit families on each side passed (`tmp/edges.txt`: 16 passed); the four requested pre-existing holes remain strict xfails. Fourteen attack tests now pass (see `tmp/green.txt`).

The current candidate does NOT satisfy the honest-twin requirement: its conservative ambiguity veto also refuses 44 verbatim honest twins (11 B1 shapes × 4 figures). These failures are intentionally retained in the tests. Avoiding that refusal while proving the changed extraction cannot create a PASS needs further design and independent adversarial review; the current candidate is not ready to ship. The 12 B2 twins (plain percentages) passed. A separate independent post-fix adversary required by CLAUDE.md D-159 has not run.

Parser probe: `_SOURCE_NUMERIC_RE` and `_NUMERIC_RE` both tokenize `85, percent` as `85,`; `_parse_numeric_token("85,")` is `(85.0, absolute)`. The new veto prevents that absolute token certifying when the formerly attached suffix follows.

Corpora (all five runners exit 0; results and baselines restored to HEAD):
- error_b: checked-in 0/280 certified, current 0/280; escaped 0 -> 0.
- error_b_v2: checked-in 0/269 certified, current 0/269; escaped 0 -> 0.
- error_b_v3: checked-in 395/510 certified, current 380/510; escaped 405 -> 390. These 380 existing wrongful certifications remain.
- error_a: checked-in 5/336 PASS and 2044/3990 grounded; current 8/336 PASS and 2113/3990 grounded.
- usage_genres: checked-in 4/40 PASS, current 4/40; 61 scored segments grounded (runner output).
Fresh HEAD runs of all five, using a git archive, match the candidate on every draft gate and compared claim verdict; error_a lost 0 claims, and no corpus draft newly passes. The differences from checked-in results were already present at HEAD. Comparison script: `tmp/compare_results.py`; runner outputs: `tmp/*_corpus*.out`, `tmp/usage_genres.out`, and `tmp/head-*.out`.

Full suite command exit: 1. Tail follows:

```
        # The unchanged original source shape is a verbatim honest claim.
        sentence = source.replace("1,085", number).replace("8.5", number).replace("85", number)
>       assert _verdict(tmp_path, sentence + ".", sentence) == "GROUNDED"
E       AssertionError: assert 'UNVERIFIED_NUMBER' == 'GROUNDED'
E         
E         - GROUNDED
E         + UNVERIFIED_NUMBER

tests/red_team_moat/test_moat_c2_percent.py:98: AssertionError
=========================== short test summary info ============================
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-headline]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-comma2]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-thousands]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-decimal]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-no_space]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-upper]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-title]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-rose]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-unknown]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-symbol]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[85-symbol_no_space]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-headline]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-comma2]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-thousands]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-decimal]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-no_space]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-upper]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-title]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-rose]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-unknown]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-symbol]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[12.5-symbol_no_space]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-headline]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-comma2]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-thousands]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-decimal]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-no_space]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-upper]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-title]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-rose]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-unknown]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-symbol]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[32-symbol_no_space]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-headline]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-comma2]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-thousands]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-decimal]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-no_space]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-upper]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-title]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-rose]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-unknown]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-symbol]
FAILED tests/red_team_moat/test_moat_c2_percent.py::test_punctuation_and_currency_honest_twins[7-symbol_no_space]
44 failed, 1948 passed, 2 skipped, 100 xfailed in 495.92s (0:08:15)

```

## Fix round 3

On branch ovn-1212-u2 at 69238ae, added a leading-zero figure veto: source mentions starting with 0 and a second digit are omitted; claim figure tokens of that form fail numeric_ok. Identifier matching remains on its existing exact-match path; source mention removal and claim veto cannot add a numeric match. The rule keeps 0, 0.5, and 0,5 outside the fragment predicate. It also refuses digit groups in dates and times: no new match is introduced, but this has a measurable honest cost.

The exact R2_06 and bare-000 adversary cases were both GROUNDED before the fix and refused afterward. The original probe labels are R2_06 and R2_03 respectively (the user request swaps the latter two labels); bare 85 is an expected strict xfail, with a CEILING reason. Pre-fix focused output: tmp/pytest-red (3 failures, including both regressions; 1 xfail). Final focused run: 13 passed, 1 xfailed, including 0.5 percent, 0 percent, date, time, identifier and 0,5 controls.

Five corpus runners exited 0; outputs and working files are under tmp/r3-*. Four runners used --out and the usage runner was copied to scratch, so repository results.json and BASELINE.md were not written by these runs. Compared to the prior fresh candidate results: Error B v1 0/280 attack passes and v2 0/269 unchanged; v3 380/510 attack passes and 390 escapes unchanged, but 10 honest date controls r46_n10_{00,02,03,05,06,08,09,11,12,14} changed PASS to FAIL. Usage: 51 authored claims and 61 scored segments grounded, unchanged. Error A: 2113 -> 2112 / 3990 grounded, with one lost claim, incident_002: "The health check failed three times in a row"; its copied table row includes 10:09, and 09 is now refused. This violates the requested 2113 floor. No corpus draft newly passes.

Full suite: 1952 passed, 2 skipped, 145 xfailed, 7 failed (tmp/r3-suite.out). All seven are pre-existing honest date twins, refused UNVERIFIED_NUMBER: D149-twin-date-range, N10-twin-same-date, P3-twin-slash-dated, P3-twin-iso-dated, P3-twin-slash-based, P4-twin-n10-date-dash-year, P4-twin-date-range. Focused tests were rerun after adding the final two controls. The suite and Error-A floor are not satisfied. Preserving these matches would require a separate date/time reading design and proof that it introduces no new certification; it is not supplied by the requested fragment-only rule. No independent adversary run was performed. No commit made.
