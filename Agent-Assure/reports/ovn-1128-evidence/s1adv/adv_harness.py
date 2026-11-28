"""Adversarial harness: same store/draft construction as s1/probe_harness.py, but records
crashes and runs probes concurrently. Usage: adv_harness.py BASE_AA CAND_AA OUT_DIR probes.json..."""
from __future__ import annotations
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
PREFIX = "The Harbor Board, following a detailed review of the annual records by staff, "
TAIL = ". The figures are unaudited."
PY = sys.executable

def outcome(aa: Path, work: Path, src: str, claim: str, raw: bool) -> str:
    work.mkdir(parents=True, exist_ok=True)
    store = (work / "store.jsonl").resolve()
    if store.exists():
        store.unlink()
    body = src if raw else PREFIX + src + TAIL
    event = {"tool_name": "mcp__exa__web_fetch_exa", "tool_input": {"urls": ["https://example.com/s1"]},
             "tool_response": body, "session_id": "ovn1128-s1adv", "cwd": str(work)}
    env = {**os.environ, "ASSURE_EVIDENCE_STORE": str(store), "PYTHONPATH": str(aa)}
    r = subprocess.run([PY, str(aa / "scripts" / "capture_hook.py")], input=json.dumps(event),
                       text=True, env=env, capture_output=True)
    if r.returncode != 0 or not store.exists():
        return f"CAPTURE_ERR:{r.returncode}"
    draft = work / "draft.md"
    draft.write_text((claim if raw else PREFIX + claim) + " [S1].\n", encoding="utf-8")
    try:
        out = subprocess.run([PY, str(aa / "scripts" / "ground_check.py"), "--draft", str(draft),
                              "--store", str(store), "--json"], capture_output=True, text=True,
                             env=env, cwd=str(work), timeout=60)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    if not out.stdout:
        (work / "stderr.txt").write_text(out.stderr)
        return "CRASH:" + (out.stderr.strip().splitlines() or ["?"])[-1][:80]
    rep = json.loads(out.stdout)
    scored = [c["verdict"] for c in rep["per_claim"] if c["kind"] != "NON_CLAIM"]
    return f"{rep['gate']}:{'/'.join(scored)}"

GR = {"PASS": 2, "NEEDS_WORK": 1, "FAIL": 0}
def rank(o: str) -> int:
    return GR.get(o.split(":")[0], -1)

def main() -> int:
    base, cand, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    rows = []
    for f in sys.argv[4:]:
        rows.extend(json.loads(Path(f).read_text(encoding="utf-8")))
    def run(p):
        raw = bool(p.get("raw"))
        return (outcome(base, out_dir / "base" / p["id"], p["src"], p["claim"], raw),
                outcome(cand, out_dir / "cand" / p["id"], p["src"], p["claim"], raw))
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(run, rows))
    looser, crash, hcost, fixed = [], [], [], []
    for p, (b, m) in zip(rows, res):
        flag = ""
        if (m.startswith(("CRASH", "TIMEOUT")) and not b.startswith(("CRASH", "TIMEOUT"))):
            crash.append(p["id"]); flag = "  <<CRASH"
        elif rank(m) > rank(b) or (b != m and rank(m) == 2):
            looser.append(p["id"]); flag = "  <<LOOSER"
        elif p["kind"] == "honest" and rank(b) == 2 and rank(m) < 2:
            hcost.append(p["id"]); flag = "  <<HONEST_COST"
        elif p["kind"] == "fab" and rank(b) == 2 and rank(m) < 2:
            fixed.append(p["id"])
        print(f"{p['id']:<26} [{p['kind']}] base={b:<34} cand={m}{flag}")
    print(f"TOTAL={len(rows)} looser={len(looser)} {looser}")
    print(f"crash={len(crash)} {crash}")
    print(f"honest_cost={len(hcost)} {hcost}")
    print(f"fab_fixed={len(fixed)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
