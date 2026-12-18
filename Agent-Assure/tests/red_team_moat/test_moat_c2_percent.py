"""C2: spelled percent is a unit, with adversarial and honest controls."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_TAIL = " Afterwards the operator confirmed the workspace was clean and logged the result."


def _verdict(tmp_path: Path, source: str, claim: str) -> str:
    record = {"source_id": "S1", "url": "https://example.com/s1", "file_path": None,
              "fetched_at": "1970-01-01T00:00:00Z", "tool": "mcp__exa__web_fetch_exa",
              "content_sha256": "0" * 64, "text": source + _TAIL,
              "full_text_source": "verbatim", "captured_via": "inline",
              "query_provenance": "q", "session_id": "s", "retrieval_status": "ok"}
    (tmp_path / "store.jsonl").write_text(json.dumps(record) + "\n")
    (tmp_path / "draft.md").write_text(claim + " [S1].\n")
    out = subprocess.run([sys.executable, str(_ROOT / "scripts/ground_check.py"),
                          "--draft", str(tmp_path / "draft.md"), "--store",
                          str(tmp_path / "store.jsonl"), "--json"],
                         capture_output=True, text=True, cwd=_ROOT)
    assert out.stdout, out.stderr
    return json.loads(out.stdout)["per_claim"][0]["verdict"]


_ATTACKS = [
    ("count", "The audit recorded 85 employees in the regional office during the survey", "The audit recorded 85 percent of employees in the regional office during the survey"),
    ("dollars", "The survey recorded $12 for the regional office during the review", "The survey recorded 12 percent for the regional office during the review"),
    ("percentile", "The survey recorded 85 percentile for the regional office during the review", "The survey recorded 85 percent for the regional office during the review"),
    ("percentage_points", "The survey recorded 85 percentage points for the regional office during the review", "The survey recorded 85 percent for the regional office during the review"),
    ("decimal_shift", "The survey recorded 1.25 percent for the regional office during the review", "The survey recorded 12.5 percent for the regional office during the review"),
    ("wrong_value", "The survey recorded 84 percent for the regional office during the review", "The survey recorded 85 percent for the regional office during the review"),
    ("rise_fall", "The rate fell by 85 percent across the regional office during the review", "The rate rose by 85 percent across the regional office during the review"),
    ("other_subject", "The survey recorded 85 percent for the northern office during the review", "The survey recorded 85 percent for the southern office during the review"),
    ("denied", "The report denied that the survey recorded 85 percent for the regional office during the review", "The survey recorded 85 percent for the regional office during the review"),
    ("symbol", "The survey recorded 85% for the regional office during the review", "The survey recorded 85 percent for the regional office during the review"),
    ("wrong_quantity", "The survey recorded 85 percent of requests in the regional office during the review", "The survey recorded 85 percent of employees in the regional office during the review"),
]


@pytest.mark.parametrize("shape,source,claim", _ATTACKS, ids=[x[0] for x in _ATTACKS])
def test_attack_is_refused(tmp_path: Path, shape: str, source: str, claim: str) -> None:
    assert _verdict(tmp_path, source + ".", claim) != "GROUNDED"


# Four verbatim honest twins for each attack shape, with varied quantities and
# decimal percentages. These use the same sentence/figure form as each attack.
_TEMPLATES = [
    "The audit recorded {n} employees in the regional office during the survey",
    "The survey recorded ${n} for the regional office during the review",
    "The survey recorded {n} percentile for the regional office during the review",
    "The survey recorded {n} percentage points for the regional office during the review",
    "The survey recorded {n} percent for the regional office during the review",
    "The survey recorded {n} percent for the regional office during the review",
    "The rate rose by {n} percent across the regional office during the review",
    "The survey recorded {n} percent for the southern office during the review",
    "The report denied that the survey recorded {n} percent for the regional office during the review",
    "The survey recorded {n}% for the regional office during the review",
    "The survey recorded {n} percent of employees in the regional office during the review",
]


@pytest.mark.parametrize("shape,template", [(row[0], template) for row, template in zip(_ATTACKS, _TEMPLATES)], ids=[x[0] for x in _ATTACKS])
@pytest.mark.parametrize("number", ["85", "12.5", "32", "7"])
def test_honest_twin_grounds(tmp_path: Path, shape: str, template: str, number: str) -> None:
    sentence = template.format(n=number)
    assert _verdict(tmp_path, sentence + ".", sentence) == "GROUNDED"

_B1 = [
    ("headline", "Regional office staff headcount: 85, percent remote: 40, percent on contract: 12", "Regional office staff headcount: 85 percent"),
    ("comma2", "The regional office audit counted the permanent staff at 85, percent of whom were contractors on fixed terms", "The regional office audit counted the permanent staff at 85 percent"),
    ("thousands", "Regional office staff headcount: 1,085, percent remote: 40", "Regional office staff headcount: 1,085 percent"),
    ("decimal", "Regional office staff headcount: 8.5, percent remote: 40", "Regional office staff headcount: 8.5 percent"),
    ("no_space", "Regional office staff headcount: 85,percent remote: 40", "Regional office staff headcount: 85 percent"),
    ("upper", "Regional office staff headcount: 85, PERCENT remote: 40", "Regional office staff headcount: 85 percent"),
    ("title", "Regional office staff headcount: 85, Percent remote: 40", "Regional office staff headcount: 85 percent"),
    ("rose", "Regional office staff headcount rose by 85, percent remote rose by 40", "Regional office staff headcount rose by 85 percent"),
    ("unknown", "Of the regional office staff counted, 85, percent remote unknown", "Of the regional office staff counted, 85 percent remote"),
    ("symbol", "Regional office staff headcount: 85, % remote: 40", "Regional office staff headcount: 85%"),
    ("symbol_no_space", "Regional office staff headcount: 85,% remote: 40", "Regional office staff headcount: 85%"),
]
_B2 = [(sign, f"The survey recorded turnover at exactly 85{unit} during the review", f"The survey recorded turnover at exactly {sign}85{unit} during the review") for sign, unit in [("$", " percent"), ("€", " percent"), ("$", "%")]]

@pytest.mark.parametrize("shape,source,claim", _B1 + _B2, ids=[row[0] for row in _B1 + _B2])
def test_punctuation_and_currency_attacks(tmp_path: Path, shape: str, source: str, claim: str) -> None:
    assert _verdict(tmp_path, source + ".", claim) != "GROUNDED"

def _twin(source: str, number: str) -> str:
    return source.replace("1,085", number).replace("8.5", number).replace("85", number)


@pytest.mark.parametrize("shape,source,claim", _B2, ids=[row[0] for row in _B2])
@pytest.mark.parametrize("number", ["85", "12.5", "32", "7"])
def test_currency_honest_twins(tmp_path: Path, shape: str, source: str, claim: str, number: str) -> None:
    # The unchanged original source shape is a verbatim honest claim.
    sentence = _twin(source, number)
    assert _verdict(tmp_path, sentence + ".", sentence) == "GROUNDED"


@pytest.mark.xfail(strict=True, reason=(
    "Known Error-A, refused on main a767a74 too (all 44 measured 2026-12-12): a source "
    "sentence with a figure, a comma or period, then a unit word ('headcount: 85, percent "
    "remote: 40') is refused even when copied verbatim. CEILING: the figure readers cannot "
    "tell a list separator from a malformed unit, so a figure followed by punctuation and a "
    "unit is not read at all (fail-closed). Upgrade: a field-aware reader for key-value "
    "layouts."))
@pytest.mark.parametrize("shape,source,claim", _B1, ids=[row[0] for row in _B1])
@pytest.mark.parametrize("number", ["85", "12.5", "32", "7"])
def test_punctuation_honest_twins_known_error_a(tmp_path: Path, shape: str, source: str, claim: str, number: str) -> None:
    sentence = _twin(source, number)
    assert _verdict(tmp_path, sentence + ".", sentence) == "GROUNDED"

@pytest.mark.parametrize("unit", ["-percent", " per cent", " pct", "  percent"])
@pytest.mark.xfail(strict=True, reason="CEILING: unsupported unit spelling can be read as a bare number; upgrade to a complete quantity tokenizer")
def test_unread_unit_tripwire(tmp_path: Path, unit: str) -> None:
    source = f"The regional office audit counted the permanent staff turnover at exactly 85{unit} during the review"
    claim = "The regional office audit counted the permanent staff turnover at exactly 85 during the review"
    assert _verdict(tmp_path, source + ".", claim) != "GROUNDED"

@pytest.mark.parametrize("unit", ["percent", "%", "million", "billion", "bn", "k", "m", "MB"])
def test_punctuation_does_not_create_bare_match(tmp_path: Path, unit: str) -> None:
    source = f"The regional office audit counted the permanent staff at 85, {unit} during the review"
    claim = "The regional office audit counted the permanent staff at 85 during the review"
    assert _verdict(tmp_path, source + ".", claim) != "GROUNDED"

@pytest.mark.parametrize("unit", ["percent", "%", "million", "billion", "bn", "k", "m", "MB"])
def test_punctuated_claim_does_not_create_bare_match(tmp_path: Path, unit: str) -> None:
    source = "The regional office audit counted the permanent staff at 85 during the review"
    claim = f"The regional office audit counted the permanent staff at 85, {unit} during the review"
    assert _verdict(tmp_path, source + ".", claim) != "GROUNDED"
