# OVN-1128-M4 adversarial review (findings, appended as I go)
BASE ~/vibe-coding/Agents/ai-ovn1128-cm @8953e31, CAND ~/vibe-coding/Agents/ai-ovn1128-m4 @6581148.
Static read: capitalized(i) = aligned OR i>=len(original_words) OR base reading -> superset of base's True; None -> return True.
Capital only matters for len(words)<=2, i=1 last, predicate ending in "s". So per-heading CAND refuses >= BASE, by construction, except where BASE raised.
Open question tested empirically: can promotion of a heading to FACTUAL ever make the gate MORE permissive? (it is uncited -> expect UNCITED)

## Results so far
- In-process differential fuzz of `_e2_heading_asserts` (both modules loaded side by side), seeds 0-4,7: ~1.40M distinct headings. LOOSEN (base True, cand False/raise) = 0. CAND raise = 0. BASE IndexError ~2.9k, every one -> CAND True (refused). Tightenings ~3.7k.
- CLI probes (heads.json, 228 headings, `## h\n\nBODY [S1].`): 0 blockers, 0 cand raise, 3 base crashes -> cand FAIL/UNCITED, 10 tightenings.
  - 8 tightenings are the intended fix (`_ bank Fines`, `__ bank Charges/FINES/Leaks` etc.: base read the capital of `bank`; plain `bank Fines` is already FACTUAL on base).
  - 2 honest costs via the None branch: `ıẞ̇ acme`, `ß̇ folds` (PASS -> FAIL). Mechanism: casefold gives "s"+U+0307; `_tokenize` re-NFKCs after casefold and composes U+1E61 (one \w char), the cased path does not -> token lists differ -> None -> refused. So the None branch IS reachable with 2-codepoint input (builder's "defensive only" claim holds only for single codepoints).
- Static: capitalized(i) = aligned OR i>=len(original_words) OR base term -> monotone superset of base; `upper` length == folded string length by construction so `upper[match.start()]` cannot IndexError; `capitals[i]` safe since token lists are equal when not None.
- CLI probes round 2 (d2.json, 30 drafts: atx / setext / heading+ungrounded body / two headings sharing the e2 cache / cited heading x 6 headings): 0 BLOCKER, 0 CAND raise; every DIFF is stricter (base crash -> FAIL, or PASS -> FAIL, or score drop within FAIL). Promotion to FACTUAL yields UNCITED, which never improved a gate.
- Early `return True` on None runs before cache["words"] is filled: no stale-cache effect (cache filled by the next heading from the same sources).

## Verdict
0 BLOCKERS. 258 CLI probes + ~1.40M in-process differential headings. Honest cost: 2 CLI headings (`ıẞ̇ acme`, `ß̇ folds`) refused through the None branch; ~3.7k fuzz tightenings, mostly the intended re-read plus None-branch refusals on decompose/recompose sequences (sharp s / dotless i + combining dot).
Load-bearing assumption: a promoted heading always lands UNCITED (violation class), so promotion cannot lift a gate; observed in every probe, not proved over score_report.
