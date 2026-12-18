# OVN-1218 S1 — an ordered-list marker ("1.", "2)") is list structure, not a figure the claim asserts (Sai approved to BUILD as a PR, D-172; pass-widening)

Branch is based on R1 (markdown-it-py is installed; see hidden_words in scripts/ground_check.py).
Evidence: Agent-Assure/reports/ovn-1212-evidence/u1-FINDINGS.md — 390 honest error_a claims are refused
UNVERIFIED_NUMBER because a numbered-list ordinal ("1.") is read as a figure; stripping "N. " frees +359 (2113 -> ~2470
on current main is the target to measure). History: C1u (an earlier version keyed on upper-case starts) was REJECTED
because the repo forbids keying a moat rule on a surface property the author controls (capitalisation), and 4 of 12
targeted list-number fabrications passed under it (reports/ERROR-A-RULING-PACK-2026-11-15.md, C1 section: read it, and
reuse its attacks).
Design: parse the DRAFT with markdown-it-py at BLOCK level (MarkdownIt("commonmark")) and collect the source lines that
are ordered-list items (ordered_list_open / list_item_open with token.info = the marker number, token.map = line
range). For a claim located on such a line (reuse the R1 claim->line location), the marker number is NOT one of the
claim's figures (remove exactly that token from the claim's numeric tokens; nothing else changes). Only when the marker
is a real rendered ordered-list marker (not "1." inside prose, a version "1.2", a heading "1. Intro" if markdown-it says
it is not a list item, or a figure the sentence itself states).
The rank-as-fabrication risk: "## Top carriers by revenue / 1. Alder Haulage [S1]" — R3 already composes the heading
with the item; verify the composed claim is still checked (the ordinal is gone, the heading is not). Reuse all of
C1's 12 attacks; any that now certifies on this branch but not on main must be reported, not hidden.
Tests: honest twins (verbatim numbered lists under neutral headings) ground; C1 attacks listed with their verdicts;
error_a grounded count and PASS count before/after; v1/v2/v3 Error-B must not rise in any class.
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. Pure Python, deterministic; markdown-it-py already installed, no other dependency.
- This is an APPROVED pass-widening, limited exactly to ordered-list markers. Anything else must refuse the same or more.
- Never key a rule on a surface property the draft author controls (length, capitalisation). Prefer structural/grammatical signals.
- Every new None / empty / default branch must point away from PASS.
- No flag parameters that switch logic; pure functions; strict typing. A deliberate simplification gets a `CEILING:` comment naming the condition under which it breaks and the upgrade path.
- Do NOT touch: calibration/labels-v2.csv, install.sh, hooks/, SOUL.md, CLAUDE.md, any corpus label or manifest.
- Do NOT commit (your sandbox cannot). Leave changes in the working tree.
- If the spec below conflicts with the repo, STOP and write where in the findings file.
- The repo's D-159 proof condition (corpora + an independent adversary) is met by the MAIN LOOP after your build: you are the builder, not the adversary. It is never a reason for you to stop.

## Proof required (write into FINDINGS file as you go; create it FIRST, then fill)
3. Full suite: `uv run pytest -q > /tmp/suite.txt 2>&1; echo $?` and paste the tail. Must be 0 failures.
4. Corpora: for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres: `ASSURE_EVIDENCE_STORE=<absolute scratch path> uv run python tests/$c/run.py --base $PWD` — report certified/PASS counts vs the numbers in tests/<c>/BASELINE.md or results.json at HEAD; then restore every results.json/BASELINE.md with `git show HEAD:<path> > <path>`. Report honest claims newly refused (error_a_corpus grounded count must not fall; if it falls, list every lost claim verbatim).
5. Add at least 4 honest twin tests per shape (verbatim honest sentences of the same surface shape that must STILL ground/pass) so the fix is shown not to over-refuse.
6. Final message: ≤15 lines: files changed, red→green evidence path, suite tail, corpus deltas, honest twins added, any CEILING left.
FINDINGS: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/s1/FINDINGS.md. Temp files under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/s1/tmp only. No network: use .venv / uv run --frozen --offline. Do not create tests/usage_genres/BASELINE.md. Do not ask questions; if blocked, record and finish the rest.
