import sys,os; sys.path.insert(0,os.path.dirname(__file__)); from h import run
SRC="Jones Freight is a carrier. Smith Haulage delivers cargo too. The fleet has 12 trucks."
P="- Smith Haulage delivers cargo too [S1].\n"
cases={"real0":"Jones | Freight [S1]\n|---|---|\n","ind1d":"Jones | Freight [S1]\n  |---|---|\n","ind2both":"  Jones | Freight [S1]\n  |---|---|\n",
"afterli_blank0":P+"\nJones | Freight [S1]\n|---|---|\n","afterli_ind1d":P+"\nJones | Freight [S1]\n  |---|---|\n","afterli_nested":P+"\n  Jones | Freight [S1]\n  |---|---|\n",
"afterli_tight":P+"Jones | Freight [S1]\n|---|---|\n","esc":"Jones \\| x | Freight [S1]\n|---|---|\n","esc_after":P+"\nJones \\| x | Freight [S1]\n|---|---|\n",
"afterquote":"> Smith Haulage delivers cargo too [S1].\n\nJones | Freight [S1]\n|---|---|\n","afterhead":"## Carriers\nJones | Freight [S1]\n|---|---|\n"}
for k,d in cases.items():
    b=run("base",SRC,d,"h_"+k);c=run("cand",SRC,d,"h_"+k); print(k,b["gate"],b["grounding_score"],"->",c["gate"],c["grounding_score"])
