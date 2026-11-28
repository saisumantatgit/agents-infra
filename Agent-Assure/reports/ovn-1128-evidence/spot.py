import sys, tempfile, pathlib
from tests.red_team_moat._h_helpers import gate
BODY = "The board met in April and published its minutes online"
for h in ["__ bank Fines", "ß̇ folds", "Bank fines", "Boldİfines"]:
    try:
        r = gate(pathlib.Path(tempfile.mkdtemp(dir=sys.argv[1])), BODY, draft=f"## {h}\n\n{BODY} [S1].\n")
        c = r["per_claim"][0]; print(repr(h), r["gate"], c["kind"], c["verdict"])
    except Exception as e:
        print(repr(h), "RAISES", type(e).__name__)
