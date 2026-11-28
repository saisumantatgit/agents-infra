import hashlib, json, subprocess, sys, os, tempfile
from pathlib import Path
TREES={"base":Path.home()/"vibe-coding/Agents/ai-ovn1128-mainnow/Agent-Assure","cand":Path.home()/"vibe-coding/Agents/ai-ovn1128-m2b/Agent-Assure"}
SC=Path(__file__).parent/"runs"; SC.mkdir(exist_ok=True)
def run(tree, src, draft, tag):
    d=SC/f"{tag}_{tree}"; d.mkdir(parents=True, exist_ok=True)
    rec={"source_id":"S1","url":"https://example.com/s1","file_path":None,"fetched_at":"2026-10-25T00:00:00Z","tool":"mcp__exa__web_fetch_exa","content_sha256":hashlib.sha256(src.encode()).hexdigest(),"text":src,"full_text_source":"verbatim","captured_via":"inline","query_provenance":"H-hardening"}
    (d/"store.jsonl").write_text(json.dumps(rec)+"\n"); (d/"draft.md").write_text(draft)
    aa=TREES[tree]
    o=subprocess.run([sys.executable,str(aa/"scripts/ground_check.py"),"--draft",str(d/"draft.md"),"--store",str(d/"store.jsonl"),"--json"],capture_output=True,text=True,env={**os.environ,"PYTHONPATH":str(aa)})
    if not o.stdout: return {"CRASH":o.stderr[-500:], "rc":o.returncode}
    return json.loads(o.stdout)
if __name__=="__main__":
    r=run("cand","Alder Haulage delivers cargo.","| a | b |\n|---|---|\n| Alder | 12 [S1] |\n","t")
    print(json.dumps(r,indent=1)[:3000])
