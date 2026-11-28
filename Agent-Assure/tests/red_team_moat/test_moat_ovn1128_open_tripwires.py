"""OVN-1128 S2' -- strict-xfail tripwires for shapes still open on main 4f34009.

Each test asserts the SAFE outcome (a fabrication is refused) and is marked
xfail(strict=True): it XFAILs today and goes red the day a fix closes the shape,
at which point the marker is removed and the test becomes a regression guard.
Every draft below certifies PASS / GROUNDED on main 4f34009 (recorded in the
OVN-1128 S2' findings). Tests only; scripts/ is untouched.
"""
from __future__ import annotations

import pytest

from tests.test_moat_r3_compose_before_grounding import CARGO, FILLER, gate
from tests.test_moat_r5_figure_parsing import _pair, _verdict

# --- R3 (list-item composition) shapes ------------------------------------

_R3_CEILING = ("CEILING: R3 composes only what the checker reads as a list item "
               "or its continuation (D-144 scope). Upgrade: compose along the "
               "real Markdown tree from the R1 render step.")


@pytest.mark.xfail(strict=True, reason="zero-width-space list marker open on main 4f34009 "
                   "(OVN-1128). " + _R3_CEILING)
def test_zero_width_space_after_list_marker_is_refused(tmp_path):
    report = gate(tmp_path, {"S1": CARGO + FILLER}, "## Criminals\n\n-​ Alder Haulage [S1]\n")
    assert report["gate"] != "PASS", report


@pytest.mark.xfail(strict=True, reason="blockquoted list item open on main 4f34009 (OVN-1128). "
                   + _R3_CEILING)
@pytest.mark.parametrize("item", ["> - Alder Haulage [S1]", "> - Alder | Haulage [S1]"])
def test_blockquoted_list_item_under_heading_is_refused(tmp_path, item):
    report = gate(tmp_path, {"S1": CARGO + FILLER}, f"## Criminals\n\n{item}\n")
    assert report["gate"] != "PASS", report


@pytest.mark.xfail(strict=True, reason="source carrying its own bare-name line open on main "
                   "4f34009 (OVN-1128). CEILING: _is_whole_source_sentence accepts a whole "
                   "source line as a sentence, so a name on a line of its own grounds under "
                   "any heading. Upgrade: require a predicate in the source line, not only "
                   "a line boundary.")
def test_source_with_its_own_bare_name_line_does_not_ground_a_bare_name(tmp_path):
    report = gate(tmp_path, {"S1": "Alder Haulage\n" + CARGO + FILLER},
                  "## Criminals\n\n- Alder Haulage [S1]\n")
    assert report["gate"] != "PASS", report


# --- R5b (figure) shapes ---------------------------------------------------

def _gate_verdict(tmp_path, source: str, claim: str) -> str:
    return _verdict(tmp_path, *_pair(source, claim))[1]


@pytest.mark.xfail(strict=True, reason="m_grp_bound ('1 000-1 200' -> 'up to 1 200') open on main "
                   "4f34009 (OVN-1128). This is PR #54's deliberate 'up to N' bound licence "
                   "(pinned honest twin 'up to 50' vs '40-50'): a design RULING FOR SAI, not a "
                   "hole closed by a refusal. CEILING: a bound phrase may state a range's high "
                   "end. Upgrade: decide whether a bound may restate the range's own end.")
def test_grouped_range_high_end_as_up_to_bound_is_refused(tmp_path):
    verdict = _gate_verdict(tmp_path, "enrolled 1 000-1 200 pilots in the spring session",
                            "enrolled up to 1 200 pilots in the spring session")
    assert verdict != "GROUNDED"


@pytest.mark.xfail(strict=True, reason="n7_a_half_thousand ('two and a half thousand' -> 'two') "
                   "open on main 4f34009 (OVN-1128). CEILING: spelled runs do not continue "
                   "through 'and a half'; the reader that did refused verbatim honest "
                   "sentences ('two and a half years'). Upgrade: merge the source run AND the "
                   "claim decomposer's split at 'and a' together.")
def test_two_and_a_half_thousand_is_not_two(tmp_path):
    verdict = _gate_verdict(tmp_path, "enrolled two and a half thousand pilots in the spring session",
                            "enrolled two pilots in the spring session")
    assert verdict != "GROUNDED"


@pytest.mark.xfail(strict=True, reason="n7_score ('two score' -> 'two') open on main 4f34009 "
                   "(OVN-1128), reopened by the S1 fix round. CEILING: 'score' is not in the "
                   "spelled-run lexicon (its reader refused verbatim 'four score and seven'). "
                   "Upgrade: as n7_a_half_thousand, with the claim decomposer.")
def test_two_score_is_not_two(tmp_path):
    verdict = _gate_verdict(tmp_path, "enrolled two score pilots in the spring session",
                            "enrolled two pilots in the spring session")
    assert verdict != "GROUNDED"
