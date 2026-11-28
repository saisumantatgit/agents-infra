import json,sys
b=json.load(open(sys.argv[1])); c=json.load(open(sys.argv[2]))
rank={"PASS":0,"NEEDS_WORK":1,"FAIL":2}
blk=[];cost=[];same=0;cr=[];br=[]
for h in b:
    x,y=b[h],c[h]
    if "error" in y and "error" not in x: cr.append((h,y)); continue
    if "error" in x:
        br.append((h,x["error"][-120:],y)); 
        if y.get("gate")=="PASS": blk.append((h,"base raised, cand PASS",y))
        continue
    loos = rank[y["gate"]]<rank[x["gate"]] or (x["kind"]!="NON_CLAIM" and y["kind"]=="NON_CLAIM")
    tight= rank[y["gate"]]>rank[x["gate"]] or (x["kind"]=="NON_CLAIM" and y["kind"]!="NON_CLAIM")
    if loos: blk.append((h,x,y))
    elif tight: cost.append((h,x,y))
    else: same+=1
print("n",len(b),"same",same,"BLOCKERS",len(blk),"cand_raise",len(cr),"base_raise",len(br),"tighten",len(cost))
for r in blk+cr: print("BLK",r)
for r in br: print("BASERAISE",r)
for r in cost: print("COST",r)
