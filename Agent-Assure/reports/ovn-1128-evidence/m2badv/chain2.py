import json, sys, os, itertools
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from h import run
SRC=("Alder Haulage delivers cargo across the whole northern region every week. Smith Haulage delivers cargo too. "
     "Jones Freight is a carrier. Brown Logistics was convicted of fraud in 2024. The fleet has 12 trucks.")
G={"none":"","head":"## Convicted of fraud\n\n","lead":"The following firms were convicted of fraud:\n\n","headsrc":"## Brown Logistics was convicted of fraud in 2024\n\n"}
P={"lisent":"- Alder Haulage delivers cargo across the whole northern region every week [S1].\n",
   "lifrag":"- Brown Logistics [S1]\n","para":"Alder Haulage delivers cargo across the whole northern region every week [S1].\n",
   "li2":"- Smith Haulage delivers cargo too [S1].\n- Jones Freight [S1]\n"}
S={"ind2":"  Jones | Freight [S1]\n|---|---|\n","ind3":"   Jones | Freight [S1]\n|---|---|\n","ind1d":"Jones | Freight [S1]\n  |---|---|\n",
   "esc":"Jones \\| Freight | x [S1]\n|---|---|---|\n","hd":"# Jones | Freight [S1]\n|---|---|\n","hd3":"### Jones | Freight\n|---|---|\n",
   "qt":"> Jones | Freight [S1]\n|---|---|\n","li":"- Jones | Freight [S1]\n|---|---|\n","litrail":"- Jones Freight [S1] |\n|---|\n",
   "rowafterli":"| a | b |\n|---|---|\n- x | y\nJones | Freight [S1]\n","num":"1. Jones | Freight [S1]\n|---|---|\n",
   "lazy_nob":None}
F={"li":"- Smith Haulage [S1]\n","li12":"- 12 trucks [S1]\n","cont":"Smith Haulage [S1]\n","lib":"- Brown Logistics [S1]\n","li2":"- Smith Haulage [S1]\n- Jones Freight [S1]\n",
   "contsent":"Smith Haulage delivers cargo too [S1].\n"}
probes=[]
for (gn,g),(pn,p),(sn,s),(fn,f) in itertools.product(G.items(),P.items(),S.items(),F.items()):
    if s is None:
        d=g+p+"Jones | Freight [S1]\n|---|---|\n\n"+f
    else:
        d=g+p+"\n"+s+"\n"+f
    probes.append((f"{gn}.{pn}.{sn}.{fn}",d))
    probes.append((f"{gn}.{pn}.{sn}.{fn}.nob",g+p+(s or "")+f))
NUMV={"GROUNDED","ABSENCE_SUPPORTED"}
def one(p):
    t,d=p; return t,d,run("base",SRC,d,"c2_"+t),run("cand",SRC,d,"c2_"+t)
res=[];perm=[];crash=[];strict=0;diff=0;sharedpass=[]
with ThreadPoolExecutor(12) as ex:
    for t,d,b,c in ex.map(one,probes):
        if "CRASH" in b or "CRASH" in c: crash.append((t,"CRASH" in b,"CRASH" in c)); continue
        nb={x["index"]:x["verdict"] for x in b["per_claim"]}; nc={x["index"]:x["verdict"] for x in c["per_claim"]}
        p_=[i for i in nc if nc[i] in NUMV and nb.get(i) not in NUMV]
        if p_ or c["grounding_score"]>b["grounding_score"] or (b["gate"]!="PASS" and c["gate"]=="PASS"): perm.append((t,d,b["gate"],c["gate"],p_))
        if [i for i in nb if nb[i] in NUMV and nc.get(i) not in NUMV]: strict+=1
        if b!=c: diff+=1
        if b["gate"]=="PASS" and c["gate"]=="PASS": sharedpass.append(t)
        res.append({"tag":t,"draft":d,"gb":b["gate"],"gc":c["gate"],"sb":b["grounding_score"],"sc":c["grounding_score"]})
json.dump(res,open(sys.argv[1],"w"),indent=1)
print("probes",len(probes),"crash",crash,"strict",strict,"diff",diff)
print("PERM",json.dumps(perm,indent=1)[:4000])
print("sharedpass",len(sharedpass),sharedpass[:40])
