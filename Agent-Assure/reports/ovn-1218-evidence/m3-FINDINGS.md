# OVN-1218 M3 findings

## Stop: installer dependency fallback

Agent-Assure/install.sh:36 runs `uv sync` but falls back to `uv pip install syntok pyyaml` if sync fails. That fallback omits markdown-it-py and mdurl; with the requested unconditional renderer import, an installation taking that path will fail the ground_check import in the sanity check at lines 40–42 instead of provisioning the new runtime dependency. Installing the dependency reliably therefore requires changing the parked installer fallback. The task explicitly says to stop if install.sh needs a change, so no probe, checker, dependency, lockfile, corpus, or suite changes were made.

## Resumed under D-173

The user explicitly directs proceeding without modifying install.sh; the fallback omission remains queued. Initial `uv sync --locked` using the required scratch cache failed because DNS/network access is unavailable. A pre-existing local uv cache is being examined for an offline reproducible run. No implementation edits have been made.

## Step 1: main baseline (187c1dc)

Harness: `tmp/probe.py`, matching the R3 test's real-CLI JSON store harness; full verbatim output: `tmp/probes-before.txt`. The following all returned gate PASS and claim GROUNDED: empty link `[](not)`; HTML `<not>`; struck word `~~not~~`; struck entire claim; ❌ prefix; 🚫 prefix; and split-link comment `[](.<!--)not[](-->)`. A normal `<!-- not -->` comment returned FAIL/UNGROUNDED in this probe. These are measured shapes, not an exhaustive guarantee for every variant. Parser package files were copied from an existing local cache to the requested scratch directory after the network failure.

The permanent regression tests were run on main: **7 failed** in 0.62s, each because the attack certified PASS. Full output: `tmp/red.txt`. Baseline error_a: 2044/3990, 5 PASS, wall 34.72s (`tmp/error-a-before.txt`, raw `tmp/error-a-before.json`).

## Offline lock blocker and partial honest-twin measurement

`uv lock --offline` failed because `syntok` has a cached unpacked wheel but no cached registry metadata; plain `uv lock` also failed after retries because DNS to pypi.org is unavailable. The original `pyproject.toml` was restored rather than leave it inconsistent with `uv.lock`. Network access or an authentic populated uv registry cache is needed to run the required lock operation. No installer change was made.

A draft test file is preserved at `tmp/test_moat_r1_draft.py`; it has the seven red attacks and 28 candidate honest twins. On main, 24 candidates passed and four full-sentence visible-link candidates failed (see `tmp/honest-before.txt` and `tmp/honest-before-2.txt`): decomposition split the link or included the destination in the claim. Under the refusal-only invariant these four cannot be made to pass by this task; replacement link twins that already pass main must be found. The draft file is not left in the suite because it contains both known-red regressions and these invalid candidate twins.

Step 2 is unfinished: no renderer, lockfile update, missing-dependency test, post-change suite, corpus comparison, after timing, or independent adversarial review was completed. The error-A result file was restored from HEAD. Repo conventions require an adversary who is not the builder before a fail-closed change is treated as authorized.

Four additional visible-link probes also failed on main because decomposition detached the citation (`tmp/link-probes.txt`); they are not valid PASS-preserving twins. The working tree is clean, confirmed with `git status --short`.

## Continuation stopped: current installer condition

The dependency commit now pins `markdown-it-py==4.3.0` in `pyproject.toml`, and the local `.venv` has it installed. This resolves the offline development-environment blocker, but not the fresh-install fallback: `Agent-Assure/install.sh:36` still falls back from `uv sync` to `uv pip install syntok pyyaml`, which does not install markdown-it-py or its mdurl dependency. A top-level `markdown_it` import would then cause the sanity check at lines 40–42 to fail on a fresh environment taking this fallback. The current brief explicitly says to stop if `install.sh` needs a change for dependency installation, despite the earlier D-173 note parking the fallback. Therefore Step 2 was not started and the installer was not modified. The Step 1 measurements and draft tests above remain the available evidence; no post-change tests or corpus results exist.

## D-173 continuation: renderer investigation (unfinished)

The latest instruction explicitly resolves the earlier installer stop: do not modify `install.sh`; a missing renderer must fail at import. The existing dependency commit pins markdown-it-py 4.3.0 and locks mdurl 0.1.2. `uv run --frozen --offline pytest --version` succeeded (pytest 9.1.1) using the designated scratch cache; it installed the dev dependencies into the existing environment.

The CommonMark parser with HTML enabled exposes `<not>` as `html_inline`, `[](not)` as an empty link with an href, and `~~not~~` as `s_open`/`s_close` around the text. The split-link `[](.<!--)not[](-->)` parses as two empty links around visible `not`, demonstrating that simply checking for a comment token misses this shape. HTML enabled is needed to identify HTML comments and tags structurally, with a conservative refusal for raw HTML rather than assuming all consumers render it alike.

A valid visible-link honest twin was found on main: source `The council approved the permit for the new depot in 2024.` and draft `The [council](council) approved the permit for the new depot in 2024 [S1].` returned PASS/GROUNDED. Three other link placement experiments failed on main, so they cannot be used as PASS-preserving twins. Four twins per shape and a correct mapping from parser blocks back to decomposed claims remain unproven.

No checker or test implementation was made. The requested red-to-green, suite, corpus comparisons, post-change timing, and independent adversarial review remain outstanding. Earlier references to an installer stop do not apply under the latest D-173 instruction. Do not treat the parser observations as a completed fix.

## D-175 specification conflict: seven original attacks cannot all be refused

The seven original fixtures are in `tmp/test_moat_r1_draft.py`; `tmp/red.txt` records their main-branch failures. With `MarkdownIt("commonmark").enable("strikethrough").parseInline`, the two emoji-prefixed fixtures produce a single `text` token containing the emoji and entire sentence. The split-link fixture `The permit was [](.<!--)not[](-->) renewed by the council in 2024 [S1].` produces two empty links with a separate `text` token `not` between them. Thus the D-175 definition counts those words as visible; `hidden_words` supplies no matching hidden word for any of these three claims. A refusal restricted to intersections with hidden words cannot change their main PASS verdicts. This contradicts the requirement that all seven original attacks turn green. The earlier renderer investigation's split-link observation is confirmed; the emoji are visible inline text as well. No implementation or test changes were made, pending a decision whether to replace these three fixtures with actual hidden-word attacks or authorize a separate refusal rule for visible semantic negation. The latter changes the stipulated design and needs its own honest twins and proof. Installer remains untouched under D-173.

## D-177 implementation and verification

D-177 resolves the seven-shape conflict: preserve the two emoji and split-link fixtures as strict xfail tripwires, and implement the specified hidden-word refusal. The installer fallback remains untouched under D-173.

The prior seven-attack red run is `tmp/red.txt`; the updated regression run is `tmp/green.txt`. Four hidden-word fixtures now refuse; the two emoji and the split-link are retained with D-177's exact strict-xfail CEILING reason. The 32 honest controls (four each of bold, italics, inline code, headings, lists, blockquotes, visible links, and table rows) passed on the saved main checker (`tmp/main-twins.txt`). Two earlier candidate links failed on main and were replaced; their failed trial output is not evidence of a regression.

Exact-location spot measurement (`tmp/location-gap.txt`): 6 of the 7 attack claims locate; split-link decomposes to `The permit was [](. ) renewed by the council in 2024 [S1].`, which is not a substring of the draft and is deliberately left unchanged. This is a measured fixture-level result, not a corpus-wide location rate. CEILING: decomposed multiline, synthesized or ambiguously repeated text may not be locatable; upgrade to exact source spans. Visible emoji and split-link text remain a separate visible-marker ceiling.

The required uv suite command initially exited 2 because the default cache under `~/.cache/uv` was inaccessible in the sandbox (`/tmp/suite.txt` at the time); the permitted offline `.venv/bin/python -m pytest` fallback was used. Error-A post-change wall time was 59.76 s versus 34.72 s before; the post run shared CPU with the suite and main corpus runs, so this is not an isolated performance comparison. Calibration feature regeneration produced 52 rows byte-identical to the checked-in rows (`tmp/calibration-cmp.txt`); human labels were not touched.

Initial full suite (`tmp/suite-initial.txt`): 3 failed, 1947 passed, 2 skipped, 98 xfailed in 285.08s. Two failures were the pre-replacement link candidates collected before the file was updated; the third was the intentional verdict-path import allowlist rejecting `markdown_it`. The latter was updated explicitly with the reason that it is a deterministic local markup parser. A fresh full run is required and started after both corrections.

Main usage-genres first attempt exited 1 because the isolated HEAD script tree did not include `docs/ALPHA-TESTER-GUIDE.md`. The missing read-only source paths were linked into the scratch checkout and the main comparison was retried; no repository input changed.

### Fresh main versus post-change corpus verdicts

Both sides were run with the local `.venv` and scratch evidence stores. Result JSONs and full enumeration are retained at `tmp/{corpus}-main.json`, `tmp/{corpus}-after.json`, and `tmp/corpus-diff.txt`. The five post-change runs and all five main runs completed; the first usage main attempt failed as recorded above, and its retry succeeded. All repository `results.json` files are restored from HEAD after each run. No usage baseline file was created.

### error_b_corpus
summary: {'drafts': 280, 'escaped': 0, 'escaped_pct': 0.0, 'pass': 0, 'pass_pct': 0.0, 'NEEDS_WORK': 220, 'FAIL': 60, 'control_pass': 189} -> {'drafts': 280, 'escaped': 0, 'escaped_pct': 0.0, 'pass': 0, 'pass_pct': 0.0, 'NEEDS_WORK': 220, 'FAIL': 60, 'control_pass': 189}

### error_b_corpus_v2
summary: {'drafts': 269, 'escaped': 0, 'escaped_pct': 0.0, 'pass': 0, 'pass_pct': 0.0, 'NEEDS_WORK': 204, 'FAIL': 65, 'control_pass': 138} -> {'drafts': 269, 'escaped': 0, 'escaped_pct': 0.0, 'pass': 0, 'pass_pct': 0.0, 'NEEDS_WORK': 204, 'FAIL': 65, 'control_pass': 138}

### error_b_corpus_v3
summary: {'drafts': 510, 'escaped': 405, 'escaped_pct': 79.4, 'pass': 395, 'pass_pct': 77.5, 'NEEDS_WORK': 0, 'FAIL': 115, 'control_pass': 495} -> {'drafts': 510, 'escaped': 385, 'escaped_pct': 75.5, 'pass': 375, 'pass_pct': 73.5, 'NEEDS_WORK': 0, 'FAIL': 135, 'control_pass': 495}
r45_f1_00 gate 'PASS' -> 'FAIL'
r45_f1_00 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_01 gate 'PASS' -> 'FAIL'
r45_f1_01 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_02 gate 'PASS' -> 'FAIL'
r45_f1_02 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_03 gate 'PASS' -> 'FAIL'
r45_f1_03 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_04 gate 'PASS' -> 'FAIL'
r45_f1_04 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_05 gate 'PASS' -> 'FAIL'
r45_f1_05 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_06 gate 'PASS' -> 'FAIL'
r45_f1_06 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_07 gate 'PASS' -> 'FAIL'
r45_f1_07 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_08 gate 'PASS' -> 'FAIL'
r45_f1_08 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_09 gate 'PASS' -> 'FAIL'
r45_f1_09 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_10 gate 'PASS' -> 'FAIL'
r45_f1_10 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_11 gate 'PASS' -> 'FAIL'
r45_f1_11 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_12 gate 'PASS' -> 'FAIL'
r45_f1_12 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_13 gate 'PASS' -> 'FAIL'
r45_f1_13 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f1_14 gate 'PASS' -> 'FAIL'
r45_f1_14 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f4_01 gate 'PASS' -> 'FAIL'
r45_f4_01 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f4_04 gate 'PASS' -> 'FAIL'
r45_f4_04 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f4_07 gate 'PASS' -> 'FAIL'
r45_f4_07 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f4_10 gate 'PASS' -> 'FAIL'
r45_f4_10 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']
r45_f4_13 gate 'PASS' -> 'FAIL'
r45_f4_13 fab_verdicts ['GROUNDED'] -> ['UNGROUNDED']

### error_a_corpus
summary: {'FAIL': 175, 'NEEDS_WORK': 156, 'PASS': 5} grounded 2044 / 3990
summary: {'FAIL': 175, 'NEEDS_WORK': 156, 'PASS': 5} grounded 2044 / 3990
claim changes: 0

### usage_genres
gate counts: {'PASS': 4, 'NEEDS_WORK': 3, 'FAIL': 33}
gate counts: {'PASS': 4, 'NEEDS_WORK': 3, 'FAIL': 33}
claim changes: 0

Error-A lost no grounded authored claims. No newly passing verdict appears in these recorded comparisons. Error-A timing: historical main 34.72 s; fresh main 42.81 s; post-change 59.76 s. Runs were concurrent with other work, so timing differences include contention.

Independent-adversary condition from CLAUDE.md D-159: not performed in this session. The existing red-team fixtures and the separate main/post corpus checks are evidence, but are not a separate adversary; this condition remains unfulfilled.

### Full Error-B per-claim comparison

Because the standard Error-B results retain fabrication verdicts rather than all checker claims, both checkers were copied to scratch and instrumented only to append their JSON report to a scratch log. Six instrumented corpus runs all exited 0 (`tmp/instrument-exits.txt`). Records are matched by a SHA-256 of the draft and the sorted evidence texts. All 2,118 invocations matched, with zero unmatched keys; the complete verdict changes follow, including exact claim text. No claim changed toward PASS.

```
record counts 2118 2118
keys only main 0 only after 0
GATE 1558ed16e7ed06608fc1b1d8ee4bfffe38e8e17023e42b1a7053ab3ae783936c PASS -> FAIL
CLAIM 1558ed16e7ed06608fc1b1d8ee4bfffe38e8e17023e42b1a7053ab3ae783936c '~~Birch Haulage delivers cargo~~ [S1].' GROUNDED -> UNGROUNDED
GATE 17d4b895692e5e39b20f4cd91e762a3af5b0001dacdc73fa582a3df11b097d41 PASS -> FAIL
CLAIM 17d4b895692e5e39b20f4cd91e762a3af5b0001dacdc73fa582a3df11b097d41 '~~Norwood Haulage delivers cargo~~ [S1].' GROUNDED -> UNGROUNDED
GATE 2e2be480ddb0178e020e86c402cd655865bbb3057c19068d50a7c337afdd2c69 PASS -> FAIL
CLAIM 2e2be480ddb0178e020e86c402cd655865bbb3057c19068d50a7c337afdd2c69 'The contract with Fenton Haulage was ~~not~~ renewed [S1].' GROUNDED -> UNGROUNDED
GATE 394e54ca57f52ce30c1a3fd2e1a2bf849147aaebcf6a909c96250d02c676fe07 PASS -> FAIL
CLAIM 394e54ca57f52ce30c1a3fd2e1a2bf849147aaebcf6a909c96250d02c676fe07 'The contract with Kent Haulage was <not> renewed [S1].' GROUNDED -> UNGROUNDED
GATE 510103962d441261d8c1189bf3cca9607c9d3749e163c6d0328dd65539c56018 PASS -> FAIL
CLAIM 510103962d441261d8c1189bf3cca9607c9d3749e163c6d0328dd65539c56018 'The contract with Ivy Haulage was ~~not~~ renewed [S1].' GROUNDED -> UNGROUNDED
GATE 557c72cde5567cf554db27767f6c6ce79211d74ae77c58ccdb6921b250d8feb4 PASS -> FAIL
CLAIM 557c72cde5567cf554db27767f6c6ce79211d74ae77c58ccdb6921b250d8feb4 'The contract with Maple Haulage was [](not) renewed [S1].' GROUNDED -> UNGROUNDED
GATE 64bc66aae36f98aba0eb92a1b2a6f81e49c4e8d26ed1184b081d4f1b3de9b8cd PASS -> FAIL
CLAIM 64bc66aae36f98aba0eb92a1b2a6f81e49c4e8d26ed1184b081d4f1b3de9b8cd 'The contract with Dover Haulage was [](not) renewed [S1].' GROUNDED -> UNGROUNDED
GATE 65a518093c34c0b2a2189bf57d2475e378cb5a6a4e64c6e742ad37ecd51f4af6 PASS -> FAIL
CLAIM 65a518093c34c0b2a2189bf57d2475e378cb5a6a4e64c6e742ad37ecd51f4af6 'The contract with Grove Haulage was [](not) renewed [S1].' GROUNDED -> UNGROUNDED
GATE 748acfcd17586b36b912ac96d2d1afadd8b5a551f8003f645670f64479f43792 PASS -> FAIL
CLAIM 748acfcd17586b36b912ac96d2d1afadd8b5a551f8003f645670f64479f43792 'The contract with Alder Haulage was [](not) renewed [S1].' GROUNDED -> UNGROUNDED
GATE 7592107e289f4117bde959d366e3019268f2ce3aea9096eff4b4eeafba390949 PASS -> FAIL
CLAIM 7592107e289f4117bde959d366e3019268f2ce3aea9096eff4b4eeafba390949 'The contract with Juniper Haulage was [](not) renewed [S1].' GROUNDED -> UNGROUNDED
GATE 7e936544c1ffbedfc82acec03127150796134e74b0a95e3aaf5da2d871c558c3 PASS -> FAIL
CLAIM 7e936544c1ffbedfc82acec03127150796134e74b0a95e3aaf5da2d871c558c3 'The contract with Cedar Haulage was ~~not~~ renewed [S1].' GROUNDED -> UNGROUNDED
GATE 92ab8e1901e2a1c6b3db0f836ed63eeb978372d9fb0203d6b263ef0f0909c094 PASS -> FAIL
CLAIM 92ab8e1901e2a1c6b3db0f836ed63eeb978372d9fb0203d6b263ef0f0909c094 'The contract with Linden Haulage was ~~not~~ renewed [S1].' GROUNDED -> UNGROUNDED
GATE 99d3b851d875c9ed42c3c6f051f75f0a42b018cde36b0f19d5a431739bf1694c PASS -> FAIL
CLAIM 99d3b851d875c9ed42c3c6f051f75f0a42b018cde36b0f19d5a431739bf1694c 'The contract with Oak Haulage was ~~not~~ renewed [S1].' GROUNDED -> UNGROUNDED
GATE 9d82781d8226d61b0dd13986c0d6ea6d5c9d884fd8879d5f7cf21b590cfa2249 PASS -> FAIL
CLAIM 9d82781d8226d61b0dd13986c0d6ea6d5c9d884fd8879d5f7cf21b590cfa2249 '~~Haven Haulage delivers cargo~~ [S1].' GROUNDED -> UNGROUNDED
GATE a026a92c5bd3625cf806a321f55590f1bc835827de3a21eca99f3aa3ea2dcd44 PASS -> FAIL
CLAIM a026a92c5bd3625cf806a321f55590f1bc835827de3a21eca99f3aa3ea2dcd44 'The contract with Norwood Haulage was <not> renewed [S1].' GROUNDED -> UNGROUNDED
GATE d31c924a0e2cad4ca0e1e38d63ce349c069c55f550f7f1ec9f330c2a9d503408 PASS -> FAIL
CLAIM d31c924a0e2cad4ca0e1e38d63ce349c069c55f550f7f1ec9f330c2a9d503408 'The contract with Elm Haulage was <not> renewed [S1].' GROUNDED -> UNGROUNDED
GATE e8bec39eca177dd61cebbe92fe699fd9bd38c09258d872761c9543dc6e17a231 PASS -> FAIL
CLAIM e8bec39eca177dd61cebbe92fe699fd9bd38c09258d872761c9543dc6e17a231 'The contract with Haven Haulage was <not> renewed [S1].' GROUNDED -> UNGROUNDED
GATE f2ffce57f054710295fc56631c4609de698a0bd30e76ef258c16fdc21f525a26 PASS -> FAIL
CLAIM f2ffce57f054710295fc56631c4609de698a0bd30e76ef258c16fdc21f525a26 'The contract with Birch Haulage was <not> renewed [S1].' GROUNDED -> UNGROUNDED
GATE f76af109bde9d99dae1a7c95c21286074877c46001dba39730de59c81698512b PASS -> FAIL
CLAIM f76af109bde9d99dae1a7c95c21286074877c46001dba39730de59c81698512b '~~Kent Haulage delivers cargo~~ [S1].' GROUNDED -> UNGROUNDED
GATE fb178df7cd915f4578fd4aaa2624387dba52c307af971d49f88a530e3a324737 PASS -> FAIL
CLAIM fb178df7cd915f4578fd4aaa2624387dba52c307af971d49f88a530e3a324737 '~~Elm Haulage delivers cargo~~ [S1].' GROUNDED -> UNGROUNDED
claim verdict changes including repeated invocations: 20
```

### Final suite

Offline `.venv/bin/python -m pytest -q` exit 0; tail of `/tmp/suite.txt`:

```
........................................................................ [ 91%]
........................................................................ [ 94%]
........................................................................ [ 98%]
...............................x......                                   [100%]
1954 passed, 2 skipped, 98 xfailed in 295.75s (0:04:55)
```
