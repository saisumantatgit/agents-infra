Replaces draft #51. E2-lite heading check: a heading whose tokens cannot be aligned to its original-case words is now refused (scored as an asserting heading → UNCITED), never an exception that kills the report. No flag parameter; #51's two CEILING notes kept.

## Diff
- `Agent-Assure/scripts/ground_check.py`: `_e2_trim` split into `_e2_strip_edges` + `_e2_trim` + `_e2_trim_cased` (no flag); new `_e2_aligned_capitals` (per-token capital read from the token's own word, char-by-char fold so "İ" keeps its case; None when the cased reading does not tokenize to the folded tokens). `_e2_heading_asserts` refuses on None; `capitalized(i)` = aligned capital OR index past the old list OR the old index reading, so every heading base refused is still refused.
- `Agent-Assure/tests/red_team_moat/test_moat_e2_alignment.py`: 7 tests.

## Evidence (first-hand, OVN-1128)
- Proven red: 3 of 7 new tests fail on the base tree (`Boldİfines` crashes the report; `__ bank Fines` certifies PASS 100; helper absent). Spot-check: `__ bank Fines` PASS → FAIL; `Boldİfines` crash → FAIL; `Bank fines` PASS unchanged.
- Gate on tree 150537a: suite 1717 passed / 2 skipped / 90 xfailed; gold md5 6215b526 unchanged; v1, v2, Error-A, usage results byte-identical; v3 results byte-identical to main+#54+#53.
- Opus adversary: 0 blockers in 258 CLI probes + ~1.4M in-process headings; 0 more permissive than base, 0 crashes (~2.9k base crashes all refused). Honest cost: 2 exotic headings (`ß̇ folds`) refused where NFKC re-composition after casefold misaligns.
- The merge of main adds only the prose change from #44 (ALPHA-TESTER-GUIDE.md).

Ratification: D-155. Undo: `git revert -m 1 <merge-sha>`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
