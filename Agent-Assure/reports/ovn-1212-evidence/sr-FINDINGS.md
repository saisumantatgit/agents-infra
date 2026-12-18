# OVN-1212 SR findings

Investigation in progress.

HEAD: a767a74. `_extract_numeric_mentions` has one production caller, `numeric_ok`; its output is used only as candidate matches, not to refute. Filtering its existing output therefore cannot create a match.

Red run: `tmp/red.txt`: 17 attacks failed as GROUNDED; 25 controls passed (including newline attack, already refused through this end-to-end fixture). No existing `85, 000` occurrence found under tests.

Environment: normal uv cache is not writable and network is unavailable; local previously provisioned dependencies were copied into the ignored project .venv, with UV_NO_SYNC=1 for runs.

Green focused run: `tmp/green.txt`, 42 passed. Twenty-four verbatim honest controls cover two-digit tails, four-digit tails, percentage lists, unspaced grouping, dates, and times, four per shape. Synthetic honest sentences refused: `The survey recorded 3, 045 units during the review` and `The survey recorded sizes 12, 100 and 250 during the review` (both UNVERIFIED_NUMBER).

Corpora: complete comparison and preserved generated JSON in `tmp/comparison.txt` and `tmp/*_results.json`. HEAD to current: error_b PASS 0/280 -> 0/280; v2 0/269 -> 0/269; v3 395/510 -> 395/510. Error-A GROUNDED 2044/3990 -> 2044/3990 and PASS 5 -> 5; 0 lost, 0 gained. Usage PASS 4 -> 4; 0 previously grounded claim segments lost, 0 gained. No new PASS drafts or fabrication escapes. All five results.json files restored from HEAD.

Temporary-path deviation: the initial usage_genres run briefly used its hard-coded default `/private/tmp/usage_genres_work` before interruption; the completed run used `tmp/usage_work`. No usage BASELINE was created.

Full suite first run tail:
```
........................................x......                          [100%]
1893 passed, 2 skipped, 96 xfailed in 150.31s (0:02:30)
```
A second run is capturing the explicit exit status; both output files are in the mandated scratch directory rather than `/tmp/suite.txt`.

Authority limitation: CLAUDE.md D-159 requires an adversary other than the builder to find no PASS-enabling case after the change. The four supplied rounds reviewed earlier U2 work, not this implementation. That independent post-change proof remains outstanding; corpus comparison alone does not satisfy D-159.

Revision after first suite: the category-based scanner treats Unicode format (Cf), nonspacing (Mn), and enclosing (Me) characters as gaps while preserving text offsets. Three added attacks with U+00AD, U+034F, and U+061C each yielded GROUNDED on unmodified HEAD (real CLI; `tmp/red-unicode.txt`); final focused run `tmp/green-final.txt` reports 45 passed. Prior suite and corpus numbers above applied to the first revision; the final revision's reruns are underway.

Session governance: unrelated pending inbox briefs are deferred to their own work. No logbook, commit, or push was made, as instructed.

Both synthetic honest examples above were independently run through the HEAD CLI and were GROUNDED; the changed CLI refuses each as UNVERIFIED_NUMBER. Usage authored flags on the first revision were 51 -> 51, with no flag changes.

Final-revision five-corpus rerun: `tmp/comparison-final.txt`. Results unchanged vs HEAD: error-B PASS 0/280, 0/269, 395/510; fabrication escapes 0, 0, 405. Error-A GROUNDED 2044/3990 and PASS 5; usage PASS 4 and authored grounded 51. No new PASS, control PASS, fabrication escapes, or newly grounded claims; no honest losses in either corpus. All five generated results files restored from HEAD. No BASELINE files changed.

Final full-suite command exit: 0. Tail (`tmp/suite-final.txt`):
```
........................................................................ [ 90%]
........................................................................ [ 93%]
........................................................................ [ 97%]
...........................................x......                       [100%]
1896 passed, 2 skipped, 96 xfailed in 121.20s (0:02:01)
```
No `CEILING:` added. `git diff --check` passed; intended working-tree changes are the reader and the new test file. No commit made. One newline attack fixture was already refused end to end on HEAD, so it is not claimed as a red regression; the source reader itself was vulnerable to that shape.
