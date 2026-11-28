# OVN-1128-M2b adversarial review (last gate)
BASE mainnow df36d70, CAND m2b 0522d14. Started 23:54 IST.
## Consumer trace
gfm_table_cells -> r3_uncomposed only (line 8777). Inside: _r3_in_scope (cell -> out of scope; continuation in scope only if previous list item NOT a cell), _reader_text (via _r3_in_scope). Fewer cells => more claims in scope. Open question: supplier chain growth (reader(S) longer when S leaves cell set).
## Flag monotonicity (subset.py)
200,000 random line sequences over 31 atoms (tables, indents 0-4, tabs, list/heading/quote markers, escaped pipes, fences): CAND flag set subset of BASE flag set in 100%; 0 CAND crashes. So gfm_table_cells(CAND) subset of BASE (cell = all lines flagged).
## Sweep 1 (probe.py, r1.json): 1547 CLI probes (11 contexts x 5 cell contents x 28 table shapes + 7 chain). 0 crash, 0 permissive, 19 stricter (all fakeli/twotables shapes = the closed list-item fake tables). No fabrication PASS in CAND.
## Supplier-chain hypothesis
Leaving the cell set can put a claim S into R3 scope, which LENGTHENS the reading of a later fragment F whose supplier is S (reader(P)+S+F instead of S+F). T1 grounds on any 8-token contiguous span + all content words in source vocab, so a longer reading could in principle ground. Testing with chain2.py.
## Sweep 2 (chain2.py, r2.json): 2304 CLI probes = 4 governors x 4 P (list sentence/fragment/para/two items) x 12 S shapes (indent mismatch, indented delimiter, escaped pipe, heading/quote/list/numbered headers, list-trailing-pipe, row after list row, lazy) x 6 F x blank/no-blank.
Result: 0 crash, 0 permissive (no claim BASE refuses that CAND grounds, no score rise, no gate rise). 616 stricter. Supplier-chain hypothesis NOT realised: T1 also requires every content word in source vocab + subject checks; no lengthened reading grounded.
Shared passes (both PASS): 19, all para/lisent + heading/quote/lazy S + continuation; no fabricated content (Brown/99) passes in either tree. Shared = pre-existing D-144 ceiling.
## Honest cost (honest.py, 11 real-table probes)
2 newly refused: (a) list item, blank, `Jones | Freight [S1]` over `  |---|---|` (indented delimiter; GFM draws a table) PASS->FAIL; (b) list item then table header with no blank line (lazy-continuation shape; GFM reads as paragraph, so arguably correct). Escaped-pipe headers fail in both. Builder corpora reported 0 changes.
## Bounds
Row loop bounded by j<len; _is_gfm_table_start only called with i+1<len; paragraph climb k>=0. 200k fuzz: 0 crashes.
## Tree hygiene
CAND tree has an UNCOMMITTED modification: Agent-Assure/tests/error_b_corpus_v3/results.json (555+/555-), mtime 2026-11-29 00:00:04 IST — not written by this review (my harness writes only under m2badv/runs). Someone ran the v3 corpus in the CAND tree during review; must not be committed with the merge.
CAND new test file: 31 passed.
## Verdict: no BLOCKER.
