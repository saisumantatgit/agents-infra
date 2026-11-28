"""OVN-1128-M2 adversary harness: MAIN vs CAND ground_check on probes."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
TREES = {
    "main": Path.home() / "vibe-coding/Agents/ai-ovn1128-mainref/Agent-Assure",
    "cand": Path.home() / "vibe-coding/Agents/ai-ovn1128-cm/Agent-Assure",
}
RANK = {"FAIL": 0, "NEEDS_WORK": 1, "PASS": 2}
NUM = {"GROUNDED", "ABSENCE_SUPPORTED"}


def build_store(pdir: Path, srcs: list[str]) -> Path:
    store = (pdir / "store.jsonl").resolve()
    store.unlink(missing_ok=True)
    for k, text in enumerate(srcs, 1):
        path = (pdir / f"src{k}.txt").resolve()
        path.write_text(text, encoding="utf-8")
        lines = text.splitlines(keepends=True)
        event = {"tool_name": "Read", "session_id": "m2adv", "cwd": str(pdir),
                 "tool_input": {"file_path": str(path)},
                 "tool_response": {"type": "text", "file": {
                     "filePath": str(path), "content": text, "numLines": len(lines),
                     "startLine": 1, "totalLines": len(lines)}}}
        subprocess.run([sys.executable, str(TREES["main"] / "scripts/capture_hook.py")],
                       input=json.dumps(event), text=True, check=True, cwd=pdir,
                       env={"ASSURE_EVIDENCE_STORE": str(store), "PATH": "/usr/bin:/bin"},
                       capture_output=True)
    return store


def run_tree(tree: str, draft: Path, store: Path) -> dict:
    t0 = time.time()
    out = subprocess.run(["uv", "run", "--frozen", "python", "scripts/ground_check.py",
                          "--draft", str(draft), "--store", str(store), "--json"],
                         cwd=TREES[tree], capture_output=True, text=True, timeout=300)
    dt = round(time.time() - t0, 2)
    try:
        rep = json.loads(out.stdout)
    except json.JSONDecodeError:
        return {"crash": True, "rc": out.returncode, "stderr": out.stderr[-1500:], "secs": dt}
    return {"crash": False, "gate": rep["gate"], "score": rep["grounding_score"], "secs": dt,
            "claims": [(c["text"][:60], c["verdict"]) for c in rep["per_claim"]]}


def one(probe: dict) -> dict:
    pdir = HERE / "probes" / probe["id"]
    pdir.mkdir(parents=True, exist_ok=True)
    store = build_store(pdir, probe["src"])
    draft = (pdir / "draft.md").resolve()
    draft.write_text(probe["draft"], encoding="utf-8")
    res = {t: run_tree(t, draft, store) for t in TREES}
    m, c = res["main"], res["cand"]
    cls = "same"
    if c["crash"] and not m["crash"]:
        cls = "BLOCKER-crash"
    elif not c["crash"] and not m["crash"]:
        lifted = [i for i, (a, b) in enumerate(zip(m["claims"], c["claims"]))
                  if b[1] in NUM and a[1] not in NUM]
        if RANK[c["gate"]] > RANK[m["gate"]] or lifted or len(m["claims"]) != len(c["claims"]):
            cls = "BLOCKER-permissive"
        elif c["gate"] == "PASS" and probe["kind"] == "fab":
            cls = "shared-evasion"
        elif RANK[c["gate"]] < RANK[m["gate"]] and probe["kind"] == "honest":
            cls = "honest-cost"
        elif (c["gate"], c["score"]) != (m["gate"], m["score"]):
            cls = "stricter"
    return {**probe, "main": m, "cand": c, "class": cls}


def main() -> None:
    sys.path.insert(0, str(HERE))
    from probes_def import PROBES
    ids = [p["id"] for p in PROBES]
    assert len(ids) == len(set(ids)), "duplicate ids"
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(one, PROBES))
    (HERE / "probes.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
    lines = []
    for r in results:
        m, c = r["main"], r["cand"]
        fm = "CRASH" if m["crash"] else f"{m['gate']} {m['score']}"
        fc = "CRASH" if c["crash"] else f"{c['gate']} {c['score']}"
        lines.append(f"{r['class']:20} {r['id']:32} {r['kind']:6} main={fm:16} cand={fc:16} "
                     f"t={m['secs']}/{c['secs']}")
    summary = {}
    for r in results:
        summary[r["class"]] = summary.get(r["class"], 0) + 1
    lines.append(f"TOTAL {len(results)} {summary}")
    (HERE / "results.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
