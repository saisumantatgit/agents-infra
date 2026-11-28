# OVERNIGHT 2026-11-28 — instrument (OVN-1128; how to DERIVE work each cycle)

GOAL: by morning, the two fixes built in OVN-1122 (number misreadings, claims assembled from draft structure)
protect every draft on main, not on a branch, and every open PR is either merged or closed with its reason,
so an alpha tester's PASS keeps the "traceable" promise as written, measured on our corpora.

Status: AGREED by Sai 2026-11-28 22:49 IST (D-151); cron 5f1ec84e. Hard stop 01:30 IST 2026-11-29. Budget 10M
Claude new tokens (Sai: "Budget 10M"; output + cache creation, each message counted once by message id),
ceiling 12M. Tick 20 min. Executor: Claude Code agents ONLY, no Codex (Sai, 2026-11-28: "No Codex models
tonight"). Merge authority: Sai, 2026-11-28: "Merge all PRs" — scoped by §2 (what is merged, what is closed).
Branch for docs: overnight-2026-11-28 (worktree ~/vibe-coding/Agents/ai-overnight-1128).
Branch per build item: ovn-1128-<id>, each in its own worktree ~/vibe-coding/Agents/ai-ovn1128-<id>.

## STOP RULE
Disarm ONLY at: hard stop · budget ceiling · circuit breaker · diff zero. An empty queue is NOT a stop:
re-derive from §2 and log the derivation. At 50% budget log position; at 80% stop starting new items.
Times come from `TZ=Asia/Kolkata date` or git, never estimated.
The main loop never blocks in a long foreground wait (OVN-1122 lost ~1 h when three ticks queued behind a
busy turn): builders and adversaries run as background agents; the turn ends; the notification resumes it.

## §1 Each cycle, derive state (code first)
1. Duplicate check: CronList shows one OVN-1128 job; no other session runs an OVN-1128 tick.
2. `git -C ~/vibe-coding/Agents/agents-infra fetch -q && git log --oneline origin/main -5`; `gh pr list --state open`.
3. `git worktree list`; in-flight agents (a completion notice is truth; in flight until it arrives).
4. On main (or the candidate merged tree), from `Agent-Assure/`: `uv run pytest -q > out 2>&1; echo $?`;
   `md5 -q calibration/labels-v2.csv` == 6215b526d03147295b003d7ccb0d171f; corpus runners for
   error_b_corpus, error_b_corpus_v2, error_b_corpus_v3, error_a_corpus, usage_genres
   (`uv run python tests/<corpus>/run.py --base $PWD`; ASSURE_EVIDENCE_STORE paths absolute, under scratch).
5. DIFF = §2 rows neither DONE (merged + tree verified, or closed with reason) nor OWNED BY A NAMED HUMAN with
   the reason. Recompute it; never quote last cycle's number.

Baselines on main 3898bcf (code tree identical to 5e47ebf: `git diff --stat 5e47ebf 3898bcf -- Agent-Assure/
scripts Agent-Assure/tests Agent-Assure/calibration` is empty), measured 2026-11-21: suite 1585 passed /
2 skipped / 88 xfailed; v1 0/280 certified; v2 0/269; v3 490/510; Error-A PASS 5 / NW 156 / FAIL 175,
grounded 2044/3990. Branch figures (OVN-1122, first-hand): #54 v3 435/510; #53 v3 450/510; both leave v1, v2,
Error-A and usage results byte-identical to main. `git merge-tree` #54+#53: clean (tree 6a03a2d).

## §2 Queue (in order; each item's DONE is stated)
M1 Merge #54 (C2 figures) — rebase-free merge commit; then gate the merged main tree first-hand.
   DONE = merged; origin/main^{tree} == tested tree; suite green; corpus figures equal the #54 branch figures.
M2 #53 (C1 compose) — mark ready; merge main into the branch; ONE combined gate on main+#54+#53:
   suite green; gold md5; v1/v2/Error-A/usage byte-identical to main; v3 certified ≤ 435 and families
   f3/f7/f8/n7-n10 at 0; one Opus adversary on the COMBINED tree, blocker bar = nothing main refuses passes.
   DONE = merged + tree verified. Known disclosed cost (D-148): bare-name lists under a topic heading, and the
   v3 f3 "Carriers" control, become NEEDS_WORK — accepted by Sai's "Merge all PRs".
M3 #44 (tester guide, 7 lines of prose) — prose-only: merges on its own green; tree verified.
M4 #51 replaced — build the rework #51's own record asks for: a heading E2-lite cannot align is REFUSED
   (scored as an ungrounded claim), never raised as an exception that kills the report; no flag parameter;
   CEILING notes kept. Proven red; D-100 bar; adversary 0 blockers; merged. #51 then closed as superseded,
   with a link. If not adversary-clean by 01:00, the new PR stays open and #51 stays open.
M5 Close #45 and #48 as superseded (comment names the PR that replaced each and the measured cost that kept
   it out). Only on Sai's AGREED to this row (it was on the park list as "closing #45/#48/#51").
Stretch (only once M1-M3 are DONE):
S1 C2 follow-up — the three evasions the OVN-1122 round-3 adversary found that main shares: "-dated" dates
   ("03/04/2023-dated"), currency-marked ranges ("£40-£50", "€40–€50"), lakh/crore ("two lakh", "five crore";
   arithmetic definitions 1 lakh = 100,000, 1 crore = 10,000,000 — not an SME fact). Fail-closed; same bar;
   merged if adversary-clean before 01:15, else PR left open.
S2 C1 tripwires — paragraph and blockquote bare-name shapes, inner-suffix names: strict-xfail tripwires +
   findings; fixes only if adversary-clean before 01:15.
Re-derive when all are DONE or BLOCKED: open Class T rows in R45-R46-CLASSIFICATION.md ranked by error cost.

## §3 Executor ladder and the cycle
Build = Claude Opus subagent, one per item, its own ai-ovn1128-<id> worktree, written brief in
<scratch>/ovn1128/<id>/brief.md (Opus: multi-file TDD on the moat, where a miss ships). Every brief says:
"if the spec conflicts with the repo, STOP and say where." Builder writes its findings file at start, then fills.
Adversary on every verifier change = a DIFFERENT Opus subagent, never the builder. Fully specified
measurement runs = Haiku. Main loop: briefs, merges, gates first-hand, diff review, commits by explicit path.
Agent output is testimony; the diff + a fresh first-hand test run are the evidence.
Same terminal failure class twice on one item ⇒ escalate once, else BLOCKED with the class named, move on.

## §4 Gates (D-100 for any merge)
`&&`-chained; `cmd > out 2>&1; echo $?`; stage by explicit path; assert `git branch --show-current` before
every commit; never push to main; merge through `gh pr merge --merge`; after merge
`git rev-parse origin/main^{tree}` == the tested tree. Merge bar: suite green on the merged tree; gold md5
unchanged; Error-B not higher in any class of any corpus; Error-A movement stated; every fix proven red;
adversary 0 blockers. Anything that lets more claims pass than main is NOT merged.

## §5 Breaker
Two consecutive cycles with unchanged diff and nothing in flight ⇒ halt, name the class, teardown, disarm.
Two consecutive failures of the same terminal class ⇒ halt that lane, name the class.

## §6 Teardown BEFORE disarm (disk)
Remove every ~/vibe-coding/Agents/ai-ovn1128-* worktree once its branch is merged or pushed, and any
agent-created worktree under .claude/worktrees; ai-overnight-1128 after its PR merges. Delete merged local and
remote branches (including ovn-1122-c1/c2 after their merges); `git worktree prune`; .venv dirs go with their
worktrees; probe stores under scratch only; copy evidence (<1 MB text) into
Agent-Assure/reports/ovn-1128-evidence/, then empty <scratch>/ovn1128/. Any dataset over 5 MB that need not
live locally goes to Google Drive (Agent-Assure/overnight-2026-11-28/), link in the morning report.
`du -sh ~/vibe-coding/Agents` and `df -h /` before and after, recorded (start: 3.6G; 675Gi free).

## Park list
Escalation #1 pass-widening (C2 "N percent", hedge window, D-102 rows, allow-list additions); R1 render-first
(new dependency); Error-B T-only reporting change; gold labels (incl. relabelling the v3 "Carriers" control);
install.sh; hooks (D8 capture provenance — #48's contrary-evidence half); SOUL.md; ~/.claude writes except the
memory directory; deleting Codex session logs; anything outward.

## §2-A (apply verbatim) REVERSIBILITY; COST OF DELAY vs ERROR inverts at night; FMEA DETECTABILITY (name the
sibling); GOODHART (a corpus is an instrument, not the goal). §2-B and §2-C: the standing order text, re-read
before any consequential decision.
