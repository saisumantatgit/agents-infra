# OVN-1128 progress (checkpoint every cycle)

Instrument: docs/planning/OVERNIGHT-2026-11-28.md. Budget measure: NEW TOKENS (output + cache creation,
each message counted once by message id).

| IST | Event | What changed | New tokens (cumulative) | In flight | Frameworks |
|---|---|---|---|---|---|
| 22:45 | §0 handshake | State derived from code: main 3898bcf (code = 5e47ebf); 6 open PRs (#44 #45 #48 #51 #53 #54); #54+#53 merge clean; disk 675Gi free, Agents 3.6G. Instrument proposed. | — | 0 | first principles, reversibility |
| 22:49 | ARMED | Sai AGREED; cron 5f1ec84e (ticks :07/:27/:47); D-151. M1 (#54) starts. | — | 0 | reversibility, asymmetry of error cost |
| 23:13 | tick 1 | Gates running on main+#54 (tree 815ebaa) and main+#54+#53 (tree 4f56f9c); M4 and S1 Opus builders dispatched; #45 #48 closed (D-152). 22:49-23:11 idle: my turn ended without starting M1. | measured at close | 2 gates, 2 builders | critical path, theory of constraints |
| 23:36 | tick 2 | M1 DONE: #54 merged, TREE-MATCH (D-153). Combined #53 tree gated green; Opus adversary on the #53/#54 seam dispatched (deadline 00:35). | measured at close | adversary, 2 builders | reversibility |
| 23:35 | M4 built | Builder commit 6581148 (ovn-1128-m4). First-hand: 3 of 7 new tests fail on base (2 property, 1 structural), assertions read; diff is fail-closed by construction (unalignable → refused; capital = new OR old reading). Full gate on the M4 tree running; separate Opus adversary dispatched (deadline 00:25). New row M6: the committed v3 results.json on main still shows 490 (#54's branch never regenerated it) — a derived artifact, to be regenerated on final main and committed via PR. | measured at close | 2 adversaries, S1 builder, M4 gate | Goodhart (a stale scoreboard), durable vs consumable |
| 23:41 | M2, M3 DONE | #53 merged (main 1dff626, TREE-MATCH 4f56f9c); #44 merged (main 07adf2d, TREE-MATCH f2d0bea); D-154. M4 adversary: 0 blockers in 258 CLI probes + ~1.4M in-process headings; spot-checked first-hand (`__ bank Fines` base PASS → FAIL; `Boldİfines` base crash → FAIL). M2b (table-exemption evasion of #53) builder dispatched. Correction: the previous row's time was written as 23:52 without reading the clock; `date` read 23:39 shortly after, so it is corrected to 23:35 (git commit time of 76abb7e). New row M3b: the #44 guide text says the R45/R46 shapes are 'not yet built'; several are now fixed on main. | measured at close | S1, M2b builders; M4 gate | asymmetry of error cost, calibration |
| 23:53 | tick, M4 DONE | #56 merged, TREE-MATCH; #51 closed; 0 open PRs; guide corrected (M3b, docs branch). Committed set M1-M5 DONE. Remaining: S1, M2b (builders in flight), M6 (regenerate v3 results.json on final main). | measured at close | S1, M2b | prose-only gate sizing, reachability |
| 23:54 | M2b built | Builder commit 646b891; merged with main (0522d14). First-hand: 21 of 31 new tests fail on main df36d70 (10 are real-table guards). Diff is AND-only narrowing of the table exemption. Gate on the M2b tree running; Opus adversary dispatched (deadline 00:35) with the one question that could flip it: does any consumer treat table lines MORE strictly than prose? | measured at close | S1 builder, M2b gate + adversary | FMEA detectability (the sibling: consumers of the flag) |
| 00:02 | S1 built | Builder commits ecabb49 (P1-P3) + e54cbd3 (P4), merged with main (f93e00d). First-hand: 41 of 84 new tests fail on main df36d70; 43 are honest twins and guards. Diff is NOT purely additive (spelled-run logic replaced; claim 'licences' added) — adversary dispatched with those as targets (deadline 00:50). Not fixed: m_grp_bound ('up to 1 200' vs range top) = #54's deliberate bound rule → Sai. Cost: hc_through_year refused. Gate on S1 tree running. | measured at close | S1 + M2b gates and adversaries | sunk cost (builder's 'additive' claim re-read, not trusted) |
| 00:05 | M2b DONE | #57 merged, TREE-MATCH (D-156). S1 combined with new main (7c50483, branch ovn-1128-s1c); combined gate running; S1 adversary due 00:50. | measured at close | S1 gate + adversary | close-after-open |
| 00:12 | S1 refuted; M6 | S1 adversary (703 probes): 0 more permissive than main, but 1 BLOCKER — KeyError crash on Turkish ı/İ in magnitude words (`7 trıllion yen`; main PASS, S1 traceback); honest cost 13 verbatim 'two and a half years' sentences refused; slowdown 8.0 s vs 0.03 s on padded figures. Fix round sent to the S1 builder (deadline 00:40); merge cutoff 01:15 stands. M6 done on docs branch (a8e6469): v3 results.json regenerated on 06471b2 (395/510), rerun byte-identical; baseline_md.py takes --commit. | measured at close | S1 fix round | contradiction-as-locator (builder 'additive' vs adversary), degradation under constraint |
| 00:13 | tick, teardown 1 | Worktrees removed: m1, cm, m4, m2b, c1, mainref; merged branches deleted local + remote (ovn-1122-c1/c2, ovn-1128-m4/m2b). Suite running on the docs branch (it now carries one .py generator change). Budget: 1.67M new tokens (output 0.155M + cache creation 1.52M, each message once by id; main loop 0.31M, 7 agent transcripts 1.36M, S1 builder still running) of 10M = 17%. | 1.67M | S1 fix round, docs suite | unit economics |
| 00:31 | S1 fix round in | Builder 480cd04: magnitude regex ASCII-only; 'and a half/score' reading REMOVED (via negativa; reopens n7_a_half_thousand and n7_score as on main); whitespace collapsed before range checks. Combined with main 06471b2 as ae62735 (branch ovn-1128-s1c); gate running. First-hand on main 06471b2: 39 attack tests fail; `7 trıllion yen` no crash; 'served two and a half years…' verbatim PASS on both. Same Opus reviewer re-running all 703 probes + the whitespace-collapse seam, verdict due 01:02. | ~1.9M | S1 gate + re-review | via negativa |
| 00:36 | S1 DONE | #58 merged, TREE-MATCH (D-157). Teardown 2: s1, s1c, mainnow worktrees removed; branches deleted. S2 already on main → S2' tripwires dispatched (Sonnet, deadline 01:00). Guide updated for #58. | measured at close | S2' builder | re-derive on empty queue (stop rule) |
| 00:47 | S2' DONE; close | #59 merged (2e8ecfb, TREE-MATCH; suite first-hand 1850/2/97). No new work started: 44 min to stop < one build+gate+adversary cycle. Budget measured 2.21M. Morning report filled. | 2.21M | 0 | degradation under constraint |

## MORNING REPORT (OVN-1128, written 2026-11-29; final figures at the close row above)

**Verdict:** every PR you agreed to is merged or closed; main now carries both OVN-1122 fixes plus three fail-closed follow-ups; open PRs at close: 0 (#58 and #59 merged after the agreed list; this docs PR merges at close).

### 1. DONE (each with the command that proves it)
| Item | Result | Proof |
|---|---|---|
| M1 #54 R5 figure parsing | merged b4c17a3 | `git rev-parse b4c17a3^{tree}` = 815ebaa = gated tree (D-153) |
| M2 #53 R3 compose before grounding | merged 1dff626 | tree 4f56f9c = gated tree (D-154) |
| M3 #44 tester guide | merged 07adf2d | tree f2d0bea = `git merge-tree` prediction (D-154) |
| M4 #56 (replaces #51) heading alignment fails closed | merged df36d70 | tree cb228f6 (D-155) |
| M2b #57 table exemption narrowed (evasion of #53 found tonight) | merged 06471b2 | tree 634ef9c = gated tree (D-156) |
| M5 closed #45, #48, #51 | closed with reasons | `gh pr view 45 --json state` etc. (D-152, D-155) |
| M3b guide text: fixed vs open shapes (incl. #58); heading-fix side effect | docs PR at close | `git show 6ac980f` and the #58 update |
| M6 v3 results.json + BASELINE.md regenerated (was 490, real 395) | docs PR at close | rerun byte-identical; `git show a8e6469` |
| S1 figure evasions | merged 4f34009 (PR #58); plus S2' tripwires merged 2e8ecfb (PR #59) | tree 570fb1b = gated tree (D-157); #59 tree = first-hand suite run (D-158) |

Main at 2e8ecfb, measured: suite 1850 passed / 2 skipped / 97 xfailed (start: 1585 / 2 / 88); gold md5 6215b526 unchanged; v1 0/280; v2 0/269; v3 395/510 certified (from 490 at start; honest controls 495/510); Error-A PASS 5 / NW 156 / FAIL 175 unchanged; usage unchanged.

### 2. NOT DONE
- C2 follow-ups left open on purpose: m_grp_bound (your ruling, below), 'a half thousand', 'four score' (as on main). All three now have strict-xfail tripwires (#59).
- S2 as planned (C1 tripwires) was already on main: #53 shipped strict xfails for the paragraph, blockquote and F2 shapes. I listed it without checking the code. Re-derived to S2' (tripwires for tonight's open shapes), merged as #59.
- Not started: any further verifier change after 00:46; build + gate + adversary needs ~45 min and the hard stop was 44 min away.

### 3. DENIED
- None tonight. No tool call was refused by the harness or a hook.

### 4. ONE-WAY DOORS QUEUED (for you)
- None outstanding. Every merge tonight was under your AGREED (D-151) or its D-100 bar (D-156). Each has its undo: `git revert -m 1 <merge-sha>` on a branch + PR.

### 5. UNKNOWNS
- #53's honest cost on real drafts. Measured tonight on probes: bare-name bullets AND figure bullets under a naming heading (`## Alder Haulage revenue` / `- twelve million dollars [S1]`) read NEEDS_WORK/FAIL. How common that shape is in tester drafts is unknown; the 5-user test is the measurement. Owner: Sai (decide whether R3 needs a figure-aware composition rule once tester data exists).
- m_grp_bound ("1 000-1 200" claimed as "up to 1 200") still PASSes: #54 deliberately lets "up to N" match a range's top end. Whether that is right is a domain reading, not a parser fact. Owner: Sai.
- The one load-bearing assumption under the M2b review: a longer composed reading cannot newly reach T1's 8-token bar; 2,304 chain probes say no, not proven.

- Disk: free space swung 675 → 615 → 654 Gi during the night from activity outside this run (macOS update staging and colima VM disks are the candidates the capture shows; not proven). ~/.cache at 53G is the largest reclaimable candidate. Owner: Sai.

### 6. BUDGET
2.21M new tokens (output 0.185M + cache creation 2.02M; each message counted once by message id; timestamps from 22:35 IST) of 10M sanctioned = 22%. Main loop 0.38M; 8 Claude agents 1.83M (S1 builder 0.95M incl. its fix round; S1 adversary 0.25M over two rounds; the other six 0.09-0.13M each). No Codex. Breakdown: scratch budget.txt, copied to reports/ovn-1128-evidence/budget.txt. One earlier progress row said '~1.9M' as an estimate; this is the measurement.

### 7. WITHDRAWALS
- §0 item 3 said the C2 follow-up was "three evasions". The round-3 evidence holds ~27 that main shares; I said three because I read the summary, not the file.
- §0 item 2 described #53's cost as bare-name lists and one control. The 15 v3 f3 controls are all that one template, and the M2 adversary found a second honest class (figure bullets under a naming heading). The disclosure was too narrow.
- S1 builder's "every change is an extra refusal" was taken as true until its adversary showed a crash and 13 honest refusals; the fix round removed the "and a half" reading instead of repairing it.

### 8. FRAMEWORKS
- Asymmetry of error cost: merging #53 with a measured honest cost (Error-A recoverable, Error-B not).
- Reversibility: every merge has its revert command; closed PRs reopenable.
- Critical path / theory of constraints: builders ran in parallel with merges (D-152).
- Close-after-open: M2b closed a hole in a fix merged the same night.
- Via negativa: S1 dropped the "and a half" reading rather than patch the claim splitter at 00:30.
- Goodhart / durable vs consumable: the stale v3 results.json (a scoreboard that disagreed with the code) regenerated.
- FMEA detectability: M2b review aimed at the flag's consumers (the sibling), not the flag.

### 9. TEARDOWN
- Worktrees removed: ai-ovn1128-m1, -cm, -m4, -m2b, -c1, -mainref, -mainnow, -s1, -s1c, -s2, plus two builder-made base worktrees under scratch; ai-overnight-1128 goes after this PR merges. No .claude/worktrees left.
- Branches deleted local + remote once merged: ovn-1122-c1, ovn-1122-c2, ovn-1128-m4, ovn-1128-m2b, ovn-1128-s1c, ovn-1128-s2 (local only: ovn-1128-m1, -cm, -s1). overnight-2026-11-28 is deleted after this PR merges. Branches of closed PRs #45 #48 #51 kept (reopenable).
- Scratch: 102 MB removed after 492 KB of evidence (briefs, findings, harness scripts, red outputs, probe definitions, budget) was copied to Agent-Assure/reports/ovn-1128-evidence/. Bulk probe stores and fuzz outputs were regenerable from those scripts, so nothing went to Drive (no dataset over 5 MB needed keeping).
- Disk: ~/vibe-coding/Agents 3.6G at start, 3.6G at close. Free space on /: 675Gi (22:41), 615Gi (00:48), 654Gi (00:53) — it moves on its own, NOT from this run (worktrees and scratch peaked near 0.3 GB). Capture at 00:50: a pending macOS update snapshot (com.apple.os.update-MSUPrepareUpdate) and colima VM disks (~/.colima/_lima/.../disk, datadisk) written within the last 150 min; ~/.cache holds 53G, ~/.claude 9.1G, /private/tmp 4.4G (not attributed to tonight). Nothing deleted.
- Cron 5f1ec84e deleted at close.
