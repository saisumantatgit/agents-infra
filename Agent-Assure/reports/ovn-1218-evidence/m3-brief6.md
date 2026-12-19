# OVN-1218 M3 — DECISION ON YOUR QUESTION (D-177). Do not ask further questions; finish and report.

Do NOT replace the three fixtures (that would game the tests). Implement the hidden-word rule exactly as in the design below; it closes the hidden-word shapes. Keep the three that it cannot close (the two emoji-prefix attacks and the split-link 'not') as strict-xfail tripwires in the same test file, each with a CEILING reason: 'visible negation marker / split link: the reader SEES the word, so a hidden-word rule cannot refuse it. Upgrade: a visible-marker rule (emoji prohibition/negation glyphs before a claim; link text joined across a split) on the rendered tokens.' Then full suite, five corpora (results restored), every verdict change vs main listed, timing. If any step fails, record it and finish the rest; do not stop to ask.

# OVN-1218 M3 — R1 Step 2 with a SIMPLER DESIGN (main loop decision D-175). Do not stop for install.sh (D-173).

Your FINDINGS say mapping rendered blocks to decomposed claims was not reliable. Drop that approach. Design:
1. hidden_words(line) — pure function. For EACH line of the draft (after NFKC), parse it with markdown-it-py
   (MarkdownIt("commonmark").enable("strikethrough"), html enabled so raw HTML is a token, not text) using inline
   parsing. Visible words = words from tokens a reader sees: `text`, `code_inline` content, link TEXT. Not visible:
   content of `html_inline`/`html_block` (incl. <!-- -->), everything between `s_open` and `s_close` (strikethrough),
   a link with empty visible text ([](...)) and the link URL/title. hidden = words in the line's raw text (strip
   Markdown punctuation, casefold) that do not occur among that line's visible words. Lines with no markup get an
   empty set without parsing if that is cheaper (must give the same answer).
2. In score_report (or wherever per-claim verdicts are final), for each claim locate the draft line(s) its text
   came from (the claim objects may carry a line/offset; if not, find the claim's raw text in the NFKC draft; if the
   claim cannot be located, do NOT guess: leave the verdict unchanged and record it in FINDINGS as a measured gap).
   If the claim's own words include any word in that line's hidden set, and the verdict is in _NUMERATOR_VERDICTS,
   change it to UNGROUNDED with an evidence_basis naming the hidden words ("the reader cannot see: ..."). Refusal
   only, like the J-38 conjunction (see how score_report applies session_refusal; copy that pattern).
3. markdown_it imported at module top. Deterministic, no network, no model.
Tests: your 7 attack shapes red on main and green after; honest twins (bold, italics, links WITH visible text,
inline code, headings, lists, tables, blockquotes) still ground — replace any twin that fails on main for another
reason. Full suite; five corpora (results restored); report every verdict change vs main (must be refusals only);
error_a_corpus wall time before/after. Run with `uv run --frozen --offline` or `.venv/bin/python`; no network.
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. Pure Python, deterministic; the only new dependency is markdown-it-py (already installed).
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
FINDINGS: append to /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/m3/FINDINGS.md. Temp files under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218/m3/tmp only. Do not create tests/usage_genres/BASELINE.md.
