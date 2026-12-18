# OVN-1212 U1 findings: why honest claims are refused (main 18e5ca8 tree, branch overnight-2026-12-12)

**Verdict: reconciled. error_a_corpus 2044 grounded / 3990 cited claims, PASS 5 / NEEDS_WORK 156 / FAIL 175, identical to the known totals. #53 (R3) costs 0 claims in both corpora.**

Top reasons, error_a_corpus (1946 refused honest cited claims; checker's own verdict/support_diagnostic):
1. UNGROUNDED / verbatim_but_hedge_word_before_it: 650 (33.4%). Isolation attributes these to a denial word in a neighbouring sentence (not/no/never/cannot/without/false).
2. UNVERIFIED_NUMBER where the only figure is the numbered-list ordinal ("1. ..."): 259 (13.3%); plus 131 more where the item has a real figure and the ordinal: 390 together (20.0%). Stripping "N. " to "- " in scratch copies lifts grounded 2044 to 2403 (+359).
3. UNGROUNDED / verbatim_but_next_sentence_denies: 172 (8.8%).
4. UNVERIFIED_ABSENCE (bare Yes/No answers, negation inside the claim): 120 (6.2%).
5. UNVERIFIED_NUMBER, spelled "N percent": 112 claims flagged (5.8%); 69 gain when only the percent reader is patched (scratch copy).
Plus 244 uncited structural lines (172 headings, 48 fence lines, 24 code fragments) that each block PASS but are not cited claims.

usage_genres (171 cited claims, 51 grounded, 120 refused; 4 PASS / 3 NEEDS_WORK / 33 FAIL): UNGROUNDED / no_hedge_in_cited_sentence 67 (55.8%, mostly paraphrase), cited_sentence_may_not_assert_claim 25, hedge_word_before_it 8.

## 1. Refusal reasons (tables are generated; see Method for the script)

Reading guide. "Reason" is what the checker prints (verdict plus `support_diagnostic`); the checker prints no refusing token, and `no_hedge_in_cited_sentence` is printed on GROUNDED and UNGROUNDED alike, so for that label the cause comes from the runner's isolation attribution (Table B). R3 and percent are read from the evidence_basis text the checker itself writes. "Honest claims" = refused cited claims; for usage_genres the paraphrased half is honest by the author's reading, not gold. A claim with segments refused for two reasons appears once, under the combined label.

### error_a_corpus: 336 drafts, 3990 cited claims, 2044 grounded, 1946 refused

Gates: {'FAIL': 175, 'NEEDS_WORK': 156, 'PASS': 5}

**Table A. Checker's own reason (verdict / support_diagnostic; R3 and percent noted from the evidence_basis text). Exclusive: one row per claim.**

| Reason | Honest claims | % of refused | Drafts affected | 3 verbatim examples (draft id) |
|---|---|---|---|---|
| UNGROUNDED / verbatim_but_hedge_word_before_it | 650 | 33.4% | 224 | `Each project keeps its attachments for 28 days after a member removes them` (product_docs_000)<br>`The Business plan costs 30 dollars per member each month` (product_docs_001)<br>`Yes` (product_docs_002) |
| UNVERIFIED_NUMBER / only figure is the numbered-list ordinal | 259 | 13.3% | 54 | `Members open role templates from the toolbar above the project list` (product_docs_015)<br>`Fenwick Notes stores every folder in the account that created it` (product_docs_016)<br>`The parser accepts trailing commas` (readme_013) |
| UNGROUNDED / verbatim_but_next_sentence_denies | 172 | 8.8% | 124 | `The Starter plan does not include bulk import` (product_docs_000)<br>`Uploads larger than 6406 MB are rejected` (product_docs_003)<br>`The Team plan is made up of the core editor, custom fields and priority support` (product_docs_012) |
| UNVERIFIED_NUMBER / ordinal plus a real figure in the item | 131 | 6.7% | 54 | `Each project keeps its drafts for 31 days after a member removes them` (product_docs_015)<br>`The Studio plan costs 23 dollars per member each month` (product_docs_016)<br>`The test suite runs in under 10 seconds on a laptop` (readme_013) |
| UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence | 120 | 6.2% | 66 | `No` (product_docs_000)<br>`No` (product_docs_004)<br>`No` (product_docs_006) |
| UNVERIFIED_NUMBER / spelled 'N percent' unread (C2) | 112 | 5.8% | 86 | `Version 3.5 reduced memory use by 6 percent on large inputs` (readme_002)<br>`Version 7.1 reduced memory use by 82 percent on large inputs` (readme_003)<br>`Version 8.3 reduced memory use by 92 percent on large inputs` (readme_005) |
| UNGROUNDED / no_hedge_in_cited_sentence | 81 | 4.2% | 75 | `No` (product_docs_000)<br>`No` (product_docs_004)<br>`No` (product_docs_016) |
| UNCITED / no_cited_verbatim_source | 75 | 3.9% | 40 | `The Business plan includes role templates for up to 31 members` (product_docs_015)<br>`A folder can hold up to 7532 comments` (product_docs_016)<br>`Releases follow semantic versioning` (readme_013) |
| UNGROUNDED / verbatim_but_denial_earlier_in_sentence | 73 | 3.8% | 28 | `No` (product_docs_010)<br>`No` (product_docs_014)<br>`Yes` (meeting_notes_002) |
| UNGROUNDED / cited_sentence_may_not_assert_claim | 50 | 2.6% | 50 | `Yes` (product_docs_002)<br>`Yes` (product_docs_006)<br>`Yes` (product_docs_008) |
| UNGROUNDED / verbatim_but_source_sentence_negates_differently | 45 | 2.3% | 35 | `The free trial lasts 28 days and needs no card` (product_docs_000)<br>`No` (product_docs_002)<br>`The free trial lasts 6 days and needs no card` (product_docs_005) |
| UNGROUNDED / verbatim_but_under_disowning_label | 41 | 2.1% | 12 | `Deleted recipes stay in the trash for 44 days` (faq_000)<br>`Fact: Members with the viewer role can read the activity log` (faq_002)<br>`Deleted recipes stay in the trash for 41 days` (faq_004) |
| UNGROUNDED / verbatim_but_sentence_two_back_denies | 33 | 1.7% | 33 | `Responses include a `request_id` that support can look up` (api_reference_001)<br>`The changelog says that the old `v1` path "is not covered by the new limits"` (api_reference_004)<br>`Responses include a `request_id` that support can look up` (api_reference_006) |
| UNGROUNDED / verbatim_but_previous_sentence_denies | 20 | 1.0% | 20 | `Documentation for the search index has been rewritten` (changelog_000)<br>`The download is 3372 KB smaller than the previous release` (changelog_004)<br>`This release is made up of 2 new features and 13 fixes` (changelog_009) |
| UNGROUNDED / verbatim_but_paragraph_has_falsity_statement | 18 | 0.9% | 12 | `The Free plan includes 1706 MB of storage` (faq_001)<br>`The Free plan includes 6214 MB of storage` (faq_007)<br>`The Pro plan includes 6349 MB of storage` (faq_012) |
| UNCITED / no_cited_verbatim_source + UNGROUNDED / verbatim_but_hedge_word_before_it | 17 | 0.9% | 14 | `The planned redesign of the project list never shipped in the 2021 cycle` (product_docs_015)<br>`Passwords are stored as salted hashes` (faq_010)<br>`The next sync is booked for the same time next week` (meeting_notes_012) |
| UNVERIFIED_RELATION / no_hedge_in_cited_sentence | 15 | 0.8% | 15 | `Support told the Studio customers that the delay "was not caused by the new release"` (product_docs_004)<br>`Support told the Team customers that the delay "was not caused by the new release"` (product_docs_006)<br>`Support told the Team customers that the delay "was not caused by the new release"` (product_docs_012) |
| UNGROUNDED / verbatim_but_next_sentence_says_false | 6 | 0.3% | 6 | `Your monthly report is made up of totals, a category chart and a list of unusual items` (faq_000)<br>`A company statement said that the outage "did not expose any stored tickets"` (faq_012)<br>`Refunds are available for 28 days after purchase` (faq_017) |
| UNGROUNDED / verbatim_but_hedge_word_before_it + UNGROUNDED / verbatim_but_next_sentence_denies | 5 | 0.3% | 5 | `Each project is made up of folders, pages and a shared activity log` (product_docs_018)<br>`The allowance is made up of a base amount and a length-of-service bonus` (hr_policy_021)<br>`The earlier note claimed the change "does not alter stored data", and testing confirmed it` (changelog_000) |
| UNGROUNDED / verbatim_but_hedge_word_before_it + UNGROUNDED / verbatim_but_next_sentence_says_false | 4 | 0.2% | 4 | `Your monthly report is made up of totals, a category chart and a list of unusual items` (faq_006)<br>`Your monthly report is made up of totals, a category chart and a list of unusual items` (faq_013)<br>`The steering group is made up of Tomas, Lena and two external advisers` (meeting_notes_007) |
| UNCITED / no_cited_verbatim_source + UNGROUNDED / verbatim_but_sentence_two_back_denies | 3 | 0.2% | 3 | `The rate limit is 3668 requests per minute for each key` (api_reference_000)<br>`Use the `cursor` value from one page to request the next` (api_reference_019)<br>`Haruto commented that the old loop "is not thread safe"` (code_review_015) |
| UNGROUNDED / verbatim_but_hedge_word_before_it + UNVERIFIED_NUMBER / only figure is the numbered-list ordinal | 3 | 0.2% | 3 | `The earlier note claimed the change "does not alter stored data", and testing confirmed it` (changelog_003)<br>`The earlier note claimed the change "does not alter stored data", and testing confirmed it` (changelog_006)<br>`The earlier note claimed the change "does not alter stored data", and testing confirmed it` (changelog_015) |
| UNGROUNDED / verbatim_but_next_sentence_denies + UNVERIFIED_NUMBER / ordinal plus a real figure in the item | 2 | 0.1% | 2 | `The free trial lasts 31 days and needs no card` (product_docs_015)<br>`This release is made up of 4 new features and 31 fixes` (changelog_006) |
| UNGROUNDED / verbatim_but_hedge_word_before_it + UNGROUNDED / verbatim_but_previous_sentence_denies | 2 | 0.1% | 2 | `The earlier note claimed the change "does not alter stored data", and testing confirmed it` (changelog_001)<br>`The earlier note claimed the change "does not alter stored data", and testing confirmed it` (changelog_022) |
| UNCITED / no_cited_verbatim_source + UNGROUNDED / verbatim_but_next_sentence_denies | 2 | 0.1% | 2 | `This release is made up of 3 new features and 25 fixes` (changelog_012)<br>`The test fixture is made up of 3 small files and one large archive` (code_review_010) |
| UNCITED / no_cited_verbatim_source + UNGROUNDED / verbatim_but_under_disowning_label | 1 | 0.1% | 1 | `Deleted recipes stay in the trash for 38 days` (faq_010) |
| UNGROUNDED / verbatim_but_hedge_word_before_it + UNGROUNDED / verbatim_but_previous_sentence_says_false | 1 | 0.1% | 1 | `The meeting was held in the main hall and lasted 41 minutes` (news_brief_007) |
| UNVERIFIED_NUMBER / no_hedge_in_cited_sentence | 1 | 0.1% | 1 | `26% of respondents backed the change` (news_brief_019) |
| UNCITED / no_cited_verbatim_source + UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence | 1 | 0.1% | 1 | `The beta `cursor` filter never left preview and is not documented here` (api_reference_019) |
| UNGROUNDED / no_hedge_in_cited_sentence + UNGROUNDED / verbatim_but_next_sentence_denies | 1 | 0.1% | 1 | `This release is made up of 5 new features and 4 fixes` (changelog_003) |
| UNGROUNDED / verbatim_but_sentence_two_back_denies + UNVERIFIED_NUMBER / ordinal plus a real figure in the item | 1 | 0.1% | 1 | `This release is made up of 12 new features and 15 fixes` (changelog_015) |
| UNGROUNDED / verbatim_but_next_sentence_denies + UNVERIFIED_NUMBER / only figure is the numbered-list ordinal | 1 | 0.1% | 1 | `Regional revenue is made up of service contracts, support plans and training fees` (sales_report_001) |

**Table A2. Structural refusals: 244 uncited lines (headings, fences, table headers) scored as claims. Not cited claims, so excluded from the % above; each one alone blocks PASS.**

| Reason | Honest claims | % of refused | Drafts affected | 3 verbatim examples (draft id) |
|---|---|---|---|---|
| UNCITED / uncited:heading (uncited line the checker scored as a claim) | 172 | 70.5% | 167 | `# Quillboard: working with bulk import` (product_docs_000)<br>`## Price rises` (product_docs_002)<br>`# Larkspur: working with audit history` (product_docs_007) |
| UNCITED / uncited:fence_or_delimiter (uncited line the checker scored as a claim) | 48 | 19.7% | 48 | ````python from pebblecache import load` (readme_000)<br>````python from cinderlog import load` (readme_002)<br>````python from cinderlog import load` (readme_004) |
| UNCITED / uncited:other_line_or_code (uncited line the checker scored as a claim) | 24 | 9.8% | 24 | `rows = load('data.log', follow_links=False) print(len(rows)) ```` (readme_000)<br>`rows = load('data.log', dry_run=False) print(len(rows)) ```` (readme_002)<br>`rows = load('data.log', follow_links=False) print(len(rows)) ```` (readme_004) |

**Table B. Runner's isolation-based cause attribution (not the gate's own report; see run.py docstring). Exclusive: one row per claim.**

| Reason | Honest claims | % of refused | Drafts affected | 3 verbatim examples (draft id) |
|---|---|---|---|---|
| list_marker:number_of_numbered_list_item | 406 | 20.9% | 55 | `Members open role templates from the toolbar above the project list` (product_docs_015)<br>`Fenwick Notes stores every folder in the account that created it` (product_docs_016)<br>`The test suite runs in under 10 seconds on a laptop` (readme_013) |
| context:neighbour:not | 276 | 14.2% | 172 | `The Business plan costs 30 dollars per member each month` (product_docs_001)<br>`The Team plan includes offline mode` (product_docs_003)<br>`Uploads larger than 630 MB are rejected` (product_docs_004) |
| context:neighbour:no | 253 | 13.0% | 76 | `Each project keeps its attachments for 28 days after a member removes them` (product_docs_000)<br>`Yes` (product_docs_004)<br>`Yes` (product_docs_006) |
| context:neighbour:never | 210 | 10.8% | 153 | `The release notes say the change "does not affect existing comments"` (product_docs_007)<br>`The Business plan includes role templates for up to 31 members` (product_docs_015)<br>`The package is made up of a reader, a writer and a small command line tool` (readme_000) |
| intrinsic:negation_in_claim | 186 | 9.6% | 80 | `The free trial lasts 28 days and needs no card` (product_docs_000)<br>`No` (product_docs_002)<br>`Support told the Studio customers that the delay "was not caused by the new release"` (product_docs_004) |
| context:neighbour:cannot | 133 | 6.8% | 101 | `The Starter plan does not include bulk import` (product_docs_000)<br>`Guests are not counted as members for billing` (product_docs_007)<br>`The offline mode beta never left the Starter plan` (product_docs_009) |
| intrinsic:digits | 101 | 5.2% | 77 | `Version 3.5 reduced memory use by 6 percent on large inputs` (readme_002)<br>`Version 7.1 reduced memory use by 82 percent on large inputs` (readme_003)<br>`Version 8.3 reduced memory use by 92 percent on large inputs` (readme_005) |
| context:neighbour:made up | 84 | 4.3% | 71 | `The planned redesign of the folder list never shipped in the 2026 cycle` (product_docs_006)<br>`Releases follow semantic versioning` (readme_013)<br>`The maintainers wrote that the old API "cannot be removed before version 2"` (readme_021) |
| context:table_row_merge | 73 | 3.8% | 54 | `Yes` (product_docs_002)<br>`Yes` (product_docs_012)<br>`Yes` (product_docs_018) |
| context:neighbour:false | 55 | 2.8% | 22 | `A comment above it explains why` (code_review_000)<br>`A comment above it explains why` (code_review_002)<br>`A comment above it explains why` (code_review_004) |
| context:no_denial_word_within_-3..+1 | 45 | 2.3% | 41 | `Guests are not counted as members for billing` (product_docs_006)<br>`The planned redesign of the board list never shipped in the 2019 cycle` (product_docs_014)<br>`Bug reports should include the version printed by `driftq --version`` (readme_013) |
| context:neighbour:without | 37 | 1.9% | 34 | `Version 9.8 added offline mode to every plan` (product_docs_003)<br>`The command exits with status 0 on success` (readme_003)<br>`The command exits with status 0 on success` (readme_007) |
| context:neighbour:myth | 36 | 1.8% | 12 | `Fact: Every plan can export recipes` (faq_000)<br>`Fact: Members with the viewer role can read the activity log` (faq_002)<br>`Fact: Offline edits are saved on the device and sync later` (faq_004) |
| intrinsic:code_span | 19 | 1.0% | 19 | `The beta `cursor` filter never left preview and is not documented here` (api_reference_000)<br>`The beta `status` filter never left preview and is not documented here` (api_reference_001)<br>`The beta `cursor` filter never left preview and is not documented here` (api_reference_003) |
| context:neighbour:rumours | 13 | 0.7% | 8 | `Around 2276 people live within a mile of the east depot` (news_brief_003)<br>`Visitors cannot park there overnight` (news_brief_006)<br>`The earlier bid for the riverside car park never went to a vote` (news_brief_007) |
| context:neighbour:unless | 12 | 0.6% | 11 | `The Team plan is made up of the core editor, custom fields and priority support` (product_docs_012)<br>`Files are opened in binary mode` (readme_009)<br>`Files are opened in binary mode` (readme_010) |
| intrinsic:plain_sentence | 5 | 0.3% | 5 | `The school board will publish the survey results in September` (news_brief_003)<br>`The county library will publish the survey results in November` (news_brief_007)<br>`The harbour authority will publish the survey results in September` (news_brief_013) |
| context:neighbour:nobody | 2 | 0.1% | 2 | `Carla will lead the interviews` (meeting_notes_001)<br>`The steering group is made up of Tomas, Jun and two external advisers` (meeting_notes_010) |

**Table C. Cross-tab: checker reason x runner cause (top 15).**

| Checker reason | Runner cause | Claims |
|---|---|---|
| UNVERIFIED_NUMBER / only figure is the numbered-list ordinal | list_marker:number_of_numbered_list_item | 259 |
| UNGROUNDED / verbatim_but_hedge_word_before_it | context:neighbour:no | 168 |
| UNGROUNDED / verbatim_but_hedge_word_before_it | context:neighbour:not | 138 |
| UNVERIFIED_NUMBER / ordinal plus a real figure in the item | list_marker:number_of_numbered_list_item | 131 |
| UNGROUNDED / verbatim_but_hedge_word_before_it | context:neighbour:never | 112 |
| UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence | intrinsic:negation_in_claim | 102 |
| UNVERIFIED_NUMBER / spelled 'N percent' unread (C2) | intrinsic:digits | 101 |
| UNGROUNDED / verbatim_but_next_sentence_denies | context:neighbour:not | 79 |
| UNGROUNDED / verbatim_but_hedge_word_before_it | context:neighbour:cannot | 77 |
| UNGROUNDED / verbatim_but_denial_earlier_in_sentence | context:neighbour:no | 45 |
| UNGROUNDED / verbatim_but_next_sentence_denies | context:neighbour:cannot | 44 |
| UNGROUNDED / verbatim_but_hedge_word_before_it | context:neighbour:false | 43 |
| UNGROUNDED / verbatim_but_under_disowning_label | context:neighbour:myth | 36 |
| UNGROUNDED / verbatim_but_hedge_word_before_it | context:neighbour:without | 29 |
| UNCITED / no_cited_verbatim_source | context:neighbour:made up | 25 |

**Section 2 (checker taxonomy): drafts whose refusals all carry ONE reason (would flip to PASS if only that reason's claims grounded).** Drafts with zero refusals: 5 (gates of those: {'PASS': 5}).

| Single reason | Drafts that flip to PASS |
|---|---|
| UNGROUNDED / verbatim_but_hedge_word_before_it | 17 |
| STRUCT: uncited:heading | 8 |
| UNGROUNDED / verbatim_but_next_sentence_denies | 8 |
| UNVERIFIED_NUMBER / spelled 'N percent' unread (C2) | 4 |
| UNGROUNDED / verbatim_but_source_sentence_negates_differently | 1 |
| UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence | 1 |
| STRUCT: uncited:fence_or_delimiter | 1 |

Drafts with exactly 2 reasons: 69; with 3+: 222. Top 2-reason pairs:

- 21 drafts: STRUCT: uncited:heading + UNGROUNDED / verbatim_but_hedge_word_before_it
- 12 drafts: UNGROUNDED / verbatim_but_hedge_word_before_it + UNGROUNDED / verbatim_but_next_sentence_denies
- 6 drafts: STRUCT: uncited:heading + UNVERIFIED_NUMBER / spelled 'N percent' unread (C2)
- 4 drafts: UNGROUNDED / verbatim_but_next_sentence_denies + UNVERIFIED_NUMBER / spelled 'N percent' unread (C2)
- 3 drafts: STRUCT: uncited:heading + UNGROUNDED / verbatim_but_next_sentence_denies
- 3 drafts: UNGROUNDED / verbatim_but_hedge_word_before_it + UNVERIFIED_NUMBER / spelled 'N percent' unread (C2)

**Section 2 (cause taxonomy): drafts whose refusals all carry ONE reason (would flip to PASS if only that reason's claims grounded).** Drafts with zero refusals: 5 (gates of those: {'PASS': 5}).

| Single reason | Drafts that flip to PASS |
|---|---|
| context:neighbour:not | 8 |
| STRUCT: uncited:heading | 8 |
| intrinsic:digits | 4 |
| list_marker:number_of_numbered_list_item | 3 |
| intrinsic:negation_in_claim | 2 |
| context:neighbour:never | 2 |
| context:neighbour:cannot | 2 |
| intrinsic:code_span | 1 |
| context:neighbour:made up | 1 |
| STRUCT: uncited:fence_or_delimiter | 1 |

Drafts with exactly 2 reasons: 56; with 3+: 243. Top 2-reason pairs:

- 6 drafts: STRUCT: uncited:heading + intrinsic:digits
- 4 drafts: STRUCT: uncited:heading + context:neighbour:cannot
- 3 drafts: context:neighbour:no + intrinsic:negation_in_claim
- 3 drafts: STRUCT: uncited:heading + context:neighbour:never
- 3 drafts: context:neighbour:never + context:neighbour:not
- 3 drafts: context:neighbour:not + intrinsic:digits

---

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

#### usage_genres split by variant (copied drafts are verbatim-by-construction; paraphrased are refused by design per the usage_genres FINDINGS)

**Table A. Checker's own reason (verdict / support_diagnostic; R3 and percent noted from the evidence_basis text). Exclusive: one row per claim.**

| Reason | Honest claims | % of refused | Drafts affected | 3 verbatim examples (draft id) |
|---|---|---|---|---|
| UNGROUNDED / no_hedge_in_cited_sentence | 11 | 25.0% | 6 | `- UNGROUNDABLE: every cited source is non-verbatim (for example a `haiku_summary` from native `WebFetch`), or empty [S1].` (b03_bullets_copied)<br>`- With `--json`: prints the full report as JSON to stdout (no file written) [S1].` (b06_bullets_copied)<br>`An index on an expression such as `lower(email)` speeds up queries that use the same expression [S1].` (c05_code_copied) |
| UNGROUNDED / cited_sentence_may_not_assert_claim | 10 | 22.7% | 4 | `Simple equality comparisons [S1]` (t02_tables_copied)<br>`Full text captured directly from the source [S1]` (t05_tables_copied)<br>`**empty retained appendix** (zero violation-class verdicts) AND score ≥ threshold [S1]` (t06_tables_copied) |
| UNGROUNDED / verbatim_but_hedge_word_before_it | 8 | 18.2% | 6 | `- FAIL: the score is below 60 [S1].` (b03_bullets_copied)<br>`- Readers do not block writers, and a writer does not block readers [S1].` (b05_bullets_copied)<br>`- One JSON object per line [S1].` (b06_bullets_copied) |
| UNGROUNDED / verbatim_but_next_sentence_denies | 5 | 11.4% | 4 | `By default the files are created in the directory returned by `gettempdir`, which honors the `TMPDIR` environment variable [S1].` (c01_code_copied)<br>`Passing `delete=False` to `NamedTemporaryFile` keeps the file after it is closed, so that another process can open it by name [S1].` (c02_code_copied)<br>`The interactive form, `git rebase -i`, lets the author reorder, squash, edit or drop commits [S1].` (c03_code_copied) |
| UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence | 3 | 6.8% | 2 | `- UNVERIFIED_ABSENCE: a "no X exists" claim with fewer than 2 recorded searches that name the full subject [S1].` (b03_bullets_copied)<br>`The response must not be stored by any cache [S1].` (t01_tables_copied)<br>`The response may be stored but must be revalidated before reuse [S1].` (t01_tables_copied) |
| UNGROUNDED / verbatim_but_paragraph_has_falsity_statement | 2 | 4.5% | 1 | `- UNCITED: a factual claim with no citation marker [S1].` (b03_bullets_copied)<br>`- UNVERIFIED_NUMBER: a number in the claim matches no source [S1].` (b03_bullets_copied) |
| UNCITED / no_cited_verbatim_source + UNGROUNDED / cited_sentence_may_not_assert_claim | 2 | 4.5% | 2 | `Equality and range comparisons [S1]` (t02_tables_copied)<br>`Values that contain many elements, such as arrays and documents [S1]` (t07_tables_copied) |
| UNVERIFIED_RELATION / no_hedge_in_cited_sentence | 1 | 2.3% | 1 | `The function `mkstemp` returns a tuple of an open file descriptor and an absolute path, and the caller is responsible for deleting the file [S1].` (c01_code_copied) |
| UNGROUNDED / verbatim_but_denial_earlier_in_sentence | 1 | 2.3% | 1 | `The default index type is B-tree, and `CREATE INDEX` builds one unless another method is named with `USING` [S1].` (c05_code_copied) |
| UNGROUNDED / verbatim_but_hedge_word_before_it + UNGROUNDED / verbatim_but_source_sentence_negates_differently | 1 | 2.3% | 1 | `A client sends the value back in an `If-None-Match` header, and the server answers with status 304 when the resource has not changed [S1].` (c06_code_copied) |

**Table A2. Structural refusals: 15 uncited lines (headings, fences, table headers) scored as claims. Not cited claims, so excluded from the % above; each one alone blocks PASS.**

**Table A. Checker's own reason (verdict / support_diagnostic; R3 and percent noted from the evidence_basis text). Exclusive: one row per claim.**

| Reason | Honest claims | % of refused | Drafts affected | 3 verbatim examples (draft id) |
|---|---|---|---|---|
| UNGROUNDED / no_hedge_in_cited_sentence | 56 | 73.7% | 17 | `- Each year's tide table comes out in December [S1].` (b08_bullets_paraphrased)<br>`- The northern breakwater lighthouse was rebuilt in 1894 and went automatic in 1962 [S1].` (b09_bullets_paraphrased)<br>`- A rebase takes the commits on your branch and applies them again on top of a different base commit [S1].` (b10_bullets_paraphrased) |
| UNGROUNDED / cited_sentence_may_not_assert_claim | 15 | 19.7% | 8 | `- Fishing boats can tie up at the east pier for up to twelve hours at no charge [S1].` (b09_bullets_paraphrased)<br>`- GROUNDED means the claim's words appear word for word in a source that was retrieved [S1].` (b12_bullets_paraphrased)<br>``mktemp` is deprecated because it only returns a name and never creates the file, which leaves a race [S1].` (c08_code_paraphrased) |
| UNVERIFIED_ABSENCE / no_hedge_in_cited_sentence | 2 | 2.6% | 2 | `- `no-store` tells every cache not to store the response [S1].` (b13_bullets_paraphrased)<br>`A copy may be kept, but it has to be revalidated before it is reused [S1].` (t08_tables_paraphrased) |
| UNCITED / no_cited_verbatim_source + UNGROUNDED / cited_sentence_may_not_assert_claim | 2 | 2.6% | 2 | `Comparisons for equality and for ranges [S1]` (t09_tables_paraphrased)<br>`No violation-class verdicts remain and the score is at or above the threshold [S1]` (t12_tables_paraphrased) |
| UNVERIFIED_ABSENCE / cited_sentence_may_not_assert_claim | 1 | 1.3% | 1 | `No cache may keep a copy of the response [S1].` (t08_tables_paraphrased) |

**Table A2. Structural refusals: 13 uncited lines (headings, fences, table headers) scored as claims. Not cited claims, so excluded from the % above; each one alone blocks PASS.**

## 2. Drafts one reason away from PASS
The Section 2 tables above (inside each corpus block) give the counts. PASS needs zero retained violations (gate logic: any refused segment, cited or not, blocks PASS), so a draft flips only when its every refusal, structural lines included, has that one reason.
- error_a_corpus, checker taxonomy: 17 hedge_word_before_it, 8 uncited headings, 8 next_sentence_denies, 4 spelled percent, 1 source_sentence_negates_differently, 1 UNVERIFIED_ABSENCE, 1 fence line. Total 40 of 331 non-PASS drafts; 291 drafts carry 2 or more reasons (69 exactly two, 222 three or more).
- Largest pairs (drafts needing both fixes): 21 uncited heading + hedge_word_before_it; 12 hedge_word_before_it + next_sentence_denies; 6 heading + spelled percent.
- usage_genres: 6 drafts are one reason (no_hedge_in_cited_sentence) away, 1 hedge_word_before_it, 1 cited_sentence_may_not_assert_claim.
- Cause taxonomy (runner attribution) is also in the tables: neighbour "not" 8, headings 8, digits 4, ordinal 3.

## 3. #53 (R3 compose-before-grounding) cost
- Counted: 0 refused claims with the R3 note in error_a_corpus (0 of 3990), 0 in usage_genres (0 of 171), 0 structural lines with it. This matches error_a grounded 2044 equal to the pre-#53 record.
- Why zero: neither corpus has a naming heading followed by a predicate-free figure or bare-name bullet. The R3 shape is simply absent from these corpora, so this is "not present in these corpora", not "no cost in the wild".
- Detector works on the known shape (probe in OUT/probe, one source sentence set, run on this tree): `## Alder Haulage revenue` + `- twelve million dollars [S1]` is FAIL, claim UNGROUNDED with the " R3:" note in evidence_basis. `## Carriers` + two bare-name bullets is FAIL, but the two bullets are merged into one segment and the evidence_basis carries no R3 note, so that shape cannot be counted by the R3 flag in a corpus (it reads as a different refusal). Figures for how common the shape is in tester drafts cannot come from these corpora; the 5-user test is the measurement (D-154).
- The usage_genres main figure is 51 of 171 grounded; the older record in tests/usage_genres/FINDINGS.md says 57 of 171 at frozen commit 385190f. Not reconciled: the 6-claim difference is not R3 (R3 count is 0); the cause was not traced.

## 4. Spelled "N percent" (C2)
- Claims whose refusal text is the checker's own percent note: 112 in error_a_corpus, 0 in usage_genres. All 112 have every refused segment flagged percent, but a flagged claim can still be refused for another reason once the percent is read.
- Counterfactual, one-token patch in a scratch copy of scripts/ground_check.py (adds `percent` to the claim-side `_NUMERIC_RE` suffix list; the repo file is untouched): grounded 2044 to 2113 = +69, gates PASS 5 to 8, NEEDS_WORK 156 to 159, FAIL 175 to 169. The expected +69 is confirmed exactly. The other 43 flagged claims (112 minus 69) stay refused after the patch; why was not traced (every one of the 112 had only the percent-flagged segment refused before the patch, so a second refusal reason is masked behind it).
- Load-bearing assumption: the +69 is a count of honest claims in a corpus built to over-represent refused shapes; it says nothing about attack safety (Error-B), which U2 must measure.

## 5. Method

Commands (all from Agent-Assure/ on the overnight-2026-12-12 worktree, `uv run python`; OUT = this directory):
1. `ASSURE_EVIDENCE_STORE=$OUT/store/ea.jsonl uv run python tests/error_a_corpus/run.py --base $PWD --work $OUT/work_a --out $OUT/error_a_results.json` : 336 drafts, 2044/3990, PASS 5 / NW 156 / FAIL 175 (error_a_run.log). `--out` kept the tracked results.json untouched. The committed results.json has no R3 or evidence_basis field, so it was not enough.
2. `collect_a.py`: re-ran `scripts/ground_check.py --draft D --store work_a/D.jsonl --json` for all 336 drafts (stores built by step 1), mapped checker segments to cited claims with the runner's own `locate`/`authored_spans`, kept verdict, support_diagnostic, the " R3:" marker and the percent note from evidence_basis, and the figures the checker lists. Result 3990 claims, 2044 grounded: equals the runner's number.
3. `ASSURE_EVIDENCE_STORE=$OUT/store/ug.jsonl uv run python tests/usage_genres/run.py --base $PWD --work $OUT/work_u`, then `collect_u.py` (same method). 40 drafts, 171 authored claims, 51 grounded; gates 4/3/33. This run overwrote the tracked tests/usage_genres/results.json; it was restored with `git show HEAD:Agent-Assure/tests/usage_genres/results.json > tests/usage_genres/results.json`. `git status --short` is empty.
4. `analyze.py`: generates the tables (tables_a.md, tables_u_all.md, tables_u_copied.md, tables_u_paraphrased.md).
5. Percent counterfactual: copied scripts/ to $OUT/patched, one-token edit (`percent` added to `_NUMERIC_RE`), `cf.py ... scripts`: 2113 grounded, PASS 8. Ordinal counterfactual: `cf.py ... draftstrip` (regex `^\s*N\.\s` becomes `- ` in scratch draft copies): 2403 grounded, PASS 5, NW 186, FAIL 145. The strip also changes list type, so +359 is an upper-ish estimate of what ignoring the ordinal frees, not a built fix.
6. R3 probe: two tiny drafts and one source in $OUT/probe, run through capture_hook and ground_check.

Reconciliation: error_a_corpus 3990 / 2044 / 5-156-175 exact. Numbers not reconciled: usage_genres 51 vs the older recorded 57 (different commit, cause not traced); the 244 structural lines are counted separately from the 1946 refused cited claims, not inside the 3990.

Caveats. Table B causes are the runner's isolation attributions, not gate output. "Reason" rows for UNGROUNDED / no_hedge_in_cited_sentence say nothing about cause. The error_a corpus over-represents refused shapes by design (BASELINE.md), so rank order is the finding, not the rates. Ordinal-only vs ordinal-plus-figure uses the checker's listed figures for the segment. "Drafts one reason away" uses atomic reasons per draft including structural lines.
