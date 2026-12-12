# OVN-1212 C1 adversarial verification
Branch origin/ovn-1212-c1 = e544c88 (merge of e1daa32); main = a767a74. Trees extracted by git archive to branch/ and main/.
Probes: probes/cases1.py, cases2.py, cases3.py (harness.py runs each case 4 ways: branch/main x scoped/unscoped); results in probes/cases/*/result.json. Timing: probes/timing.py, probes/timing.out.

## Verdict
No engine blocker. One documentation-path blocker: the install.sh recipe now yields a false "retrieved this session" PASS.

## 1. Blockers
B1 (doc recipe + new semantics; case c20). install.sh (unchanged by the diff) tells manual users to take SID from the FIRST line of the store.
On a multi-session store that is the OLDEST session's id. Store:
  {"source_id":"S1","session_id":"sess-OLD-monday","text":"The observatory published a detailed report about its new telescope. Additional information appears in the report.",...}
  {"source_id":"S2","session_id":"sess-NEW-tuesday","text":"Unrelated text about weather patterns in the region.",...}
Draft: "The observatory published a detailed report about its new telescope [S1]."  --session-id sess-OLD-monday
  branch: PASS 100.0, scope = "...traceable to text in a source retrieved this session"
  main same flag: REFUSED (foreign records).
The engine cannot know which session is current; on main this stale id failed closed on any reused store, on the branch it certifies old evidence under the session-scoped wording. Fix: install.sh and ALPHA-TESTER-GUIDE A-5-01 must use ${CLAUDE_CODE_SESSION_ID} (or the last line), never the first line.

Engine (no blocker found). Structural reason: GROUNDED is reachable only through ground()'s citation branch, which reads only resolve(c) for c in claim.citations; the new foreign_citation check reads the same list via the same resolve(). RELATIONAL is never certified (ADR-007); ABSENCE is never certified (J-97). Refutation paths (E2, self-source, near-copy, R3) only lower verdicts. Probes, all fail-closed:
 - c02 foreign cite, c03 [S2][S1] mixed, c04 conjunction split over a foreign marker (both fragments refused), c05 propagation (none happens; second sentence UNCITED).
 - c06 14 citation formats: [Ｓ１] and [[S1]] resolve to the foreign S1 and are refused; [S1a], [S01] unresolved; the rest are not parsed as citations (UNCITED).
 - c13/c14 duplicate source_id across sessions, and NFKC-colliding ids: load_store raises on both trees.
 - c15 number present only in a foreign record: UNVERIFIED_NUMBER.
 - Branch scoped never certified anything main unscoped did not (all cases); on a single-session corpus (error_a, 336 drafts) scoped verdicts are byte-identical to main scoped (digest fe6f0e929406c925).

## 2. Session-id comparison
 - Record session_id is NFKC-folded at load (load_store: session_id=_nfkc(...)); the requested id is not. c10_rec_sid3: record "Ｂ" counts as session "B" -> PASS. Unreachable with Claude Code's ASCII UUIDs, so LOW; the two sides should use the same normalisation.
 - Trailing/leading space, case, zero-width, NBSP on either side: refused (c10, c11). Missing or blank session_id: refused (c10_rec_sid5/6, c12). null or int: load raises, but as an uncaught TypeError traceback (pre-existing on main).
 - "  " request: refused as blank. "​" request passes the blank guard and then refuses every citation (fail-closed).

## 3. Skill and command text
 - SKILL.md passes --session-id "${CLAUDE_CODE_SESSION_ID}"; the command routes through the skill. In this harness the variable is set (observed in a subagent: it equals the PARENT session id, with CLAUDE_CODE_CHILD_SESSION=1).
 - Empty variable -> engine refuses (exit 1). But the refusal text says "omit --session-id to score without session enforcement", and SKILL.md does not tell the agent never to drop the flag. An agent following the error message gets an unscoped run whose only disclosure is the JSON scope line. MEDIUM.
 - Absence conjunction is dead code: ground() never returns ABSENCE_SUPPORTED (J-97 converts it), so "absence claim on mixed store -> UNVERIFIED_ABSENCE" changes nothing. Mutation proof: deleting the clause leaves all 12 tests in test_j38_scoped_support.py green. The test file's own CEILING note admits this. It becomes the only guard if J-97 is ever reverted, and it is untested.
 - Doc drift: README.md line 68 and the table row at line 207 still say --session-id "REFUSES a store containing any other session's evidence". That is now false.

## 4. Honest cost
 - Yesterday's research, new session today (or after /clear): every citation to yesterday's records is UNVERIFIED_CITATION; gate FAIL or NEEDS_WORK. The fix is to re-fetch, which creates new S-ids, so the draft's citations must be rewritten, or to resume the old session.
 - --resume: the advice in evidence_basis assumes resume keeps the session id. Not verified here, and the guide itself says it is unverified. --fork-session gives a new id, so the same refusals apply.
 - Subagents: CLAUDE_CODE_SESSION_ID is the parent's id. Whether hook events for a subagent's fetches carry the same id was NOT verified (no live store on this machine). If they differ, every subagent-gathered source is refused.
 - Absence claims: no change; they were already never certified.
 - Versus main: strictly better usability. Main refused any reused store outright.

## 5. Timing (error_a_corpus, 336 drafts, best of 5 in-process; machine load 16-25)
main unscoped 11.45 s, main scoped 11.19 s, branch unscoped 12.06 s, branch scoped 12.48 s (other runs 21-22 s on both trees were load noise). Ratio branch/main scoped is about 1.1, within noise. Verdicts identical.
