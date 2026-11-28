import json, sys, os, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, os.getcwd())
from tests.red_team_moat._h_helpers import gate
D=Path(sys.argv[3]); heads=json.load(open(sys.argv[1]))
SRC="The board met in April and published its minutes online"
BODY=SRC
def one(h):
    tmp=Path(tempfile.mkdtemp(dir=D/"tmp"))
    try:
        r=gate(tmp, SRC, draft=f"## {h}\n\n{BODY} [S1].\n")
        pc=r["per_claim"][0]
        return h, {"gate":r["gate"],"kind":pc["kind"],"verdict":pc["verdict"],"score":r.get("grounding_score")}
    except BaseException as e:
        return h, {"error":repr(e)[:300]}
(D/"tmp").mkdir(exist_ok=True)
with ThreadPoolExecutor(8) as ex: res=dict(ex.map(one, heads))
json.dump(res, open(sys.argv[2],"w"), ensure_ascii=False, indent=0)
