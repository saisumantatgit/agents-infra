# OVN-1128-M4 findings

Commit: 6581148 on ovn-1128-m4 (not pushed). Base for comparison: ovn-1128-cm (HEAD before commit was identical to it).

## Root cause
`_e2_heading_asserts` built `original_words` from the UNTRIMMED body and indexed it with the position `i` of a token from
`words = _tokenize(_e2_trim(body))`. The two lists diverge when trimming drops edge punctuation that `\w` keeps (`_` is
category Pc, stripped by trim but matched by `\w`: "__ bank Fines" -> original ["__","bank","Fines"], words ["bank","fines"])
or when casefold splits a word ("İ" -> "i" + U+0307, not \w: "Boldİfines" -> one original word, two folded tokens).
Effects on base: IndexError -> whole report dies ("## Boldİfines"); capital of the wrong word read -> "## __ bank Fines" PASS 100.0.

## Diff summary (scripts/ground_check.py)
- `_e2_strip_edges` (new, pure): the edge whitespace/punctuation trim loop, extracted unchanged.
- `_e2_trim` now = `_e2_strip_edges(" ".join(_nfkc(text).casefold().split()))` (identical behaviour).
- `_e2_trim_cased` (new, single purpose, no flag): same without casefold.
- `_e2_aligned_capitals(heading, words)` (new, pure): folds char-by-char keeping each folded char's source case; returns
  per-token capitals, or None if the cased reading does not tokenize to exactly `words`.
- `_e2_heading_asserts`: None -> return True (refused as asserting heading, never raised). Capital test =
  aligned capital OR index past end of old `original_words` (where base crashed) OR old `original_words[i]` capital.
  The OR keeps every base refusal ("__ Bank fines" stays refused) - strictly additive.
- #51's two CEILING notes kept: unkeyed cache valid for one store per run; disowned-span latency (~1.2s vs 0.2s at 30x200).
- Honest limit: an exhaustive single-codepoint sweep (all 0x110000 codepoints at 4 positions) found NO input reaching the
  None branch through `_e2_heading_asserts`; it is defensive. The live fixes are the capital re-read and the out-of-range
  branch. The OR'd legacy reading preserves base's over-refusal on shifted headings (Error-A cost, recoverable).

## Red-on-base (tests/red_team_moat/test_moat_e2_alignment.py, 7 tests)
Run in a git-archive copy of ovn-1128-cm (ground_check.py cmp-identical to base). Full output: red-on-base.txt.
- test_heading_that_crashed_yields_report_with_heading_refused: FAIL - "gate produced no stdout ... IndexError: list index out of range"
- test_capital_of_wrong_word_is_read_from_the_right_word: FAIL - base report {'gate': 'PASS', 'grounding_score': 100.0, ...}
- test_unalignable_heading_is_refused_not_raised: FAIL - AttributeError (helper absent on base; structural, not a property red)
- 4 pass on base by design (no-regression guards: "__ Bank fines" stays refused; "Bank fines", "__Bank__ fines", "Charges" stay NON_CLAIM + PASS).
On the new tree: 7 passed.

## Suite
`uv run pytest -q`: 1717 passed, 2 skipped, 90 xfailed, 0 failed (304s). No assertion or xfail touched.

## Corpus diff
All five corpora run with `--base` on BOTH base copy and new tree; results.json base-run vs new-run `cmp` byte-identical
for error_b_corpus, error_b_corpus_v2, error_b_corpus_v3, error_a_corpus, usage_genres. Zero claims moved.
FINDING (pre-existing, not this change): the COMMITTED tests/error_b_corpus_v3/results.json is STALE on the base tree -
regenerating it on unmodified ovn-1128-cm gives all-drafts escaped 490 -> 405, FAIL 20 -> 115, control_pass 510 -> 495
(control_pass drop = 15 controls now failing, e.g. class r45_f3 control_pass 15 -> 0: possible Error-A from PR #53/#54).
Regenerated copy: v3-results-regenerated.json. Committed file left untouched (out of scope); needs its own adjudication.
