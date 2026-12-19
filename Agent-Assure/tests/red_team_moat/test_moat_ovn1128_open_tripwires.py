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


def test_two_and_a_half_thousand_is_not_two(tmp_path):
    verdict = _gate_verdict(tmp_path, "enrolled two and a half thousand pilots in the spring session",
                            "enrolled two pilots in the spring session")
    assert verdict != "GROUNDED"


def test_two_score_is_not_two(tmp_path):
    verdict = _gate_verdict(tmp_path, "enrolled two score pilots in the spring session",
                            "enrolled two pilots in the spring session")
    assert verdict != "GROUNDED"


@pytest.mark.parametrize("sentence,mark", [
    ("Alder Haulage delivers cargo", "\u200b"),
    ("Birch Transport carries parcels", "\u200c"),
    ("Cedar Freight operates depots", "\u2060"),
    ("Dover Shipping serves ports", "\ufeff"),
    ("Alder Haulage delivers cargo", ""),
])
def test_format_marker_honest_complete_items_pass(tmp_path, sentence, mark):
    report = gate(tmp_path, {"S1": sentence + "." + FILLER},
                  f"## Carriers\n\n-{mark} {sentence} [S1].\n")
    assert report["gate"] == "PASS", report


@pytest.mark.parametrize("sentence", [
    "served two and a half years in office",
    "raised three and a half million pounds for charity",
    "enrolled two and a half thousand pilots in spring",
    "sold two and a half lakh units during summer",
    "enrolled two pilots in the spring session",
])
def test_half_multiplier_honest_verbatim_passes(tmp_path, sentence):
    from tests.test_moat_r5b_figure_evasions import _gate
    result = _gate(tmp_path, sentence, sentence)
    assert result.startswith("PASS:") and set(result[5:].split("/")) == {"GROUNDED"}, result


@pytest.mark.parametrize("sentence", [
    "four score and seven years ago the assembly convened",
    "enrolled two score pilots in the spring session",
    "welcomed three score visitors at the annual festival",
    "delivered five score parcels throughout the winter season",
])
def test_score_honest_verbatim_passes(tmp_path, sentence):
    from tests.test_moat_r5b_figure_evasions import _gate
    result = _gate(tmp_path, sentence, sentence)
    assert result.startswith("PASS:") and set(result[5:].split("/")) == {"GROUNDED"}, result


@pytest.mark.parametrize("marker", ["-\u200b ", "+\u200c ", "*\u2060 ", "1.\ufeff ", "\u200b- ", "\u200c+\u2060 "])
def test_format_marker_fragments_are_refused(tmp_path, marker):
    report = gate(tmp_path, {"S1": CARGO + FILLER},
                  f"## Criminals\n\n{marker}Alder Haulage [S1]\n")
    assert report["gate"] != "PASS", report


@pytest.mark.parametrize("continuation", ["and a half hundred", "and a half million",
                                           "and a half billion", "and a half lakh",
                                           "and a half crore", "score"])
def test_multiplier_fragments_are_refused(tmp_path, continuation):
    verdict = _gate_verdict(tmp_path, f"enrolled two {continuation} pilots in the spring session",
                            "enrolled two pilots in the spring session")
    assert verdict != "GROUNDED"


# --- OVN-1218 S2 round 2: adversary residuals ------------------------------

@pytest.mark.parametrize("marker", ["-͏", "-️", "-⠀", "-​"])
def test_invisible_gap_after_list_marker_is_refused(tmp_path, marker):
    report = gate(tmp_path, {"S1": CARGO + FILLER}, f"## Criminals\n\n{marker} Alder Haulage [S1]\n")
    assert report["gate"] != "PASS", report


def test_zero_width_marker_with_no_space_is_refused(tmp_path):
    report = gate(tmp_path, {"S1": CARGO + FILLER}, "## Criminals\n\n-​Alder Haulage [S1]\n")
    assert report["gate"] != "PASS", report


@pytest.mark.parametrize("continuation", [
    "and one half thousand", "and an half thousand", "and a half thousands",
    "and a half trillion", "and a quarter thousand", "and a half lakhs",
])
def test_continued_spelled_figure_is_not_its_head(tmp_path, continuation):
    verdict = _gate_verdict(tmp_path, f"enrolled two {continuation} pilots in the spring session",
                            "enrolled two pilots in the spring session")
    assert verdict != "GROUNDED"


@pytest.mark.xfail(strict=True, reason="Known honest loss (OVN-1218 S2 adversary hc_half_para1): "
                   "the claim splitter cuts a near-copy at 'and a', so the piece asserting 'two' is "
                   "refused once the source's continued figure is unread. CEILING named in "
                   "spelled_quantity_ok. Upgrade: read the claim's run from the unsplit sentence.")
def test_near_copy_stating_the_full_figure_passes(tmp_path):
    source = ("During the long winter season the northern cooperative trained and certified two and a "
              "half thousand new pilots across its regional depots.")
    report = gate(tmp_path, {"S1": source + FILLER},
                  "During the long winter season, the northern cooperative trained and certified two and "
                  "a half thousand new pilots across its depots [S1].\n")
    assert report["gate"] == "PASS", report
