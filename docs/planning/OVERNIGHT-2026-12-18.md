# OVERNIGHT 2026-12-18 — instrument (OVN-1218; how to DERIVE work each cycle)

GOAL: by morning a writer gets "N percent" claims through and a buyer's PASS truly means "retrieved this
session" (both live on main), and the gate reads Markdown the way the reader sees it (R1 render-first) as a
reviewed PR, with the paraphrase tier (Phase 2b) designed to the point of a go/no-go.

Status: AGREED by Sai 2026-12-18 (D-172). Hard stop 03:00 IST 2026-12-19. Budget 10M Claude new tokens (output +
cache creation, each message counted once by message id), ceiling 12M; Codex measured separately. Tick 20 min.
MERGE RULE (template 2026-12-18): never merge; PRs only; Sai's explicit GO per PR. GO given 2026-12-18 ("all
approved as recommended") for: #68 (merge) and #63 (merge after the one-line install.sh session-id fix). #69 held.
Docs branch: overnight-2026-12-18 (worktree ~/vibe-coding/Agents/ai-overnight-1218).
Build branch per item: ovn-1218-<id>, worktree ~/vibe-coding/Agents/ai-ovn1218-<id>.
Scratch: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1218.

## STOP RULE
Disarm at: hard stop · budget ceiling · breaker · diff zero. Empty queue is NOT a stop: re-derive (§2 last line).
At 80% budget start nothing new. No verifier change STARTS after 02:00. Times from `TZ=Asia/Kolkata date`.
Long work runs as harness-tracked background tasks (never detached `( … &)`: OVN-1212 lost two Codex runs that way).

## §1 Each cycle, derive state (code first)
1. CronList shows one OVN-1218 job.
2. `git fetch -q && git log --oneline origin/main -5`; `gh pr list --state open`.
3. `git worktree list`; in-flight tasks and agents (a completion notice is truth).
4. Gate (scratch gate.sh, carried from OVN-1212): suite, gold md5 6215b526d03147295b003d7ccb0d171f, five corpora
   (error_b_corpus, _v2, _v3, error_a_corpus, usage_genres), proven-red file against origin/main; results restored.
5. DIFF = §2 rows neither BUILT (gated green, committed, PR open; merged for M1/M2) nor OWNED BY A NAMED HUMAN.

Baseline main 187c1dc (code identical to 1e02f20): suite 1918/2/95; v1 0/280; v2 0/269; v3 395/510;
error_a 2044/3990 PASS 5; usage 51/171 PASS 4. Open PRs: #63, #68, #69 (drafts).

## §2 Queue
M1 #68 "N percent": merge main in; full gate on the merged tree; merge with GO; origin/main^{tree} == tested.
M2 #63 J-38: install.sh prints `--session-id "${CLAUDE_CODE_SESSION_ID}"` instead of the first-line snippet
   (GO for that one change only); merge main in (after M1); gate; Sonnet review of the install.sh diff; merge; tree match.
M3 R1 render-first (markdown-it-py + mdurl, MIT; approved D-159): re-measure which R1 families still certify on
   main; build the render step so the gate reads rendered text; fail-closed relative to main OR every verdict
   change listed; Opus adversary; PR (no merge).
M4 Phase 2b paraphrase tier: TDR (ADR-024 template) from PHASE2-SEQUENCING.md + ADR-004: model, CPU cost,
   how it can lift Error-A without creating an unearned PASS (resolve the "never creates a PASS" wording),
   calibration plan, disk. No model download tonight. Prose PR.
Stretch: S1 ordered-list markers read structurally via R1 (the 390-claim lever; pass-widening, AGREED-only);
   S2 fail-closed open tripwires (zero-width list marker; "a half thousand"; "score").
Re-derive when done: next open Class T row in R45-R46-CLASSIFICATION.md, or U1's ranking, by user need.

## §3 Executor ladder
Build = Codex (`codex exec -s workspace-write -m gpt-6.1-terra`, stdin /dev/null, harness-tracked), one worktree
per item; exit classified OK / EXHAUSTED / UNAUTHENTICATED / FAILED. Codex cannot commit; the main loop reviews the
diff, runs gates first-hand, commits by explicit path. Refuted twice on one item ⇒ the main loop takes it.
Adversary on every verifier change = Claude Opus subagent (never the builder's model). M4 drafting = Sonnet,
reviewed by the main loop. Agent and Codex reports are testimony; diff + fresh run are evidence.

## §4 Gates
`&&`-chained; `cmd > out 2>&1; echo $?`; stage by explicit path; assert `git branch --show-current` before every
commit; never push to main; merge only #68/#63 (GO) with `gh pr merge --merge`, then tree match. Bar: suite green,
gold unchanged, Error-B not higher in any class of any corpus, Error-A movement stated, proven red, adversary
0 blockers, guide edits re-run usage_genres. "CI green" = this gate first-hand (no CI workflows in the repo).

## §5 Breaker
Two cycles unchanged diff + nothing in flight ⇒ halt, name the class, teardown, disarm. Two same-class failures
on a lane ⇒ halt that lane (a changed environment may justify one retry, recorded).

## §6 Teardown BEFORE disarm (disk)
Remove every ai-ovn1218-* worktree once pushed; merged branches deleted local+remote; scratch emptied after
copying <1 MB evidence to Agent-Assure/reports/ovn-1218-evidence/; Codex temp dirs; any model/cache download.
Datasets >5 MB worth keeping → Google Drive (Agent-Assure/overnight-2026-12-18/). Record `du -sh
~/vibe-coding/Agents` and `df -h /` before/after (start: 3.6G; 576Gi free). Codex logs: list, do not delete.

## Park list
install.sh beyond the one approved line; hook registration; SOUL.md; gold labels; #69; deleting Codex logs;
GCP use or spend; ~/.claude writes except memory; anything outward; any merge without Sai's GO.

## §2-A (verbatim) REVERSIBILITY · COST OF DELAY vs ERROR inverts at night · FMEA DETECTABILITY (name the
sibling) · GOODHART. §2-B/§2-C: the standing order text (Theory of constraints, JTBD, durable asset, unit
economics, asymmetry of error cost, sunk cost, Conway, critical path, close-after-open, option value,
reachability, delivery≠consumption, calibration, competence boundary, degradation) — re-read before any
consequential decision.
