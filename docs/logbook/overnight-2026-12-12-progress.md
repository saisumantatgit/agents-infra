# OVN-1212 progress (Agent-Assure; instrument docs/planning/OVERNIGHT-2026-12-12.md)

| Time (IST) | Event | Diff | New tokens (measure) | Agents | Frameworks |
|---|---|---|---|---|---|
| 21:15 | §0 state derived: main 572aa4a, 0 open PRs, suite 1850/2/97 first-hand, gold md5 unchanged, no CI workflows. Instrument drafted; awaiting AGREED. Disk: Agents 3.6G, 573Gi free. | M1-M4, S1-S2 | not yet measured | 0 | First principles, Hamming |
| 21:27 | ARMED (D-159): cron ec5b56c0, final 468f9470. M1 recon + M4 measurement dispatch next. | M1-M4, S1-S2 | not yet measured | 0 | Reversibility |
| 21:31 | v2 AGREED (D-160): queue U1,U2,U3,C1,C2; M1 to stretch; hard stop 03:00; cron d833457c + c8b06292. Dispatching U1, U3, U2 re-measure, C1. | U1-C2 | not yet measured | 0 | JTBD, Pareto, Goodhart |
| 21:40 | C2 DONE: PR #61 merged dee5695, tree match (D-161). C1 trace back (option c), Codex building C1. U2 Codex building. U1, U3 agents running. Leftovers to clear: /private/tmp/ovn1212-uv-cache (Codex uv cache); 4 probe transcripts under ~/.claude/projects/-private-tmp-...-probe (C1 agent's claude -p runs; ~/.claude is parked, listed for Sai). | U1,U2,U3,C1 | measured next tick | 4 (U1 Sonnet, U3 Sonnet, C1 Opus done, 2 Codex) | Reversibility, Chesterton (D-54 kept) |
| 21:41 | U1 DONE (Sonnet; reconciled first-hand by its re-run: 2044/3990, PASS 5/156/175 exact). Ranked honest refusals (error_a, 1946): hedge word before 650; list ordinal read as a figure 390 (+359 if freed); next sentence denies 172; absence 120; spelled percent 112 (+69 patch reproduced, PASS 5->8). 40 drafts are one reason from PASS. #53 R3 shape: 0 in both corpora (needs tester data). Top four levers are all PASS-widening and already ruled NO or not-ship (hedge, C1u, C3); none is fail-closed, so stretch goes to M1's two realistic shapes. Unknown: usage_genres 51/171 grounded on main vs 57 recorded at 385190f, not traced. | U2,U3,C1 | measured next tick | 5 | Pareto, Goodhart (rank order, not rates) |
| 21:52 | U3 DONE: PR #62 merged a767a74, tree match (D-162). U1, U3, C2 DONE; U2 and C1 Codex runs in flight (events 140 / 87). Stretch waits for them per §2. New instrument fact: usage_genres reads docs/ALPHA-TESTER-GUIDE.md live, so every guide edit must re-run usage_genres before merge (added to §4). | U2,C1 | measured next tick | 5 + 2 Codex | Goodhart (an instrument that reads a live doc), FMEA detectability |
| 21:55 | Tick. main a767a74, 0 open PRs. DONE: U1, U3, C2. In flight: U2 Codex (running its full suite), C1 Codex (writing tests). Teardown: worktrees+branches ovn-1212-c2, ovn-1212-u3 removed local+remote. Stretch held until U2/C1 done (§2). | U2, C1 | 0.70M new (output 0.095M + cache creation 0.609M; 141 messages once each; from 21:05 IST; main loop + subagents; Codex separate) of 10M | 3 Claude done, 2 Codex live | Opportunity cost (stretch waits by rule) |
| 22:20 | Tick. Both Codex runs (U2, C1) found dead: events frozen at 21:45/21:46, no process, no final message. Class: environment-terminated (1st occurrence; detached '( ... &)' launch). Changed the environment: re-launch as harness-tracked background tasks. U2's work was complete on disk (FINDINGS: error_a 2044->2113 grounded, PASS 5->8; v3 certified 395->380, 15 'N percent vs rise by N' fabrications now refused; controls unchanged or up; usage unchanged) -> committed 6226c02, main merged in, first-hand gate + Opus adversary dispatched. C1 continuation dispatched to Codex (tracked). Cleanup list: /tmp/ovn-c1-proof, /private/tmp/ovn1212-uv-cache. | U2 gate, C1 | see next tick | +1 Opus adversary | §5 breaker (class named, environment changed), Swiss cheese |
| 22:48 | U2 REFUTED (D-163), fix round to Codex (tracked). C1 committed + pushed, gate + Opus adversary running. U1/U3/C2 DONE. | U2 fix, C1 gate | next tick | +2 Opus adversaries | Swiss cheese (gate green, adversary caught it), FMEA detectability: corpora cannot see comma-then-unit layouts |
| 22:49 | Tick. main a767a74, 0 open PRs. U2 fix round (Codex, tracked) in progress; C1 gate running (new tests red on main: 11 failed, first-hand), C1 adversary running. Stretch held (U2 not DONE). | U2, C1 | 1.03M new (output 0.156M + cache creation 0.875M; 205 messages once each; from 21:05) of 10M | 2 Opus adversaries done/running, 1 Codex | Theory of constraints (U2 is the critical path) |
| 23:09 | U2 fix round back from Codex: closes all 14 B1/B2 shapes (red on 044e81c, green now) but its own 44 'honest twins' failed; measured on main a767a74: all 44 are refused there too (verbatim key-value lines with a comma before a unit), so not a new cost -> strict xfail known Error-A with CEILING. I tried dropping Codex's punctuation skip (via negativa) and REJECTED it: the digit-only rule alone would newly ground a bare '85' against source '85, %', which main refuses (PASS-widening). Committed 69238ae, pushed; gate 2 + adversary round 2 running. C1 gate green (suite 1862/2/96, red 11/12 on main, gold unchanged, corpora unchanged); draft PR #63 opened for Sai (never merged). | U2 round 2, C1 adversary | next tick | adversary rounds: U2 r2, C1 r1 | Inversion (what would the removal open?), Swiss cheese |
| 23:14 | U2 adversary round 2: B1/B2 closed, 370 pairs; ONE pair certifies on branch not main (R2_06: source '85, 000 percent' -> claim '000 percent'), riding the pre-existing '85, 000' split. Bar is 0, so not merged; round 3 to Codex (leading-zero fragments unread). Gate 2 on 69238ae green: suite 1948/2/144, gold unchanged, v1 0, v2 0, v3 380, error_a 2113 PASS 8, usage 4. Deadline for U2: adversary-clean by 01:15 or left open for Sai. | U2 r3, C1 adversary | next tick | U2 adversary done (2 rounds) | Never weaken an assertion (bar stays 0), regret minimisation |
| 23:15 | Tick. main a767a74; open PRs: #63 (C1 draft, for Sai). U2 round 3 Codex running; C1 adversary running. Stretch still held by §2 (U2 not DONE). | U2, C1 adversary | 1.33M new (output 0.199M + cache creation 1.135M; 260 messages; from 21:05) of 10M | - | Theory of constraints |
| 23:30 | U2 round 4 (main loop, after 2nd refutation) committed 7293d80; gate 4 + adversary r4 running. Stretch ST1 (blockquoted list item; source with its own bare-name line) dispatched early (D-164). | U2 r4, C1 adversary, ST1 | next tick | ST1 Codex | Opportunity cost, escalation ladder |
| 23:36 | U2 -> draft PR #64 (breaker, D-165). C1 PR #63 updated with adversary results + install.sh must-fix. New lane SR (split-run reader, fail-closed) dispatched to Codex. ST1 stretch Codex running. | SR, ST1 | next tick | U2 adversary 4 rounds; C1 adversary 1 round | §5 breaker, Case vs Systemic, Inversion |
| 23:36 | Tick. main a767a74; open PRs #63, #64 (drafts for Sai). SR and ST1 Codex lanes running. | SR, ST1 | 1.61M new (output 0.237M + cache creation 1.374M; 313 messages; from 21:05) of 10M | 2 Codex | - |
| 23:50 | ST1 (stretch) committed 7eb0518: gate first-hand green (3 tests red on main; suite 1862/2/93; gold unchanged; all five corpora identical to main: v1 0, v2 0, v3 395, error_a 2044 PASS 5, usage 4). Kept Codex's irregular-verb list after testing without it (4 honest twins fail); a missing member refuses, so it is the legitimate kind of lexicon (CLAUDE.md D-69 test). ST1 adversary running. SR committed 371944b (main loop narrowed the head to 1-3 digits: Codex's version refused 'In 2023, 450 employees', proven); gate + adversary running. | ST1, SR | next tick | ST1 adv, SR adv (Opus) | Lexicon direction test, Second-order effects |
| 23:55 | Tick. main a767a74; open PRs #63 #64 (drafts for Sai). SR gate green (20 red on main; suite 1898/2/96; corpora identical to main); ST1 gate green. Both await Opus adversaries. | ST1, SR | 1.90M new (output 0.279M + cache creation 1.625M; 392 messages; from 21:05) of 10M | 2 Opus adversaries | - |
| 00:02 | ST1 split (D-166): blockquote half re-gating on 872867e for merge; bare-name half -> draft PR #65 for Sai. SR adversary running. | ST1 gate, SR adv | next tick | ST1 adversary done | JTBD, Escalation #1 |
| 00:05 | ST1 MERGED #66 (D-167), tree match. SR adversary running; SR must merge main 952efbf in and re-gate before any merge. | SR | next tick | - | Reversibility |
| 00:16 | SR adversary r1: 0 blockers (caller analysis: source figures only ever accept a claim figure), closes 35 main holes, BUT honest lists of 3-digit numbers lose every figure (18/26: status codes, ports, rooms). Main loop narrowed the run to end in a zero-led group (bfca54a; 5 honest twins red on 371944b, green now; 19/20 attacks red on main; '85, 100' back to tripwire). Gate on combined tree + adversary r2 running. | SR | next tick | SR adversary r2 | JTBD (technical writers' lists), Pareto |
| 00:17 | Tick. main 952efbf (#66 merged); open PRs #63 #64 #65 (drafts for Sai). SR round 2 gate running (19 attacks red on main), adversary r2 running. Queued for the close: one guide PR covering #66 (+SR if merged), usage_genres re-run before merge. | SR | 2.14M new (output 0.303M + cache creation 1.834M; 436 messages; from 21:05) of 10M | SR adv r2 | - |
| 00:24 | SR MERGED #67 (D-168). U2b built on SR (D-169): gate + adversary r5 running. | U2b | next tick | U2 adversary r5 | Breaker reset only on a changed environment; Systemic over case |

## MORNING REPORT (OVN-1212, written 2026-12-13 ~01:40 IST; closed early, before the 03:00 stop)

**Verdict:** six PRs merged, all fail-closed or prose, every merge tree-matched; the two biggest wins wait on you (#63 "retrieved this session", #68 "N percent"), each ready with a recommendation.

### 1. DONE (each with its proof)
| Item | Result | Proof |
|---|---|---|
| C2 your rulings (D-159) | #61 merged dee5695 | tree be9aa6b = gated tree; suite 1851/2/96 (D-161) |
| U3 first-run smoke test + guide terms | #62 merged a767a74 | fresh GitHub clone: 12 OK / 0 broken / 2 skipped; tree 8b538ea = gated (D-162) |
| ST1 blockquoted list items refused | #66 merged 952efbf | tree 3ffaff6 = gated; 2 red on main; adversary 0 blockers (D-167) |
| SR comma-spaced thousands run ("85, 000") | #67 merged 1e02f20 | tree 7430361 = gated; 19 red on main; adversary 2 rounds, 890 pairs, 0 blockers, closes 35 holes open on main (D-168) |
| U1 why honest claims fail | ranked | reports/ovn-1212-evidence/u1-*.md; reconciled 2044/3990 exact |
| Tester guide updated for #66/#67 | in this record PR | usage_genres re-run on the tree: 51/171, 4 PASS, unchanged |

Main 1e02f20, measured: suite 1918/2/95; gold md5 6215b526 unchanged; v1 0/280; v2 0/269; v3 395/510; error_a 2044/3990, PASS 5; usage 51/171, PASS 4.

### 2. NOT DONE / WAITING ON YOU (each with my recommendation and why)
- **#68 U2b "N percent" (ready): MERGE.** +69 honest claims (2044->2113), honest drafts PASS 5->8, v3 certified 395->380. One open item: a source "85, 100 percent" (a thousands figure typed with a space) lets the claim "100 percent" ground; main already lets "100%" ground there. Five adversary rounds showed separator patches do not converge. My bar tonight (no new certifying pair in ANY spelling) blocked it; "no worse than main for the % spelling" admits it. That bar is your call.
- **#63 C1 "retrieved this session" (J-38): MERGE after a one-line install.sh fix.** No engine blocker (adversary ~45 cases x4). install.sh prints a snippet reading the session id from the store's FIRST line (the oldest session); with #63 that certifies old evidence as "this session". Replace it with `--session-id "${CLAUDE_CODE_SESSION_ID}"`. install.sh is parked, so it is yours.
- **#69 ST1c bare-name exemption: DO NOT MERGE YET.** It closes a fabrication shape but refuses honest bullets copied verbatim from a source list (24/24 in 14 honest drafts). Measure list-copying in the 5-user test first.
- **Not built:** the four biggest honest-refusal reasons (hedge word 650, list ordinals 390, next-sentence denial 172, absence 120) are all PASS-widening and already ruled NO or not-ship; nothing fail-closed was available there.

### 3. DENIED
- None. No tool call was refused by the harness or a hook.

### 4. ONE-WAY DOORS QUEUED
- None. Every merge has `git revert -m 1 <sha>`; #64 closed (reopenable); branches of open PRs kept.

### 5. UNKNOWNS
- Whether a plugin-registered hook in an interactive session stamps the same session id the skill's Bash sees (#63 depends on it; if not, every citation is refused: safe, but unusable). One `--plugin-dir` session settles it.
- How common the "copied source list" shape is in real drafts (#69's price) and "N, 100 percent" source layouts (#68's residual). The corpora contain neither, so their zero deltas are non-measurements.
- Why Codex runs launched detached died together at 21:45-21:46 (environment-terminated; tracked background tasks never died afterwards).

### 6. BUDGET
2.25M new tokens (output 0.336M + cache creation 1.911M; 497 messages, each counted once by message id; main loop + all subagents, from 21:05 IST) of 10M = 22%. Codex measured separately: 7.2 MB of session logs tonight (not deleted; parked).

### 7. WITHDRAWALS
- v1 plan put M1 (five attacker-built shapes) first; you reordered by customer and end-user need, and that was right: two of the five were rare, and the realistic two carried a hidden honest cost.
- I first called U2 merge-ready on my own green gate; the adversary refuted it four times. A green gate on corpora that lack the shape is a non-measurement.
- U2 round 4 was mine (after Codex's second refutation) and itself refuted, with an honest loss ("In 2019, 12%"). Its 24-character window was a surface rule an author can pad past.
- #65 shows "merged" because I built the ST1 split on top of the combined commit; main never held that code. Recreated as #69.
- A proof run used `$ref:...` in zsh, which zsh read as a path modifier; the 8 "failures" meant nothing and were re-run correctly.

### 8. FRAMEWORKS
- JTBD (writer vs buyer) reordered the night (v2) and decided both splits: copied lists and number lists are what writers actually produce.
- Swiss cheese: my gate passed U2 and ST1; the adversary caught what the corpora cannot see.
- Circuit breaker and Case vs Systemic: U2 stopped after repeated refutation; the systemic fix (SR, in the reader) shipped as its own lane, and U2 was retried only because the environment changed.
- Lexicon direction test (CLAUDE.md D-69): kept ST1's verb list because a missing member refuses.
- Cost of delay vs error inverts at night: every Error-A/B trade-off went to you, not into main.

### 9. TEARDOWN
- Worktrees: all ai-ovn1212-* removed; ai-overnight-1212 goes after this PR merges. Branches deleted local+remote after merge: ovn-1212-c2, -u3, -st1, -sr; local: -st1b, -u2. Kept for open PRs: ovn-1212-c1 (#63), -u2b (#68), -st1c (#69); ovn-1212-u2 (closed #64) kept on the remote for the record.
- Scratch 873 MB deleted after 324 KB of evidence copied to Agent-Assure/reports/ovn-1212-evidence/; /tmp/ovn-c1-proof and /private/tmp/usage_genres_work (Codex temp) deleted. Nothing needed Drive.
- Disk: ~/vibe-coding/Agents 3.6G at start and close; free space 573Gi -> 569Gi (activity outside this run not attributed).
- For you (parked, not deleted): ~/.codex/sessions holds 19G (16G from December, mostly other repos; tonight 7.2 MB). One probe transcript folder from tonight under ~/.claude/projects/ (...scratchpad-ovn1212-c1-probe); two older assure-probe folders (1.2 MB) predate tonight.
- Crons d833457c and c8b06292 deleted at close.
