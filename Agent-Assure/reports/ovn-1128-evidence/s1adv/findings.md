# OVN-1128-S1 adversarial review (last gate)
BASE=ai-ovn1128-mainnow df36d70; CAND=ai-ovn1128-s1 f93e00d. Started 00:03 IST.
## Static read
- numeric_ok: CAND adds only `continue`s (veto marks, change licence) and one extra `return False` (suffixed dates). Licence/bound only relax the NEW veto, not the R5 checks -> monotone by structure.
- spelled runs: CAND partition is coarser than BASE (every BASE join implies CAND join); claim phrase = whole CAND source run implies each BASE sub-run is a whole BASE source run -> monotone on paper. Verify empirically.
- Crash candidate: _MAGNITUDE_MARKS[_MAGNITUDE_WORD_CANON[mag.group(1).casefold()]] — IGNORECASE regex may match a char whose casefold is multi-char (U+0130 'İ'), -> KeyError.
- Perf candidate: chained `\s*` optionals in _RANGE_END_* regexes over 64-char windows.
## BLOCKER 1 (crash): KeyError in _form_veto_marks magnitude lookup
Repro (run_crash): src "granted 7 trıllion yen" (dotless ı U+0131), claim "granted 7 yen" -> BASE PASS:GROUNDED, CAND traceback KeyError: 'trıllion'.
Cause: _MAGNITUDE_AFTER_RE is IGNORECASE; Python re matches ı/İ against i, NFKC leaves ı/İ, casefold() gives 'trıllion' / 'mi̇llion' not in _MAGNITUDE_WORD_CANON. Fix: canonicalise via the regex alternative (e.g. map by lowercase of matched group with ASCII-only check, or re.ASCII flag on that regex, or .get() -> refuse/fail-loud with ValueError naming the word).
## MAJOR non-blocker: regex cost on whitespace runs
_ALT_HIGH_BEFORE_RE / _RANGE_END_HIGH_BEFORE_RE / _RANGE_END_HIGH_TO_BEFORE_RE: chained \s* optionals. 100 figures each followed by 60 spaces: BASE 0.03s, CAND 8.0s; 40 newlines x100: BASE 0.01s, CAND 1.75s. Bounded by the 64-char window (~80ms/figure worst) so linear in figure count, but a large padded table source -> minutes. Fail-safe (no PASS), not permissive.
## Probe runs (adv_harness.py = s1/probe_harness.py store/draft shape + crash capture)
- run_main.txt: 341 own probes (spelled runs, licences, 14 currency glyphs + 7 codes, 14 dashes, NFKC, 8 date suffixes, 15 group fragments). looser=0, crash=0, honest_cost=3 (sp7/sp8/sp17), fab fixed 105.
- run_c2.txt: all 9 C2-probes-adv*.json incl. adv3-r1..r3 (295 probes; files identical in both trees). looser=0, crash=0, honest_cost=1 (hc_through_year, builder-declared); hon/diff kinds unchanged.
- run_p2.txt: 62 probes (26 honest verbatim spelled sentences, 20 honest digit forms, 16 dotless/dotted-i). looser=0, crash=4 (trıllion / trİllion, source AND claim side), honest_cost=10.
- run_crash.txt: first crash repro.
TOTAL 703 probes. More permissive than BASE: 0. Crash where BASE does not: 4 (+1 in run_crash).
## Static monotonicity confirmed empirically
numeric_ok veto/licence/date additions and the coarser spelled partition produced no BASE-refuse/CAND-ground case in 703 probes.
## HONEST COST (material, not a blocker): verbatim copies of "N and a half/quarter ..." refused
CAND merges the SOURCE run "two and a half" into one run, but the claim decomposer splits the draft sentence at "and a" into "... enrolled two [S1]" + "a half years ...", so the claim fragment "two" is no longer a whole source run. Verbatim honest sentences now FAIL:UNVERIFIED_NUMBER: "served two and a half years in office", "raised three and a half million pounds", "waited two and a half hours", "ran for three and a half miles", "lasted six and a half weeks", "cost ten and a half million dollars", "took twelve and a half days", "aged four score and seven years", "earned two and a half times more", "sold two and a half lakh units", plus sp7/sp8/sp17. 13 honest identical-text losses. Builder's probes did not include a verbatim honest "N and a half <noun>".
