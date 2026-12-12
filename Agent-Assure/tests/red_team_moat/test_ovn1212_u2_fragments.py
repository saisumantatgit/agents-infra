"""OVN-1212 U2b: the tail of a comma-split figure is not a percentage.

Adversary R2_06, R3_102, R3_119, R3_170, R3_192, R3_259, R3_272 (2026-12-12):
the source reader splits "85, 000 percent" (and spacing variants) into separate
figures, so the claim "000 percent" / "100 percent" / "0 percent" grounded once
claims could say "percent". Each attack below certified on the branch at
69238ae (8/8 measured); on main a767a74 seven were refused and the "%" form
("85, 000%" -> "000%") already certified, so this guard also closes that
older hole.
"""
import pytest

from tests.red_team_moat.test_moat_c2_percent import _verdict

_PRE = "The regional office audit counted the permanent staff turnover at "
_POST = " during the review"


_CLOSED_BY_SR = [
    ("85, 000 percent", "000 percent"),
    ("1, 085, 000 percent", "000 percent"),
    ("85,         000 percent", "000 percent"),
    ("85 , 000 percent", "000 percent"),
    ("85 ,000 percent", "000 percent"),
    ("85, 000%", "000%"),
]
_OPEN = [
    ("85, 100 percent", "100 percent"),
    ("85, 0 percent", "0 percent"),
    ("85," + " " * 30 + "100 percent", "100 percent"),
    ("85,\u200b100 percent", "100 percent"),
    ("1,085, 100 percent", "100 percent"),
    ("1, 085, 100 percent", "100 percent"),
    ("85\u060c 100 percent", "100 percent"),
]


@pytest.mark.parametrize("source_figure,claim_figure", _CLOSED_BY_SR)
def test_zero_led_split_tail_is_not_a_percentage(tmp_path, source_figure, claim_figure):
    assert _verdict(tmp_path, _PRE + source_figure + _POST + ".", _PRE + claim_figure + _POST) != "GROUNDED"


@pytest.mark.xfail(strict=True, reason="Split-tail percent with a NON-zero tail: OPEN for 'percent' "
                   "and '%' alike (one tracked item, OVN-1212 D-170). It certifies here and certifies "
                   "on main when written '100%'. Patching separators did not converge over 5 "
                   "adversary rounds. Upgrade: fix it in the source reader.")
@pytest.mark.parametrize("source_figure,claim_figure", _OPEN)
def test_nonzero_split_tail_percent_tripwire(tmp_path, source_figure, claim_figure):
    assert _verdict(tmp_path, _PRE + source_figure + _POST + ".", _PRE + claim_figure + _POST) != "GROUNDED"


@pytest.mark.xfail(strict=True, reason="Pre-existing on main a767a74 (R2_02 and the bare forms "
                   "of round 3): the split tail or head still grounds a BARE claim figure. "
                   "CEILING: the percent guard covers percentages only (zero-led tails: SR, PR #67). Upgrade: a "
                   "thousands-group reader that rejoins or refuses the whole run.")
@pytest.mark.parametrize("source_figure,claim_figure", [
    ("85, 100", "100"),
])
def test_split_bare_tripwire(tmp_path, source_figure, claim_figure):
    assert _verdict(tmp_path, _PRE + source_figure + _POST + ".", _PRE + claim_figure + _POST) != "GROUNDED"


@pytest.mark.parametrize("sentence", [
    _PRE + "0.5 percent" + _POST,
    _PRE + "0 percent" + _POST,
    "The regional office audit recorded the event on 2024-05-12 during the review",
    "The regional office audit recorded the health check at 10:09 during the review",
    "The regional office audit recorded rates of 12%, 15% and 20% during the review",
    "In 2019, 12% of the permanent staff at the regional office left during the review",
    "In 2019, 12 percent of the permanent staff at the regional office left during the review",
    "By 2030, 85 percent of the regional offices will have completed the review",
])
def test_honest_twins_still_ground(tmp_path, sentence):
    assert _verdict(tmp_path, sentence + ".", sentence) == "GROUNDED"
