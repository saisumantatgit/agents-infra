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
