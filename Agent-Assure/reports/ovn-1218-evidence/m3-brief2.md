# OVN-1218 M3 — CONTINUE R1 (main loop's decision on your install.sh stop)

You stopped correctly. Decision (recorded as D-173): proceed WITHOUT editing install.sh. Import markdown_it at module
top level in the rendering code so that a missing dependency raises ImportError immediately and loudly (no try/except
fallback, no silent skip of the render check). Add a test that the error message names the missing package. The
install.sh fallback line (`uv pip install` of syntok and pyyaml only) is queued for Sai as a one-way door; do not
touch it. Everything else in the original brief stands; read it and your FINDINGS, then do Step 1 and Step 2 in full.
# OVN-1218 M3 — R1 render-first: the gate must judge what the reader SEES (Sai approved the dependency, D-159)

Read FIRST: Agent-Assure/reports/R1-RENDER-FIRST-PARSER-NOTE.md (dependency facts: markdown-it-py 4.3.0, MIT, only dep
mdurl, MIT), Agent-Assure/reports/R45-R46-CLASSIFICATION.md (the R1 families: markup that hides, strikes or changes
words — e.g. "[](not)", "<not>", "~~not~~", "<!-- ... -->" inside a link, an emoji like ❌/🚫 before a claim), and the
tester guide's "Known issues" list (docs/ALPHA-TESTER-GUIDE.md, the "Open: markup that hides or strikes words" line).

Step 1 (measure, write to FINDINGS first): on current main, which R1 family shapes still certify (claim GROUNDED or
gate PASS)? Build a probe set per family with the same harness pattern as tests/test_moat_r3_compose_before_grounding.py.

Step 2 (build, refusal-only): add markdown-it-py (and mdurl) as a runtime dependency in pyproject.toml (pin exact
versions; update uv.lock by running "uv lock" in Agent-Assure). Do NOT edit install.sh (parked): if install.sh needs a change for the
dependency to be installed, STOP and say where. Design, as a REFUSAL-ONLY conjunction: render the draft with
markdown-it-py (CommonMark, html disabled so raw HTML shows as text? decide and justify) and compute, per claim, the
text the reader sees. If the words the reader sees differ from the words the gate grounds (a word hidden, struck,
inside an HTML comment, or a link with no visible text carrying words), the claim cannot certify: refuse it with an
existing verdict (UNGROUNDED, or the closest existing one; taxonomy is CLOSED) and an evidence_basis that names the
hidden/struck words. Never let rendering make a claim pass that main refuses. Deterministic, no network, no model.
Fail loud if rendering raises (no silent fallback).
Tests: each family's attacks proven red on main; honest twins (bold, italics, links with visible text, inline code,
headings, lists, tables, blockquotes) still ground. Performance: report error_a_corpus wall time before/after.
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. Pure Python, deterministic, no model or network call; the ONLY new dependency allowed is markdown-it-py + mdurl.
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
FINDINGS file: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/m3/FINDINGS.md. Temp files only under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/m3/tmp (set UV_CACHE_DIR inside it if needed). Do not create tests/usage_genres/BASELINE.md. Do not write docs/logbook.
