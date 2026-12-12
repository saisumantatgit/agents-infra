### usage_genres (all 40 drafts): 40 drafts, 171 cited claims, 51 grounded, 120 refused

Gates: {'PASS': 4, 'FAIL': 33, 'NEEDS_WORK': 3}

**Table A. Checker's own reason (verdict / support_diagnostic; R3 and percent noted from the evidence_basis text). Exclusive: one row per claim.**

| Reason | Honest claims | % of refused | Drafts affected | 3 verbatim examples (draft id) |
|---|---|---|---|---|
| UNGROUNDED / no_hedge_in_cited_sentence | 67 | 55.8% | 23 | `- UNGROUNDABLE: every cited source is non-verbatim (for example a `haiku_summary` from native `WebFetch`), or empty [S1].` (b03_bullets_copied)<br>`- With `--json`: prints the full report as JSON to stdout (no file written) [S1].` (b06_bullets_copied)<br>`- Each year's tide table comes out in December [S1].` (b08_bullets_paraphrased) |
| UNGROUNDED / cited_sentence_may_not_assert_claim | 25 | 20.8% | 12 | `- Fishing boats can tie up at the east pier for up to twelve hours at no charge [S1].` (b09_bullets_paraphrased)<br>`- GROUNDED means the claim's words appear word for word in a source that was retrieved [S1].` (b12_bullets_paraphrased)<br>``mktemp` is deprecated because it only returns a name and never creates the file, which leaves a race [S1].` (c08_code_paraphrased) |
| UNGROUNDED / verbatim_but_hedge_word_before_it | 8 | 6.7% | 6 | `- FAIL: the score is below 60 [S1].` (b03_bullets_copied)<br>`- Readers do not block writers, and a writer does not block readers [S1].` (b05_bullets_copied)<br>`- One JSON object per line [S1].` (b06_bullets_copied) |
| UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence | 5 | 4.2% | 4 | `- UNVERIFIED_ABSENCE: a "no X exists" claim with fewer than 2 recorded searches that name the full subject [S1].` (b03_bullets_copied)<br>`- `no-store` tells every cache not to store the response [S1].` (b13_bullets_paraphrased)<br>`The response must not be stored by any cache [S1].` (t01_tables_copied) |
| UNGROUNDED / verbatim_but_next_sentence_denies | 5 | 4.2% | 4 | `By default the files are created in the directory returned by `gettempdir`, which honors the `TMPDIR` environment variable [S1].` (c01_code_copied)<br>`Passing `delete=False` to `NamedTemporaryFile` keeps the file after it is closed, so that another process can open it by name [S1].` (c02_code_copied)<br>`The interactive form, `git rebase -i`, lets the author reorder, squash, edit or drop commits [S1].` (c03_code_copied) |
| UNCITED / no_cited_verbatim_source + UNGROUNDED / cited_sentence_may_not_assert_claim | 4 | 3.3% | 4 | `Equality and range comparisons [S1]` (t02_tables_copied)<br>`Values that contain many elements, such as arrays and documents [S1]` (t07_tables_copied)<br>`Comparisons for equality and for ranges [S1]` (t09_tables_paraphrased) |
| UNGROUNDED / verbatim_but_paragraph_has_falsity_statement | 2 | 1.7% | 1 | `- UNCITED: a factual claim with no citation marker [S1].` (b03_bullets_copied)<br>`- UNVERIFIED_NUMBER: a number in the claim matches no source [S1].` (b03_bullets_copied) |
| UNVERIFIED_RELATION / no_hedge_in_cited_sentence | 1 | 0.8% | 1 | `The function `mkstemp` returns a tuple of an open file descriptor and an absolute path, and the caller is responsible for deleting the file [S1].` (c01_code_copied) |
| UNGROUNDED / verbatim_but_denial_earlier_in_sentence | 1 | 0.8% | 1 | `The default index type is B-tree, and `CREATE INDEX` builds one unless another method is named with `USING` [S1].` (c05_code_copied) |
| UNGROUNDED / verbatim_but_hedge_word_before_it + UNGROUNDED / verbatim_but_source_sentence_negates_differently | 1 | 0.8% | 1 | `A client sends the value back in an `If-None-Match` header, and the server answers with status 304 when the resource has not changed [S1].` (c06_code_copied) |
| UNVERIFIED_ABSENCE / cited_sentence_may_not_assert_claim | 1 | 0.8% | 1 | `No cache may keep a copy of the response [S1].` (t08_tables_paraphrased) |

**Table A2. Structural refusals: 28 uncited lines (headings, fences, table headers) scored as claims. Not cited claims, so excluded from the % above; each one alone blocks PASS.**

| Reason | Honest claims | % of refused | Drafts affected | 3 verbatim examples (draft id) |
|---|---|---|---|---|
| UNCITED / uncited:heading (uncited line the checker scored as a claim) | 13 | 46.4% | 13 | `# Verdicts in short` (b03_bullets_copied)<br>`# Reading a verdict` (b12_bullets_paraphrased)<br>`# Temporary files, part 1` (c01_code_copied) |
| UNCITED / uncited:fence_or_delimiter (uncited line the checker scored as a claim) | 6 | 21.4% | 6 | ````python import tempfile` (c01_code_copied)<br>````python import tempfile` (c02_code_copied)<br>````bash git rebase main git rebase --continue ```` (c03_code_copied) |
| UNCITED / uncited:other_line_or_code (uncited line the checker scored as a claim) | 6 | 21.4% | 3 | `with tempfile.` (c01_code_copied)<br>`with tempfile.` (c02_code_copied)<br>`with tempfile.` (c08_code_paraphrased) |
| UNCITED / uncited:table_header_row (uncited line the checker scored as a claim) | 3 | 10.7% | 2 | `\| Value \| Meaning \| Grounding tiers run?` (t05_tables_copied)<br>`\| Mode \| Do readers block writers?` (t11_tables_paraphrased)<br>`\| Do writers block readers?` (t11_tables_paraphrased) |

**Section 2 (checker taxonomy): drafts whose refusals all carry ONE reason (would flip to PASS if only that reason's claims grounded).** Drafts with zero refusals: 4 (gates of those: {'PASS': 4}).

| Single reason | Drafts that flip to PASS |
|---|---|
| UNGROUNDED / no_hedge_in_cited_sentence | 6 |
| UNGROUNDED / verbatim_but_hedge_word_before_it | 1 |
| UNGROUNDED / cited_sentence_may_not_assert_claim | 1 |

Drafts with exactly 2 reasons: 17; with 3+: 11. Top 2-reason pairs:

- 4 drafts: UNGROUNDED / cited_sentence_may_not_assert_claim + UNGROUNDED / no_hedge_in_cited_sentence
- 2 drafts: UNGROUNDED / no_hedge_in_cited_sentence + UNGROUNDED / verbatim_but_hedge_word_before_it
- 2 drafts: UNGROUNDED / no_hedge_in_cited_sentence + UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence
- 2 drafts: STRUCT: uncited:heading + UNGROUNDED / no_hedge_in_cited_sentence
- 2 drafts: UNCITED / no_cited_verbatim_source + UNGROUNDED / cited_sentence_may_not_assert_claim
- 1 drafts: STRUCT: uncited:fence_or_delimiter + UNGROUNDED / verbatim_but_next_sentence_denies
