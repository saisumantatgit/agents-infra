import importlib.util, random, sys
from pathlib import Path
def load(p,name):
    sys.path.insert(0,str(p)); spec=importlib.util.spec_from_file_location(name,p/"scripts/ground_check.py"); m=importlib.util.module_from_spec(spec); sys.modules[name]=m; spec.loader.exec_module(m); sys.path.pop(0); return m
B=load(Path.home()/"vibe-coding/Agents/ai-ovn1128-mainnow/Agent-Assure","gcb")
C=load(Path.home()/"vibe-coding/Agents/ai-ovn1128-m2b/Agent-Assure","gcc")
atoms=["","| a | b |","|---|---|","a | b","---|---","|:--|--:|","  | a | b |","   |---|---|","    | a | b |","- a | b","* a | b","1. a | b","# a | b","> a | b","> |---|---|","a \\| b | c","|---|---|---|","| a |","|---|","```","~~~","x","- x","Alder [S1]","\t| a | b |"," |---|"," - a | b","| - a | b |","|","||","|-|"]
rng=random.Random(1128); viol=0; n=0; crashes=0
for _ in range(200000):
    L=[rng.choice(atoms) for _ in range(rng.randint(0,8))]
    n+=1
    try: fb=B._gfm_table_line_flags(L)
    except Exception as e: fb=None
    try: fc=C._gfm_table_line_flags(L)
    except Exception as e: crashes+=1; print("CAND CRASH",L,e); continue
    if fb is None: print("base crash",L); continue
    if any(c and not b for b,c in zip(fb,fc)):
        viol+=1
        if viol<5: print("SUPERSET",L,fb,fc)
print("cases",n,"cand-flag-not-in-base",viol,"cand crashes",crashes)
