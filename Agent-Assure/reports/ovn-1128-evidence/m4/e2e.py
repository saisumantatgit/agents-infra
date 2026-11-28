import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from tests.red_team_moat._h_helpers import gate
BODY = "The board met in April and published its minutes online"
for h in ["Boldİfines", "Bank fines", "__ bank Fines", "bank Fines", "__ Bank fines"]:
    with tempfile.TemporaryDirectory() as d:
        try:
            r = gate(Path(d), BODY, draft=f"## {h}\n\n{BODY} [S1].\n")
            print(repr(h), r["gate"], [(c["kind"], c.get("verdict")) for c in r["per_claim"]])
        except AssertionError as e: print(repr(h), "NO REPORT", str(e)[-200:])
