# OVN-1128-M2b brief — close the table-exemption evasion in R3 (compose before grounding, PR #53, now on main)

Worktree: ~/vibe-coding/Agents/ai-ovn1128-m2b (branch ovn-1128-m2b at origin/main 07adf2d). Work only there.
From Agent-Assure/: `uv sync -q`; `uv run pytest -q`. Read Agent-Assure/CLAUDE.md first.
If the spec conflicts with the repo, STOP and say where.

## Finding (adversary, OVN-1128 M2; both main-before-#53 and main PASS it, so it is an evasion of #53's own fix)
R3 exempts real GFM table lines from composition (`_gfm_table_line_flags` in Agent-Assure/scripts/ground_check.py).
It accepts a LIST-ITEM line as a table header, so a fabrication escapes R3 by appending ` |` and a delimiter row:
  draft:  "## Criminals\n\n- Alder Haulage [S1] |\n|---|\n"      source S1: "Alder Haulage delivers cargo."
  draft:  "## Criminals\n\n- Alder | Haulage [S1]\n|---|---|\n"   (same source)
Both certify PASS 100. Without the table suffix, main refuses them (R3). Details:
/private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1128/m2adv/findings.md (lines ~15-25).

## Required (fail-closed only)
- A line that is a list item (matches the list-item pattern R3 uses), a heading, or a blockquote line is never a GFM
  table header or row for the exemption. Look for the SIBLINGS: any other way a non-table line can be read as a table
  line (indented code, setext underline, a delimiter row with no header, a header in a different block separated by a
  blank line) — close the ones that let an R3-refused draft PASS; list the rest in findings.
- Real GFM tables (header + delimiter + rows, the shapes in tests/test_moat_r3_compose_before_grounding.py and the
  corpora) keep their current verdicts.
- Tests in tests/test_moat_r3_compose_before_grounding.py (append) or a new tests/test_moat_r3b_table_exemption.py:
  the two drafts above refused; each sibling you close; a real table unchanged. PROVEN RED against origin/main
  (use a temporary copy, record the failing output).
- Corpora: `uv run python tests/<c>/run.py --base $PWD` for error_b_corpus, error_b_corpus_v2, error_b_corpus_v3,
  error_a_corpus, usage_genres. Compare each results.json to the one produced by running the same command on an
  UNMODIFIED origin/main tree (NOT to the committed file — the committed v3 results.json is stale: main produces
  395/510). Report any change; honest losses = stop and report.
- Full suite green; no assertion or xfail weakened. No flag parameters; pure functions; NFKC rules hold.

## Deliverables
- findings.md created AT START at /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1128/m2b/findings.md; fill as you go.
- Commit on ovn-1128-m2b (assert branch), explicit paths; message ends with
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01JtH3fJU3pWvnWNcGJNnXbT
- Do NOT push, PR, or touch main. Never write evidence stores inside the tree (absolute scratch paths only).
- Deadline: commit by 00:40 IST (`TZ=Asia/Kolkata date`). Return ≤10 lines: sha, tests, red evidence path, corpus result.
