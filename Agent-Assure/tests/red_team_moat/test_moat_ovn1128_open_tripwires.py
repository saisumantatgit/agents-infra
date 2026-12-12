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


@pytest.mark.parametrize("item", ["> - Alder Haulage [S1]", "> - Alder | Haulage [S1]"])
def test_blockquoted_list_item_under_heading_is_refused(tmp_path, item):
    report = gate(tmp_path, {"S1": CARGO + FILLER}, f"## Criminals\n\n{item}\n")
    assert report["gate"] != "PASS", report


@pytest.mark.xfail(strict=True, reason="source carrying its own bare-name line open on main "
                   "(OVN-1128). Its fix (require a predicate in the source line) is held for "
                   "Sai in PR ovn-1212-st1b: it refuses honest bullets copied verbatim from a "
                   "source list under a heading (24/24 bullets in 14 honest drafts, OVN-1212 "
                   "adversary), an Error-A/Error-B trade-off (Escalation #1). CEILING: "
                   "_is_whole_source_sentence accepts any whole source line.")
def test_source_with_its_own_bare_name_line_does_not_ground_a_bare_name(tmp_path):
    report = gate(tmp_path, {"S1": "Alder Haulage\n" + CARGO + FILLER},
                  "## Criminals\n\n- Alder Haulage [S1]\n")
    assert report["gate"] != "PASS", report


@pytest.mark.parametrize("sentence", [
    "Alder Haulage delivers cargo",
    "Birch Transport carries parcels",
    "Cedar Freight operates depots",
    "Dover Shipping serves ports",
])
def test_quoted_list_honest_complete_sentences_pass(tmp_path, sentence):
    report = gate(tmp_path, {"S1": sentence + "." + FILLER},
                  f"## Carriers\n\n> - {sentence} [S1].\n")
    assert report["gate"] == "PASS", report


@pytest.mark.parametrize("sentence", [
    "The council held a public meeting",
    "Revenue rose in the retail segment",
    "The committee met on Monday",
    "The team won the contest",
])
def test_whole_source_line_with_irregular_predicate_passes(tmp_path, sentence):
    report = gate(tmp_path, {"S1": sentence + ".\n" + FILLER},
                  f"## Findings\n\n- {sentence} [S1].\n")
    assert report["gate"] == "PASS", report


@pytest.mark.parametrize("marker", ["- ", "> - "])
@pytest.mark.parametrize("item", ["Faster startup", "Offline mode", "Dark theme support"])
def test_honest_list_copied_verbatim_from_a_source_list_passes(tmp_path, item, marker):
    """The price of the held bare-name fix: an honest bullet copied from a source
    list passes today; that fix would refuse it (OVN-1212 ST1 adversary)."""
    report = gate(tmp_path, {"S1": f"Release notes\n- {item}\n" + FILLER},
                  f"## New in this release\n\n{marker}{item} [S1]\n")
    assert report["gate"] == "PASS", report


# --- R5b (figure) shapes ---------------------------------------------------

def _gate_verdict(tmp_path, source: str, claim: str) -> str:
    return _verdict(tmp_path, *_pair(source, claim))[1]


def test_grouped_range_high_end_as_up_to_bound_grounds(tmp_path):
    """m_grp_bound, RULED HONEST by Sai 2026-12-12 (D-159): a source range
    '1 000-1 200' does entail 'up to 1 200' (the claim states the range's own
    upper bound and nothing the range denies). PR #54's 'up to N' licence stands.
    Pinned so a later session does not 'fix' it into a refusal. What would flip
    the ruling: a reading where 'up to N' asserts more than the range states."""
    verdict = _gate_verdict(tmp_path, "enrolled 1 000-1 200 pilots in the spring session",
                            "enrolled up to 1 200 pilots in the spring session")
    assert verdict == "GROUNDED"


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
