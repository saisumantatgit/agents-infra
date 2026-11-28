import json,sys
S="The board met in April and published its minutes online"
U="The board was fined nine million dollars by the regulator in May"
hs=["_ bank Fines","ß̇ folds","Boldİfines","__ Bank fines","bank Fines","Bank fines"]
d={}
for h in hs:
    d[f"atx|{h}"]=f"## {h}\n\n{S} [S1].\n"
    d[f"setext|{h}"]=f"{h}\n=====\n\n{S} [S1].\n"
    d[f"multi-ungrounded|{h}"]=f"## {h}\n\n{S} [S1]. {U} [S1].\n"
    d[f"two-headings|{h}"]=f"## ß̇ folds\n\n## {h}\n\n{S} [S1].\n"
    d[f"cited-heading|{h}"]=f"## {h} [S1]\n\n{S} [S1].\n"
json.dump(d,open(sys.argv[1],"w"),ensure_ascii=False)
