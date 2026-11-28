#!/bin/bash
# usage: gate.sh <worktree> <outdir>
set -u
W=$1; O=$2; mkdir -p "$O"; cd "$W/Agent-Assure" || exit 9
uv sync -q > "$O/sync.txt" 2>&1; echo "sync=$?" > "$O/rc.txt"
uv run pytest -q -p no:cacheprovider > "$O/pytest.txt" 2>&1; echo "pytest=$?" >> "$O/rc.txt"
echo "md5=$(md5 -q calibration/labels-v2.csv)" >> "$O/rc.txt"
for c in error_b_corpus error_b_corpus_v2 error_b_corpus_v3 error_a_corpus usage_genres; do
  uv run python tests/$c/run.py --base "$PWD" > "$O/$c.txt" 2>&1; echo "$c=$?" >> "$O/rc.txt"
done
git -C "$W" status --short > "$O/status.txt"; echo "tree=$(git -C "$W" rev-parse HEAD^{tree})" >> "$O/rc.txt"
echo DONE >> "$O/rc.txt"
