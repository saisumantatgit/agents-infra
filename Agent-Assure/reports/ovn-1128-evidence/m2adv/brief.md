# OVN-1128-M2 adversary — PR #53 (R3 compose-before-grounding) on top of main, which now includes PR #54

You are the LAST gate before this merges to main. Find blockers. You did not write this code.

Trees (read-only for you; do not commit, do not edit tracked files):
- MAIN  = ~/vibe-coding/Agents/ai-ovn1128-mainref (origin/main b4c17a3 = old main + #54 figure parsing; tree 815ebaa)
- CAND  = ~/vibe-coding/Agents/ai-ovn1128-cm      (MAIN + #53; tree 4f56f9c)
Diff under review: `git -C ~/vibe-coding/Agents/ai-ovn1128-cm diff ovn-1128-m1 HEAD -- Agent-Assure/scripts/ground_check.py`
(the #53 change; also read Agent-Assure/tests/test_moat_r3_compose_before_grounding.py and
Agent-Assure/reports/ovn-1122-evidence/C1-builder-findings.md and C1-adversary-harness-round4.txt for what was already probed).
Read Agent-Assure/CLAUDE.md first.

BLOCKER = any draft where CAND is MORE permissive than MAIN (MAIN refuses a claim / gives NEEDS_WORK or FAIL, CAND
gives GROUNDED / PASS), or CAND crashes where MAIN does not. #53 is meant to be fail-closed only. Pay special
attention to the SEAM between #53's composition (heading/lead-in/parent + list item, continuations, GFM table
exemption, wordless suppliers) and #54's figure checks: can composing a list item with its heading make a
changed figure, spelled number, range endpoint or date pass where the bare item was refused on MAIN? Can
the table exemption or the `uncomposed` path skip a figure check MAIN applies?
NOT a blocker (record separately as "shared evasion" or "honest cost"): a fabrication both trees PASS; an honest
claim CAND refuses (known: bare-name lists under topic headings, e.g. `## Carriers` / `- Alder Haulage [S1]`).

Method: write a harness in /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1128/m2adv/
that, for each probe {id, kind, src, draft}, builds an evidence store with scripts/capture_hook.py using an
ABSOLUTE ASSURE_EVIDENCE_STORE path under that scratch dir (NEVER a relative path; never write into either tree),
and runs `uv run python scripts/ground_check.py --draft D --store S --json` from each tree's Agent-Assure/ dir.
Look at how tests/error_b_corpus_v3/run.py builds stores to copy the mechanism. Write >=120 probes aimed at the
seam and at #53's own exemptions; record every probe and both verdicts to probes.json and results.txt.
Checkpoint: create findings.md at start; append as you go.

Return ≤10 lines: probe count, BLOCKER count with ids (each with the minimal draft+source), shared evasions count,
honest-cost count, path to findings.md.
