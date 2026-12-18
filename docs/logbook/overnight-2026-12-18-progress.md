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
