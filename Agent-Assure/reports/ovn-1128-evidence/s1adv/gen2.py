import json,sys
P=[]
def h(i,s,c=None): P.append({"id":i,"kind":"honest","src":s,"claim":c or s})
def f(i,s,c): P.append({"id":i,"kind":"fab","src":s,"claim":c})
for k,s in enumerate(["served two and a half years in office","raised three and a half million pounds","waited two and a half hours",
  "enrolled one and a half thousand pilots","grew four and a quarter percent","hired two and a half thousand staff",
  "ran for three and a half miles","lasted six and a half weeks","cost ten and a half million dollars","took twelve and a half days",
  "aged four score and seven years","needed two or three pilots","enrolled forty to fifty pilots","enrolled two hundred and fifty pilots",
  "paid two lakh rupees","paid five crore rupees","paid two lakh fifty thousand rupees","bought a dozen boats","bought half a dozen boats",
  "earned two and a half times more","sold two and a half lakh units","spent one crore and a half","held a score of meetings",
  "earned half a million pounds","served a quarter of the pilots","met three times and a half dozen staff"]):
    h(f"hon{k}", s)
for k,s in enumerate(["earned 5 lakh rupees","earned 5 crore rupees","cost £40-£50 per seat","cost 40€-50€ per seat","cost between £40 and £50",
  "a 03/04/2023-dated memo","a 2023-03-04-based audit","total:1 200 pilots","enrolled 40 or 50 pilots","enrolled from 40 to 50 pilots",
  "rose from 40 to 50 pilots","cost ¥4,000-¥5,000","cost ₹40-₹50 lakh","bought 4 dozen boats","paid 2 thousand rupees",
  "cost USD 40-50","cost CHF 40 to 50","enrolled 1 200 pilots","enrolled 40–50 pilots in 2019–2020","cost −£40 to −£50"]):
    h(f"hond{k}", s)
for k,(w) in enumerate(["trıllion","bıllion","mıllion","bİllion","trİllion","mİllion","BİLLİON","MıLLıON"]):
    f(f"crs{k}", f"granted 7 {w} yen to staff", "granted 7 yen to staff")
    f(f"crc{k}", "granted 7 yen to staff", f"granted 7 {w} yen to staff")
json.dump(P,open(sys.argv[1],"w"),ensure_ascii=False); print(len(P))
