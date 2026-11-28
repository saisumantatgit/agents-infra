import sys, importlib.util
sys.path.insert(0, sys.argv[1])
spec = importlib.util.spec_from_file_location("g", sys.argv[2]); g = importlib.util.module_from_spec(spec); sys.modules["g"]=g; spec.loader.exec_module(g)
import os; TEMPLATE=os.environ["T"]; hits=[]
for cp in range(0x110000):
    c=chr(cp)
    if 0xD800<=cp<=0xDFFF: continue
    h=TEMPLATE.format(c)
    w=g._tokenize(g._e2_trim(h))
    if g._e2_aligned_capitals(h,w) is None: hits.append(c)
print(len(hits), [hex(ord(c)) for c in hits[:20]])
