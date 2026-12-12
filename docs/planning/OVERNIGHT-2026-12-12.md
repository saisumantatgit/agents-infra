# OVERNIGHT 2026-12-12 — instrument (OVN-1212; how to DERIVE work each cycle)

GOAL: by morning, the rulings that have waited on Sai since 15-29 Nov are decided and carried out, and the six
fabrication shapes we know still pass on main are refused, so an alpha tester's PASS covers more of what we
know about and an honest draft is refused for fewer reasons we have already judged wrong.

Status: AGREED by Sai 2026-12-12 ~21:25 IST ("AGREED Approved 10 million budget", D-159); cron ec5b56c0 + final one-shot 468f9470. Hard stop 06:15 IST 2026-12-13. Budget: 10M (Sai approved) Claude new tokens
(output + cache creation, each message counted once by message id), ceiling 12M; Codex measured separately.
Tick 20 min. Merge authority: Sai, 2026-12-12: "Merge all pending PRs if CI is green and due diligence is
done" (at §0 time there were 0 open PRs; it applies to PRs this run opens, under §4).
Docs branch: overnight-2026-12-12 (worktree ~/vibe-coding/Agents/ai-overnight-1212).
Build branch per item: ovn-1212-<id>, worktree ~/vibe-coding/Agents/ai-ovn1212-<id>.
Scratch: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212.

## STOP RULE
Disarm ONLY at: hard stop · budget ceiling · circuit breaker. An empty queue is NOT a stop: re-derive from §2
and log the derivation. At 50% budget log position; at 80% start nothing new. No verifier change STARTS after
05:15 (build + gate + adversary takes ~45 min). Times come from `TZ=Asia/Kolkata date` or git.
The main loop never blocks in a long foreground wait: builders and adversaries run in the background.

## §1 Each cycle, derive state (code first)
1. Duplicate check: CronList shows one OVN-1212 job.
2. `git fetch -q && git log --oneline origin/main -5`; `gh pr list --state open`.
3. `git worktree list`; in-flight agents and Codex runs (a completion notice is truth).
4. On main or the candidate merged tree, from `Agent-Assure/`: `uv run pytest -q > out 2>&1; echo $?`;
   `md5 -q calibration/labels-v2.csv` == 6215b526d03147295b003d7ccb0d171f; corpus runners error_b_corpus,
   error_b_corpus_v2, error_b_corpus_v3, error_a_corpus, usage_genres (`uv run python tests/<c>/run.py
   --base $PWD`; ASSURE_EVIDENCE_STORE absolute, under scratch; restore results.json from HEAD after).
5. DIFF = §2 rows neither DONE nor OWNED BY A NAMED HUMAN with the reason. Recompute; never quote last cycle.

Baseline, main 572aa4a, measured 2026-12-12 21:15 IST: suite 1850 passed / 2 skipped / 97 xfailed; gold md5
unchanged; (corpus figures as recorded at OVN-1128 close on the same tree: v1 0/280, v2 0/269, v3 395/510,
Error-A PASS 5 / NW 156 / FAIL 175, grounded 2044/3990). Open PRs: 0.

## §2 Queue (each row's DONE is stated; rulings rows act only as Sai AGREED them in §0)
M1 Fail-closed: refuse the five open fabrication tripwires in tests/red_team_moat/
   test_moat_ovn1128_open_tripwires.py other than m_grp_bound (zero-width list marker; blockquoted list item
   x2; a source carrying its own bare-name line; 'two and a half thousand'; 'two score'). Each tripwire's
   CEILING names its upgrade path; follow it. DONE = strict xfail removed and passing; D-100 bar; merged.
   Any shape not adversary-clean by 05:15 stays an xfail; the rest merge.
M2 Rulings carried out (only those AGREED): m_grp_bound pinned as honest; Error-B reported for Class T
   with Class S disclosed; Escalation #1 reading written into CLAUDE.md as ratified; C1u and hedge-window
   recorded NO; branch run-2026-11-01-bc tagged archive/ and deleted. DONE = register rows + docs PR merged.
M3 C2 "N percent" (pass-widening, AGREED-only): re-measure on main 572aa4a first (gain, attacks); build only
   if the gain still holds; D-100 bar with one addition: Error-B unchanged on every corpus AND an Opus
   adversary aimed at percent fabrications finds 0. DONE = merged, or not built with the measured reason.
M4 #53 honest-cost measurement (no build): how many honest claims in error_a_corpus and usage_genres are
   figure or bare-name bullets under a naming heading; output a findings file. DONE = numbers in the report.
Stretch (only once M1-M4 are DONE or BLOCKED):
S1 R1 render-first (markdown-it-py + mdurl, MIT; AGREED-only). First re-measure which of the six R1 families
   still pass on main after #53/#57/#58; build only against the live ones. PR opened; merged only on the
   full §4 bar before 05:15, else left open for Sai.
S2 J-38 cross-session store (Escalation #4, hook change): a TDR + a PR left OPEN for Sai, never merged.
Re-derive when all are DONE or BLOCKED: open Class T rows in R45-R46-CLASSIFICATION.md, ranked by error cost.

## §3 Executor ladder
Build = Codex (`codex exec -s workspace-write`, model checked against `codex --help` before the first
dispatch), one worktree per item, brief in <scratch>/<id>/brief.md (quoted heredoc). Codex cannot commit in
its sandbox; the main loop reviews the diff and commits by explicit path. If Codex fails the same item twice
with the same class, a Claude Opus builder takes it (Sai's AGREED to this ladder is the OK the Codex rule
needs). Adversary on every verifier change = a Claude Opus subagent, never the builder's model. Fully
specified measurement runs (M4) = Sonnet/Haiku. Main loop: briefs, gates first-hand, diff review, merges.
Agent and Codex output is testimony; the diff + a fresh first-hand test run are the evidence.

## §4 Gates (D-100 for any merge)
`&&`-chained; `cmd > out 2>&1; echo $?`; stage by explicit path; assert `git branch --show-current` before
every commit; never push to main; merge with `gh pr merge --merge`; after merge
`git rev-parse origin/main^{tree}` == the tested tree. Bar: suite green on the merged tree; gold md5 unchanged;
Error-B not higher in any class of any corpus; Error-A movement stated; every fix proven red; adversary 0
blockers. "CI green" here = this suite run first-hand (the repo has no CI: no .github/workflows, verified at §0;
`gh pr list` empty, no workflow gating Agent-Assure). Prose-only PRs merge on their own green commit.
Anything that lets more claims pass than main is NOT merged unless Sai AGREED that row (M3, S1).

## §5 Breaker
Two cycles with unchanged diff and nothing in flight ⇒ halt, name the class, teardown, disarm.
Two consecutive failures of the same terminal class on one lane ⇒ halt that lane, name the class.

## §6 Teardown BEFORE disarm (disk)
Remove every ai-ovn1212-* worktree once its branch is merged or pushed, and ai-overnight-1212 after its PR
merges; delete merged branches local + remote; `git worktree prune`. Evidence (<1 MB text) to
Agent-Assure/reports/ovn-1212-evidence/, then empty the scratch dir. Anything over 5 MB that must be kept and
need not be local goes to Google Drive (Agent-Assure/overnight-2026-12-12/), link in the report.
Codex session logs written tonight: list path + size in the report for Sai (deleting them is parked).
Record `du -sh ~/vibe-coding/Agents` and `df -h /` before and after (start: 3.6G; 573Gi free).

## Park list
Gold labels (labels-v2.csv); install.sh; hook registration; SOUL.md; ~/.claude writes except memory;
deleting Codex session logs; any GCP use or spend; anything outward (release, listing). Rulings Sai did not
AGREE in §0 stay parked.

## §2-A (apply verbatim) REVERSIBILITY; COST OF DELAY vs ERROR inverts at night; FMEA DETECTABILITY (name the
sibling); GOODHART (a corpus is an instrument, not the goal). §2-B / §2-C: the standing order text and Sai's
framework list (First Principles, Inversion, Via negativa, Second-order, Opportunity cost, Expected value /
base rates, Regret minimisation, Occam/MVP, Chesterton's fence, Swiss cheese, Goodhart, Cynefin, 3-hats,
10-10-10, Pareto, STPA, FMEA detectability, Munger inversion, TRIZ, Wardley, JTBD, Pre-mortem, MTTD/MTTR,
SRE page/ticket/log) — re-read before any consequential decision.
