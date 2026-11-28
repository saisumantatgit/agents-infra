import json
subj=["bank","Bank","BANK","acme","Acme","__","_ bank","__ bank","__ Bank","bank_","İbank","Boldİ","ßank","STRAßE","ﬁrm","Firm","Σigma","ﬆore","Ａcme","ａcme","​bank","bank​","‏bank","‮bank","😀 bank","😀bank","1","2024","ǅx","Kelvin","ſtore","bank's","Bank’s","bank:","«bank»","(Bank)","- bank","* bank","café","café","Café","ﬂ","İ","ı Bank","ẞ","Ⅸ"]
preds=["fines","Fines","FINES","Charges","bans","Sues","Leaks","Halves","Crashes","quits"]
heads=set()
for s in subj:
    for p in ["fines","Fines"]:
        heads.add(f"{s} {p}")
for p in preds:
    for s in ["bank","__ bank","_ bank","İbank","ﬁrm","ẞank","​ bank"]:
        heads.add(f"{s} {p}")
extra=["Boldİfines","BoldİFines","boldİfines","__ bank Fines","__ Bank fines","Bank fines","__Bank__ fines","Charges","bank Fines","bank Fines.","bank Fines!","bank Fines?","...bank Fines","__bank Fines__","bank Fines","bank Fines","bank_Fines","bank-Fines","bank—Fines","bank Fineſ","bank Fıne s","bank FİNES","bank ＦＩＮＥＳ","bank ｆｉｎｅｓ","bank ﬁnes","bank Ｆines","bank ​Fines","bank Fi​nes","bank F́ines","bank Fineṡ","bank 😀Fines","bank ‏Fines","Acme can't fines","Acme cannot Fines","Acme CANNOT fines","Acme isn't Fines","Acme Isn’t fines","n't Fines","N'T fines","cannot fines","Cannot Fines","Acme fined","Acme Fined","Acme collapsed","acme collapsed","__ acme collapsed","Acme lied","Bank found","Regulator fines bank","regulator Fines bank","The bank fines","the bank Fines","Bank fines customers","Ⅸ Fines","ǅ Fines","ǅx fines","ﬀ fines","ßß Fines","ß̇ folds","ß̇ Folds","ıẞ̇ acme","_ resigns Crashes","_ resigns crashes","__ stumbles Leaks","hacks İcannot","X Bans Aß","Σ Fines","ς fines","Σ fines","bank Σines","bank ﬁnes","Bank ﬁnes","İ Fines","İ fines","i̇ fines","İ fines","İİ fines","bank'fines","bank’Fines","bank'Fines","Bank'fines","1 Fines","42 fines","the Fines","A Fines","The bank Fines"]
heads.update(extra)
json.dump(sorted(heads), open(__import__("sys").argv[1],"w"), ensure_ascii=False)
print(len(heads))
