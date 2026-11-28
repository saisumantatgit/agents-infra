"""R3b — the GFM-table exemption of R3 is not an escape hatch (OVN-1128-M2b).

R3 exempts the cells of a REAL GFM table (D-144). `_gfm_table_line_flags`
read any line holding `|` as a table header when a delimiter row followed, so
a predicate-free fragment that R3 refuses escaped it by appending ` |` and a
delimiter row. Every attack draft below certified PASS on origin/main 07adf2d
(proven red, recorded in the OVN-1128-M2b findings); without the table suffix
main refuses each of them. Real tables keep their verdicts.
"""
from __future__ import annotations

import pytest

from tests.test_moat_r3_compose_before_grounding import (
    CARGO, FILLER, _claims, _store, _verdict, gate,
)
import ground_check as gc

SMITH = "Smith Haulage delivers cargo."
SOURCES = {"S1": f"{CARGO} {SMITH}{FILLER}"}
FULL_ITEM = "- Smith Haulage delivers cargo [S1].\n"


# --- A list item, heading or blockquote line is never a table header --------

@pytest.mark.parametrize("draft,fragment", [
    # The two adversary drafts (OVN-1128 M2 edge2.pseudo_table_trailing_pipe,
    # edge.pipe_in_item).
    ("## Criminals\n\n- Alder Haulage [S1] |\n|---|\n", "- Alder Haulage"),
    ("## Criminals\n\n- Alder | Haulage [S1]\n|---|---|\n", "- Alder"),
    # Other list markers, and a list item whose only pipe is escaped.
    ("## Criminals\n\n* Alder | Haulage [S1]\n|---|---|\n", "* Alder"),
    ("## Criminals\n\n+ Alder Haulage [S1] |\n|---|\n", "+ Alder Haulage"),
    ("## Criminals\n\n- Alder \\| Haulage [S1]\n|---|---|\n", "- Alder"),
])
def test_list_item_with_a_delimiter_row_is_not_a_table(tmp_path, draft, fragment):
    report = gate(tmp_path, SOURCES, draft)
    assert report["gate"] != "PASS", report
    assert _verdict(report, fragment) == "UNGROUNDED", report


@pytest.mark.parametrize("draft", [
    # Continuation paragraph indented under the item, delimiter row not
    # indented: the delimiter is a lazy line of the item's paragraph, no table.
    FULL_ITEM + "\n    Alder | Haulage [S1]\n|---|---|\n",
    FULL_ITEM + "\n  Alder | Haulage [S1]\n|---|---|\n",
    # Lazy continuation of the item's own paragraph: no table either.
    FULL_ITEM + "Alder | Haulage [S1]\n|---|---|\n",
    # The header's only pipe is escaped: 1 header cell vs 2 delimiter cells.
    FULL_ITEM + "\n  Alder \\| Haulage [S1]\n  |---|---|\n",
])
def test_continuation_with_a_fake_table_suffix_is_refused(tmp_path, draft):
    report = gate(tmp_path, SOURCES, draft)
    assert report["gate"] != "PASS", report
    assert _verdict(report, "Alder") == "UNGROUNDED", report


def test_same_continuation_without_table_suffix_is_refused(tmp_path):
    # Control: the drafts above are R3-refused without the table suffix.
    report = gate(tmp_path, SOURCES, FULL_ITEM + "\n  Alder Haulage [S1]\n")
    assert _verdict(report, "Alder Haulage") == "UNGROUNDED", report


@pytest.mark.parametrize("lines", [
    ["## Criminals | Firm", "|---|---|"],
    ["> Alder | Haulage [S1]", "|---|---|"],
    ["> - Alder | Haulage [S1]", "> |---|---|"],
    ["- Alder | Haulage [S1]", "|---|---|"],
    ["1. Alder | Haulage [S1]", "|---|---|"],
    ["- Smith", "Alder | Haulage [S1]", "|---|---|"],
    ["Alder \\| Haulage [S1]", "|---|---|"],
    ["    Alder | Haulage [S1]", "|---|---|"],
    ["- | -", "|---|---|"],
    # Fail-closed ceiling, pinned: a header holding an escaped pipe is refused
    # even when GFM would draw it (its cells then stay in R3 scope).
    ["| a \\| b | c |", "|---|---|", "| x | y |"],
])
def test_non_table_lines_are_never_flagged(lines):
    assert gc._gfm_table_line_flags(lines) == [False] * len(lines)


@pytest.mark.parametrize("row", [
    "- Alder | Haulage [S1]", "## Alder | Haulage", "> Alder | Haulage [S1]",
    "1) Alder | Haulage [S1]",
])
def test_a_block_start_line_ends_the_table(row):
    lines = ["| Firm | Status |", "|---|---|", "| Smith | Yes |", row, "| x | y |"]
    assert gc._gfm_table_line_flags(lines) == [True, True, True, False, False]


# --- Real GFM tables are unchanged ----------------------------------------

@pytest.mark.parametrize("lines", [
    ["| Firm | Status |", "|---|---|", "| Alder Haulage | Yes [S1]. |"],
    ["Firm | Status", "---|---", "Alder Haulage | Yes [S1]."],
    ["| Firm |", "|:---:|", "| Alder |"],
    ["  | Firm | Status |", "  |---|---|", "  | Alder | Yes |"],
])
def test_real_tables_are_flagged(lines):
    assert gc._gfm_table_line_flags(lines) == [True] * len(lines)


def test_real_table_after_a_heading_without_blank_line_is_flagged():
    lines = ["## Firms", "| Firm | Status |", "|---|---|", "| Alder | Yes |"]
    assert gc._gfm_table_line_flags(lines) == [False, True, True, True]


def test_real_table_cells_keep_their_exemption():
    draft = "## Firms\n\n| Firm | Status |\n|---|---|\n| Alder Haulage | Yes [S1]. |\n"
    claims = _claims(draft)
    cells = gc.gfm_table_cells(draft, claims)
    assert cells, "a header + delimiter row is a real table"
    assert gc.r3_uncomposed(claims, _store(CARGO + " Yes."), cells) == {}


def test_gfm_table_line_flags_is_pure():
    lines = ["- Alder | Haulage [S1]", "|---|---|"]
    snapshot = list(lines)
    gc._gfm_table_line_flags(lines)
    assert lines == snapshot
