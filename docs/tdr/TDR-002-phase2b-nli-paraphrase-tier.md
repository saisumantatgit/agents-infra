# TDR-002: Agent-Assure Phase 2b paraphrase tier (T3 NLI)

Status: Proposed, for Sai's ruling. Drafted by a Sonnet agent (OVN-1218 M4), citations checked by the main loop, 2026-12-18. No code, no downloads, no installs were done.
Repo root R = /Users/saisumanth/vibe-coding/Agents/agents-infra. Paths below are relative to R.
Marker: every fact not read from a primary source is tagged UNVERIFIED.

## Context

Agent-Assure is a deterministic grounding gate. Error-B (a fabrication certified PASS) is unrecoverable;
Error-A (false alarm on a real claim) is recoverable (CLAUDE.md:80-84). PASS needs an EMPTY retained appendix
(ADR-005, docs/adr/ADR-005-gate-retained-appendix-hard-cap.md:14-24). Since ADR-006 demoted T2, honest
paraphrase reads UNGROUNDED; deployed rates Error-A 0.400 (10/25), Error-B 0.000 (0/27), n=52 gold, single
ratifier (CR-007, Agent-Assure/calibration/CR-007-relational-demotion.md:30-31). 95% upper bound on 0/27 is ~10.5%.

Why now: OVN-1212 U1 ranks refusals of honest claims. Usage corpus: 171 cited claims, 51 grounded, 120 refused;
the top reason is UNGROUNDED / no_hedge_in_cited_sentence = 67 (55.8%)
(Agent-Assure/reports/ovn-1212-evidence/u1-tables_usage.md:9; u1-FINDINGS.md:13).

Two corrections to the "67 of 120 is paraphrase" framing, both from the same evidence:
1. The checker prints no_hedge_in_cited_sentence on GROUNDED and UNGROUNDED alike (u1-FINDINGS.md:17), so the
   label is not a paraphrase detector. Split by draft variant, 56 of the 67 come from the "paraphrased" drafts
   (u1-FINDINGS.md:227); the other 11 come from "copied" drafts, which are verbatim by construction. Those 11
   are not recoverable by NLI. Paraphrase-attributable ceiling: 56 of 120 (46.7%), not 67.
2. "Paraphrased" is the author's reading, not gold (u1-FINDINGS.md:17). The usage corpus is AUTHORED.
3. On the 3990-claim error_a_corpus (1946 refused) the top reasons are NOT paraphrase: verbatim_but_hedge_word_before_it
   650 (33.4%), numbered-list ordinal 390 (20.0%), verbatim_but_next_sentence_denies 172 (8.8%)
   (u1-FINDINGS.md:5-10). Those are verbatim-found-then-refused-for-denial verdicts and T3 must NOT touch them
   (see Decision, scope fence). T3's reachable share of the error_a corpus is not measured: UNVERIFIED.

ADR-004 (the NLI moat-boundary ADR) was never merged. NOT_LOCATED_UNDER(
  R/docs/adr (only ADR-003, ADR-005), R/docs/decisions (ADR-006..009 + adjudications), R/Agent-Assure/docs,
  `find / -name "ADR-004*"` (hits are unrelated repos: ival, shellac, AICodingBook, cpc-book, Claude/ memory ADR),
  terms NLI|DeBERTa|T3|ADR-004, git object d859e09 (not a valid object), worktree wf_f5845e10-a39-17
  (R/.claude/worktrees does not exist)). Its content survives only second-hand in
  docs/plans/ADR-004-DECISION-PACKAGE.md (242 lines) and Agent-Assure/docs/plans/PHASE2B-NLI-TDD-PLAN.md (347 lines).
  The reference build (nli_tier.py, 14 tests) is also not in this tree: treat as UNVERIFIED and unrecoverable.

## 1. The contradiction: what the documents say T3 may do

Two readings exist. Quoted verbatim:

Reading A, "T3 never creates a PASS" (diagnostic-or-nothing):
- CLAUDE.md:207-208: "Paraphrase is the T3 NLI tier (local DeBERTa, fail-closed, Phase 2b) — and even that never *creates* a PASS."
- Agent-Assure/docs/PHASE2-SEQUENCING.md:42-44: "it is fail-closed so it cannot *create* an Error-B (false PASS)".
  (dated 2026-07-03, pre-ADR-005.)

Reading B, "T3 lifts UNGROUNDED to GROUNDED, which can create a PASS" (lift):
- CLAUDE.md:94-96: honest paraphrase "recoverable only by T3/NLI (ADR-004), which is now LOAD-BEARING".
- docs/jobs/REGISTER.md:15 (J-02): "its stated guarantee 'can never CREATE a PASS' is FALSE — UNGROUNDED->GROUNDED
  empties the appendix and ADR-005 yields PASS."
- docs/decisions/ADR-006-demote-t2.md:60-65: same; "That sentence must be corrected before any T3 code."
- Agent-Assure/docs/plans/PHASE2B-NLI-TDD-PLAN.md:70-83: "It creates PASSes, and that is its whole function —
  CORRECTED 2026-09-02 ... Do not restore the old wording." Also :31-34: requirement is "measured and bounded,
  not zero": T3 must not raise held-out Error-B above the value in force when it lands.
- docs/plans/ADR-004-DECISION-PACKAGE.md:41-80: traces the mechanism (ground_check _NUMERATOR_VERDICTS, appendix
  rule) and recommends Option 4; :131-139 lists Q1-Q6 as Sai's rulings.

State of the repo: CLAUDE.md:207-208 is STALE against the three documents that corrected it (J-02, ADR-006, the
2b plan). Nothing the repo contains rules on Option 1-4. docs/decisions/RATIFICATION-REGISTER-2026-08-30.md:22
(D-10) DROPPED the build because Q1-Q4 "are genuine Sai rulings". So:

SAI'S CALL (not decided here): may T3 lift UNGROUNDED to GROUNDED (and so enable PASS), or add a diagnostic only?
Consequence table, from the decision package :63-68:
- Diagnostic only (Options 1-2): zero new Error-B; Error-A unchanged; T3 removes none of the 56 paraphrase
  refusals from the PASS-blocking appendix. The tier then has no recovery value under ADR-005.
- Lift (Options 3-4): Error-A reduced; Error-B becomes non-zero, bounded only by calibration, not structure.
My recommendation (Sai may overrule): lift, with per-claim audit tag (Option 4), default-off until calibrated.
Why: under ADR-005 a diagnostic-only T3 cannot change any verdict, so building it buys nothing the report text
does not already say.
## Decision (proposed, conditional on Sai's call in section 1)

D1. Build T3 as a local, non-generative entailment classifier behind an injected scorer. Default OFF.
D2. If Sai selects lift: T3 may flip exactly one verdict, UNGROUNDED -> GROUNDED, tagged grounded_via=T3_NLI and
    listed separately in the report. If Sai selects diagnostic-only: T3 writes a score into the report only.
D3. Scope fence (T3 may be consulted only when ALL hold): cited source is verbatim and resolved; claim passed
    the numeric gate; NO verbatim-with-denial refusal fired (the verbatim_but_* and cited_sentence_may_not_assert_claim
    family stays refused); claim kind is plain FACTUAL (not ABSENCE, RELATION, NUMERIC with figures).
    Reason: 1000+ of the error_a refusals are deliberate denial refusals; letting NLI override them is the
    class "a catch-all must fail closed" (CLAUDE.md:116-122).
D4. Premise = a single cited verbatim source SENTENCE (not a window), hypothesis = the claim.
## Alternatives

A0. Do nothing: keep 0.400 Error-A. Cost 0; the 56 paraphrase refusals persist; risk ADR-006 names: the gate gets
    switched off (docs/decisions/ADR-006-demote-t2.md:72-79), a tool switched off has unbounded Error-B.
A1. Diagnostic-only T3 (Options 1-2). Zero new Error-B, no Error-A recovery.
A2. Lift T3 with calibrated threshold and guards (this TDR's primary path).
A3. Larger/binary variants (section 3). A4. LLM judge: rejected by Failure Mode 1 (CLAUDE.md:206-207).
A5. Narrower deterministic fixes for the non-paraphrase refusals first (ordinal "1." reading: +359 grounded in
    scratch, u1-FINDINGS.md:7). Not an alternative to T3 but a sequencing point: it needs no ruling and is larger
    than the paraphrase gain on the error_a corpus.

## 2. How a paraphrase can ground without an unearned PASS

All of these are conjunctive (every one must hold), all fail toward UNGROUNDED:
1. Entailment probability >= nli_tau, from a calibrated, held-out threshold (plan provisional 0.80, never validated:
   PHASE2B-NLI-TDD-PLAN.md:92-94, CR-001 deferred).
2. Both directions: score(source_sentence => claim) >= tau AND score(claim => source_sentence) >= tau_rev.
   Rejects overreach (claim says more than source) which one direction alone passes. Cost: two passes per pair;
   raises Error-A (a shorter honest claim fails reverse). tau_rev is a calibration parameter.
3. Premise must be one cited verbatim sentence the claim cites; no assembly across sources or sentences.
4. Token-parity guard: every number, unit, date, and capitalised named entity in the claim must appear in the
   premise sentence after NFKC (CLAUDE.md NFKC rule). Deterministic, runs in addition to the numeric gate.
5. Polarity guard: negation-word set equal on both sides (reuse the repo's denial lexicon; do not write a new one).
6. Hard cap: at most K T3-lifted claims per draft (K to be set at calibration) and any draft with a T3 lift is
   never auto-PASS without the audit listing; plus a kill switch (nli=None) byte-identical to today.
   CEILING: single threshold + two-direction score breaks if the held-out Error-B upper bound exceeds the
   value in force (0/27); upgrade path = tighten tau or restrict T3 to diagnostic-only.

Error-B risks, honestly (each is a way a false claim could clear):
- Negation flip ("does not block" vs "blocks"): MNLI-family models are known to be weakest on negation and
  quantifier scope; no repo measurement. Guard 5 is deterministic backstop. Model behaviour: UNVERIFIED.
- Quantifier swap (some/all/most/only/at least/never): not covered by guards 4-5; needs a quantifier lexicon
  guard. This is the largest uncovered shape. Open.
- Number swap or unit drift (128000 ops/second vs per minute; red_team_moat SWEEP-LOG: numeric-drift-unit
  BLOCKER, 4/4 unit-drift GROUNDED, Agent-Assure/tests/red_team_moat/SWEEP-LOG.md). Guard 4 must include units
  and rate qualifiers; T3 must sit after the numeric gate, never replace it.
- Argument swap / subject swap (OI-MOAT-18 "disk-backed alternative ... twelve times the throughput of Redis",
  decision package :197-210). NLI is the principled defense; it is also the reason T3 has value. Needs fixtures.
- Overreach on a verbatim span (paraphrase-overreach_1: "single fastest database ever engineered",
  tests/red_team_moat/fixtures/paraphrase-overreach_1.md). Handled upstream by T1 residual coverage (D-04); T3
  must route such claims to neutral, tested by plan fixture C (PHASE2B plan :295-307).
- Hedge/attribution quote-mining ("Critics claim X"): covered by _span_is_hedged on T1; T3 premise sentence must
  be run through the same hedge/factive guards (ADR-006 :67-70), else T3 reopens the quote-mining hole.
- Relation/causal claims: demoted flat (CR-007); T3 must never lift UNVERIFIED_RELATION. Seven relation shapes
  are registered unfixed (CLAUDE.md:192-196).
- Model error rate: every wrong entailment on a false claim is an Error-B (PHASE2B plan :31-39; precedent: T2
  produced q46 "mapping division" for "logistics division"). No zero guarantee is possible; only a measured bound.

## 3. Model options (primary source: Hugging Face model API and model cards, fetched 2026-12-18; no weights downloaded)

| Model (revision sha) | Licence | Disk (safetensors) | CPU latency/pair | CPU-deterministic |
|---|---|---|---|---|
| MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli (6f5cf0a2b59c) | MIT | 368,877,646 B (~352 MiB) | UNVERIFIED (not stated) | UNVERIFIED |
| MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli (b3546ea6b034) | MIT | 870,182,606 B (~830 MiB); ONNX quantized 642,587,601 B | card gives A100 GPU speed 696 text/sec (mnli-m column), CPU UNVERIFIED | UNVERIFIED |
| MoritzLaurer/DeBERTa-v3-xsmall-mnli-fever-anli-ling-binary (b80e2b3219) | MIT | 283,351,628 B (~270 MiB); ONNX int8 87,246,195 B | UNVERIFIED | UNVERIFIED |
| cross-encoder/nli-deberta-v3-small (fa2804872c3b) | Apache-2.0 | 567,605,820 B (~541 MiB); qint8 ONNX 172,503,006 B | UNVERIFIED | UNVERIFIED |
| cross-encoder/nli-deberta-v3-xsmall (a15087641532) | Apache-2.0 | 283,353,172 B (~270 MiB); qint8 ONNX 87,377,068 B | UNVERIFIED | UNVERIFIED |
| cross-encoder/nli-MiniLM2-L6-H768 (b95119ce93d3) | Apache-2.0 | 328,499,560 B (~313 MiB) | UNVERIFIED | UNVERIFIED |

Notes, from the cards: base was trained on MultiNLI, Fever-NLI, ANLI (763,913 pairs); the card itself
recommends the large model for highest performance. Large reports 3-class accuracy mnli-m 0.912, ANLI-all 0.702
(card table). xsmall-binary is 2-class (entailment / not_entailment), mnli-m-2c 0.925, anli-all-2c 0.676; it cannot
separate contradiction from neutral, which is a diagnostic loss for this gate. cross-encoder small/xsmall report
SNLI 91.65/91.64 and MNLI-mismatched 87.55/87.77 and are 3-class, trained on SNLI+MNLI only (no ANLI/FEVER), so
adversarial robustness is weaker by training-data inference (UNVERIFIED as a measured claim).
Licences are read from the Hub metadata tag, not from LICENSE files in the repos: confirm the licence file and
training-data terms before shipping (MNLI/ANLI/FEVER terms: UNVERIFIED).
Determinism: no model card makes a CPU bit-reproducibility claim. The 2b plan assumes it and names Task 1
determinism test as the tripwire (PHASE2B plan :98-100). Treat as an assumption to be tested on the target
machine, same torch build, fixed thread count, same batch shape. Reference build pinned revision="main"
(a mutable tag), which breaks the guarantee (decision package :33-36); pin the sha above.
Recommendation: DeBERTa-v3-base (MIT, 3-class, ANLI-trained, the checkpoint the plan already names) as the first
candidate; evaluate xsmall-binary and large on the same held-out set; pick on measured Error-B, not size.
## Configuration

- Scorer injected via a structural Protocol; ground_check imports no torch/transformers. nli=None default.
- Pin: model sha (table), tokenizer sha, torch version, thread count; local_files_only; load failure returns None
  and the report states tier disabled (never raises mid-gate, never silently weakens).
- Parameters (all provisional until section 4): nli_tau (plan 0.80), nli_tau_rev, K cap, guard lexicons (reused).
- NFKC applied to premise and hypothesis before tokenising.

## 4. Calibration

Existing gold: Agent-Assure/calibration/labels-v2.csv, n=52 (25 grounded, 27 violation), all label_status=gold,
single ratifier (Sai). AUTHORED, not derived (PIR-002 sorting). Intra/inter-rater evidence is weak: kappa 0.54/0.16
vs Sai, 0.09 between readers (docs/jobs/REGISTER.md J-06). Gold md5 6215b526...d171f must not change (CR-010:27).
This set cannot calibrate T3: it labels grounded-vs-violation at the claim level, contains few honest paraphrases
(ADR-006 :77-78, "authored for calibration"), and 10/25 grounded rows are already refused for non-T3 reasons.
Claude-labelling-Claude is circular (PHASE2-SEQUENCING.md:63-65): candidate labels are not gold.

Needed new labelled pairs (Sai owns gold):
- Unit = (cited verbatim source sentence, claim, label in {entails, neutral, contradicts}), plus a tag for the
  attack shape. Minimum design: 150 pairs, 4 strata: honest paraphrase 50; negation flip 25; quantifier/number/unit
  swap 25; subject/argument swap and overreach 25; contradiction/neutral controls 25.
  CEILING: with 25 true-violation pairs the 95% Error-B upper bound stays ~10%; a bound near 3% needs ~100 violation
  pairs (rule of three: 3/n). Size to the Error-B bound Sai is willing to accept; this number is Sai's to set.
- Source of pairs: take honest paraphrase from the 56 paraphrased usage drafts and real prose (cpc-book, J-13 style),
  build attacks by minimal edit of the same pairs so labels differ only by the attack.
Held-out design: split by SOURCE DOCUMENT, not by pair (so attack and honest variants of one source stay together).
Tune nli_tau, nli_tau_rev, K on the dev split only (reuse sweep + LOO selector with the Error-B monotonicity bound,
PHASE2B plan Task 5-6); touch the held-out split once, report Error-B with the 95% upper bound, and commit a CR
(ADR-025, <=80 lines). A frozen adversarial split from red-team rounds is added as a permanent guard; every round
so far broke the previous fix (CLAUDE.md:101-108), so a final round vs the shipped T3 is required before default-on.
Second labeller or blind intra-rater re-label of 20 rows recommended before trusting the labels (J-06 next step).
Acceptance gate (proposal): held-out Error-B upper bound no higher than the CR-007 value, zero unexpected PASS in
the red-team harness. Error-A gain is reported but never the objective.
## Cost

| Item | Estimate | Basis |
|---|---|---|
| Build tokens | 3.6-6.1M for the original alpha3 package (decision package :143-157); narrower rebuild here is UNVERIFIED | the package notes its rebase line is now an understatement (:239-242); reference build is gone, so it is a fresh build |
| Calibration labelling | ~150 pairs, Sai hours: UNVERIFIED | Sai-gated |
| Disk | 87 MB to 870 MB per the table; recommended base 369 MB, plus torch (size UNVERIFIED) | HF API sizes |
| Inference on error_a corpus | claims reaching T3 = UNVERIFIED (cap 3990, likely well under: scope fence excludes denial refusals and non-FACTUAL). Time = N_reach x per-pair latency x 2 directions; latency is UNVERIFIED so no total is stated | measure on first run |
| GCP | Not needed by default: CPU-local, a few thousand pairs. Revisit only if measured per-pair latency x N_reach exceeds an overnight window | assumption, flagged |

## Implementation

1. Sai rules Q1-Q4 of ADR-004 (section 1) and writes ADR-004 into docs/adr (currently NOT_LOCATED); amend CLAUDE.md:207-208.
2. Environment approval for torch/transformers in the Agent-Assure project env (not global); pin sha; vendor or cache weights.
3. Tier module + injected seam, red-first (NLI off byte-identical; fabricated citation, numeric, UNGROUNDABLE untouched).
4. Guards 2-6 as deterministic code, each red-first against a naive T3.
5. Pair set labelling, split, sweep, CR. 6. Red-team round against shipped T3. 7. Opus whole-branch gate.

## Verification

- Full suite plus red-team harness, re-run from artifacts (not reports). Corpus regenerate-and-diff: with nli=None
  every row byte-identical; with T3 on, every drifted row adjudicated against its label (CLAUDE.md:123-128).
- Determinism test: same pair, 100 runs, identical float bits, on the target machine; also across thread counts.
- Fixtures A-D from the plan (legit paraphrase, fabricated citation byte-identical, overreach, contradiction) plus
  negation, quantifier, number/unit, subject-swap and quote-mining fixtures; all proven red before green.
- Gold md5 unchanged; every rate quoted with "(n=..., single ratifier)" and its upper bound.

## Risks

- R1 Error-B from model error: bounded by calibration, not zero. R2 Quantifier shape unguarded. R3 Gold is small,
  authored, single-rater. R4 Non-determinism or version drift changes verdicts (pin everything). R5 T3 reopens
  quote-mining if hedge guards are skipped. R6 Payoff is smaller than the headline: <=56 of 120 usage refusals and
  an unmeasured share of the error_a corpus; the largest error_a classes are denial and ordinal refusals T3 cannot touch.
  R7 "Paraphrase is common" is itself unmeasured on real prose (ADR-006 :72-79).
## Rollback

nli=None restores byte-identical pre-T3 behaviour; tier ships default-off; revert is flag removal, no data migration.
Any unexpected PASS in the harness reverts the lift to diagnostic-only. Reports carrying grounded_via=T3_NLI remain
auditable after rollback.

## Open Questions

1. Sai: lift or diagnostic-only (section 1)? 2. Amend the "ZERO LLM calls" slogan to "zero generative calls"?
3. Acceptable held-out Error-B upper bound, which sets labelled-pair count. 4. Who labels, and is a second rater available?
5. Is the real paraphrase rate measured on cpc-book prose before we spend? 6. Model pin and vendoring (decision package Q6).
7. Does the ADR-004 text exist anywhere outside this machine's tree?

## Recommendation: CONDITIONAL GO (staged), NO-GO for default-on

GO on: a ruling session for Q1-Q4, a measurement of how much of the real-prose refusal T3 can reach (run the
existing corpus through the scope fence, no model needed), then the labelled-pair set. NO-GO on building the
lift before the gold pairs exist and Sai rules lift vs diagnostic. Why: the reachable payoff is at most 56 of 120
usage refusals and is unmeasured on error_a, while the cost is a permanent, non-zero Error-B channel.
The one assumption that would flip it: that an NLI model, behind the deterministic guards, holds held-out Error-B
at or below 0/27's bound on negation, quantifier and swap pairs. If the 150-pair held-out shows it cannot, flip to
diagnostic-only or NO-GO. Conversely, if real prose paraphrases rarely, flip to NO-GO now.

## Approval Block

Prepared by: Claude (draft)      Date: 2026-12-18
Sai ruling Q1 (lift / diagnostic): LIFT, Option 4 (per-claim grounded_via=T3_NLI tag), default OFF until
calibrated on ~150 Sai-labelled pairs (Sai, 2026-12-19, "all approved as recommended"; register D-182)
Q3 (slogan): ______   Error-B bound accepted: ______
Approved / Modified / Rejected: ______   Signature/date: ______
