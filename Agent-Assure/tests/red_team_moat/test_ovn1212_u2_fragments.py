"""OVN-1212 U2 round 3: the tail of a thousands figure typed with a space
("85, 000") is not a number of its own, so it cannot certify a claim.

Adversary R2_06/R2_02 (2026-12-12): the source reader split "85, 000 percent"
into 85 and "000 percent", and the claim "000 percent" (or bare "000") grounded.
"""
import pytest

from tests.red_team_moat.test_moat_c2_percent import _verdict
from scripts.ground_check import _extract_numeric_mentions


SOURCE = "The regional office audit counted the permanent staff turnover at 85, 000{suffix} during the review."


@pytest.mark.parametrize("number", ["000 percent", "000"])
def test_fragment_claim_refused(tmp_path, number):
    claim = f"The regional office audit counted the permanent staff turnover at {number} during the review"
    assert _verdict(tmp_path, SOURCE.format(suffix=" percent" if "percent" in number else ""), claim) != "GROUNDED"


def test_source_does_not_read_the_fragment():
    values = [m[0] for m in _extract_numeric_mentions("turnover at 85, 000 percent")]
    assert 0.0 not in values


@pytest.mark.xfail(strict=True, reason="CEILING: the source reader still reads 85 separately from "
                   "the malformed '85, 000'; resolving that needs a thousands-group reader that "
                   "rejoins or refuses the whole figure. Pre-existing on main a767a74.")
def test_bare_85_tripwire(tmp_path):
    claim = "The regional office audit counted the permanent staff turnover at 85 during the review"
    assert _verdict(tmp_path, SOURCE.format(suffix=""), claim) != "GROUNDED"


@pytest.mark.parametrize("sentence", [
    "The regional office audit counted the permanent staff turnover at 0.5 percent during the review",
    "The regional office audit counted the permanent staff turnover at 0 percent during the review",
    "The regional office audit recorded the event on 2024-05-12 during the review",
    "The regional office audit recorded the event at 09:30 during the review",
    "The regional office audit recorded the health check at 10:09 during the review",
    "The regional office audit recorded identifier X050 during the review",
    "The regional office audit counted sites in 12, 100 and 250 person towns during the review",
])
def test_honest_twins_still_ground(tmp_path, sentence):
    assert _verdict(tmp_path, sentence + ".", sentence) == "GROUNDED"
