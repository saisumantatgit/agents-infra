import sys; sys.path.insert(0, sys.argv[1])
import importlib.util
spec = importlib.util.spec_from_file_location("g", sys.argv[2]); g = importlib.util.module_from_spec(spec); sys.modules["g"]=g; spec.loader.exec_module(g)
for h in ["Boldİfines", "__ Bank fines", "__ bank Fines", "bank Fines", "Bank fines", "__Bank__ fines", "Quay Trust folds", "Charges", "ﬁnes Bank"]:
    try: print(repr(h), g._e2_heading_asserts(h, [], {}))
    except Exception as e: print(repr(h), "EXC", type(e).__name__, e)
