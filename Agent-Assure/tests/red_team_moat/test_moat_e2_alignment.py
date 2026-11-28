"""E2-lite heading alignment (OVN-1128-M4): a heading whose folded tokens do
not line up with its original-case words is refused, never a crash, and no
heading the old index reading refused is accepted.

On the base tree `_e2_heading_asserts` indexed `original_words[i]` (the
untrimmed reading) by the position of the trimmed token, so "Boldİfines"
raised IndexError and killed the whole report, and "__ bank Fines" read the
capital of "bank" instead of "Fines" and certified PASS."""
import pytest

from tests.red_team_moat._h_helpers import gate

BODY = "The board met in April and published its minutes online"


def _heading(report: dict) -> dict:
    return report["per_claim"][0]


def test_heading_that_crashed_yields_report_with_heading_refused(tmp_path):
    # "İ" casefolds to two characters ("i" + U+0307), so the folded heading
    # has two tokens and the original-case reading one: base raised IndexError.
    report = gate(tmp_path, BODY, draft=f"## Boldİfines\n\n{BODY} [S1].\n")
    assert _heading(report)["kind"] == "FACTUAL", report
    assert _heading(report)["verdict"] == "UNCITED", report
    assert report["gate"] != "PASS", report


def test_capital_of_wrong_word_is_read_from_the_right_word(tmp_path):
    # Base read "bank" (lower case) for the token "fines" because the leading
    # "__" shifted the index, and passed. The capital on "Fines" is the one
    # that decides, exactly as it does without the "__".
    shifted = gate(tmp_path, BODY, draft=f"## __ bank Fines\n\n{BODY} [S1].\n")
    plain = gate(tmp_path, BODY, draft=f"## bank Fines\n\n{BODY} [S1].\n")
    assert _heading(plain)["kind"] == "FACTUAL", plain
    assert _heading(shifted)["kind"] == "FACTUAL", shifted
    assert _heading(shifted)["verdict"] == "UNCITED", shifted
    assert shifted["gate"] != "PASS", shifted


def test_shifted_heading_base_refused_stays_refused(tmp_path):
    # Base read the capital of "Bank" for "fines" and refused. The aligned
    # reading alone would accept it; the old reading is OR'd in, so it stays
    # refused: nothing moves toward PASS.
    report = gate(tmp_path, BODY, draft=f"## __ Bank fines\n\n{BODY} [S1].\n")
    assert _heading(report)["kind"] == "FACTUAL", report
    assert report["gate"] != "PASS", report


@pytest.mark.parametrize("label", ["Bank fines", "__Bank__ fines", "Charges"])
def test_aligned_heading_that_passed_is_unchanged(tmp_path, label):
    report = gate(tmp_path, BODY, draft=f"## {label}\n\n{BODY} [S1].\n")
    assert _heading(report)["kind"] == "NON_CLAIM", report
    assert report["gate"] == "PASS", report


def test_unalignable_heading_is_refused_not_raised():
    from scripts import ground_check as gc

    # The case-preserving reading tokenizes to ["boldifines"] while the folded
    # tokens given are ["boldi", "fines"]: the capitals cannot be assigned.
    assert gc._e2_aligned_capitals("Boldifines", ["boldi", "fines"]) is None
    # Aligned: one capital per folded token, read from its own word.
    assert gc._e2_aligned_capitals("__ bank Fines", ["bank", "fines"]) == [False, True]
    assert gc._e2_aligned_capitals("Boldİfines", ["boldi", "fines"]) == [True, False]
