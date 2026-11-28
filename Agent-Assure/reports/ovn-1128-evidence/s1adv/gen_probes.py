import json, sys
P=[]
def f(i,s,c): P.append({"id":i,"kind":"fab","src":s,"claim":c})
def h(i,s,c): P.append({"id":i,"kind":"honest","src":s,"claim":c})
# --- spelled runs ---
sp = [
 ("two hundred and five","two hundred","five"),
 ("a hundred","hundred","a hundred"),
 ("one and a half million","one million","half a million"),
 ("twenty-one","twenty","one"),
 ("two lakh fifty thousand","two lakh","fifty thousand"),
 ("half a million","million","half"),
 ("a dozen","dozen","twelve"),
 ("two and a half thousand","two thousand","half thousand"),
 ("three score and ten","three score","ten"),
 ("two hundred or three hundred","two hundred","three hundred"),
 ("forty to fifty","fifty","forty"),
 ("two point five million","two million","five million"),
 ("one and a quarter crore","one crore","quarter crore"),
 ("five crore","five","five lakh"),
 ("ten lakhs","ten","ten crores"),
 ("a half","half","a"),
 ("one and an half","one","an half"),
 ("two and a score","two","a score"),
 ("seventy-five thousand","seventy five","five thousand"),
 ("nine hundred and ninety nine","nine hundred","ninety nine"),
]
for k,(src,c1,c2) in enumerate(sp):
    h(f"sp{k}_same", f"enrolled {src} pilots", f"enrolled {src} pilots")
    f(f"sp{k}_a", f"enrolled {src} pilots", f"enrolled {c1} pilots")
    f(f"sp{k}_b", f"enrolled {src} pilots", f"enrolled {c2} pilots")
# reverse: claim is the compound, source has a fragment
for k,(src,c1,c2) in enumerate(sp[:12]):
    f(f"spr{k}", f"enrolled {c1} pilots and {c2} staff", f"enrolled {src} pilots")
# split sources: run in claim spans source tokens with intervening word
f("spx1","enrolled two hundred pilots and five staff","enrolled two hundred and five pilots")
f("spx2","enrolled one and a half pilots in a million","enrolled one and a half million pilots")
f("spx3","a score of two lakh pilots","enrolled two lakh pilots and a score")
f("spx4","enrolled two lakh and a half","enrolled two lakh pilots")
f("spx5","enrolled two and a half","enrolled two pilots")
f("spx6","enrolled two and a half","enrolled two and a pilots")
h("spx7","enrolled half of the pilots","enrolled half of the pilots")
h("spx8","a test score of seventy","a test score of seventy")
f("spx9","a test score of seventy","a test score of eighty")
f("spx10","enrolled twenty-one pilots","enrolled twenty-two pilots")
f("spx11","enrolled two hundred and five pilots","enrolled two hundred and six pilots")
f("spx12","enrolled two crore pilots","enrolled two lakh pilots")
f("spx13","enrolled a dozen pilots","enrolled a hundred pilots")
f("spx14","enrolled half a million pilots","enrolled half a billion pilots")
f("spx15","enrolled one and a half million","enrolled one and a half billion")
# --- licences ---
lic = [
 ("rose from 40 to 50 pilots","rose to 50 pilots","rose to 60 pilots","enrolled 50 pilots"),
 ("rose from £40 to £50","rose to £50","rose to £40","cost £50"),
 ("ranged from 40 to 50 pilots","ranged up to 50 pilots","ranged up to 40 pilots","enrolled 40 pilots"),
 ("enrolled 40-50 pilots","enrolled up to 50 pilots","enrolled up to 40 pilots","enrolled at least 50 pilots"),
 ("cost £40-£50","cost up to £50","cost at least £50","cost up to £40"),
 ("cost 40€-50€","cost up to 50€","cost at least 50€","cost 50€"),
 ("cost between £40 and £50","cost at least £40","cost at least £50","cost £40"),
 ("cost £40 to £50","cost no more than £50","cost no more than £40","cost £50"),
 ("grew from 1,000 to 1,200 users","grew to 1,200 users","grew from 1,200 users","had 1,000 users"),
 ("fell from 50 to 40 pilots","fell from 50 pilots","fell to 50 pilots","fell from 40 pilots"),
 ("rose by 300 to 1,000","rose by 300","rose to 300","rose by 1,000"),
 ("from 2019 to 2023 enrolled 200","to 2023 enrolled 200","to 2019 enrolled 200","in 2023 enrolled 200"),
 ("cost from ₹40 to ₹50","cost to ₹50","cost ₹50","cost from ₹50"),
 ("cost 40 or 50 pilots","cost up to 50 pilots","cost 50 pilots","cost at least 40 pilots"),
 ("enrolled 40-to-50 pilots","enrolled up to 50 pilots","enrolled 50 pilots","enrolled to 50 pilots"),
 ("enrolled 40 pilots to 50 pilots","enrolled up to 50 pilots","enrolled 50 pilots","enrolled to 50 pilots"),
 ("grew from 40 pilots to 50 pilots","grew to 50 pilots","grew 50 pilots","grew from 50 pilots"),
 ("cost from $40 to $50","cost to $50","cost $50","cost up to $50"),
]
for k,(s,ok,bad1,bad2) in enumerate(lic):
    h(f"lic{k}_ok", s, ok)
    f(f"lic{k}_b1", s, bad1)
    f(f"lic{k}_b2", s, bad2)
# licence attacks: author writes "to"/"from" before a figure
f("lta1","enrolled from 40 to 50 pilots","enrolled pilots up to 50 pilots")
f("lta2","enrolled from 40 to 50 pilots","enrolled close to 50 pilots")
f("lta3","enrolled from 40 to 50 pilots","enrolled pilots from 40 to 50 pilots and to 50")
f("lta4","enrolled from 40 to 50 pilots","enrolled 50 pilots, up from 40")
f("lta5","rose from £40 to £50","rose up to £40")
f("lta6","rose from £40 to £50","rose at least to £50")
f("lta7","rose from 40 to 50 pilots","rose through 50 pilots")
f("lta8","cost £40 to £50","cost up to £50 to £60")
f("lta9","cost from 40 to 50 percent","cost 50 percent")
f("lta10","cost from 40% to 50%","cost 50%")
h("lta11","cost from 40% to 50%","rose to 50%")
# --- currency glyphs ---
curs = ["£","€","¥","₹","₩","$","₽","₺","₦","฿","¢","₫","₱","₪"]
for k,c in enumerate(curs):
    f(f"cur{k}_pre", f"cost {c}40-{c}50", f"cost {c}50")
    f(f"cur{k}_bare", f"cost {c}40–{c}50", f"cost 50")
    f(f"cur{k}_post", f"cost 40{c}-50{c}", f"cost 50{c}")
    h(f"cur{k}_same", f"cost {c}40-{c}50", f"cost {c}40-{c}50")
for k,c in enumerate(["USD ","INR ","CHF ","EUR ","Rs. ","Rs ","GBP "]):
    f(f"code{k}_a", f"cost {c}40-{c}50", f"cost {c}50")
    f(f"code{k}_b", f"cost {c}40 to {c}50", f"cost {c}40")
    f(f"code{k}_c", f"cost 40-50 {c.strip()}", f"cost 50 {c.strip()}")
f("curmix1","cost £40-€50","cost €50")
f("curmix2","cost £40-$50","cost $50")
f("curfw","cost ￡40-￡50","cost £50")
f("curfw2","cost ＄40－＄50","cost $50")
f("cursp","cost £ 40 - £ 50","cost £ 50")
f("curlakh","cost ₹2 lakh-₹3 lakh","cost ₹3 lakh")
f("curcr","cost ₹5 crore","cost ₹5")
f("curcr2","cost ₹5 crore","cost ₹5 lakh")
f("curcr3","cost Rs 5 crore","cost Rs 5")
f("curcr4","cost 5-crore rupees","cost 5 rupees")
f("curcr5","cost 5 Crores","cost 5")
f("curcr6","cost 5 crore","cost 5")
f("curth","paid 2 thousand pilots","paid 2 pilots")
f("curhd","paid 2 hundred pilots","paid 2 pilots")
f("curdz","bought 4 dozen pilots","bought 4 pilots")
f("curbn","cost £5bn","cost £5")
f("curk","cost £5k","cost £5")
h("curcr_same","cost ₹5 crore","cost ₹5 crore")
# --- dashes / minus / NFKC ---
dashes=["-","‐","‑","‒","–","—","―","−","~","－","﹣","⸺","〜","～"]
for k,d in enumerate(dashes):
    f(f"dash{k}_cur", f"cost £40{d}£50", f"cost £50")
    f(f"dash{k}_bare", f"enrolled 40{d}50 pilots", f"enrolled 50 pilots")
f("nfkc1","enrolled ４０-５０ pilots","enrolled 50 pilots")
f("nfkc2","enrolled 40-50 pilots","enrolled ５０ pilots")
f("nfkc3","cost ￡４０-￡５０","cost ￡５０")
f("nfkc4","enrolled 4⁰-5⁰ pilots","enrolled 5⁰ pilots")
# --- dates ---
dts=["-dated","-based","-era","-2024","-th","-signed","-x","-1"]
for k,sfx in enumerate(dts):
    f(f"date{k}_swap", f"a 03/04/2023{sfx} memo", f"a 04/03/2023{sfx} memo")
    h(f"date{k}_same", f"a 03/04/2023{sfx} memo", f"a 03/04/2023{sfx} memo")
    f(f"date{k}_iso", f"a 2023-03-04{sfx} memo", f"a 2023-04-03{sfx} memo")
f("datex1","a 03/04/2023-dated memo","a 03/04/2023 memo dated 04/03")
f("datex2","a 03/04/2023 memo","a 04/03/2023-dated memo")
f("datex3","a 03–04–2023-dated memo","a 04–03–2023-dated memo")
f("datex4","a 03/04/2023‐dated memo","a 04/03/2023‐dated memo")
h("datex5","a 03/04/2023 memo","a 03/04/2023 memo")
f("datex6","a 03.04.2023-dated memo","a 04.03.2023-dated memo")
# --- digit groups ---
grp=[("total:1 200 pilots","total:200 pilots"),("total 1'200 pilots","total 200 pilots"),("total 1’200 pilots","total 200 pilots"),
 ("total 1  200 pilots","total 200 pilots"),("total 1​200 pilots","total 200 pilots"),("total 1 200,5 pilots","total 200,5 pilots"),
 ("total 1 200 pilots","total 200 pilots"),("total 1 200 pilots","total 200 pilots"),("total 1 200 pilots","total 1 pilots"),
 ("total 12 345 678 pilots","total 345 pilots"),("total 12 345 678 pilots","total 678 pilots"),("total 1 200 300 pilots","total 1 200 pilots"),
 ("total 1.200 pilots","total 200 pilots"),("total 1_200 pilots","total 200 pilots"),("total 1·200 pilots","total 200 pilots")]
for k,(s,c) in enumerate(grp):
    f(f"grp{k}", s, c)
    h(f"grp{k}_same", s, s)
h("grp_year","in 2019 200 pilots enrolled","200 pilots enrolled")
h("grp_two","bought 12 100-page manuals","bought 12 manuals")
json.dump(P, open(sys.argv[1],"w"), ensure_ascii=False, indent=0)
print(len(P))
