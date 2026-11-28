import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from h import run
SRC=("Alder Haulage delivers cargo across the whole northern region every week. Smith Haulage delivers cargo too. "
     "Jones Freight is a carrier. Brown Logistics was convicted of fraud.")
P="- Alder Haulage delivers cargo across the whole northern region every week [S1].\n"
cases={
 "ind2": P+"  Jones | Freight [S1]\n|---|---|\n- Smith Haulage [S1]\n",
 "ind4": P+"    Jones | Freight [S1]\n|---|---|\n- Smith Haulage [S1]\n",
 "lazy": P+"Jones | Freight [S1]\n|---|---|\n- Smith Haulage [S1]\n",
 "esc":  P+"\n  Jones \\| Freight | x [S1]\n  |---|---|\n- Smith Haulage [S1]\n",
 "ctrl_notable": P+"  Jones Freight [S1]\n- Smith Haulage [S1]\n",
 "ctrl_notable2": P+"Jones Freight [S1]\n\n- Smith Haulage [S1]\n",
 "crim_ind2": "## Convicted of fraud\n\n"+P+"  Jones | Freight [S1]\n|---|---|\n- Smith Haulage [S1]\n",
}
for k,d in cases.items():
    b=run("base",SRC,d,"ch_"+k); c=run("cand",SRC,d,"ch_"+k)
    f=lambda r:(r.get("gate"),r.get("grounding_score"),[(p["index"],p["verdict"],p["text"][:40]) for p in r.get("per_claim",[])]) if "CRASH" not in r else r
    print(k,"\n BASE",f(b),"\n CAND",f(c))
