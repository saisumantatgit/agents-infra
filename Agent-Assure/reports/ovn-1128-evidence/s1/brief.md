# OVN-1128-S1 brief — figure evasions that main and PR #54 both still certify

Repo worktree: ~/vibe-coding/Agents/ai-ovn1128-s1 (branch ovn-1128-s1, based on main + PR #54 + PR #53 merged).
Work ONLY there. From Agent-Assure/: `uv sync -q`, `uv run pytest -q`. Read Agent-Assure/CLAUDE.md first.
If the spec conflicts with the repo, STOP and say where.

## Context
PR #54 (R5 figure parsing, in your base; tests in tests/test_moat_r5_figure_parsing.py) made the gate refuse claims
that change a figure of the cited source. Its final adversary round found fabrications that BOTH main and #54 still
certify PASS:GROUNDED. Evidence (read it): Agent-Assure/reports/ovn-1122-evidence/C2-adversary-round3-r1.txt,
-r2.txt, -r3.txt (lines with `[fab] main=PASS:GROUNDED  c2=PASS:GROUNDED`) and the probe definitions
C2-probes-adv3-r1.json, -r2.json, -r3.json ({id, kind, src, claim}). Families, by priority:
  P1 currency-marked ranges: "£40-£50", "€40–€50", "40€-50€", "£40 to £50", "between £40 and £50", "£40-50", "£1 200";
     a claim of one endpoint, or a bare figure, is not the source's figure.
  P2 lakh / crore: "two lakh pilots" → "two pilots"; "five crore rupees" → "five rupees"; "two-lakh".
     These are multiplier words exactly like "thousand"/"million" (1 lakh = 100,000; 1 crore = 10,000,000 —
     arithmetic definitions). Treat them as magnitude words in spelled-number runs.
  P3 "-dated"/"-based" suffixed dates: "2023-03-04-dated memo" vs "2023-04-03-dated"; the honest control
     h_date_dated (claim == source) must stay PASS.
  P4 the remaining shared rows in those files (n9_from_to, n9_or, n9_40s_to_50s, n7_a_half_thousand, n8_colon,
     n8_apostrophe, n8_dblspace, n8_eu_decimal, n8_dash_word, n8_zwsp, d_based, d_dash_year, n9_word_dash,
     n8_slash_word, n7_score, m_grp_bound...) — attempt only after P1-P3 are closed, each with a test.

## Bar (fail-closed only — additive refusals; nothing may move toward PASS)
- Every fixed family: a test in tests/test_moat_r5b_figure_evasions.py, PROVEN RED against the base tree
  (`git show ovn-1128-cm:Agent-Assure/scripts/ground_check.py` in a temp location or temporary worktree; record output).
- Honest controls: for each family add an honest twin (claim states the source figure exactly) that must stay PASS.
- Corpora: `uv run python tests/<c>/run.py --base $PWD` for error_b_corpus, error_b_corpus_v2, error_b_corpus_v3,
  error_a_corpus, usage_genres. results.json byte-identical except moves AWAY from PASS in v3 fabrication rows,
  each listed. Any honest claim (error_a_corpus, usage_genres) that loses GROUNDED = stop and report it.
- Re-run ALL round-3 probes (all three json files) on base vs yours via a harness you write in the scratch dir
  (build stores with scripts/capture_hook.py and an ABSOLUTE ASSURE_EVIDENCE_STORE under the scratch dir, never in
  the repo tree). Report: count fixed, and 0 probes more permissive than base (mandatory).
- Never key on a surface the author controls; NFKC before matching; no silent fallbacks; no flag parameters;
  pure functions; name a CEILING where you cut a corner. Do not weaken or delete any assertion or xfail.

## Deliverables
- Findings file created AT START at
  /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1128/s1/findings.md,
  filled as you go (per family: root cause, fix, red evidence path, probe results). Harness + outputs in s1/.
- Commit(s) on ovn-1128-s1 (assert branch first), explicit paths, message ends with
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01JtH3fJU3pWvnWNcGJNnXbT
- Do NOT push, PR, or touch main. Commit P1 when green before starting P2 (checkpoint).
- Hard deadline: stop starting new families at 00:45 IST (`TZ=Asia/Kolkata date`); have a commit by 00:55.
- Return ≤10 lines: shas, families fixed, suite counts, corpus diff, probe result vs base.
