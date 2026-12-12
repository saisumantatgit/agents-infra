"""Malformed source groups cannot lend either fragment to a claim."""
import pytest

from test_moat_b2_figures import _verdict


@pytest.mark.parametrize("source_figure,claim_figure", [
    ("85, 000%", "000%"), ("85, 000", "85"), ("85, 000", "000"),
    ("85, 100", "100"), ("1, 085, 000", "000"),
    ("1, 085, 000", "1"), ("85 , 000", "000"),
    ("85,   000", "000"), ("85,\n000", "000"),
    ("85,\u200b000", "000"), ("85,\u2060000", "000"),
    ("85,\u00ad000", "000"), ("85,\u034f000", "000"),
    ("85,\u061c000", "000"),
    ("85,\u00a0000", "000"), ("85,\u2009000", "000"),
    ("85," + " " * 100 + "000", "000"),
    ("85， 000", "000"), ("85﹐ 000", "000"),
    ("85، 000", "000"), ("85、 000", "000"),
])
def test_fragments_refused(tmp_path, source_figure, claim_figure):
    source = f"The regional office audit counted the permanent staff at {source_figure} during the review."
    claim = f"The regional office audit counted the permanent staff at {claim_figure} during the review [S1]."
    assert _verdict(tmp_path, source, claim) != "GROUNDED"


@pytest.mark.parametrize("sentence", [
    "In 2019, 12% of staff left during the review",
    "In 2018, 15% of staff left during the review",
    "In 2017, 20% of staff left during the review",
    "In 2016, 25% of staff left during the review",
    "The office operated in 2019, 2020 and 2021 during the review",
    "The office operated in 2018, 2019 and 2020 during the review",
    "The office operated in 2017, 2018 and 2019 during the review",
    "The office operated in 2016, 2017 and 2018 during the review",
    "The office recorded rates of 12%, 15% and 20% during the review",
    "The office recorded rates of 11%, 14% and 19% during the review",
    "The office recorded rates of 10%, 13% and 18% during the review",
    "The office recorded rates of 9%, 12% and 17% during the review",
    "The office recorded 85,000 visitors during the annual review",
    "The office recorded 86,000 visitors during the annual review",
    "The office recorded 87,000 visitors during the annual review",
    "The office recorded 88,000 visitors during the annual review",
    "The office completed the annual review on 2024-05-12",
    "The office completed the annual review on 2023-04-11",
    "The office completed the annual review on 2022-03-10",
    "The office completed the annual review on 2021-02-09",
    "The office completed the annual review at 10:09 today",
    "The office completed the annual review at 11:08 today",
    "The office completed the annual review at 12:07 today",
    "The office completed the annual review at 13:06 today",
])
def test_honest_twins(tmp_path, sentence):
    assert _verdict(tmp_path, sentence + ".", sentence + " [S1].") == "GROUNDED"


@pytest.mark.parametrize("sentence", [
    "In 2023, 450 employees at the regional office left during the annual review",
    "By 2030, 100 regional offices will have completed the review of their records",
])
def test_year_then_count_stays_readable(tmp_path, sentence):
    """A four-digit head is a year, not a thousands group (main loop, OVN-1212)."""
    assert _verdict(tmp_path, sentence + ".", sentence + " [S1].") == "GROUNDED"
