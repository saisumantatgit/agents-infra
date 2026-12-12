#!/bin/zsh
# usage: gate.sh <worktree> <outdir> [redtest]
W=$1; O=$2; R=$3; mkdir -p $O; cd $W/Agent-Assure || exit 9
echo "tree $(git rev-parse HEAD^{tree}) head $(git rev-parse --short HEAD)" > $O/summary.txt
if [ -n "$R" ]; then
  cp scripts/ground_check.py $O/gc.fixed
  git show origin/main:Agent-Assure/scripts/ground_check.py > scripts/ground_check.py
  uv run pytest -q $R > $O/red.txt 2>&1; echo "red_on_main exit=$? $(tail -1 $O/red.txt)" >> $O/summary.txt
  cp $O/gc.fixed scripts/ground_check.py
fi
uv run pytest -q > $O/suite.txt 2>&1; echo "suite exit=$? $(tail -1 $O/suite.txt)" >> $O/summary.txt
echo "gold $(md5 -q calibration/labels-v2.csv)" >> $O/summary.txt
for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres; do
  mkdir -p $O/st_$c; ASSURE_EVIDENCE_STORE=$O/st_$c/store.jsonl uv run python tests/$c/run.py --base $PWD > $O/$c.txt 2>&1; echo "$c exit=$?" >> $O/summary.txt
  for f in tests/$c/results.json tests/$c/BASELINE.md; do [ -f $f ] && cp $f $O/$c.$(basename $f) 2>/dev/null; git show HEAD:Agent-Assure/$f > $f 2>/dev/null; done
done
git status --short >> $O/summary.txt; echo DONE >> $O/summary.txt
