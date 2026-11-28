# OVN-1128-S1 findings

Worktree ~/vibe-coding/Agents/ai-ovn1128-s1, branch ovn-1128-s1, base ovn-1128-cm 8953e31.
Base tree for red runs: temporary worktree s1/basewt (detached at 8953e31).
Harness: s1/probe_harness.py (stores via each tree's scripts/capture_hook.py, absolute
ASSURE_EVIDENCE_STORE under s1/runN/). Calibrated first: run0 (base vs unmodified tree)
reproduced every gate in C2-adversary-round3-r{1,2,3}.txt `c2=` column exactly (0 diffs).

Spec/repo note: brief says read Agent-Assure/CLAUDE.md; the file is at repo root CLAUDE.md
(no Agent-Assure/CLAUDE.md exists). Read the root one. Not a material conflict.

Baseline suite on base (s1/pytest-base.txt): 1710 passed, 2 skipped, 90 xfailed.

## P1 currency-marked ranges — FIXED
Root cause: the R5 range readers (_RANGE_*_RE) allowed only "$" next to a range figure,
so "£40-£50", "€40–€50", "40€-50€", "£40 to £50", "between £40 and £50", "₹40-₹50",
"£1 200-£1 500" read as two bare figures and a claim of one endpoint matched by value.
Fix: _form_veto_marks reads range ends with the whole Unicode Sc class (computed from
unicodedata, fail-loud if empty) before/after each figure; compared by an ADDITIONAL veto in
numeric_ok (an extra `continue`), never by widening the R5 equality — widening it in place
is not monotone (a claim gaining a mark could newly equal a currency-less source range).
Bound phrases before any currency glyph ("up to £50") keep admitting their own range end.

## P2 lakh / crore — FIXED (spelled and digit forms)
Root cause (spelled): lakh/crore absent from the spelled-run lexicon, so "two lakh" split
and "two" equalled a whole run. Fix: _SPELLED_RUN_WORDS = _SPELLED_NUMBER_WORDS | {lakh,
lakhs, crore, crores}, used ONLY by _spelled_runs (relational _is_quantity_token untouched).
Root cause (digit, found while testing): a magnitude word written after a digit figure
("5 crore", "2 lakh", "2 thousand", "2 hundred", "4 dozen", "2-lakh") was never read; with
no counted noun after it, a claim "5" certified PASS:GROUNDED on base. Fix: trailing
magnitude word is a per-word private-use mark in the same additional veto (no value is
computed from it, so "2 lakh" never grounds "200,000").

## P3 -dated / -based dates — FIXED
Root cause: _DATE_RE refuses a date followed by "-" unless another date follows, so
"03/04/2023-dated" was no date and its components matched in any order.
Fix: _DATE_WORD_SUFFIX_RE (also accepts "-<letter>") drives one ADDITIONAL check in
numeric_ok: each such claim date must be written identically, as such a date, in a source.
_DATE_RE and its callers unchanged. h_date_dated (honest) stays PASS.

## Evidence
- Red on base: s1/red-base-p1p3.txt — 24 ATTACKS all FAILED on base (48 lines "refused as
  GROUNDED" = 24 x2), 10 PINNED_REFUSALS + 19 honest twins pass on base.
  PINNED_REFUSALS are shapes base already refused; labelled as guards, not red coverage.
- Mine: tests/test_moat_r5b_figure_evasions.py 53 passed.
- Corpora (s1/corpora-p1p3.txt): all five results.json BYTE-IDENTICAL to results generated
  by the base code in basewt. Note: the COMMITTED tests/error_b_corpus_v3/results.json is
  stale vs base code (base code itself regenerates it with 555-line diff, r45_f3/f7/f8 and
  r46_n7..n10 rows); left as committed, not part of this change.
- Probes (s1/probes-p1p3.txt): 100 probes; fab fixed 12; more permissive than base 0;
  honest PASS lost 0.

Commit P1-P3: ecabb49 (suite 1763 passed / 2 skipped / 90 xfailed).

## P4 remaining round-3 shapes — 14 of 15 FIXED (commit e54cbd3)
- N8 fragments (n8_colon, n8_apostrophe, n8_dblspace, n8_eu_decimal, n8_dash_word, n8_zwsp,
  n8_slash_word). Root cause: R5's grouped reader rejects "1 200" after ":", "-", "/",
  and with "'" / double space / ZWSP / ",5", leaving fragments 1 and 200. Fix: group TAIL
  mark (3-digit group after a 1-3 digit group + grouping separator) and HEAD mark, equality
  on both sides. CEILING named in code (side-by-side counts "12 100-page").
- n9_word_dash, n9_or, n9_40s_to_50s: alternatives and repeated-noun ranges read as
  LOW/HIGH range ends (repeated noun must be the SAME word after both figures).
- n9_from_to: "from X to Y" span ends carry change marks; matched only by a claim figure
  written after "to" (end) / "from" (start). hc_from_to "rose to 50" stays PASS. "by" not
  marked (r46_n11 delta). CEILING named: licence is author-written "to".
- d_dash_year: suffixed-date reader now accepts any "-" suffix.
- n7_a_half_thousand, n7_score: "half"/"quarter"/"score" continue (never start) a spelled run;
  "a"/"an" joins only before them.
- NOT FIXED: m_grp_bound ("1 000-1 200" -> "up to 1 200"). This is R5's deliberate bound
  licence (pinned honest twin shape "up to 50" vs "40-50"); changing it is a design call
  for Sai, not a hole closed by a refusal.

## Cost, stated: one probe labelled honest is now refused
hc_through_year: src "enrolled 200 pilots from 2019 through 2023", claim "enrolled 200
pilots in 2023" -> base PASS, mine FAIL:UNVERIFIED_NUMBER. Same structure as the fab
n9_from_to (span end claimed without "to"); no principled surface separates them. Arguably
the claim does misstate the span (200 across 2019-2023 is not 200 in 2023). Not in any
honest corpus (error_a_corpus / usage_genres unchanged). Error-A, recoverable; flagged.

## Final evidence
- Red P4: s1/red-base-p4.txt — 17 P4 attacks all GROUNDED on base (34 "refused as
  GROUNDED" lines = 17 x2); 13 twins + 1 pin pass on base.
- Suite: s1/pytest-p4.txt — 1794 passed, 2 skipped, 90 xfailed (base 1710/2/90; +84 new
  tests, no xfail moved, no assertion weakened).
- Corpora: s1/corpora-p4.txt — all five byte-identical to base-generated results.
- Probes: s1/probes-p4.txt — 100 probes; 26 of 27 base-PASS fabrications fixed
  (m_grp_bound remains); more permissive than base: 0; honest PASS lost: 1 (above).

## Fix round (adversary s1adv/findings.md, HEAD f93e00d)
1. BLOCKER KeyError (Turkish ı/İ in "trıllion"/"trİllion"): _MAGNITUDE_AFTER_RE now
   IGNORECASE|ASCII, lookup by .lower() of the ASCII match. Audit: it was the only dict lookup fed
   by a regex group in the diff; every other new regex yields only a boolean mark (a Unicode-case
   match there can only add a refusal). Source-side "7 trıllion yen" -> "7 yen" still PASS, exactly
   as on main (open on main too).
2. HONEST COST: chose VIA NEGATIVA. Removed the "half/quarter/score" continuation reader (P4 N7).
   Re-opened as on main: n7_a_half_thousand, n7_score (CEILING comment at _SPELLED_RUN_WORDS).
   The 13 adversary sentences are tests that must PASS; lakh/crore runs kept ("sold two and a
   half lakh units" grounds).
3. SLOWDOWN: _form_veto_marks collapses whitespace runs to one space before the range readers;
   timing guard test (100 figures x 60 spaces / x 40 newlines, < 1.5 s).
Evidence: red on pre-fix f93e00d s1/red-prefix-fixround.txt (16 red: 13 verbatim, 2 trillion
crashes, 1 timing; 5 look-alike guards green on both). Suite s1/pytest-fixround.txt 1819 passed /
2 skipped / 90 xfailed. Corpora s1/corpora-fixround.txt: all five byte-identical to df36d70 (the main
merged into this branch) AND to fresh origin/main 06471b2. Probes s1/probes-fixround.txt
(adv_harness, base df36d70): 703 probes (all 9 C2-probes-adv*.json + p_main/p2/p_crash),
looser 0, crash 0, honest cost 1 (hc_through_year, as before), fab fixed 132.
Note: the worktree carried a pre-existing uncommitted change to error_b_corpus_v3/results.json
(not mine); saved to s1/v3-preexisting-worktree.json, restored, not committed.
