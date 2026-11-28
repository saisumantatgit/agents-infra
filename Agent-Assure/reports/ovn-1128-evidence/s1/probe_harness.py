"""OVN-1128-S1 probe harness: run every round-3 probe against two trees.

Usage: python probe_harness.py BASE_AA MINE_AA OUT_DIR probes1.json [probes2.json ...]

Stores are built by feeding a PostToolUse event to each tree's own
scripts/capture_hook.py with an ABSOLUTE ASSURE_EVIDENCE_STORE under OUT_DIR.
The draft shape matches tests/test_moat_r5_figure_parsing.py::_pair.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PREFIX = "The Harbor Board, following a detailed review of the annual records by staff, "
TAIL = ". The figures are unaudited."
PY = sys.executable


def outcome(aa: Path, work: Path, src: str, claim: str) -> str:
    work.mkdir(parents=True, exist_ok=True)
    store = (work / "store.jsonl").resolve()
    if store.exists():
        store.unlink()
    event = {
        "tool_name": "mcp__exa__web_fetch_exa",
        "tool_input": {"urls": ["https://example.com/s1"]},
        "tool_response": PREFIX + src + TAIL,
        "session_id": "ovn1128-s1-harness",
        "cwd": str(work),
    }
    env = {**os.environ, "ASSURE_EVIDENCE_STORE": str(store), "PYTHONPATH": str(aa)}
    subprocess.run([PY, str(aa / "scripts" / "capture_hook.py")], input=json.dumps(event),
                   text=True, env=env, check=True, capture_output=True)
    if not store.exists():
        raise RuntimeError(f"capture_hook wrote no store for {src!r}")
    draft = work / "draft.md"
    draft.write_text(PREFIX + claim + " [S1].\n", encoding="utf-8")
    out = subprocess.run([PY, str(aa / "scripts" / "ground_check.py"), "--draft", str(draft),
                          "--store", str(store), "--json"], capture_output=True, text=True,
                         env=env, cwd=str(work))
    if not out.stdout:
        raise RuntimeError(f"gate produced no stdout: {out.stderr}")
    rep = json.loads(out.stdout)
    scored = [c["verdict"] for c in rep["per_claim"] if c["kind"] != "NON_CLAIM"]
    return f"{rep['gate']}:{'/'.join(scored)}"


def rank(o: str) -> int:
    """Permissiveness: PASS > anything else."""
    return 1 if o.startswith("PASS") else 0


def main() -> int:
    base, mine, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    rows = []
    for f in sys.argv[4:]:
        rows.extend(json.loads(Path(f).read_text(encoding="utf-8")))
    lines, fixed, looser, honest_lost = [], 0, [], []
    for p in rows:
        b = outcome(base, out_dir / "base" / p["id"], p["src"], p["claim"])
        m = outcome(mine, out_dir / "mine" / p["id"], p["src"], p["claim"])
        if p["kind"] == "fab" and rank(b) and not rank(m):
            fixed += 1
        if rank(m) > rank(b) or (rank(m) == rank(b) and b != m and rank(m)):
            looser.append(p["id"])
        if p["kind"] == "honest" and rank(b) and not rank(m):
            honest_lost.append(p["id"])
        lines.append(f"{p['id']:<28} [{p['kind']}] base={b:<28} mine={m}")
    lines.append(f"TOTAL={len(rows)} fab_fixed={fixed} more_permissive_than_base={len(looser)} {looser}")
    lines.append(f"honest_PASS_lost={len(honest_lost)} {honest_lost}")
    lines.append("fab_still_PASS=" + str([l.split()[0] for l in lines[:len(rows)]
                                            if '[fab]' in l and 'mine=PASS' in l]))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
