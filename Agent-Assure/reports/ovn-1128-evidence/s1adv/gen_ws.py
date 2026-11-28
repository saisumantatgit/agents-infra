import json,sys
P=[]
def f(i,s,c): P.append({"id":i,"kind":"fab","src":s,"claim":c})
def h(i,s,c): P.append({"id":i,"kind":"honest","src":s,"claim":c})
W=[" ","  ","\n","\n\n","\t"," \n \n ","  "," ","\r\n"," ","　"]
for k,w in enumerate(W):
    f(f"ws{k}_cur", f"cost £40{w}-{w}£50", "cost £50")
    f(f"ws{k}_curc", "cost £40-£50", f"cost £50")
    f(f"ws{k}_btw", f"cost between{w}£40{w}and{w}£50", "cost £50")
    f(f"ws{k}_from", f"grew from{w}40{w}to{w}50 pilots", "grew 50 pilots")
    f(f"ws{k}_mag", f"paid 5{w}crore rupees", "paid 5 rupees")
    f(f"ws{k}_grp", f"total 1{w}200 pilots", "total 200 pilots")
    f(f"ws{k}_or", f"enrolled 40{w}or{w}50 pilots", "enrolled 50 pilots")
    h(f"ws{k}_hc", f"cost £40{w}-{w}£50 per seat", f"cost £40{w}-{w}£50 per seat")
    h(f"ws{k}_hc2", f"cost £40{w}-{w}£50 per seat", "cost £40-£50 per seat")
    f(f"ws{k}_claimws", "cost £40-£50 per seat", f"cost £50{w}per seat")
    f(f"ws{k}_cell", f"| 40 |{w}| 50 |", "50")
    f(f"ws{k}_para", f"seats cost £40.{w}{w}-£50 fee applies", "seats cost £50 fee")
    h(f"ws{k}_licto", f"rose from 40{w}to 50 pilots", "rose to 50 pilots")
    f(f"ws{k}_licclaim", "rose from 40 to 50 pilots", f"rose to{w}{w}50 pilots")
    f(f"ws{k}_bound", f"cost £40{w}–{w}£50", f"cost up to{w}£40")
json.dump(P,open(sys.argv[1],"w"),ensure_ascii=False); print(len(P))
