# OVN-1128-M4 brief — replace draft PR #51 (E2-lite heading alignment)

Repo worktree: ~/vibe-coding/Agents/ai-ovn1128-m4 (branch ovn-1128-m4, based on main + PR #54 + PR #53 merged).
Work ONLY in that worktree. Run from Agent-Assure/: `uv sync -q` then `uv run pytest -q`.
Read Agent-Assure/CLAUDE.md first (the moat rules bind you). If the spec conflicts with the repo, STOP and say where.

## Problem
`_e2_heading_asserts` in Agent-Assure/scripts/ground_check.py (~line 3957) indexes `original_words[i]` where
`original_words = re.findall(r"\w+", ...body)` and `words = _tokenize(_e2_trim(body))`. When the two token lists
do not align (e.g. headings like `__ Bank fines`, or ones where trim/_tokenize split differently), main either
raises IndexError — killing the WHOLE report — or reads the capital of the WRONG word (a surface the author controls).
Draft PR #51 (branch origin/ovn-1121-e2f; `git diff origin/main...origin/ovn-1121-e2f`) fixed this by RAISING a
HeadingAlignmentError and adding a `preserve_case` flag parameter to `_e2_trim`. That was held because a named
crash still kills the whole report for an honest-looking heading, and flag parameters are barred (single-purpose functions).

## Required behaviour (fail-closed, additive only)
1. A heading whose tokens cannot be aligned to its original-case words is REFUSED as an asserting heading
   (i.e. `_e2_heading_asserts` returns True → scored as an ungrounded claim), never an exception, never PASS.
   Every "I don't know" points AWAY from PASS.
2. No flag parameter: if you need a case-preserving trim, write a separate single-purpose function.
3. Keep #51's two CEILING notes (unkeyed cache valid for one store per run; disowned-span latency) verbatim in substance.
4. Nothing may move ANY claim toward PASS vs the base tree. Corpora: run
   `uv run python tests/<c>/run.py --base $PWD` for error_b_corpus, error_b_corpus_v2, error_b_corpus_v3,
   error_a_corpus, usage_genres; results.json must stay byte-identical (`git diff --stat`), or every moved
   claim is listed and justified (only moves AWAY from PASS are allowed at all).
5. Tests in Agent-Assure/tests/red_team_moat/test_moat_e2_alignment.py: at least (a) a heading that crashes or
   mis-aligns on the base tree now yields a report (no exception) with that heading refused; (b) a heading that
   PASSes on base and aligns fine is unchanged; (c) the capital-of-wrong-word case. PROVEN RED: run the new tests
   against the base (`git stash`-free: copy base ground_check.py from `git show ovn-1128-cm:Agent-Assure/scripts/ground_check.py`
   into a scratch dir or run in a temporary worktree) and record the failing output. Assertions must assert the
   property, not a tautology.
6. Full suite green. Do NOT weaken or delete any existing assertion or xfail.

## Deliverables
- Findings file: create /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1128/m4/findings.md
  AT START (skeleton), fill as you go: root cause, the diff summary, red-on-base output, suite count, corpus diff.
- Commit on branch ovn-1128-m4 (assert `git branch --show-current` == ovn-1128-m4 first), staged by explicit path,
  message ending with:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01JtH3fJU3pWvnWNcGJNnXbT
- Do NOT push, do NOT open a PR, do NOT touch main. Do not write evidence stores inside the repo tree
  (ASSURE_EVIDENCE_STORE, if you use it, must be an absolute path under the scratch dir).
- Return ≤10 lines: commit sha, suite counts, corpus diff result, red-on-base evidence path.
