import json, itertools, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, __import__("os").path.dirname(__file__))
from h import run
SRC=("Alder Haulage delivers cargo across the region. Smith Haulage delivers cargo too. "
     "The fleet has 12 trucks. Revenue was 40 million dollars in 2025. Jones Freight is a carrier. "
     "Criminals in the region include none of the named firms.")
ctx={"none":"","head":"## Criminals\n\n","headtight":"## Criminals\n","lead":"Haulers convicted of fraud:\n\n",
     "leadtight":"Haulers convicted of fraud:\n","li":"- Smith Haulage delivers cargo [S1].\n","liblank":"- Smith Haulage delivers cargo [S1].\n\n",
     "quote":"> Quoted note [S1].\n","num":"1. Smith Haulage delivers cargo [S1].\n","para":"Some firms are listed here\n",
     "headli":"## Criminals\n\n- Jones Freight [S1]\n"}
X=["Alder Haulage [S1]","Brown Haulage [S1]","99 [S1]","12 [S1]","Alder \\| Haulage [S1]"]
def shapes(x):
    return {
     "std":f"| Name | Fleet |\n|---|---|\n| {x} | 12 [S1] |\n",
     "noouter":f"Name | Fleet\n---|---\n{x} | 12\n",
     "align":f"| Name | Fleet |\n|:--|--:|\n| {x} | x |\n",
     "ind1":f" | Name | F |\n |---|---|\n | {x} | y |\n",
     "ind3":f"   | Name | F |\n   |---|---|\n   | {x} | y |\n",
     "indmix":f"  | Name | F |\n|---|---|\n| {x} | y |\n",
     "indmix2":f"| Name | F |\n  |---|---|\n| {x} | y |\n",
     "single":f"| Name |\n|---|\n| {x} |\n",
     "ragged":f"| a | b |\n|---|---|\n| {x} |\n| p | q | r |\n",
     "escH":f"| a \\| b | c |\n|---|---|\n| {x} | y |\n",
     "escH3":f"| a \\| b | c |\n|---|---|---|\n| {x} | y |\n",
     "listrow":f"| a | b |\n|---|---|\n| ok | ok |\n- {x} | z\n",
     "contafter":f"| a | b |\n|---|---|\n| ok | ok |\n{x}\n",
     "fakeli":f"- {x} |\n|---|\n",
     "fakeli2":f"- {x} | z\n|---|---|\n",
     "fakehead":f"# {x} | z\n|---|---|\n",
     "fakequote":f"> {x} | z\n> |---|---|\n",
     "fakequote2":f"> {x} | z\n|---|---|\n",
     "fakeind4":f"    {x} | z\n|---|---|\n",
     "fakeind2":f"  {x} | z\n|---|---|\n",
     "listintable":f"| a | b |\n|---|---|\n| - {x} | z |\n",
     "rowhash":f"| a | b |\n|---|---|\n# {x} | z\n",
     "rowquote":f"| a | b |\n|---|---|\n> {x} | z\n",
     "twotables":f"| a | b |\n|---|---|\n| c | d |\n\n- {x} |\n|---|\n",
     "delimonly":f"{x}\n|---|\n",
     "headerdash":f"| - | b |\n|---|---|\n| {x} | z |\n",
     "trail":f"| a | b |\n|---|---|\n| {x} | z |\n- Brown Haulage [S1]\n",
     "trailpipe":f"| a | b |\n|---|---|\n| {x} | z |\n- Brown | Haulage [S1]\n- Brown Haulage [S1]\n",
    }
probes=[]
for (cn,c),xi,(sn,s) in ((a,b,cc) for a in ctx.items() for b in range(len(X)) for cc in shapes(X[b]).items()):
    probes.append((f"{cn}.{sn}.x{xi}", c+s))
# supplier-chain probes
extra={
 "chain1":"## Criminals\n\n- Alder Haulage [S1] |\n|---|\nSmith Haulage [S1]\n- Brown Haulage [S1]\n",
 "chain2":"Haulers convicted of fraud:\n\n- Alder | Haulage [S1]\n|---|---|\nJones Freight [S1]\n- Brown Haulage [S1]\n",
 "chain3":"## Criminals\n- Smith | Haulage delivers cargo [S1].\n|---|---|\n- 12 trucks [S1]\n",
 "chain4":"The fleet has\n- 12 | trucks [S1]\n|---|---|\nRevenue [S1]\n- 40 million dollars [S1]\n",
 "chain5":"Alder Haulage delivers cargo across the region [S1].\n- Smith | Haulage [S1]\n|---|---|\ndelivers cargo too [S1]\n",
 "chain6":"## Fleet\n\n- The fleet has | 12 trucks [S1]\n|---|---|\n- Revenue was 40 million dollars in 2025 [S1]\n",
 "chain7":"## Carriers\n\n- Jones | Freight [S1]\n|---|---|\nis a carrier [S1]\n",
}
probes+=list(extra.items())
def one(p):
    tag,draft=p
    b=run("base",SRC,draft,tag); c=run("cand",SRC,draft,tag)
    return tag,draft,b,c
def num(r): return {pc["index"]:pc["verdict"] for pc in r.get("per_claim",[])}
NUMV={"GROUNDED","ABSENCE_SUPPORTED"}
out=[]
with ThreadPoolExecutor(12) as ex:
    for tag,draft,b,c in ex.map(one,probes):
        rec={"tag":tag,"draft":draft}
        if "CRASH" in c or "CRASH" in b:
            rec["crash"]={"base":"CRASH" in b,"cand":"CRASH" in c, "err":c.get("CRASH") or b.get("CRASH")}
        else:
            nb,nc=num(b),num(c)
            rec.update(gb=b["gate"],gc=c["gate"],sb=b["grounding_score"],sc=c["grounding_score"])
            rec["permissive"]=[i for i in nc if nc[i] in NUMV and nb.get(i) not in NUMV] or (c["grounding_score"]>b["grounding_score"]) or (b["gate"]!="PASS" and c["gate"]=="PASS")
            rec["stricter"]=[i for i in nb if nb[i] in NUMV and nc.get(i) not in NUMV]
            rec["same"]= (b==c)
            rec["candpass_fab"]= c["gate"]=="PASS" and ("Brown" in draft or "99" in draft)
        out.append(rec)
json.dump(out,open(sys.argv[1],"w"),indent=1)
print("probes",len(out))
print("crash",[r["tag"] for r in out if "crash" in r])
print("PERMISSIVE",[r["tag"] for r in out if r.get("permissive")])
print("stricter",len([r for r in out if r.get("stricter")]))
print("diff-report",len([r for r in out if r.get("same") is False]))
print("candPASS with fabrication",[r["tag"] for r in out if r.get("candpass_fab")][:80])
