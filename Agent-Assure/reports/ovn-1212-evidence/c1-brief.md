# OVN-1212 C1 — J-38 "retrieved this session": build option (c) from the trace

Read FIRST: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/c1/TRACE.md (a traced design; every line number there refers to main 572aa4a; main is now dee5695 —
re-locate code by name). Build option (c) exactly as written in its section "(c) Gate refuses mixed-session SUPPORT",
with these decisions already made:
- Taxonomy is CLOSED: reuse UNVERIFIED_CITATION for a cited source from another session (blank session included), with a
  reason string that says the source was captured in a different session and how to fix it (re-fetch, or --resume).
  Do NOT add FOREIGN_SESSION_CITATION or any new verdict.
- Absence claims on a store holding any record of another session -> UNVERIFIED_ABSENCE, reason string saying why.
- No subset of the store is ever scored (D-54; keep test_enforcement_does_NOT_filter passing unchanged).
- assert_single_session's whole-store raise is replaced, in scoped mode, by the two conjunctions. The blank / whitespace
  --session-id guard (R15-01) still raises.
- Without --session-id the gate behaves exactly as today (corpora and CLI unchanged). Add a CEILING: comment there: the
  unscoped CLI still certifies cross-session citations; upgrade = make --session-id required once every caller passes it.
- skills/verify-grounding/SKILL.md: the command it tells the model to run always passes --session-id "${CLAUDE_CODE_SESSION_ID}";
  fix its lines that say the store is per-session (they contradict its own lines on J-38). commands/assure-verify.md:
  remove the "during this session" overclaim or make it true by passing the flag. docs/ALPHA-TESTER-GUIDE.md: update the
  J-38 text to what is now true (scoped when run through the skill/command; unscoped CLI is not).
- Do NOT touch hooks/, install.sh, capture_hook.py, capture_core.py.
- Tests 1-6 from the trace, each proven red on main where it should be (paste output). Test 5 (monotonicity over every
  corpus store) may sample if a full sweep exceeds 10 minutes; say what you sampled. Test 7 (calibration) only if it runs
  in under 10 minutes; else state skipped.
## Rules that bind every change (read before editing)
- Repo: Agent-Assure/ inside this worktree. Read Agent-Assure/../CLAUDE.md (the repo CLAUDE.md) first; its Conventions are binding.
- The checker is scripts/ground_check.py. It is pure Python and deterministic; never add a model call, network call, or new dependency.
- FAIL-CLOSED relative to today's default run: every change is an AND on an existing yes.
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
FINDINGS file: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212/c1/FINDINGS.md
