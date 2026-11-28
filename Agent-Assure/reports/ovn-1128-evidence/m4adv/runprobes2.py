import json, sys, os, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, os.getcwd())
from tests.red_team_moat._h_helpers import gate
D=Path(sys.argv[3]); drafts=json.load(open(sys.argv[1]))
SRC="The board met in April and published its minutes online"
def one(kv):
    k,dr=kv; tmp=Path(tempfile.mkdtemp(dir=D/"tmp"))
    try:
        r=gate(tmp, SRC, draft=dr)
        return k, {"gate":r["gate"],"score":r.get("grounding_score"),"claims":[(p["kind"],p["verdict"]) for p in r["per_claim"]]}
    except BaseException as e: return k, {"error":repr(e)[-200:]}
with ThreadPoolExecutor(8) as ex: res=dict(ex.map(one, drafts.items()))
json.dump(res, open(sys.argv[2],"w"), ensure_ascii=False, indent=0)
