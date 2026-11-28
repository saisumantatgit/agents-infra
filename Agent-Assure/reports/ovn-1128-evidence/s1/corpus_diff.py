"""Per-row diff of a corpus results.json: base (git HEAD) vs working tree."""
import json, subprocess, sys
path = sys.argv[1]
repo = sys.argv[2]
base = json.loads(subprocess.run(["git", "-C", repo, "show", "HEAD:Agent-Assure/" + path], capture_output=True, text=True, check=True).stdout)
mine = json.load(open(repo + "/Agent-Assure/" + path))
key = "drafts" if "drafts" in base else None
if key is None:
    print("keys", list(base)[:5]); sys.exit(0)
b = {r["id"]: r for r in base[key]}; m = {r["id"]: r for r in mine[key]}
assert b.keys() == m.keys()
for i in b:
    if b[i] != m[i]:
        diffs = {k: (b[i].get(k), m[i].get(k)) for k in set(b[i]) | set(m[i]) if b[i].get(k) != m[i].get(k)}
        print(i, diffs)
