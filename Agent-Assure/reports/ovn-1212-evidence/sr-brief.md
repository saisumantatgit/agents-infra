# OVN-1212 SR — the source reader must not split a comma-spaced thousands figure (fail-closed, on main a767a74)

Problem (pre-existing on main, found by four adversary rounds on a related change): the SOURCE figure reader
(_SOURCE_NUMERIC_RE / _extract_numeric_mentions in Agent-Assure/scripts/ground_check.py) reads "85, 000" as two figures,
85 and 000 (likewise "1, 085, 000", "85 , 000", "85,   000", "85, 000%"). A claim stating either part grounds:
on main, claim "000%" grounds against source "85, 000%"; bare "85" or "000" grounds against "85, 000".
Full evidence of the shapes: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/adversary/FINDINGS.md (rounds 2-4: comma variants, Unicode commas, zero-width and
no-break spaces after the comma, long space runs, newlines).

Fix at the reader, fail-closed: a run of [digits][optional spaces][comma-like separator][spaces incl. Unicode spaces,
zero-width chars, newlines][exactly three digits][not followed by a digit] is ONE malformed figure, and NONE of its parts
is read as a source figure (so nothing in it can ground a claim). Chain it: "1, 085, 000" is one run. Do NOT treat a
two-digit or four-digit tail as a thousands tail ("In 2019, 12%" and "in 2019, 2020 and 2021" stay readable).
Comma-like separators: ASCII comma and anything NFKC folds to it, plus Arabic comma U+060C and ideographic comma U+3001.
Do not use a fixed-width text window (an author can pad past it); match the run itself.
This is a refusal-only change: source figures are only ever used to ACCEPT a claim figure (verify this in numeric_ok
and any other reader of _extract_numeric_mentions before relying on it; if any path uses source figures to REFUTE,
STOP and report it).

Tests: new file tests/red_team_moat/test_moat_split_thousands_reader.py. Attacks (assert NOT GROUNDED), each proven
red on main: claim "000%" vs source "85, 000%"; bare "85" and "000" vs "85, 000"; "100" vs "85, 100"; plus the
variants above. Remove the strict xfail markers in any existing test this closes (search tests/ for "85, 000").
Honest twins that must stay GROUNDED: "In 2019, 12% of staff left", "in 2019, 2020 and 2021", "rates of 12%, 15% and
20%", a verbatim "85,000 visitors" (no space), "2024-05-12", "10:09". Measure and REPORT (do not hide) honest losses:
verbatim sentences like "3, 045 units" or "sizes 12, 100 and 250" will now be refused; count how many error_a and
usage_genres claims are lost (expect few or zero; list each verbatim).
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
3. Full suite: `uv run pytest -q > /tmp/suite.txt 2>&1; echo $?` and paste the tail. Must be 0 failures.
4. Corpora: for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres: `ASSURE_EVIDENCE_STORE=<absolute scratch path> uv run python tests/$c/run.py --base $PWD` — report certified/PASS counts vs the numbers in tests/<c>/BASELINE.md or results.json at HEAD; then restore every results.json/BASELINE.md with `git show HEAD:<path> > <path>`. Report honest claims newly refused (error_a_corpus grounded count must not fall; if it falls, list every lost claim verbatim).
5. Add at least 4 honest twin tests per shape (verbatim honest sentences of the same surface shape that must STILL ground/pass) so the fix is shown not to over-refuse.
6. Final message: ≤15 lines: files changed, red→green evidence path, suite tail, corpus deltas, honest twins added, any CEILING left.
FINDINGS file: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/sr/FINDINGS.md. Temp files only under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/sr/tmp. Do not create tests/usage_genres/BASELINE.md. Do not write into docs/logbook.
