import sys, tempfile, pathlib, time
from tests.red_team_moat._h_helpers import gate
cases = [("granted 7 trıllion yen to staff", "granted 7 yen to staff"),
         ("granted 7 trİllion yen to staff", "granted 7 yen to staff"),
         ("served two and a half years in office during the long reform period", "served two and a half years in office during the long reform period"),
         ("charged £40-£50 per pilot in the spring session", "charged £50 per pilot in the spring session"),
         ("enrolled two lakh pilots in the spring session", "enrolled two pilots in the spring session")]
for src, claim in cases:
    t=time.time()
    try:
        r = gate(pathlib.Path(tempfile.mkdtemp(dir=sys.argv[1])), src, draft=f"{claim} [S1].\n")
        print(r["gate"], r["per_claim"][0]["verdict"], f"{time.time()-t:.2f}s", "|", claim[:50])
    except Exception as e:
        print("RAISES", type(e).__name__, "|", claim[:50])
