# OVN-1212 C1: J-38 session-scope trace (capture hook -> store -> gate)

Repo: `/Users/saisumanth/vibe-coding/Agents/ai-overnight-1212/Agent-Assure`. Checked out branch
`overnight-2026-12-12` at 18e5ca8. `main` is 572aa4a. The only diff between them is 3 docs files
(`docs/logbook`, `docs/planning`), so every code line cited here is identical on main 572aa4a.
Read-only: nothing in the repo was edited.

**Verdict:** J-38 is half-built. The identity exists end to end (hook -> record -> loader). There is
a gate-side guard (`assert_single_session`), but it is opt-in, nothing invokes it, and it is unusable
on the store it is meant to guard. A whole-store refusal can never pass on an append-only store
after the first session, so no real user can turn it on. The missing piece is the wiring, plus a
narrower refusal rule. No new identity mechanism is needed. Claude Code already exposes the session
id to Bash. I checked this empirically (section 2.3).

---

## 1. Capture: hooks.json -> capture_hook.py -> capture_core.py

| Step | Where | Fact |
|---|---|---|
| Registration | `hooks/hooks.json` | One `PostToolUse` hook, matcher `mcp__exa__web_fetch_exa\|web_fetch_exa\|Read\|WebFetch\|mcp__ddg-search__fetch_content`, runs `${CLAUDE_PLUGIN_ROOT}/.venv/bin/python scripts/capture_hook.py`. |
| Session id source | `capture_hook.py:62-65` `_event_session_id` | Reads `event["session_id"]` from the hook **stdin JSON**. Returns `""` when the field is missing or is not a str. Passed into `make_records(session_id=...)` at `:160`. |
| Second use of session id | `capture_hook.py:80-100` | Last-resort `query_provenance` fallback: query -> url -> urls[0] -> file_path -> session_id. (Side effect: a session-id string can become a "query" in the absence path. This is harmless today because absence anchoring needs query words.) |
| fetched_at | `capture_hook.py:59` `_FETCHED_AT_SENTINEL = "1970-01-01T00:00:00Z"`, passed at `:155` | **Deliberately constant.** The comment says PostToolUse events carry no trustworthy fetch time and CLAUDE.md forbids wall-clock in logic. `tests/test_session_scope.py` docstring (lines 9-14) **withdraws** the "stamp fetched_at for real" remedy on the same grounds: "Session scoping needs an IDENTITY, not a clock". It *could* be a real time, but only by putting `datetime.now()` in the hook. The repo has rejected that once already. The gate never reads `fetched_at`: `ground_check.py` touches it only in the dataclass (:65), the required-field list (:134) and the constructor (:402). |
| Store path | `capture_hook.py:68-77` | `$ASSURE_EVIDENCE_STORE` or `<cwd>/.assure/evidence-store.jsonl`. **One file per project dir, shared by every session and by concurrent sessions in that dir.** |
| What is written | `capture_core.py:787-831` `append_record` | 13 fields: source_id, url, file_path, fetched_at, tool, content_sha256, text, full_text_source, captured_via, query_provenance, **session_id**, retrieval_status, read_extent. `open(mode="a")`, never truncated or rotated. |
| `[S#]` labels | `capture_core.py:750-784` `next_source_id`, `:862-905` `assign_and_append` | **Per store file, monotonic across all sessions.** Scans the whole file for max `S<n>` and returns `S<n+1>`, under an `fcntl.flock` on `<store>.lock`. So yesterday's `S2` stays `S2` forever and today's first fetch is, say, `S41`. Labels never collide across sessions. That is why a stale `[S2]` *resolves* today. |
| Missing session id | `:160` + `ground_check.py:72-77` | Written as `""`. The loader defaults absent to `""` (`ground_check.py:372-398`, NFKC'd). `""` is treated as UNATTRIBUTABLE by the gate's guard. |

## 2. Gate: ground_check.py, the command, and the skill

### 2.1 Loading and resolution
- `load_store` (`ground_check.py:298-405`) loads **every** record, keyed by NFKC'd source_id. It raises on duplicate ids, bad JSON and bad enums. It does no session filtering.
- `resolve(citation, store)` (`:6168-6179`) is the single choke point from `[S#]` to record, a plain `store.get(key)`. Session is not consulted. The UNVERIFIED_CITATION decision is `:7077 if any(resolve(c, store) is None ...)`. **This is the exact line where a foreign `[S2]` is accepted as resolvable.**
- The whole store is also read, independent of citations, by the absence path. This list is what makes the design hard (section 4):
  - absence BASIS existence (`:6808-6812`), which is a *support* set;
  - `_session_queries` -> `check_absence(queries=...)` (`:6947-6954`, `:6713-6744`). One list serves as both the support COUNT and the blanket-corpus-word DENOMINATOR (`check_absence:5970`), so it is a *mixed* set;
  - contradiction `source_texts=[all store texts]` (`:6923`, `:6953`), which is a *refute* set;
  - figure-supply `_absence_verbatim` (`:6971-6979`), which is a *support* set;
  - self-source identity (`:7726`, `:7797`), which is a *refute* set;
  - E2 heading promotion (`:9062`), which refuses; `support_diagnostic` (`:8848`), which is advisory only.

### 2.2 What already reads session_id
- `assert_single_session(store, session_id)` (`:231-295`) **raises** if any record's session_id differs from the requested id. Blank records count as different, and a blank requested id is refused first (R15-01). Its docstring and D-54 record why it RAISES and does not FILTER: shrinking the store moves `check_absence`'s two inputs in opposite directions, so a filtered store is "differently weak", not weaker. The guard test is `test_enforcement_does_NOT_filter`.
- CLI `--session-id` (`:8986-8990`) is **optional, default None => no enforcement** (`:9049`). `score_report(session_scoped=bool)` (`:9072`) only toggles the scope sentence ("retrieved this session" vs "Session scope is NOT asserted ... pass --session-id").
- **Why the guard is unusable:** the store is append-only and labels are global, so from the second session onward every reused store holds foreign records, and `--session-id` refuses **every** run. The refusal message says so and tells the user to "Point --store at a fresh file". Its result is the same whether the draft cites foreign sources or not.

### 2.3 Command and skill wrapping
- `commands/assure-verify.md` passes only DRAFT, `--store` (default `.assure/evidence-store.jsonl`) and `--threshold`. **No session id.** Line 18 tells the user "the evidence store captured by the hook during this session is used automatically". That overclaims, and the J-56 class has been fixed elsewhere.
- `skills/verify-grounding/SKILL.md` step 2 (lines 142-148) runs `ground_check.py --draft --store --threshold --json`. **No `--session-id`.** Lines 49-55 honestly say the store is not session-bounded. Lines 120-121 contradict that: "the store is per-session; grounding is against THIS session's retrievals". This is claim-surface drift inside one file.
- `docs/ALPHA-TESTER-GUIDE.md:313`: "Wiring this in as the default (J-49) is not built."

### 2.4 Is the session id available at run time? (probed 2026-12-12)

| Fact | Status | Evidence |
|---|---|---|
| Hook stdin carries `session_id` | **VERIFIED** | Throwaway `claude -p` session (CC 2.1.337, haiku, `--settings` PostToolUse hook dumping stdin). Bash and Read events both carried `"session_id":"8d54d093-..."`. |
| A Bash command sees `$CLAUDE_CODE_SESSION_ID` | **VERIFIED** | Same probe: `echo $CLAUDE_CODE_SESSION_ID` printed `8d54d093-...`, **identical to the hook's stdin session_id**. The hook's own env also had it. Also present in this interactive session's Bash (CC 2.1.299): `CLAUDE_CODE_SESSION_ID=d2b27b1f-...`, which matches `~/.claude/sessions/66808.json` `sessionId`. |
| Subagent tool calls | **VERIFIED** | A subagent's Bash: the hook stdin had `session_id` = the **parent's** id, plus `agent_id`; the subagent's env var = the parent's id. Research done by subagents is therefore attributed to the parent session. That is correct. |
| `--resume` | **VERIFIED** | `claude -p --resume 8d54d093...`: env and hook both kept `8d54d093`. Resuming yesterday's conversation keeps yesterday's evidence admissible. |
| `--fork-session` | **VERIFIED** | Gets a **new** id (`5808906c`). A forked conversation's inherited evidence becomes foreign and is refused (fail-closed). |
| Plugin-registered hook (`${CLAUDE_PLUGIN_ROOT}`) in an **interactive** session gets the same stdin | **NOT VERIFIED** | The probe used a `--settings` hook in `-p` mode. Same hook system, so very likely, but not observed. CLAUDE.md records session_id on live plugin records 2026-10-10 (session `8c17b88b`), which supports it. |
| Minimum CC version that sets `CLAUDE_CODE_SESSION_ID` | **NOT VERIFIED** | Present on 2.1.299 and 2.1.337. Older installs may lack it. The design must refuse when it is empty, and it does (section 4). |
| `/clear` and compaction | **NOT VERIFIED** | `/clear` is expected to start a new id (evidence becomes foreign, which is fail-closed). Compaction is expected to keep it. |
| Side finding | **VERIFIED, contradicts SKILL.md:43-48** | In `-p` mode a `--settings` PostToolUse hook **did fire** on 2.1.337. SKILL.md says hooks never run in `claude -p` (verified 2026-10-02, plugin/project/`--settings`). That claim may be version-stale. Re-check for the plugin route before repeating it. |

Probe artifacts: `.../scratchpad/ovn1212/c1/probe/`. The probe also left 4 small transcripts under
`~/.claude/projects/-private-tmp-claude-501-...-probe/`.

## 3. Existing tests touching session_id / J-38

- `tests/test_session_scope.py` has 10 tests. Field round-trip, legacy-blank loads, mistyped raises, foreign raises, blank-under-enforcement raises, single-session accepted (control), opt-in, **`test_enforcement_does_NOT_filter`** (scans the source for `del store[`, `.pop(`, `filter(`, `store = {`), capture->disk->load survival, and the hook reads the id off the event.
- `tests/test_scope_statement.py:81-160`: the unscoped sentence must not say "this session" and must name `--session-id`; the scoped sentence must; blank `--session-id` REFUSES (R15-01); a real id enforces.
- `tests/test_display_matches_verdict.py:124-155`: `evidence_basis` must never claim "this session" (J-56). It also has the **single `_session_queries` source** AST guard.
- `tests/test_product_claim.py:351-375`: banned phrases ("retrieved this session", "this session's evidence store"...) on claim surfaces, with a note to update them if J-38 lands.
- Also mention session_id: `test_live_shapes.py`, `test_evidence_basis.py`, `test_j50_refusals_are_legible.py`, `test_guide_examples.py`, `test_tester_tools.py`.
- **Strict xfails for J-38: none.** `grep xfail` filtered for session/J-38/fetched returns nothing. Nothing pins the open gap red.

## 4. Design options

Baseline for "fail-closed direction" = **what users get today**, which is the unscoped default (the skill never passes `--session-id`).

### (a) Gate takes a required session id and grounds only on matching records (filter at load)
- **Mechanism:** `load_store(...)` then `{k: v for k, v in store.items() if v.session_id == sid}`; the skill passes `$CLAUDE_CODE_SESSION_ID`.
- **Files:** `ground_check.py` (main + filter), SKILL.md, assure-verify.md. No hook change.
- **Fail-closed?** **Mixed.** Foreign `[S2]` -> UNVERIFIED_CITATION (closed). But it shrinks the contradiction `source_texts` and the blanket-word denominator, so an absence claim that today is refused by another session's contradicting text, or by the blanket-word gate, can certify (open). This is D-54 exactly. Missing env -> empty id -> existing R15-01 guard refuses (closed).
- **Honest cost:** a draft researched yesterday and verified in a new session refuses every citation (remedy: `claude --resume`, which keeps the id, or re-fetch). It also overturns a recorded decision and breaks its guard test.
- **Escalation:** #1 (Error-B direction on the absence path); also contradicts D-54. Not #4.
- **Tests:** foreign-cite red test; D-54 counter-example (contradiction lives only in a foreign record). That second test would *pass the bad behaviour*, which is the problem.

### (b) Hook writes per-session store files
- **Mechanism:** the hook writes `.assure/sessions/<session_id>.jsonl` (blank id -> `_unattributed.jsonl`, which never matches). The skill passes `--store .assure/sessions/$CLAUDE_CODE_SESSION_ID.jsonl --session-id $CLAUDE_CODE_SESSION_ID`. `assert_single_session` is unchanged and now passes by construction. Labels must stay **globally unique across files**: `next_source_id` must scan the whole directory under one lock. Otherwise yesterday's `[S2]` silently resolves to *today's* S2, a different document.
- **Files:** `capture_hook.py` (`_resolve_store_path` takes the event), `capture_core.py` (`next_source_id` over a directory; lock moves to the directory), SKILL.md, assure-verify.md, README/guide. Migration: the legacy single file is no longer read by default.
- **Fail-closed?** **Mixed, and in verdict terms identical to (a).** A session-pure file is the filtered store. Location does not change the math: foreign contradiction text is gone (open on absence); foreign citations do not resolve (closed). It does automate the remedy the refusal message already sanctions ("point --store at a fresh file").
- **Honest cost:** as for (a). The directory grows one file per session. `CEILING:` `next_source_id` becomes O(all files) per capture under one lock; upgrade by keeping a high-water-mark sidecar.
- **Escalation:** **#4** (hook change; the installer path writes into user repos) and #1.
- **Tests:** hook writes to the per-session path; blank id -> unattributed file -> gate refuses; labels unique across two session files; concurrent-session test (`test_capture_concurrency.py` pattern); stale `[S2]` -> UNVERIFIED_CITATION.

### (c) Gate refuses mixed-session SUPPORT (cited sources plus the absence basis); refutation stays whole-store. **RECOMMENDED**
- **Mechanism:** the skill always passes `--session-id "${CLAUDE_CODE_SESSION_ID}"`. When it is empty, the existing R15-01 guard refuses, so fail-closed comes free. In the gate, scoped mode replaces the whole-store raise with two **conjunctions** on the existing verdict:
  1. a cited source whose `session_id != sid` (blank included) -> refuse the claim (reuse UNVERIFIED_CITATION, or a new violation-class verdict `FOREIGN_SESSION_CITATION` for legibility). Hook at the `:7077` choke point.
  2. an ABSENCE claim when the store holds **any** non-`sid` record -> UNVERIFIED_ABSENCE. This takes no subset of the store, so `check_absence`'s two arguments are never shrunk and D-54 is honoured. `test_enforcement_does_NOT_filter` still holds.
  Everything that refutes (contradiction texts, self-source identity, E2, R3) keeps reading the whole store, unchanged.
- **Files:** `ground_check.py` (`score_report` takes the id, not a bool; the two conjunctions), SKILL.md step 2 and lines 120-121, assure-verify.md line 18, ALPHA-TESTER-GUIDE J-38/J-49. **No hook or installer change.**
- **Fail-closed?** **Strictly, relative to today's default.** Both changes are an AND on an existing yes, so a verdict can only move toward refusal (the repo's own "conjunction can only turn a yes into a no" idiom). A pure single-session store gives byte-identical verdicts to today's unscoped run.
- **Honest cost:** (i) yesterday's research + a new session -> every citation refused (remedy: `--resume`, verified to keep the id, or re-fetch). (ii) In any reused project dir, **every absence claim refuses** until the user starts a fresh store. This is an Error-A rise on absence rows; the corpus has 7 ABSENCE rows, so it is measurable. (iii) A forked session refuses inherited evidence.
- **Escalation:** not #4. Under the **literal** text of #1 any Error-A/B change escalates. Under the unratified 2026-08-30 reading (fail-closed is within authority) this is the only option of the four that qualifies.
- **Tests (each proven red on 572aa4a first):**
  1. store {S1 sess-A, S2 sess-B}, draft citing a verbatim [S1], run as the SKILL invokes it with sid=sess-B. Today: PASS 100.0 (red). Fixed: not PASS, claim refused.
  2. Control: the same draft citing [S2] -> PASS.
  3. A cited blank-session record -> refused.
  4. An absence claim on a mixed store -> UNVERIFIED_ABSENCE. Control: a pure store -> the verdict equals the unscoped verdict.
  5. **Monotonicity property over every corpus store:** stamp all records with one sid, then scoped == unscoped verdict-for-verdict (no collateral change). Re-stamp a random subset foreign, then scoped is never more permissive than unscoped on any claim.
  6. Contract test (`test_plugin_contract.py`): the SKILL.md command line contains `--session-id "${CLAUDE_CODE_SESSION_ID}"`; the banned-phrase list loses SKILL.md:120-121.
  7. Calibration rerun: Error-A/B on the stamped corpus. The delta must be 0; anything else is a finding.

### (d) Real fetched_at + max-age window
- **Mechanism:** stamp a UTC time in the hook; the gate refuses records older than N hours.
- **Files:** `capture_hook.py` (wall-clock), `ground_check.py` (`now()` in the verdict path), the threshold.
- **Fail-closed?** **No.** Time is not identity: two sessions inside the window still mix, and concurrent sessions in one dir mix by definition. Clock skew, and a missing or garbled timestamp, need their own refusals. It puts wall-clock into the deterministic gate, so verdicts stop being reproducible from (draft, store), which the moat depends on.
- **Honest cost:** a user who researched 25 h ago in the *same resumed* session refuses, while a different session 5 min ago passes. That is wrong in both directions.
- **Escalation:** #4 (hook) + #1. The repo already withdrew this (test_session_scope.py:9-14). **Reject.**

## 5. Recommendation

**(c).** Of the four, it is the only one that is fail-closed by construction against what users get today. It adds two conjunctions and filters nothing, so D-54 and its guard test stand. It needs no hook or installer change (no Escalation #4). And the identity it relies on has been checked end to end: the hook stdin `session_id` equals `$CLAUDE_CODE_SESSION_ID` as a Bash command sees it, including subagents and `--resume`. (a) and (b) produce the same verdicts as each other and both reopen D-54's absence-path hole. (b)'s only advantage is that absence claims can certify in a reused project dir. Adopt it later **only if** the measured Error-A rise on absence rows from (c) is judged too high. It would then be an Escalation #4 decision with a number behind it.

**The load-bearing assumption.** A **plugin-registered** PostToolUse hook in an **interactive** session receives the same `session_id` that the skill's Bash sees as `$CLAUDE_CODE_SESSION_ID`, on the Claude Code versions users run. The probe verified it for a `--settings` hook in `-p` mode on 2.1.337 and for the env var on 2.1.299. The plugin route in an interactive session was not observed. If it is wrong, (c) fails closed: every citation refuses, so nothing false passes, but the product becomes unusable. The fix would then move to the capture side. Verify with one interactive `--plugin-dir` session whose store record session_id is compared to `echo $CLAUDE_CODE_SESSION_ID`.

**Also fix regardless of option (claim surfaces):** `SKILL.md:120-121` ("store is per-session") contradicts `SKILL.md:49-55`. `assure-verify.md:18` ("captured ... during this session ... automatically") overclaims. `SKILL.md:43-48` "hooks never fire in `claude -p`" was contradicted by the 2026-12-12 probe on 2.1.337 (settings-registered hook); re-check it for the plugin route.
