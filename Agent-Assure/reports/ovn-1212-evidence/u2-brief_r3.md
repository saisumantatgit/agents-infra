# OVN-1212 U2 FIX ROUND 3 (branch ovn-1212-u2 at 69238ae; worktree is yours, a gate may still be writing results.json files under tests/*/ — ignore and do not commit those)

Adversary round 2 (read "## Round 2" in /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/adversary/FINDINGS.md) found one pair that certifies on the branch and
not on main: R2_06, source "...turnover at 85, 000 percent during the review." + claim "...turnover at 000 percent during
the review" -> GROUNDED. Root cause (pre-existing on main): the source reader splits "85, 000" into the figures 85 and 000;
on main a bare claim "000" (R2_02) or "85" (R2_03) also certifies against it.
Fix, fail-closed, narrow: a figure whose digits start with "0" followed by another digit (e.g. "000", "050", "0123" — but
NOT "0", "0.5", "0,5") is a fragment, not a number: the SOURCE reader does not read it, and a CLAIM figure of that form
cannot match anything (refuse). Check dates/times/IDs paths are not affected in a way that certifies more (they can only
lose matches). Tests: R2_06 and R2_02 as regression tests asserting NOT GROUNDED, proven red on 69238ae; R2_03 (bare "85"
vs "85, 000") as a strict xfail tripwire with a CEILING reason if your rule does not close it. Honest twins: "0.5 percent",
"0 percent", "05" inside a date if the date path reads it. Then full suite + five corpora (restore results.json/BASELINE.md
after; do not create tests/usage_genres/BASELINE.md). Report error_a grounded (must stay 2113) and any lost claim.
Temp files only under /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/tmp. Append "## Fix round 3" to /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/u2/FINDINGS.md. Do not commit. Final message ≤10 lines.
