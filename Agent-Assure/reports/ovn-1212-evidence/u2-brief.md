# OVN-1212 U2 — C2 spelled percentages: claim-side "N percent" (Sai AGREED, D-159)

Read first: Agent-Assure/reports/ERROR-A-RULING-PACK-2026-11-15.md section "C2 spelled percentages" (lines 53-62).
The figure matcher is asymmetric: claim-side `_NUMERIC_RE` in scripts/ground_check.py has no `percent` suffix,
source-side `_SOURCE_NUMERIC_RE` has one. So claim "85 percent" parses (85, absolute) and fails against a verbatim
source "85 percent" — and could match a bare "85 employees". The pack's patch: add `percent` to the claim-side
suffix list. main has moved since (PRs #53, #54 R5 figure parsing, #58 R5b): FIND where claim-side figures are
parsed today; the regex may have changed. Make the claim side read "N percent" as a percentage exactly as the source
side does — nothing more. This is a deliberate PASS-widening approved by Sai; it must not widen anything else.

Required evidence (findings file FIRST, then fill):
1. Before the patch: measure on main: error_a_corpus grounded count and PASS drafts; usage_genres; and run the
   11 attack shapes in the pack (percent vs a count of the same value, vs "$12", vs "85 percentile", vs
   "percentage points", decimal shift, wrong value, rise vs fall, another subject, denied source; plus "85 percent"
   claim vs "85%" source — that stays refused). Write them as tests in a NEW file
   tests/red_team_moat/test_moat_c2_percent.py: each attack asserts the claim does NOT ground; plus at least 6 honest
   twins (verbatim "N percent" claims, including decimals "12.5 percent" and "per cent" if the source side reads it)
   that must ground. Show the honest twins RED on main before the patch.
2. After the patch: all attack tests green, honest twins green; full suite; corpora as below.
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. It is pure Python and deterministic; never add a model call, network call, or new dependency.
- The ONLY pass-widening allowed is claim-side "N percent" parsed as a percentage. Everything else must be unchanged or refuse more.
- Never key a rule on a surface property the draft author controls (length, capitalisation). Prefer structural/grammatical signals.
- Every new None / empty / default branch must point away from PASS.
- No flag parameters that switch logic; pure functions; strict typing. A deliberate simplification gets a `CEILING:` comment naming the condition under which it breaks and the upgrade path.
- Do NOT touch: calibration/labels-v2.csv, install.sh, hooks/, SOUL.md, CLAUDE.md, any corpus label or manifest.
- Do NOT commit (your sandbox cannot). Leave changes in the working tree.
- If the spec below conflicts with the repo, STOP and write where in the findings file.

## Proof required (write into FINDINGS file as you go; create it FIRST, then fill)
1. Proven red: honest twins fail on main before the patch (paste output).
2. After editing: run the new test file green.
3. Full suite: `uv run pytest -q > /tmp/suite.txt 2>&1; echo $?` and paste the tail. Must be 0 failures.
4. Corpora: for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres: `ASSURE_EVIDENCE_STORE=<absolute scratch path> uv run python tests/$c/run.py --base $PWD` — report certified/PASS counts vs the numbers in tests/<c>/BASELINE.md or results.json at HEAD; then restore every results.json/BASELINE.md with `git show HEAD:<path> > <path>`. Report honest claims newly refused (error_a_corpus grounded count must not fall; if it falls, list every lost claim verbatim).
5. Add at least 4 honest twin tests per shape (verbatim honest sentences of the same surface shape that must STILL ground/pass) so the fix is shown not to over-refuse.
6. Final message: ≤15 lines: files changed, red→green evidence path, suite tail, corpus deltas, honest twins added, any CEILING left.
FINDINGS file: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/FINDINGS.md
