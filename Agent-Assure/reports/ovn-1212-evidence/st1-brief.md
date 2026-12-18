# OVN-1212 STRETCH — R3: refuse two fabrication shapes still open on main

Tests: Agent-Assure/tests/red_team_moat/test_moat_ovn1128_open_tripwires.py
- test_blockquoted_list_item_under_heading_is_refused  (two params: "> - Alder Haulage [S1]", "> - Alder | Haulage [S1]")
- test_source_with_its_own_bare_name_line_does_not_ground_a_bare_name

Background: R3 (merged PR #53, see tests/test_moat_r3_compose_before_grounding.py) composes a list item with its heading/lead-in before grounding, so a bare name under "## Criminals" is checked as "Criminals: Alder Haulage", not as a mention. The blockquote tripwire is a list R3 does not recognise as a list (a blockquoted list), so they ground by mention. Follow each tripwire's CEILING text. For blockquotes, the composition must see through the quote prefix. The fourth test: _is_whole_source_sentence accepts a whole source LINE as a sentence; a bare name on its own line in the source then grounds a bare-name bullet under any heading. Upgrade named in its CEILING: require a predicate in the source line, not only a line boundary — be careful this does not refuse honest verbatim claims that are whole source sentences with a verb.

FINDINGS file: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/st1/FINDINGS.md
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. It is pure Python and deterministic; never add a model call, network call, or new dependency.
- FAIL-CLOSED ONLY: every change may only move claims AWAY from PASS/GROUNDED. Nothing that main refuses may pass after your change.
- Never key a rule on a surface property the draft author controls (length, capitalisation). Prefer structural/grammatical signals.
- Every new None / empty / default branch must point away from PASS.
- No flag parameters that switch logic; pure functions; strict typing. A deliberate simplification gets a `CEILING:` comment naming the condition under which it breaks and the upgrade path.
- Do NOT touch: calibration/labels-v2.csv, install.sh, hooks/, SOUL.md, CLAUDE.md, any corpus label or manifest.
- Do NOT commit (your sandbox cannot). Leave changes in the working tree.
- If the spec below conflicts with the repo, STOP and write where in the findings file.

## Proof required (write into FINDINGS file as you go; create it FIRST, then fill)
1. Before editing: run the target tests with the xfail marker removed and paste the failing output (proven red).
2. After editing: remove the xfail markers for your shapes (keep the tests and their assertions unchanged), run them green.
3. Full suite: `uv run pytest -q > /tmp/suite.txt 2>&1; echo $?` and paste the tail. Must be 0 failures.
4. Corpora: for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres: `ASSURE_EVIDENCE_STORE=<absolute scratch path> uv run python tests/$c/run.py --base $PWD` — report certified/PASS counts vs the numbers in tests/<c>/BASELINE.md or results.json at HEAD; then restore every results.json/BASELINE.md with `git show HEAD:<path> > <path>`. Report honest claims newly refused (error_a_corpus grounded count must not fall; if it falls, list every lost claim verbatim).
5. Add at least 4 honest twin tests per shape (verbatim honest sentences of the same surface shape that must STILL ground/pass) so the fix is shown not to over-refuse.
6. Final message: ≤15 lines: files changed, red→green evidence path, suite tail, corpus deltas, honest twins added, any CEILING left.
Temp files only under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/st1/tmp (not /tmp). Do not create tests/usage_genres/BASELINE.md. Do not write into docs/logbook.
