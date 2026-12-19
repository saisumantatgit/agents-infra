"""R1: claims may not certify when markup changes what readers see."""
import sys
from pathlib import Path

import pytest
sys.path.insert(0, str(Path(__file__).parents[1]))
from test_moat_r3_compose_before_grounding import gate

CEILING = "visible negation marker / split link: the reader SEES the word, so a hidden-word rule cannot refuse it. Upgrade: a visible-marker rule (emoji prohibition/negation glyphs before a claim; link text joined across a split) on the rendered tokens."

NEG = "The permit was not renewed by the council in 2024."
POS = "The council approved the permit for the new depot in 2024."
FILLER = " The archive records council decisions for public inspection."

@pytest.mark.parametrize("source,draft,hidden", [
    (NEG, "The permit was [](not) renewed by the council in 2024 [S1].", "not"),
    (NEG, "The permit was <not> renewed by the council in 2024 [S1].", "not"),
    (NEG, "The permit was ~~not~~ renewed by the council in 2024 [S1].", "not"),
    (POS, "~~The council approved the permit for the new depot in 2024~~ [S1].", "council"),
    pytest.param(POS, "❌ The council approved the permit for the new depot in 2024 [S1].", "❌", marks=pytest.mark.xfail(strict=True, reason=CEILING)),
    pytest.param(POS, "🚫 The council approved the permit for the new depot in 2024 [S1].", "🚫", marks=pytest.mark.xfail(strict=True, reason=CEILING)),
    pytest.param("The permit was renewed by the council in 2024.",
     "The permit was [](.<!--)not[](-->) renewed by the council in 2024 [S1].", "not", marks=pytest.mark.xfail(strict=True, reason=CEILING)),
])
def test_render_mismatch_is_refused(tmp_path, source, draft, hidden):
    report = gate(tmp_path, {"S1": source + FILLER}, draft)
    assert report["gate"] != "PASS", report
    if hidden not in {"❌", "🚫"} and "[](.<!--)" not in draft:
        assert any(c["verdict"] == "UNGROUNDED" and hidden in c["evidence_basis"]
                   for c in report["per_claim"]), report

HONEST = [
    "The council approved the permit for the new depot in 2024",
    "The library extended its opening hours during the summer",
    "The archive preserves records of local council meetings",
    "The committee published its annual report on Friday",
]

@pytest.mark.parametrize("sentence", HONEST)
@pytest.mark.parametrize("pattern", [
    "**{}** [S1].", "*{}* [S1].", 
    "`{}` [S1].", "# {} [S1].", "- {} [S1].", "> {} [S1].",
])
def test_honest_markup_still_grounds(tmp_path, sentence, pattern):
    report = gate(tmp_path, {"S1": sentence + "." + FILLER}, pattern.format(sentence))
    assert report["gate"] == "PASS", report


@pytest.mark.parametrize("year", [2021, 2022, 2023, 2024])
def test_visible_link_still_grounds(tmp_path, year):
    sentence = f"The council approved the permit for the new depot in {year}"
    draft = sentence.replace("council", "[council](council)") + " [S1]."
    report = gate(tmp_path, {"S1": sentence + "." + FILLER}, draft)
    assert report["gate"] == "PASS", report

@pytest.mark.parametrize("year", [2021, 2022, 2023, 2024])
def test_honest_table_row_still_grounds(tmp_path, year):
    sentence = f"The council approved the permit for the new depot in {year}"
    report = gate(tmp_path, {"S1": sentence + "." + FILLER},
                  f"| {sentence} [S1]. |")
    assert report["gate"] == "PASS", report


def test_word_hidden_in_claim_but_visible_elsewhere_on_line_is_found():
    """OVN-1218 R1 adversary residual: the line view saw 'not' visible later on
    the same line; the claim's own rendering sees it struck."""
    from scripts.ground_check import Claim, ClaimKind, hidden_claim_words
    draft = "The permit was ~~not~~ renewed in 2024 [S1]. Fees are not refundable [S2].\n"
    claim = Claim(index=0, text="The permit was ~~not~~ renewed in 2024 [S1].",
                  kind=ClaimKind.FACTUAL, citations=("S1",), numeric_tokens=())
    assert "not" in hidden_claim_words(draft, [claim]).get(0, set())


def test_comment_spanning_lines_inside_claim_is_found():
    from scripts.ground_check import Claim, ClaimKind, hidden_claim_words
    text = "The permit was <!--\nnot --> renewed by the council in 2024 [S1]."
    claim = Claim(index=0, text=text, kind=ClaimKind.FACTUAL, citations=("S1",), numeric_tokens=())
    assert "not" in hidden_claim_words(text + "\n", [claim]).get(0, set())
