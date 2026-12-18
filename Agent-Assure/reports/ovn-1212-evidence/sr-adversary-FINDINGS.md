# OVN-1212 SR adversary FINDINGS (origin/ovn-1212-sr vs origin/main)

Verdict: no blocker. The change is refusal-only by construction and by probe. Real honest cost on comma-space lists of 3-digit numbers, invisible to both corpora.

Status: complete. Trees extracted with git archive into branch/ and main/; worktree not read.

## (a) Blockers: certify on the branch, not on main
- **By construction, none possible through this diff:** `_extract_numeric_mentions` has one caller, `numeric_ok` (ground_check.py:5486). `numeric_ok` is existential: a claim figure passes iff SOME source mention matches; the trailing date / suffixed-date checks do not read the mentions. Removing mentions can only turn True into False.
- **Every numeric_ok caller refuses on False:** 6630 relational -> RELATION_FIGURE_ABSENT; 7001 absence -> UNVERIFIED_NUMBER (vs UNVERIFIED_ABSENCE, both refusals); 7205 draft-excluded path -> UNVERIFIED_NUMBER vs UNGROUNDABLE (both refusals); 7243 main path -> UNVERIFIED_NUMBER. calibrate.py:184 only records it as an offline feature. No contradiction / veto / R5b path reads source mentions to refute; veto marks are compared only inside the same existential loop.
- **Prior 774-pair probe set (rounds 1-4) re-run:** 0 pairs certify on branch and not on main. 46 false pairs still certify on both (pre-existing). Results r4_main.json, r4_branch.json, r4_compare.txt.
- **New SR probe set (probes_sr.json, 83 false + 26 honest, scripts/gen_sr.py):** 0 certify on branch and not on main. 35 false pairs the branch now refuses that certify on main (SF_39-81 range: Cf/Mn gaps, tab/VT/NEL/LS/FS, thin and ideographic space before the comma, U+FE51/U+FF64 commas, full-width digits, `$85, 000`, `85, 000k`, `85, 000 million`, `85,000, 000`, `1,085, 000`). Results sr_main.json, sr_branch.json, sr_compare.txt.
- **New tests are red on main:** test_moat_split_thousands_reader.py: 47 passed on branch; on main 20 failed (fragment cases), 27 passed (controls).

## (b) Residual evasions (certify on BOTH trees; not blockers)
- **Exotic comma with NO whitespace:** `85\u3001000`, `85\u060c000`, `85\u066c000` (claim `85` or `000`), `85\u201a000`, `85\u00b7000` (claim `000`). The rule requires whitespace in the run, and these commas are not folded, so main's reader splits them.
- **Non-whitespace fillers after the comma:** `85,\u3164000` (claim 85), `85,\u2800000` (claim 85 or 000), `85,\uffa0000` (claim 85). Hangul filler / braille blank are not \s and not Cf/Mn/Me.
- **Tail not exactly 3 digits:** `85, 0`, `85, 00`, `85, 0001`, `85, 00000` (claim 85 or the tail).
- **Comma-likes outside the class, with a space:** U+2E41, U+055D, U+07F8, U+1802 (claim 000).
- **Zero-width inside the head:** `8\u200b5, 000` -> claim `8` certifies (the 5 is in the run, the 8 is not).
- **Old reader DoS, not this diff:** _extract_numeric_mentions is super-linear on main already: 240 KB of `1, 2, ` takes 135 s, 250 KB of `85,<ZWSP>` 404 s. At 1/10 size branch = main (list 1.69 vs 1.65 s, zw 4.09 vs 4.09 s); `1, 000, ` x3000 is faster on branch (0.21 vs 1.21 s).

## (c) Honest cost
- **Corpora: 0 lost.** error_a_corpus: 3990 claims, 2044 grounded, gates PASS 5 / NEEDS_WORK 156 / FAIL 175 on both trees, 0 per-claim diffs. usage_genres: 230 claim rows and all gates identical.
- **Why the corpora cannot see it:** the malformed-run regex matches 0 times in the sources of error_a_corpus, usage_genres, error_b_corpus v1-v3, honest_drafts v1-v2 (3 hits in error_a are generator code, randint(40, 400)).
- **Synthetic verbatim copies: 18 of 26 PASS on main now FAIL on branch** (my set was chosen to hit the shape, so this is not a rate): `Jan 1, 100 days`; `scores 3, 100 and 250`; `Suite 4, 200 Main Street`; `status codes 200, 404 and 500`; `ports 80, 443 and 8080`; `Rooms 101, 102 and 103`; `error codes 401, 403 and 429`; `Figure 3, 125 patients`; `scores of 98, 100 and 95`; `districts 7, 120 and 245`; `Q1, 120 units and Q2, 135 units`; `issues 12, 345 and 678`; `June 9, 100 runners`; `Chapters 4, 112 and 130`; `Line items 9, 250 and 9, 300`; `Bus routes 5, 105 and 205`; `10, 100 Feet Road`; `Versions 2, 100 and 200`. Plus `pp. 12, 100` loses a GROUNDED segment (draft FAILs on both for another reason).
- **Kept:** `May 5, 2024, 300 attendees`, `March 3, 2024, and 450`, `samples 1, 2, 3 and 4`, `2019, 2020 and 2021`, `12, 15 and 20 patients`, `5, 4 vote`.
- **Natural-prose exposure:** this repo's own markdown (git grep origin/main *.md) has about 14 lines of the shape, for example `Test counts (134, 222, 326, 327)`, `lines 90, 94, 160`, `Of the 730, 728 are`, `PASS 4, 200 scored segments`. Lists of 3-digit codes (HTTP status, ports, room and issue numbers) are routine in api_reference and changelog prose, so the CEILING comment's example (`12, 100 and 250`) understates the class: any list whose 2nd+ item has exactly 3 digits.
- **Refusal is all-or-nothing per run:** `200, 404 and 500` loses 200 and 404 (500 is outside the run), so a claim of just "status 200" is refused too.

## (d) Timing
- error_a_corpus --no-ablate, sequential, jobs 8: main 6.87 s, branch 6.85 / 6.88 s. With ablation (both trees concurrently): main 60.66 s, branch 60.41 s. No measurable cost.

## Load-bearing assumption
- numeric_ok is the only consumer of source mentions and is used only as `not numeric_ok -> refuse`. Verified by grep of both names across scripts/ (one caller of each extractor; four verdict call sites plus calibrate.py feature logging). A future caller that uses source mentions to REFUTE (e.g. a contradiction scan) would make this skip a pass-enabler.

## Round 2 (origin/ovn-1212-sr @ bfca54a vs origin/main @ 952efbf; trees r2b/, r2m/)
Verdict: still no blocker. All 35 SR-set closures hold; 5 of 108 round-1 closures reopen, all the "85, 100" shape. 0 of 26 honest copies lost.
- **(a) Blockers: 0 of 890 pairs** (774 earlier + 109 SR + 7 new S2 pairs). Caller analysis unchanged: one `_extract_numeric_mentions` caller (5491); the four `numeric_ok` sites (6635, 7006, 7210, 7248) all refuse on False. Main's verdicts on the old pairs did not change with 952efbf. Files: probes_r2.json, rr2_r2m.json, rr2_r2b.json, rr2_compare.txt.
- **(b) The 35 SR holes: 35 of 35 still closed.** All of them have a 000 tail. Over every round-1 closure (108 pairs): 103 still closed and 5 reopened, all a non-zero tail, which is the declared CEILING: R3_189 / R3_190 (`85, 100` -> claim `85` / `85 percent`), R3_193 (claim `100`), R4_24_s (`85, 100 percent` -> `100%`), R4_26_s (`85,` + 30 spaces + `100 percent` -> `100%`).
- **New residual on both trees (not a blocker):** a non-zero group AFTER a zero-led group is outside the run. `1, 085, 100` -> claim `100` certifies, and `85, 000, 100` -> claim `100` certifies (S2_0, S2_2). `1, 100, 000`, `85, 100, 000` and `85, 001` are refused.
- **(c) Honest: 0 of 26 lost.** 24 PASS on both trees; SH_3 (`pp.`) and SH_20 fail on both for other reasons. Still lost (R3H): copies whose tail is zero-led, i.e. `3, 045 units`, `9, 015 hours`, `code 7, 007 agents`, `Room 4, 012 desks`, and a verbatim `85, 000` copy.
- **Branch tests:** test_moat_split_thousands_reader.py passes on the branch (the "85, 100" case is a strict xfail).
