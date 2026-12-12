# OVERNIGHT 2026-12-12 — instrument (OVN-1212; how to DERIVE work each cycle)

GOAL (v2, Sai 21:28): by morning a writer checking an AI draft gets more honest work through, and learns why the
rest was refused; a buyer relying on PASS sees the "retrieved this session" gap designed and ready for review,
and every number in the tester guide is current. Ordered by what the end user and the customer need.

Status: AGREED v2 by Sai 2026-12-12 (D-160; v1 D-159 superseded). Cron d833457c (ticks :07/:27/:47, 21:00-02:59)
+ final one-shot c8b06292 at 02:41. HARD STOP 03:00 IST 2026-12-13 (close finished by 02:55). Budget 10M Claude new
tokens (Sai approved; output + cache creation, each message counted once by message id), ceiling 12M; Codex
measured separately. Tick 20 min. Merge authority: Sai, 2026-12-12: "Merge all pending PRs if CI is green and due
diligence is done" (0 open PRs at §0; it covers PRs this run opens, under §4).
Docs branch: overnight-2026-12-12 (worktree ~/vibe-coding/Agents/ai-overnight-1212).
Build branch per item: ovn-1212-<id>, worktree ~/vibe-coding/Agents/ai-ovn1212-<id>.
Scratch: /private/tmp/claude-501/-Users-saisumanth/d2b27b1f-f3bd-4dea-8c6a-e58508ad626d/scratchpad/ovn1212.

## STOP RULE
Disarm ONLY at: hard stop · budget ceiling · circuit breaker. An empty queue is NOT a stop: re-derive from §2
and log the derivation. At 50% budget log position; at 80% start nothing new. No verifier change STARTS after
02:00 (build + gate + adversary takes ~45 min). Times come from `TZ=Asia/Kolkata date` or git.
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

## §2 Queue v2 (in order; each row's DONE is stated; rulings rows act only as Sai AGREED them, D-159)
U1 Why honest claims fail (measure only): rank refusal reasons for honest claims in error_a_corpus and
   usage_genres on main, with counts and 3 verbatim examples each; include #53's figure/bare-name bullets under
   a naming heading. DONE = findings file in evidence + a ranked table in the report.
U2 C2 "N percent" (pass-widening, AGREED): re-measure on main (gain, attacks); build only if the gain holds;
   D-100 bar + Error-B unchanged on every corpus + Opus adversary aimed at percent fabrications finds 0.
   DONE = merged, or not built with the measured reason.
U3 First-run smoke test: fresh clone into scratch, `uv sync`, then ALPHA-TESTER-GUIDE.md's own steps on its
   sample draft; every step that breaks or reads wrong is recorded and fixed in the guide (prose). install.sh is
   run only inside the scratch clone and never edited. DONE = steps table (step, command, result) + guide PR.
C1 J-38 "retrieved this session" (customer trust; Escalation #4, hook): TDR + PR limiting grounding to the
   current session's records, left OPEN for Sai, never merged. DONE = PR open, proven red, suite green.
C2 Rulings recorded (D-159) + tester-guide figures refreshed to main (prose only). m_grp_bound pinned honest
   (test change); CLAUDE.md Escalation #1 reading marked ratified with its proof condition; C1u, hedge-window,
   D-102 row 2 recorded NO; run-2026-11-01-bc tagged archive/run-2026-11-01-bc and the branch deleted.
   DONE = docs/tests PR merged.
Stretch (only once U1-C2 are DONE or BLOCKED), picked by U1's ranking: the largest honest-refusal reason whose
   fix is fail-closed or already AGREED; then M1's two shapes most likely in real drafts (blockquoted list item;
   source with its own bare-name line), fail-closed, D-100 bar. The other M1 shapes stay strict xfails.
Re-derive when all are DONE or BLOCKED: next row of U1's ranking.

## §3 Executor ladder
Build = Codex (`codex exec -s workspace-write`, model checked against `codex --help` before the first
dispatch), one worktree per item, brief in <scratch>/<id>/brief.md (quoted heredoc). Codex cannot commit in
its sandbox; the main loop reviews the diff and commits by explicit path. If Codex fails the same item twice
with the same class, a Claude Opus builder takes it (Sai's AGREED to this ladder is the OK the Codex rule
needs). Adversary on every verifier change = a Claude Opus subagent, never the builder's model. Fully
specified measurement runs (U1, U3) = Sonnet/Haiku. Main loop: briefs, gates first-hand, diff review, merges.
Agent and Codex output is testimony; the diff + a fresh first-hand test run are the evidence.

## §4 Gates (D-100 for any merge)
`&&`-chained; `cmd > out 2>&1; echo $?`; stage by explicit path; assert `git branch --show-current` before
every commit; never push to main; merge with `gh pr merge --merge`; after merge
`git rev-parse origin/main^{tree}` == the tested tree. Bar: suite green on the merged tree; gold md5 unchanged;
Error-B not higher in any class of any corpus; Error-A movement stated; every fix proven red; adversary 0
blockers. A change to docs/ALPHA-TESTER-GUIDE.md re-runs usage_genres before merge (it is a source for 3 drafts).
"CI green" here = this suite run first-hand (the repo has no CI: no .github/workflows, verified at §0;
`gh pr list` empty, no workflow gating Agent-Assure). Prose-only PRs merge on their own green commit.
Anything that lets more claims pass than main is NOT merged unless Sai AGREED that row (U2 "N percent"; R1 render-first if U1 ranks it).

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
