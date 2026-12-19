# OVERNIGHT 2026-12-19 — instrument (OVN-1219; how to DERIVE work each cycle)

GOAL: by morning a writer's honest numbered lists are no longer refused for their own list numbers, and a user
whose `uv sync` fails is told why, both as reviewed PRs ready for Sai's GO.

Status: AGREED by Sai 2026-12-19 (D-183); cron 9568c36b. Hard stop 03:00 IST 2026-12-20. Budget 5M Claude new tokens
(output + cache creation, each message counted once by message id), ceiling 6M; Codex measured separately.
Tick 20 min. MERGE RULE: never merge; PRs only; Sai's explicit GO per PR. #69 held.
Docs branch: overnight-2026-12-19 (worktree ~/vibe-coding/Agents/ai-overnight-1219).
Build branch per item: ovn-1219-<id>, worktree ~/vibe-coding/Agents/ai-ovn1219-<id>.
Scratch: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1219.

## STOP RULE
Disarm at: hard stop · budget ceiling · breaker · diff zero. Empty queue is NOT a stop: re-derive (§2 last line).
At 80% budget start nothing new. No verifier change STARTS after 02:00. Times from `TZ=Asia/Kolkata date`.
Long work runs as harness-tracked background tasks, never detached `( … &)`.
S1 HALF-WAY CHECK: if the S1 build has produced no diff 45 min after launch, stop it and apply §3's fallback.

## §1 Each cycle, derive state (code first)
1. CronList shows one OVN-1219 job.
2. `git fetch -q && git log --oneline origin/main -5`; `gh pr list --state open`.
3. `git worktree list`; in-flight tasks and agents (a completion notice is truth).
4. Gate: `Agent-Assure/reports/ovn-1218-evidence/gate.sh <worktree> <outdir> [redtest]` — suite, gold md5
   6215b526d03147295b003d7ccb0d171f, five corpora (error_b_corpus, _v2, _v3, error_a_corpus, usage_genres),
   proven-red file against origin/main; results restored; delete the stray tests/usage_genres/BASELINE.md.
5. DIFF = §2 rows neither BUILT (gated green, committed, PR open) nor OWNED BY A NAMED HUMAN.

Baseline main a4420da: suite 2118/2/152; v1 0/280; v2 0/269; v3 360/510 certified; error_a 2113/3990 PASS 8;
usage PASS 4/40. Largest honest-refusal bucket on main: `list_marker:number_of_numbered_list_item` 405
(next: context:neighbour:not 282, :no 265, :never 218, intrinsic:negation 184, uncited:heading 172).

## §2 Queue (ranked by end-user need: honest drafts refused is the user's top pain)
C1 S1 numbered-list markers. Source: reports/ERROR-A-RULING-PACK-2026-11-15.md §C1 (the marker must be dropped
   in BOTH `_claim_figures` and the lexical side `_strip_citations`; figure side alone gains 0).
   Step 1: rebuild the ruling pack's 12 targeted fabrications as tests (strict) BEFORE any code change.
   Step 2: design = SEQUENCE ORDINAL: the number is list furniture only when the line is an item of a numbered
   list of >=2 items whose numbers run consecutively and the item's number equals its position. Positional,
   not case (CLAUDE.md bars keying a moat rule on case). Refuse items under a ranking label ("ranked", "top N").
   Step 3: CEILING comment naming the residual (a rank/count equal to its own list position grounds).
   Done = proven red, gate green, Error-B not higher in any class, every newly-passing attack listed, Opus
   adversary briefed on realistic lists (honest cost AND fabrication), PR open. PASS-ENABLING: ships only within
   Sai's §0 ruling on the residual.
C2 install.sh fallback: `uv pip install` is dead on uv 0.12.5 ("legacy interface"; on main before #71 too).
   Replace the silent fallback with a visible, failing re-run of `uv sync` (raise, no silent fallback). Prove the
   old line fails and the new one prints the cause; shellcheck/bash -n; PR. GO given 2026-12-19 ("AGREED Go").
C3 session-id record: in this session `$CLAUDE_CODE_SESSION_ID` == the transcript id (d2b27b1f-…), which is
   what the hook payload's `session_id` carries and `capture_hook.py:97` records. Record as evidence (one
   session, not a proof for every launch mode) in the guide's J-38 note; usage_genres re-run (guide edit).
Stretch (only after C1-C3 are BUILT):
S1' T3 reach measurement (no model): run error_a + usage refusals through TDR-002's D3 scope fence; report how
   many claims the paraphrase tier could ever reach. Sizes Sai's labelling job (~150 pairs). Prose PR.
S2' uncited:heading (172): measure which are honest (a heading that asserts nothing) vs claim-bearing; report
   only, no verifier change (PASS-enabling).
Re-derive when done: next refusal bucket above, ranked by honest cost, report-only unless refusal-only.

## §3 Executor ladder
Build = Codex (`codex exec -s workspace-write -m gpt-6.1-terra`, stdin /dev/null, harness-tracked), one worktree
per item; exit classified OK / EXHAUSTED / UNAUTHENTICATED / FAILED. Codex has no network: the main loop adds
dependencies. Briefs say which CLAUDE.md rules are the orchestrator's (D-159 adversary, merges) and "if the spec
conflicts with the repo, STOP and say where; otherwise do not ask, record and finish". Never append an old brief.
S1 fallback (if AGREED): no diff at 45 min ⇒ an Opus build subagent in its own worktree takes S1.
Adversary on every verifier change = Claude Opus subagent (not the builder). Reports = Sonnet. Main loop gates
first-hand; reports are testimony, diff + fresh run are evidence.

## §4 Gates
`&&`-chained; `cmd > out 2>&1; echo $?`; stage by explicit path; assert `git branch --show-current` before every
commit; never push to main; never merge. Bar: suite green, gold unchanged, Error-B not higher in any class of
any corpus, Error-A movement stated, proven red, adversary 0 blockers, guide edits re-run usage_genres.
"CI green" = this gate first-hand (no CI workflows in the repo).

## §5 Breaker
Two cycles unchanged diff + nothing in flight ⇒ halt, name the class, teardown, disarm. Two same-class failures
on a lane ⇒ halt that lane (a changed environment may justify one retry, recorded).

## §6 Teardown BEFORE disarm (disk)
Remove every ai-ovn1219-* worktree once pushed; scratch emptied after copying <1 MB evidence to
Agent-Assure/reports/ovn-1219-evidence/; Codex temp dirs; any model/cache download. Datasets >5 MB worth
keeping → Google Drive (Agent-Assure/overnight-2026-12-19/). Record `du -sh ~/vibe-coding/Agents` and `df -h /`
before/after (start: 3.6G; 590Gi free). Codex logs: list, do not delete.

## Park list
install.sh beyond C2's fallback line; hook registration; SOUL.md; gold labels; #69; deleting Codex logs;
GCP use or spend; ~/.claude writes except memory; anything outward; any merge; TDR-002 Q3 / Error-B bound;
building T3.

## §2-A (verbatim) REVERSIBILITY · COST OF DELAY vs ERROR inverts at night · FMEA DETECTABILITY (name the
sibling) · GOODHART. §2-B/§2-C: the standing order text (Theory of constraints, JTBD, durable asset, unit
economics, asymmetry of error cost, sunk cost, Conway, critical path, close-after-open, option value,
reachability, delivery≠consumption, calibration, competence boundary, degradation) — re-read before any
consequential decision.
