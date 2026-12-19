# OVN-1218 progress (Agent-Assure; instrument docs/planning/OVERNIGHT-2026-12-18.md)

| Time (IST) | Event | Diff | New tokens (measure) | Agents | Frameworks |
|---|---|---|---|---|---|
| 23:05 | §0: main 187c1dc unchanged since OVN-1212 close; open PRs #63 #68 #69; Sai GO on #68 and #63 (+install.sh line). Instrument drafted; awaiting AGREED. Disk: Agents 3.6G, 576Gi free. | M1-M4 | not yet measured | 0 | First principles, Hamming |
| 23:03 | ARMED (D-172). M1 starts now. | M1-M4 | not yet measured | 0 | Reversibility |
| 23:07 | M3 Codex stop at install.sh (correct); decided D-173 and re-dispatched. M1 gate running. M4 draft running. Own slip: a stray 'cat >>' with no input hung a command for 2 min (stopped; empty file removed). | M1-M4 | next tick | Codex M3, Sonnet M4 | Fail loud, reversibility |
| 23:11 | M1 DONE: #68 merged, tree match (D-174). M4 DONE: TDR-002 on the record branch. M2: install.sh line + guide A-5-01 committed 8f9708a; gate + Sonnet review running. M3: R1 Codex running. | M2, M3 | next tick | Codex M3; Sonnet M2 review | Reversibility, Calibration (TDR marks every unverified fact) |
| 23:16 | M2 gate: suite 2040/2/151 green, red 11 on main, gold unchanged, corpora running. M3: dependency committed 717518b; design simplified (D-175), Codex round running. | M2, M3 | next tick | Codex M3 | Via negativa (drop the block-to-claim mapping), Occam |
| 23:17 | M2 DONE: #63 merged, tree match (D-176). M1+M2 worktrees removed. M3 Codex round running. | M3 | next tick | Codex M3 | Reversibility |
| 23:18 | M3 Codex round with D-177; S2 dispatched (Codex). | M3, S2 | next tick | 2 Codex | Goodhart, opportunity cost |
| 23:19 | Tick. main 73b53c9 (#68, #63 merged). Open: #69 (Sai). In flight: M3 R1 (Codex), S2 (Codex). Diff: M3, S1 (after M3), S2. | M3, S1, S2 | 0.82M new (output 0.051M + cache creation 0.769M; 78 messages; from 23:00) of 10M | 2 Codex | Critical path (S1 waits on M3) |
| 23:35 | M3 R1 built (Codex) and reviewed: refusal-only on numerator verdicts; 4 hidden shapes closed, 3 visible-marker shapes tripwired; v3 certified 395->375 (Codex run); error_a 2044 unchanged. Main loop: merged main 73b53c9 in (clean), shared one parser instance (per-line construction looked like the 35s->60s slowdown). Gate + Opus adversary running. S2 Codex re-dispatched (it had stopped believing the D-159 adversary was its job). | M3, S2, S1 | next tick | Codex S2, Opus M3 adv | Swiss cheese, unit economics (timing) |
| 23:36 | Tick. main 73b53c9. R1 gate running (4 attacks red on main, first-hand); R1 adversary running; S2 Codex running. | M3, S1, S2 | 0.92M new (output 0.062M + cache creation 0.855M; 103 messages; from 23:00) of 10M | Opus M3 adv, Codex S2 | - |
| 23:46 | R1 r1 0 blockers -> union fix (ec70a5a), r2 running. S2 gating + adversary. S1 dispatched. | M3, S1, S2 | next tick | Opus R1 r2, Opus S2, Codex S1 | Via negativa reversed: union can only add refusals; Pareto (S1 = 390-claim lever) |
| 23:58 | R1 PR #71 open. S2 round 2 (main loop) + gate + adversary running. S1 Codex running. | S1, S2 | next tick | Opus S2 r2, Codex S1 | Via negativa (dead rescue removed), calibration (a test that passes pre-fix proves nothing) |
| 00:04 | S2 PR #72 open for Sai: gate on 224560d green (25 red on main; suite 2080/2/149; gold unchanged; corpora identical to main); adversary 2 rounds 0 blockers; known honest loss recorded. Remaining: S1 (Codex). | S1 | next tick | Codex S1 | - |
| 00:17 | Tick work: guide + CLAUDE.md J-38 gotcha updated on the record branch (usage re-run unchanged). S1 Codex running. | S1 | 1.25M new (output 0.159M + cache creation 1.094M; 215 messages; from 23:00) of 10M | Codex S1 | Reachability (the next reader opens CLAUDE.md) |
| 00:36 | Tick. S1 Codex alive (events growing, 112). No other diff rows open; nothing else to start that finishes before the 02:00 build cutoff besides S1's gate and adversary. | S1 | ~1.3M new (last measured 1.25M) of 10M | Codex S1 | Option value of waiting (named event: S1 completion notice) |
| 00:56 | Tick. S1 Codex alive (149 events, still reading code). Plan: if S1 lands by ~01:20, gate + adversary fit before the 02:41 close; otherwise S1 goes to the morning list as an unfinished branch with its findings. | S1 | 1.26M new (output 0.162M + cache creation 1.101M; 224 messages; from 23:00) of 10M | Codex S1 | Critical path, degradation (stop starting at 02:00) |
| 01:16 | S1 stopped (D-180); morning list. No other open rows. Close begins: teardown, morning report, record PR. | 0 | next | - | Degradation, sunk cost |

## MORNING REPORT (OVN-1218, written 2026-12-19 ~01:25 IST; closed early, before the 03:00 stop)

**Verdict:** both approved merges are live on main (73b53c9): "N percent" and "retrieved this session". R1 and S2 wait as reviewed PRs, the paraphrase tier has a staged-GO design, and S1 did not finish.

### 1. DONE (each with its proof)
| Item | Result | Proof (first-hand) |
|---|---|---|
| M1 #68 "N percent" | merged 722fb4d (your GO) | tree 6574bc5 = gated tree; 43 red on main; suite 2029/2/151; error_a grounded 2044→2113, honest PASS 5→8; v3 certified 395→380 (D-174) |
| M2 #63 "retrieved this session" + install.sh line | merged 73b53c9 (your GO) | tree 1245778 = gated tree; 11 red on main; suite 2040/2/151; corpora identical to main; Sonnet review of install.sh: 0 blockers (D-176) |
| M3 R1 render-first | PR #71 for you | 6 red on main; suite 2078/2/154; v3 certified 380→360; honest corpora unchanged; Opus adversary 2 rounds, 0 blockers |
| M4 paraphrase tier design | TDR-002 in the record PR | conditional GO, staged; every unverified fact marked |
| S2 three false-PASS shapes | PR #72 for you | 25 red on main; suite 2080/2/149; corpora identical to main; Opus adversary 2 rounds, 0 blockers |
| Guide and CLAUDE.md | in the record PR | guide notes #68; CLAUDE.md J-38 states the enforced scope; usage re-run unchanged |

Main 73b53c9, measured: suite 2040/2/151; gold md5 6215b526 unchanged; v1 0/280; v2 0/269; v3 380/510; error_a 2113/3990, PASS 8; usage 51/171, PASS 4.

### 2. NOT DONE, and waiting on you (each with my recommendation)
- **#71 R1: MERGE after a one-line install.sh fix.** install.sh:36's fallback installs only syntok and pyyaml; add `markdown-it-py==4.3.0 mdurl==0.1.2`. Without it, the gate fails loudly at import on that path; it never silently skips. Costs: about +24% CPU, and honest `<br>` or generic types (`List<String>`) are refused (none in the corpora).
- **#72 S2: MERGE.** It refuses three fabrication shapes. One known honest loss: a near-copy of "two and a half thousand" that is cut by the claim splitter (strict xfail).
- **TDR-002 paraphrase tier: rule on Q1.** May the tier lift a refused claim to grounded (which can create a PASS), or only add a diagnostic? My recommendation is lift, default off, behind about 150 pairs you label. CLAUDE.md's "never creates a PASS" sentence is stale either way.
- **S1 list markers (stopped, D-180):** not built. Next step: recover C1's 12 attacks from reports/ERROR-A-RULING-PACK-2026-11-15.md into tests first, then strip the marker in BOTH the figure path and the lexical path. Removing it from figures alone frees nothing.
- **#69 bare-name check:** still held for the 5-user test.

### 3. DENIED
- None. No tool call was refused by the harness or a hook.

### 4. ONE-WAY DOORS QUEUED (exact commands, for you)
- Merge #71 after the install.sh line: `gh pr merge 71 --merge`
- Merge #72: `gh pr merge 72 --merge`
- Merge the record PR: `gh pr merge <record PR> --merge`

### 5. UNKNOWNS
- Whether the plugin-registered hook stamps the same session id that the skill's Bash sees (#63 depends on it; if not, every citation is refused, which is safe). One `--plugin-dir` session settles it.
- R1's real-prose cost: the corpora contain almost no inline HTML or strikethrough, so its zero honest delta is a non-measurement.
- What share of real refusals the paraphrase tier could reach (TDR-002 marks this UNVERIFIED). It is at most 56 of 120 usage refusals, not 67.

### 6. BUDGET
1.27M new tokens (output 0.166M + cache creation 1.106M; 229 messages, each counted once; main loop + subagents, from 23:00 IST) of 10M = 13%. Codex measured separately: about 22 MB of session logs tonight (not deleted; parked).

### 7. WITHDRAWALS
- **S1 was in the plan as stretch, and I let it run 75 minutes before checking whether it could finish.** It could not. A check at 00:30 would have freed that slot sooner.
- **My R1 continuation brief re-appended the stale STOP sentence, so Codex stopped twice at install.sh.** One round was lost to my brief, not to the problem.
- **A stray `cat >>` with no input hung a command for 2 minutes.** No harm; the empty file was removed.
- **S2's first near-copy test passed before the fix, so it proved nothing.** I replaced it with the adversary's exact case, which is now a strict xfail.

### 8. FRAMEWORKS
- Reversibility: merged only the two PRs you GO'd; everything else is a PR.
- Swiss cheese: every checker change went through my gate and then a separate Opus adversary; the adversaries found the residuals my gates could not see.
- Goodhart: refused to replace R1's three unfixable fixtures to turn tests green.
- Via negativa: removed S2's dead claim-side rescue; dropped R1's block-to-claim mapping for a line-level rule.
- Degradation under constraint: stopped S1 rather than leave an unreviewed change that lets more claims pass.
- Calibration: TDR-002 marks every fact it could not verify as UNVERIFIED.

### TEARDOWN
All ai-ovn1218-* worktrees removed. Branches deleted after merge: ovn-1212-u2b, ovn-1212-c1, plus local ovn-1218-m3, -s1 and -s2. Kept on the remote for open PRs: ovn-1218-m3 (#71), ovn-1218-s2 (#72). Scratch 495 MB deleted after 188 KB of evidence was copied to Agent-Assure/reports/ovn-1218-evidence/. Nothing needed Drive. Disk: ~/vibe-coding/Agents 3.6G at start and at close; 576Gi free at start, 590Gi at close. Crons ec4bdb7e and 2c5175e3 deleted.
