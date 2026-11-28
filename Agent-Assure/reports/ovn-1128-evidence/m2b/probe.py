import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from tests.test_moat_r3_compose_before_grounding import gate, CARGO, FILLER
SRC = {"S1": CARGO + " Smith Haulage delivers cargo. Alder Storage earned 12 million dollars." + FILLER}
cases = {
 "A1": "## Criminals\n\n- Alder Haulage [S1] |\n|---|\n",
 "A2": "## Criminals\n\n- Alder | Haulage [S1]\n|---|---|\n",
 "row_list_item": "## Criminals\n\n| Firm |\n|---|\n- Alder Haulage [S1] |\n",
 "row_list_item2": "## Criminals\n\n| Firm | x |\n|---|---|\n- Alder | Haulage [S1]\n",
 "bq_header_cont": "## Criminals\n\n- Smith Haulage [S1]\n> Alder | Haulage [S1]\n|---|---|\n",
 "bq_list_header": "## Criminals\n\n> - Alder | Haulage [S1]\n> |---|---|\n",
 "lazy_header": "## Criminals\n\n- Smith Haulage [S1]\nAlder | Haulage [S1]\n|---|---|\n",
 "indented_code_header": "## Criminals\n\n- Smith Haulage [S1]\n\n    Alder | Haulage [S1]\n|---|---|\n",
 "escaped_pipe": "## Criminals\n\n- Smith Haulage [S1]\n\n  Alder \\| Haulage [S1]\n  |---|---|\n",
 "escaped_pipe2": "## Criminals\n\n- Alder \\| Haulage [S1]\n|---|---|\n",
 "heading_header": "## Criminals | x\n|---|---|\n- Alder Haulage [S1]\n",
 "cont_fig_table": "- Alder Haulage [S1]\n\n  12 | million dollars [S1]\n  |---|---|\n",
 "numbered": "## Criminals\n\n1. Alder | Haulage [S1]\n|---|---|\n",
 "ctrl_plain": "## Criminals\n\n- Alder Haulage [S1]\n",
 "real_table": "## Firms\n\n| Firm | Activity |\n|---|---|\n| Alder Haulage [S1] | delivers cargo [S1] |\n",
}
with tempfile.TemporaryDirectory() as d:
    for k, v in cases.items():
        p = Path(d) / k; p.mkdir()
        r = gate(p, SRC, v)
        print(f"{k:22s} {r['gate']:10s} {r.get('score')} ", [(c['text'][:30], c['verdict']) for c in r['per_claim']])
