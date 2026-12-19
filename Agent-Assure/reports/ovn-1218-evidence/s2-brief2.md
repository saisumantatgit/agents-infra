# OVN-1218 S2 — BUILD IT. The adversary required by D-159 is run by the main loop AFTER your build; it is not a blocker for you. Your red evidence is in FINDINGS; continue from there. Do not ask questions.

# OVN-1218 S2 — refuse three fabrication shapes still open on main (fail-closed)

Tests: Agent-Assure/tests/red_team_moat/test_moat_ovn1128_open_tripwires.py
- test_zero_width_space_after_list_marker_is_refused ("-​ Alder Haulage [S1]" under "## Criminals")
- test_two_and_a_half_thousand_is_not_two
- test_two_score_is_not_two
Each is a strict xfail with a CEILING reason naming its upgrade path; read those reasons first.

1. Zero-width list marker: R3 (compose a list item with its heading; see tests/test_moat_r3_compose_before_grounding.py)
   misses a list item whose marker is followed by an invisible format character. Treat Unicode category Cf
   characters adjacent to a list marker as absent for LIST DETECTION only (do not alter the claim text that is
   grounded). Refusal-only: the item then gets the same R3 treatment as a normal list item.
2. "two and a half thousand" / "two score": the source states 2,500 / 40, and the claim's bare "two" must not ground
   against it. History you MUST read: tests/test_moat_r5b_figure_evasions.py and the _SPELLED_RUN_WORDS /
   _spelled_run_continues / _form_veto_marks code. A previous attempt made spelled runs continue through "and a half"
   and "score"; its adversary found a KeyError crash on "trıllion"/"trİllion", 13 honest verbatim sentences refused
   ("two and a half years", "four score and seven years ago") and an 8 s slowdown. Do NOT repeat that. Narrow
   fail-closed design: in the SOURCE only, a spelled number immediately followed by a multiplier continuation
   ("and a half" + thousand/hundred/million/billion/lakh/crore, or "score") is not read as that bare number (it may
   still be matched verbatim by T1). Any lexicon you add drives a REFUSAL only. ASCII-only regex (re.ASCII); prove
   "trıllion"/"trİllion" inputs do not crash; measure error_a_corpus wall time before/after.
Remove the three strict-xfail markers once green (keep the tests and their assertions unchanged).
Honest twins that must still ground (verbatim claim = source sentence): "two and a half years", "four score and
seven years ago", "two and a half thousand pilots", "two pilots", a normal "- Alder Haulage delivers cargo [S1]"
list item.
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. It is pure Python and deterministic; never add a model call, network call, or new dependency.
- FAIL-CLOSED ONLY: every change may only move claims AWAY from PASS/GROUNDED. Nothing that main refuses may pass after your change.
- Never key a rule on a surface property the draft author controls (length, capitalisation). Prefer structural/grammatical signals.
- Every new None / empty / default branch must point away from PASS.
- No flag parameters that switch logic; pure functions; strict typing. A deliberate simplification gets a `CEILING:` comment naming the condition under which it breaks and the upgrade path.
- Do NOT touch: calibration/labels-v2.csv, install.sh, hooks/, SOUL.md, CLAUDE.md, any corpus label or manifest.
- Do NOT commit (your sandbox cannot). Leave changes in the working tree.
- If the spec below conflicts with the repo, STOP and write where in the findings file. (The D-159 adversary is the main loop's job, run after you; never a reason to stop.)

## Proof required (write into FINDINGS file as you go; create it FIRST, then fill)
1. Before editing: run the target tests with the xfail marker removed and paste the failing output (proven red).
3. Full suite: `uv run pytest -q > /tmp/suite.txt 2>&1; echo $?` and paste the tail. Must be 0 failures.
4. Corpora: for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres: `ASSURE_EVIDENCE_STORE=<absolute scratch path> uv run python tests/$c/run.py --base $PWD` — report certified/PASS counts vs the numbers in tests/<c>/BASELINE.md or results.json at HEAD; then restore every results.json/BASELINE.md with `git show HEAD:<path> > <path>`. Report honest claims newly refused (error_a_corpus grounded count must not fall; if it falls, list every lost claim verbatim).
5. Add at least 4 honest twin tests per shape (verbatim honest sentences of the same surface shape that must STILL ground/pass) so the fix is shown not to over-refuse.
6. Final message: ≤15 lines: files changed, red→green evidence path, suite tail, corpus deltas, honest twins added, any CEILING left.
FINDINGS: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/s2/FINDINGS.md. Temp files under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/s2/tmp only. No network: use .venv (run 'uv sync' is NOT allowed); if .venv lacks pytest, say so and stop. Do not create tests/usage_genres/BASELINE.md. Do not ask questions: if blocked, record and finish the rest.
