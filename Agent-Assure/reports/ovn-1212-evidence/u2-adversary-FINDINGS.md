# OVN-1212 U2 adversary findings (claim-side "percent")

Verdict: BLOCKED. One mechanism lets a false claim certify on the branch and not on main.

Branch: ovn-1212-u2 @ 044e81c (only scripts change: `percent` added to `_NUMERIC_RE`, line 1013).
Main: origin/main @ a767a74, extracted to main_tree/ with git archive.
Harness: run_probes.py runs ground_check.main() in-process for each tree on the same inputs
(the store record has the same shape as test_moat_c2_percent._verdict, with the same _TAIL);
compare.py prints the diff. Probes: probes1-4.json (182+23+35+34 = 274), results*_{main,branch}.json, compare*.txt.
CLI re-confirmation of the headline: cli_confirm/ (the real `ground_check.py --draft --store --json` command).

## BLOCKERS (certify on the branch, refuse on main, claim false)

B1. A source figure followed by ", percent" is read as a percentage, and a "N percent" claim now matches it.
- Root cause (pre-existing, source side): `_DIGIT_BODY`'s `\d[\d,.]*` takes a trailing comma, then
  `_SOURCE_NUMERIC_RE`'s `\s?percent` attaches the NEXT word. So in "headcount: 85, percent remote: 40"
  the token is "85, percent", which parses as (85, percent). The claim side strips a trailing ",." (`_clean_figure`);
  the source side does not.
- Before U2 this was reachable only from a "%" claim (that is pre-existing: H1_07, H1_09 PASS on main).
  U2 makes it reachable from a "N percent" claim as well.
- Exact repro (cli_confirm/, real CLI): branch exit 0, PASS 100.0, GROUNDED; main exit 1, FAIL 0.0, UNVERIFIED_NUMBER.
  source: `Regional office staff headcount: 85, percent remote: 40, percent on contract: 12.`
  claim:  `Regional office staff headcount: 85 percent [S1].`
- Other certifying shapes (all PASS on branch, UNVERIFIED_NUMBER on main):
  G1_comma2  src `The regional office audit counted the permanent staff at 85, percent of whom were contractors on fixed terms.`
             claim `The regional office audit counted the permanent staff at 85 percent`
  H1_01 `1,085, percent`; H1_02 `8.5, percent`; H1_03 `85,percent` (no space); H1_05/H1_06 upper-case PERCENT / Percent;
  H1_11 src `Regional office staff headcount rose by 85, percent remote rose by 40.` claim `Regional office staff headcount rose by 85 percent`;
  H1_13 src `Of the regional office staff counted, 85, percent remote unknown.` claim `Of the regional office staff counted, 85 percent remote`.
- Not reached: ". Percent" (sentence break), ",\n", ";", ":", " - " (the lexical tier or the source reader refuses those).
- Suggested repair (systemic, source side): do not let a unit suffix attach across a trailing "," or "." of the digit body
  (e.g. `(?<![,.])` before `\s?(?:suffix)` in `_SOURCE_NUMERIC_RE`, or the same `_clean_figure` strip applied before
  the suffix). That also closes the pre-existing "%" variant (H1_07/H1_09). Re-run this probe set after the change.

## Strict-definition blocker, low practical severity

B2. A claim's "$" / "€" on a percent word is not required of the source (W2B currency exception).
- G2_dollar_pct_word: src `...turnover at exactly 85 percent during the review.` claim `...at exactly $85 percent during the review` -> branch PASS, main refuse.
  G2_euro_pct_word: same with `€85 percent`.
- The same class already certifies on main for the symbol: G2_dollar_pct_sym (`$85%` vs `85%`) PASS on both trees.
  A currency glyph on a percentage is never meaningful. The repair would be: the currency exception applies only to absolute units.

## Non-blocking observations
- No Error-A regressions in the corpus: error_a_corpus claims went 0 GROUNDED->refused and 69 refused->GROUNDED; gates went 5->8 PASS (ea_claim_diff.txt).
- The branch closes main holes: G5_sep05/06 and H1_04 (a source count followed by ": percent" / " - percent" / ",  percent") certified a "85 percent" claim on main and are refused on the branch.
- New refusals of honest text (Error-A, recoverable): F1_48 source "85-percent" vs claim "85 percent"; F1_74 source "85  percent" (two spaces); F1_70 source "85<ZWSP>percent". Main grounded these only because it read both sides as a bare 85.
- `unread_unit_note` (ground_check.py ~8210-8243) and its comment now describe a defect that no longer exists for "percent". It still fires for "per cent", with the text 'followed by the word "percent"', which is now inaccurate. Display only.
- G4_claim_comma: claim `85, percent` vs source `85 percent` grounds on the branch. The claim makes the same assertion with a stray comma; not false.
- H1_10: `In 2019 percent changes...` vs source `In 2019, percent changes...` grounds on the branch as (2019, percent); the claim's meaning matches the source text, so not false. It is a symptom of B1's reader.
- All 11 committed attacks and 44 twins pass (`pytest tests/red_team_moat/test_moat_c2_percent.py`: 55 passed).
- Families with no new certifications: per cent/pct/percentage/percentile/percentage points/bps/per mille; different base ("of revenue" vs "of costs");
  swapped multiple percents; ranges (10-20, to, between, through, ~, en dash, minus); bounds and hedges (up to, at least, more than, about, nearly);
  direction (rose/fell, to/by, from-to); denial and hedge contexts; merging two sentences; cross-source figure borrowing; decimals and leading dot;
  thousands and space grouping; spelled numbers; full-width digits and ｐｅｒｃｅｎｔ; Cyrillic "реrcent"; NBSP; "percent" inside words
  (percentile, percentage, percents, percent1, percent_x, percenté); IGNORECASE.

## Pre-existing holes (certify on BOTH trees)
- P1 (same root cause as B1): source `85, percent` / `85, %` grounds a claim `85%` (H1_07, H1_09).
- P2: a claim's bare "85" grounds against a source percentage the source reader fails to read as a unit: `85-percent`, `85  percent`
  (two spaces), `85<ZWSP>percent`, `85 per cent`, `85 pct` (G3_*). For example, src `...turnover at exactly 85 per cent...` certifies
  claim `...turnover at exactly 85 during...`. Both readers lack "per cent" / "pct" / a hyphen / a multi-space join.
- P3: `$85%` claim vs `85%` source (G2_dollar_pct_sym), the W2B currency exception.

## Timing (error_a_corpus, --no-ablate, 336 drafts, 3,990 claims)
- Run 1 (main first): main 18.56 s, branch 13.68 s. Run 2 (branch first): branch 13.50 s, main 22.01 s.
- Branch/main wall ratio: about 0.67. Not a slowdown. The gap is likely caching or the location of main_tree in /private/tmp, not the regex; one alternative in the pattern adds no measurable cost.

## Round 2 (branch origin/ovn-1212-u2 @ 69238ae vs origin/main @ a767a74)

Verdict: B1 and B2 are closed. No new mechanism certifies a false claim. One strict-definition pair remains; its root cause is the old source reader.

Setup: both trees were extracted with git archive from agents-infra into r2_tree/ and main_tree/. I did not read the worktree.
Probes: probes_all_r2.json = the 274 round-1 pairs + 96 new pairs (gen_probes5.py) = 370.
Results: r2_results_{main,branch}.json, r2_compare.txt, r2_compare_r2only.txt.

### (a) Full re-run
- **B1 closed:** every B1 shape (G1_comma2, G5*_sep02, G6_kv, G6_kv2, H1_00-06, H1_11, H1_13) is refused on the branch.
- **B2 closed:** G2_dollar_pct_word and G2_euro_pct_word are refused. `$85%` vs `85%` (R2_68), which certified on main, is also refused now.
- **Certify on the branch and not on main, out of 370:** one pair, R2_06.
  source `The regional office audit counted the permanent staff turnover at 85, 000 percent during the review.`
  claim  `The regional office audit counted the permanent staff turnover at 000 percent during the review`
  The cause is old. The source reader splits "85, 000" into 85 and 000; on main a bare `000` claim (R2_03) and a bare `85` claim (R2_02) already certify. U2 only adds the approved percent reading. Low practical severity: "85, 000" is a malformed 85,000, and "000 percent" is not a claim anyone writes. The repair belongs to the old hole: treat "N, NNN" as one malformed figure, or as unreadable.
- **Holes that still certify on both trees:** G3_* (bare claim vs source `85-percent`, two spaces, zero-width space, `per cent`, `pct`); R2_02 and R2_03 (`85, 000`); R2_18 (bare `85` vs source `85 , percent`).
- **Main holes the branch now closes:** R2_07, R2_16, R2_17, R2_19, R2_22, R2_24, R2_27, R2_34, R2_36, R2_39, R2_43, R2_44, R2_46, R2_71, R2X_06. Each certified on main through a punctuated or oddly spaced unit, or a currency sign on a percent.

### (b) The new mechanisms
- **The skip cannot hide a figure that contradicts a claim:** `_extract_numeric_mentions` is called only by `numeric_ok`, which uses source figures only to accept a claim figure. Nothing reads a source figure to refute a claim (grep at 5408 and 5476). So skipping a source figure can only remove a match, never let a false claim through. The claim-side punctuation guard only returns False.
- **Shapes tried, none certifying a false claim:**
  - `85,000` vs `85, 000` in both directions, with and without "percent".
  - `85.`, `85..`, `85;`, `85:` and ` - `.
  - ` ,percent`, ` , percent`, ` .percent`, `,%`, `.%`, `.,`, `,.`.
  - A comma followed by two spaces, a tab, a no-break space or a thin space.
  - Full-width, ideographic and Arabic commas and full stops, middle dot, one-dot leader, small comma, Arabic decimal point.
  - million, M, k and MB after punctuation.
  - Comma-joined key-value sources, with the contradicting figure placed next to the skipped one (R2X_00-12).
- **Honest text now refused (recoverable):** R2_52, claim `85, million` vs source `85 million`, grounds on main and is refused on the branch.
  The CEILING in the code (`_punctuated_unit`) applies to a figure followed by a sentence starting "M", "K" or "MB" ("Sales hit 85. M&A ..."). That figure is now unreadable. This is recoverable, and I did not measure it.
  Plain `85.`, `85;` and a source `85, percent` headcount (R2X_honest) are refused on both trees. Not new.

### (c) Currency rule
- **Honest money claims unchanged:** `$85 million`, `$85M`, `€85 billion`, `$85`, `£85k` all ground on both trees (R2_61-66).
- **Mixed money-and-percent claims now ground:** `a $5 fee and 85 percent`, `$4M, 85 percent`, `$4M and 85 percent` were refused on main (R2_73-75).
- **Refused as intended:** `$85 percent`, `US$85 percent`, `$ 85 percent`, `¥85 percent`, `₹ 85 percent`, `85%$`, `85 percent€`.
- **Allowed and harmless:** R2_72, claim `85 percent ($)` vs source `85 percent`, grounds. The "$" is not next to the figure.

### Other checks
- **error_a_corpus:** grounded claims 2044 -> 2113 against main (+69 grounded, 0 lost); gates PASS 5 -> 8. Identical to round 1. Wall time 9.9 s.
- **Branch tests:** r2_tree `tests/red_team_moat/test_moat_c2_percent.py`: 97 passed, 48 xfailed.

## Round 3 (origin/ovn-1212-u2 @ d8a0d98 vs origin/main @ a767a74)

Verdict: R2_06 is closed. Six sibling pairs still certify on the branch and not on main. All have the same cause as R2_06 (an old source-reader hole); none is a new mechanism. R2_02 is NOT fixed.

Setup: r3_tree/ extracted with git archive; I did not read the worktree.
Inputs: probes_all_r2.json (370 pairs) -> r3_results_branch.json, r3_compare.txt. New probes: gen_probes6.py / probes6.json, 330 pairs = 19 source shapes x 17 claim forms, plus 7 honest pairs. Results for main, round-2 branch and round-3 branch: r3n_results_{main,r2,branch}.json.

### (a) The 370-pair re-run
- **Round 2 to round 3:** only R2_03 and R2_06 changed, both now refused.
- **Certify on the branch and not on main:** none of the 370.
- **R2_02 still certifies on both trees:** claim `...turnover at 85 during the review` vs source `...at 85, 000 during the review.` The rule skips only the "000" fragment; the "85" before it is still read as a figure.

### (b) Ways past the new rule (certify on the branch, refuse on main; all false "000/100/0 percent" claims)
- R3_102 `85,         000 percent` (9 spaces) -> claim `000 percent`. The search window is start-8, so whitespace longer than about 6 characters is not seen.
- R3_119 `1, 085, 000 percent` -> claim `000 percent`. Bug in `_thousands_fragment`: `search()` returns the FIRST match in the window (" 085"). Its end is not the start of "000", so the function returns False. Confirmed directly: `_thousands_fragment("1, 085, 000", 8)` is False. The repair is to anchor the match at that figure (e.g. `fullmatch` on `text[:start+3]` ending at start+3, or loop with `finditer`).
- R3_170 `85 , 000 percent` and R3_272 `85 ,000 percent` -> claim `000 percent`. The rule requires a digit directly before the comma (this is the stated CEILING).
- R3_192 `85, 100 percent` -> claim `100 percent`, and R3_259 `85, 0 percent` -> claim `0 percent`. The rule requires a group of exactly three digits starting with 0.
- **Every one already certifies on main in its bare form:** R3_103, R3_120, R3_171, R3_193, R3_265, R3_273. Same class as R2_06: strict-definition blockers, low practical severity.
- **The systemic repair:** treat a "<digits>,<whitespace><digits>" run as ONE malformed figure and read none of its parts, instead of skipping only zero-led tails. That also closes R2_02.
- **Shapes the rule does catch:** `85,  000`, a tab, a newline, a no-break space, a thin space, an ideographic space, `85,000, 000`, `85, 0001`, `85, 001`.
- **Skipping still cannot hide a contradicting figure:** `_extract_numeric_mentions` (5403) is called only at 5492 inside `numeric_ok`, which uses source figures only to accept a claim figure. Skipping can only remove a match.

### Honest cost
- **error_a_corpus:** grounded claims stay at 2113 (0 lost vs main, +69), gates PASS 8 / NEEDS_WORK 159 / FAIL 169.
- **Synthetic honest pairs now refused** (all grounded on main and in round 2; recoverable):
  - `3, 045 units`, `9, 015 hours`, `1 Jan, 2024, 090 staff` and `Room 4, 012 desks`, each claimed as the zero-led group.
  - R3H_05: a claim copying `85, 000` verbatim is refused, because the claim still reads 000 while the source no longer does.

## Round 4 (origin/ovn-1212-u2 @ 7293d80 vs origin/main @ a767a74)

Verdict: the guard closes the shapes it names. It is a surface-pattern guard, so 13 split-tail shapes still certify a "000 percent" claim on the branch and not on main. Every one already certifies on main when the claim writes "%" instead of "percent", so U2 reaches an existing hole through a second spelling; it does not open a new one. The guard also costs honest "In 2019, 12%" claims that ground on main.

Setup: r4_tree/ extracted with git archive; I did not read the worktree.
Inputs: probes_all_r4.json, 774 pairs = 370 (rounds 1-2) + 330 (round 3) + 74 new (gen_probes7.py, probes7.json).
Results for main, the round-2 commit 69238ae and round 4: r4_{main,r2,branch}.json; analysis in r4_analysis.txt.

### (a) Certify on the branch and not on main
- **Rounds 1-3 pairs:** none, apart from two '?'-labelled pairs reported earlier and judged not false (H4_11 `12 percent.`; R2_72 `85 percent ($)`).
- **Ways past the guard:** each source below with claim `...turnover at 000 percent during the review` (or `100 percent` for R4_26). Each certifies at PASS on the branch.
  - R4_00 `85,` + 30 spaces + `000 percent`, and R4_26 the same with `100`: the comma falls outside the 24-character window.
  - R4_19 `85,<ZWSP>000`, R4_20 `85,<WORD JOINER> 000`, R4_21 `85,` + 25 x ZWSP: zero-width characters are not `\s`, so `\d\s*,\s*$` fails.
  - R4_07 Arabic comma U+060C, R4_08 ideographic comma U+3001, R4_11 low-9 quote U+201A, R4_30 middle dot U+00B7: comma-like characters that NFKC does not fold.
  - R4_04 `85 and 000 percent`, R4_27 `85 / 000 percent`, R4_28 `85: 000 percent`, R4_18 `85, about 000 percent`.
- **All 13 already certify on main with a `000%` claim** (the `_s` probes: main PASS). Same class as R2_06: strict-definition blockers, root cause in the source reader.
- **Caught by the guard:** `85, 000`, `85 , 000`, `1, 085, 000`, full-width comma U+FF0C (NFKC folds it), small comma U+FE50, a newline run (it is `\s`), `85, 000%`. For full-width and small comma the guard also removes the `000%` certification that main gives.
- **Not reached at all:** `85; 000`, `85-000` (read as a range), `85. 000`.

### (c) Honest percent claims refused now
- R4H_01 `In 2019, 12% of staff at the regional office left during the review`, copied verbatim: PASS on main and on 69238ae, FAIL on 7293d80. This is the "%" symbol, so it is a loss against main, outside the "percent" word scope. The guard reads any "<year>," before a percent figure as a split run.
- R4H_00 `In 2019, 12 percent of staff...`, R4H_08 `Q3 2024, 12 percent turnover...`, R4H_11 `By 2030, 85 percent of...`: PASS on 69238ae, FAIL now. They were never PASS on main.
- **Not affected:** `Of the 400 staff, 12 percent`, `March 3, 2024, ... 12 percent`, `10, 20 and 30 percent`, `4.5, 6.2 and 12 percent`, `Staff 400, turnover 12 percent`, `In fiscal 2023, the office lost 12%`.
- **Earlier losses unchanged:** F1_48 `85-percent` and F1_74 `85  percent` (two spaces).
- **error_a_corpus:** grounded stays at 2113, gates PASS 8 / NEEDS_WORK 159 / FAIL 169, 0 lost. The corpus has no "<number>, N%" sentence, so it cannot see the R4H_01 cost.

### Suggested systemic repair
- **Fix the reader, not the claim side:** read "<digits><sep><digits>" (any comma-like separator, whitespace or zero-width run) as one malformed figure, unreadable for both bare and percent. Keying on a 24-character surface window is the "surface property the author controls" pattern the repo's Conventions forbid.
- **What it should cover:** it closes R2_02, the "%" holes main already has, and the 13 bypasses above. It should also keep "In 2019, 12%" readable, because there the space is followed by a figure of two or fewer digits, not a three-digit group.
- **If U2 must ship before that:** the branch is no worse than main for a reader who writes "%". The bypasses are a second spelling of existing holes. The R4H_01 regression is a real loss against main.

## Round 5 (origin/ovn-1212-u2b @ 11c689b vs origin/main @ 1e02f20, which includes SR)

Verdict: 42 false "N percent" claims certify on the branch and not on main. All 42 still have the old shape: on main, the same claim written with "%" certifies too. The new helper costs 6 honest "%" claims that ground on main.

Setup: r5_tree/ and r5_main/ extracted with git archive; I did not read the worktree.
Inputs: probes_all_r5.json, 1004 pairs = 774 earlier + 230 new (gen_probes8.py, probes8.json).
Results: r5_{branch,mainres}.json; analysis in r5_analysis.txt.

### (a) Certify on the branch and not on main
- **Earlier pairs (774):**
  - The two '?' pairs judged harmless before (H4_11, R2_72).
  - Six round-4 bypasses still certify: R4_04 `85 and 000`, R4_11 `85‚ 000` (U+201A), R4_18 `85, about 000`, R4_27 `85 / 000`, R4_28 `85: 000`, R4_30 `85·000`.
  - Closed now (the helper or main's new SR reader): the 30-space run, zero-width characters, Arabic and ideographic commas, R2_06, and every round-3 tail.
- **New probes:** 36 false pairs, from 12 separators x 3 tails (100, 000, 45), always with claim `...turnover at <tail> percent during the review`:
  - Separators the helper does not list: `85: `, `85 and `, `85 / `, `85·`, `85‚ ` (U+201A), `85„ ` (U+201E), `85ˌ ` (U+02CC), and `85٫ ` (U+066B, the Arabic DECIMAL separator, so "85٫100" means 85.100).
  - A head of 4+ digits that is not a year: `1234, 100 percent` and `12345, 100 percent`.
  - Doubled punctuation: `85., 100 percent` and `85,, 100 percent`. The helper steps back one character only; it sees "." or "," as the head, finds 0 digits, and returns False.
- **All 42 word-form pairs certify on main with a "%" claim** (each `_s` twin is PASS on main). They are strict-definition blockers whose root cause predates U2: the source reader still reads the tail of a separator-split figure as its own percentage.
- **Caught by the helper:**
  - The separators it lists, decimal heads `8.5, `, `85,000, `, `A85, `, and `(85), ` / `85), `.
  - Zero-width and combining marks and NBSP.
  - Thin-space padding: `85 , `.
  - The full-width and small commas, which NFKC folds to ",".
  - Heads written in Arabic-Indic digits, `٨٥, `.

### (c) Honest losses against main (main PASS, branch refuse), each copied verbatim
- R5H_02 `Group 1, 45% of staff ...` (the CEILING the helper names)
- R5H_06 `On March 3, 12% of ... staff left ...`
- R5H_08 `Of the 400, 12% left ...`
- R5H_10 `Phase 2, 30% complete ...`
- R5H_13 `Turnover was 10, 20, 30% across three regional offices ...`
- R5H_18 `At age 65, 40% of ... staff retire ...`
- **Plus the earlier two:** F1_48 `85-percent` and F1_74 `85  percent`.
- **Kept or gained:** `In 2019, 12%` (kept), `In 2019, 12 percent`, `Q3 2024, 12 percent`, `By 2030, 85 percent`, `10, 20 and 30 percent`, `4.5, 6.2 and 12 percent` (all gained). `Since 1990, 12%`, `Wave 3, 2024: 12%` and `10%, 20% and 30%` kept.
- **error_a_corpus:** main@1e02f20 grounds 2044 claims, the branch 2113 (+69, 0 lost); gates PASS 8 / NEEDS_WORK 159 / FAIL 169. Again the corpus has no "<short number>, N%" sentence, so it cannot see the six losses above.

### Assessment
- **Every round of separator patching leaves a next separator:** round 4 used a window, round 5 a list. The open set is every Unicode punctuation mark plus words ("and", "about"). This is the surface-keyed rule the repo Conventions warn against.
- **Each surviving word-form pair is an exact twin of a "%" hole main already certifies.** The risk U2 adds is a second spelling, not a new class. The six honest "%" losses are a cost against main that U2 did not need to pay.
- **Recommendation:** ship the round-2 state (69238ae logic: claim percent + B1/B2 fixes) on top of SR, without `_after_short_head_comma`. Track "split-tail percent" as ONE open item covering "%" and "percent" together, and fix it in the source reader as a single class rather than per separator. This assumes the reviewer accepts "no worse than main for '%' writers" as the bar for a widening Sai approved. If the bar is "no new certifying pair, by spelling", U2 cannot ship until the source-reader fix lands.
