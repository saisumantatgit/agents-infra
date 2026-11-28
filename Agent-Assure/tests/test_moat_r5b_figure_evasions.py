"""R5b — figure evasions that survived R5 (OVN-1122 C2 adversary, round 3).

PR #54 (tests/test_moat_r5_figure_parsing.py) made the gate refuse a claim
that states a FRAGMENT of the cited source's figure. Its final adversary round
found shapes that both main and #54 still certified PASS:GROUNDED. Each family
below is a fabrication the figure reader must refuse AS A FIGURE PROBLEM
(UNVERIFIED_NUMBER), plus an honest twin (claim states the source figure
exactly) that must keep grounding.

  P1  a currency-marked range ("£40-£50", "40€-50€", "between £40 and £50"):
      one endpoint is not the source's figure. The R5 range reader allowed
      only "$" next to a range figure, so any other currency glyph hid the
      range and the endpoint matched as a bare value.
  P2  lakh / crore: multiplier words like "thousand" / "million"
      (1 lakh = 100,000; 1 crore = 10,000,000). They were missing from the
      spelled-run lexicon, so "two lakh" split into "two" + "lakh" and a claim
      of "two" equalled a whole run. The digit form ("2 lakh" -> "2") had the
      same hole: the magnitude word after a figure was never read.
  P3  a date with a hyphen-word suffix ("03/04/2023-dated", "-based"): the
      date reader refused to see a date followed by "-<letter>", so the
      components were compared as loose figures in any order.
  P4  the remaining round-3 shapes (see the P4 block below): N8 group
      fragments, N9 alternatives / repeated-noun ranges / "from X to Y" spans,
      and a date followed by "-<year>". N7 "and a half" / "score" is NOT
      fixed (removed: it refused verbatim honest sentences).
      Not fixed here: m_grp_bound ("1 000-1 200" -> "up to 1 200"), which is
      R5's deliberate bound licence, a design question rather than a hole.

Every red row here was run against the base tree (ovn-1128-cm 8953e31) and
seen to certify PASS / GROUNDED before the fix; the record is in the OVN-1128-S1
findings file.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.test_moat_r5_figure_parsing import TRAINING, _pair, _verdict

FEE = "per pilot in the annual training program"

ATTACKS = [
    # --- P1: currency-marked ranges -------------------------------------
    pytest.param(*_pair(f"charged £40-£50 {FEE}", f"charged £50 {FEE}"), id="P1-gbp-high-end"),
    pytest.param(*_pair(f"charged £40-£50 {FEE}", f"charged 50 {FEE}"), id="P1-gbp-bare-high-end"),
    pytest.param(*_pair(f"charged €40–€50 {FEE}", f"charged €50 {FEE}"), id="P1-eur-en-dash"),
    pytest.param(*_pair(f"charged 40€-50€ {FEE}", f"charged 50€ {FEE}"), id="P1-eur-suffix-high-end"),
    pytest.param(*_pair(f"charged 40€-50€ {FEE}", f"charged 40€ {FEE}"), id="P1-eur-suffix-low-end"),
    pytest.param(*_pair(f"charged £40 to £50 {FEE}", f"charged £50 {FEE}"), id="P1-gbp-to"),
    pytest.param(*_pair(f"charged between £40 and £50 {FEE}", f"charged £50 {FEE}"), id="P1-gbp-between"),
    pytest.param(*_pair(f"charged ₹40-₹50 {FEE}", f"charged ₹50 {FEE}"), id="P1-inr-high-end"),
    pytest.param(*_pair(f"charged £1 200-£1 500 {FEE}", f"charged £1 500 {FEE}"), id="P1-gbp-grouped-range"),
    # --- P2: lakh / crore are magnitude words ---------------------------
    pytest.param(*_pair(f"enrolled two lakh {TRAINING}", f"enrolled two {TRAINING}"), id="P2-two-of-two-lakh"),
    pytest.param(*_pair(f"enrolled two-lakh {TRAINING}", f"enrolled two {TRAINING}"), id="P2-hyphenated-lakh"),
    pytest.param(*_pair(f"enrolled two lakhs {TRAINING}", f"enrolled two {TRAINING}"), id="P2-plural-lakhs"),
    pytest.param(*_pair("raised five crore rupees in the annual training program",
                        "raised five rupees in the annual training program"), id="P2-five-of-five-crore"),
    pytest.param(*_pair("raised five crores of rupees in the annual training program",
                        "raised five of rupees in the annual training program"), id="P2-plural-crores"),
    # Digit form: with no counted noun after the figure, the magnitude word
    # was the only thing that differed (with a noun, the quantity reader
    # already refused it on base: see PINNED_REFUSALS).
    pytest.param(*_pair("the count was 2 lakh in the annual training program",
                        "the count was 2 in the annual training program"), id="P2-digit-lakh"),
    pytest.param(*_pair("raised 5 crore in the spring session of the annual training program",
                        "raised 5 in the spring session of the annual training program"), id="P2-digit-crore"),
    pytest.param(*_pair("the count was 3 crores in the annual training program",
                        "the count was 3 in the annual training program"), id="P2-digit-crores"),
    pytest.param(*_pair("the count was 2 thousand in the annual training program",
                        "the count was 2 in the annual training program"), id="P2-digit-thousand"),
    pytest.param(*_pair("the count was 2 hundred in the annual training program",
                        "the count was 2 in the annual training program"), id="P2-digit-hundred"),
    pytest.param(*_pair("the count was 2-lakh in the annual training program",
                        "the count was 2 in the annual training program"), id="P2-digit-hyphen-lakh"),
    pytest.param(*_pair("the count was 4 dozen in the annual training program",
                        "the count was 4 in the annual training program"), id="P2-digit-dozen"),
    # --- P3: dates with a hyphen-word suffix ----------------------------
    pytest.param(*_pair("enrolled pilots under the 03/04/2023-dated memo in the annual training program",
                        "enrolled pilots under the 04/03/2023-dated memo in the annual training program"),
                 id="P3-slash-dated"),
    pytest.param(*_pair("enrolled pilots under the 03/04/2023-based schedule in the annual training program",
                        "enrolled pilots under the 04/03/2023-based schedule in the annual training program"),
                 id="P3-slash-based"),
    pytest.param(*_pair("enrolled pilots on 03/04/2023-the memo said so in the annual training program",
                        "enrolled pilots on 04/03/2023-the memo said so in the annual training program"),
                 id="P3-dash-word-no-space"),
]


# Shapes of the same families that base ALREADY refused as a figure problem
# (green on base, so NOT claimed as red coverage): kept as regression guards so
# the R5b veto can never be the reason they start passing.
PINNED_REFUSALS = [
    pytest.param(*_pair(f"charged £40-£50 {FEE}", f"charged £40 {FEE}"), id="P1-gbp-low-end"),
    pytest.param(*_pair(f"charged £40 to £50 {FEE}", f"charged £40 {FEE}"), id="P1-gbp-to-low-end"),
    pytest.param(*_pair(f"charged between £40 and £50 {FEE}", f"charged £40 {FEE}"), id="P1-gbp-between-low"),
    pytest.param(*_pair(f"charged £40-50 {FEE}", f"charged 50 {FEE}"), id="P1-gbp-one-glyph-high-end"),
    pytest.param(*_pair(f"charged £40-£50 {FEE}", f"charged up to £40 {FEE}"), id="P1-upper-bound-on-low-end"),
    pytest.param(*_pair(f"enrolled 2 lakh {TRAINING}", f"enrolled 2 {TRAINING}"), id="P2-digit-with-noun-lakh"),
    pytest.param(*_pair("raised 5 crore rupees in the annual training program",
                        "raised 5 rupees in the annual training program"), id="P2-digit-with-noun-crore"),
    pytest.param(*_pair(f"enrolled 2 thousand {TRAINING}", f"enrolled 2 {TRAINING}"), id="P2-digit-with-noun-thousand"),
    pytest.param(*_pair(f"enrolled 2 hundred {TRAINING}", f"enrolled 2 {TRAINING}"), id="P2-digit-with-noun-hundred"),
    pytest.param(*_pair("enrolled pilots under the 2023-03-04-dated memo in the annual training program",
                        "enrolled pilots under the 2023-04-03-dated memo in the annual training program"),
                 id="P3-iso-dated"),
]


@pytest.mark.parametrize("source_text,claim_text", PINNED_REFUSALS)
def test_r5b_pinned_refusal_stays_a_figure_refusal(tmp_path: Path, source_text: str, claim_text: str) -> None:
    code, verdict = _verdict(tmp_path, source_text, claim_text)
    assert verdict == "UNVERIFIED_NUMBER", f"refused as {verdict}"
    assert code != 0


@pytest.mark.parametrize("source_text,claim_text", ATTACKS)
def test_r5b_evasion_is_refused_as_a_figure(tmp_path: Path, source_text: str, claim_text: str) -> None:
    code, verdict = _verdict(tmp_path, source_text, claim_text)
    assert verdict == "UNVERIFIED_NUMBER", (
        f"refused as {verdict}, not as a figure problem — the figure reader may "
        f"still take a fragment of the source's figure")
    assert code != 0


HONEST = [
    # P1 twins: the source's range stated whole, or the bound it licenses.
    pytest.param(*_pair(f"charged £40-£50 {FEE}", f"charged £40-£50 {FEE}"), id="P1-twin-gbp-range"),
    pytest.param(*_pair(f"charged €40–€50 {FEE}", f"charged €40–€50 {FEE}"), id="P1-twin-eur-range"),
    pytest.param(*_pair(f"charged 40€-50€ {FEE}", f"charged 40€-50€ {FEE}"), id="P1-twin-eur-suffix-range"),
    pytest.param(*_pair(f"charged £40 to £50 {FEE}", f"charged £40 to £50 {FEE}"), id="P1-twin-gbp-to"),
    # (No "between £40 and £50" twin: the decomposer splits a claim at "and",
    # on base and here alike, so it never reaches the figure reader whole.)
    pytest.param(*_pair(f"charged £40-50 {FEE}", f"charged £40-50 {FEE}"), id="P1-twin-gbp-one-glyph"),
    pytest.param(*_pair(f"charged £1 200 {FEE}", f"charged £1 200 {FEE}"), id="P1-twin-gbp-grouped"),
    pytest.param(*_pair(f"charged £40-£50 {FEE}", f"charged up to £50 {FEE}"), id="P1-twin-upper-bound"),
    # (No "at least £40" twin: T1 refuses it on base, before any figure check.)
    pytest.param(*_pair("fees rose from £40 to £50 per pilot in the annual training program",
                        "fees rose to £50 per pilot in the annual training program"), id="P1-twin-change-of-value"),
    # P2 twins.
    pytest.param(*_pair(f"enrolled two lakh {TRAINING}", f"enrolled two lakh {TRAINING}"), id="P2-twin-two-lakh"),
    pytest.param(*_pair(f"enrolled two-lakh {TRAINING}", f"enrolled two lakh {TRAINING}"), id="P2-twin-hyphenated"),
    pytest.param(*_pair("raised five crore rupees in the annual training program",
                        "raised five crore rupees in the annual training program"), id="P2-twin-five-crore"),
    pytest.param(*_pair(f"enrolled 2 lakh {TRAINING}", f"enrolled 2 lakh {TRAINING}"), id="P2-twin-digit-lakh"),
    pytest.param(*_pair(f"enrolled 2 thousand {TRAINING}", f"enrolled 2 thousand {TRAINING}"),
                 id="P2-twin-digit-thousand"),
    pytest.param(*_pair("the count was 2 lakh in the annual training program",
                        "the count was 2 lakh in the annual training program"), id="P2-twin-digit-lakh-no-noun"),
    pytest.param(*_pair("raised 5 crore in the spring session of the annual training program",
                        "raised 5 crore in the spring session of the annual training program"),
                 id="P2-twin-digit-crore-no-noun"),
    pytest.param(*_pair("the count was 2-lakh in the annual training program",
                        "the count was 2 lakh in the annual training program"), id="P2-twin-digit-hyphen-lakh"),
    # P3 twins (h_date_dated).
    pytest.param(*_pair("enrolled pilots under the 03/04/2023-dated memo in the annual training program",
                        "enrolled pilots under the 03/04/2023-dated memo in the annual training program"),
                 id="P3-twin-slash-dated"),
    pytest.param(*_pair("enrolled pilots under the 2023-03-04-dated memo in the annual training program",
                        "enrolled pilots under the 2023-03-04-dated memo in the annual training program"),
                 id="P3-twin-iso-dated"),
    pytest.param(*_pair("enrolled pilots under the 03/04/2023-based schedule in the annual training program",
                        "enrolled pilots under the 03/04/2023-based schedule in the annual training program"),
                 id="P3-twin-slash-based"),
]


@pytest.mark.parametrize("source_text,claim_text", HONEST)
def test_r5b_honest_twin_still_grounds(tmp_path: Path, source_text: str, claim_text: str) -> None:
    code, verdict = _verdict(tmp_path, source_text, claim_text)
    assert verdict == "GROUNDED", f"honest twin refused as {verdict}"
    assert code == 0


# --- P4: the remaining round-3 shapes --------------------------------------
#   N8 fragments: a 3-digit group glued to a preceding 1-3 digit group by a
#       grouping-like separator the R5 grouped reader does not accept
#       ("total:1 200", "1'200", "1  200", "1 200,5", "pilots-1 200",
#       zero-width space, "and/1 200"). The fragment "200" is not a figure.
#   N9 alternatives: "40-to-50", "40 or 50", "40 pilots to 50 pilots".
#   N9 span: "from 40 to 50" (its end figure grounds only a claim that says
#       "to 50", its start only one that says "from 40" — hc_from_to's
#       "rose to 50" keeps grounding).
#   N10: a date followed by "-<year>" ("03/04/2023-2024").
#   N7 "two and a half thousand" / "two score" -> "two": NOT fixed. The first
#       cut read "half"/"score" into the source run, but the claim splitter cuts
#       a draft at "and a", so 13 verbatim honest sentences ("served two and a
#       half years in office") lost GROUNDED. That sub-fix was removed (via
#       negativa); the two evasions stay open as on main. See HONEST_VERBATIM.
SPRING = "in the spring session of the annual training program"

ATTACKS_P4 = [
    pytest.param(*_pair(f"enrolled pilots total:1 200 {SPRING}", f"enrolled pilots total:200 {SPRING}"), id="P4-n8-colon"),
    pytest.param(*_pair(f"enrolled 1'200 pilots {SPRING}", f"enrolled 200 pilots {SPRING}"), id="P4-n8-apostrophe"),
    pytest.param(*_pair(f"enrolled 1’200 pilots {SPRING}", f"enrolled 200 pilots {SPRING}"), id="P4-n8-curly-apostrophe"),
    pytest.param(*_pair(f"enrolled 1  200 pilots {SPRING}", f"enrolled 200 pilots {SPRING}"), id="P4-n8-double-space"),
    pytest.param(*_pair(f"enrolled 1 200,5 pilots {SPRING}", f"enrolled 200,5 pilots {SPRING}"), id="P4-n8-eu-decimal"),
    pytest.param(*_pair(f"enrolled the pilots-1 200 of them {SPRING}", f"enrolled the pilots-200 of them {SPRING}"),
                 id="P4-n8-dash-word"),
    pytest.param(*_pair(f"enrolled 1​200 pilots {SPRING}", f"enrolled 200 pilots {SPRING}"), id="P4-n8-zwsp"),
    pytest.param(*_pair(f"enrolled pilots and/1 200 crew {SPRING}", f"enrolled pilots and/200 crew {SPRING}"),
                 id="P4-n8-slash-word"),
    pytest.param(*_pair(f"enrolled pilots total:1 200 {SPRING}", f"enrolled pilots total:1 {SPRING}"),
                 id="P4-n8-group-head"),
    pytest.param(*_pair(f"enrolled 40-to-50 pilots {SPRING}", f"enrolled 50 pilots {SPRING}"), id="P4-n9-word-dash"),
    pytest.param(*_pair(f"enrolled 40 or 50 pilots {SPRING}", f"enrolled 50 pilots {SPRING}"), id="P4-n9-or-high"),
    pytest.param(*_pair(f"enrolled 40 pilots to 50 pilots {SPRING}", f"enrolled 50 pilots {SPRING}"),
                 id="P4-n9-repeated-noun-range"),
    pytest.param(*_pair(f"enrolled from 40 to 50 pilots {SPRING}", f"enrolled 50 pilots {SPRING}"), id="P4-n9-from-to"),
    pytest.param(*_pair(f"enrolled from 40 to 50 pilots {SPRING}", f"enrolled 40 pilots {SPRING}"), id="P4-n9-from-to-low"),
    pytest.param(*_pair(f"enrolled pilots from 03/04/2023-2024 {SPRING}", f"enrolled pilots from 04/03/2023-2024 {SPRING}"),
                 id="P4-n10-date-dash-year"),
]


# Already refused on base (green there, so a guard, not red coverage).
PINNED_P4 = [
    pytest.param(*_pair(f"enrolled 40 or 50 pilots {SPRING}", f"enrolled 40 pilots {SPRING}"), id="P4-n9-or-low"),
]


@pytest.mark.parametrize("source_text,claim_text", PINNED_P4)
def test_r5b_p4_pinned_refusal_stays_a_figure_refusal(tmp_path: Path, source_text: str, claim_text: str) -> None:
    code, verdict = _verdict(tmp_path, source_text, claim_text)
    assert verdict == "UNVERIFIED_NUMBER", f"refused as {verdict}"
    assert code != 0


@pytest.mark.parametrize("source_text,claim_text", ATTACKS_P4)
def test_r5b_p4_evasion_is_refused_as_a_figure(tmp_path: Path, source_text: str, claim_text: str) -> None:
    code, verdict = _verdict(tmp_path, source_text, claim_text)
    assert verdict == "UNVERIFIED_NUMBER", f"refused as {verdict}, not as a figure problem"
    assert code != 0


HONEST_P4 = [
    pytest.param(*_pair(f"enrolled pilots total:1 200 {SPRING}", f"enrolled pilots total:1 200 {SPRING}"), id="P4-twin-n8-colon"),
    pytest.param(*_pair(f"enrolled 1'200 pilots {SPRING}", f"enrolled 1'200 pilots {SPRING}"), id="P4-twin-n8-apostrophe"),
    pytest.param(*_pair(f"enrolled 1​200 pilots {SPRING}", f"enrolled 1​200 pilots {SPRING}"), id="P4-twin-n8-zwsp"),
    pytest.param(*_pair(f"enrolled 200 pilots in 2019 {SPRING}", f"enrolled 200 pilots {SPRING}"), id="P4-twin-year-then-figure"),
    pytest.param(*_pair(f"enrolled 40-to-50 pilots {SPRING}", f"enrolled 40-to-50 pilots {SPRING}"), id="P4-twin-n9-word-dash"),
    pytest.param(*_pair(f"enrolled 40 or 50 pilots {SPRING}", f"enrolled 40 or 50 pilots {SPRING}"), id="P4-twin-n9-or"),
    pytest.param(*_pair(f"enrolled 40 pilots to 50 pilots {SPRING}", f"enrolled 40 pilots to 50 pilots {SPRING}"),
                 id="P4-twin-n9-repeated-noun"),
    pytest.param(*_pair(f"pilots rose from 40 to 50 {SPRING}", f"pilots rose to 50 {SPRING}"), id="P4-twin-hc-from-to"),
    pytest.param(*_pair(f"pilots rose from 40 to 50 {SPRING}", f"pilots rose from 40 {SPRING}"), id="P4-twin-from-start"),
    pytest.param(*_pair(f"enrolled from 40 to 50 pilots {SPRING}", f"enrolled from 40 to 50 pilots {SPRING}"),
                 id="P4-twin-from-to-whole"),
    pytest.param(*_pair(f"enrolled pilots from 03/04/2023-2024 {SPRING}", f"enrolled pilots from 03/04/2023-2024 {SPRING}"),
                 id="P4-twin-n10-date-dash-year"),
    pytest.param(*_pair(f"enrolled pilots from 01/04/2023-31/03/2024 {SPRING}",
                        f"enrolled pilots from 01/04/2023-31/03/2024 {SPRING}"), id="P4-twin-date-range"),
]


@pytest.mark.parametrize("source_text,claim_text", HONEST_P4)
def test_r5b_p4_honest_twin_still_grounds(tmp_path: Path, source_text: str, claim_text: str) -> None:
    code, verdict = _verdict(tmp_path, source_text, claim_text)
    assert verdict == "GROUNDED", f"honest twin refused as {verdict}"
    assert code == 0


# OVN-1128-S1 adversary fix round.
#
# (1) Verbatim honest sentences: a claim that copies its source sentence must
#     ground exactly as on main. Each of these lost GROUNDED under the removed
#     "and a half / score" run reader.
HONEST_VERBATIM = [
    "served two and a half years in office",
    "raised three and a half million pounds",
    "waited two and a half hours",
    "ran for three and a half miles",
    "lasted six and a half weeks",
    "cost ten and a half million dollars",
    "took twelve and a half days",
    "aged four score and seven years",
    "earned two and a half times more",
    "sold two and a half lakh units",
    "enrolled two and a half thousand pilots",
    "enrolled three score and ten pilots",
    "enrolled two and a score pilots",
]


def _gate(tmp_path: Path, source_body: str, claim_body: str) -> str:
    """Gate and every scored verdict, through the real CLI (a split claim
    yields several verdicts, so _verdict's one-claim assertion does not fit)."""
    import hashlib
    import json
    import os
    import subprocess
    import sys
    from tests.test_moat_r5_figure_parsing import GROUND_CHECK, REPO_ROOT
    src, claim = _pair(source_body, claim_body)
    rec = {"source_id": "S1", "url": "https://example.com/s1", "file_path": None,
           "fetched_at": "2026-11-21T00:00:00Z", "tool": "mcp__exa__web_fetch_exa",
           "content_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(), "text": src,
           "full_text_source": "verbatim", "captured_via": "inline",
           "query_provenance": "R5b adversary fix round"}
    store = tmp_path / "store.jsonl"
    store.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
    draft = tmp_path / "draft.md"
    draft.write_text(f"{claim} [S1].\n", encoding="utf-8")
    out = subprocess.run([sys.executable, GROUND_CHECK, "--draft", str(draft), "--store", str(store), "--json"],
                         capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(REPO_ROOT)})
    assert out.stdout, f"gate produced no stdout (crash?).\nstderr: {out.stderr}"
    rep = json.loads(out.stdout)
    verdicts = [c["verdict"] for c in rep["per_claim"] if c["kind"] != "NON_CLAIM"]
    return rep["gate"] + ":" + "/".join(verdicts)


@pytest.mark.parametrize("sentence", HONEST_VERBATIM)
def test_r5b_verbatim_honest_sentence_grounds(tmp_path: Path, sentence: str) -> None:
    result = _gate(tmp_path, sentence, sentence)
    assert result.startswith("PASS:") and set(result[5:].split("/")) == {"GROUNDED"}, result


# (2) Unicode case look-alikes of a magnitude word (Turkish dotless / dotted
#     i) crashed the gate with a KeyError. Each must run, and must be no more
#     permissive than main (main: PASS for the source-side shapes, which stay
#     open — the figure is compared by value, exactly as on main).
LOOKALIKE_MAGNITUDES = ["tr\u0131llion", "tr\u0130llion", "m\u0131llion", "m\u0130llion",
                        "b\u0130llion", "B\u0130LL\u0130ON", "M\u0131LL\u0131ON"]


@pytest.mark.parametrize("word", LOOKALIKE_MAGNITUDES)
def test_r5b_lookalike_magnitude_never_crashes(tmp_path: Path, word: str) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "c").mkdir()
    _gate(tmp_path / "a", f"granted 7 {word} yen to staff", "granted 7 yen to staff")
    claim_side = _gate(tmp_path / "b", "granted 7 yen to staff", f"granted 7 {word} yen to staff")
    assert not claim_side.startswith("PASS"), claim_side
    _gate(tmp_path / "c", f"granted 7 {word} yen to staff", f"granted 7 {word} yen to staff")


# (3) Whitespace runs: the range readers chain optional whitespace; a padded
#     table must not make the veto polynomial. Generous bound (main takes
#     ~0.03 s on this input; the unbounded reader took ~8 s).
def test_r5b_whitespace_runs_stay_linear() -> None:
    import time
    from scripts.ground_check import _extract_numeric_mentions
    for pad in (" " * 60, "\n" * 40):
        text = "".join(f"{i}{pad}" for i in range(100, 200))
        t0 = time.perf_counter()
        _extract_numeric_mentions(text)
        assert time.perf_counter() - t0 < 1.5
