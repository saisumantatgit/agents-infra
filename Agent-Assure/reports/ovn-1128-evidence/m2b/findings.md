# OVN-1128-M2b findings — R3 table-exemption evasion

Worktree ~/vibe-coding/Agents/ai-ovn1128-m2b, branch ovn-1128-m2b, base origin/main 07adf2d.
Classification: Systemic Fix for the class "a line GFM would not draw as a table is read as a
table header/row"; remaining open shapes are REAL tables (documented D-144 ceiling), listed below.

## Change (Agent-Assure/scripts/ground_check.py, `_gfm_table_line_flags` + `_is_gfm_table_start`)
Every new condition only REMOVES a flag (fail-closed; keeps a line inside R3 scope):
1. A header or delimiter line that opens a list item (`_LIST_ITEM_RE`), heading or blockquote
   (`_GFM_BLOCK_START_RE`, any indent) is never a table start.
2. A header holding an escaped pipe `\|` is never a table start (naive cell count lies).
3. Header and delimiter must have identical leading whitespace (an indented list-item paragraph
   over an unindented delimiter = lazy line, not a table).
4. A header continuing a paragraph that opened in a list item or blockquote (climb non-blank
   lines to a blank / heading / fence) is never a table start (lazy continuation).
5. Rows: a list-item / heading / blockquote line ends the table (GFM: a block start ends it).

## Closed (each PASSed on origin/main, refused now; tests/test_moat_r3b_table_exemption.py)
Source S1 = "Alder Haulage delivers cargo. Smith Haulage delivers cargo." + filler.
- `## Criminals\n\n- Alder Haulage [S1] |\n|---|\n` (adversary edge2.pseudo_table_trailing_pipe)
- `## Criminals\n\n- Alder | Haulage [S1]\n|---|---|\n` (adversary edge.pipe_in_item)
- same with `*` / `+` markers, and `- Alder \| Haulage [S1]` + `|---|---|`
- continuation after `- Smith Haulage delivers cargo [S1].`: 4-space and 2-space indented
  `Alder | Haulage [S1]` over unindented `|---|---|`; lazy line (no blank) + `|---|---|`;
  `  Alder \| Haulage [S1]` + `  |---|---|` (escaped-pipe header).
- unit: heading / blockquote / list / numbered header, header after a list item, escaped pipe,
  indented-code header -> no flags; a list-item / heading / blockquote row ends the table.

## Red evidence
New test file against an UNMODIFIED origin/main copy: 21 failed / 10 passed —
/private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1128/m2b/red-origin-main.txt
(the 10 passing on main are real-table guards and controls, by design).

## Siblings examined, NOT changed
- Setext underline: `---` has no `|`; `a | b\n---|---` is a real GFM table. No hole.
- Delimiter with no header / header separated by a blank line: header must hold `|` and be adjacent. No hole.
- `> - Alder | Haulage [S1]` + `> |---|---|`: PASS on main and candidate, but `> - Alder Haulage [S1]`
  with no table ALREADY passes on main: the documented D-144 blockquote scope ceiling
  (strict xfail test_bare_name_blockquote_under_heading_is_refused), not an R3 evasion.
- REAL tables (D-144 sibling, `gfm_table_cells` CEILING, still open):
  `- Smith ... [S1].\n\n  Alder | Haulage [S1]\n  |---|---|` (table nested in the item) and
  `- Smith ... [S1].\n\nAlder | Haulage [S1]\n|---|---|` (top-level table after the list) PASS on
  main and candidate: GFM draws a table, so the exemption applies by design. Upgrade path: join each
  cell to its row label + column header (R1 render step).
- New refusal-side ceiling: a real table whose header holds `\|`, whose header/delimiter indents
  differ, or that directly continues a list-item paragraph loses the exemption (escaped-pipe headers
  were already refused on main through the naive cell count).

## Corpora (candidate vs unmodified origin/main run, same command)
All five results.json byte-identical (cmp) to an unmodified origin/main run of the same command:
error_b_corpus, error_b_corpus_v2, error_b_corpus_v3 (395/510 PASS both, matches brief), error_a_corpus,
usage_genres. Zero honest losses, zero changes. Copies: scratchpad/ovn1128/m2b/corpus/{base,cand}/.
The committed v3 results.json rewritten by the run was restored (git checkout), not committed.

## Suite
1741 passed, 2 skipped, 90 xfailed (clean rerun after corpora): scratchpad/ovn1128/m2b/suite2.txt.
No assertion or xfail touched.

## Commit
646b891 on ovn-1128-m2b (not pushed).
