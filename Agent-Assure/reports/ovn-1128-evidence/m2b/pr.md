Closes an evasion of #53's own fix. R3 (compose before grounding) exempts real GFM table lines; the exemption accepted a list-item line as a table header, so `## Criminals` / `- Alder Haulage [S1] |` / `|---|` certified PASS 100 (main refuses the same draft without the table suffix).

## Diff
- `Agent-Assure/scripts/ground_check.py`: new `_is_gfm_table_start` / `_opens_non_table_block` / `_paragraph_opens_in_list_or_quote` / `_gfm_cell_count`. A list-item, heading or blockquote line is never a table header, delimiter or row; a header with an escaped pipe, an indent different from its delimiter row, or continuing a list/quote paragraph loses the exemption. Every condition is an extra AND: the exemption only narrows. CEILING note updated.
- `Agent-Assure/tests/test_moat_r3b_table_exemption.py`: 31 tests.

## Evidence (first-hand, OVN-1128)
- Proven red: 21 of 31 fail on main df36d70 (the other 10 are real-table guards).
- Gate on tree 634ef9c: suite 1748 passed / 2 skipped / 90 xfailed; gold md5 unchanged; all five corpora identical to main (v3 395/510).
- Opus adversary: 0 blockers in 3,862 CLI drafts + 200,000 fuzzed documents; flags are a subset of main's in every case; the one consumer (`r3_uncomposed` → `_r3_in_scope`) treats table cells more leniently than prose, never more strictly. Honest cost: 2 real-table shapes (a table after a list item with an indented delimiter; a header directly after a list item, which GFM reads as a continuation anyway).

Ratification: D-156. Undo: `git revert -m 1 <merge-sha>`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
