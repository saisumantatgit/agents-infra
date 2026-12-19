# OVN-1218 M3 (R1 render-first): adversary findings

Verdict: 0 blockers found; 6 evasion classes certify PASS on both trees (residuals); honest cost is 0 corpus losses and 3 constructed losses.

Trees: origin/main and origin/ovn-1218-m3 extracted with git archive into main/ and branch/. Probe harness: probes/probe.py (runs the real CLI with each tree's .venv). Raw output: probes/{b,c,d}.out. Corpus results: res/.

## (a) Blockers: none
- **Why monotone:** `hidden` is read in one place only. It turns a verdict in `_NUMERATOR_VERDICTS` into UNGROUNDED, and is cleared otherwise. It runs after J-38 `session_refusal` (whose UNVERIFIED_* verdicts are outside the numerator, so `hidden` cannot overwrite UNVERIFIED_CITATION or lose `has_unverified_citation`) and after R3 (already UNGROUNDED, so hidden_refusal is cleared and the R3 note stays). Numerator can only fall and retained_appendix only grows, so the gate cannot move toward PASS. Denominator is unchanged (NON_CLAIM skip is independent of verdict).
- **Other effects:** UNGROUNDED triggers `verbatim_refusal`, which can append text and overwrite `support_diagnostic` (display only). A crash in hidden_words would print no JSON and exit non-zero: not a pass.
- **Wiring:** only CLI `main()` passes `hidden=`; no other non-test caller of score_report exists in scripts/.
- **Empirical:** 70 probe drafts: no draft is PASS on branch and non-PASS on main. error_a_corpus: 3990 claims, 0 verdict differences, PASS drafts 8 vs 8. usage_genres: 230 claims, 0 differences.
- **New tests:** tests/red_team_moat/test_moat_r1_hidden_words.py, 36 passed and 3 xfailed (the CEILING cases) on the branch tree.

## (b) Residual evasions: PASS on BOTH trees, hidden word "not" (source "The permit was not renewed by the council in 2024.")
1. **Hidden markup across lines:** `The permit was <!--\nnot --> renewed by the council in 2024 [S1].`; `The permit was ~~\nnot~~ renewed ...`; and a soft wrap `The permit was ~~not~~\nrenewed ...` or a hard break (`~~not~~  \n`). Cause: claim text contains "\n", so it matches no line (the documented CEILING).
2. **Same word visible in another claim on the line:** `The permit was ~~not~~ renewed by the council in 2024 [S1]. Fees are not refundable [S2].` (S2 = "Fees are not refundable.") Both claims GROUNDED. Cause: `visible` is computed for the whole line, not for the claim's span.
3. **Same word visible inside the claim:** `The permit was ~~not~~ renewed by the council, not by the mayor, in 2024 [S1].` (source has "not ... not").
4. **Decomposer rewrite:** `The permit was ~~not~~ renewed by the council in 2024; the depot was opened in 2025 [S1].` The first claim becomes "... 2024 [S1]" (the citation is propagated), matches no line, and is GROUNDED with "not" hidden on the branch. The whole draft did not certify in my 3 attempts because the second clause failed on its own; the mapping miss is confirmed.
5. **Footnote reference:** `The permit was[^not] renewed ...` gives a GROUNDED claim on both trees (CommonMark has no footnotes, so "not" counts as visible; GitHub renders it as a superscript number). The draft is held at NEEDS_WORK only because the `[^not]` definition line scores UNCITED, which is incidental.
6. **Not evasions (caught or failing on main too):** inline `<s>`, `<del>`, `<span hidden>`, `display:none`, `<details>`, `<sup>`, inline comments, entities (`&#110;ot`), autolinks, image alt, link titles, reference links, table cell tricks, markup in a citation marker, zero-width characters: all non-PASS on main already. `\~~not\~~` and `[not](#)` PASS, but "not" is visible to the reader, so they are correct.

## (c) Honest cost: verbatim markdown source, PASS on main, refused on branch
- **Corpora:** 0 losses (error_a 3990 claims, usage_genres 230 claims).
- **`<br>`:** `The council approved the permit<br>for the new depot in 2024` is refused ("cannot see: br"). A pure loss.
- **Angle-bracket text:** `List<String>` ("string") and `Set the <name> field` ("name") are refused. Defensible, because HTML-passing renderers drop unknown tags, but it costs technical writing.
- **Honest strikethrough correction:** `The fee was ~~fifty~~ forty pounds` is refused ("fifty"). Arguably correct.
- **Code context ignored:** an indented code line `    The permit was ~~not~~ renewed ...` is refused, although the reader sees the literal `~~not~~`. The line-level parse ignores block context (same for fenced code).
- **No change:** inline link with URL, `&amp;`, images, `&nbsp;`/`&mdash;`, link titles and HTML comments already fail on main. Autolinks, emphasis, code, footnote markers, bare URLs, email autolinks and `__init__` pass on both.

## (d) Timing: error_a_corpus, --no-ablate, run sequentially
| Run | main real / user (s) | branch real / user (s) |
|---|---|---|
| jobs=8, run 1 | 18.7 / 84.2 | 18.1 / 97.2 |
| jobs=8, run 2 | 13.4 / 83.3 | 21.4 / 97.3 |
| jobs=1 | 78.1 / 65.4 | 102.4 / 83.3 |

The branch costs about 16% more CPU at jobs=8 and about 27% more at jobs=1. Wall time at jobs=8 is noisy. The first background pair (22.8 s vs 38.9 s) overlapped my probes and is discarded.

## Round 2 (origin/ovn-1218-m3 at ec70a5a, extracted to branch2/)
Verdict: 0 blockers; 3 of the residuals closed, 1 round-1 residual retracted, 2 still open; 1 new contrived cost from rendering fragments; about 24% more CPU than main.

- **(a) Blockers: none.** All 72 round-1 probes and 22 new ones (g, h) were run on main and branch2: no draft is PASS on branch2 and non-PASS on main. The score_report hunk is byte-identical to round 1; only `hidden_claim_words` changed, and it still adds to the hidden set (a union) and never removes from it. On the corpora, error_a has 3990 claims, 2113 grounded on main and on branch2, 0 per-segment verdict differences. usage_genres has 230 claims and 0 differences. The R1 test file gives 38 passed and 3 xfailed.
- **Correction to my round-1 method:** my first error_a diff compared claim text only, because the result rows hold `segments[].verdict` rather than a `verdict` key. I re-ran it on the verdicts for both rounds: still 0 differences, so the round-1 claim stands.
- **(b) Closed in round 2:** comment across lines (`<!--\nnot -->`); strike with a soft wrap or a hard break (`~~not~~\nrenewed`, `~~not~~  \n`); the same word visible in another claim on the line (`... [S1]. Fees are not refundable [S2].`); and the decomposer-split clause, now refused with "not".
- **(b) Retracted:** `~~\nnot~~` is not an evasion. markdown-it renders it as literal `~~ not~~`: a `~~` followed by whitespace opens nothing, so the reader sees "not".
- **(b) Still open:** the same word visible inside the claim itself (`The permit was ~~not~~ renewed by the council, not by the mayor, in 2024 [S1].` is PASS on both trees); and a GFM footnote `was[^not]` (the claim is GROUNDED on both; CommonMark has no footnotes). Other residuals not reachable through this change: claims whose text is rewritten, beyond the split case tested.
- **(c) New cost from rendering fragments:** 1 case, contrived. `The council met in March and ran `check [S1]. <b>verify</b>` on the permit in 2024 [S1].` is PASS on main and on round 1, and FAIL on round 2: the second fragment starts inside a code span, so `<b>` renders as HTML out of context and "b" counts as hidden. No other fragment case moved: bold, `<em>`, links, URLs and `&` across two sentences, `List<String>`, `<br>`.
- **(c) Costs carried over from round 1:** `<br>` (main PASS, branch FAIL); generics such as `Map<String, List<Integer>>` and `List<String>`; `<name>` placeholders; math such as `x<y and y>z` (a new finding: CommonMark parses `<y and y>` as an HTML tag, so "and" and "y" count as hidden); an honest strikethrough, where `~~It deferred the vote [S1]. It~~` makes the gate NEEDS_WORK. Corpus losses: 0 on error_a, 0 on usage_genres.
- **(d) Timing, error_a with --no-ablate, run sequentially:** jobs=1 gives main 105.9 s real / 77.0 s user and branch2 147.6 s real / 95.5 s user (+24% CPU). jobs=8 gives branch2 30.8 s real / 94.0 s user. The machine was busier than in round 1 (main jobs=1 took 78 s real then), so compare only within the round: round 2 adds about the same CPU cost as round 1 (+27%).
