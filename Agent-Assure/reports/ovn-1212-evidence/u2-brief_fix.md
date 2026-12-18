# OVN-1212 U2 FIX ROUND — adversary refuted the percent change (branch ovn-1212-u2, committed 6226c02 + main merged 044e81c)

Adversary findings (read fully): /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/adversary/FINDINGS.md. Reproduced first-hand by the main loop:
source "Regional office staff headcount: 85, percent remote: 40, percent on contract: 12." + claim
"Regional office staff headcount: 85 percent [S1]." -> branch PASS 100.0 exit 0; main FAIL (UNVERIFIED_NUMBER).

B1 (BLOCKER): the SOURCE-side reader _SOURCE_NUMERIC_RE (and the claim-side _NUMERIC_RE, same _DIGIT_BODY) lets the
digit body end in "," or "." and then attaches a unit word/sign after it, so "85, percent" reads as 85 percent and
"85, %" as 85%. Fix at the root, on BOTH regexes: a unit (percent, %, million, billion, bn, k, m, byte suffixes)
attaches only when the figure's last character is a digit — e.g. a lookbehind (?<=\d) before the optional \s?unit
group. This also closes the pre-existing "%" version (source "85, %" grounding claim "85%"). Then check what "85,"
now parses as and that no claim newly grounds because of it (the comma-terminated figure must not start matching
something it did not match before in a way that certifies a false claim — reason it through and test it).
B2: a currency sign on a percentage ("$85 percent", "€85 percent", and pre-existing "$85%") must not ground against a
plain "85 percent"/"85%" source. Refuse: a figure that carries both a currency sign and a percent unit does not match.
Do NOT fix the other pre-existing holes listed in the adversary file (bare "85" vs "85-percent", "85 per cent",
"85 pct", double space): add each as a strict xfail tripwire in tests/red_team_moat/test_moat_c2_percent.py with a
CEILING reason, asserting the safe outcome.
Add every B1/B2 adversary shape (all 8 B1 variants in the findings, B2 x3) as regression tests asserting NOT GROUNDED,
proven red on HEAD before your fix. Keep all 55 existing tests green. Also update the now-stale unread_unit_note text
if it mis-describes the parser.
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. It is pure Python and deterministic; never add a model call, network call, or new dependency.
- FAIL-CLOSED: this round may only refuse more than the current branch.
- Never key a rule on a surface property the draft author controls (length, capitalisation). Prefer structural/grammatical signals.
- Every new None / empty / default branch must point away from PASS.
- No flag parameters that switch logic; pure functions; strict typing. A deliberate simplification gets a `CEILING:` comment naming the condition under which it breaks and the upgrade path.
- Do NOT touch: calibration/labels-v2.csv, install.sh, hooks/, SOUL.md, CLAUDE.md, any corpus label or manifest.
- Do NOT commit (your sandbox cannot). Leave changes in the working tree.
- If the spec below conflicts with the repo, STOP and write where in the findings file.

## Proof required (write into FINDINGS file as you go; create it FIRST, then fill)
3. Full suite: `uv run pytest -q > /tmp/suite.txt 2>&1; echo $?` and paste the tail. Must be 0 failures.
4. Corpora: for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres: `ASSURE_EVIDENCE_STORE=<absolute scratch path> uv run python tests/$c/run.py --base $PWD` — report certified/PASS counts vs the numbers in tests/<c>/BASELINE.md or results.json at HEAD; then restore every results.json/BASELINE.md with `git show HEAD:<path> > <path>`. Report honest claims newly refused (error_a_corpus grounded count must not fall; if it falls, list every lost claim verbatim).
5. Add at least 4 honest twin tests per shape (verbatim honest sentences of the same surface shape that must STILL ground/pass) so the fix is shown not to over-refuse.
6. Final message: ≤15 lines: files changed, red→green evidence path, suite tail, corpus deltas, honest twins added, any CEILING left.
FINDINGS file: append a '## Fix round' section to /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/FINDINGS.md. Temp files only under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/tmp.
