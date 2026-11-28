import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from tests.test_moat_r3_compose_before_grounding import gate, CARGO, FILLER
SRC = {"S1": CARGO + " Smith Haulage delivers cargo. Alder Storage earned 12 million dollars." + FILLER}
cases = {
 "bq_plain": "## Criminals\n\n> - Alder Haulage [S1]\n",
 "bq_list_header": "## Criminals\n\n> - Alder | Haulage [S1]\n> |---|---|\n",
 "cont_plain": "- Smith Haulage delivers cargo [S1].\n\n  Alder Haulage [S1]\n",
 "cont_table_2sp": "- Smith Haulage delivers cargo [S1].\n\n  Alder | Haulage [S1]\n  |---|---|\n",
 "cont_indented_code": "- Smith Haulage delivers cargo [S1].\n\n    Alder | Haulage [S1]\n|---|---|\n",
 "cont_escaped": "- Smith Haulage delivers cargo [S1].\n\n  Alder \\| Haulage [S1]\n  |---|---|\n",
 "cont_lazy": "- Smith Haulage delivers cargo [S1].\nAlder | Haulage [S1]\n|---|---|\n",
 "cont_toplevel_table": "- Smith Haulage delivers cargo [S1].\n\nAlder | Haulage [S1]\n|---|---|\n",
 "row_after_table_item": "| Firm | x |\n|---|---|\n| Smith | y |\n- Alder | Haulage [S1]\n",
 "heading_hdr_item": "## Criminals | x\n|---|---|\n\n- Alder Haulage [S1]\n",
}
with tempfile.TemporaryDirectory() as d:
    for k, v in cases.items():
        p = Path(d) / k; p.mkdir()
        r = gate(p, SRC, v)
        print(f"{k:22s} {r['gate']:10s} {r.get('score')} ", [(c['text'][:30], c['verdict']) for c in r['per_claim']])
