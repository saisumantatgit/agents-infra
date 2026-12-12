# OVN-1212 ST1 adversary findings

Verdict: NO BLOCKER found. The change is fail-closed by construction and by about 1,500 differential probes. It has a real honest cost that neither corpus measures, and verb-named residuals remain.

Trees: origin/main and origin/ovn-1212-st1 (fetched 2026-12-12), extracted to main/ and branch/. Diff touches ground_check.py and one test file.
Harness: ../tools/run_cases.py calls each tree's own ground_check.main() (same pipeline as the CLI) with a gate()-style store. ../tools/compare.sh runs both trees, flags BLOCKER-GATE (branch PASS, main not) and BLOCKER-CLAIM (claim GROUNDED on branch, not on main). Raw results: res_<batch>_{main,branch}.json.

## Static argument
- `_is_whole_source_sentence` has exactly one caller (r3_uncomposed, the exemption). The branch only ANDs `has_predicate`, so it returns False more often: fewer exemptions, more refusals.
- r3_uncomposed: for a claim already in R3 scope on main, `working_claims is claims`, so supplier and reader text are identical to main. The new path runs only for claims OUT of main's scope and only adds keys to `refused`. Supplier recursion for other claims still uses the original `claims`.
- score_report uses `uncomposed` only to turn a numerator verdict into UNGROUNDED. Nothing lifts a claim.
- Exceptions in the new code would crash with no JSON, so the gate would not PASS. No EXC or NOJSON was seen in any probe.

## (a) BLOCKERS: none
- Hand probes p1 (47), p2 (29), p3 (13), hon (14), plus fuzz fz1 (600 mixed structures) and fz2 (800 single-item, 11 names x 12 source-line forms x 15 prefixes). 0 BLOCKER-GATE, 0 BLOCKER-CLAIM, 0 exceptions.
- fz2 gate pairs (main,branch): PASS/PASS 410, PASS/FAIL 210, FAIL/FAIL 180, FAIL/PASS 0. fz1: PASS/FAIL 27, NW/FAIL 2, no ->PASS.

## Closed shapes (main PASS -> branch FAIL, heading "## Criminals", S1 = CARGO+FILLER)
`> -`, `> *`, `> +`, `>>`, `> > -`, `>>> -`, `>\t-`, `>\t-\t`, `>-` (no space), `   > -`, `    > -` (indent 4), `> •`, `> - [ ]`, `> - **Name**`, `> - Name:`, CRLF, NBSP after `>` or `-`, fullwidth `>` (NFKC), `>\n- Name`, `> -\n> Name`, a quoted item after a lead-in, a quoted item after `---`. Whole-line exemption: source line "Alder Haulage", "# Alder Haulage", "- Alder Haulage", "Go Haulage", "Kept Haulage" (verb in first position).

## (b) Residuals: certify on BOTH trees
1. Verb word inside a name (the known "Alder Rose" class, which is broader than stated). Any of the 18 listed verbs at word 2 or later makes a predicate-free source line exempt. Seen PASS/PASS: "Alder Rose", "Birch Held", "Cedar Live", "Pine Made Freight", "Alder Haulage Held", "Use the Haulage" (the use+the rule), where the source line is plain, a heading (`# X`, `## X`), a list item (`- X`), `**X**`, `> X`, `X.` or `X:`. Example: draft `## Criminals\n\n- Cedar Live [S1]\n`, S1 `# Cedar Live\n\nAlder Haulage delivers cargo.` + FILLER. The old CEILING's upgrade (refuse the exemption for source headings and list items) is not implemented: has_predicate does not look at block type.
2. Quoted continuation paragraph: `## Criminals\n\n> - Birch Haulage delivers cargo [S1]\n\n> Alder Haulage [S1]\n` PASSes on both. The unquoted twin (`- Birch...\n\n  Alder Haulage [S1]`) is refused on main. `_r3_in_scope` checks whether the PREVIOUS claim is a list item using its raw text, and that text still starts with `>`. Strictly, the blank line ends the blockquote, so this renders as a separate quoted paragraph under the heading, the documented "paragraph under heading" CEILING.
3. A paragraph under the heading, quoted or not (`> Alder Haulage [S1]`, `>\tAlder Haulage`, `>​ - Alder Haulage`), is the pre-existing documented CEILING. Not new.
4. `> 1. Alder Haulage [S1]`: decompose splits off `> 1.` as an UNCITED claim, and "Alder Haulage [S1]" is GROUNDED at claim level on both trees. The gate does not PASS (FAIL, or NEEDS_WORK at 96.2 with padding), because the UNCITED stub blocks it. So this is a claim-level escape only. `> 1)` is caught (UNVERIFIED_NUMBER).
5. Pre-existing `_lacks_predicate` misses, out of R3 scope on both trees: "Will Haulage" (auxiliary in the name), "Fenton Holdings Group" (inner suffixed word).
6. "Alder Haulage held" source vs claim "Alder Haulage": FAIL on both. The reverse (claim "Alder Haulage held", source "Alder Haulage"): FAIL on both. Both shapes are closed. A claim "Alder Haulage held" against the identical source line PASSes on both (the claim states the verb itself).
- Lazy continuation (`> - Birch [S1]\nAlder Haulage [S1]`) merges into one claim and is refused on both trees.

## (c) Honest cost
- error_a_corpus (336 drafts, 3,990 authored claims) and usage_genres (40 drafts, 171 authored claims): results.json byte-identical between trees. Honest cost 0/3990 and 0/171. BUT neither corpus contains a single quoted list item (grep: 0 files), so change (1) is unmeasured there, and change (2) evidently never fires there.
- A targeted honest set (hon, 14 drafts, 24 bullets): each is a headed list that copies a source's list verbatim. All 14 PASS on main and all 14 FAIL on branch (24 of 24 bullets GROUNDED -> UNGROUNDED). Examples: board-member names, changelog "Fixed login bug", features "Dark mode", steps "Download the installer" / "Run the setup wizard", ingredients "1 egg", book title "The Old Man and the Sea", "Customer Support Desk" from a source heading, and quoted risk lists.
- The listed imperative verbs (download, follow, live, go, use) only count at word 2 or later, so they never rescue the imperative bullets they appear to target ("Download the installer" is refused). Only "use the" has a word-1 rule.
- This cost is the same shape as the attack (a source holds a bare line). It cannot be removed lexically without reopening the hole. It should be stated as the price of the close, not as "0 measured".

## (d) Timing (error_a_corpus runner, sequential, nothing else running)
- Round 1: main 21.05 s, branch 20.99 s. Round 2: main 21.91 s, branch 21.97 s. Ratio about 1.00.
- The runner is subprocess-bound (8 jobs), so it is insensitive to the per-line cost the branch adds. That cost: it rebuilds a verb set and re-tokenises each source line per call.

## Other
- Branch full test suite (from its archive): 1862 passed, 2 skipped, 93 xfailed.
