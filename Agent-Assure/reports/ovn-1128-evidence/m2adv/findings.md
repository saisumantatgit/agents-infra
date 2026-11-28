# OVN-1128-M2 adversary findings (started Sat Nov 28 23:32:34 IST 2026)
- harness: harness.py, probes_def.py; monotonicity read: score_report applies R3 only to numerator verdicts -> UNGROUNDED; MAIN ground_check blob == ovn-1128-m1 blob c7fb1c0

## Verdict: 0 BLOCKERS in 363 probes (0 crashes in either tree; 0 claims lifted; 0 gate raises)
- Structural argument (read, then confirmed empirically): MAIN's ground_check.py blob equals ovn-1128-m1 (c7fb1c0), so the
  #53 diff is the whole delta. score_report changes a verdict only when it is already GROUNDED/ABSENCE_SUPPORTED, and only
  to UNGROUNDED; the base ground() call and its arguments are identical in both trees; no module-level caches exist, so the
  r3_uncomposed side calls cannot affect later verdicts. The only remaining blocker route was a CAND crash: none seen
  (CRLF, U+2028, U+0085, form feed, tabs, unclosed/mixed fences, comments, NFKC full-width citations, 500 items, 300
  continuations, 400-row table, 600 KB source).
- Seam (#53 composition x #54 figures): 150 fabricated-figure drafts (changed number, spelled number, mixed spelling,
  range endpoint, month-year date, day-month-year date, percent, $m, comma thousands, decimal) x 15 structures (heading,
  verb item, lead-in, continuation with and without a blank line, real table, table in a list, nested, numbered, setext,
  bold lead-in, full item, conjunction split, malformed table, table then item). MAIN PASSes none of them; CAND PASSes none.
  Composing never lifted a figure #54 refused; table cells keep MAIN's figure verdict (e.g. num.table.fab UNVERIFIED_NUMBER both).

## Shared evasions (both PASS a fabrication; not blockers)
1. edge2.pseudo_table_trailing_pipe, R3's own exemption: `## Criminals\n\n- Alder Haulage [S1] |\n|---|\n`, S1 =
   "Alder Haulage delivers cargo. ..." PASS 100 both. _gfm_table_line_flags accepts a list-item line as a table header,
   so appending ` |` + `|---|` puts an F3 item outside R3. Same for edge.pipe_in_item (`- Alder | Haulage [S1]\n|---|---|`).
   Fix: a header line that matches _LIST_ITEM_RE (or a heading) is not a GFM table header.
2. edge.zero_width: `-​ Alder Haulage [S1]` under `## Criminals` (not a list item to the checker, so prose under a heading: the documented D-144 scope ceiling).
3. edge2.heading_prose_name: `## Criminals\n\nAlder Haulage [S1]` (documented D-144 ceiling).
4. edge.source_heading_line: the source has its own "Alder Haulage" line (documented _is_whole_source_sentence ceiling).

## Honest cost (CAND refuses, MAIN passed an honest draft): 12
- edge.honest_bare_name_topic (known `## Carriers` case).
- 11 figure items: `## Alder Haulage revenue\n\n- twelve million dollars [S1]` (spelled/date/money heading_item) and
  `- Alder Haulage [S1]\n\n  12 million dollars [S1]` (continuation after a blank line, 8 figure kinds): the composed
  reading "Alder Haulage revenue twelve million dollars" is not a source sentence.
- 37 further probes are stricter but were already non-PASS on MAIN, or are fabrications MAIN PASSED that CAND now refuses (unicode/plus bullets, tab indent, hr/emoji transparency, full-width cite, NBSP marker).

## Other
- CAND worktree has an unrelated uncommitted change: tests/error_b_corpus_v3/results.json (not mine; untouched).
- Runtime: the 600 KB-source probe takes 19.1 s on MAIN and 24.3 s on CAND (+27%); everything else is under 6 s.
