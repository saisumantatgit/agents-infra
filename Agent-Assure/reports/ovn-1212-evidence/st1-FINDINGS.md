# OVN-1212 STRETCH R3 findings

Using CPython 3.12.14
Creating virtual environment at: .venv
  × Failed to download `syntok==1.4.4`
  ├─▶ Request failed after 3 retries in 3.7s
  ├─▶ Failed to fetch:
  │   `https://files.pythonhosted.org/packages/47/0d/e9700408c99275692c57ac786edfbede03cf2a9818bd3ecbc4cbf21a4448/syntok-1.4.4-py3-none-any.whl`
  ├─▶ error sending request for url
  │   (https://files.pythonhosted.org/packages/47/0d/e9700408c99275692c57ac786edfbede03cf2a9818bd3ecbc4cbf21a4448/syntok-1.4.4-py3-none-any.whl)
  ├─▶ client error (Connect)
  ├─▶ dns error
  ╰─▶ failed to lookup address information: nodename nor servname provided, or
      not known

hint: `syntok` (v1.4.4) was included because `agent-assure` (v0.1.0) depends on `syntok`
xxx                                                                      [100%]
4 deselected, 3 xfailed in 1.25s
FFF                                                                      [100%]
=================================== FAILURES ===================================
_ test_blockquoted_list_item_under_heading_is_refused[> - Alder Haulage [S1]] __

tmp_path = PosixPath('/private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/st1/tmp/pytest-of-saisumanth/pytest-1/test_blockquoted_list_item_und0')
item = '> - Alder Haulage [S1]'

    @pytest.mark.parametrize("item", ["> - Alder Haulage [S1]", "> - Alder | Haulage [S1]"])
    def test_blockquoted_list_item_under_heading_is_refused(tmp_path, item):
        report = gate(tmp_path, {"S1": CARGO + FILLER}, f"## Criminals\n\n{item}\n")
>       assert report["gate"] != "PASS", report
E       AssertionError: {'gate': 'PASS', 'grounding_score': 100.0, 'per_claim': [{'evidence_basis': 'Not scored: this line was not classified ...'index': 1, 'kind': 'FACTUAL', 'support_diagnostic': 'no_hedge_in_cited_sentence', ...}], 'retained_appendix': [], ...}
E       assert 'PASS' != 'PASS'

tests/red_team_moat/test_moat_ovn1128_open_tripwires.py:33: AssertionError
_ test_blockquoted_list_item_under_heading_is_refused[> - Alder | Haulage [S1]] _

tmp_path = PosixPath('/private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/st1/tmp/pytest-of-saisumanth/pytest-1/test_blockquoted_list_item_und1')
item = '> - Alder | Haulage [S1]'

    @pytest.mark.parametrize("item", ["> - Alder Haulage [S1]", "> - Alder | Haulage [S1]"])
    def test_blockquoted_list_item_under_heading_is_refused(tmp_path, item):
        report = gate(tmp_path, {"S1": CARGO + FILLER}, f"## Criminals\n\n{item}\n")
>       assert report["gate"] != "PASS", report
E       AssertionError: {'gate': 'PASS', 'grounding_score': 100.0, 'per_claim': [{'evidence_basis': 'Not scored: this line was not classified ...'index': 1, 'kind': 'FACTUAL', 'support_diagnostic': 'no_hedge_in_cited_sentence', ...}], 'retained_appendix': [], ...}
E       assert 'PASS' != 'PASS'

tests/red_team_moat/test_moat_ovn1128_open_tripwires.py:33: AssertionError
_____ test_source_with_its_own_bare_name_line_does_not_ground_a_bare_name ______

tmp_path = PosixPath('/private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/st1/tmp/pytest-of-saisumanth/pytest-1/test_source_with_its_own_bare_0')

    def test_source_with_its_own_bare_name_line_does_not_ground_a_bare_name(tmp_path):
        report = gate(tmp_path, {"S1": "Alder Haulage\n" + CARGO + FILLER},
                      "## Criminals\n\n- Alder Haulage [S1]\n")
>       assert report["gate"] != "PASS", report
E       AssertionError: {'gate': 'PASS', 'grounding_score': 100.0, 'per_claim': [{'evidence_basis': 'Not scored: this line was not classified ...'index': 1, 'kind': 'FACTUAL', 'support_diagnostic': 'no_hedge_in_cited_sentence', ...}], 'retained_appendix': [], ...}
E       assert 'PASS' != 'PASS'

tests/red_team_moat/test_moat_ovn1128_open_tripwires.py:39: AssertionError
=========================== short test summary info ============================
FAILED tests/red_team_moat/test_moat_ovn1128_open_tripwires.py::test_blockquoted_list_item_under_heading_is_refused[> - Alder Haulage [S1]]
FAILED tests/red_team_moat/test_moat_ovn1128_open_tripwires.py::test_blockquoted_list_item_under_heading_is_refused[> - Alder | Haulage [S1]]
FAILED tests/red_team_moat/test_moat_ovn1128_open_tripwires.py::test_source_with_its_own_bare_name_line_does_not_ground_a_bare_name
3 failed, 4 deselected in 0.75s


## Intermediate honest regression before vocabulary repair
The first implementation grounded 2019/3990 versus HEAD 2044/3990. Lost claims (including repeats):
- product_docs_003: Exports download as a single archive
- readme_004: Releases follow semantic versioning
- readme_022: Releases follow semantic versioning
- news_brief_018: Around 3681 people live within a mile of the market hall
- hr_policy_007: Questions about the policy go to the people team
- hr_policy_014: Questions about the policy go to the people team
- hr_policy_019: Questions about the policy go to the people team
- hr_policy_022: Questions about the policy go to the people team
- api_reference_001: Use the `cursor` value from one page to request the next
- api_reference_001: Timestamps use the UTC time zone
- api_reference_008: Use the `cursor` value from one page to request the next
- api_reference_009: Timestamps use the UTC time zone
- api_reference_011: Use the `cursor` value from one page to request the next
- api_reference_017: Timestamps use the UTC time zone
- api_reference_020: Timestamps use the UTC time zone
- api_reference_021: Timestamps use the UTC time zone
- code_review_003: Haruto split the auth helper into two files
- code_review_004: Haruto split the report writer into two files
- code_review_012: Haruto split the report writer into two files
- code_review_018: Greta split the importer into two files
- code_review_019: Greta split the importer into two files
- code_review_020: Haruto split the importer into two files
- research_summary_000: Participants kept a daily log
- research_summary_015: Participants kept a daily log
- research_summary_021: Participants kept a daily log

The second implementation recognizes additional verb forms; final corpus results follow below.

## Final targeted tests
```
...........                                                              [100%]
11 passed, 4 deselected in 2.66s
```

## Final corpora vs tracked HEAD results.json
- error_b_corpus: certified 0 -> 0 / 280; escaped 0 -> 0; honest controls PASS 189 -> 189; newly passing drafts []; lost controls [].
- error_b_corpus_v2: certified 0 -> 0 / 269; escaped 0 -> 0; honest controls PASS 138 -> 138; newly passing drafts []; lost controls [].
- error_b_corpus_v3: certified 395 -> 395 / 510; escaped 405 -> 405; honest controls PASS 495 -> 495; newly passing drafts []; lost controls [].
- error_a_corpus: PASS 5 -> 5; grounded 2044 -> 2044 / 3990; newly refused honest claims []; newly passing drafts [].
- usage_genres: PASS 4 -> 4; authored grounded 51 -> 51; newly passing []; drafts with newly refused authored claims [].

Commands used `uv run --no-sync python -m pytest` / `uv run --no-sync python` because the environment was populated offline from another local project venv. The suite output path is inside the requested scratch tmp, rather than /tmp/suite.txt. Corpus work directories and TMPDIR were also inside scratch.

Independent adversarial review required by CLAUDE.md D-159 has not been performed. A closed verb vocabulary can confuse a name such as Alder Rose with a predicate; lazy blockquote continuations are outside the quote-prefix rule. Both ceilings require a parser upgrade.

## Remaining reproduced predicate ambiguity
A source `Alder Rose\nAlder Rose delivers cargo.` and draft `## Criminals\n\n- Alder Rose [S1]` still yield PASS / GROUNDED: `rose` is indistinguishable to the lexical predicate heuristic from the irregular verb in `Revenue rose`. This predates the change, and the honest `Revenue rose` case requires that exemption. A parser or stronger evidence model is needed to distinguish them; the requested shape is therefore not closed in general.

## Intermediate suite
The concurrent run ended with 1 failed, 1861 passed, 2 skipped, 93 xfailed. Its sole failure was a transient SyntaxError in a subprocess reading ground_check.py while a comment was patched; its isolated 46-test module passed. Full captured output: tmp/suite-intermediate.txt. A clean run with no concurrent edits follows.

Per-item differential against HEAD results: no newly escaped fabrication or newly passing control in any Error-B corpus; no newly grounded authored claims in Error-A or usage_genres. This is corpus evidence, not a proof outside the sampled cases.

## Final clean suite (exit 0)
```
........................................................................ [ 36%]
.....................xxxxxxxx.xxx.x..................................... [ 40%]
........................................................................ [ 44%]
......x............x...x.x..x........xxxxxxxxxxxxxx.xxxxxx.xxxx..xx..... [ 47%]
xxxx...........x.x.........xx.......s................................... [ 51%]
................................xx...................................... [ 55%]
........................................................................ [ 58%]
........................................................................ [ 62%]
........................................................................ [ 66%]
...........................................x............................ [ 69%]
........................................................................ [ 73%]
.........s..................................x..........................x [ 77%]
x....................................................................... [ 80%]
........................................................................ [ 84%]
........................................................................ [ 88%]
........................................................................ [ 91%]
........................................................................ [ 95%]
........................................................................ [ 99%]
......x......                                                            [100%]
1862 passed, 2 skipped, 93 xfailed in 96.00s (0:01:35)
```
