import importlib.util, sys, random, json, traceback
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name]=m; spec.loader.exec_module(m); return m
import os
H=os.path.expanduser("~/vibe-coding/Agents/")
B=load("gc_base", H+"ai-ovn1128-cm/Agent-Assure/scripts/ground_check.py")
C=load("gc_cand", H+"ai-ovn1128-m4/Agent-Assure/scripts/ground_check.py")
class S:  # minimal source
    def __init__(s,t): s.text=t
src=[S("The board met in April and published its minutes online.")]
def run(m,h):
    try: return ("ok", m._e2_heading_asserts(h, src, {}))
    except Exception as e: return ("raise", type(e).__name__)
alpha = list("abcABC sS_-'’.,!?:") + ["İ","ı","ß","ẞ","ﬁ","ﬂ","Σ","σ","ς","ʼn","ǅ","ǆ","Ǆ","́","̇","Ａ","ｆ","​","‍","﻿","😀","‏","‮","1","٣","ⅰ","Ⅸ","K","Å","ſ","ﬀ","ᾈ","ŉ","Ꭰ","ꭰ","­","'","n't","N'T","cannot","CANNOT","Cannot"]
preds=["fines","Fines","FINES","charges","Charges","bans","Bans","sues","Sues","leaks","Leaks","quits","Quits","crashes","Crashes","halves","Halves","doubles","lies","Lies","hides","fails","Fails","folds","finds","admits","arrests","resigns","hacks","cheats","stumbles","collapses"]
subj=["bank","Bank","BANK","acme","Acme","ceo","CEO","İbank","ßank","ﬁrm","Firm","firm","Σigma","ςx","Ａcme","ａcme","x","X","_","__","1","Ⅸ","Kelvin","ǅx","ǆx"]
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 0)
cases=set()
for s in subj:
    for p in preds:
        for sep in [" ","  "," "," ","_"," _"]:
            cases.add(s+sep+p)
for _ in range(int(sys.argv[2]) if len(sys.argv)>2 else 200000):
    k=random.randint(1,4); parts=[]
    for j in range(k):
        r=random.random()
        if r<0.4: parts.append(random.choice(preds))
        elif r<0.7: parts.append(random.choice(subj))
        else: parts.append("".join(random.choice(alpha) for _ in range(random.randint(1,4))))
    cases.add(random.choice(["",""," ","_","__","'",".","-","​","‏","İ","ß"]).join(parts) if random.random()<0.3 else " ".join(parts))
    if random.random()<0.3:
        c=" ".join(parts); pos=random.randint(0,len(c)); cases.add(c[:pos]+random.choice(alpha)+c[pos:])
stats={"n":0,"loosen":[],"cand_raise":[],"base_raise":0,"tighten":[]}
for h in cases:
    stats["n"]+=1
    b=run(B,h); c=run(C,h)
    if c[0]=="raise": stats["cand_raise"].append((h,c[1],b))
    if b[0]=="raise":
        stats["base_raise"]+=1
        stats.setdefault("braise_kinds",{}).setdefault(b[1]+"->"+str(c),[]).append(h)
    if b==("ok",True) and c!=("ok",True): stats["loosen"].append((h,b,c))
    if b==("ok",False) and c==("ok",True): stats["tighten"].append(h)
print(json.dumps({"n":stats["n"],"loosen":stats["loosen"][:20],"n_loosen":len(stats["loosen"]),"cand_raise":stats["cand_raise"][:20],"n_cand_raise":len(stats["cand_raise"]),"base_raise":stats["base_raise"],"n_tighten":len(stats["tighten"]),"braise":{k:(len(v),v[:5]) for k,v in stats.get("braise_kinds",{}).items()},"tighten_sample":stats["tighten"][:40]},ensure_ascii=False,indent=1))
