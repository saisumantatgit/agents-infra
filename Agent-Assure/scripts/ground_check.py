"""Agent-Assure: evidence-store models and loader.

No LLM, no network, no random, no wall-clock in logic.
All text inputs are NFKC-normalized before any match/regex gate.
Pure functions only — never mutate inputs or globals.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

import hashlib
import json
import os
# `re` is imported HERE, at the top, and not beside its first use. Three
# separate NameErrors in this file have had one cause: a module-level
# `_re.compile(...)` constant placed next to the function that needed it, above
# an `import re as _re` that sat 400 lines further down. Every one of them
# failed at import time rather than silently, which is the only reason they were
# cheap. Keeping the import at the top makes the class impossible rather than
# survivable.
import re as _re
import unicodedata
from pathlib import Path
from collections import Counter
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Iterator

from markdown_it import MarkdownIt


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Verdict(str, Enum):
    GROUNDED = "GROUNDED"
    UNGROUNDED = "UNGROUNDED"
    UNCITED = "UNCITED"
    UNVERIFIED_CITATION = "UNVERIFIED_CITATION"
    UNVERIFIED_NUMBER = "UNVERIFIED_NUMBER"
    UNVERIFIED_ABSENCE = "UNVERIFIED_ABSENCE"
    UNVERIFIED_RELATION = "UNVERIFIED_RELATION"
    UNGROUNDABLE = "UNGROUNDABLE"
    ABSENCE_SUPPORTED = "ABSENCE_SUPPORTED"


class ClaimKind(str, Enum):
    FACTUAL = "FACTUAL"
    NUMERIC = "NUMERIC"
    ABSENCE = "ABSENCE"
    ATTRIBUTION = "ATTRIBUTION"
    RELATIONAL = "RELATIONAL"
    NON_CLAIM = "NON_CLAIM"


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RetrievedSource:
    source_id: str
    url: str | None
    file_path: str | None
    fetched_at: str
    tool: str
    content_sha256: str
    text: str
    full_text_source: str
    captured_via: str
    query_provenance: str
    # J-38. DEFAULTS TO "" so every store written before 2026-10-01 keeps
    # loading (close-after-open: the demo and 47 corpus fixtures predate this).
    # A blank id is unattributable: scoped scoring refuses citations to it and
    # absence claims whenever it is present in the store.
    session_id: str = ""
    # R20-04 + R20-06 (2026-10-10). Whether the fetch RETURNED CONTENT:
    # "ok" or "failed", set by the capture hook. DEFAULTS TO "" for every
    # store written before this field existed, and "" is treated exactly like
    # an empty session_id is: UNKNOWN, so it never counts as a search toward
    # an absence. A failed fetch is KEPT in the store (it is audit evidence of
    # what was attempted) and is only barred from counting as a search.
    retrieval_status: str = ""
    # W2D-02 (2026-10-24). For a Read: "whole" when the harness's line counts
    # show the entire file came back, "partial" for a slice (offset/limit,
    # token-cap truncation). "" = unknown (every older store, every non-Read).
    # Unknown is treated exactly like "partial" by _self_source_ids — a
    # Read whose text sits inside the draft is the draft (fail-closed).
    read_extent: str = ""


@dataclass(frozen=True)
class Claim:
    index: int
    text: str
    kind: ClaimKind
    citations: tuple[str, ...]
    numeric_tokens: tuple[str, ...]
    # REASONS-FOR-REFUSAL (2026-11-15): the draft sentence this claim was cut
    # from by `_conjunction_split`, or "" when it was not cut. DISPLAY ONLY:
    # no verdict function reads it (AST guard in
    # tests/test_reason_names_denial.py), and it is excluded from equality and
    # hashing so two claims that differ only here compare as before.
    split_from: str = field(default="", compare=False)


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------

def _nfkc(s: str) -> str:
    """Return NFKC-normalized form of s."""
    return unicodedata.normalize("NFKC", s)


_WORD_RE = _re.compile(r"[^\W_]+", _re.UNICODE)
# One parser for every line (R1): building MarkdownIt per line dominated the
# run time. parseInline holds no state between calls.
_INLINE_MD = MarkdownIt("commonmark", {"html": True}).enable("strikethrough")


def _words(text: str) -> set[str]:
    return set(_WORD_RE.findall(_nfkc(text).casefold()))


def hidden_words(line: str) -> set[str]:
    """Words in a raw line which do not appear in its rendered inline text."""
    line = _nfkc(line)
    if not any(char in line for char in "<[`~\\!*_&"):
        return set()
    tokens = _INLINE_MD.parseInline(line)
    visible: set[str] = set()
    struck = 0
    for block in tokens:
        for token in block.children or []:
            if token.type == "s_open":
                struck += 1
            elif token.type == "s_close":
                struck -= 1
            elif not struck and token.type in {"text", "code_inline"}:
                visible.update(_words(token.content))
    return _words(line) - visible


def hidden_claim_words(draft: str, claims: list[Claim]) -> dict[int, set[str]]:
    """Locate exact claim text in normalized lines; never infer a source line."""
    lines = _nfkc(draft).splitlines()
    cache: dict[str, set[str]] = {}
    result: dict[int, set[str]] = {}
    for claim in claims:
        # The claim's OWN text, rendered on its own: catches a word hidden inside
        # the claim even when the same word is visible elsewhere on its line, and
        # a claim that spans lines (adversary residuals, OVN-1218). Unioned with
        # the line view below, so it can only add refusals.
        own = hidden_words(claim.text.replace("\n", " ")) & _words(claim.text)
        matches = [line for line in lines if _nfkc(claim.text) in line]
        # CEILING: synthesized or multiline claims and ambiguous repeated claims
        # cannot be mapped to a line; they keep only the claim-level view.
        # Upgrade: exact source spans in decompose.
        line_view: set[str] = set()
        if matches:
            for line in matches:
                if line not in cache:
                    cache[line] = hidden_words(line)
            candidates = [_words(claim.text) & cache[line] for line in matches]
            if all(words == candidates[0] for words in candidates):
                line_view = candidates[0]
        if own | line_view:
            result[claim.index] = own | line_view
    return result


# Tool -> source-type contract. The gate keeps its OWN copy rather than
# importing the capture layer into the moat's call tree; the copy is made safe
# by test_tool_source_type_mapping_matches_capture_core, which fails loudly the
# day capture_core learns a tool this file does not know. (J-26, 2026-10-01)
_VERBATIM_TOOLS: frozenset[str] = frozenset({
    "mcp__exa__web_fetch_exa",
    "web_fetch_exa",
    "Read",
    "mcp__ddg-search__fetch_content",
})
_HAIKU_SUMMARY_TOOLS: frozenset[str] = frozenset({"WebFetch"})

# The full_text_source enum is CLOSED (CLAUDE.md, verdict taxonomy).
_SOURCE_TYPES: frozenset[str] = frozenset({"verbatim", "haiku_summary"})

# Required on every record, and each must be a str.
_REQUIRED_STR_FIELDS: tuple[str, ...] = (
    "source_id", "fetched_at", "tool", "content_sha256", "text",
    "full_text_source", "captured_via", "query_provenance",
)
# May be JSON null (Read has no url; a fetch has no file_path), but must be a
# str when present.
_OPTIONAL_STR_FIELDS: tuple[str, ...] = ("url", "file_path")

# R20-04 + R20-06. "" is the legacy/unknown value, and it never counts as a
# search; see RetrievedSource.retrieval_status.
_RETRIEVAL_STATUSES: frozenset[str] = frozenset({"", "ok", "failed"})

# W2D-02. "" is legacy/unknown and is read as possibly partial.
_READ_EXTENTS: frozenset[str] = frozenset({"", "whole", "partial"})


def _object_pairs_no_duplicates(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    """json object hook that RAISES on a duplicated key. Pure.

    ``json.loads`` keeps the LAST of duplicated keys, so a single line could
    declare ``full_text_source`` twice — haiku_summary then verbatim — and load
    as verbatim. That makes a provenance decision by JSON key order (R9P2-03).
    """
    seen: set[str] = set()
    for key, _value in pairs:
        if key in seen:
            raise ValueError(
                f"duplicate JSON key {key!r} in one evidence record; the store "
                "is audit evidence and a record must not contradict itself"
            )
        seen.add(key)
    return dict(pairs)


def _validate_record(obj: dict[str, object], lineno: int) -> None:
    """Raise unless *obj* is a self-consistent, correctly-typed record. Pure.

    Checks, each closing a round-9 finding:
      - every required field present and a str;
      - url/file_path either null or a str;
      - full_text_source within the closed enum;
      - tool RECOGNISED, and its declared source type matching the capture
        contract (capture_core: native WebFetch is ALWAYS haiku_summary).

    An unrecognised tool RAISES rather than being trusted. The gate's rule is
    that every "I don't know" must point AWAY from PASS, and an unknown reader
    makes the record's own "verbatim" unverifiable — which is exactly the claim
    that must not be taken on trust.
    """
    for field in _REQUIRED_STR_FIELDS:
        if field not in obj:
            raise ValueError(
                f"line {lineno}: evidence record is missing required field "
                f"{field!r}"
            )
        if not isinstance(obj[field], str):
            raise TypeError(
                f"line {lineno}: field {field!r} must be a str, got "
                f"{type(obj[field]).__name__}"
            )
    for field in _OPTIONAL_STR_FIELDS:
        value = obj.get(field)
        if value is not None and not isinstance(value, str):
            raise TypeError(
                f"line {lineno}: field {field!r} must be a str or null, got "
                f"{type(value).__name__}"
            )

    source_type = obj["full_text_source"]
    if source_type not in _SOURCE_TYPES:
        raise ValueError(
            f"line {lineno}: full_text_source {source_type!r} is not one of "
            f"{sorted(_SOURCE_TYPES)}; the enum is closed"
        )

    tool = obj["tool"]
    if tool in _HAIKU_SUMMARY_TOOLS:
        expected = "haiku_summary"
    elif tool in _VERBATIM_TOOLS:
        expected = "verbatim"
    else:
        raise ValueError(
            f"line {lineno}: unrecognised tool {tool!r}. The gate cannot verify "
            f"the source type of a reader it does not know, and trusting the "
            f"record's own {source_type!r} would let an unknown capture path "
            f"certify claims. Add the tool to capture_core and to this file's "
            f"allowlist together."
        )
    if source_type != expected:
        raise ValueError(
            f"line {lineno}: tool {tool!r} always produces {expected!r} but the "
            f"record declares full_text_source={source_type!r}. A store that "
            f"contradicts the capture contract is not audit evidence."
        )


def assert_single_session(
    store: dict[str, RetrievedSource], session_id: str
) -> None:
    """Raise if the requested session id is blank. Pure.

    J-38. The founding spec promises a claim traces to a source "actually
    retrieved THIS SESSION". Every record carries session_id, but the store is
    append-only and never rotated, so before scoped scoring a prior session's
    [S2] certified at PASS 100.0.

    THE STORE IS NEVER FILTERED, and that is the whole design decision (D-54,
    proven 2026-10-01). The store reaches check_absence through two arguments at
    once and shrinking it moves them in OPPOSITE directions: fewer cited sources
    refuse, but fewer source_texts find fewer refutations (CERTIFY) and fewer
    distinct queries can disable the blanket-corpus-word refusal (CERTIFY). A
    filtered store is not a weaker store, it is a differently weak one.

    So scoped mode (score_report with session_id) scores the WHOLE store and adds
    two conjunctions on a verdict that is already a YES: a claim citing a record
    from another session (blank included) -> UNVERIFIED_CITATION; an absence
    claim while the store holds any other session's record -> UNVERIFIED_ABSENCE.
    Refutation (contradiction texts, self-source identity, E2, R3) still reads
    the whole store. Before 2026-12-12 this function raised on any foreign
    record, which refused every run of a reused store; the conjunctions keep the
    fail-closed direction without making the gate unusable from the second
    session on.

    R15-01 (2026-10-03): an EMPTY expected id is a fact about the REQUEST, not
    about the store, so it is checked first and raises. Without it, `"" != ""`
    found nothing foreign and `--session-id ""` scored the demo at PASS 100.0
    under a "retrieved this session" scope statement.
    """
    if not session_id.strip():
        raise ValueError(
            "--session-id was given but is empty or whitespace. An empty "
            "session id is UNATTRIBUTABLE: it matches records that carry no "
            "session id at all, so enforcing it would assert session scope "
            "over evidence that has none. Pass the real id of the session you "
            "are in (inside Claude Code: \"${CLAUDE_CODE_SESSION_ID}\"). If that "
            "variable is empty, stop: dropping --session-id removes the session "
            "check, and a draft could then pass on another session's sources."
        )



def load_store(path: str) -> dict[str, RetrievedSource]:
    """Read a JSONL file and return a dict indexed by NFKC-normalized source_id.

    Blank lines are skipped. Returns a new dict; does not mutate any input.

    RAISES rather than repairing (J-26, closes R9P2-01..04). Before this, the
    loader silently accepted four self-contradicting stores, and in each one a
    verdict was decided by something that is not evidence:

      - a duplicate source_id (last record wins, so LINE ORDER decided whether
        a claim citing [S1] was UNGROUNDABLE or GROUNDED);
      - two raw ids that NFKC folds onto one key (full-width vs ASCII);
      - a duplicated JSON key inside one record (KEY ORDER decided the source
        type);
      - tool/full_text_source disagreement, an out-of-enum source type, and
        mistyped or null fields, none of which were checked at all.

    CEILING: content_sha256 is required to be a str but is NOT recomputed
    against text, so a record whose text was edited after capture still loads.
    That would break the moment it is enforced, because 76 test fixtures across
    33 files carry placeholder digests. It is deliberately out of scope: the
    threat model here is the DRAFTING model's text, not an edited store, and an
    attacker who can rewrite the store can also rewrite the digest. Upgrade
    path: verify sha256(NFKC(text)) == content_sha256 — which holds by
    construction, since capture_core._sha256_nfkc hashes the NFKC form — and
    sweep the fixtures in the same commit. Tracked as J-32.
    """
    store: dict[str, RetrievedSource] = {}
    # α4 friction 1 (2026-10-02): the FIRST command the installer prints points
    # at .assure/evidence-store.jsonl, which does not exist on a fresh install
    # because no research has happened yet. A raw FileNotFoundError traceback was
    # the first thing a new user saw. Still an exception and still exit 1 — loud,
    # not silent — but now it says what to do.
    if not Path(path).exists():
        raise FileNotFoundError(
            f"no evidence store at {path!r}. The store is written by the "
            f"PostToolUse capture hook as your session retrieves sources, so it "
            f"does not exist until the hook has fired at least once. Either run "
            f"some research first with the plugin installed, or point --store at "
            f"an existing store (the shipped demo has one: "
            f"demo/evidence-store.jsonl)."
        )
    with open(path, encoding="utf-8") as fh:
        for lineno, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(
                    line, object_pairs_hook=_object_pairs_no_duplicates)
            except ValueError as exc:
                # The store's convention is "raise with the offending line",
                # and every OTHER failure here honours it — _validate_record
                # and the duplicate check both take `lineno`. The parse itself
                # did not, so a corrupt line in a 300-line store reported
                # json's own "line 1 column 1", which counts lines WITHIN the
                # fragment and sends the reader to the wrong line of the file.
                # Found 2026-10-10 while making these refusals legible (J-50):
                # the message only became misleading once a user could read it.
                raise ValueError(
                    f"line {lineno} of the evidence store is not valid JSON: "
                    f"{exc}. The store is append-only audit evidence, so a "
                    "malformed line is never skipped or repaired — fix or "
                    "remove that line."
                ) from exc
            _validate_record(obj, lineno)
            source_id = _nfkc(obj["source_id"])
            if source_id in store:
                raise ValueError(
                    f"line {lineno}: duplicate source_id {source_id!r} "
                    f"(NFKC-normalized). The earlier record would be silently "
                    f"replaced, making the verdict for a claim citing "
                    f"[{source_id}] depend on line order alone."
                )
            session_id = obj.get("session_id", "")
            if not isinstance(session_id, str):
                raise TypeError(
                    f"line {lineno}: field 'session_id' must be a str or absent, "
                    f"got {type(session_id).__name__}"
                )
            retrieval_status = obj.get("retrieval_status", "")
            if retrieval_status not in _RETRIEVAL_STATUSES:
                raise ValueError(
                    f"line {lineno}: field 'retrieval_status' must be one of "
                    f"{sorted(_RETRIEVAL_STATUSES)} or absent, got "
                    f"{retrieval_status!r}. It is never repaired or defaulted: "
                    "an unrecognised status could be read as a successful "
                    "retrieval."
                )
            read_extent = obj.get("read_extent", "")
            if read_extent not in _READ_EXTENTS:
                raise ValueError(
                    f"line {lineno}: field 'read_extent' must be one of "
                    f"{sorted(_READ_EXTENTS)} or absent, got {read_extent!r}. "
                    "It is never repaired or defaulted: an unrecognised extent "
                    "could be read as a whole-file Read."
                )
            source = RetrievedSource(
                read_extent=read_extent,
                retrieval_status=retrieval_status,
                session_id=_nfkc(session_id),
                source_id=source_id,
                url=obj.get("url"),
                file_path=obj.get("file_path"),
                fetched_at=obj["fetched_at"],
                tool=obj["tool"],
                content_sha256=obj["content_sha256"],
                text=_nfkc(obj["text"]),
                full_text_source=obj["full_text_source"],
                captured_via=obj["captured_via"],
                query_provenance=obj["query_provenance"],
            )
            store[source_id] = source
    return store


# ---------------------------------------------------------------------------
# Claim decomposition
# ---------------------------------------------------------------------------

# Common auxiliary/copula verbs for conjunction-split verb detection.
_AUXILIARIES: frozenset[str] = frozenset({
    "is", "are", "was", "were", "has", "have", "had",
    "do", "does", "did", "can", "could", "will", "would",
    "should", "may", "might", "must", "shall", "be", "been", "being",
})

# Verb-ending suffixes used in conservative verb-like detection.
_VERB_SUFFIXES: tuple[str, ...] = ("s", "ed", "ing", "en")
_VERB_SUFFIX_MIN_LEN: int = 4


def _has_verb_like_token(tokens: list[str]) -> bool:
    """Return True if any token in *tokens* is verb-like.

    Conservative heuristic:
    1. Auxiliary/copula membership (case-insensitive): the token with trailing
       punctuation stripped is checked against _AUXILIARIES so that "is." and
       "are," still match.
    2. Lowercase suffix rule (length >= 4, ends in a common verb suffix) — BUT
       only when the original token does NOT start with an uppercase letter.
       Capitalized tokens are treated as proper nouns, not verbs, so that a
       compound subject like "Redis and Postgres are fast." is not over-split.
       The suffix check uses the original token (no punctuation stripping) to
       preserve the original conservative behaviour — "oranges." ends in '.'
       not 's', so it does not falsely fire.
       Under-split beats over-split (spec §9).
    """
    for t in tokens:
        # Auxiliary check: strip trailing punctuation so "is." → "is" matches.
        t_core = t.rstrip(".,;:!?")
        w_core = t_core.lower()
        if w_core in _AUXILIARIES:
            return True
        # Suffix rule: skip capitalized tokens (likely proper nouns).
        if t_core and t_core[0].isupper():
            continue
        # Use original token (with punctuation) for suffix check — preserves
        # prior conservative behaviour where "oranges." ≠ ends-in-'s'.
        w_orig = t.lower()
        if len(w_orig) >= _VERB_SUFFIX_MIN_LEN and any(w_orig.endswith(s) for s in _VERB_SUFFIXES):
            return True
    return False


def _reconstruct_sentence(sentence_tokens: list) -> str:  # sentence_tokens: list[Token]
    """Reconstruct a sentence string from syntok Token objects.

    Each Token carries a *spacing* attribute (the whitespace that precedes it)
    and a *value* attribute (the token text). The first token has no leading
    space by convention (spacing == '').
    """
    parts: list[str] = []
    for i, tok in enumerate(sentence_tokens):
        if i == 0:
            parts.append(tok.value)
        else:
            parts.append(tok.spacing + tok.value)
    return "".join(parts)


def _conjunction_split(sentence: str) -> list[str]:
    """Split *sentence* on '; ' or ' and ' only when both halves carry a verb-like token.

    Conservative: under-split beats over-split (spec §9).
    Only one level of splitting is attempted per sentence; nested splits are
    not performed.
    """
    for sep in ("; ", " and "):
        pos = sentence.find(sep)
        if pos == -1:
            continue
        left = sentence[:pos]
        right = sentence[pos + len(sep):]
        left_tokens = left.split()
        right_tokens = right.split()
        if _has_verb_like_token(left_tokens) and _has_verb_like_token(right_tokens):
            # Strip the separator's litter from *left* (OI-DEC-04). Splitting
            # "The written statement is in, and the case is contested" at
            # " and " leaves the left clause holding a comma it did not own:
            # "The written statement is in,". No verdict changes — punctuation
            # is stripped before tokenizing — but that trailing mark is what the
            # user sees in the report, and on real prose it made a COMPLETE
            # clause read as a sentence fragment. The gate should quote the
            # writer, not the splitter.
            left = left.rstrip(";,:—–- \t").strip()
            right = right.strip()
            return [_propagate_sentence_citation(left, right), right]
    return [sentence]


def _propagate_sentence_citation(left: str, right: str) -> str:
    """Return *left* with the sentence's trailing citation appended, if it has none.

    OI-DEC-01. A marker at the END of a compound sentence cites the SENTENCE,
    so the clause the splitter carved off the front is cited too. Without this
    the left clause reads UNCITED and — post-ADR-005 — blocks PASS, which
    penalises an author who cited correctly.

    This is the cohort's only PASS-ENABLING change (ratified by Sai 2026-09-02
    with a red-team gate: tests/test_citation_propagation.py). Note what it does
    and does not buy: it converts UNCITED into *run the normal tiers against
    the cited source*. The clause still has to ground. The PASS-enabling path is
    exactly as wide as the tiers are correct and no wider.

    Two things it must never do, both tested:

    * **Overwrite.** A clause carrying its OWN citation keeps it. Re-pointing a
      claim at a source the author did not cite for it is the fabrication the
      gate exists to catch, and doing it in the decomposer would be invisible.
    * **Invent.** Only a marker that is genuinely sentence-final propagates. A
      mid-sentence marker belongs to its own clause; treating it as
      sentence-scoped would attach a source to text the author placed it
      before. That case cannot arise here (a mid-sentence marker lands in
      *left*, which then has a citation and is skipped) and is pinned by test.

    Pure function — returns a new string, mutates nothing.
    """
    if _CITATION_RE.search(left):
        return left
    trailing = _TRAILING_CITATIONS_RE.search(right)
    if not trailing:
        return left
    return f"{left} {trailing.group(1)}"


def _propagate_across_semicolon(sentence: str, following: str) -> str:
    """Return *sentence* with *following*'s trailing citation, if it is a clause.

    OI-DEC-01, second path. syntok treats "; " as a SENTENCE boundary, so
    "Redis is fast; PostgreSQL is durable [S1]." never reaches
    _conjunction_split as one string — it arrives as two segments, and the
    first reads UNCITED. (This is why _conjunction_split's own "; " separator is
    effectively unreachable for that shape.)

    The discriminator is the author's own punctuation: a segment ending in ";"
    is NOT a terminated sentence, so the terminal citation of the sentence it
    runs into covers it. A segment ending in "." IS terminated, and propagating
    across a full stop would attach a source to a sentence the author never
    cited — the same "invent" failure _propagate_sentence_citation refuses. The
    trailing ";" is what separates the two cases, and it is set by the author
    for grammatical reasons, not to satisfy the gate.

    Only the IMMEDIATELY following segment is consulted, so a citation cannot
    travel back across an intervening terminated sentence.

    Pure function — returns a new string, mutates nothing.
    """
    body = sentence.rstrip()
    if not body.endswith(";") or _CITATION_RE.search(body):
        return sentence
    trailing = _TRAILING_CITATIONS_RE.search(following.strip())
    if not trailing:
        return sentence
    return f"{body.rstrip(';').rstrip()} {trailing.group(1)}"


def _strip_html_comments(text: str) -> str:
    """Remove well-formed HTML comments from *text* (OI-DEC-03).

    An authoring comment is not prose: it is not rendered, not published, and
    not read. Before this, a draft's own working notes decomposed into scored
    claims — "[Sn] anchors are working-draft verification tags (store:
    .assure/evidence-store.jsonl)" became a FACTUAL claim, and the bare "-->"
    became another. A gate that flags the writer's TODO notes as ungrounded is
    not measuring the document the reader gets.

    **Only WELL-FORMED pairs are removed, and that is the load-bearing choice.**
    An unterminated "<!--" is left in place, so the text after it stays scored.
    Stripping to end-of-document would mean one stray, possibly accidental,
    "<!--" silently deletes every claim below it from the denominator — a
    catastrophic-and-invisible failure, versus the mild and visible one of
    scoring a malformed comment. Unparseable input must not shrink the thing
    being checked.

    Pure function.
    """
    return _HTML_COMMENT_RE.sub(" ", text)


# OI-MOAT-29 (round 7). `<!--` appearing in VISIBLE prose — inside a backtick
# code span, where no renderer treats it as a comment — paired with a genuine
# comment's `-->` further down and swallowed every sentence between. The
# demonstrated draft lost "MongoDB lost all data under sustained write load."
# from the report entirely: never scored, so never flagged.
#
# D-17 restricted stripping to WELL-FORMED pairs, reasoning about an
# unterminated `<!--` running to end of file. It did not consider a stray opener
# finding a real closer downstream — which is well-formed by construction. The
# repair is renderer-faithfulness, the same principle D-24 rests on: a comment
# delimiter inside a code span is not a comment, so it must not be treated as
# one. Fail-closed — strictly less text is removed, so strictly more is scored.
_CODE_SPAN_RE = _re.compile(r"```.*?```|``.*?``|`[^`\n]*`", _re.DOTALL)


# J-27 (2026-10-01), closing R8B-01/02 and R9P2-05/06/07 as ONE class.
#
# OI-MOAT-29 protected comment delimiters inside BACKTICK code only. CommonMark
# has more ways to make `<!--` literal, and in each one a stray opener pairs
# with a real closer downstream and DELETES every paragraph between them from
# the scored denominator. Deleted prose is never scored, so it is never
# flagged: the gate reports PASS 100.0 over a page whose reader can plainly see
# fabrications.
#
# THE DIRECTION OF SAFETY IS COUNTER-INTUITIVE AND DECIDES THE WHOLE DESIGN.
# Stripping REMOVES text from the denominator, so stripping TOO MUCH is the
# FAIL-OPEN direction. Therefore this scanner may freely OVER-detect code
# (strip less, score more, fail closed) and must never UNDER-detect it. That
# is why it does not aim at CommonMark exactness and why no Markdown parser was
# added as a dependency: what is needed is a generous code-region detector, not
# a correct renderer, and third-party code in the moat's verdict path is a
# worse trade than a conservative 40-line scan.
#
# Rejected alternative, recorded because it is the obvious one: "a comment may
# not span a blank line". It is NOT sufficient — a tilde-fenced attack with no
# blank lines anywhere still hides visible prose. Verified before this was
# written, and pinned as test_tilde_fence_with_no_blank_lines.
_FENCE_RE = _re.compile(r"^(?P<indent> {0,3})(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
_INDENTED_CODE_RE = _re.compile(r"^(?: {4,}|\t)")


def _code_line_spans(text: str) -> list[tuple[int, int]]:
    """Return (start, end) character spans of BLOCK-level code. Pure.

    Covers fenced blocks (backtick or tilde, any length >= 3, opener indented
    up to 3 spaces, with or without an info string) and indented code blocks
    (4+ spaces or a tab) outside any fence.

    Deliberately generous: an indented line is treated as code without checking
    CommonMark's "cannot interrupt a paragraph" rule. Over-detection strips
    less, which is the safe direction.
    """
    spans: list[tuple[int, int]] = []
    pos = 0
    fence_char: str | None = None
    fence_len = 0
    fence_start = 0
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        m = _FENCE_RE.match(stripped)
        if fence_char is None:
            if m is not None:
                fence_char = m.group("fence")[0]
                fence_len = len(m.group("fence"))
                fence_start = pos
            elif _INDENTED_CODE_RE.match(stripped):
                spans.append((pos, pos + len(line)))
        else:
            # Inside a fence: a closer is the same char, at least as long, and
            # carries no info string.
            if (m is not None
                    and m.group("fence")[0] == fence_char
                    and len(m.group("fence")) >= fence_len
                    and not m.group("info").strip()):
                spans.append((fence_start, pos + len(line)))
                fence_char = None
        pos += len(line)
    if fence_char is not None:
        # An unclosed fence runs to end of input. Treating the remainder as
        # code strips less, so it is the safe reading.
        spans.append((fence_start, len(text)))
    return spans


def _is_escaped(text: str, index: int) -> bool:
    r"""True if text[index] is preceded by an ODD number of backslashes. Pure.

    CommonMark backslash-escaping makes `\<!--` literal text, which the raw
    regex happily treats as a comment opener (R9P2-07).
    """
    backslashes = 0
    cursor = index - 1
    while cursor >= 0 and text[cursor] == "\\":
        backslashes += 1
        cursor -= 1
    return backslashes % 2 == 1


# J-28B (2026-10-01, round 10 adversary A). J-27's code-region scanner was a
# BLACKLIST after all: every one of round 10's five findings was a new way to be
# code that the scanner had not enumerated — a blockquote marker in front of a
# fence, a space-plus-tab indent, a forged line boundary. That is the shape this
# repo has watched fail five times, and extending the scanner a fifth time would
# have been the sixth.
#
# The structural question is not "is this inside code?" but "does this opener
# genuinely OPEN AN HTML BLOCK?" CommonMark (HTML block type 2) says a `<!--`
# beginning a line with at most 3 spaces of indent does. Anything else — mid
# paragraph, behind a `>` blockquote marker, behind a tab — is literal text, and
# literal text can only be a comment WITHIN ITS OWN BLOCK.
#
# So: strip when the opener is a real HTML-block opener, OR when opener and
# closer lie in the same block (no blank line, no change of blockquote depth).
# Otherwise leave the text alone. This keys on document STRUCTURE, not on a
# surface character the author picks, which is the property the project's own
# law demands.
# J-41r (2026-10-01, ratified by Sai). The rule is now STRUCTURAL and tiny:
# a comment is stripped only if its opener and closer sit on the SAME LINE.
#
# Why this ends a sequence that three previous designs did not. Every attack in
# rounds 9, 10 and 11 worked by pairing an opener with a closer in a DIFFERENT
# block, so that the reader-visible prose between them was deleted from the
# scored denominator. All of them need the two delimiters on different lines —
# that is what "spanning" means. A comment that cannot cross a line cannot
# cross a block, so there is no renderer block-model to get wrong, and nothing
# left to enumerate. The three predecessors (backtick-only, a code-region
# scanner, a block-structure rule) were each a blacklist over "ways to be code"
# or "ways to end a block", and each lost the next round.
#
# Measured before ratification: 9 of 9 known attacks score the fabrication, and
# every single-line authoring note still PASSes.
#
# D-54 (2026-10-01): the multi-line BLOCK branch I added beyond Sai's
# ratification is REMOVED. An adversary found 3 ERROR-B in it within the hour,
# and I reproduced the unconditional one: `_BLANK_LINE_BETWEEN_RE` (`\n[ \t]*\n`)
# never matches a CRLF blank line, so the no-blank-line guard was VOID on every
# CRLF document and the branch deleted unbounded multi-paragraph prose —
# gate PASS, score 100.0, fabrication absent from the report.
#
# The claim "renderer-faithful BY CONSTRUCTION" was FALSE. The construction
# assumed `-->` is the only way an HTML comment closes; the abrupt-close forms
# `<!-->`, `<!--->` and `<!-- x --!>` end it on the opener line.
#
# The cost of removing it: OI-DEC-03 reopens — a MULTI-LINE authoring note is
# scored again. That is Error-A, recoverable, and registered as J-48 for Sai. I
# traded an unrecoverable error for a recoverable one in the wrong direction
# once; the invariant says do not do it twice.
#
# TWO PROTECTIONS SURVIVE, and both were checked rather than assumed:
#   - `_is_escaped`: `\<!--` renders as LITERAL text, so a same-line
#     `\<!-- ... -->` leaves the text between VISIBLE. Stripping it would be a
#     NEW Error-B introduced by this very rule. Deleting this helper was the
#     mistake this comment exists to prevent.
#   - `_code_line_spans` + `_CODE_SPAN_RE`: keep the rule from deleting
#     comment-shaped text inside code, which is scored today.
#
# CEILING: `_code_line_spans` remains an incomplete detector (round 11 showed it
# misses `>`-prefixed fences and space+tab indents). The consequence is now much
# smaller than it was — at worst a same-line comment inside undetected code is
# stripped, removing CODE text from the denominator, never reader-visible prose,
# because the same-line rule bounds the damage to one line. It is no longer on
# the Error-B path.
_SAME_LINE_COMMENT_RE = _re.compile(r"<!--[^\n]*?-->")

# S1 (W2C-01 without R29-01). Two rules, each of which can only move a claim
# AWAY from PASS, so their combination cannot reopen either finding:
#   1. A citation marker inside ANY <!-- --> (same-line, multi-line, or
#      unterminated to end of text) is deleted before anything else reads the
#      text. A reader never sees it (comment hidden; GFM's tagfilter escapes
#      <textarea>/<xmp> so a comment after them stays hidden too), so it must
#      never attach to a claim. Deleting a citation can only make a claim
#      UNCITED. Code regions and backslash-escaped openers are left alone:
#      there the marker is visible text.
#   2. A same-line comment inside a CLOSED <textarea>/<xmp> renders as visible
#      text, so it is kept (scored) instead of stripped. A closing tag is
#      required: afb9049 protected an UNCLOSED element to end of text, and
#      with rule 1 absent a later hidden citation counted (R29-01).
# CEILING: regex reading of HTML. An abrupt-close comment (<!-->) makes rule 1
# scan to the next "-->", deleting visible citations in between (Error-A only).
# A tag split by ">" in an attribute is misread. Upgrade path: an HTML tokenizer.
# R30 (round 30): browsers also end a comment at `--!>`, so a citation after it is
# VISIBLE and must still count — the scrubber now stops there too.
_ANY_COMMENT_RE = _re.compile(r"<!--(?:.*?--!?>|.*\Z)", _re.DOTALL)
_RAW_TEXT_ELEMENT_RE = _re.compile(
    r"<(textarea|xmp)\b[^>\n]*>.*?</\1\s*>", _re.IGNORECASE | _re.DOTALL,
)


def _scrub_citations_in_comments(text: str) -> str:
    """Delete citation markers that sit inside an HTML comment. Pure function."""
    protected: list[tuple[int, int]] = _code_line_spans(text)
    protected += [(m.start(), m.end()) for m in _CODE_SPAN_RE.finditer(text)]

    def _protected(index: int) -> bool:
        return any(start <= index < end for start, end in protected)

    out: list[str] = []
    last = 0
    for m in _ANY_COMMENT_RE.finditer(text):
        if _protected(m.start()) or _is_escaped(text, m.start()):
            continue
        out.append(text[last:m.start()])
        # NFKC first: a full-width ［S1］ folds to [S1] later in the pipeline.
        out.append(_CITATION_RE.sub(" ", _nfkc(m.group(0))))
        last = m.end()
    out.append(text[last:])
    return "".join(out)


def _strip_html_comments_outside_code(text: str) -> str:
    """Strip SAME-LINE HTML comments, outside code, unescaped. Pure function.

    A comment is removed only when all three hold:
      - opener and closer are on the SAME LINE;
      - neither delimiter sits inside a code region;
      - the opener is not backslash-escaped.

    Any doubt leaves the text in place, which can only ADD claims to the scored
    denominator — the fail-closed direction, because stripping is what REMOVES
    text from scoring.
    """
    protected: list[tuple[int, int]] = _code_line_spans(text)
    protected += [(m.start(), m.end()) for m in _CODE_SPAN_RE.finditer(text)]
    protected += [(m.start(), m.end()) for m in _RAW_TEXT_ELEMENT_RE.finditer(text)]

    def _protected(index: int) -> bool:
        return any(start <= index < end for start, end in protected)

    out: list[str] = []
    last = 0
    # D-54: iterate the SAME-LINE pattern directly. Driving the loop from the
    # multi-line _HTML_COMMENT_RE and classifying afterwards is what let the
    # block branch exist, and that branch cost an unrecoverable Error-B.
    for m in _SAME_LINE_COMMENT_RE.finditer(text):
        if (_protected(m.start())
                or _protected(m.end() - 1)
                or _is_escaped(text, m.start())):
            continue
        out.append(text[last:m.start()])
        out.append(" ")
        last = m.end()
    out.append(text[last:])
    return "".join(out)


# OI-MOAT-30 (round 7). syntok does not break after an UNPUNCTUATED Markdown
# header, so the body line below it was welded into the header's sentence and
# inherited the header's NON_CLAIM exemption:
#
#     "### TODO\nMongoDB lost all data under load"   -> nothing scored
#     "MongoDB lost all data under load"             -> scored
#
# A blank line is a paragraph boundary to syntok, and inserting one after a
# header changes no character of the header or the body — only where the
# segmenter is willing to cut. Fail-closed: it can only ADD claims to the
# denominator.
_HEADER_LINE_RE = _re.compile(r"^(#{1,6} [^\n]*)$", _re.MULTILINE)


def _break_after_headers(text: str) -> str:
    """Force a paragraph break after every Markdown header line. Pure function."""
    return _HEADER_LINE_RE.sub(lambda m: m.group(1) + "\n", text)


def _iter_raw_sentences(text: str) -> Iterator[str]:
    """Yield NFKC-normalized sentence strings from *text* using syntok.

    ORDER IS LOAD-BEARING: comments are stripped from the RAW text, BEFORE
    NFKC (OI-MOAT-26, round 7). NFKC folds compatibility variants, and the
    full-width forms "＜！－－" / "－－＞" fold to "<!--" / "-->". Stripping
    after NFKC therefore let an author MANUFACTURE a comment delimiter out of
    characters that no renderer hides — deleting reader-visible prose from the
    text being judged. The demonstrated attack welded a delimiter pair into the
    middle of a sentence and reversed it:

        draft   "The appliance ships with ＜！－－at most one, and never
                 with－－＞ dual power supplies [S6]."
        judged  "The appliance ships with   dual power supplies [S6]."
        verdict GROUNDED, gate PASS, score 100.0

    The gate certified the OPPOSITE of the sentence the author wrote, and
    printed the rewritten sentence back to them as if it were theirs. Stripping
    first means only genuine ASCII comment syntax is removed, and a full-width
    lookalike stays in the text and gets scored — fail-closed, and it is also
    the only reading under which the gate quotes the author faithfully.

    This is why CLAUDE.md bars NFKC from content paths: it silently rewrites
    authored characters. Here the rewrite was load-bearing for a moat rule.
    """
    import syntok.segmenter as segmenter  # lazy import — keeps top-level pure

    normalized = _nfkc(_break_after_headers(_strip_html_comments_outside_code(
        _scrub_citations_in_comments(text))))
    for paragraph in segmenter.process(normalized):
        for sentence_tokens in paragraph:
            yield _reconstruct_sentence(sentence_tokens)


def decompose(draft: str) -> list[Claim]:
    """Decompose *draft* into atomic Claim objects.

    Steps:
    1. NFKC-normalize (inside _iter_raw_sentences via _nfkc).
    2. Segment into sentences with syntok.
    3. Apply conservative conjunction split on '; ' / ' and ' only when
       both sides carry a verb-like token.
    4. Emit one Claim per sentence with index, text, kind=FACTUAL (placeholder),
       citations=(), numeric_tokens=().

    Pure function — no LLM, no network, no random, no wall-clock.
    """
    if not draft or not draft.strip():
        return []

    claims: list[Claim] = []
    index = 0
    raw_sentences = list(_iter_raw_sentences(draft))
    for position, raw_sentence in enumerate(raw_sentences):
        following = (
            raw_sentences[position + 1] if position + 1 < len(raw_sentences) else ""
        )
        raw_sentence = _propagate_across_semicolon(raw_sentence, following)
        pieces = _conjunction_split(raw_sentence)
        split_from = raw_sentence.strip() if len(pieces) > 1 else ""
        for text in pieces:
            text = text.strip()
            if not text:
                continue
            claims.append(Claim(
                index=index,
                text=text,
                kind=ClaimKind.FACTUAL,
                citations=(),
                numeric_tokens=(),
                split_from=split_from,
            ))
            index += 1
    return claims


# ---------------------------------------------------------------------------
# Claim classification
# ---------------------------------------------------------------------------

# A WELL-FORMED HTML/Markdown comment. Non-greedy and DOTALL so a multi-line
# authoring note is removed as one unit and two separate comments are not merged
# into one span that swallows the prose between them.
_HTML_COMMENT_RE = _re.compile(r"<!--.*?-->", _re.DOTALL)

# Citation pattern: [S1], [S12], [source:some-text]
# S\d+ plus optional letter suffix (OI-CITE-01): `[S1a]` is a citation MARKER
# even though capture never emits letter-suffixed ids — leaving it unmatched
# made the marker invisible (claim read UNCITED and the bracket digit leaked
# into numeric_tokens). Matched, it resolves like any key: absent from the
# store -> the precise UNVERIFIED_CITATION verdict.
_CITATION_RE = _re.compile(r"\[(?:S\d+[a-zA-Z]*|source:[^\]]+)\]")

# One or more citation markers at the very END of a clause, optionally followed
# by terminal punctuation. Anchored with $ on purpose: only a SENTENCE-FINAL
# marker cites the whole sentence, which is what makes propagating it to an
# earlier clause faithful to the author rather than a guess (OI-DEC-01, used by
# _propagate_sentence_citation).
_TRAILING_CITATIONS_RE = _re.compile(
    r"((?:\[(?:S\d+[a-zA-Z]*|source:[^\]]+)\])+)\s*[.!?]*\s*$"
)

# Relational trigger lexicon for argument extraction (ordered longest-first so
# multi-word triggers match before their shorter prefixes; e.g. "caused by"
# before "causes").
_RELATIONAL_TRIGGERS: tuple[str, ...] = (
    "gives rise to",
    "is responsible for",
    "the reason for",
    "results in",
    "because of",
    "caused by",
    "leads to",
    "due to",
    "causes",
    "drives",
)

# NumericToken pattern: optional $, digit cluster with optional suffix
# B2 (D-97): a storage unit (B, KB, MB, GB, KiB, bytes ...) is a UNIT, not a
# magnitude suffix — "16 MB" used to read as "16 M" (sixteen million). Every
# alphabetic suffix must also END the word (`(?![A-Za-z])`), so "200 manual"
# and "0.5 means" no longer borrow a letter as "m".
_BYTE_SUFFIX = r"(?:kilo|mega|giga|tera|peta|exa)?bytes?|[kmgtpe]i?b|(?-i:B)"
# R5 / N8 (red team R46): a SPACE-GROUPED figure ("1 200", SI / ISO 80000
# style; NBSP, thin and narrow-NBSP spaces all fold to " " under NFKC) is ONE
# figure. It used to read as "1" and "200", so a claim of "200 pilots"
# grounded against "1 200 pilots". The grouped form is tried first and is
# strict — a 1-3 digit head, then one or more groups of EXACTLY three digits —
# so "2023 200" (a four-digit head) still reads as two figures.
# CEILING: two separate figures that happen to fit the shape ("on May 5 200
# pilots", a flattened table row "12 450 300") now read as one figure, so an
# honest claim of either part is refused (Error-A, recoverable; never a new
# acceptance, because the merged figure is also marked space-grouped and only
# matches another space-grouped figure — see _SPACE_GROUPED_MARK). Upgrade
# path: read grouping from the source's own convention (does it group
# elsewhere?) rather than from one occurrence.
# The grouped form never touches a word or an identifier joiner on either side
# ("A1 200", "GPT-4 200", "1 200A"): there `_identifier_span` would fold the
# head digit into an identifier and the swallowed "200" would go unchecked —
# a figure main DID check (adversary audit, D-146). Such text falls back to
# main's reading. A "-" or "/" directly after a DIGIT is a range or ratio
# joiner, not an identifier joiner, so "1 200-1 500" and "300/1 200" keep the
# grouped reading (D-149); `_claim_figures` also re-reads any digits an
# identifier span leaves behind, so a grouped token can never hide a figure.
# A trailing comma ends the figure ("a total of 1 200, mostly pilots"); only a
# comma followed by a digit ("1 200,5") breaks the grouped reading (D-149).
_DIGIT_BODY = (r"(?:(?<![\w.:])(?<![^\d]-)(?<![^\d]/)\d{1,3}(?: \d{3})+(?:\.\d+)?"
               r"(?!\w|,\d|\.\d)"
               r"|\d[\d,.]*)")
_NUMERIC_RE = _re.compile(
    r"\$?" + _DIGIT_BODY + r"(?:(?<=\d)\s?(?:%|percent|" + _BYTE_SUFFIX + r"|million|billion|bn|k|m)(?![A-Za-z]))?",
    _re.IGNORECASE,
)

# Relational trigger lexicon (order-independent; checked via search)
_RELATIONAL_RE = _re.compile(
    r"\b(?:causes|caused by|leads to|results in|drives|because of|due to"
    r"|gives rise to|is responsible for|the reason for)\b",
    _re.IGNORECASE,
)

# Absence triggers (B1 / D-97, 2026-10-25). An ABSENCE claim asserts that
# something does not EXIST, or was not FOUND, in some domain. A negated
# predicate about a definite subject ("the regression was not reproduced",
# "the merge deletes no files") is a FACTUAL claim and must reach T1, whose
# negation guard (_negation_polarity_matches) keeps it from grounding against
# an affirmative source. The old trigger (any "no " / "not ") refused 23 of 177
# honest claims as UNVERIFIED_ABSENCE (tests/honest_drafts_v2/FINDINGS.md).
# CEILING: a surface-pattern list of existential / finding shapes; an absence
# phrased outside it ("nobody has ever seen X") classifies FACTUAL and is then
# refused unless a source sentence states the same negation verbatim — so a miss
# costs Error-A, not Error-B. Upgrade path: a parser-based quantifier reading.
_ABSENCE_RE = _re.compile(
    r"^\W*(?:no|none|nothing|nobody|neither)\b"
    r"|\bthere\s+(?:is|are|was|were|exists?|existed|(?:has|have|had)\s+been)"
    r"\s+(?:no|not\s+(?:a|an|any|one))\b"
    r"|\b(?:does|do|did)\s+not\s+exist|\bnever\s+existed\b"
    r"|\bno\s+(?:[\w-]+\s+){0,5}(?:exists?|existed)\b"
    r"|\b(?:find|finds|found|finding|identified|identifies|located|observed"
    r"|detected|uncovered|saw|see|sees)\s+(?:no|none|nothing)\b"
    r"|\b(?:did|does|do|could|can)\s+not\s+(?:find|identify|locate|observe"
    r"|detect|uncover|see)\b|\bfailed\s+to\s+(?:find|identify|locate)\b"
    r"|\bno\s+(?:[\w-]+\s+){0,5}(?:(?:was|were|is|are|has|have|had)\s+"
    r"(?:ever\s+)?(?:been\s+)?)?(?:found|reported|observed|documented"
    r"|recorded|detected|identified)\b"
    r"|\b(?:has|have|had|was|were|is|are)\s+(?:never|not)\s+(?:ever\s+)?"
    r"(?:been\s+)?(?:found|reported|observed|documented|recorded|detected"
    r"|identified)\b"
    r"|\bno\s+(?:evidence|record|mention|trace|sign)\b",
    _re.IGNORECASE,
)

# Attribution triggers
_ATTRIBUTION_RE = _re.compile(
    r"\b(?:according to|per |states that)\b",
    _re.IGNORECASE,
)

# Finite-verb detection: simple heuristic — if the string has at least one
# word that is an auxiliary or ends in a common verb suffix and is ≥4 chars.
_NO_FINITE_VERB_RE = _re.compile(r"^#+\s")  # header pattern sufficient for NON_CLAIM first check

# Pure transition phrases (no claim content)
_TRANSITION_PHRASES: frozenset[str] = frozenset({
    "in summary", "to summarise", "to summarize", "in conclusion",
    "in other words", "for example", "for instance", "that is",
    "in addition", "furthermore", "moreover", "however", "therefore",
    "thus", "hence", "consequently", "as a result", "on the other hand",
})


def _has_finite_verb(text: str) -> bool:
    """Return True if *text* appears to contain a finite verb (rough heuristic).

    Mirrors _has_verb_like_token: capitalized tokens (likely proper nouns) are
    excluded from the suffix rule so that both verb-detection paths share
    identical behaviour.
    """
    tokens = _re.split(r"\s+", text)
    auxiliaries = _AUXILIARIES
    suffixes = _VERB_SUFFIXES
    min_len = _VERB_SUFFIX_MIN_LEN
    for t in tokens:
        t_core = t.rstrip(".,;:!?")
        w_core = t_core.lower()
        if w_core in auxiliaries:
            return True
        # RT4-01 (2026-08-30): the capitalized-token skip is GONE from this
        # path. It was a proper-noun heuristic — reasonable for the CONJUNCTION
        # SPLITTER, where under-splitting is the safe error and _has_verb_like_
        # token still keeps it — but here it decided whether a fragment escapes
        # the scored denominator, and CASE IS ONE BIT PER WORD THAT THE
        # ATTACKER OWNS. "PostgreSQL Fails." had no detectable verb purely
        # because "Fails" was capitalised; Title Case defeated the whole rule.
        # Detection is now case-insensitive, which errs toward calling things
        # claims — the fail-closed direction for a denominator test.
        w_orig = t.lower()
        if len(w_orig) >= min_len and any(w_orig.endswith(s) for s in suffixes):
            return True
    return False


def _heading_fold(tok: str) -> str:
    """*tok* NFKC-normalised, format (Cf) characters removed, look-alike
    letters mapped to Latin and casefolded -- for the refusal-only heading
    tests. Pure; never used to rewrite text.

    CEILING: same fixed look-alike map as _confusable_fold (not full TR39);
    an unmapped look-alike still reads as a label (fail-open). Upgrade path:
    a TR39 skeleton pass."""
    s = "".join(ch for ch in _nfkc(tok) if unicodedata.category(ch) != "Cf")
    return _confusable_fold(s)


def _header_asserts(header_body: str) -> bool:
    """Return True if *header_body* reads as an assertion rather than a label:
    `_header_asserts_main`, or the R40 headline tests (`_header_asserts_r40`),
    each on the heading AND on its comparison copy (`_comparison_view`:
    look-alike letters such as Latin alpha or dotless i mapped, combining
    marks and in-word format characters removed). Every added test can only
    move a heading from NON_CLAIM to scored (D-69). Pure."""
    view = _comparison_view(header_body)
    return (_header_asserts_main(header_body) or _header_asserts_r40(header_body)
            or (view != _nfkc(header_body).casefold()
                and (_header_asserts_main(view) or _header_asserts_r40(view))))


# R40 (RED-TEAM-R37 H14): further headline verbs. Each has no common honest
# plural-noun sense in a label heading. Refusal only (D-69).
# CEILING: "folds", "drops", "defaults", "out", "lies" and a final "-ing"
# ("# Bank Folds", "# Stock Drops", "# Bank Defaults", "# CEO Out", "# CEO
# Lies", "## Revenue Doubling") stay labels (fail-open): "## Training folds",
# "## Packet drops", "## Configuration defaults", "## Sign out", "## Where the
# problem lies" and "## Frequency doubling" are routine honest headings, and
# no structural signal separates them. Upgrade path: a POS tagger on headings.
_R40_HEADLINE_VERBS_S: frozenset[str] = frozenset({
    "stumbles", "falters", "flounders", "crumbles", "nosedives", "capitulates",
    "concedes", "topples", "unravels",
})
# Heading-final predicates after a subject ("## CEO arrest looming", "# Acme
# Under Investigation").
_FINAL_PREDICATE_WORDS: frozenset[str] = frozenset({"looming"})
_UNDER_PREDICATE_NOUNS: frozenset[str] = frozenset({
    "investigation", "probe", "indictment", "arrest", "siege", "fire", "scrutiny",
})
_HEADING_HYPHENS_RE = _re.compile(r"[-\u2010\u2011\u2012\u2013\u2014]")


def _header_asserts_r40(header_body: str) -> bool:
    """R40 (RED-TEAM-R37 H14): True iff *header_body* is a headline in a shape
    `_header_asserts_main` misses: hyphen-joined words split ("# Acme-guilty",
    "# Bank-collapses"), then a listed headline verb or a final predicate
    after a subject, or a final "under <investigation|probe|...>" phrase. The
    whole-heading allow list still exempts (`_heading_allowlisted`). Pure.

    CEILING: lexical. Error-A: hyphen-split "## Guilty-plea process" is scored
    like "## Guilty pleas" (R38 Error-A), and "## Company concedes" like any
    listed-verb label; an unlisted verb or predicate still reads as a label
    (fail-open, see `_R40_HEADLINE_VERBS_S`). Upgrade path: a POS tagger on
    headings."""
    if _heading_allowlisted(header_body):
        return False
    pieces = [_heading_fold(piece)
              for tok in header_body.split()
              for piece in _HEADING_HYPHENS_RE.split(tok.strip(".,;:!?\"'()[]{}"))]
    pieces = [w for w in pieces if w]
    words = [w for w in pieces if w not in _STOP_WORDS]
    if _predicate_heading_word(" ".join(pieces)):
        return True
    if len(words) < 2:
        return False
    if ((words[-1] in _R40_HEADLINE_VERBS_S or words[-1] in _HEADLINE_VERBS_S)
            and not all(_is_heading_premodifier(w) for w in words[:-1])):
        return True
    if words[-1] in _FINAL_PREDICATE_WORDS:
        return True
    if len(words) > 2 and words[-2] == "under" and words[-1] in _UNDER_PREDICATE_NOUNS:
        return True
    return False


def _header_asserts_main(header_body: str) -> bool:
    """Return True if *header_body* reads as an assertion rather than a label.

    An auxiliary anywhere, or a verb-like token that is not the final content
    token. See the discussion in ``_is_non_claim``. Pure function.
    """
    raw = [tok for tok in header_body.split() if tok.strip(".,;:!?\"'()[]{}")]
    content = [
        tok for tok in raw
        if tok.strip(".,;:!?\"'()[]{}").casefold() not in _STOP_WORDS
    ]
    if not content:
        return False
    for tok in raw:
        if tok.rstrip(".,;:!?").lower() in _AUXILIARIES:
            return True
    # R5-04 (2026-08-30): the suffix test ran on RAW tokens, so a trailing comma
    # made "Corrupts," not end in "s" and "### PostgreSQL Corrupts, Data"
    # escaped while the unpunctuated form was caught. Strip punctuation first —
    # the same normalisation every other token test in this module performs.
    for tok in content[:-1] if len(content) > 1 else []:
        w = tok.strip(".,;:!?\"'()[]{}").lower()
        if len(w) >= _VERB_SUFFIX_MIN_LEN and any(w.endswith(s) for s in _VERB_SUFFIXES):
            return True
    # OI-MOAT-19 (RUN-2026-11-04): a verbless or verb-final heading that
    # PREDICATES ("# Record profits", "# Fraud widespread", "# Acme fraud
    # confirmed") was a label above, so a fabricated headline over one cited
    # true sentence certified PASS. Refusal only (D-69): both tests below can
    # only move a heading from NON_CLAIM to scored.
    #   (a) a final "-ed" participle after a subject ("Fraud confirmed",
    #       "Bank Collapsed"); a one-word heading ("## Related") stays a label.
    #   (b) a claim-bearing evaluative word anywhere ("record", "widespread").
    # CEILING: lexical. Error-A: label headings ending in a participle
    # ("# Lessons learned", "# Rainfall, reworded") are scored UNCITED.
    # Fail-open: a predicating heading with neither signal ("# Profits
    # doubling" is caught by the -ing rule, but "# Huge-ish margins" or a
    # verb-final "-s" such as "### PostgreSQL Fails" is not — plural nouns
    # end the same way). Upgrade path: a POS tagger on headings.
    # R34-04: both tests run on a FOLDED copy (NFKC, format characters such as
    # U+200B removed, look-alike letters mapped) so "# Bank collaps\u0435d" or
    # "# Record profits\u200b" cannot dodge them. The heading text is never
    # rewritten; the fold only feeds these refusal-only tests (D-69).
    words = [_heading_fold(tok.strip(".,;:!?\"'()[]{}")) for tok in content]
    words = [w for w in words if w]
    if _heading_allowlisted(header_body):
        return False
    if len(words) > 1 and len(words[-1]) >= _VERB_SUFFIX_MIN_LEN + 1 and words[-1].endswith("ed"):
        return True
    if any(w in _CLAIM_BEARING_HEADING_WORDS for w in words):
        return True
    if _predicate_heading_word(header_body):
        return True
    # R36 hole c: a verb-final "-s" headline ("# Bank Collapses", "## Revenue
    # doubles", "### PostgreSQL Fails"). The suffix alone cannot separate it
    # from a plural-noun label ("# Index types", "# Rainfall points"), so only
    # listed headline verbs count, and only after a subject.
    # R38 (RED-TEAM-R37 Error-A): when EVERY word before the "-s" word is a
    # `_HEADING_PREMODIFIERS` word ("## Recent arrests", "## 3 crashes"),
    # none of them can be its subject, so the "-s" word is a plural noun.
    # Positional, not lexical on the verb: the attack needs a subject there
    # ("## Acme recent collapses" is still scored).
    # CEILING: noun-noun labels ("## Price rises", "## Server crashes",
    # "## Police raids", "## Account bans", "## Insider buys", "## Price
    # jumps", "## Market crashes") and verb labels ("## Hospital admits",
    # "## Compiler warns") keep the R36 refusal (Error-A, disclosed): a
    # noun subject before a listed verb has the same shape as "## Revenue
    # doubles" / "# Bank Collapses", and capitalisation is author-set, so no
    # structural signal separates them. Upgrade path: a POS tagger on headings.
    if (len(words) > 1 and words[-1] in _HEADLINE_VERBS_S
            and not all(_is_heading_premodifier(w) for w in words[:-1])):
        return True
    return False


# R38: words that cannot be the SUBJECT of a following headline verb, so a
# listed "-s" word after ONLY such words is a plural noun ("## Recent arrests", "## Two
# raids"). Refusal-narrowing only for `_HEADLINE_VERBS_S`, which main 83a5cb9
# did not have, so no heading main refuses becomes NON_CLAIM. Words that are
# also nouns or surnames ("major", "key", "top", "total") are left out.
_HEADING_PREMODIFIERS: frozenset[str] = frozenset({
    "recent", "latest", "new", "previous", "past", "frequent", "repeated",
    "multiple", "several", "many", "few", "fewer", "more", "most", "some",
    "common", "rare", "notable", "annual", "monthly", "weekly", "daily",
    "quarterly", "nightly", "random", "unexpected", "planned", "unplanned",
    "possible", "potential", "known", "reported", "recorded", "sudden",
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "dozen", "dozens",
})


def _is_heading_premodifier(word: str) -> bool:
    """True iff folded *word* is a closed-class pre-modifier or a numeral. Pure."""
    return word in _HEADING_PREMODIFIERS or (bool(word) and word.isdigit())


# R36 hole c: predicate words of a verbless claim heading ("# Acme guilty",
# "# Fraud everywhere", "## CEO arrest imminent"). Moved out of
# `_CLAIM_BEARING_HEADING_WORDS` by R38 so they can be POSITIONAL: they are
# new since main 83a5cb9, so narrowing them cannot pass a heading main refuses.
_PREDICATE_HEADING_WORDS: frozenset[str] = frozenset({
    "guilty", "culpable", "complicit", "everywhere", "imminent", "inevitable",
    "doomed", "rigged", "bust",
})
_HEADING_COORDINATORS: frozenset[str] = frozenset({"and", "or", "&", "vs", "versus", "nor"})


def _predicate_heading_word(header_body: str) -> bool:
    """True iff a `_PREDICATE_HEADING_WORDS` member in *header_body* has a
    subject: the heading has more than one word and is not a bare two-word
    coordination ending in the predicate word ("## Boom and bust"). A one-word
    heading ("## Everywhere") predicates nothing, as with the "-ed" rule. Pure.

    CEILING: R38 restores only subjectless shapes. A predicate word used
    ATTRIBUTIVELY in first position ("## Guilty pleas", "## Imminent
    deadlines") is still scored UNCITED (Error-A, disclosed): it has the same
    shape as the claim-bearing "# Rigged election", and no structural signal
    separates the two. Upgrade path: a POS tagger / phrase lexicon on headings.
    """
    raw = [_heading_fold(tok.strip(".,;:!?\"'()[]{}")) for tok in header_body.split()]
    raw = [w for w in raw if w]
    if len(raw) < 2 or not any(w in _PREDICATE_HEADING_WORDS for w in raw):
        return False
    if (len(raw) == 3 and raw[1] in _HEADING_COORDINATORS
            and raw[2] in _PREDICATE_HEADING_WORDS
            and raw[0] not in _PREDICATE_HEADING_WORDS):
        return False
    return True


# R36 hole c (2026-11-14): third-person "-s" verbs that make a verb-final
# heading a claim. Drives refusals only (D-69): a missing verb leaves today's
# NON_CLAIM, never a pass. Words whose plural-noun sense is common in honest
# label headings are deliberately left out ("misses" as in "Cache misses",
# "leaks", "spikes", "wins", "defaults", "breaks", "falls", "drops", "files",
# "charges", "fires", "lies", "folds", "points", "notes", "changes").
# CEILING: lexical. Fail-open: an unlisted headline verb ("# Bank Folds";
# R40 lists "stumbles" and a few more in `_R40_HEADLINE_VERBS_S`) stays a
# label. Error-A: a listed word used as a plural noun ("## Bank
# collapses" as a list of collapses) is scored UNCITED. Upgrade path: a POS
# tagger on headings (as the OI-MOAT-19 CEILING above).
_HEADLINE_VERBS_S: frozenset[str] = frozenset({
    "collapses", "fails", "doubles", "triples", "quadruples", "halves",
    "crashes", "surges", "soars", "plunges", "plummets", "slumps", "tumbles",
    "sinks", "skyrockets", "rockets", "jumps", "rises", "climbs", "shrinks",
    "loses", "beats", "quits", "resigns", "dies", "sues", "admits", "confirms",
    "denies", "warns", "slashes", "halts", "bans", "kills", "explodes",
    "implodes", "acquires", "buys", "shuts", "vanishes", "cheats", "steals",
    "arrests", "convicts", "indicts", "raids", "seizes", "goes",
})


# D-104 / R35-01 (RUN-2026-11-04b): honest label headings exempt from the two
# OI-MOAT-19 tests, matched as the WHOLE heading after the fold (NFKC, Cf
# characters removed, look-alikes mapped, casefolded, spaces collapsed,
# trailing punctuation stripped). The exemption only skips tests that main
# 41a7e2e did not have, so no input passes here that 41a7e2e refuses.
# CEILING: exact whole-heading allow list. Breaks when an honest label heading
# not listed here is refused (Error-A, scored UNCITED), or when a fabricated
# report reuses a listed heading verbatim ("## Work completed"). The list grows
# only by explicit review; a heading must match whole, never by pattern
# (R35-01: pattern rules re-opened "# Record of fraud", "# Scandal notes").
# Upgrade path: a POS tagger / parser reading of headings.
_HEADING_ALLOWLIST: frozenset[str] = frozenset({
    "record of decisions",
    "track record",
    "widespread adoption notes",
    "historic overview",
    "dramatic irony",
    "huge pages",
    "collapse sections",
    "work completed",
    "what this record cannot tell you",
    "what changed",
    "the moat: mechanical, not model-judged",
})


def _heading_allowlisted(header_body: str) -> bool:
    """True when the folded whole *header_body* is in _HEADING_ALLOWLIST. Pure."""
    folded = " ".join(_heading_fold(header_body).split()).rstrip(".,;:!?\"'()[]{} ")
    return folded in _HEADING_ALLOWLIST


# OI-MOAT-19: evaluative words that make a verbless heading a claim. Drives
# refusals only (D-69): a missing word leaves today's NON_CLAIM, never a pass.
_CLAIM_BEARING_HEADING_WORDS: frozenset[str] = frozenset({
    "record", "widespread", "rampant", "rife", "endemic", "unprecedented",
    "massive", "huge", "soaring", "skyrocketing", "plummeting", "plunging",
    "catastrophic", "devastating", "historic", "staggering", "dramatic",
    "collapse", "scandal", "bankrupt", "insolvent", "fraudulent", "illegal",
    # R36 predicate words ("guilty", "imminent", ...) live in
    # `_PREDICATE_HEADING_WORDS` since R38 (positional test).
})


def _is_non_claim(text: str) -> bool:
    """Return True if *text* is a header, pure transition, or a verbless fragment
    carrying NO verifiable content.

    MOAT-SAFE rule (anti-gaming): a verbless sentence that carries a numeric token
    or a citation marker is real, verifiable claim content — it MUST NOT be
    excluded as NON_CLAIM, or a draft of purely verbless fabricated claims (e.g.
    "A 99% market share for our product [S9].") would shrink the denominator to
    zero and post a vacuous PASS. NON_CLAIM stays reserved for headers, pure
    transitions, and verbless fragments with no numeric/citation content. When
    unsure, classify as a real claim — over-scoring is safe; silently excluding a
    fabricated claim is the failure.
    """
    # ZERO content words -> NON_CLAIM (OI-DEC-06). Markdown furniture reached
    # this function and was scored: "---", "***", "|---|---|" all classified
    # FACTUAL and were flagged UNGROUNDED against the store.
    #
    # Note the rule is ZERO, not "few". Round 3 killed a ">= 6 content tokens"
    # floor by writing a five-token fabrication, and round 4 killed its
    # capitalisation-based replacement with the Shift key — any positive
    # threshold is a line the author can step under while still asserting
    # something. Zero is not that kind of line: a span with no content words has
    # no subject and no predicate, so there is nothing to assert and nothing to
    # smuggle. It is a property of the span, not a budget to spend up to.
    #
    # Numerics and citations are checked FIRST and override, so "99% [S9]" —
    # which has no content WORDS but plenty of verifiable content — stays a
    # scored claim.
    # OI-MOAT-32 (round 7): the comment above says citations are checked FIRST
    # and override — but the code only checked numerics, and _strip_citations
    # runs BEFORE the test, so the marker it was supposed to notice had already
    # been removed. "It is not [S1]." left the denominator entirely. A gap
    # between a docstring's guarantee and its code is worse than a missing
    # guarantee: the next reader builds on something that is not there.
    if _CITATION_RE.search(text):
        return False
    body = _strip_citations(text)
    # R7 (W2C report, "registered, still open"): a span of stop words only is
    # NOT empty when it negates or compares — "That is not so." retracts the
    # neighbouring claim and "We had more than that." asserts a quantity; each
    # left the denominator and a lone grounded claim certified PASS 100.0.
    # Such a span is kept as a claim (it is then UNCITED/UNGROUNDED). This list
    # drives a REFUSAL (D-69): a missing member leaves today's behaviour, it
    # never licenses an acceptance. Fail-closed.
    # CEILING: only the stop-word negators/comparators are listed (others are
    # already content words); a stop-word-only span that asserts by some other
    # means ("So it was.") stays NON_CLAIM. Upgrade path: a parser reading.
    body_tokens = _tokenize(body)
    if (not _NUMERIC_RE.search(body) and not _content_words(body_tokens)
            and not any(t.casefold() in _STOPWORD_NEGATORS_COMPARATORS for t in body_tokens)):
        return True

    # Header ('#'-prefixed): a heading that carries a citation marker or a numeric
    # token is real, verifiable claim content and MUST NOT be excluded — otherwise
    # a fabricated claim hides behind '# ...' and vanishes from the denominator
    # (a false PASS). This is the IDENTICAL moat-safe rule the verbless-fragment
    # guard below applies; the Phase-1a fix installed it there but not here, so
    # header-wrapped fabrications reached PASS. A heading with no such content is a
    # genuine heading → NON_CLAIM.
    header_match = _NO_FINITE_VERB_RE.match(text)
    if header_match:
        header_body = text[header_match.end():]
        has_citation = bool(_CITATION_RE.search(header_body))
        # Numeric content on the citation-stripped body so bracket digits (e.g.
        # [S9] → '9') do not count as numeric content.
        has_numeric = bool(_NUMERIC_RE.search(_CITATION_RE.sub("", header_body)))
        if has_citation or has_numeric:
            return False
        # RT3-02 (2026-08-30): this branch used to return True here, so ANY
        # header without a numeric or citation left the scored denominator no
        # matter what it asserted — "### Redis silently drops writes above ten
        # thousand concurrent clients" was NON_CLAIM and rode inside a PASS.
        # A heading that PREDICATES something is an assertion wearing a
        # heading's clothes, and must be scored.
        #
        # Headers need their own verb test (RT4-01 follow-through). The body
        # rule is now case-insensitive, and applied to headers it scores
        # "## Results" — the suffix heuristic cannot tell a plural noun from a
        # third-person verb, and an ordinary heading blocking PASS on every
        # document is an Error-A cost that would get the tool switched off,
        # which is its own kind of moat failure.
        #
        # The positional signal separates them without a count and without
        # relying on case: an English HEADING ends in its head noun
        # ("Results", "Key Findings"), while an ASSERTION puts its verb
        # medially and continues ("Redis LOSES Data"). So a header is scored
        # when it carries a verb-like token that is not its final content
        # token. Auxiliaries count wherever they appear.
        #
        # KNOWN RESIDUE, recorded not hidden: a verb-FINAL header
        # ("### PostgreSQL Fails") still reads structural. Tracked as
        # OI-MOAT-19 with a strict-xfail tripwire — the honest mechanism this
        # repo uses for a hole it has not closed, rather than a silent gap.
        return not _header_asserts(header_body)
    # Pure transition: strip citations, lowercase, and check against transition set
    stripped = _CITATION_RE.sub("", text).strip().rstrip(".,;:!?").lower()
    if stripped in _TRANSITION_PHRASES:
        return True
    # Verbless fragment: NON_CLAIM only if it carries no verifiable content.
    # A numeric token or a citation marker is verifiable content → real claim.
    if not _has_finite_verb(text):
        has_citation = bool(_CITATION_RE.search(text))
        # Numeric content is detected on the citation-stripped text so that bracket
        # digits (e.g. [S9] → '9') do not count as numeric content.
        has_numeric = bool(_NUMERIC_RE.search(_CITATION_RE.sub("", text)))
        if has_citation or has_numeric:
            return False
        # OI-MOAT-07, hardened after RT3-01 (2026-08-30). "No finite verb" is
        # a gameable proxy for structure, and so was the >=6-content-token
        # floor that first replaced it: the attacker simply writes a shorter
        # fabrication ("PostgreSQL: unrecoverable corruption under load." — 5
        # content tokens, gate PASS 100.0). ANY count is a dial the attacker
        # owns, so the count is gone.
        #
        # The structural test that is NOT a dial: a label or list NAMES things;
        # an assertion PREDICATES something about them. A verbless fragment
        # whose content words are all proper nouns is a name list ("Redis
        # Postgres MongoDB"); one that introduces lower-case descriptive
        # content is predicating ("PostgreSQL: unrecoverable corruption") and
        # is scored. The attacker cannot shorten their way out — a fabrication
        # must say something about its subject, and saying it requires exactly
        # the descriptive tokens this test looks for.
        #
        # Error-A cost, accepted deliberately: a bare non-header section label
        # written in sentence case ("Results and discussion" with no '#') is
        # now scored → UNCITED → blocks PASS. That is recoverable (add the
        # '#', or cite it); a smuggled fabrication is not.
        # RT4-01 (2026-08-30): the "all content words are proper nouns" test is
        # GONE. It was the right IDEA — a list names, an assertion predicates —
        # but implemented with str.isupper(), i.e. keyed on case, which the
        # attacker sets freely: "PostgreSQL: Catastrophic Data Loss." satisfied
        # it exactly. Two rounds running, a test that keyed on a surface
        # property the author controls was defeated by setting that property.
        #
        # With verb detection now case-insensitive above, a genuinely verbless
        # fragment carrying content is rare and is SCORED. NON_CLAIM is reduced
        # to what document furniture actually is: markdown headers with no
        # assertion (handled above), pure transition phrases (above), and
        # fragments with no content words at all.
        #
        # Accepted Error-A, stated plainly: a bare name-list line ("Redis
        # Postgres MongoDB") is now scored -> UNCITED -> blocks PASS. That is
        # recoverable by citing or removing the line; a smuggled fabrication is
        # not recoverable at all.
        content_tokens = [
            tok for tok in _CITATION_RE.sub("", text).split()
            if tok.strip(".,;:!?\"'()[]{}") and
            tok.strip(".,;:!?\"'()[]{}").casefold() not in _STOP_WORDS
        ]
        return not content_tokens
    return False


def classify(claim: Claim) -> Claim:
    """Return a new Claim with kind, citations, and numeric_tokens populated.

    Classification order (first match wins):
      NON_CLAIM → RELATIONAL → ABSENCE → NUMERIC → ATTRIBUTION → FACTUAL

    Hedging (likely/probably/it is believed) does NOT exempt a numeric or
    factual core.

    Pure function — returns a new frozen Claim; never mutates the input.
    NFKC normalization is applied before every regex gate.
    """
    text = _nfkc(claim.text)

    # --- Extract citations (from original normalized text) ---
    citations: tuple[str, ...] = tuple(_CITATION_RE.findall(text))

    # --- Extract numeric tokens from citation-stripped scratch copy ---
    # This prevents bracket digits like [S3] → '3' from leaking into numeric_tokens.
    _text_for_numeric = _CITATION_RE.sub("", text)
    # Strip a single trailing period from each token (sentence-boundary artifact).
    # Preserves $4M, 25%, $4,000,000 unchanged since they don't end with '.'.
    # OI-NUM-02: rstrip the token. _NUMERIC_RE's optional `\s?` exists so
    # "$4 million" stays one token, but with no suffix present it also eats a
    # trailing space, yielding "5000000 ". That token is then substring-matched
    # against the source window (t2's numeric-presence gate), where it cannot
    # match a number ending a sentence — a false alarm on a real claim.
    # rstrip only touches the tail, so "$4 million"'s internal space survives.
    numeric_tokens: tuple[str, ...] = _claim_figures(_text_for_numeric)

    # --- Ordered classification cascade ---
    if _is_non_claim(text):
        kind = ClaimKind.NON_CLAIM
    elif _RELATIONAL_RE.search(text):
        kind = ClaimKind.RELATIONAL
    elif _ABSENCE_RE.search(_expand_negation_contractions(_CITATION_RE.sub("", text))):
        kind = ClaimKind.ABSENCE
    elif numeric_tokens:
        kind = ClaimKind.NUMERIC
    elif _ATTRIBUTION_RE.search(text):
        kind = ClaimKind.ATTRIBUTION
    else:
        kind = ClaimKind.FACTUAL

    return Claim(
        index=claim.index,
        text=claim.text,  # preserve original (pre-normalization) text
        kind=kind,
        citations=citations,
        numeric_tokens=numeric_tokens,
        split_from=claim.split_from,
    )


# ---------------------------------------------------------------------------
# T1 — Verbatim grounding tier
# ---------------------------------------------------------------------------

# OI-MOAT-25 (J-20). The tokenizer is \w+, which treats an apostrophe as a
# separator: "isn't" -> ["isn", "t"]. Neither piece is "not", so a NEGATION
# expressed as a contraction is destroyed before any rule can read it — and two
# rules depend on reading it. _span_is_hedged looks for "not" among the tokens
# before a mined span, and _ABSENCE_NEGATION_RE looks for it in claim and source
# text. Round 7 turned that into a one-character evasion of the quote-mining
# guard:
#
#     source "It is not true that the cache loses data on restart."  -> FAIL
#     source "It isn't true that the cache loses data on restart."   -> PASS, 100.0
#
# ONE RULE, NOT A TOKEN LIST. Every contracted negation in English is the suffix
# "n't", so expanding the suffix covers isn't / doesn't / haven't / didn't /
# won't / can't / shouldn't / mustn't and any other, including ones nobody
# enumerated. A list of contracted forms would be a blacklist over a class the
# author draws from, which is the shape of rule this project has now watched
# fail five times.
#
# BOTH APOSTROPHES. NFKC does NOT fold U+2019 (') to U+0027 ('), so a curly
# apostrophe would walk straight through a straight-quote-only rule — the same
# surface-property evasion one layer down. Both are matched explicitly.
#
# The irregulars are deliberately NOT special-cased: "can't" expands to "ca not"
# and "won't" to "wo not", which are not English but ARE symmetric — claim and
# source pass through the same function, so matching is unaffected and the "not"
# that the guards need is present. This function serves MATCHING only; the text
# shown to the author comes from _reconstruct_sentence, which has its own
# separate fidelity defect (it renders "doesn't" as "doesnot") that is
# PASS-enabling and remains Sai's call.
_NEGATION_CONTRACTION_RE = _re.compile(r"n['’]t\b", _re.IGNORECASE)


def _expand_negation_contractions(text: str) -> str:
    """Return *text* with the "n't" suffix expanded to " not".

    Pure function — returns a new string, mutates nothing.
    """
    # R27-01b (round 27): "cannot" is one word and was invisible to every
    # negation guard (polarity, limiter, factivity). Expanded here, once, so all
    # of them see it — the same place "n't" is already expanded.
    text = _re.sub(r"\bcannot\b", "can not", text, flags=_re.IGNORECASE)
    return _NEGATION_CONTRACTION_RE.sub(" not", text)


def _tokenize(text: str) -> list[str]:
    r"""Return NFKC-casefolded word tokens from *text*, negations expanded.

    Tokenizer: re.findall(r"\w+", ...) on NFKC + casefold, after expanding
    contracted negations (OI-MOAT-25) so that "isn't" yields ["is", "not"]
    rather than ["isn", "t"].
    Pure function.
    """
    return _re.findall(r"\w+",
                       _expand_negation_contractions(_nfkc(text)).casefold())


def _strip_citations(text: str) -> str:
    """Remove citation markers (e.g. [S1], [S12], [source:...]) from *text*.

    Used before tokenizing claim text so that citation tokens do not pollute
    span matching or F1 computation.

    The whitespace left behind is collapsed (OI-DEC-06). Removing the marker
    from "the guarantee was invoked [S3]." used to yield "the guarantee was
    invoked ." — a space the writer never typed, in front of their own full
    stop. No verdict depends on it (the tokenizer discards whitespace), but the
    report quotes claim text back to the user, and text they did not write is
    corrosive in the one artifact whose entire job is fidelity to what they
    wrote.
    """
    stripped = _CITATION_RE.sub("", text)
    stripped = _re.sub(r"\s+([.,;:!?])", r"\1", stripped)
    return _re.sub(r"[ \t]{2,}", " ", stripped)


# Tokens that make the text AFTER them someone else's assertion, or a denial of
# it, rather than the source speaking in its own voice. Used ONLY by the
# exact-containment path (OI-T2-01): lowering T1's length floor to zero means a
# short span can be lifted out of "critics claim X" or "it is not true that X"
# and re-published as X, so containment is refused when one of these governs the
# span. Set membership on the tokens immediately preceding the span — a
# deliberately blunt, deterministic test, not an attempt at parsing.
_SPAN_HEDGE_TOKENS: frozenset[str] = frozenset({
    # attribution — the source reports that SOMEONE ELSE said this
    "claim", "claims", "claimed", "claiming", "alleges", "alleged", "allege",
    "allegedly", "asserts", "asserted", "argues", "argued", "contends",
    "contended", "purports", "purported", "purportedly", "suggests",
    "suggested", "reportedly", "rumored", "rumoured", "supposedly", "says",
    "said", "believes", "believed", "according", "per",
    # denial / falsity — the source says this is NOT so
    "not", "no", "never", "untrue", "false", "falsely", "incorrectly",
    "wrongly", "denies", "denied", "denying", "disputes", "disputed",
    "refutes", "refuted", "myth", "myths", "misconception", "misconceptions", "contrary", "without",
    # conditionals / hypotheticals — the source is not asserting this
    "if", "unless", "whether", "would", "could", "might", "hypothetically",
    "suppose", "supposing", "assume", "assuming",
})

# How many source tokens before the span are inspected for a hedge. Five covers
# "it is not true that X", "according to the vendor, X" and "critics have long
# claimed X" without reaching back into an unrelated preceding clause.
_SPAN_HEDGE_LOOKBACK: int = 5


def _span_hedge_hits(source_tokens: list[str], start: int) -> tuple[str, ...]:
    """The `_SPAN_HEDGE_TOKENS` among the up-to-`_SPAN_HEDGE_LOOKBACK` tokens
    before the span at *start*, in source order. `_span_is_hedged` is True
    exactly when this is non-empty; the report quotes these words
    (REASONS-FOR-REFUSAL). Pure."""
    window = source_tokens[max(0, start - _SPAN_HEDGE_LOOKBACK):start]
    return tuple(tok for tok in window if tok in _SPAN_HEDGE_TOKENS)


def _span_is_hedged(source_tokens: list[str], start: int) -> bool:
    """Return True iff the span at *start* sits under an attribution or denial.

    Looks at the up-to-_SPAN_HEDGE_LOOKBACK tokens immediately preceding the
    span. A hit means the source is reporting or denying the statement rather
    than making it, so quoting the span alone misrepresents the source.

    Fail-closed by construction: an ambiguous or unparseable context is one
    where a hedge token happens to be nearby, and that returns True (refuse),
    never False. Pure function.
    """
    return bool(_span_hedge_hits(source_tokens, start))


# --- OI-MOAT-27 / J-19: factivity, not a longer blacklist -------------------
#
# Round 7 defeated _SPAN_HEDGE_TOKENS five ways: a hedge beyond the 5-token
# window, an unlisted reporting verb, a Cyrillic confusable, a structural hedge,
# and a hedge AFTER the span. The reviewer's diagnosis of WHY is the part worth
# keeping: every rule that has failed in this project was a BLACKLIST over a
# class the attacker draws from. Length, capitalisation, a noun's final letter,
# an apostrophe, one keystroke of punctuation — and a list of reporting verbs.
# The defect is not surface properties. It is putting the attacker on the
# enumerating side of the rule.
#
# Factivity inverts that. A factive verb PRESUPPOSES its complement:
#
#     "X has shown that P"   entails P      -- factive      -> may ground
#     "X argued that P"      does not       -- non-factive  -> refuse
#
# and crucially it is a WHITELIST, so an unlisted verb refuses. `maintain`,
# `posit`, `insist`, `hold` all refuse without ever being enumerated. It also
# satisfies CLAUDE.md's actual requirement — a property the attacker cannot set
# without giving up the attack — because to ground a mined span he must find a
# source whose verb asserts the claim, and at that point grounding it is
# CORRECT. The gate certifies source-support, not truth.
#
# The decisive control, from the solo gate: swap the subjects and the
# endorsement follows the VERB, not who is speaking.
#
#     REFUSE   Critics have argued ...         that Redis loses data on restart
#     GROUND   Our own benchmark has shown ... that Redis loses data on restart
#     GROUND   Critics have shown ...          that Redis loses data on restart
#     REFUSE   Our own benchmark has argued ... that Redis loses data on restart
#
# SCOPE, STATED HONESTLY. This closes the `that`-COMPLEMENT family only. A
# zero-complementizer complement ("The vendor claims the array rebuilds ...")
# and a retraction AFTER the span ("..., which is simply not the case") are
# different mechanisms and stay open and tripwired. Claiming this closes
# OI-MOAT-27 entirely would repeat the narrowing the solo gate caught.
#
# NEGATION IS A REQUIRED CONJUNCT, and it is why J-20 had to land first:
# "Critics haven't shown that P" is a NEGATED factive, and before the tokenizer
# repair "haven't" tokenized to ["haven","t"] and the negation was invisible.
# Neither fix is sufficient alone.
_COMPLEMENTIZERS: frozenset[str] = frozenset({"that"})

# Determiners that may sit between a complementizer and the start of a matched
# span ("... that THE Redis cache ..."). A CLOSED function-word class on
# purpose: unlike a token count or a capitalisation, an author cannot pad this
# to escape the guard without changing the sentence a reader sees.
_SPAN_LEADING_DETERMINERS: frozenset[str] = frozenset({
    "the", "a", "an", "this", "these", "those", "its", "their", "his", "her",
    "our", "my", "your", "such", "said",
})

_FACTIVE_VERBS: frozenset[str] = frozenset({
    "show", "shows", "showed", "shown",
    "demonstrate", "demonstrates", "demonstrated",
    "prove", "proves", "proved", "proven",
    "establish", "establishes", "established",
    "reveal", "reveals", "revealed",
    "confirm", "confirms", "confirmed",
    "find", "finds", "found",
    "discover", "discovers", "discovered",
    "observe", "observes", "observed",
    "measure", "measures", "measured",
    "verify", "verifies", "verified",
    "document", "documents", "documented",
    # J-22, ratified by Sai 2026-10-01 (D-51 ruling 4). PASS-ENABLING, so it was
    # his call, not mine.
    #
    # The argument that decided it was CONSISTENCY, not taste: `find/finds/found`
    # is already above, and "Smith found that P" carries exactly the same
    # attribution ambiguity as "Smith concluded that P". Excluding `conclude`
    # while including `find` was an inconsistency, not a caution. `indicate` is
    # safer still — its subject is typically the evidence ("the data indicates").
    #
    # `report*` is DELIBERATELY ABSENT and must stay absent. Its canonical
    # subject is a PUBLICATION relaying someone else's claim: "The blog reported
    # that P" does not assert P. Admitting it would make attribution
    # indistinguishable from assertion, which is the confusion rounds 3-8 kept
    # exploiting. A test pins that negative.
    #
    # CEILING: this whitelist is SUBJECT-BLIND. The real distinction is who the
    # verb's subject is, not which verb it is, so "Critics concluded that P" is
    # the next attack on this surface.
    "conclude", "concludes", "concluded",
    "indicate", "indicates", "indicated",
})

_NEGATION_TOKENS: frozenset[str] = frozenset({
    "not", "no", "never", "nor", "neither", "without",
})


def _span_under_nonfactive_complement(
    source_tokens: list[str], start: int
) -> bool:
    """Return True iff the span at *start* is a complement the source does not assert.

    The span is treated as a complement clause when a complementizer ("that")
    sits immediately before it. The governing predicate is then whatever verb
    precedes the complementizer, and the span may ground only if that verb is
    factive AND is not negated.

    Fail-closed at every branch:

    * complementizer present, NO factive verb before it  -> True (refuse).
      This is the whitelist's whole point — an unlisted verb refuses.
    * complementizer present, factive verb, but negated  -> True (refuse).
    * no complementizer                                  -> False here, and the
      blacklist in _span_is_hedged still applies. This function only ADDS
      refusals; it never grants a grounding the old rule denied.

    Pure function.
    """
    # R8A-01 follow-on (round 8, 2026-09-12): the complementizer is rarely
    # the token IMMEDIATELY before the span. On the contiguous-span path the
    # window is anchored to the claim's first CONTENT word, so "that the
    # Redis cache ..." puts a determiner between "that" and the span start and
    # the guard silently declined to fire — "A blogger speculated that the
    # <13-token span>" grounded. Skip leading DETERMINERS only (a closed
    # function-word class), never content words: a determiner cannot be added
    # or removed without changing the sentence a reader sees, so this is not a
    # surface the author can use to switch the rule off.
    cursor = start
    while cursor > 0 and source_tokens[cursor - 1] in _SPAN_LEADING_DETERMINERS:
        cursor -= 1
    if cursor == 0 or source_tokens[cursor - 1] not in _COMPLEMENTIZERS:
        return False
    prefix = source_tokens[:cursor - 1]
    if not prefix:
        return True
    if any(tok in _NEGATION_TOKENS for tok in prefix):
        return True
    return not any(tok in _FACTIVE_VERBS for tok in prefix)


def _claim_contained_verbatim(
    claim_tokens: list[str], sources: list[RetrievedSource]
) -> bool:
    """Return True iff the claim's ENTIRE token sequence is a contiguous,
    un-hedged span of some source (OI-T2-01, ADR-006).

    Why this is sound where a length floor is not. T1's ≥8-token floor exists
    so a short, high-frequency fragment cannot be assembled out of a source's
    vocabulary. But when the span IS the whole claim, there is no residual to
    assemble and no ratio to game: the source contains the claim, character for
    character, in order. An attacker cannot fabricate by exact quotation —
    doing so means giving up the fabrication.

    This became load-bearing when T2 was demoted. 31 of the 52 calibration
    claims are shorter than 8 content tokens, so without this path a claim
    quoted word-for-word from its source reads UNGROUNDED — which the gate's
    own end-to-end fixture did ("Redis handles 100K ops per second", 6 tokens).

    The one thing exact containment CAN do that a long span cannot is
    quote-mining: lifting "Redis is slow" out of "Critics claim Redis is slow,
    but our benchmark disagrees." _span_is_hedged is the guard, and it is the
    reason this is not simply `min_quote_len=0`.

    Pure function.
    """
    if not claim_tokens:
        return False
    width = len(claim_tokens)
    for source in sources:
        source_tokens = _tokenize(source.text)
        for start in range(len(source_tokens) - width + 1):
            if source_tokens[start:start + width] != claim_tokens:
                continue
            if (_span_is_hedged(source_tokens, start)
                    or _span_under_nonfactive_complement(source_tokens, start)):
                continue
            # B1: some sentence unit holding the span must negate exactly
            # what the claim negates (a negator outside the span, beyond the
            # hedge lookback, otherwise goes unseen).
            if _contained_with_matching_polarity(claim_tokens, source.text):
                return True
    return False


def _contained_with_matching_polarity(
    claim_tokens: list[str], source_text: str
) -> bool:
    """True iff one sentence unit of *source_text* contains *claim_tokens*
    contiguously and passes _negation_polarity_matches. Pure."""
    width = len(claim_tokens)
    for unit in _denial_units(source_text):
        toks = list(unit.main.tokens)
        starts = [i for i in range(len(toks) - width + 1)
                  if toks[i:i + width] == claim_tokens]
        if not starts:
            continue
        # H1: a denial before the span or a back-referring denial after it.
        # R40: or a falsity statement after it in the same sentence, or a
        # denial the comparison copy reveals (`_match_denied`).
        if all(_match_denied(unit, i, i + width, frozenset()) for i in starts):
            continue
        if (_negation_polarity_matches(claim_tokens, toks)
                and not _negated_claim_is_limited(claim_tokens, toks)):
            return True
    return False


def t1_verbatim(
    claim: Claim,
    sources: list[RetrievedSource],
    min_quote_len: int = 8,
) -> bool:
    """Return True iff a contiguous span of ≥ min_quote_len tokens from the
    claim appears verbatim in at least one source's text.

    Comparison is done under NFKC + case-fold + whitespace-collapse (i.e.
    tokens from re.findall(r"\\w+") on the casefolded NFKC form of both
    strings).  Citation markers (e.g. [S1]) are stripped from the claim
    before tokenizing so they do not inflate the token list.

    Default min_quote_len=8 per spec/design contract.  The canonical hit-test
    claim ("Redis handles 100K operations per second on commodity hardware
    [S1].") yields exactly 8 content tokens after citation stripping, matching
    the default threshold.

    Caller is responsible for filtering sources to verbatim-only before
    calling this function — do NOT filter by full_text_source here.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    if not sources:
        return False

    # Strip citations before tokenizing so bracket tokens (e.g. 's1' from '[S1]')
    # do not inflate the claim token list and prevent contiguous-span matching.
    claim_tokens = _tokenize(_strip_citations(claim.text))
    n = len(claim_tokens)

    # Exact containment: the claim IS the span (OI-T2-01, ADR-006). Checked
    # BEFORE the length floor, because the floor is precisely what this path
    # exists to bypass — for a claim shorter than min_quote_len, this is the
    # only way T1 can fire, and after T2's demotion it is the only way the
    # claim can be grounded at all.
    if _claim_contained_verbatim(claim_tokens, sources):
        return True

    if n < min_quote_len:
        return False

    # Coverage is evaluated PER SOURCE, against the same source that supplied
    # the span (RT3-03, 2026-08-30). The first version of this check tested the
    # claim's tokens against the UNION of the cited sources, which meant adding
    # a citation WIDENED the vocabulary available to cover a fabrication:
    # "PostgreSQL sustained approximately 128000 operations per second ...
    # [S1]" correctly FAILED, and the identical claim cited "[S1][S2]" PASSED
    # at 100.0 — S2 contributed the word "postgresql" and nothing else. Citing
    # more evidence made a false claim pass, inverting the tool's premise.
    #
    # Per-source is also the principled reading: T1 is the VERBATIM tier, and a
    # quotation comes from ONE document. Splitting the evidentiary burden
    # across sources is the relational tier's job, and even there it now
    # requires a window that asserts the link. A genuine multi-source claim
    # simply falls through to T2 — fail-closed, recoverable.
    for source in sources:
        source_tokens = _tokenize(source.text)
        # Build a set of all contiguous n-grams in the source for O(n) lookup.
        # For each window size from min_quote_len up to n, check if any
        # contiguous claim sub-sequence appears in source.
        # Strategy: slide a window of min_quote_len over claim tokens and
        # check membership in source via tuple comparison.
        m = len(source_tokens)
        if m < min_quote_len:
            continue
        # Map each source n-gram to EVERY position it occurs at, not merely to
        # the fact that it occurs (R8A-01, 2026-09-12). The position is what
        # the endorsement guards below need: "does this span appear in the
        # source" and "does the source ASSERT it" are different questions, and
        # a set of n-grams can only answer the first.
        source_ngram_starts: dict[tuple[str, ...], list[int]] = {}
        for i in range(m - min_quote_len + 1):
            source_ngram_starts.setdefault(
                tuple(source_tokens[i : i + min_quote_len]), []).append(i)
        source_ngrams = source_ngram_starts.keys()
        # Check each claim window of length min_quote_len.
        span_matched = False
        for j in range(n - min_quote_len + 1):
            if tuple(claim_tokens[j : j + min_quote_len]) in source_ngrams:
                span_matched = True
                break
        if not span_matched:
            continue

        # This source supplied the span; it must also cover the residual.
        source_vocab = set(source_tokens)
        if not all(tok in source_vocab for tok in _content_words(claim_tokens)):
            continue

        # RT4-03 (2026-08-30): coverage is SET MEMBERSHIP, and a set has no
        # notion of who did what to whom. Every content token of "The
        # disk-backed alternative sustained approximately 128000 operations per
        # second ... twelve times the throughput of Redis" is in S1, and an
        # 8-gram is verbatim — but the claim REVERSES the subjects, handing
        # Redis's measured throughput to the system it beat.
        #
        # The span must therefore be anchored to the claim's own subject: the
        # matched window has to START at the claim's first content token. An
        # honest quotation restates its subject and then continues, so the
        # source contains "<subject> ... <span>" contiguously; a subject swap
        # does not, because the source never said that subject did that thing.
        # Fail-closed: a claim quoting mid-sentence falls through to T2.
        claim_content = _content_words(claim_tokens)
        if not claim_content:
            continue
        subject = claim_content[0]
        subject_positions = [
            i for i, tok in enumerate(claim_tokens) if tok == subject
        ]
        # R8A-01/R8A-02 (round 8, 2026-09-12) — THE ENDORSEMENT GUARDS APPLY
        # HERE TOO.
        #
        # _span_is_hedged and _span_under_nonfactive_complement were called
        # from exactly one place: _claim_contained_verbatim, the EXACT-
        # containment path. This span path applied neither. The guards
        # therefore fired for claims SHORTER than min_quote_len and were
        # silent for longer ones, which put the moat's endorsement check
        # behind a threshold the draft's author sets by typing more words.
        #
        # Reproduced: source "It is not true that the Redis cache silently
        # loses acknowledged writes on restart under default settings",
        # claim "The Redis cache silently loses acknowledged writes on
        # restart under default settings [S1]" -> GROUNDED, gate PASS,
        # score 100.0. The gate asserted the exact opposite of its source.
        # Shorten the same shape below 8 tokens and it correctly FAILED.
        #
        # This is the project's own standing law broken by the fix written
        # to uphold it: NEVER KEY A MOAT RULE ON A SURFACE PROPERTY THE
        # AUTHOR CONTROLS. Round 3 killed a token-count rule; round 4 killed
        # a capitalisation rule; this is claim length, found on the J-19
        # whitelist the same day it shipped.
        #
        # "At least one clean occurrence" mirrors _claim_contained_verbatim
        # deliberately: a source that BOTH reports an attributed claim and
        # independently asserts it does endorse it, and the two paths must
        # not disagree about what endorsement means.
        anchored = False
        for start in subject_positions:
            if start + min_quote_len > n:
                continue
            window = tuple(claim_tokens[start : start + min_quote_len])
            for src_start in source_ngram_starts.get(window, ()):
                if (_span_is_hedged(source_tokens, src_start)
                        or _span_under_nonfactive_complement(
                            source_tokens, src_start)):
                    continue
                anchored = True
                break
            if anchored:
                break
        if not anchored:
            continue

        # W2A-01/02/04 (2026-10-24): the coverage check above is whole-source
        # set membership, so a long subject can hold the whole 8-gram while
        # the predicate word ("Spanner", "all", "Apache") is BORROWED from a
        # sibling sentence. No hedge is involved, so no hedge scan sees it.
        # Additional conjunct (fail-closed, it can only refuse more): some
        # single raw-text sentence (same splitter as support_diagnostic) must
        # contain the anchored window AND every claim content word.
        # CEILING: sentence scope only; a reversal or actor swap inside ONE
        # sentence (W2A-03, W2A-04 as reproduced) still certifies. Upgrade
        # path: clause/role binding (parser), J-70.
        if _anchor_sentence_covers(
                claim_tokens, subject_positions, min_quote_len,
                claim_content, source.text):
            return True

    return False


def _negation_bigrams(tokens: list[str]) -> frozenset[tuple[str, str]]:
    """Return every (negator, following token) pair in *tokens*.

    The negator lexicon is _NEGATION_TOKENS — the one the factivity guard
    already uses — so there is no second negation list. Contractions are
    already expanded by _tokenize ("wasn't" -> "was not"). Pure.
    """
    return frozenset(
        (tok, tokens[i + 1] if i + 1 < len(tokens) else "")
        for i, tok in enumerate(tokens) if tok in _NEGATION_TOKENS
    )


def _negation_polarity_matches(
    claim_tokens: list[str], unit_tokens: list[str]
) -> bool:
    """True iff the claim and the source unit negate exactly the same things.

    B1 (D-97, 2026-10-25). "not"/"no"/"never" are stop words, so T1's coverage
    could not tell "was not reproduced" from "was reproduced" (round 13:
    "causes no X" grounded by "causes X"), and an AFFIRMATIVE claim grounded
    against a source sentence that NEGATES it when the negator fell outside the
    8-token anchored window — demonstrated PASS before this guard. The rule is
    symmetric: every (negator, next word) pair of the claim must be in the unit
    and every pair of the unit in the claim.
    CEILING: a unit that negates something UNRELATED ("although X was not slow,
    Y was attacked") refuses an honest affirmative claim about Y — fail-closed,
    Error-A only. Upgrade path: clause/scope binding (parser), with J-70.
    Pure.
    """
    return _negation_bigrams(claim_tokens) == _negation_bigrams(unit_tokens)


# R27-01 (round 27, 2026-10-25): words that, right after a matched negated claim,
# LIMIT it ("no known side effects IN MICE"). Refusal-direction only (D-69).
_NEGATION_LIMITERS: frozenset[str] = frozenset({
    "in", "among", "under", "until", "unless", "since", "except", "but", "at",
    "though", "although", "while", "only", "before", "after", "during", "for",
    "when", "if", "outside", "within", "apart", "besides", "excluding",
})


def _negated_claim_is_limited(
    claim_tokens: list[str], unit_tokens: list[str]
) -> bool:
    """True iff a NEGATED claim matches only the opening of *unit_tokens* and
    the next word limits it. Pure.

    R27-01: B1 sent negated claims into T1, which accepts a claim matching the
    START of a source sentence. "Drug X has no known side effects" then grounded
    against "Drug X has no known side effects in mice" — the source's limiter
    inverts the universal negative. Base refused it only by misclassifying it as
    ABSENCE. Negated claims only: for an affirmative claim a trailing limiter
    narrows scope rather than inverting it, and refusing every partial quote
    would refuse honest quoting (option A). That residue is registered.
    """
    if not _negation_bigrams(claim_tokens):
        return False
    tail = claim_tokens[-min(3, len(claim_tokens)):]
    k = len(tail)
    return any(
        unit_tokens[j:j + k] == tail and j + k < len(unit_tokens)
        and unit_tokens[j + k] in _NEGATION_LIMITERS
        for j in range(len(unit_tokens) - k + 1)
    )


def _source_units(source_text: str) -> list[str]:
    """Sentence units used by the same-sentence and polarity rules. Pure."""
    return [
        unit for sentence in _split_sentences(source_text)
        for unit in _re.split(r"\n+|;|[()]", sentence) if unit.strip()
    ]


@dataclass(frozen=True)
class _UnitContext:
    """One sentence unit plus the text around it that can deny it (H1)."""
    tokens: tuple[str, ...]
    prefix: tuple[str, ...]     # earlier units of the SAME sentence
    previous: tuple[str, ...]   # the previous sentence
    following: tuple[str, ...]  # the next sentence
    disowned: bool              # H4: sits under a "Myths:"-style list label
    scope_denied: bool = False  # R31-04: an earlier "None of the following ..."
    previous2: tuple[str, ...] = ()  # RUN-2026-11-04: the sentence before `previous`
    previous_line: tuple[str, ...] = ()  # RUN-2026-11-04: last line of `previous`
    context_denied: bool = False  # R36: paragraph-scope / denial-heading-scope denial
    # R38: `_has_strong_denial` of the previous / next sentence with its
    # non-denying heading-shaped lines removed. None = not computed, which
    # `_unit_denied` refuses to read (fail loud, never a silent pass).
    previous_strong: bool | None = None
    following_strong: bool | None = None
    # R40 (RED-TEAM-R37 H1): later units of the same sentence ON THE SAME LINE
    # ("<claim> (fabricated).", "<claim>; none of it is true."), read by
    # `_trailing_denied` with the tokens after the match.
    suffix: tuple[str, ...] = ()
    # REASONS-FOR-REFUSAL (2026-11-15), DISPLAY ONLY: which half of
    # `context_denied` fired, and the sentence index, so the report can quote
    # the denying text. No verdict rule reads these three fields.
    paragraph_denied: bool = False
    heading_denied: bool = False
    sentence_index: int = -1


# H4 (2026-10-25): label words that DISOWN the list under them ("Myths:",
# "Fallacies:", "Debunked:", "False claims:", "Rumours:"). Refusal only (D-69).
_DISOWNING_LABEL_TOKENS: frozenset[str] = frozenset({
    "myth", "myths", "misconception", "misconceptions", "fallacy", "fallacies",
    "debunked", "false", "untrue", "falsehood", "falsehoods", "rumour",
    "rumours", "rumor", "rumors", "hoax", "hoaxes", "disinformation",
    "misinformation", "fake",
    # R31-04 (2026-11-01): "Nonsense:", "Lies:", "Bogus:" ... Refusal only.
    "nonsense", "lie", "lies", "bogus", "invented", "fabricated",
    "fabrication", "fabrications", "fiction", "baseless", "wrong", "incorrect",
})
_LABEL_LINE_RE = _re.compile(r"^[\s#>*_]*(?P<label>[^:\n]{1,60}):(?P<rest>.*)$")
# R31-04: a prose label of ANY length that ENDS the line with ":" ("Here are the
# rumours that circulated last year:"). Only when nothing follows the colon, so
# a long sentence with a mid-line colon is not mistaken for a label.
_LONG_LABEL_LINE_RE = _re.compile(r"^[\s#>*_]*(?P<label>[^:\n]{1,400}):(?P<rest>\s*)$")

# R31-04 (2026-11-01): look-alike letters folded ONLY for the refusal-driving
# denial / label word checks (D-69). NFKC folds full-width "ＦＡＬＳＥ" but not
# Cyrillic "FАLSE" or "Мyths". Tokens are already casefolded, so upper-case
# Cyrillic arrives here as its lower-case form. Matching of claim text is
# untouched: this map can only turn a non-denial token into a denial token.
# CEILING: a fixed map of common Cyrillic/Greek look-alikes, not the full
# Unicode TR39 confusables table; an unmapped look-alike still grounds
# (fail-open). R40 adds a second fixed map and the invisible-character fold in
# the OR'd comparison copy (`_comparison_view`), not here: this map also feeds
# exemptions. Upgrade path: a TR39 skeleton pass over the same two checks.
_DENIAL_CONFUSABLES: dict[int, str] = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y",
    "і": "i", "ј": "j", "һ": "h", "ѕ": "s", "ԁ": "d", "ԛ": "q", "ԝ": "w",
    "м": "m", "т": "t", "в": "b", "н": "h", "к": "k", "ł": "l",
    "ο": "o", "α": "a", "ρ": "p", "υ": "u", "ι": "i", "κ": "k", "ν": "v",
    "τ": "t", "ε": "e", "μ": "m", "ɡ": "g", "ӏ": "l",
})


def _confusable_fold(tok: str) -> str:
    """Casefolded *tok* with look-alike letters mapped to Latin. Pure."""
    return tok.casefold().translate(_DENIAL_CONFUSABLES)


def _folded(tokens) -> set[str]:
    """The token set plus its confusable-folded forms. Pure."""
    out = set(tokens)
    out.update(_confusable_fold(t) for t in tokens)
    return out
_LIST_ITEM_RE = _re.compile(r"^\s*(?:[-*+\u2022]|\d+[.)])\s")


def _disowned_lines(source_text: str) -> list[tuple[str, ...]]:
    """Token tuples of every line that sits under a disowning list label. Pure.

    A label is a line "<= 6 words that include a disowning word>:"; the text
    after its colon and every following list-item line (blank lines allowed)
    are disowned, until the first non-blank line that is not a list item.

    R31-04: a label line of 7+ words also counts when it ENDS with ":"
    (`_LONG_LABEL_LINE_RE`), and label words are checked confusable-folded.

    CEILING: line-shaped markdown/plain lists only. A label two paragraphs
    above, a table, an HTML <ul>, prose "the following are myths" with no
    colon, or an unlisted label word still grounds (fail-open);
    any item whose words repeat elsewhere in the source is refused there too
    (Error-A). Upgrade path: a real document-structure parse.
    """
    out: list[tuple[str, ...]] = []
    under_label = False
    for line in _nfkc(source_text).split("\n"):
        if not line.strip():
            continue
        match = _LABEL_LINE_RE.match(line)
        label_tokens = _tokenize(match.group("label")) if match else []
        long_match = _LONG_LABEL_LINE_RE.match(line)
        if long_match and not (match and len(label_tokens) <= 6):
            match, label_tokens = long_match, _tokenize(long_match.group("label"))
        if match and _folded(label_tokens) & _DISOWNING_LABEL_TOKENS:
            under_label = True
            rest = _tokenize(match.group("rest"))
            if rest:
                out.append(tuple(rest))
            continue
        if under_label and _LIST_ITEM_RE.match(line):
            out.append(tuple(_tokenize(line)))
            continue
        under_label = False
    return out


def _within(inner: tuple[str, ...], outer: tuple[str, ...]) -> bool:
    """True iff *inner* occurs contiguously in *outer*. Pure."""
    width = len(inner)
    return any(outer[i:i + width] == inner for i in range(len(outer) - width + 1))


def _sentence_spans(text: str, sentences: list[str]) -> list[tuple[int, int]]:
    """Character span of each of *sentences* (from `_split_sentences(text)`)
    inside `_nfkc(text).strip()`, in order. Pure. Raises if a sentence cannot
    be located, so a splitter change fails loud instead of mis-scoping."""
    base = _nfkc(text).strip()
    spans: list[tuple[int, int]] = []
    cursor = 0
    for sentence in sentences:
        start = base.find(sentence, cursor)
        if start < 0:
            raise RuntimeError(f"sentence not locatable in source text: {sentence[:60]!r}")
        spans.append((start, start + len(sentence)))
        cursor = start + len(sentence)
    return spans


_PARAGRAPH_BREAK_RE = _re.compile(r"\n[ \t]*\n")


def _paragraph_ids(text: str, spans: list[tuple[int, int]]) -> list[frozenset[int]]:
    """For each span in `_nfkc(text).strip()`, the indices of the blank-line
    paragraphs it touches (a sentence welded across a blank line touches
    two). Pure."""
    base = _nfkc(text).strip()
    breaks = [m.start() for m in _PARAGRAPH_BREAK_RE.finditer(base)]
    out: list[frozenset[int]] = []
    first = 0  # paragraph of the current span's start; spans are in text order
    for a, b in spans:
        while first < len(breaks) and breaks[first] < a:
            first += 1
        last = first
        while last < len(breaks) and breaks[last] < max(a, b - 1):
            last += 1
        out.append(frozenset(range(first, last + 1)))
    return out


def _paragraph_denied(
    sentence_tokens: list[tuple[str, ...]], paragraphs: list[frozenset[int]],
    strong: list[bool], cut_tokens: list[tuple[str, ...]],
    line_tokens: list[tuple[tuple[str, ...], ...]],
) -> list[bool]:
    """R36 hole a / NEW-1: for each sentence, True iff ANOTHER sentence of the
    same paragraph asserts falsity (`_has_strong_denial`, before or after it),
    or an EARLIER sentence of the same paragraph of at most `_SCOPE_MAX_TOKENS`
    tokens denies and points forward or is a bare denial (the `_unit_denied`
    previous-sentence rule, at any distance). Pure. Refusal only (D-69).

    Replaces a distance count (two sentences back, RUN-2026-11-04) with a
    structural scope the author cannot pad: inserting sentences between the
    denial and the claim no longer reaches past it.

    CEILING: blank-line paragraphs, and the forward-pointing rule reads
    sentences of at most `_SCOPE_MAX_TOKENS` tokens. A long forward-pointing
    denial with no falsity word three or more sentences back ("We checked
    every claim listed below and none of them holds up at all.") still grounds
    (fail-open). A denial in an EARLIER paragraph with no
    denial heading and no scope sentence still grounds (fail-open), and every
    honest claim sharing a paragraph with a falsity statement that refers to
    it (R38 referent test below) is refused (Error-A). Since R38 a short
    pointing negative with no veracity word ("This does not apply ...") three
    or more sentences back no longer refuses; one or two back it still does
    (main's `_unit_denied` rules). Upgrade path: a discourse/coreference model of what a denial
    targets.

    CEILING (R38 referent test): two or more sentences away, a falsity
    statement must refer to the sentence by a deictic/discourse word or a
    shared five-letter stem. It breaks open for a denial that names the claim
    by a SYNONYM with neither ("The meltdown never happened. <padding>. The
    bank collapsed ..."), which 2dc776b refused and main 83a5cb9 grounds
    (fail-open, traded for Error-A). It still refuses an honest claim that
    shares a stem with an unrelated falsity statement ("The myth that banks
    never fail ..." / "The bank collapsed ...") or follows one with a
    referent word ("The claim that the regulator acted late is not true.",
    "Critics asked whether the rumours were untrue."; Error-A, disclosed).
    Upgrade path: the same discourse/coreference model.

    CEILING (R40, RED-TEAM-R37 H9, left open on purpose): a denial in an
    EARLIER paragraph ("None of this is true. Use z.\\n\\nOk then.
    Fine.\\n\\n<claim>.", a blockquoted "> None of this is true.", or a
    one-sentence label paragraph "Rumours we investigated and found to be
    false.") still grounds the claim (fail-open). No cross-paragraph rule was
    found that honest text survives: a distance bound (one paragraph, two)
    is padded past by the author, and an unbounded one lets every "None of
    this is true." in an FAQ answer, or every "Prosecutors said the invoices
    were fabricated." paragraph, disown the rest of the document; a
    one-sentence paragraph is the commonest shape of an honest short
    paragraph. Pinned as strict xfails in test_moat_r40_ceiling_tripwires.py.
    Upgrade path: a document-structure parse plus the coreference model above.
    """
    # `strong[t]`: `_has_strong_denial` of sentence t (R38: with its cleared
    # heading lines cut out, `_strong_tokens`).
    if not len(strong) == len(cut_tokens) == len(line_tokens) == len(sentence_tokens):
        raise ValueError("strong flags, cut tokens, line tokens and sentences differ in length")
    # R38 (RED-TEAM-R37 Error-A): a falsity statement two or more sentences
    # away denies a sentence only when it REFERS to it: a deictic or
    # discourse word ("this", "it", "the story", "the following", "none of
    # it"; `_refers_deictically`) or a content stem the two sentences share
    # ("The collapse ... did not happen" / "The bank collapsed ..."). "The
    # planned merger never happened." and "Prosecutors said the invoices
    # were fabricated." no longer disown an unrelated claim three sentences
    # on. The adjacent sentences keep the R36 NEW-1 rule with no referent
    # test (`_unit_denied`), and main's two-back rules are untouched.
    # A BARE falsity sentence ("Pure fantasy.", "Not true.", "Debunked.") has
    # no topic of its own, so it refers to the text around it.
    # Read per LINE as well: the splitter welds "Not true." onto the line
    # before it when no blank line separates them.
    deictic = [strong[t] and any(_refers_deictically(x) or _is_bare_denial(x)
                                 for x in (tok, cut_tokens[t], *line_tokens[t]))
               for t, tok in enumerate(sentence_tokens)]
    stems = [_referent_stems(t) for t in sentence_tokens]
    # The far forward-pointing rule reads SHORT sentences only, for the reason
    # `_denial_scope_start` does: the splitter welds tables, code and lists
    # into long "sentences" where a "not" and a "below"/"this" co-occur by
    # accident (R31-04 control `long_sentence_not_below_is_no_scope`). A long
    # sentence still denies its neighbours through `_unit_denied`, and a long
    # FALSITY statement still denies the paragraph through `strong`.
    # R38: and it needs a veracity word or a falsity statement ("There is no
    # evidence for any of this.", "None of this is accurate."): a plain
    # pointing negative ("This did not affect depositors.", "None of this
    # changed the outcome.") is ordinary narrative. A bare denial ("No.") is
    # kept as is.
    # R38: read on the full sentence AND on the sentence with its cleared
    # heading lines cut out (`_strong_tokens`): a FAQ heading welded onto
    # "Not one bit of this is true." must not push it past the length cut.
    pointing = [any(len(t) <= _SCOPE_MAX_TOKENS and _has_denial(t)
                    and ((_points_forward(t) and (strong[i] or bool(_folded(t) & _VERACITY_TOKENS)))
                         or _is_bare_denial(t))
                    for t in (full, cut_tokens[i]))
                for i, full in enumerate(sentence_tokens)]
    deictic_count: Counter[int] = Counter()
    stem_count: Counter[tuple[int, str]] = Counter()
    first_pointing: dict[int, int] = {}
    for t, para in enumerate(paragraphs):
        for k in para:
            if deictic[t]:
                deictic_count[k] += 1
            if strong[t]:
                for stem in stems[t]:
                    stem_count[(k, stem)] += 1
            if pointing[t] and k not in first_pointing:
                first_pointing[k] = t
    return [any(deictic_count[k] - (1 if deictic[s] else 0) > 0
                or any(stem_count[(k, stem)] > (1 if strong[s] else 0) for stem in stems[s])
                or first_pointing.get(k, len(paragraphs)) < s for k in para)
            for s, para in enumerate(paragraphs)]


def _paragraph_denied_r40(
    sentence_tokens: list[tuple[str, ...]], paragraphs: list[frozenset[int]],
    strong: list[bool], cut_tokens: list[tuple[str, ...]],
    line_tokens: list[tuple[tuple[str, ...], ...]],
) -> list[bool]:
    """The R40 reading of the paragraph rule: main's `_paragraph_denied` on
    the R40 inputs (R40 strong flags and cut tokens), OR'd with a pointing
    scope from the R40 pointing sentences (`_pointing_r40`: forward free
    relatives, H13, and one-line long pointing sentences, H8). R40 reading
    only. Pure."""
    base = _paragraph_denied(sentence_tokens, paragraphs, strong, cut_tokens, line_tokens)
    pointing = [_pointing_r40(full, cut_tokens[i], line_tokens[i], strong[i])
                for i, full in enumerate(sentence_tokens)]
    first: dict[int, int] = {}
    for t, para in enumerate(paragraphs):
        for k in para:
            if pointing[t] and k not in first:
                first[k] = t
    return [b or any(first.get(k, len(paragraphs)) < s for k in para)
            for s, (b, para) in enumerate(zip(base, paragraphs))]


def _pointing_r40(full: tuple[str, ...], cut: tuple[str, ...], lines: tuple[tuple[str, ...], ...],
                  strong: bool) -> bool:
    """`_paragraph_denied`'s pointing test with `_points_forward_r40`, OR
    `_long_line_points`. R40 reading only. Pure."""
    return (any(len(t) <= _SCOPE_MAX_TOKENS and _has_denial(t)
                and ((_points_forward_r40(t) and (strong or bool(_folded(t) & _VERACITY_TOKENS)))
                     or _is_bare_denial(t))
                for t in (full, cut))
            or _long_line_points(full, lines, strong))


_SCOPE_MAX_PROSE_TOKENS: int = 24
# R40: the truth words for the long-line pointing rule -- narrower than
# `_VERACITY_TOKENS` ("support", "exist", "believe", "trust" are routine in
# release notes and docs: "This release does not support ...").
_R40_TRUTH_TOKENS: frozenset[str] = frozenset({
    "true", "accurate", "correct", "real", "genuine", "factual", "happened",
    "happen", "occurred", "occur", "holds", "verified", "confirmed",
    "substantiated", "corroborated", "evidence", "proof",
})


def _long_line_points(tokens: tuple[str, ...], lines: tuple[tuple[str, ...], ...], strong: bool) -> bool:
    """R40 (RED-TEAM-R37 H8): True iff a ONE-LINE sentence of 13 to
    `_SCOPE_MAX_PROSE_TOKENS` tokens denies, points forward, and asserts
    falsity or denies truth ("We checked each of the items below and not one
    of them holds up.", "None of the reports this page collected from the
    forums last winter is accurate."). The 12-token cut exists because the
    splitter welds tables, code and lists into long sentences; those span
    several lines, so a sentence on one line is prose and its length is not
    an accident of welding. OR'd onto the paragraph pointing rule. Pure.

    CEILING: one line, 24 tokens. A longer forward denial, or one wrapped over
    two lines, still reaches only its neighbours (fail-open); an honest
    one-line pointing negative with a truth word ("This page does not list
    every case, and the figures below are not final or verified.") refuses
    the rest of its paragraph (Error-A). Upgrade path: clause-level scope."""
    return (len(lines) == 1 and _SCOPE_MAX_TOKENS < len(tokens) <= _SCOPE_MAX_PROSE_TOKENS
            and _has_denial(tokens) and _points_forward_r40(tokens)
            and (strong or bool(_folded(tokens) & _R40_TRUTH_TOKENS)))


# R38: words by which a falsity statement points at OTHER text rather than at
# a thing of its own ("None of this is true.", "The story was fabricated.",
# "What follows is untrue."). "that" counts only as the first word ("That
# never happened."), not as a complementizer ("Prosecutors said that ...").
# Refusal-driving for the paragraph scope; a missing word only narrows R36's
# own paragraph rule, never main's adjacency rules (D-69).
_DEICTIC_REFERENT_TOKENS: frozenset[str] = frozenset({
    "this", "these", "those", "it", "here", "above", "below", "following",
    "follows", "foregoing", "hereafter", "all", "everything", "anything",
    "nothing", "none", "any", "every", "whole", "entire", "what", "they",
    "them", "such", "same", "story", "stories", "account", "accounts",
    "claim", "claims", "report", "reports", "rumour", "rumours", "rumor",
    "rumors", "tale", "tales", "event", "events", "allegation",
    "allegations", "narrative", "narratives", "thing", "things", "item",
    "items", "page", "post", "article", "text", "document", "piece",
    "statement", "statements", "version",
    # what a report is made of ("The figures were made up.", "The quotes
    # were fabricated.")
    "figures", "numbers", "data", "details", "quote", "quotes", "quotation",
    "headline", "headlines", "news", "testimony", "coverage", "interview",
    "source", "sources", "information", "material",
    # falsity NOUNS name some content as false ("Myths and facts never
    # happened", "a fairy tale"); "fantasy" is left out ("fantasy football").
    "myth", "myths", "hoax", "hoaxes", "fiction", "fabrication",
    "fabrications", "falsehood", "falsehoods", "untruth", "untruths",
    "concoction", "fairytale", "fairytales", "tale", "nonsense", "lie", "lies",
})


# "that" is a demonstrative, not a complementizer, when it starts the
# sentence or is followed by one of these ("That is made up.", "## Results
# That never happened." after the splitter welds a heading on).
_THAT_DEMONSTRATIVE_NEXT: frozenset[str] = frozenset({
    "is", "was", "are", "were", "be", "been", "has", "had", "did", "does",
    "never", "not", "story", "claim", "account", "report", "whole", "entire",
    "all", "too", "also", "itself", "part", "bit", "one",
})


def _refers_deictically(tokens: tuple[str, ...]) -> bool:
    """True iff *tokens* hold a deictic/discourse referent word, or a
    demonstrative "that" (first word, or followed by a
    `_THAT_DEMONSTRATIVE_NEXT` word). Look-alikes folded. Pure."""
    folded = [_confusable_fold(t) for t in tokens]
    if set(folded) & _DEICTIC_REFERENT_TOKENS:
        return True
    return any(w == "that" and (i == 0 or (i + 1 < len(folded) and folded[i + 1] in _THAT_DEMONSTRATIVE_NEXT))
               for i, w in enumerate(folded))


def _referent_stems(tokens: tuple[str, ...]) -> frozenset[str]:
    """Crude stems (a final "s" dropped, then the first five letters) of the
    content words of *tokens* of four or more letters. Pure."""
    out: set[str] = set()
    for t in tokens:
        w = _confusable_fold(t)
        if len(w) < 4 or w in _STOP_WORDS or w in _DEICTIC_REFERENT_TOKENS or w.isdigit():
            continue
        if len(w) > 4 and w.endswith("s"):
            w = w[:-1]
        out.add(w[:5])
    return frozenset(out)


# R38: words that make a short forward-pointing negative a denial of the TRUTH
# of what it points at, for the far (paragraph) rule only.
_VERACITY_TOKENS: frozenset[str] = frozenset({
    "evidence", "proof", "proven", "basis", "support", "supported",
    "substantiated", "corroborated", "verified", "verify", "confirmed",
    "confirm", "accurate", "correct", "true", "real", "genuine", "credible",
    "reliable", "factual", "fact", "facts", "holds", "happened", "happen",
    "occurred", "occur", "exist", "exists", "existed", "believe", "believed",
    "trust", "trusted", "trustworthy",
})


# R36 NEW-2: a heading-shaped line that disowns what is under it, with no
# colon ("Rumours we investigated and found to be false", "## Myths about the
# bank", "Made up stories from the forum"). The label words exclude "wrong",
# "incorrect", "lie", "lies" and "false" ("## What went wrong", "## False
# positives" are honest headings); predicative "false" is caught by
# `_has_strong_denial`. Refusal only (D-69).
_HEADING_DISOWNING_TOKENS: frozenset[str] = _DISOWNING_LABEL_TOKENS - frozenset({
    "wrong", "incorrect", "lie", "lies", "false",
})
_MARKDOWN_HEADING_RE = _re.compile(r"^\s{0,3}#{1,6}\s")
_HEADING_MAX_TOKENS: int = 12


def _heading_line_spans(text: str) -> list[tuple[int, int, bool]]:
    """(start, end, denies) for every heading-shaped line of
    `_nfkc(text).strip()`: a markdown heading, or a line of at most
    `_HEADING_MAX_TOKENS` tokens with no final ".", "!", "?" or ":" that stands
    alone (blank line or text start before it; blank line, list item or text
    end after it). Pure.

    CEILING: a shape test. A denial label that runs on into prose on the same
    line, or is longer than `_HEADING_MAX_TOKENS` (R40: up to
    `_HEADING_LONG_MAX_TOKENS` when it asserts falsity, `_heading_lines_r40`),
    disowns nothing (fail-open);
    a short standalone honest line ("Rumours and facts") with a label word
    disowns its section (Error-A). Upgrade path: a document-structure parse.
    """
    base = _nfkc(text).strip()
    lines = base.split("\n")
    out: list[tuple[int, int, bool]] = []
    offset = 0
    for i, line in enumerate(lines):
        start, end = offset, offset + len(line)
        offset = end + 1
        stripped = line.strip()
        if not stripped:
            continue
        toks = tuple(_tokenize(stripped))
        if _MARKDOWN_HEADING_RE.match(line):
            shaped = True
        else:
            before_ok = i == 0 or not lines[i - 1].strip()
            after_ok = (i + 1 == len(lines) or not lines[i + 1].strip()
                        or bool(_LIST_ITEM_RE.match(lines[i + 1])))
            shaped = (bool(toks) and len(toks) <= _HEADING_MAX_TOKENS
                      and stripped[-1] not in ".!?:" and before_ok and after_ok
                      and not _LIST_ITEM_RE.match(line))
        if not shaped:
            continue
        out.append((start, end, _heading_line_denies(toks)))
    return out


# R38 (RED-TEAM-R37 Error-A): a heading that PAIRS a denial label with a truth
# word ("## Myths and facts", "Rumours and facts", "## Fact or fiction",
# "## Myths vs reality") is a FAQ heading: its section holds both, so it
# disowns nothing as a whole. The per-line "Myth:" labels and every sentence
# rule still apply inside it. Only when the heading is short, has a
# coordinator, and makes no predicative or event denial ("Rumours found to be
# false and the facts" still disowns).
_HEADING_TRUTH_TOKENS: frozenset[str] = frozenset({
    "fact", "facts", "truth", "truths", "reality", "realities", "true", "real",
})
_FAQ_HEADING_MAX_TOKENS: int = 6
# The only denial words a FAQ heading may hold: the label nouns it pairs with
# the truth word. "## Myths vs facts: all false" holds "false" too, so it
# still disowns.
_FAQ_LABEL_NOUNS: frozenset[str] = frozenset({
    "myth", "myths", "rumour", "rumours", "rumor", "rumors", "fiction",
    "misconception", "misconceptions", "fallacy", "fallacies", "legend",
    "legends",
})
# R38: a "how/why/where/when/who" topic line ending in "made up" ("How the
# committee is made up") asks about constitution, not falsity -- unless it
# names a discourse referent ("How the story was made up", "How it was made
# up"), which still disowns.
_TOPIC_HEADING_STARTS: frozenset[str] = frozenset({"how", "why", "where", "when", "who"})


def _heading_line_denies(toks: tuple[str, ...]) -> bool:
    """True iff the heading-shaped line *toks* disowns its section: a falsity
    statement or a disowning label word, unless it is a FAQ pairing with a
    truth word, or a wh-topic line whose only denial is "made up". Pure.

    CEILING: shape tests. "## Myths and facts about the bank" over a section
    of myths only grounds (fail-open; main 83a5cb9 grounds it too); "How the
    story was made up" over the made-up story grounds (fail-open, as on
    main). Upgrade path: a document-structure parse that reads the section.
    """
    folded = [_confusable_fold(t) for t in toks]
    vocab = set(folded)
    if (len(folded) <= _FAQ_HEADING_MAX_TOKENS and vocab & _HEADING_TRUTH_TOKENS
            and vocab & _HEADING_COORDINATORS and not vocab & _COPULAS
            and not vocab & _EVENT_NEGATORS
            and not _has_strong_denial(tuple(t for t in folded if t not in _FAQ_LABEL_NOUNS))
            and not (vocab - _FAQ_LABEL_NOUNS) & (
                _DISOWNING_LABEL_TOKENS | _STRONG_DENIAL_TOKENS | _DENIAL_TOKENS)):
        return False
    if (folded and folded[0] in _TOPIC_HEADING_STARTS
            and not _refers_deictically(tuple(folded[1:]))):
        without_made_up = tuple(t for i, t in enumerate(toks)
                                if not (folded[i] in {"made", "up"}))
        return (_has_strong_denial(without_made_up)
                or bool(_folded(toks) & _HEADING_DISOWNING_TOKENS))
    return _has_strong_denial(toks) or bool(_folded(toks) & _HEADING_DISOWNING_TOKENS)


def _heading_line_denies_r40(toks: tuple[str, ...]) -> bool:
    """`_heading_line_denies` with the R40 strong reading
    (`_has_strong_denial_r40`). R40 reading only: main's clearing step
    (`_strong_tokens`) keeps main's rule, because there a WIDER denial CUTS
    LESS and weakens main's length cap and code-value window (RED-TEAM-R42
    B1/B2). Pure."""
    folded = [_confusable_fold(t) for t in toks]
    vocab = set(folded)
    if (len(folded) <= _FAQ_HEADING_MAX_TOKENS and vocab & _HEADING_TRUTH_TOKENS
            and vocab & _HEADING_COORDINATORS and not vocab & _COPULAS
            and not vocab & _EVENT_NEGATORS
            and not _has_strong_denial_r40(tuple(t for t in folded if t not in _FAQ_LABEL_NOUNS))
            and not (vocab - _FAQ_LABEL_NOUNS) & (
                _DISOWNING_LABEL_TOKENS | _STRONG_DENIAL_TOKENS | _DENIAL_TOKENS)):
        return False
    if (folded and folded[0] in _TOPIC_HEADING_STARTS
            and not _refers_deictically(tuple(folded[1:]))):
        without_made_up = tuple(t for i, t in enumerate(toks)
                                if not (folded[i] in {"made", "up"}))
        return (_has_strong_denial_r40(without_made_up)
                or bool(_folded(toks) & _HEADING_DISOWNING_TOKENS))
    return _has_strong_denial_r40(toks) or bool(_folded(toks) & _HEADING_DISOWNING_TOKENS)


def _heading_line_spans_r40(text: str) -> list[tuple[int, int, bool]]:
    """`_heading_line_spans` (same lines) with each line's denial read by
    `_heading_line_denies_r40`. R40 reading only. Pure."""
    base = _nfkc(text).strip()
    return [(a, b, _heading_line_denies_r40(tuple(_tokenize(base[a:b].strip()))))
            for a, b, _denies in _heading_line_spans(text)]


def _strong_tokens_r40(text: str, spans: list[tuple[int, int]]) -> list[tuple[str, ...]]:
    """`_strong_tokens` with the R40 clearing (`_heading_line_spans_r40`).
    R40 reading only: it may cut LESS than main's, which is harmless here
    because main's reading is computed separately and OR'd
    (`_match_denied`). Pure."""
    base = _nfkc(text).strip()
    cleared = [(a, b) for a, b, denies in _heading_line_spans_r40(text) if not denies]
    out: list[tuple[str, ...]] = []
    for a, b in spans:
        pieces: list[str] = []
        cursor = a
        for ha, hb in cleared:
            if hb <= cursor or ha >= b:
                continue
            pieces.append(base[cursor:max(cursor, ha)])
            cursor = max(cursor, hb)
        pieces.append(base[cursor:b])
        out.append(tuple(_tokenize(" ".join(pieces))))
    return out


def _heading_denied_r40_flat(text: str, spans: list[tuple[int, int]]) -> list[bool]:
    """`_heading_denied` over `_heading_line_spans_r40` (a heading the R40
    reading makes denying disowns to the next heading-shaped line). R40
    reading only. Pure."""
    headings = _heading_line_spans_r40(text)
    total = len(_nfkc(text).strip())
    scopes: list[tuple[int, int]] = []
    for k, (start, end, denies) in enumerate(headings):
        if denies:
            scopes.append((end, headings[k + 1][0] if k + 1 < len(headings) else total))
    return [any(b > lo and a < hi for lo, hi in scopes) for a, b in spans]


def _strong_tokens(text: str, spans: list[tuple[int, int]]) -> list[tuple[str, ...]]:
    """Tokens of each sentence span of `_nfkc(text).strip()` with every
    NON-denying heading-shaped line cut out, for the strong-denial tests. Pure.

    R38: the splitter welds a heading into the next sentence ("## Myths and
    facts\n\nPeople talked."), so a FAQ heading that `_heading_line_denies`
    clears would still deny the claim next door as a falsity word. A DENYING
    heading line stays in, so nothing R36 refused through it is lost."""
    base = _nfkc(text).strip()
    cleared = [(a, b) for a, b, denies in _heading_line_spans(text) if not denies]
    out: list[tuple[str, ...]] = []
    for a, b in spans:
        pieces: list[str] = []
        cursor = a
        for ha, hb in cleared:
            if hb <= cursor or ha >= b:
                continue
            pieces.append(base[cursor:max(cursor, ha)])
            cursor = max(cursor, hb)
        pieces.append(base[cursor:b])
        out.append(tuple(_tokenize(" ".join(pieces))))
    return out


def _heading_denied(text: str, spans: list[tuple[int, int]]) -> list[bool]:
    """For each sentence span, True iff it reaches past a denying heading-shaped
    line and starts before the next heading-shaped line after that one. Pure.

    CEILING: the scope ends at the NEXT heading-shaped line of any level, so a
    sub-heading under "## Myths" ends the disowned scope (fail-open), and an
    honest section under a denying heading is refused whole (Error-A). Since
    R40, `_heading_denied_r40` (OR'd in) carries a MARKDOWN denying heading
    past plain lines and deeper sub-headings; the fail-open remains for
    non-markdown denying lines. Upgrade path: a document-structure parse with
    heading levels.
    """
    headings = _heading_line_spans(text)
    scopes: list[tuple[int, int]] = []
    for k, (start, end, denies) in enumerate(headings):
        if denies:
            scope_end = headings[k + 1][0] if k + 1 < len(headings) else len(_nfkc(text).strip())
            scopes.append((end, scope_end))
    return [any(b > lo and a < hi for lo, hi in scopes) for a, b in spans]


# R40 (RED-TEAM-R37 H11): label words `_HEADING_DISOWNING_TOKENS` leaves out
# because they are routine in honest headings ("## What went wrong", "## False
# positives", "## Lie groups", "## Where the problem lies"). They disown only
# in a label SHAPE: a falsity adjective directly before a discourse noun
# ("## Wrong claims about the bank", "## False claims"), or "Lies"/"Lie"
# opening the heading and followed by a determiner, preposition or pronoun
# ("## Lies the tabloids told", "**Lies about the bank**"), or standing alone.
# A heading holding a truth word ("## Lies and facts") is left to the R38 FAQ
# reading. Refusal only (D-69): a missing word leaves main's reading.
_HEADING_FALSITY_ADJECTIVES: frozenset[str] = frozenset({
    "wrong", "false", "incorrect", "inaccurate", "untrue", "invented",
    "fabricated", "bogus", "fake", "misleading", "made",
})
# Nouns that name CONTENT (what a report, a page or a rumour mill is made
# of). Refusal-driving for the R40 label and falsity-construction rules only.
_DISCOURSE_NOUNS: frozenset[str] = frozenset({
    "story", "stories", "account", "accounts", "claim", "claims", "report",
    "reports", "rumour", "rumours", "rumor", "rumors", "tale", "tales",
    "allegation", "allegations", "narrative", "narratives", "statement",
    "statements", "version", "versions", "figures", "numbers", "data",
    "details", "quote", "quotes", "quotation", "quotations", "headline",
    "headlines", "news", "testimony", "coverage", "interview", "interviews",
    "information", "article", "articles", "post", "posts", "page", "text",
    "document", "documents", "piece", "line", "lines", "word", "words",
    "facts", "evidence", "results", "statistics", "event", "events",
    "anecdote", "anecdotes", "legend", "legends",
})
_LIES_HEADING_NEXT: frozenset[str] = frozenset({
    "the", "a", "an", "about", "of", "told", "from", "by", "that", "we",
    "they", "you", "i", "he", "she", "it", "spread", "in", "and", "our",
    "his", "her", "their", "your", "my", "people", "on", "to", "behind",
})


def _r40_heading_label_denies(toks: tuple[str, ...]) -> bool:
    """True iff the heading-shaped line *toks* is a falsity LABEL in the R40
    shapes above. Look-alikes folded. Pure.

    CEILING: lexical shapes. "## Inventions of the press" and "## Tall
    tales" (no adjective, no "Lies" opener) still disown nothing (fail-open:
    "Inventions" heads honest history sections); "## False claims" over an
    honest section of corrected claims is refused (Error-A). Upgrade path: a
    document-structure parse that reads the section."""
    folded = [_confusable_fold(t) for t in toks]
    if set(folded) & _HEADING_TRUTH_TOKENS:
        return False
    for i, word in enumerate(folded):
        if word not in _HEADING_FALSITY_ADJECTIVES:
            continue
        # "made" counts only as "made up" ("## Made-up stories").
        noun_at = i + 2 if word == "made" else i + 1
        if word == "made" and folded[i + 1:i + 2] != ["up"]:
            continue
        if noun_at < len(folded) and folded[noun_at] in _DISCOURSE_NOUNS:
            return True
    return bool(folded) and folded[0] in {"lies", "lie"} and (
        len(folded) == 1 or folded[1] in _LIES_HEADING_NEXT)


_HEADING_LONG_MAX_TOKENS: int = 24


def _heading_lines_r40(text: str) -> list[tuple[int, int, bool, int]]:
    """(start, end, denies, level) for every R40 heading-shaped line of
    `_nfkc(text).strip()`: the `_heading_line_spans` lines, plus (H12) a
    standalone line of 13 to `_HEADING_LONG_MAX_TOKENS` tokens with no final
    ".", "!", "?" or ":" that asserts falsity (`_has_strong_denial_r40`). `level`
    is the number of leading "#" of a markdown heading, 0 for any other line.
    `denies` adds the R40 label shapes (`_r40_heading_label_denies`). Pure.

    CEILING: a denial label that runs on into prose on the same line ("Rumours
    we found to be false and the people who spread them. People talked.")
    is a sentence, not a heading, and disowns nothing (fail-open; R37 H12).
    A standalone 13-24 token line asserting falsity about something else
    disowns its section (Error-A). Upgrade path: a document-structure parse."""
    base = _nfkc(text).strip()
    lines = base.split("\n")
    out: list[tuple[int, int, bool, int]] = []
    offset = 0
    for i, line in enumerate(lines):
        start, end = offset, offset + len(line)
        offset = end + 1
        stripped = line.strip()
        if not stripped:
            continue
        toks = tuple(_tokenize(stripped))
        markdown = bool(_MARKDOWN_HEADING_RE.match(line))
        if markdown:
            shaped, long_line = True, False
        else:
            before_ok = i == 0 or not lines[i - 1].strip()
            after_ok = (i + 1 == len(lines) or not lines[i + 1].strip()
                        or bool(_LIST_ITEM_RE.match(lines[i + 1])))
            standalone = (bool(toks) and stripped[-1] not in ".!?:" and before_ok
                          and after_ok and not _LIST_ITEM_RE.match(line))
            shaped = standalone and len(toks) <= _HEADING_MAX_TOKENS
            long_line = (standalone and not shaped and len(toks) <= _HEADING_LONG_MAX_TOKENS
                         and _has_strong_denial_r40(toks))
        if not (shaped or long_line):
            continue
        denies = long_line or _heading_line_denies_r40(toks) or _r40_heading_label_denies(toks)
        level = len(stripped) - len(stripped.lstrip("#")) if markdown else 0
        out.append((start, end, denies, level))
    return out


def _heading_denied_r40(text: str, spans: list[tuple[int, int]]) -> list[bool]:
    """R40 (RED-TEAM-R37 H10/H11/H12): for each sentence span, True iff it sits
    in the scope of a denying R40 heading line. A MARKDOWN denying heading of
    level L reaches to the next markdown heading of level <= L, or to a
    deeper markdown heading that names the truth ("### The facts") and does
    not deny; a bare word line ("More"), a connective line ("And so") or a
    deeper sub-heading ("### The collapse") no longer ends it. Any other
    denying line keeps `_heading_denied`'s scope (to the next heading-shaped
    line). OR'd onto `_heading_denied` in `_source_unit_contexts`, so it can
    only add refusals (D-69). Pure.

    CEILING: a NON-markdown denying line ("Myths about the bank", "**Myths**")
    still ends at the next heading-shaped line of any kind, so "More" under it
    ends the scope (fail-open, R37 H10 plain-line form): a plain line has no
    level, and a plain-line section break is indistinguishable from it. An
    honest section under a markdown denying heading, introduced by a plain
    line or a deeper sub-heading without a truth word ("## Common myths ...
    ### Installation"), is refused (Error-A). Upgrade path: a
    document-structure parse with section levels."""
    lines = _heading_lines_r40(text)
    total = len(_nfkc(text).strip())
    scopes: list[tuple[int, int]] = []
    for k, (start, end, denies, level) in enumerate(lines):
        if not denies:
            continue
        scope_end = total
        for j in range(k + 1, len(lines)):
            j_start, _j_end, j_denies, j_level = lines[j]
            if level == 0:
                scope_end = j_start
                break
            if j_level and (j_level <= level or (
                    not j_denies and _folded(tuple(_tokenize(_nfkc(text).strip()[j_start:_j_end])))
                    & _HEADING_TRUTH_TOKENS)):
                scope_end = j_start
                break
        scopes.append((end, scope_end))
    return [any(b > lo and a < hi for lo, hi in scopes) for a, b in spans]


def _source_unit_contexts(source_text: str) -> list[_UnitContext]:
    """The units of `_source_units`, in the same order, each with its denial
    context, read by origin/main's rules EXACTLY (RED-TEAM-R42). Every
    function this reaches is pinned to origin/main by
    tests/red_team_moat/test_moat_r42_additive_structure.py; the R40 reading
    is `_source_unit_contexts_r40`, OR'd on top by `_match_denied`. Pure."""
    disowned = _disowned_lines(source_text)
    sentences = _split_sentences(source_text)
    sentence_tokens = [tuple(_tokenize(s)) for s in sentences]
    scope_start = _denial_scope_start(sentence_tokens)
    spans = _sentence_spans(source_text, sentences)
    cut = _strong_tokens(source_text, spans)
    strong = [_has_strong_denial(t) for t in cut]
    line_tokens = [tuple(tuple(_tokenize(line)) for line in sentence.split("\n") if line.strip())
                   for sentence in sentences]
    para_denied = _paragraph_denied(sentence_tokens, _paragraph_ids(source_text, spans), strong, cut,
                                    line_tokens)
    head_denied = _heading_denied(source_text, spans)
    out: list[_UnitContext] = []
    for s, sentence in enumerate(sentences):
        prefix: list[str] = []
        for unit in _re.split(r"\n+|;|[()]", sentence):
            if not unit.strip():
                continue
            toks = tuple(_tokenize(unit))
            out.append(_UnitContext(
                tokens=toks, prefix=tuple(prefix),
                disowned=bool(toks) and any(_within(toks, d) for d in disowned),
                previous=sentence_tokens[s - 1] if s > 0 else (),
                following=sentence_tokens[s + 1] if s + 1 < len(sentences) else (),
                scope_denied=s > scope_start,
                previous2=sentence_tokens[s - 2] if s > 1 else (),
                previous_line=(tuple(_tokenize(sentences[s - 1].strip().split("\n")[-1]))
                               if s > 0 else ()),
                context_denied=para_denied[s] or head_denied[s],
                previous_strong=strong[s - 1] if s > 0 else False,
                following_strong=strong[s + 1] if s + 1 < len(sentences) else False,
                paragraph_denied=para_denied[s], heading_denied=head_denied[s],
                sentence_index=s))
            prefix.extend(toks)
    return out


def _source_unit_contexts_r40(source_text: str) -> list[_UnitContext]:
    """The same units as `_source_unit_contexts`, with the R40 reading of
    their denial context: R40 strong flags (`_has_strong_denial_r40` on the
    R40 cut, `_strong_tokens_r40`), the R40 paragraph rule, the R40 heading
    scopes, and the same-line `suffix` the trailing rule reads. This reading
    need not refuse whenever main does: `_match_denied` ORs it onto main's
    reading, so it can only ADD refusals (D-69). Pure."""
    disowned = _disowned_lines(source_text)
    sentences = _split_sentences(source_text)
    sentence_tokens = [tuple(_tokenize(s)) for s in sentences]
    scope_start = _denial_scope_start(sentence_tokens)
    spans = _sentence_spans(source_text, sentences)
    cut = _strong_tokens_r40(source_text, spans)
    strong = [_has_strong_denial_r40(t) for t in cut]
    line_tokens = [tuple(tuple(_tokenize(line)) for line in sentence.split("\n") if line.strip())
                   for sentence in sentences]
    para_denied = _paragraph_denied_r40(sentence_tokens, _paragraph_ids(source_text, spans), strong, cut,
                                        line_tokens)
    head_denied = _heading_denied_r40_flat(source_text, spans)
    head_denied_r40 = _heading_denied_r40(source_text, spans)
    out: list[_UnitContext] = []
    for s, sentence in enumerate(sentences):
        prefix: list[str] = []
        # Same units, in the same order, as `_re.split(r"\n+|;|[()]", ...)`
        # (`_denial_units` checks it): split at line breaks first, then at
        # ";" / "(" / ")", so each unit knows which later units share its
        # line (R40 `suffix`).
        lined = [(li, tuple(_tokenize(unit)))
                 for li, line in enumerate(_re.split(r"\n+", sentence))
                 for unit in _re.split(r";|[()]", line) if unit.strip()]
        for k, (li, toks) in enumerate(lined):
            suffix = tuple(t for lj, later in lined[k + 1:] if lj == li for t in later)
            out.append(_UnitContext(
                tokens=toks, prefix=tuple(prefix),
                disowned=bool(toks) and any(_within(toks, d) for d in disowned),
                previous=sentence_tokens[s - 1] if s > 0 else (),
                following=sentence_tokens[s + 1] if s + 1 < len(sentences) else (),
                scope_denied=s > scope_start,
                previous2=sentence_tokens[s - 2] if s > 1 else (),
                previous_line=(tuple(_tokenize(sentences[s - 1].strip().split("\n")[-1]))
                               if s > 0 else ()),
                context_denied=para_denied[s] or head_denied[s] or head_denied_r40[s],
                previous_strong=strong[s - 1] if s > 0 else False,
                following_strong=strong[s + 1] if s + 1 < len(sentences) else False,
                suffix=suffix))
            prefix.extend(toks)
    return out


# H1 (2026-10-25): words that DENY what follows or what precedes them. Drives
# refusals only (D-69) — a missing word leaves today's behaviour, never a pass.
_DENIAL_TOKENS: frozenset[str] = _NEGATION_TOKENS | frozenset({
    "none", "nothing", "nobody", "hardly", "scarcely", "barely", "untrue",
    "false", "falsely", "dispute", "disputes", "disputed", "deny", "denies",
    "denied", "refute", "refutes", "refuted", "debunk", "debunked", "myth",
    "myths", "incorrect", "wrong", "fabricated", "fiction", "fallacy",
    "fallacies", "nonsense", "baseless", "nope",
    # R31-04 (2026-11-01): "That is a lie.", "Lies.", "Bogus.", "Fake." and
    # "Every word of this page is invented." "fake" was already a label word.
    # CEILING: "lie"/"lies" are also verbs ("the answers lie in ..."); such a
    # sentence next to a match is refused (Error-A), never passed.
    "lie", "lies", "bogus", "fake", "fakes", "invented", "fabrication",
    "fabrications", "hoax", "untruth", "untruths", "falsehood", "falsehoods",
    # R36 hole d (2026-11-14): "Pure fantasy.", "... was concocted.", "That is
    # a fairytale." Refusal only (D-69). Two-word forms ("made up", "fairy
    # tale") are matched in order by `_phrasal_denial`.
    "fantasy", "fantasies", "concocted", "concoction", "fairytale",
    "fairytales", "fictional", "fictitious", "unfounded", "hoaxes",
})

# R31-04: forward words that reach to the END of the text ("None of the
# following is true." six sentences above the claim).
_SCOPE_FORWARD_REFERENCES: frozenset[str] = frozenset({
    "following", "below", "hereafter", "hereunder",
})
# CEILING: a longer scope sentence ("We have checked every one of the claims
# listed below and none of them is true.") does not reach past the next
# sentence (fail-open). Upgrade path: clause-level scope detection.
_SCOPE_MAX_TOKENS: int = 12
# R31-04: a denial of the WHOLE text ("Every word of this page is invented.")
# needs a whole-text noun AND a determiner that makes it this/all of it.
_SCOPE_SELF_NOUNS: frozenset[str] = frozenset({
    "page", "document", "article", "text", "post", "piece",
})
_SCOPE_SELF_DETERMINERS: frozenset[str] = frozenset({
    "this", "every", "entire", "whole", "all",
})


# R34-05: intensifiers that pad a bare denial. Drives refusals only (D-69):
# used solely by the content-only test in _is_bare_denial, which needs a
# denial word present, so a missing word leaves today's behaviour.
# CEILING: a fixed list; an unlisted padding word ("a monstrous lie") still
# grounds (fail-open). Upgrade path: dialogue-act tagging, as _is_bare_denial.
_DENIAL_INTENSIFIERS: frozenset[str] = frozenset({
    "total", "totally", "utter", "utterly", "complete", "completely", "pure",
    "purely", "absolute", "absolutely", "outright", "downright", "blatant",
    "blatantly", "big", "fat", "huge", "flat", "flatly", "plain", "plainly",
    "simply", "entirely", "wholly", "obviously", "clearly", "just", "very",
    "another", "such", "damn", "bald", "barefaced", "shameless",
})


# R36 hole d: two-word denials, matched IN ORDER on folded tokens. "made up"
# is a denial unless the next word starts an object or complement of the
# constituting / reconciling / deciding senses ("made up of five members",
# "made up for lost time", "made up her mind", "made up the difference").
# Drives refusals only (D-69).
# CEILING: a fixed exclusion list. An honest "made up" followed by an unlisted
# object word ("made up lost ground") is refused (Error-A); a denial phrased
# with a listed word ("made up for the press") still grounds (fail-open).
# Upgrade path: a parser reading of the verb's complement.
_MADE_UP_NON_DENIAL_NEXT: frozenset[str] = frozenset({
    "of", "for", "to", "with", "the", "a", "an", "her", "his", "my", "their",
    "our", "your", "its", "mind", "minds", "some", "most", "much", "part",
    "half", "about", "around", "roughly", "nearly", "almost", "less", "more",
    "over", "ground", "time", "difference", "deficit", "shortfall", "loss",
    "losses", "gap",
    # R38 (RED-TEAM-R37 Error-A): a QUANTITY starts the constituting sense
    # ("Women made up 40 percent", "made up two thirds of funding"); digits
    # are matched by `_phrasal_denial` itself.
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty",
    "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "thousand",
    "million", "billion", "dozen", "third", "thirds", "quarter", "quarters",
    "fifth", "fifths", "percent", "per",
})
# R38: an adverb between "made up" and its object ("made up entirely of
# independent directors", "made up mostly of economists") is skipped, and the
# word after it decides. "The story is made up entirely." still denies: the
# adverb is followed by nothing.
_MADE_UP_ADVERBS: frozenset[str] = frozenset({
    "entirely", "mostly", "largely", "mainly", "primarily", "chiefly",
    "wholly", "partly", "partially", "exclusively", "solely",
    "predominantly", "overwhelmingly", "principally", "completely",
    "fully", "only", "just", "exactly", "approximately", "under",
})
_PHRASAL_DENIAL_PAIRS: frozenset[tuple[str, str]] = frozenset({
    ("fairy", "tale"), ("fairy", "tales"), ("make", "believe"),
})


def _phrasal_denial(tokens: tuple[str, ...]) -> bool:
    """True iff the ORDERED *tokens* hold a two-word denial ("made up",
    "fairy tale", "make believe"), look-alike letters folded. Pure."""
    folded = [_confusable_fold(t) for t in tokens]
    for i in range(len(folded) - 1):
        pair = (folded[i], folded[i + 1])
        if pair in _PHRASAL_DENIAL_PAIRS:
            return True
        if pair == ("made", "up") and not _made_up_takes_object(folded[i + 2:]):
            return True
    return False


def _made_up_takes_object(rest: list[str]) -> bool:
    """True iff the folded words after "made up" start an object or
    complement: a `_MADE_UP_NON_DENIAL_NEXT` word or a number, possibly after
    one `_MADE_UP_ADVERBS` adverb. Pure.

    CEILING: lexical. "The figures were made up 100 percent." reads as an
    object and grounds (fail-open; main 83a5cb9 has no "made up" rule at all);
    "made up wholly" + an unlisted object word is a denial (Error-A).
    Upgrade path: a parser reading of the verb's complement."""
    if rest and rest[0] in _MADE_UP_ADVERBS:
        rest = rest[1:]
    return bool(rest) and (rest[0] in _MADE_UP_NON_DENIAL_NEXT or rest[0].isdigit())


def _has_denial(tokens: tuple[str, ...]) -> bool:
    """True iff the ORDERED *tokens* hold a denial word or a two-word denial,
    look-alike letters folded. Pure."""
    if not isinstance(tokens, tuple):
        raise TypeError(f"_has_denial needs an ordered tuple of tokens, got {type(tokens).__name__}")
    return bool(_folded(tokens) & _DENIAL_TOKENS) or _phrasal_denial(tokens)


# R36 (2026-11-14): a STRONG denial asserts that something is FALSE, not merely
# that something is not so. A plain negator ("The bank did not pay a dividend.")
# is the most common word in honest prose, so it denies only when it points at
# the claim (`_unit_denied`'s adjacency rules). A falsity word is rare outside
# a denial, so it is read across the whole paragraph (`_paragraph_denied`) and
# in the next sentence with or without a back-reference word (R36 NEW-1).
# Drives refusals only (D-69): a missing word leaves the adjacency rules.
# "lie"/"lies" (also verbs: "the station lies on the windward side"), "wrong",
# "incorrect", "invented", "denied", "disputed" and "rumours" are deliberately
# NOT strong: each is routine in honest reporting or docs, and each still
# drives the adjacency rules through `_DENIAL_TOKENS` / the label list.
_STRONG_DENIAL_TOKENS: frozenset[str] = frozenset({
    "untrue", "untruth", "untruths", "falsehood", "falsehoods", "myth",
    "myths", "fabricated", "fabrication", "fabrications", "fictional",
    "fictitious", "fiction", "hoax", "hoaxes", "bogus", "baseless", "nonsense",
    "debunked", "fantasy", "fantasies", "concocted", "concoction", "fairytale",
    "fairytales", "unfounded",
})
# "false" / "fake" are strong only as a PREDICATE ("It is false that", "found
# to be false", "is a fake"): "returns False", "delete=False", "false
# positives" and "a fake object for tests" are honest and common.
_PREDICATIVE_DENIAL_TOKENS: frozenset[str] = frozenset({"false", "fake"})
# R38 (RED-TEAM-R37 Error-A): "When the strict flag is false, ...", "If the
# option value is false, ..." state a boolean, not a falsity. A code/value
# noun as the subject (within the three words before the copula) cancels the
# predicative reading. Narrows only the R36 predicative rule (main 83a5cb9 has
# none). CEILING: lexical. "The reported value is false." (a denial of a
# figure) grounds unless another rule fires (fail-open); an unlisted code
# noun ("When `strict` is false") is still refused (Error-A). Upgrade path: a
# code-span / prose split of the source.
_CODE_VALUE_NOUNS: frozenset[str] = frozenset({
    "flag", "flags", "option", "options", "setting", "settings", "parameter",
    "parameters", "param", "params", "variable", "variables", "field",
    "fields", "property", "properties", "attribute", "attributes", "bit",
    "bits", "boolean", "booleans", "bool", "value", "values", "predicate",
    "condition", "conditions", "expression", "toggle", "switch", "config",
    "argument", "arg", "key", "env",
})


def _code_value_subject(before: list[str]) -> bool:
    """True iff a `_CODE_VALUE_NOUNS` word is among the three words before the
    last copula in *before* (folded words preceding "false"/"fake"). Pure."""
    for j in range(len(before) - 1, max(-1, len(before) - 3), -1):
        if before[j] in _COPULAS:
            return bool(set(before[max(0, j - 3):j]) & _CODE_VALUE_NOUNS)
    return False
_COPULAS: frozenset[str] = frozenset({"is", "are", "was", "were", "be", "been", "being"})
# "did not happen", "never happened", "is not true", "never occurred",
# "none of this is true", "nothing here is true".
_EVENT_NEGATORS: frozenset[str] = frozenset({"not", "never", "none", "nothing"})
_EVENT_DENIAL_TARGETS: frozenset[str] = frozenset({"happen", "happened", "true", "occurred"})


def _has_strong_denial(tokens: tuple[str, ...]) -> bool:
    """True iff the ORDERED *tokens* assert falsity: a strong denial word, a
    two-word denial, a predicative "false"/"fake" (a copula within the two
    words before it), or "not"/"never"/"none"/"nothing" within the four
    words before happen/happened/true/occurred ("None of this is true."). Look-alikes folded. Pure.

    CEILING: lexical. A falsity statement about something ELSE in the same
    paragraph ("Prosecutors said the invoices were fabricated. <claim>.")
    refuses an honest claim (Error-A); a falsity statement in unlisted words
    ("Every line of it is invention.") still grounds unless an adjacency rule
    fires (fail-open). Upgrade path: a discourse model of what a denial targets.
    """
    if not isinstance(tokens, tuple):
        raise TypeError(f"_has_strong_denial needs an ordered tuple of tokens, got {type(tokens).__name__}")
    folded = [_confusable_fold(t) for t in tokens]
    if set(folded) & _STRONG_DENIAL_TOKENS or _phrasal_denial(tokens):
        return True
    for i, tok in enumerate(folded):
        if (tok in _PREDICATIVE_DENIAL_TOKENS and set(folded[max(0, i - 2):i]) & _COPULAS
                and not _code_value_subject(folded[:i])):
            return True
        if tok in _EVENT_DENIAL_TARGETS and set(folded[max(0, i - 4):i]) & _EVENT_NEGATORS:
            return True
    return False


def _has_strong_denial_r40(tokens: tuple[str, ...]) -> bool:
    """The R40 reading of a strong denial: `_has_strong_denial` (main's
    rules) or an R40 falsity construction (`_falsity_construction`). Read
    ONLY by the R40 denial reading (`_source_unit_contexts_r40`, R40 heading
    lines, `_trailing_denied`), never by main's (RED-TEAM-R42: widening
    `_has_strong_denial` in place also changed which headings main's
    `_strong_tokens` cuts out, a NEGATIVE use, and certified sources main
    refuses). Pure."""
    if _has_strong_denial(tokens):
        return True
    return _falsity_construction([_confusable_fold(t) for t in tokens])


# R40 (RED-TEAM-R37 H2-H6, H13): falsity statements in words or shapes the
# R36 strong list leaves out. Each is refusal-only (D-69): a missing word or
# shape leaves main's reading. All are read by `_has_strong_denial_r40` (the
# R40 reading only, R42), so they reach the R40 paragraph rule (R38 referent
# test two or more sentences away), the adjacent-sentence rule (R36 NEW-1),
# heading lines and the R40 same-sentence trailing rule.
#
# Unconditional: words with no common honest sense other than "false".
_R40_STRONG_TOKENS: frozenset[str] = frozenset({
    "apocryphal", "falsified", "falsify", "falsifies", "falsifying",
})
# "fabricate(s)/fabricating" also means "manufacture" ("The plant fabricates
# steel beams"), so it is a falsity only with no object, or with a content
# object within three words ("fabricates such stories", "is fabricating
# again"). Pronoun objects are left out: "fabricating it in-house" is
# manufacturing.
_FABRICATE_VERBS: frozenset[str] = frozenset({"fabricate", "fabricates", "fabricating"})
_FABRICATE_OBJECTS: frozenset[str] = _DISCOURSE_NOUNS | frozenset({
    "everything", "anything", "things", "stuff", "lies", "again", "such",
})
# Active "make up" with a CONTENT object ("The tabloid makes up stories");
# the constituting sense keeps its R36/R38 exemptions ("make up two thirds",
# "make up the numbers", "make up the bulk").
_MAKE_UP_VERBS: frozenset[str] = frozenset({"make", "makes", "making"})
# Predicate nouns that state falsity after a copula, with any subject
# ("It was all lies.", "<claim>, which is a lie.", "It is disinformation.").
_FALSITY_PREDICATE_NOUNS: frozenset[str] = frozenset({
    "lie", "lies", "misinformation", "disinformation", "untruths",
})
# Words that may sit between the copula and its predicate ("is a total lie",
# "was all lies", "is nothing but lies", "is pure invention").
_PREDICATE_PADDING: frozenset[str] = _DENIAL_INTENSIFIERS | frozenset({
    "a", "an", "all", "nothing", "but", "mostly", "largely", "partly", "also",
    "just", "only", "so", "itself", "themselves", "likely", "probably",
})
# Participles/adjectives that state falsity only of CONTENT ("The account was
# invented.", "The figures were doctored.", "What comes after is invented.");
# "The telephone was invented in 1876." has no content subject and is honest.
_CONTENT_FALSITY_PREDICATES: frozenset[str] = frozenset({
    "invented", "imagined", "imaginary", "inaccurate", "doctored", "faked",
    "manufactured", "embellished", "concocted", "fabricated",
})
_UP_FALSITY_VERBS: frozenset[str] = frozenset({
    "cooked", "dreamed", "dreamt", "thought", "conjured", "whipped",
})
# Verdict verbs that predicate "false"/"fake" with no copula ("Reporters
# called it false.", "proven false", "rated it false").
_VERDICT_VERBS: frozenset[str] = frozenset({
    "called", "call", "calls", "deemed", "deem", "deems", "ruled", "rated",
    "rates", "labelled", "labeled", "branded", "declared", "judged", "proved",
    "proven", "shown", "found", "considered", "dismissed", "exposed",
    "revealed", "pronounced",
})
# After "<verdict verb> ... false", the next token must end the clause; "found
# false positives" is honest.
_CLAUSE_END_NEXT: frozenset[str] = frozenset({
    "and", "or", "but", "by", "after", "because", "since", "as", "when",
    "while", "in", "at", "on", "for", "that", "which", "citing", "too",
    "also", "again", "outright", "entirely",
})
# "falsely" + a reporting verb ("falsely reported this"); "falsely accused"
# reports a wrongful accusation and is left alone.
_REPORTING_VERBS: frozenset[str] = frozenset({
    "reported", "reports", "report", "reporting", "claimed", "claims",
    "claim", "claiming", "stated", "states", "said", "says", "wrote",
    "written", "alleged", "alleges", "described", "presented", "portrayed",
    "published", "attributed", "quoted", "asserted", "asserts", "suggested",
})
# "did not occur", "never took place", "None of it is real."
_R40_EVENT_TARGETS: frozenset[str] = frozenset({"occur", "occurs"})
_TAKE_FORMS: frozenset[str] = frozenset({"take", "takes", "took", "taken", "taking"})
_COMES_FORMS: frozenset[str] = frozenset({"comes", "come", "coming"})
_COMES_FORWARD_NEXT: frozenset[str] = frozenset({"after", "next", "below", "later", "afterwards"})


def _forward_free_relative(words: list[str]) -> bool:
    """True iff folded *words* hold a forward-pointing free relative: "what
    follows", "all that follows", "what comes after/next/below". Pure."""
    for i, w in enumerate(words):
        heads = set(words[max(0, i - 2):i]) & _FOLLOWS_RELATIVE_HEADS
        if w == "follows" and heads:
            return True
        if (w in _COMES_FORMS and heads and i + 1 < len(words)
                and words[i + 1] in _COMES_FORWARD_NEXT):
            return True
    return False


# R40b: the `_DEICTIC_REFERENT_TOKENS` words that can be the subject of a
# negated EVENT and point at other content ("It never took place.", "The tale
# I tell did not occur."). The content-material nouns are left out: data,
# figures or a document do not "take place", and "The security review of the
# data migration never took place last quarter." is an honest non-event.
_EVENT_POINTING_TOKENS: frozenset[str] = _DEICTIC_REFERENT_TOKENS - frozenset({
    "figures", "numbers", "data", "details", "quote", "quotes", "quotation",
    "headline", "headlines", "news", "testimony", "coverage", "interview",
    "source", "sources", "information", "material", "item", "items", "page",
    "post", "article", "text", "document", "piece",
})


def _event_negation_points(folded: list[str], verb_at: int, last: int, reach: int) -> bool:
    """R40b: True iff an event negation ("did not occur", "never took place")
    whose verb starts at *verb_at* and ends at *last* states FALSITY rather
    than a non-event: a negator within *reach* words before the verb, and
    either the clause ends at the verb ("It never took place.", "The launch
    did not occur.") or the words from the subject to the verb point at other
    content (`_EVENT_POINTING_TOKENS`, or a demonstrative "that": "It ...",
    "None of it ...", "The tale I tell ...", "The event ...", "What follows
    ..."). An event subject with an
    adjunct after the verb ("The planned follow-up wave never took place
    because funding ended.", "The security review never took place last
    quarter.") reports a non-event and is honest: on the error_a corpus that
    shape alone cost 54 grounded claims (reports/R40b-NARROWING.md). Main's
    "never happened" rule is unchanged. Pure.

    CEILING: lexical. Fail-open: a non-pointing subject plus any adjunct ("The
    launch never took place in May.", "The audit did not occur last year.")
    is not strong, so it reaches only the plain adjacency rules, as on main
    (no R40 rule read it before R40). Error-A: a bare clause-final non-event
    ("The follow-up wave never took place.") or a pointing word within six
    words before the negator ("Funding ended this year, so the wave never took
    place in May.") still refuses its neighbours. Upgrade path: a clause parse
    binding the negated event to its subject."""
    negs = [k for k in range(max(0, verb_at - reach), verb_at) if folded[k] in _EVENT_NEGATORS]
    if not negs:
        return False
    if last + 1 >= len(folded):
        return True
    window = folded[max(0, negs[0] - 6):verb_at]
    return bool(set(window) & _EVENT_POINTING_TOKENS) or any(
        w == "that" and (k == 0 or (k + 1 < len(window) and window[k + 1] in _THAT_DEMONSTRATIVE_NEXT))
        for k, w in enumerate(window))


def _falsity_construction(folded: list[str]) -> bool:
    """True iff the ordered, look-alike-folded *folded* words state falsity in
    one of the R40 shapes above. Pure.

    CEILING: lexical shapes, not a parse. Fail-open: a falsity statement in
    other words ("Every claim here is a figment.", "None of it checks out.")
    or a content subject outside `_DISCOURSE_NOUNS` ("The memo was
    invented.") still grounds unless another rule fires. Error-A: an honest
    sentence in these shapes sharing a paragraph with a claim it refers to
    (R38 referent test), or adjacent to any claim, refuses that claim -- e.g.
    "The figures were doctored by the old board." next to a claim, "It is a
    lie that banks never fail.", "The tabloid makes up stories for children.",
    "The hypothesis was falsified." Upgrade path: a discourse/coreference
    model of what a denial targets."""
    if set(folded) & _R40_STRONG_TOKENS:
        return True
    n = len(folded)
    for i, w in enumerate(folded):
        nxt = folded[i + 1] if i + 1 < n else None
        if w == "trumped" and nxt == "up":
            return True
        if w in _FABRICATE_VERBS and (nxt is None or set(folded[i + 1:i + 4]) & _FABRICATE_OBJECTS):
            return True
        if (w in _MAKE_UP_VERBS and nxt == "up" and i + 2 < n
                and folded[i + 2] not in _MADE_UP_NON_DENIAL_NEXT
                and set(folded[i + 2:i + 4]) & _DISCOURSE_NOUNS):
            return True
        if w == "falsely" and set(folded[i + 1:i + 3]) & _REPORTING_VERBS:
            return True
        if w in _R40_EVENT_TARGETS and _event_negation_points(folded, i, i, 4):
            return True
        if (w == "place" and i > 0 and folded[i - 1] in _TAKE_FORMS
                and _event_negation_points(folded, i - 1, i, 5)):
            return True
        if (w == "real" and set(folded[max(0, i - 4):i]) & _EVENT_NEGATORS
                and (folded[i - 1] in _COPULAS
                     or (i > 1 and folded[i - 1] in {"not", "never"} and folded[i - 2] in _COPULAS))
                and (nxt is None or nxt in _CLAUSE_END_NEXT)):
            return True
        if (w in _PREDICATIVE_DENIAL_TOKENS and set(folded[max(0, i - 3):i]) & _VERDICT_VERBS
                and (nxt is None or nxt in _CLAUSE_END_NEXT)):
            return True
        if w in _COPULAS:
            j = i + 1
            while j < n and folded[j] in _PREDICATE_PADDING:
                j += 1
            if j >= n:
                continue
            head = folded[j]
            padding = folded[i + 1:j]
            if head in _FALSITY_PREDICATE_NOUNS:
                return True
            # "is invention" / "is pure invention", not "is an invention of".
            if head in {"invention", "inventions"} and not set(padding) & {"a", "an"}:
                return True
            subject = folded[max(0, i - 6):i]
            content_subject = bool(set(subject) & _DISCOURSE_NOUNS) or _forward_free_relative(subject)
            if not content_subject:
                continue
            if head in _CONTENT_FALSITY_PREDICATES:
                return True
            if head in _UP_FALSITY_VERBS and j + 1 < n and folded[j + 1] == "up":
                return True
    return False


def _is_bare_denial(tokens: tuple[str, ...]) -> bool:
    """A short sentence that is nothing but a denial: <= 3 tokens with a denial
    word ("Lies.", "Not so."), or <= 8 tokens at least half of which are
    denial words ("No, not at all, sir, never."). Pure.

    CEILING: a length/ratio cut. An honest short negative ("Not always.") is
    refused (Error-A); a longer, wordier reply stays open (fail-open).
    Upgrade path: dialogue-act tagging."""
    if not tokens or not _has_denial(tokens):
        return False
    if len(tokens) <= 3:
        return True
    # RUN-2026-11-04 (fence_unclosed_then_fence): "That is a lie." (4 tokens,
    # 1 denial word) slipped under both cuts while "That is false." (3) did
    # not. A sentence whose CONTENT words are all denial words is bare,
    # whatever its stop-word padding. Refusal only (D-69).
    # CEILING: an honest correction ("He said it survived. That is a lie.
    # <claim>.") refuses the claim after it (Error-A), as "That is false."
    # already did. Upgrade path: a discourse model of what a denial targets.
    # R34-05: intensifiers ("a total lie", "an utter lie", "a big fat lie")
    # are dropped first so one adjective cannot buy a denial back its claim.
    content = [t for t in _content_words(list(tokens))
               if _confusable_fold(t) not in _DENIAL_INTENSIFIERS]
    if content and all(_confusable_fold(t) in _DENIAL_TOKENS for t in content):
        return True
    hits =sum(1 for t in tokens if _confusable_fold(t) in _DENIAL_TOKENS or t in _DENIAL_TOKENS)
    return len(tokens) <= 8 and 2 * hits >= len(tokens)


def _denial_scope_start(sentence_tokens: list[tuple[str, ...]]) -> int:
    """Index of the first sentence that denies AND points to everything after
    it ("None of the following is true.", "All claims below are false.") or
    to the whole text ("Every word of this page is invented."), or
    len(sentence_tokens) when none does. Every later sentence is denied. Pure.

    CEILING: no end of scope. An honest "This does not apply to the cases
    below." refuses the rest of the source (Error-A). Upgrade path: section
    boundaries from a document-structure parse.
    """
    for i, toks in enumerate(sentence_tokens):
        vocab = set(toks)
        # A SHORT sentence only (<= _SCOPE_MAX_TOKENS): the splitter welds
        # long runs of real documents (tables, code, lists) into one
        # "sentence", where a "not" and a "below" co-occur by accident and
        # would disown the rest of the page (measured on the usage genres:
        # sentence 10 of 240 of the alpha guide).
        if len(toks) <= _SCOPE_MAX_TOKENS and _has_denial(toks) and (
                vocab & _SCOPE_FORWARD_REFERENCES
                or (vocab & _SCOPE_SELF_NOUNS and vocab & _SCOPE_SELF_DETERMINERS)):
            return i
    return len(sentence_tokens)

# A following sentence that points BACK ("that", "this", ...) and denies.
_BACK_REFERENCES: frozenset[str] = frozenset({
    "that", "this", "it", "these", "those", "which", "above", "foregoing",
})

# A previous sentence that points FORWARD ("the following", "below") and denies.
_FORWARD_REFERENCES: frozenset[str] = frozenset({
    "following", "below", "next", "this", "these", "here", "hereafter",
    # R36 NEW-3: "What follows never happened ..." Refusal only (D-69). Not
    # added to _SCOPE_FORWARD_REFERENCES: an honest "The procedure follows the
    # RFC, not the draft." would then disown the rest of the source.
    "follows",
})
# R38 (RED-TEAM-R37 Error-A): "follows" points forward only as the verb of a
# free relative ("What follows ...", "all that follows", "everything that
# follows"), not as an ordinary verb ("The procedure follows the RFC, not the
# draft."). Narrows only the R36 addition: main 83a5cb9 had no "follows".
_FOLLOWS_RELATIVE_HEADS: frozenset[str] = frozenset({
    "what", "whatever", "that", "which", "all", "everything", "anything",
})


def _points_forward(tokens: tuple[str, ...]) -> bool:
    """True iff *tokens* hold a forward-reference word ("following",
    "below", "this", ...), or "follows" with a free-relative head within the
    two words before it. Look-alikes folded. Pure.

    CEILING: a "follows" whose relative head is further back ("What is set
    out and follows ...") does not point (fail-open, as on main 83a5cb9);
    "The step that follows the audit is not optional." points (Error-A).
    Upgrade path: a clause parse."""
    folded = [_confusable_fold(t) for t in tokens]
    if set(folded) & (_FORWARD_REFERENCES - {"follows"}):
        return True
    return any(w == "follows" and set(folded[max(0, i - 2):i]) & _FOLLOWS_RELATIVE_HEADS
               for i, w in enumerate(folded))


def _points_forward_r40(tokens: tuple[str, ...]) -> bool:
    """The R40 reading (RED-TEAM-R37 H13): `_points_forward`, or "what comes
    after/next/below" (`_forward_free_relative`). R40 reading only. Pure."""
    return _points_forward(tokens) or _forward_free_relative([_confusable_fold(t) for t in tokens])


def _unit_denied(ctx: _UnitContext, match_start: int) -> bool:
    """True iff the text around a match at *match_start* in *ctx* denies it.
    The rules, their order and their CEILINGs live in `_unit_denial_reason`;
    this is exactly `reason is not None`. Pure."""
    return _unit_denial_reason(ctx, match_start) is not None


# Rule codes returned by `_unit_denial_reason` (REASONS-FOR-REFUSAL). The
# report names the rule; the verdict reads only "is there one".
DENIAL_DISOWNED_LIST = "disowned_list"
DENIAL_SCOPE_SENTENCE = "scope_sentence"
DENIAL_CONTEXT = "paragraph_or_heading"
# The two halves of DENIAL_CONTEXT, told apart by the DISPLAY only.
DENIAL_PARAGRAPH = "paragraph"
DENIAL_HEADING = "heading"
DENIAL_SAME_SENTENCE = "same_sentence"
DENIAL_PREVIOUS = "previous_sentence"
DENIAL_PREVIOUS_LINE = "previous_line"
DENIAL_PREVIOUS2 = "two_sentences_back"
DENIAL_FOLLOWING_STRONG = "next_sentence_falsity"
DENIAL_PREVIOUS_STRONG = "previous_sentence_falsity"
DENIAL_FOLLOWING = "next_sentence_points_back"


def _unit_denial_reason(ctx: _UnitContext, match_start: int) -> str | None:
    """The rule that denies a match at *match_start* in *ctx*, or None.

    H1: a denial word anywhere before the match in the same sentence (across
    the unit splits, and beyond `_SPAN_HEDGE_LOOKBACK`); a previous sentence
    that denies and points forward ("We dispute the following.", "This never
    happened as described below.") or is a bare short denial ("Hardly."); or a
    following sentence that denies and points back ("None of that happened.").
    Pure. Refusal only (D-69): a missing word leaves today's behaviour.

    CEILING: lexical, not referential. Over-refuses (Error-A) any same-sentence
    denial of something unrelated ("Although X was not slow; Y ...") and any
    forward/back-pointing denial next door ("This does not apply to Z. <claim>").
    Under-refuses (fail-open) a denial two or more sentences away, a denial word
    not in `_DENIAL_TOKENS` ("Every word below is invented."), and a previous
    sentence that denies without a forward reference word. Upgrade path: a
    discourse/coreference model of what a denial targets.
    """
    if ctx.disowned:
        return DENIAL_DISOWNED_LIST
    if ctx.scope_denied:
        return DENIAL_SCOPE_SENTENCE
    if ctx.context_denied:
        return DENIAL_CONTEXT
    before = tuple(ctx.prefix) + tuple(ctx.tokens[:match_start])
    if _has_denial(before):
        return DENIAL_SAME_SENTENCE
    if _has_denial(ctx.previous) and (
            _points_forward(ctx.previous) or _is_bare_denial(ctx.previous)):
        return DENIAL_PREVIOUS
    # RUN-2026-11-04 (prev_denial_stray): one short sentence between the denial
    # and the claim ("None of this is true. Use `z`. <claim>.") hid it. The same
    # previous-sentence rule now also reads the sentence before that.
    # CEILING: two sentences back only; a denial three or more sentences above
    # that is not a scope sentence (`_denial_scope_start`) still grounds
    # (fail-open). Error-A: a forward-pointing denial two sentences above an
    # honest claim it does not target is refused. Upgrade path: a discourse
    # model of what a denial targets.
    # RUN-2026-11-04 (fence_unclosed_then_fence): the splitter welds lines into
    # one sentence, so "```\nls\nThat is a lie." is the 6-token sentence
    # "``` ls That is a lie", no longer a bare denial. Its LAST LINE is read
    # with the same bare-denial rule. Refusal only (D-69).
    # CEILING: last line only. (R34 corrected this note: "That is a lie.\nls
    # <claim>" is NOT open -- the denial ends its own sentence, so previous2
    # reads it; probes with and without the period are refused.) What stays
    # open is a denial line with two or more further lines/sentences welded
    # or placed before the claim (R34-06, three back). Upgrade path: split
    # sentences at fence / line boundaries.
    if _is_bare_denial(ctx.previous_line):
        return DENIAL_PREVIOUS_LINE
    if _has_denial(ctx.previous2) and (
            _points_forward(ctx.previous2) or _is_bare_denial(ctx.previous2)):
        return DENIAL_PREVIOUS2
    # R36 NEW-1: a falsity statement in the NEXT sentence denies the claim
    # with or without a back-reference word ("<claim>. The story was
    # fabricated."); the paragraph rule misses it across a blank line.
    if ctx.following_strong is None or ctx.previous_strong is None:
        raise ValueError("_UnitContext strong-denial flags were not computed")
    if ctx.following_strong:
        return DENIAL_FOLLOWING_STRONG
    if ctx.previous_strong:
        return DENIAL_PREVIOUS_STRONG
    following = set(ctx.following)
    if not _has_denial(ctx.following):
        return None
    if _is_bare_denial(ctx.following):
        return DENIAL_FOLLOWING
    # H2: a bare short reply right after ("No.", "Not so.", "Untrue.") denies
    # the sentence before it, back-reference or not.
    # CEILING: a 3-token cut. A longer bare reply ("No, not at all, sir.")
    # stays open (fail-open); an honest short negative after the claim
    # ("Not always.") is refused (Error-A). Upgrade path: dialogue-act tagging.
    if len(ctx.following) <= 3 or bool(following & _BACK_REFERENCES):
        return DENIAL_FOLLOWING
    return None


def _unit_denied_r40(ctx: _UnitContext, match_start: int) -> bool:
    """The R40 reading of `_unit_denied`: main's rules on *ctx*, or a previous
    sentence (one or two back) that denies and points forward by a free
    relative ("What comes after is untrue.", `_forward_free_relative`, H13).
    Equal to `_unit_denied` with `_points_forward_r40`, since main's rule
    reads `_points_forward` only positively. R40 reading only. Pure."""
    if _unit_denied(ctx, match_start):
        return True
    return any(_has_denial(p) and _forward_free_relative([_confusable_fold(t) for t in p])
               for p in (ctx.previous, ctx.previous2))


def _trailing_denied(ctx: _UnitContext, match_end: int, own: frozenset[str]) -> bool:
    """R40 (RED-TEAM-R37 H1): True iff the words AFTER a match ending at
    *match_end* -- the rest of its unit plus the later units of its sentence
    on the same line (`ctx.suffix`) -- assert falsity (`_has_strong_denial`):
    "<claim>, which is a myth.", "<claim> (fabricated).", "<claim> - a
    complete fabrication.", "| <claim> | debunked |". Words in *own* (the
    claim's own tokens, on the anchor path where the window is shorter than
    the claim) are skipped, so a claim that itself states a falsity is not
    refused by its own words. Pure. Refusal only (D-69).

    Same strength as the R36 NEW-1 next-sentence rule, one boundary closer: a
    falsity word in the next sentence already refuses with no referent test,
    so the same word after a comma does too.

    CEILING: falsity statements only. A plain trailing negator ("<claim>, not
    in April") is left to the polarity rule, which already refuses it; a
    trailing denial in a non-strong word ("<claim>, which is wrong.", "|
    <claim> | false |") still grounds (fail-open). Error-A: an honest sentence
    that names a falsity after the claim ("<claim>, ending the myth that
    banks never fail.") is refused. Upgrade path: a clause parse binding the
    falsity predicate to its subject."""
    after = tuple(t for t in tuple(ctx.tokens[match_end:]) + ctx.suffix if t not in own)
    return bool(after) and _has_strong_denial_r40(after)


# R40 (RED-TEAM-R37 H7): the comparison copy that the denial tests ALSO read.
# Content is never rewritten: this copy only feeds a second, OR'd run of the
# refusal tests (D-69), so it can add refusals and never remove one. It maps
# look-alike letters outside `_DENIAL_CONFUSABLES` (Latin alpha, dotless i,
# small capitals, Greek lunate sigma, Armenian o ...), strips combining marks
# from the letter they sit on ("fábricated"), and removes format / filler
# characters (zero-width space, soft hyphen, word joiner, combining grapheme
# joiner, Hangul fillers) that sit INSIDE a word, so "fabri​cated" reads
# as one word. Removal only between word characters keeps every sentence and
# unit boundary where it was, which the token alignment below relies on.
# Why a second run instead of widening `_confusable_fold`: the fold also feeds
# the R38 carve-outs (code nouns, "made up of", FAQ headings, premodifiers,
# the heading allow list), where a wider fold would EXEMPT text main refuses.
# CEILING: a fixed look-alike map (Latin/Greek/Armenian/Cyrillic letters that
# render as ASCII letters), not the full TR39 confusables skeleton; an
# unmapped look-alike still grounds (fail-open). Removing combining marks
# folds accents for the DENIAL tests only (English denial words), never for
# matching. Upgrade path: a TR39 skeleton pass over this copy.
_VIEW_CONFUSABLES: dict[int, str] = str.maketrans({
    "ɑ": "a", "Ɑ": "a", "ı": "i", "ɩ": "i", "Ɩ": "i",
    "ɪ": "i", "ʟ": "l", "ᴏ": "o", "ᴄ": "c", "ꜱ": "s",
    "ᴜ": "u", "ᴠ": "v", "ᴡ": "w", "ᴢ": "z", "ᴀ": "a",
    "ʙ": "b", "ᴅ": "d", "ᴇ": "e", "ꜰ": "f", "ɢ": "g",
    "ʜ": "h", "ᴊ": "j", "ᴋ": "k", "ᴍ": "m", "ɴ": "n",
    "ᴘ": "p", "ʀ": "r", "ᴛ": "t", "ʏ": "y", "ɛ": "e",
    "Ɛ": "e", "ɔ": "o", "Ɔ": "o", "ϲ": "c", "Ϲ": "c",
    "ϳ": "j", "օ": "o", "ս": "u", "հ": "h", "ѵ": "v",
    "һ": "h", "ԁ": "d", "ԛ": "q", "ɡ": "g", "ӏ": "l",
})
_VIEW_FILLERS: frozenset[str] = frozenset({"ᅟ", "ᅠ", "ㅤ", "ﾠ"})


def _view_drops_mark(ch: str) -> bool:
    """True iff *ch* is a combining mark (Mn/Me). Pure."""
    return unicodedata.category(ch) in {"Mn", "Me"}


def _view_drops_joiner(ch: str) -> bool:
    """True iff *ch* is a format character or a Hangul filler. Pure."""
    return unicodedata.category(ch) == "Cf" or ch in _VIEW_FILLERS


def _is_word_char(ch: str) -> bool:
    """True iff *ch* is matched by `\\w` (as the tokenizer reads it). Pure."""
    return ch.isalnum() or ch == "_"


def _comparison_view(text: str) -> str:
    """The R40 comparison copy of *text* (see `_VIEW_CONFUSABLES`). Pure; the
    caller's text is never replaced by it."""
    chars = list(unicodedata.normalize("NFD", _nfkc(text)).casefold())
    keep: list[str] = []
    for k, ch in enumerate(chars):
        if _view_drops_mark(ch) or _view_drops_joiner(ch):
            left = keep[-1] if keep else ""
            right = next((c for c in chars[k + 1:] if not (_view_drops_mark(c) or _view_drops_joiner(c))), "")
            if _view_drops_mark(ch) and _is_word_char(left):
                continue
            if _view_drops_joiner(ch) and _is_word_char(left) and _is_word_char(right):
                continue
        keep.append(ch)
    return "".join(keep).translate(_VIEW_CONFUSABLES)


def _view_token(tok: str) -> str:
    """*tok* (a `_tokenize` token) as the comparison copy spells it. Pure."""
    s = "".join(ch for ch in unicodedata.normalize("NFD", tok).casefold()
                if not (_view_drops_mark(ch) or _view_drops_joiner(ch)))
    return _nfkc(s.translate(_VIEW_CONFUSABLES)).casefold()


@dataclass(frozen=True)
class _ViewUnit:
    """The comparison-copy unit aligned with one original unit. `ctx` None
    means the alignment failed, which `_match_denied` reads as DENIED
    (fail closed). `index[i]` is the copy token holding original token i."""
    ctx: _UnitContext | None
    index: tuple[int, ...] = ()


def _align_tokens(original: tuple[str, ...], view: tuple[str, ...]) -> tuple[int, ...] | None:
    """Map each original token to the view token holding it: every view token
    must be the concatenation of consecutive original tokens as the view
    spells them. None when they do not line up. Pure."""
    index: list[int] = []
    j, acc = 0, ""
    for tok in original:
        if j >= len(view):
            return None
        index.append(j)
        acc += _view_token(tok)
        if acc == view[j]:
            j, acc = j + 1, ""
        elif not view[j].startswith(acc):
            return None
    return tuple(index) if j == len(view) and not acc else None


def _view_unit_contexts(source_text: str, contexts: list[_UnitContext]) -> list[_ViewUnit | None]:
    """For each of *contexts* (`_source_unit_contexts_r40(source_text)`), its
    comparison-copy unit, or None for every unit when the copy is the text
    itself (nothing to fold). Pure.

    CEILING: when the copy's units or tokens do not line up with the
    original's (a contraction split by an invisible character, "ca​nnot"),
    the unit is read as DENIED (fail closed, Error-A on such text). Upgrade
    path: character-offset alignment."""
    view = _comparison_view(source_text)
    if view == _nfkc(source_text).casefold():
        return [None] * len(contexts)
    view_contexts = _source_unit_contexts_r40(view)
    if len(view_contexts) != len(contexts):
        return [_ViewUnit(None)] * len(contexts)
    out: list[_ViewUnit | None] = []
    for ctx, vctx in zip(contexts, view_contexts):
        index = _align_tokens(ctx.tokens, vctx.tokens)
        out.append(_ViewUnit(vctx, index) if index is not None else _ViewUnit(None))
    return out


@dataclass(frozen=True)
class _DenialUnit:
    """One source unit under both denial readings (RED-TEAM-R42): `main`,
    origin/main's reading exactly (`_source_unit_contexts`); `r40`, the R40
    reading (`_source_unit_contexts_r40`); `view`, its R40 comparison-copy
    unit (`_view_unit_contexts`). Same tokens in both readings."""
    main: _UnitContext
    r40: _UnitContext
    view: _ViewUnit | None
    e1_context: bool


_E1_UP_VERBS = frozenset({"make", "makes", "made", "making", "cook", "cooks", "cooked", "cooking",
                          "dream", "dreams", "dreamed", "dreamt", "dreaming"})
_E1_PARTICIPLES = frozenset({"made", "cooked", "dreamed", "dreamt"})


def _e1_falsity(tokens: tuple[str, ...]) -> bool:
    """Pronoun-subject or object phrasal falsity, solely for additive refusal.

    CEILING: lexical, not coreference: an unrelated pronoun can refer to a
    physical object (Error-A); unlisted verbs and intervening modifiers can
    evade it (fail-open). Zero-width and soft-hyphen verb breaks, long relative
    clauses, acquisition/deal objects, whipped/conjured/thought up, "the
    following", distant later paragraphs, unlisted reporting frames and purpose
    verbs, comma-following clauses, and passive "made up to deceive" remain
    open. A parser and discourse model are the upgrade path.
    """
    words = [_confusable_fold(t) for t in tokens]
    for i, word in enumerate(words):
        if word not in _E1_UP_VERBS:
            continue
        if i + 1 < len(words) and words[i + 1] == "up":
            # The active post-particle object must name discourse content.
            rest = words[i + 2:i + 5]
            object_words = rest[:]
            if object_words and object_words[0] in {"the", "a", "an"}:
                object_words = object_words[1:]
            if object_words and object_words[0] == "whole":
                object_words = object_words[1:]
            if (rest and rest[0] != "of" and rest[:2] != ["the", "numbers"]
                    and ((object_words and object_words[0] in _DISCOURSE_NOUNS)
                         or rest[:3] == ["the", "whole", "thing"])):
                return True
            # Preserve constituting and "made up to ..." idioms.
            for start in range(i) if not rest or (rest[0] != "of" and not (word == "made" and rest[0] == "to")) else ():
                if start and words[start - 1] not in {"but", "and", "yet", "however", "frankly", "truth", "said", "say", "says", "reported"}:
                    continue
                for subject in (("that", "one"), ("this", "one"), ("that",), ("this",), ("it",), ("these",), ("those",),
                                ("all", "of", "it"), ("the", "whole", "thing")):
                    tail = words[start + len(subject):i]
                    auxiliaries = {"is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "will", "may", "might", "must", "could", "would", "should", "can", "got"}
                    modifiers = {"all", "just", "then", "entirely", "completely", "simply", "really", "totally"}
                    if (tuple(words[start:start + len(subject)]) == subject and tail
                            and any(w in auxiliaries for w in tail)
                            and all(w in auxiliaries | modifiers or w.endswith("ly") for w in tail)
                            and word in _E1_PARTICIPLES):
                        return True
        # Active split object, with a terminal or bounded adjunct after 'up'.
        for j in range(i + 2, min(i + 6, len(words))):
            obj = words[i + 1:j]
            valid = (tuple(obj) in {("it",), ("that",), ("this",), ("these",), ("those",),
                                    ("it", "all"), ("all", "of", "it"), ("all", "that"),
                                    ("everything",), ("stuff",), ("the", "whole", "thing")}
                     or bool(set(obj) & _DISCOURSE_NOUNS))
            after = words[j + 1:]
            weekdays = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
            terminal = (not after or (after[0] == "by" and len(after) > 1)
                        or (len(after) == 1 and (after[0].endswith("ly") or after[0] == "wholesale"))
                        or after[:3] in (["out", "of", "thin"], ["out", "of", "whole"], ["out", "of", "nothing"])
                        or after[:2] == ["as", "a"]
                        or (len(after) >= 2 and after[0] == "to" and after[1] in {"sell", "deceive", "mislead", "trick", "fool"})
                        or (len(after) == 1 and after[0] in {"again", "yesterday", "today", "tomorrow"})
                        or (len(after) == 2 and (
                            (after[0] == "in" and len(after[1]) == 4 and after[1].isdigit())
                            or (after[0] == "on" and after[1] in weekdays)
                            or (after[0] in {"last", "this", "next"}
                                and after[1] in weekdays | {"week", "month", "year", "morning", "evening"}))))
            if words[j] == "up" and valid and terminal:
                return True
    return False


def _e1_contexts(source_text: str) -> list[bool]:
    """New paragraph and adjacent-sentence flags; never alter R40's flags."""
    sentences = _split_sentences(source_text)
    spans = _sentence_spans(source_text, sentences)
    paragraphs = _paragraph_ids(source_text, spans)
    flags = [any(_e1_falsity(tuple(_tokenize(clause))) for clause in
                 _re.split(r";|,\s*(?:but|and)\s+", s, flags=_re.IGNORECASE)) for s in sentences]
    return [((i > 0 and flags[i - 1]) or (i + 1 < len(flags) and flags[i + 1])
             or any(i != j and flags[j] and bool(paragraphs[i] & paragraphs[j])
                    for j in range(len(flags)))) for i in range(len(flags))]


def _denial_units(source_text: str) -> list[_DenialUnit]:
    """Every unit of *source_text* under both denial readings. Raises if the
    two readings do not split the text into the same units: the OR in
    `_match_denied` is only sound unit by unit. Pure."""
    main = _source_unit_contexts(source_text)
    r40 = _source_unit_contexts_r40(source_text)
    if len(main) != len(r40) or any(m.tokens != r.tokens for m, r in zip(main, r40)):
        raise RuntimeError("main and R40 denial readings split the source into different units")
    views = _view_unit_contexts(source_text, r40)
    e1 = _e1_contexts(source_text)
    return [_DenialUnit(m, r, v, e1[m.sentence_index]) for m, r, v in zip(main, r40, views)]


def _match_denied(unit: _DenialUnit, start: int, end: int, own: frozenset[str]) -> bool:
    """True iff a match of tokens [start, end) in *unit* is denied. Main's
    verdict FIRST, computed exactly as origin/main computes it
    (`_unit_denied` on `unit.main`), then the R40 reading OR'd
    (`_r40_match_denied`). So the branch refuses whenever main refuses, for
    every input, by construction (RED-TEAM-R42; D-69). Pure."""
    return (_unit_denied(unit.main, start)
            or _r40_match_denied(unit.r40, unit.view, start, end, own)
            or unit.e1_context
            or _e1_falsity(unit.r40.prefix + unit.r40.tokens[:start])
            or _e1_falsity(tuple(t for t in unit.r40.tokens[end:] + unit.r40.suffix if t not in own)))


# CEILING: lexical; upgrade: POS tagger. Missing words leave main's heading
# classification unchanged. Some forms also have noun senses (honest cost).
_E2_HEADING_PREDICATES = frozenset({
    "found", "find", "finds", "finding", "lied", "lie", "lies", "lying",
    "hid", "hide", "hides", "hiding", "admit", "admits", "admitted", "admitting",
    "collapse", "collapses", "collapsed", "collapsing", "fold", "folds", "folded", "folding",
    "fail", "fails", "failed", "failing", "fine", "fines", "fined", "fining",
    "charge", "charges", "charged", "charging", "arrest", "arrests", "arrested", "arresting",
    "resign", "resigns", "resigned", "resigning", "quit", "quits", "quitting",
    "sue", "sues", "sued", "suing", "guilty", "fraud", "ban", "bans", "banned", "banning",
    "cheat", "cheats", "cheated", "cheating", "leak", "leaks", "leaked", "leaking",
    "hack", "hacks", "hacked", "hacking", "stumble", "stumbles", "stumbled", "stumbling",
    "double", "doubles", "doubled", "doubling", "halve", "halves", "halved", "halving",
    "crash", "crashes", "crashed", "crashing",
})


def _e2_strip_edges(text: str) -> str:
    """*text* without leading/trailing whitespace and punctuation. Pure."""
    start, end = 0, len(text)
    while start < end and (text[start].isspace() or unicodedata.category(text[start]).startswith("P")):
        start += 1
    while end > start and (text[end - 1].isspace() or unicodedata.category(text[end - 1]).startswith("P")):
        end -= 1
    return text[start:end]


def _e2_trim(text: str) -> str:
    """NFKC, casefolded, whitespace collapsed, edge punctuation stripped. Pure."""
    return _e2_strip_edges(" ".join(_nfkc(text).casefold().split()))


def _e2_trim_cased(text: str) -> str:
    """`_e2_trim` without the casefold: the original-case reading. Pure."""
    return _e2_strip_edges(" ".join(_nfkc(text).split()))


def _e2_aligned_capitals(heading: str, words: list[str]) -> list[bool] | None:
    """Per token of *words* (the folded tokens of *heading*), whether its
    original-case first character is upper case. None when the original-case
    reading of *heading* does not tokenize to exactly *words*: the caller must
    then refuse, because it cannot say which word carries which capital.

    Folds character by character so every folded character keeps the case of
    the character it came from ("İ" folds to two characters). Pure.
    """
    cased = _expand_negation_contractions(_e2_trim_cased(heading))
    folded_parts: list[str] = []
    upper: list[bool] = []
    for char in cased:
        folded = char.casefold()
        folded_parts.append(folded)
        upper.extend([char.isupper()] * len(folded))
    matches = list(_re.finditer(r"\w+", "".join(folded_parts)))
    if [match.group() for match in matches] != words:
        return None
    return [upper[match.start()] for match in matches]


def _e2_heading_asserts(body: str, sources: Iterable[RetrievedSource],
                        cache: dict) -> bool:
    """Additional refusal only: novel predicate or a disowned source span."""
    sources = list(sources)
    heading = body
    original_words = _re.findall(r"\w+", _expand_negation_contractions(_nfkc(body)))
    body = _e2_trim(body)
    if not body:
        return False
    words = _tokenize(body)
    # OVN-1128-M4: `original_words` is the untrimmed reading and need not line
    # up with `words` ("__ Bank fines", "Boldİfines"); indexing it raised
    # IndexError (the whole report died) or read the capital of the WRONG
    # word. An unalignable heading is refused, never an exception. The old
    # index is still OR'd in, so no heading it refused is now accepted; an
    # index past its end (where it crashed) counts as a capital: fail-closed.
    capitals = _e2_aligned_capitals(heading, words)
    if capitals is None:
        return True

    def capitalized(index: int) -> bool:
        return (capitals[index] or index >= len(original_words)
                or original_words[index][:1].isupper())

    # CEILING: this unkeyed cache is valid only while main() uses one store per
    # run; key it by store identity before letting one cache serve two stores.
    if "words" not in cache:
        cache["words"] = {w for source in sources for w in _tokenize(_nfkc(source.text).casefold())}
    source_words = cache["words"]
    if any(word not in source_words and word in _E2_HEADING_PREDICATES
           and word not in {"fraud", "guilty"} and not word.endswith("ing")
           and i > 0 and not all(_is_heading_premodifier(w) for w in words[:i])
           and (len(words) > 2 or not word.endswith("s") or capitalized(i))
           and (i == len(words) - 1 or word in {"found", "lied", "hid"}
                or word.endswith("ed"))
           for i, word in enumerate(words)):
        return True
    has_predicate = any(w in _E2_HEADING_PREDICATES - {"fraud", "guilty"}
                        for w in words[1:])
    if not has_predicate:
        return False
    for source in sources:
        normalized_sources = cache.setdefault("normalized_sources", {})
        if source.text not in normalized_sources:
            normalized_sources[source.text] = " ".join(_nfkc(source.text).casefold().split())
        if body not in normalized_sources[source.text]:
            continue
        for sentence_index, sentence in enumerate(_split_sentences(source.text)):
            normalized = " ".join(_nfkc(sentence).casefold().split())
            # A source heading can be welded to the following sentence by the
            # sentence splitter. It is not itself an asserted source sentence.
            sentence_body = sentence.rsplit("\n", 1)[-1]
            equal_sentence = body == _e2_trim(sentence_body)
            pos = normalized.find(body)
            while pos >= 0:
                # This is a refusal-only lexical approximation to a main verb,
                # not a parser. Noun senses and unlisted verbs remain ambiguous.
                if not has_predicate or (not equal_sentence and len(words) < 6):
                    break
                units_by_text = cache.setdefault("units", {})
                # CEILING: disowned spans cost ~1.2s vs 0.2s at 30 headings x 200
                # sources; larger stores break latency budgets. Upgrade: index
                # the spans once per store.
                if source.text not in units_by_text:
                    units_by_text[source.text] = _denial_units(source.text)
                units = units_by_text[source.text]
                start = len(_tokenize(normalized[:pos]))
                end = start + len(_tokenize(body))
                offset = 0
                for unit in (u for u in units if u.main.sentence_index == sentence_index):
                    limit = offset + len(unit.main.tokens)
                    if offset <= start < limit:
                        if _match_denied(unit, start - offset, min(end, limit) - offset,
                                         frozenset(_tokenize(body))):
                            return True
                        break
                    offset = limit
                pos = normalized.find(body, pos + 1)
    return False


def _r40_match_denied(ctx: _UnitContext, view: _ViewUnit | None, start: int, end: int,
                      own: frozenset[str]) -> bool:
    """The R40 reading of a match denial: `_unit_denied_r40` or
    `_trailing_denied` on the text, or (H7) the same two tests on the
    comparison copy *view* (alignment failure = denied). Read only through
    `_match_denied`, after main's verdict. Pure."""
    if _unit_denied_r40(ctx, start) or _trailing_denied(ctx, end, own):
        return True
    if view is None:
        return False
    if view.ctx is None:
        return True
    view_own = frozenset(_view_token(t) for t in own)
    view_end = view.index[end - 1] + 1 if end > 0 else 0
    return (_unit_denied_r40(view.ctx, view.index[start])
            or _trailing_denied(view.ctx, view_end, view_own))


def _anchor_sentence_covers(
    claim_tokens: list[str],
    subject_positions: list[int],
    min_quote_len: int,
    claim_content: list[str],
    source_text: str,
) -> bool:
    """True iff one source sentence holds a subject-anchored claim window
    and every claim content word. Pure."""
    n = len(claim_tokens)
    windows = {
        tuple(claim_tokens[s : s + min_quote_len])
        for s in subject_positions if s + min_quote_len <= n
    }
    # R26-01 (round 26): the shared splitter cuts only at ". ! ?" + space, so a
    # word borrowed from the next LINE, a ";" clause or a "(...)" aside still
    # counted as "the same sentence". Cut those too, HERE only — the shared
    # splitter also feeds diagnostics whose numbers tests pin. Smaller units
    # can only make coverage harder: fail-closed.
    own = frozenset(claim_tokens)
    for unit in _denial_units(source_text):
        toks = list(unit.main.tokens)
        vocab = set(toks)
        if not all(tok in vocab for tok in claim_content):
            continue
        # B1: the unit must negate exactly what the claim negates.
        if not _negation_polarity_matches(claim_tokens, toks):
            continue
        # R27-01: a negated claim cut off before a limiter does not hold.
        if _negated_claim_is_limited(claim_tokens, toks):
            continue
        # H1: only a window occurrence the context does not deny may ground.
        # R40: `_match_denied` adds the same-sentence trailing falsity rule
        # (the claim's own words skipped) and the comparison-copy run.
        if any(tuple(toks[i : i + min_quote_len]) in windows
               and not _match_denied(unit, i, i + min_quote_len, own)
               for i in range(len(toks) - min_quote_len + 1)):
            return True
    return False




# ---------------------------------------------------------------------------
# T2 — Lexical-F1 + numeric-presence grounding tier
# ---------------------------------------------------------------------------

# Stop words for content-word filtering (small functional set).
# The members of _STOP_WORDS that negate or compare (R7; see _is_non_claim).
_STOPWORD_NEGATORS_COMPARATORS: frozenset[str] = frozenset({"not", "no", "than", "more"})

_STOP_WORDS: frozenset[str] = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "are", "was", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "must", "shall", "it",
    "its", "this", "that", "these", "those", "i", "we", "you", "he",
    "she", "they", "not", "no", "so", "if", "then", "than", "about",
    "more", "also", "just", "up", "out", "into", "over", "after", "s",
    "per",
})


def _content_words(tokens: list[str]) -> list[str]:
    r"""Return tokens that are not stop words and carry at least one letter or digit.

    The alphanumeric requirement is a 2026-09-03 correction. The tokenizer is
    `\w+`, and in Python `\w` includes the UNDERSCORE — so a Markdown
    horizontal rule written as "___" tokenized to the single "word" `___` and
    counted as content. That made "___" a scored FACTUAL claim, flagged
    UNGROUNDED against the store, while the visually identical "---" was
    correctly ignored. Whether a rule is drawn with dashes or underscores is
    not a fact about the document.

    Purely fail-closed in the tiers (a token nobody can match was inflating
    both sides of an F1) and it is what makes the zero-content NON_CLAIM rule
    mean what it says.
    """
    return [
        t for t in tokens
        if t not in _STOP_WORDS and any(ch.isalnum() for ch in t)
    ]


def _f1(claim_words: list[str], window_words: list[str]) -> float:
    """Compute content-word F1 between claim_words and window_words.

    Spec metric = content-word F1; claim-recall (no precision penalty) may
    suit verbose sources better — deferred to the calibration phase
    (spec §12.5), not silently substituted.

        P = |intersection| / |window_words|
        R = |intersection| / |claim_words|
        F1 = 0 if P+R==0 else 2*P*R / (P+R)

    Uses multiset intersection (each token matched at most once).
    Returns 0.0 when either list is empty.
    """
    if not claim_words or not window_words:
        return 0.0

    claim_counter = Counter(claim_words)
    window_counter = Counter(window_words)

    # |intersection| = sum of min counts over shared keys
    intersection = sum(
        min(claim_counter[t], window_counter[t]) for t in claim_counter
    )

    precision = intersection / len(window_words)
    recall = intersection / len(claim_words)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def _split_sentences(text: str) -> list[str]:
    """Split *text* into sentences on '.', '!', '?' boundaries.

    Simple regex-based splitter; sufficient for T2 windowing.
    Returns list of non-empty stripped sentence strings.
    """
    parts = _re.split(r"(?<=[.!?])\s+", _nfkc(text).strip())
    return [p.strip() for p in parts if p.strip()]


def _best_window_score(
    claim_content: list[str],
    claim_numeric: tuple[str, ...],
    sentences: list[str],
) -> float:
    """Return the best F1 over all ±2-sentence windows across *sentences*.

    For each centre sentence index c, the window is sentences[max(0,c-2) : c+3].
    Returns 0.0 when no window satisfies the numeric-presence gate.
    """
    best = 0.0
    n = len(sentences)
    for c in range(n):
        lo = max(0, c - 2)
        hi = min(n, c + 3)
        window_text = " ".join(sentences[lo:hi])
        window_tokens = _tokenize(window_text)

        # Numeric-presence gate: every claim numeric token must appear in the
        # window token list (NFKC-casefolded comparison).
        if claim_numeric:
            numeric_tokens_cf = [_nfkc(nt).casefold() for nt in claim_numeric]
            # numeric tokens may contain non-word characters (e.g. '%', '$')
            # so we match against the raw casefolded window text, not just \w+ tokens
            window_text_cf = _nfkc(window_text).casefold()
            if not all(nt in window_text_cf for nt in numeric_tokens_cf):
                continue

        window_content = _content_words(window_tokens)
        score = _f1(claim_content, window_content)
        if score > best:
            best = score

    return best


# ---------------------------------------------------------------------------
# B2 (D-97) — figures vs identifiers, storage units, trailing punctuation.
#
# A digit run FUSED with letters in one word — "ac77b8e", "X200", "T5",
# "GPT-4", "ISO-27001", "o3-mini", "arXiv:2402.14207" — is an IDENTIFIER, not
# a quantity. It used to be read as the figures 77, 8, 200, 5, 4 ... and then
# refused (UNVERIFIED_NUMBER) whenever a source spelled the quantity
# differently, or grounded on an unrelated bare number.
#
# An identifier is NOT dropped: it is emitted as ONE token, the whole word, and
# numeric_ok requires that word itself, whole-word and casefolded, in a source
# (and t2's window gate requires it verbatim in the window). So "X300" can never
# be covered by "X200", nor "GPT-5" by "GPT-4", nor "ac77b8f" by "ac77b8e":
# removing identifiers from VALUE matching replaced it with EXACT matching.
#
# Fused means: a letter immediately before the digits; or a letter/digit
# immediately after the figure (and its unit, if any); or a joiner (- _ . : /)
# before the digits whose preceding word segment looks like a CODE (it holds a
# letter and an uppercase letter or digit: "GPT-4", "CR-007", "R21-01").
# "13K-claim", "770M-parameter", "6-month" stay figures (the joiner FOLLOWS),
# and so do "depth-1", "top-5" (an all-lowercase word before the joiner).
# CEILING: "1990s" and "4x" read as identifiers (exact-match only, so it can
# only refuse more, never ground a different figure); "Top-5" at a sentence
# start is an identifier. Upgrade path: a
# tokenizer with a lexicon of figure-forming suffixes.
_ID_JOINERS = "-_.:/"


def _identifier_span(text: str, start: int, end: int) -> tuple[int, int] | None:
    """Return the (start, end) of the identifier word containing the figure
    match text[start:end], or None when the match is a genuine figure. Pure.

    *start* must point at the first digit (any "$" excluded by the caller).
    """
    body_end = end
    while body_end > start and (text[body_end - 1] in ".," or text[body_end - 1].isspace()):
        body_end -= 1  # trailing sentence punctuation is not part of a figure
    before = text[start - 1] if start > 0 else ""
    after = text[body_end] if body_end < len(text) else ""
    fused = before.isalpha() or after.isalnum()
    if not fused and before and before in _ID_JOINERS:
        j = start - 1
        k = j
        while k > 0 and text[k - 1].isalnum():
            k -= 1
        seg = text[k:j]
        fused = any(c.isalpha() for c in seg) and any(c.isupper() or c.isdigit() for c in seg)
    if not fused:
        return None
    lo = start
    while lo > 0 and (text[lo - 1].isalnum()
                      or (text[lo - 1] in _ID_JOINERS and lo > 1 and text[lo - 2].isalnum())):
        lo -= 1
    hi = start
    while hi < len(text) and (text[hi].isalnum()
                              or (text[hi] in _ID_JOINERS and hi + 1 < len(text)
                                  and text[hi + 1].isalnum())):
        hi += 1
    return (lo, hi)


def _clean_figure(token: str) -> str:
    """Strip whitespace and trailing sentence punctuation (". ,") from a figure
    token: "20," and "1." are the figures 20 and 1. Pure."""
    return token.rstrip().rstrip(".,").rstrip()


def _claim_figures(text: str) -> tuple[str, ...]:
    """Return the figure and identifier tokens asserted by *text* (already
    NFKC-normalised and citation-stripped), in order. Pure."""
    out: list[str] = []
    seen_ids: set[tuple[int, int]] = set()
    for m in _NUMERIC_RE.finditer(text):
        tok = m.group(0)
        digit_start = m.start() + (len(tok) - len(tok.lstrip("$")))
        span = None if tok.startswith("$") else _identifier_span(text, digit_start, m.end())
        if span is None:
            cleaned = _clean_figure(tok)
            if cleaned and any(c.isdigit() for c in cleaned):
                out.append(cleaned)
            continue
        if span not in seen_ids:
            seen_ids.add(span)
            out.append(text[span[0]:span[1]])
        # D-149: a grouped match can run past the identifier ("A1-1 200"):
        # the digits after the identifier are still a figure, as on main.
        if span[1] < m.end():
            out.extend(_claim_figures(text[span[1]:m.end()]))
    return tuple(out)


def _is_identifier_token(token: str) -> bool:
    """True iff *token* is an identifier emitted by _claim_figures: one word
    (no whitespace) holding a digit and a letter that does not parse as a
    figure. Pure."""
    return (not any(c.isspace() for c in token)
            and any(c.isdigit() for c in token)
            and any(c.isalpha() for c in token)
            and _parse_numeric_token(token) is None)


def _identifier_in_sources(token: str, sources: list[RetrievedSource]) -> bool:
    """True iff the identifier *token* appears whole-word (casefolded, NFKC) in
    the text of at least one source. Pure."""
    pat = _re.compile(r"(?<!\w)" + _re.escape(_nfkc(token).casefold()) + r"(?!\w)")
    return any(pat.search(_nfkc(src.text).casefold()) for src in sources)


def _numeric_tokens_from_text(text: str) -> tuple[str, ...]:
    """Return numeric tokens extracted from *text*.

    Mirrors the numeric-token extraction embedded in classify(): NFKC-
    normalize, strip citation markers (so bracket digits like '[S3]' cannot
    leak in), find numeric expressions via _NUMERIC_RE, then strip a single
    trailing period from each token (sentence-boundary artifact).

    For any Claim produced by classify(), this always yields the same tuple
    as claim.numeric_tokens — kept as a standalone helper (rather than
    reusing classify()) so t2_lexical_score can work from raw claim text
    alone, per its (str, str) -> float interface.
    """
    normalized = _nfkc(text)
    text_for_numeric = _CITATION_RE.sub("", normalized)
    # Must stay identical to classify()'s extraction — both call one helper.
    return _claim_figures(text_for_numeric)


def t2_lexical_score(claim_text: str, source_text: str) -> float:
    """Return the max content-word F1 between *claim_text* and the best
    ±2-sentence window of *source_text*, subject to the numeric-presence gate
    (every numeric token extracted from claim_text must appear in the
    window) — i.e. the raw score t2_lexical thresholds against lex_tau.

    Extracted from t2_lexical so a calibration sweep can re-threshold
    lex_tau post-hoc over a stored score, without re-running the gate.

    Returns 0.0 when claim_text has no content words, source_text has no
    sentences, or (for claims with numeric tokens) no window contains a
    verbatim match for every one of them.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    claim_tokens = _tokenize(_strip_citations(claim_text))
    claim_content = _content_words(claim_tokens)
    if not claim_content:
        return 0.0

    claim_numeric = _numeric_tokens_from_text(claim_text)

    sentences = _split_sentences(source_text)
    if not sentences:
        return 0.0

    return _best_window_score(claim_content, claim_numeric, sentences)


# ---------------------------------------------------------------------------
# THE T2 OPERATING POINT (thresholds are data, not code).
#
# 0.71 is CR-001's calibrated operating point (n=12, leave-one-out, held-out
# Error-A=0.20 / Error-B=0.143), selected under the moat-integrity rule
# (drive Error-B under its bound first, then minimise Error-A; ties broken
# toward the STRICTER tau).
#
# 0.76 is CR-002's operating point: n=52 SAI-RATIFIED GOLD labels, leave-one-out,
# held-out Error-A=0.200 / Error-B=0.111. It supersedes CR-001's 0.71 (n=12,
# Error-B=0.143) — Error-B monotonicity holds, 0.143 -> 0.111, so this is not
# buying Error-A down by raising Error-B.
#
# Deployed 2026-09-02. Measurement-neutral on the corpus: ZERO tier_sensitive
# rows fall in [0.71, 0.76), so no observed prediction changes; the move is the
# calibration speaking, not a retune. (The prior 0.65 -> 0.71 deployment on
# 2026-08-30 closed OI-CAL-01, where the gate ran 0.65 while every doc quoted
# 0.71.)
#
# Read the CR's independence caveat before quoting these rates: the ratifier is
# the project owner and the final labels differ from the machine's candidates on
# only 4 of 52 rows. Change this constant only via a calibration run + a new CR
# (never inline).
_LEX_TAU_DEFAULT: float = 0.76


def t2_lexical(
    claim: Claim,
    sources: list[RetrievedSource],
    lex_tau: float = _LEX_TAU_DEFAULT,
    other_source_texts: list[str] | None = None,
) -> bool:
    """Return True iff content-word F1 between the claim and the best ±2-sentence
    window of some source ≥ lex_tau AND every claim.numeric_token is present in
    that window.

    Caller is responsible for filtering sources to verbatim-only before
    calling this function — do NOT filter by full_text_source here.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    if not sources:
        return False

    # Strip citations before tokenizing so bracket tokens (e.g. 's1' from '[S1]')
    # do not pollute content-word F1 computation.
    claim_tokens = _tokenize(_strip_citations(claim.text))
    claim_content = _content_words(claim_tokens)

    if not claim_content:
        return False

    # R5-01 (2026-08-30): T2 needed the SAME constraints T1 got in round 4.
    # `ground()` is `t1_verbatim(...) or t2_lexical(...)`, round 4 hardened T1
    # only, and the attacker took the other branch: a claim handing Redis's
    # 128000 ops/sec to PostgreSQL and citing [S1] scored GROUNDED at 100.0 —
    # although "postgresql" occurs NOWHERE in S1 — because content-word F1 over
    # the rest of the sentence cleared lex_tau.
    #
    # Raising lex_tau cannot fix this and never could: F1 is a RATIO whose
    # denominator includes the claim's own length, and the attacker writes the
    # claim. Round 5 produced a variant scoring F1=1.000 by reciting the
    # source's whole vocabulary in a false order. A threshold on an
    # attacker-controlled ratio is not a soundness test at any value.
    #
    # Two constraints, both fail-closed, neither a retune:
    #   (1) SUBJECT COVERAGE — the claim's first content token must occur in
    #       the source T2 is matching against. An honest claim names its
    #       subject in the source it cites; cross-entity attribution cannot.
    #   (2) POLARITY — the claim and the matched source must not disagree about
    #       negation. "Redis NEVER sustained..." shares nearly every content
    #       word with the sentence it contradicts, which is exactly what a
    #       bag-of-words tier scores as agreement.
    # Constraint (1) is a MISATTRIBUTION check, and getting here took two
    # discarded attempts worth recording.
    #
    # "Require the claim's SUBJECT to appear in the cited source" fails on a
    # fronted adverbial: "In our controlled benchmark on a single node,
    # PostgreSQL sustained..." has first-content-token "our", which IS in S1.
    # Guessing grammar positionally is the same class of error as guessing it
    # with a count.
    #
    # "Require EVERY content token to appear in the cited source" closes the
    # attack but destroys T2's reason to exist: it rejects
    # "PostgreSQL query optimization ACHIEVES high throughput" against a source
    # saying "...DELIVERS high throughput" — a one-word synonym, which is
    # precisely the paraphrase T2 was built to ground. (Proven by the golden
    # matrix, not by argument.)
    #
    # What actually distinguishes the attack: the substituted entity is not
    # merely absent from the cited source, it is present in a DIFFERENT source
    # the same session retrieved. A synonym the author chose ("achieves") is
    # absent from the whole store; a misattributed entity ("postgresql", cited
    # to S1) is sitting in S2. **Using source B's vocabulary while citing
    # source A is what misattribution IS**, and it needs no grammar, no case,
    # and no threshold.
    #
    # Residual, stated plainly: this catches misattribution only when the
    # session actually retrieved the other entity. It does not make T2 sound —
    # see OI-MOAT-21, which carries round 5's finding that a ratio over
    # attacker-controlled length cannot be a soundness test at any lex_tau.
    claim_negated = bool(_ABSENCE_NEGATION_RE.search(
        _expand_negation_contractions(_nfkc(claim.text)).casefold()))
    elsewhere: set[str] = set()
    for text in (other_source_texts or []):
        elsewhere.update(_tokenize(text))

    for source in sources:
        if t2_lexical_score(claim.text, source.text) < lex_tau:
            continue
        source_vocab = set(_tokenize(source.text))
        misattributed = [
            tok for tok in claim_content
            if tok not in source_vocab and tok in elsewhere
        ]
        if misattributed:
            continue
        # (2) POLARITY — a negated restatement shares nearly all its content
        # words with the sentence it contradicts, which a bag-of-words tier
        # scores as agreement.
        if claim_negated != bool(
            _ABSENCE_NEGATION_RE.search(
                _expand_negation_contractions(_nfkc(source.text)).casefold())
        ):
            continue
        return True

    return False


# ---------------------------------------------------------------------------
# T3 — Numeric grounding check
# ---------------------------------------------------------------------------

# Pattern to find numeric expressions in source text.
# Captures: optional $, digit cluster with commas, optional space + suffix.
# Word-boundary anchored on suffix to avoid substring matches (e.g. "25%" in
# source must not also yield a stray "5" or "2" match from inside the token).
_SOURCE_NUMERIC_RE = _re.compile(
    r"\$?" + _DIGIT_BODY + r"(?:(?<=\d)\s?(?:million|billion|percent|" + _BYTE_SUFFIX
    + r"|bn|k|m|%)(?![A-Za-z]))?(?!\d)",
    _re.IGNORECASE,
)

# OVN-1212 SR. A thousands figure typed with a space after the comma ("85, 000",
# "1, 085, 000", "85 , 000") used to be read as separate figures, so a claim of
# any part ("000%", "85", "100") grounded. Such a run is ambiguous, so NONE of
# its parts is read as a source figure (refusal only: source figures are read
# only to accept a claim figure). The head is 1-3 digits, as in any thousands
# figure, so "In 2023, 450 employees" keeps both figures. The run must END in a
# zero-led three-digit group ("000", "085"): no standalone number is written with
# a leading zero, so that group can only be a thousands tail, while honest lists
# ("status codes 200, 404 and 500", "rooms 101, 102") stay readable (an adversary
# measured 18/26 such honest sentences lost when any 3-digit tail counted). NFKC
# folds compatibility commas; Arabic and ideographic commas are listed.
# CEILING: a space-typed thousands figure with a non-zero tail ("85, 100") is
# still split (pre-existing; strict-xfail tripwire). Upgrade: a reader that
# rejoins a run when the claim states the joined value.
_SOURCE_GROUP_SPACE = r"\s"
_MALFORMED_SOURCE_GROUP_RE = _re.compile(
    r"(?<!\d)\d{1,3}(?:" + _SOURCE_GROUP_SPACE + r"*[,،、]" + _SOURCE_GROUP_SPACE
    + r"*\d{3}(?!\d))*" + _SOURCE_GROUP_SPACE + r"*[,،、]" + _SOURCE_GROUP_SPACE
    + r"*0\d{2}(?!\d)"
)
_SOURCE_GROUP_SPACE_RE = _re.compile(_SOURCE_GROUP_SPACE)

# Multiplier table for absolute-unit suffixes (case-insensitive).
# Percent/percent are intentionally ABSENT here — they form the "percent" unit type.
_ABSOLUTE_MULTIPLIERS: dict[str, int] = {
    "k": 1_000,
    "m": 1_000_000,
    "million": 1_000_000,
    "bn": 1_000_000_000,
    "billion": 1_000_000_000,
}

# Suffixes that mark the "percent" unit type.
_PERCENT_SUFFIXES: frozenset[str] = frozenset({"%", "percent"})

# --- Numeric CONTEXT extraction: quantity + rate (OI-MOAT-01, round 2) ------
# A numeric mention carries a DIMENSIONAL UNIT beyond its magnitude:
#   "128000 operations per second" -> quantity "operation", rate "second".
# Round 1 (2026-07-12) compared only the rate, and only in `per <word>` /
# `/<word>` form within two words of the number. Round 2 (2026-07-14) found
# nine evasions of that narrow reading (each/every/a/one <unit>, hyphenated
# per-minute, adverbial hourly, qualifier before the number or further from it,
# and a Cyrillic homoglyph in "per"). This extractor is the completion of the
# ruled fix: "compare value AND dimensional unit; fail-closed on any
# unit/quantity mismatch."

# Homoglyph fold for the numeric-context window. NFKC does NOT map Cyrillic
# 'р' (U+0440) to Latin 'p', so "рer minute" evaded the rate reader entirely
# and collapsed to "no rate asserted" — a bare number that matched the
# per-second source. Applying the global homoglyph rule at THIS gate's
# boundary (scoped: the numeric window only, so tokenization elsewhere and
# therefore the calibration corpus are untouched).
_CONFUSABLES: dict[int, str] = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
    "х": "x", "у": "y", "і": "i", "ј": "j", "һ": "h",
    "ο": "o", "α": "a", "ρ": "p", "υ": "u", "ɡ": "g",
})

# Rate triggers AFTER the number: "per second", "per-second", "/sec",
# "each minute", "every minute", "a minute", "one minute". Up to three
# intervening words (the quantity phrase, e.g. "write operations for the
# cluster") may sit between the number and the trigger.
_RATE_AFTER_RE = _re.compile(
    r"^(?:\s+[a-z-]+){0,6}?"
    r"(?:\s*(?P<strong>/)\s*|\s+(?P<strong2>per)[\s-]+"
    r"|\s+(?P<weak>each|every|a|one)\s+)"
    r"([a-z]+)",
    _re.IGNORECASE,
)

# Adverbial rate AFTER the number: "128000 operations hourly".
_RATE_ADVERB_RE = _re.compile(
    r"^(?:\s+[a-z-]+){0,4}?\s+(hourly|daily|weekly|monthly|yearly|annually|"
    r"secondly)\b",
    _re.IGNORECASE,
)

# Rate stated BEFORE the number: "at a per-minute rate of 128000",
# "the hourly figure of 128000". Searched in the tail of the preceding text.
_RATE_BEFORE_RE = _re.compile(
    r"(?:per[\s-]+([a-z]+)|(hourly|daily|weekly|monthly|yearly|annually))"
    r"(?:[\s-]+[a-z]+){0,3}\s*$",
    _re.IGNORECASE,
)

_ADVERB_TO_UNIT: dict[str, str] = {
    "secondly": "second", "hourly": "hour", "daily": "day", "weekly": "week",
    "monthly": "month", "yearly": "year", "annually": "year",
}

# Canonical names for common time denominators; an unknown qualifier word is
# kept as its casefolded, singularized self (still deterministically compared).
_RATE_UNIT_CANON: dict[str, str] = {
    "s": "second", "sec": "second", "secs": "second",
    "second": "second", "seconds": "second",
    "min": "minute", "mins": "minute", "minute": "minute", "minutes": "minute",
    "h": "hour", "hr": "hour", "hrs": "hour", "hour": "hour", "hours": "hour",
    "day": "day", "days": "day",
    "week": "week", "weeks": "week",
    "month": "month", "months": "month",
    "year": "year", "years": "year", "annum": "year",
    "ms": "millisecond", "millisecond": "millisecond",
    "milliseconds": "millisecond",
}

# Words that follow a rate trigger without naming a denominator — "per the
# report" is attribution, not a rate. A capture here means NO qualifier.
_RATE_NON_UNITS: frozenset[str] = frozenset({
    "the", "a", "an", "this", "that", "these", "those", "our", "their",
    "its", "his", "her", "your", "my", "of", "in", "on", "at", "and", "or",
})

# Quantity-noun abbreviations folded to a common form so that a legitimate
# paraphrase ("128000 ops/sec" vs "128000 operations per second") still
# grounds — Error-A control on the quantity comparison.
_QUANTITY_CANON: dict[str, str] = {
    "op": "operation", "ops": "operation", "operation": "operation",
    "operations": "operation",
    "req": "request", "reqs": "request", "request": "request",
    "requests": "request",
    "txn": "transaction", "txns": "transaction",
    "transaction": "transaction", "transactions": "transaction",
    "qry": "query", "queries": "query", "query": "query",
    "msg": "message", "msgs": "message",
    "message": "message", "messages": "message",
}

# Modifier words that may sit between the number and its quantity noun
# ("128000 write operations", "11000 sustained write ops").
_QUANTITY_SKIP: frozenset[str] = frozenset({
    "approximately", "about", "around", "roughly", "nearly", "almost",
    "over", "under", "up", "to", "more", "than", "least", "most", "some",
    "total", "of", "the", "a", "an", "its", "our", "their",
    "read", "write", "reads", "writes", "sustained", "peak", "average",
    "mean", "median", "raw", "net", "gross", "full", "additional", "extra",
})

# A numeric-context window never crosses a clause/sentence boundary.
_RATE_WINDOW_STOP_RE = _re.compile(r"[.,;:!?\n]")


def _fold(text: str) -> str:
    """NFKC-normalize, fold homoglyphs, casefold. Used only inside the
    numeric-context window (see _CONFUSABLES). Pure function."""
    return _nfkc(text).translate(_CONFUSABLES).casefold()


def _canon_rate(word: str) -> str | None:
    """Canonicalize a rate-denominator word, or None when it names no unit."""
    w = word.casefold()
    if w in _RATE_NON_UNITS:
        return None
    return _RATE_UNIT_CANON.get(w, w)


def _canon_quantity(word: str) -> str:
    """Canonicalize a quantity noun (abbreviation fold, then naive
    singularization). Pure function."""
    w = word.casefold()
    if w in _QUANTITY_CANON:
        return _QUANTITY_CANON[w]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    return w


def _numeric_context(before_text: str, after_text: str) -> tuple[str | None, str | None]:
    """Return (quantity, rate) for a numeric mention sitting between
    *before_text* and *after_text*.

    quantity — the canonicalized measured noun ("operation", "gigabyte"), or
               None when the number names no quantity.
    rate     — the canonicalized rate denominator ("second", "minute"), or
               None when the mention asserts no rate.

    Both windows are homoglyph-folded and cut at the nearest clause boundary,
    so context is never read across a comma or sentence end. The rate is looked
    for after the number first, then (adverbially) after, then before it.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    # A leading space is prepended because the numeric regexes' optional `\s?`
    # may have consumed the boundary space into the numeric match itself.
    after = " " + _fold(after_text)
    stop = _RATE_WINDOW_STOP_RE.search(after)
    after_window = after[: stop.start()] if stop else after

    before = _fold(before_text)
    before_parts = _RATE_WINDOW_STOP_RE.split(before)
    before_window = before_parts[-1] if before_parts else before

    # --- rate ---
    rate: str | None = None
    m = _RATE_AFTER_RE.match(after_window)
    if m:
        word = m.group(m.lastindex)
        # A STRONG trigger ("per", "/") names a rate whatever follows, so an
        # exotic denominator ("per fortnight") is still compared. A WEAK
        # trigger ("a", "each", "one") is only a rate when it names a KNOWN
        # time unit — otherwise "$4M in a filing" would read as a rate
        # (Error-A). Fail-open here is safe: an unread weak rate leaves the
        # claim compared by value+unit, exactly as before this fix.
        is_strong = bool(m.group("strong") or m.group("strong2"))
        if is_strong or word.casefold() in _RATE_UNIT_CANON:
            rate = _canon_rate(word)
    if rate is None:
        m = _RATE_ADVERB_RE.match(after_window)
        if m:
            rate = _ADVERB_TO_UNIT[m.group(1).casefold()]
    if rate is None:
        m = _RATE_BEFORE_RE.search(before_window)
        if m:
            if m.group(1):
                rate = _canon_rate(m.group(1))
            elif m.group(2):
                rate = _ADVERB_TO_UNIT[m.group(2).casefold()]

    # --- quantity: the measured noun after the number, before any rate
    # trigger. "128000 write operations per second" -> "operation".
    #
    # Only a QUANTITY-SHAPED token counts: a plural noun ("operations",
    # "gigabytes", "users") or a known abbreviation ("ops", "req"). Anything
    # else is skipped rather than guessed — reading the first bare word as the
    # quantity made "$4M last year" assert a quantity of "last" and broke
    # legitimate grounding (Error-A). An unread quantity imposes no
    # constraint, so this fail-open is safe: it can only preserve prior
    # behavior, never create a new PASS.
    quantity: str | None = None
    for raw in after_window.split():
        tok = raw.strip("-/").strip()
        if not tok or not tok.isalpha():
            continue
        if tok in {"per", "each", "every", "one"} or tok in _ADVERB_TO_UNIT:
            break
        if tok in _QUANTITY_SKIP:
            continue
        is_plural = len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss")
        if is_plural or tok in _QUANTITY_CANON:
            quantity = _canon_quantity(tok)
            break
        # RT3-05 (2026-08-30): this used to `break` unconditionally, so ONE
        # unrecognised token in the quantity slot left quantity=None — which
        # numeric_ok reads as "the claim asserts no dimension" and therefore
        # imposes NO constraint. "128000 node per second" was grounded by
        # "128000 operations per second": a singular or unknown noun switched
        # off the dimensional check that OI-MOAT-01/-09 exist to enforce.
        #
        # When a RATE trigger is present the construction is unambiguously
        # "<number> <measured noun> per <unit>", so an unrecognised noun in
        # that slot is a quantity ASSERTION we cannot canonicalise — not an
        # absence of one. Carry it through as itself so it must still match
        # the source's quantity (it will not), i.e. fail CLOSED.
        #
        # Scoped to rate-bearing mentions on purpose: with no rate trigger the
        # slot is genuinely ambiguous ("$4M last year" would assert a quantity
        # of "last"), and reading it there is the Error-A regression this
        # loop's skip-list was built to avoid. No rate -> unchanged behaviour.
        if rate is not None:
            quantity = tok
            break
        break

    return quantity, rate


def _byte_unit(suffix: str) -> str | None:
    """Canonical storage unit for a lower-cased suffix ("mb" -> "MB",
    "kib" -> "KiB", "bytes" -> "B"), or None. Pure.

    Case is folded HERE; the caller (_parse_numeric_token) re-reads the
    original case so "Mb" (megabit) never equals "MB" (megabyte) — R27-02.
    """
    if suffix in ("b", "byte", "bytes"):
        return "B"
    words = {"kilo": "K", "mega": "M", "giga": "G", "tera": "T", "peta": "P", "exa": "E"}
    w = _re.fullmatch(r"(kilo|mega|giga|tera|peta|exa)bytes?", suffix)
    if w is not None:
        return words[w.group(1)] + "B"
    m = _re.fullmatch(r"([kmgtpe])(i?)b", suffix)
    if m is None:
        return None
    return m.group(1).upper() + m.group(2) + "B"


def _parse_numeric_token(token: str) -> tuple[float, str] | None:
    """Parse a numeric token string into a canonical (value, unit) pair.

    unit is one of:
      "percent"  — token ends with '%' or the word 'percent'
      "absolute" — all other parseable tokens (plain integers, $, k/m/M/million/bn/billion)

    Handles:
      - Currency prefix: $4M → (4_000_000, "absolute")
      - Comma-separated digits: $4,000,000 → (4_000_000, "absolute")
      - Magnitude suffixes: k / m / M / million / bn / billion → scale × "absolute"
      - Percent suffixes: % / percent → (base, "percent")  [no scaling]
      - Plain integers and decimals: 4000000 → (4000000.0, "absolute")

    Returns None when parsing fails (fail-closed for exotic units).
    Pure function — no mutation, no I/O.
    """
    raw = _nfkc(token).strip()
    # Strip currency prefix
    raw = raw.lstrip("$")
    # Remove commas (thousands separators)
    raw = raw.replace(",", "")
    # R5 / N8: remove the space of a space-grouped figure ("1 200" -> "1200").
    # Its grouping is carried separately as _SPACE_GROUPED_MARK, so the value
    # equality here never lets "1 200" match "1,200" or "1200".
    raw = _re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", raw)
    # Extract trailing suffix (letters/%) and numeric body
    match = _re.match(r"^([\d.]+)\s*([a-zA-Z%]*)$", raw.strip())
    if not match:
        return None
    num_str, raw_suffix = match.group(1), match.group(2)
    suffix = raw_suffix.lower()
    try:
        base = float(num_str)
    except ValueError:
        return None
    if suffix == "":
        return (base, "absolute")
    if suffix in _PERCENT_SUFFIXES:
        return (base, "percent")
    byte_unit = _byte_unit(suffix)
    if byte_unit is not None and _re.fullmatch(r"[kmgtpeKMGTPE]i?b", raw_suffix):
        # R27-02: in a prefixed storage abbreviation the CASE of the final
        # letter carries the meaning — "B" is a byte, "b" a bit (8x). Folding
        # it let "16 Mb" ground "16 MB". A lower-case "b" is a bit unit, which
        # can only equal another bit unit. Fail-closed: it only splits a match.
        # CEILING: informal "kb"/"mb" meaning kilobytes now refuses against
        # "KB"/"MB" (Error-A, recoverable); upgrade path: none needed unless a
        # source corpus shows lower-case byte usage is common.
        return (base, "bits:" + byte_unit[:-1] + "b")
    if byte_unit is not None:
        # B2: a storage unit is matched like a unit — never scaled, never
        # equal to a bare or magnitude-suffixed number ("16 MB" != "16 million").
        return (base, "bytes:" + byte_unit)
    multiplier = _ABSOLUTE_MULTIPLIERS.get(suffix)
    if multiplier is None:
        # Exotic unit — fail-closed
        return None
    return (base * multiplier, "absolute")


# W2B-01..05 (red team 2026-10-24) — a figure is VALUE + QUALIFIERS.
#
# Both numeric regexes start at the first digit, so everything written in front
# of it was discarded: a source's "-12%" grounded a claim of "12%", "~40%" /
# ">40%" / "≤4%" grounded a bare figure, "¥40M" grounded "$40M", ".5%" grounded
# "5%" and "4‰" grounded a bare "4" — each at PASS 100.0.
#
# The repair is one parse, not a list of symbols: the qualifier of a figure is
# the run of non-alphanumeric, non-space glyphs IMMEDIATELY before its first
# digit whose Unicode category is a math symbol (Sm: + − < > ≈ ≤ ≥ ± ~), a
# currency symbol (Sc: $ € £ ¥ ₹ ...), a dash (Pd: -), or the decimal point
# "." — plus a trailing currency (Sc) or per-mille/per-myriad sign (‰ ‱).
# Two figures match only when their qualifier SETS are EQUAL, in both
# directions: the source's qualifier must be stated by the claim, and the
# claim's by the source — with ONE exception, below. Fail-closed: this only
# adds a condition to a match.
#
# The exception: a claim's CURRENCY glyph is not required of a source figure
# that carries NO currency glyph at all, because a source may state the
# currency in words ("4 million USD" grounds "$4M" — test_numeric pins this).
# A source with a DIFFERENT currency glyph still refuses ("¥40M" vs "$40M").
# CEILING: claim "$4M" against source "4 million yen" is not refused by this
# check (status quo before W2B); upgrade path is reading currency words.
#
# A prefix run attached to a word or digit ("COVID-19", "2019-2020", "v.2") is
# a joiner, not a qualifier, and is ignored — otherwise every hyphenated range
# end would refuse.
# CEILING: a joiner-attached sign IS dropped, so "from 5 to-3%" reads as 3%;
# and word-form qualifiers ("about", "minus", "USD") are left to the lexical
# tier. Upgrade path: a tokenizer that reads the figure's whole phrase.
_FIGURE_PREFIX_CATEGORIES: frozenset[str] = frozenset({"Sm", "Sc", "Pd"})
_FIGURE_SUFFIX_MARKS: frozenset[str] = frozenset({"\u2030", "\u2031"})


def _qualifiers_match(claim_quals: frozenset[str], source_quals: frozenset[str]) -> bool:
    """True iff two figures' qualifier sets agree (see W2B comment). Pure."""
    if claim_quals == source_quals:
        return True
    source_has_currency = any(unicodedata.category(c) == "Sc" for c in source_quals)
    if source_has_currency:
        return False
    claim_non_currency = frozenset(c for c in claim_quals if unicodedata.category(c) != "Sc")
    return claim_non_currency == source_quals


def _figure_qualifiers(before: str, after: str) -> frozenset[str]:
    """Return the qualifier glyphs of a figure from its surrounding text.

    *before* is the text up to (not including) the figure's first digit;
    *after* is the text following the figure token. Pure.
    """
    run: list[str] = []
    i = len(before)
    # R26-02 (round 26): a qualifier separated from its digit by a space, NBSP
    # or zero-width character ("- 12%", "~ 40%") was dropped and a bare figure
    # matched. Skip such gaps first. Fail-closed: it can only find MORE
    # qualifiers, so a figure can only match FEWER claims.
    while i > 0 and (before[i - 1].isspace() or before[i - 1] in "\u200b\u200c\u200d\u2060\ufeff"):
        i -= 1
    while i > 0:
        ch = before[i - 1]
        if ch == "." or unicodedata.category(ch) in _FIGURE_PREFIX_CATEGORIES:
            run.append(ch)
            i -= 1
            continue
        break
    if run and i > 0 and before[i - 1].isalnum():
        run = []
    quals = set(run)
    # R26-03 (round 26): an accounting negative "(12%)" / "($4M)" is a SIGN,
    # written as a wrapping pair. It was ignored, so a claim of "(12%)"
    # grounded a source "12%". Marked as its own qualifier so equality is
    # required both ways. Fail-closed: it only adds a qualifier, so a figure can
    # only match FEWER figures.
    # CEILING: a non-negative parenthetical aside ("strong growth (12%)") now
    # also reads as signed and refuses against a bare "12%" (Error-A); upgrade
    # path: read the enclosing phrase, not just the wrapping glyphs.
    j = i
    while j > 0 and (before[j - 1].isspace() or before[j - 1] in "\u200b\u200c\u200d\u2060\ufeff"):
        j -= 1
    if j > 0 and before[j - 1] == "(" and after.lstrip(" \t\u00a0\u200b\u200c\u200d\u2060\ufeff").startswith(")"):
        quals.add("(")  # one glyph: callers run unicodedata.category on each
    if after:
        ch = after[0]
        if ch in _FIGURE_SUFFIX_MARKS or unicodedata.category(ch) == "Sc":
            quals.add(ch)
    return frozenset(quals)


# R5 (red team R46, families N8-N10): HOW A FIGURE IS WRITTEN is part of it.
#
# Four shapes certified PASS 100.0 on main, each because the reader took a
# FRAGMENT of the written figure, or its float value, as the figure:
#   N8  "1 200 pilots"  -> "200 pilots"   (space group read as two numbers)
#   N9  "40-50 pilots"  -> "50 pilots"    (range endpoint stated as the value)
#   N10 "03/04/2023"    -> "04/03/2023"   (date components matched in any order)
#   N10 "2.10"          -> "2.1"          (version compared as a float)
# The repair keeps the value comparison and adds what the writing states:
#   * a space-grouped figure carries _SPACE_GROUPED_MARK (both sides);
#   * a range endpoint carries _RANGE_LOW_MARK / _RANGE_HIGH_MARK (both sides);
#   * a figure written with a decimal point carries its fraction digits, and
#     two dotted figures match only when those digits are identical;
#   * a slash/dash date is ONE token, matched as the same ordered string.
# Every mark is compared by the existing qualifier-set EQUALITY, so each can
# only split a match, never create one (fail-closed). The marks are private-use
# code points so no source glyph can ever supply or cancel one.
#
# The one relaxation, and why it is not PASS-enabling: a claim that states a
# BOUND ("up to 50", "at most 50", "no more than 50") may match a source's
# upper range endpoint, and "at least 40" / "no fewer than 40" / "no less than
# 40" its lower endpoint. That only re-admits what main already admitted (main
# had no range reading at all); a missing bound phrase leaves the claim
# REFUSED, so the lexicon's missing member points away from PASS (D-69).
_SPACE_GROUPED_MARK = "\ue000"
_RANGE_LOW_MARK = "\ue001"
_RANGE_HIGH_MARK = "\ue002"

_FIGURE_SUFFIX_WORDS = r"(?:%|percent|million|billion|bn|k|m)"
# U+2212 (minus) and "~" between two digits are also range joiners (D-149).
_DASHES = "\\-\u2010\u2011\u2012\u2013\u2014\u2015\u2212~"
# Text BEFORE a figure that makes it the HIGH end of a range: "40-",
# "between 40 and " (an optional "$" may sit right before the digit).
_RANGE_HIGH_BEFORE_RE = _re.compile(
    r"(?:\d[\d,.]*\s*" + _FIGURE_SUFFIX_WORDS + r"?\s*[" + _DASHES + r"]\s*"
    r"|\bbetween\s+\$?\d[\d,.]*\s*" + _FIGURE_SUFFIX_WORDS + r"?\s+and\s+)\$?$",
    _re.IGNORECASE,
)
# "40 to 50" is a range too — UNLESS the low figure follows "from" or "by",
# where "X to Y" is a CHANGE of value ("rose by 300 to 1,000", "fell from 50 to
# 40"): there both figures are real values and each grounds on its own. Group 1
# captures that change word; a match with it is not a range. Narrowed ONCE
# after measurement: without it the v3 corpus's honest r46_n11 control ("rose by
# 300" against "rose by 300 to 1,000") fell 15 -> 0. Direction of a missing
# member (D-69): a change word NOT listed leaves "X to Y" read as a range, i.e.
# refused — the safe side.
# CEILING: a SPAN written "from 40 to 50 pilots" is read as a change, so a claim
# "50 pilots" grounds against it (main's behaviour, not a new acceptance).
# Upgrade path: tell a change verb ("rose", "fell") from a span noun phrase.
_RANGE_HIGH_TO_BEFORE_RE = _re.compile(
    r"(\b(?:from|by)\s+)?\$?(?<![\d,.])\d[\d,.]*\s*" + _FIGURE_SUFFIX_WORDS
    + r"?\s+(?:to|through)\s+\$?$",
    _re.IGNORECASE,
)
_CHANGE_OF_VALUE_BEFORE_RE = _re.compile(r"\b(?:from|by)\s+\$?$", _re.IGNORECASE)
# Text AFTER a figure token that makes it the LOW end of a range.
_RANGE_LOW_AFTER_RE = _re.compile(
    r"^\s*[" + _DASHES + r"]\s*\$?\d", _re.IGNORECASE,
)
_RANGE_LOW_TO_AFTER_RE = _re.compile(r"^\s*(?:to|through)\s+\$?\d", _re.IGNORECASE)
_RANGE_LOW_BETWEEN_BEFORE_RE = _re.compile(r"\bbetween\s+\$?$", _re.IGNORECASE)
_RANGE_LOW_BETWEEN_AFTER_RE = _re.compile(r"^\s*and\s+\$?\d", _re.IGNORECASE)
# A claim's stated bound (the only words that let a single figure match a
# range endpoint).
_UPPER_BOUND_BEFORE_RE = _re.compile(
    r"\b(?:up\s+to|at\s+most|no\s+more\s+than)\s+\$?$", _re.IGNORECASE)
_LOWER_BOUND_BEFORE_RE = _re.compile(
    r"\b(?:at\s+least|no\s+fewer\s+than|no\s+less\s+than)\s+\$?$", _re.IGNORECASE)

# A date written with "/" or "-" between three digit groups, the same
# separator twice: "03/04/2023", "2023-03-04". Matched as ONE ordered string.
# CEILING: "3/4/2023" and "03/04/2023" (the same date, padded differently) do
# not match, nor do "03.04.2023"-style dotted dates (still refused whole, as
# on main, because the float parse of a two-dot token fails). Upgrade path: a
# date parser that yields (component, position) without guessing locale.
# D-149: a date range written "01/04/2023-31/03/2024" (or ISO
# "2023-04-01-2024-03-31") is two dates: a date may be followed by "-" when
# another date follows, and may follow a "-" that follows a digit.
# CEILING: the same date with a different separator ("03/04/2023" vs
# "03-04-2023") is refused (Error-A, recoverable); upgrade path as above.
_DATE_RE = _re.compile(
    r"(?<![\w/.])(?<![^\d]-)\d{1,4}([/\-])\d{1,2}\1\d{1,4}"
    r"(?!\w|/\w|\.\d|-(?!\d{1,4}[/\-]\d{1,2}[/\-]\d{1,4}))")


def _date_spans(text: str) -> tuple[tuple[int, int], ...]:
    """(start, end) of every slash/dash date in *text*. Pure."""
    return tuple(m.span() for m in _DATE_RE.finditer(text))


def _date_in_sources(token: str, sources: list[RetrievedSource]) -> bool:
    """True iff the date *token* is written identically, as a whole date, in
    at least one source (NFKC). Pure."""
    return any(m.group(0) == token
               for src in sources for m in _DATE_RE.finditer(_nfkc(src.text)))


def _fraction_digits(token: str) -> str | None:
    """The digits after a figure's decimal point as written ("2.10" -> "10"),
    or None when the figure has no decimal point. Pure.

    CEILING: "2.0" against "2" (one side undotted) still matches by value, so
    a version "2.0" grounds a claim "2". Upgrade path: tell version context
    from quantity context.
    CEILING: trailing zeros now refuse — "2.50%" vs "2.5%", "1.50 million" vs
    "1.5 million" (Error-A, recoverable). Upgrade path: same as above; only a
    version context needs the digits compared as strings.
    """
    m = _re.search(r"\d\.(\d+)", token)
    return m.group(1) if m else None


# The range and bound readers only look at the text right next to a figure.
# Cutting the windows keeps a source scan linear: an end-anchored regex
# searched over the WHOLE prefix of a long source is quadratic in its length.
# CEILING: a range or bound phrase longer than the window (a figure of more
# than ~40 characters before "to"/"and") is not read, so its figure is
# compared as a bare value (main's behaviour). Upgrade path: tokenise figures
# once per source and read neighbours by index.
_FORM_WINDOW = 64


def _written_form_marks(before: str, token: str, after: str) -> frozenset[str]:
    """The R5 marks of a figure *token* between *before* and *after*:
    space-grouped, low range end, high range end. Pure."""
    before = before[-_FORM_WINDOW:]
    after = after[:_FORM_WINDOW]
    marks: set[str] = set()
    if _re.search(r"\d \d{3}", token):
        marks.add(_SPACE_GROUPED_MARK)
    high_to = _RANGE_HIGH_TO_BEFORE_RE.search(before)
    if _RANGE_HIGH_BEFORE_RE.search(before) or (high_to and not high_to.group(1)):
        marks.add(_RANGE_HIGH_MARK)
    if _RANGE_LOW_AFTER_RE.match(after) or (
            _RANGE_LOW_TO_AFTER_RE.match(after)
            and not _CHANGE_OF_VALUE_BEFORE_RE.search(before)) or (
            _RANGE_LOW_BETWEEN_BEFORE_RE.search(before)
            and _RANGE_LOW_BETWEEN_AFTER_RE.match(after)):
        marks.add(_RANGE_LOW_MARK)
    return frozenset(marks)


def _claim_bound_mark(before: str) -> str | None:
    """The range-end mark a claim's stated bound licenses ("up to 50" ->
    _RANGE_HIGH_MARK, "at least 40" -> _RANGE_LOW_MARK), or None. Pure."""
    before = before[-_FORM_WINDOW:]
    if _UPPER_BOUND_BEFORE_RE.search(before):
        return _RANGE_HIGH_MARK
    if _LOWER_BOUND_BEFORE_RE.search(before):
        return _RANGE_LOW_MARK
    return None


def _figure_marks_agree(claim_quals: frozenset[str], bound: str | None,
                        source_quals: frozenset[str]) -> bool:
    """True iff a claim figure's qualifiers agree with a source figure's: equal
    (see _qualifiers_match), or the claim states the bound *bound* and the
    source figure is that end of a range with otherwise equal qualifiers.
    Pure."""
    if _qualifiers_match(claim_quals, source_quals):
        return True
    if bound is None or bound not in source_quals or bound in claim_quals:
        return False
    return _qualifiers_match(claim_quals, source_quals - {bound})


# R5b / P1 (OVN-1128-S1; C2 adversary round 3): a range written with ANY
# currency glyph is a range. The R5 range readers above allow only "$" next to
# a range figure, so "£40-£50", "€40–€50", "40€-50€", "£40 to £50" and
# "between £40 and £50" were read as two bare figures, and a claim of one
# endpoint ("£50", or a bare "50") certified PASS:GROUNDED.
#
# The glyph class is the whole Unicode currency category (Sc), not a list of
# symbols, so a missing member cannot exist. It is computed once from the
# Unicode database; Sc has no code point at or above U+20000 (asserted below,
# so a future Unicode version that adds one fails loud here instead of being
# silently unread).
#
# WHY A SEPARATE VETO rather than widening the R5 regexes in place: the R5
# marks feed a qualifier-set EQUALITY, and equality is not monotone — giving
# the CLAIM a mark it lacked can make it equal to a source that had that mark
# ("£40-£50" against a currency-less "40-50" would newly ground). These marks
# are therefore compared in a second, additional check (numeric_ok) that can
# only refuse a match the R5 checks already accepted. Fail-closed by
# construction: it adds a `continue`, never removes one.
_CURRENCY_SCAN_LIMIT = 0x20000
_CURRENCY_GLYPHS = "".join(
    chr(c) for c in range(_CURRENCY_SCAN_LIMIT) if unicodedata.category(chr(c)) == "Sc")
if not _CURRENCY_GLYPHS or "$" not in _CURRENCY_GLYPHS or "£" not in _CURRENCY_GLYPHS:
    raise RuntimeError("unicodedata yielded no usable currency (Sc) class")
_CUR1 = "[" + _re.escape(_CURRENCY_GLYPHS) + "]"
_CUR = _CUR1 + "?"
_CUR_NUM = r"\d[\d,.]*(?: \d{3}(?!\d))*"
_RANGE_END_HIGH_BEFORE_RE = _re.compile(
    r"(?:" + _CUR_NUM + r"\s*" + _CUR + r"\s*" + _FIGURE_SUFFIX_WORDS + r"?\s*" + _CUR
    + r"\s*[" + _DASHES + r"]\s*"
    r"|\bbetween\s+" + _CUR + r"\s*" + _CUR_NUM + r"\s*" + _CUR + r"\s*"
    + _FIGURE_SUFFIX_WORDS + r"?\s*" + _CUR + r"\s+and\s+)" + _CUR + r"\s*$",
    _re.IGNORECASE,
)
_RANGE_END_HIGH_TO_BEFORE_RE = _re.compile(
    r"(\b(?:from|by)\s+)?" + _CUR + r"\s*(?<![\d,.])" + _CUR_NUM + r"\s*" + _CUR + r"\s*"
    + _FIGURE_SUFFIX_WORDS + r"?\s*" + _CUR + r"\s+(?:to|through)\s+" + _CUR + r"\s*$",
    _re.IGNORECASE,
)
_RANGE_END_CHANGE_BEFORE_RE = _re.compile(
    r"\b(?:from|by)\s+" + _CUR + r"\s*$", _re.IGNORECASE)
_RANGE_END_LOW_AFTER_RE = _re.compile(
    r"^\s*" + _CUR + r"\s*[" + _DASHES + r"]\s*" + _CUR + r"\s*\d", _re.IGNORECASE)
_RANGE_END_LOW_TO_AFTER_RE = _re.compile(
    r"^\s*(?:" + _CUR1 + r"\s+)?(?:to|through)\s+" + _CUR + r"\s*\d", _re.IGNORECASE)
_RANGE_END_BETWEEN_BEFORE_RE = _re.compile(
    r"\bbetween\s+" + _CUR + r"\s*$", _re.IGNORECASE)
_RANGE_END_BETWEEN_AFTER_RE = _re.compile(
    r"^\s*(?:" + _CUR1 + r"\s+)?and\s+" + _CUR + r"\s*\d", _re.IGNORECASE)

# R5b / P2 (digit form): a MAGNITUDE WORD written after a figure is part of
# it. "5 crore" is fifty million, "2 lakh" two hundred thousand, "2 thousand"
# two thousand; the numeric regex consumes only "million"/"billion"/"k"/"m"
# as suffixes, so "5 crore" was read as the figure 5 and a claim of "5"
# certified PASS:GROUNDED. The word is a mark compared in the same additional
# veto: both figures must carry the same magnitude word, or neither. No value
# is computed from it, so "2 lakh" never grounds "200,000" (that would be a
# PASS-enabling change, CLAUDE.md Escalation #1).
# 1 lakh = 100,000 and 1 crore = 10,000,000 by definition; they are members of
# the same closed lexicon as "thousand"/"million". Direction of a missing
# member (D-69): an unlisted magnitude word leaves the figure compared by value
# alone, i.e. main's behaviour — never a new acceptance.
# CEILING: a magnitude word separated from the figure by anything but spaces
# or one hyphen ("5 (five) crore") is not read; the figure is compared by
# value as on main. Upgrade path: read the figure's whole noun phrase.
_MAGNITUDE_WORD_CANON: dict[str, str] = {
    "hundred": "hundred", "hundreds": "hundred",
    "thousand": "thousand", "thousands": "thousand",
    "lakh": "lakh", "lakhs": "lakh",
    "crore": "crore", "crores": "crore",
    "million": "million", "millions": "million",
    "billion": "billion", "billions": "billion",
    "trillion": "trillion", "trillions": "trillion",
    "dozen": "dozen", "dozens": "dozen",
}
_MAGNITUDE_AFTER_RE = _re.compile(
    r"^\s*(?:[" + _DASHES + r"]\s*)?(" + "|".join(sorted(_MAGNITUDE_WORD_CANON, key=len, reverse=True))
    + r")(?![^\W\d_])",
    # re.ASCII: under Unicode IGNORECASE "trıllion" / "trİllion" (Turkish
    # dotless / dotted i) MATCHED, and their casefold is no key of
    # _MAGNITUDE_WORD_CANON — a KeyError on a source or claim (OVN-1128-S1
    # adversary). ASCII-only matching means the group is always an ASCII key;
    # an unread look-alike leaves the figure compared by value, as on main.
    _re.IGNORECASE | _re.ASCII,
)
# One private-use code point per magnitude word: the marks are compared by
# _qualifiers_match, which reads each mark as ONE glyph (unicodedata.category).
_MAGNITUDE_MARKS: dict[str, str] = {
    "hundred": "\ue010", "thousand": "\ue011", "lakh": "\ue012", "crore": "\ue013",
    "million": "\ue014", "billion": "\ue015", "trillion": "\ue016", "dozen": "\ue017",
}


# R5b / P4 (N9 alternatives): "40-to-50" and "40 or 50" state two figures
# exactly as "40-50" does; one of them is not the source's figure. Read as the
# same LOW / HIGH range ends (so "up to 50" keeps its bound licence).
_ALT_JOIN = r"(?:\s*[" + _DASHES + r"]\s*(?:to|through)\s*[" + _DASHES + r"]\s*|\s*\bor\s+)"
_ALT_HIGH_BEFORE_RE = _re.compile(
    _CUR_NUM + r"\s*" + _CUR + r"\s*" + _FIGURE_SUFFIX_WORDS + r"?\s*" + _CUR + _ALT_JOIN + _CUR + r"\s*$",
    _re.IGNORECASE)
_ALT_LOW_AFTER_RE = _re.compile(r"^\s*" + _CUR + _ALT_JOIN + _CUR + r"\s*\d", _re.IGNORECASE)
# R5b / P4 (N9, repeated noun): "40 pilots to 50 pilots" is the range "40-50
# pilots" with its noun written twice. Keyed on the SAME word after both
# figures, read from the source; a different noun ("gave 40 pilots to 50
# instructors") is not read as a range.
_NOUN_RANGE_HIGH_BEFORE_RE = _re.compile(
    r"(\b(?:from|by)\s+)?" + _CUR + r"\s*(?<![\d,.])" + _CUR_NUM + r"\s*" + _CUR
    + r"\s+([^\W\d_]+)\s+(?:to|through)\s+" + _CUR + r"\s*$", _re.IGNORECASE)
_NOUN_RANGE_LOW_AFTER_RE = _re.compile(
    r"^\s*" + _CUR + r"\s*([^\W\d_]+)\s+(?:to|through)\s+" + _CUR + r"\s*" + _CUR_NUM
    + r"\s*" + _CUR + r"\s+\1(?![^\W\d_])", _re.IGNORECASE)
_RANGE_END_FROM_BEFORE_RE = _re.compile(r"\bfrom\s+" + _CUR + r"\s*$", _re.IGNORECASE)

# R5b / P4 (N9, span): "from 40 to 50" was read as a CHANGE of value (R5's
# ceiling), so "enrolled 50 pilots" grounded against "enrolled from 40 to 50
# pilots". Its end figure now carries _CHANGE_TO_MARK and its start
# _CHANGE_FROM_MARK. These are not compared by equality: a source figure
# carrying one matches only a claim figure written right after the same word
# ("rose to 50", "from 40"), so hc_from_to's honest "rose to 50" keeps
# grounding while a bare "50" is refused. "by" ("rose by 300 to 1,000") is
# NOT marked: its figures are a delta and a value, each a real figure.
# CEILING: the licence is the word "to" / "from" before the claim figure,
# which the claim's author writes; "enrolled to 50 pilots" (ungrammatical)
# passes this check. Upgrade path: require the claim's verb phrase to match
# the source's around the figure.
_CHANGE_TO_MARK = "\ue020"
_CHANGE_FROM_MARK = "\ue021"
_CHANGE_MARKS: frozenset[str] = frozenset({_CHANGE_TO_MARK, _CHANGE_FROM_MARK})
_CHANGE_TO_BEFORE_RE = _re.compile(
    r"\bfrom\s+" + _CUR + r"\s*(?<![\d,.])" + _CUR_NUM + r"\s*" + _CUR + r"\s*"
    + _FIGURE_SUFFIX_WORDS + r"?\s*" + _CUR + r"\s+(?:to|through)\s+" + _CUR + r"\s*$",
    _re.IGNORECASE)
_CLAIM_TO_BEFORE_RE = _re.compile(r"\b(?:to|through)\s+" + _CUR + r"\s*$", _re.IGNORECASE)

# R5b / P4 (N8 fragments): the R5 grouped reader joins "1 200" only after a
# word boundary it accepts, so "total:1 200", "pilots-1 200", "and/1 200",
# "1'200", "1  200", "1\u200b200" and "1 200,5" read as the figures 1 and 200
# and a claim of "200" matched the fragment. A 3-digit group glued to a
# preceding 1-3 digit group by a grouping-like separator carries
# _GROUP_TAIL_MARK; that preceding group carries _GROUP_HEAD_MARK. Compared by
# equality, so an honest claim written the same way carries the same marks.
# A 4-digit group ("in 2019 200 pilots") is a year, not a group head, and is
# not marked.
# CEILING: two separate counts written side by side in a 1-3 / 3 digit shape
# ("12 100-page manuals") are read as one grouped figure and a claim of either
# is refused (Error-A, recoverable). Upgrade path: read grouping only where
# the source writes it consistently.
_GROUP_TAIL_MARK = "\ue022"
_GROUP_HEAD_MARK = "\ue023"
_GROUP_SEP = "[\\s'\u2019\u02bc\u2032\u200b\u200c\u200d\u2060\ufeff]+"
_GROUP_TAIL_BEFORE_RE = _re.compile(r"(?<![\d,.])\d{1,3}" + _GROUP_SEP + r"$")
_GROUP_HEAD_AFTER_RE = _re.compile(r"^" + _GROUP_SEP + r"\d{3}(?!\d)")


def _form_veto_marks(before: str, token: str, after: str) -> frozenset[str]:
    """R5b marks of a figure *token* between *before* (up to its first digit)
    and *after* (after its token): currency-aware range ends (P1), a trailing
    magnitude word (P2), alternatives, span ends and group fragments (P4).
    Compared only by the additional veto in numeric_ok. Pure.

    Whitespace runs in both windows are collapsed to one space first: the
    range readers chain optional whitespace, and a run of N spaces made their
    backtracking polynomial in N (100 figures each followed by 60 spaces took
    8 s against main's 0.03 s; OVN-1128-S1 adversary). The group-fragment
    reader is unaffected: its separator class accepts one space."""
    before = _re.sub(r"\s+", " ", before[-_FORM_WINDOW:])
    after = _re.sub(r"\s+", " ", after[:_FORM_WINDOW])
    marks: set[str] = set()
    high_to = _RANGE_END_HIGH_TO_BEFORE_RE.search(before)
    noun_high = _NOUN_RANGE_HIGH_BEFORE_RE.search(before)
    if (_RANGE_END_HIGH_BEFORE_RE.search(before) or (high_to and not high_to.group(1))
            or _ALT_HIGH_BEFORE_RE.search(before)
            or (noun_high and not noun_high.group(1)
                and _re.match(r"\s*" + _re.escape(noun_high.group(2)) + r"(?![^\W\d_])",
                              after, _re.IGNORECASE))):
        marks.add(_RANGE_HIGH_MARK)
    if _RANGE_END_LOW_AFTER_RE.match(after) or (
            _RANGE_END_LOW_TO_AFTER_RE.match(after)
            and not _RANGE_END_CHANGE_BEFORE_RE.search(before)) or (
            _RANGE_END_BETWEEN_BEFORE_RE.search(before)
            and _RANGE_END_BETWEEN_AFTER_RE.match(after)) or (
            _ALT_LOW_AFTER_RE.match(after)) or (
            _NOUN_RANGE_LOW_AFTER_RE.match(after)
            and not _RANGE_END_CHANGE_BEFORE_RE.search(before)):
        marks.add(_RANGE_LOW_MARK)
    if _CHANGE_TO_BEFORE_RE.search(before):
        marks.add(_CHANGE_TO_MARK)
    if _RANGE_END_FROM_BEFORE_RE.search(before) and _RANGE_END_LOW_TO_AFTER_RE.match(after):
        marks.add(_CHANGE_FROM_MARK)
    digits = token.lstrip("$")
    if _re.match(r"\d{3}(?!\d)", digits) and _GROUP_TAIL_BEFORE_RE.search(before):
        marks.add(_GROUP_TAIL_MARK)
    if _re.fullmatch(r"\d{1,3}", digits.strip()) and _GROUP_HEAD_AFTER_RE.match(after):
        marks.add(_GROUP_HEAD_MARK)
    # A currency glyph written right after the figure ("40€ lakh" is not a
    # shape, but "40€" is) sits between the figure and any magnitude word.
    mag = _MAGNITUDE_AFTER_RE.match(after.lstrip(_CURRENCY_GLYPHS))
    if mag:
        marks.add(_MAGNITUDE_MARKS[_MAGNITUDE_WORD_CANON[mag.group(1).lower()]])
    return frozenset(marks)


def _claim_change_licence(before: str) -> frozenset[str]:
    """The span-end marks a claim figure's own wording licenses: "to 50" ->
    _CHANGE_TO_MARK, "from 40" -> _CHANGE_FROM_MARK. Pure."""
    before = before[-_FORM_WINDOW:]
    out: set[str] = set()
    if _CLAIM_TO_BEFORE_RE.search(before):
        out.add(_CHANGE_TO_MARK)
    if _RANGE_END_FROM_BEFORE_RE.search(before):
        out.add(_CHANGE_FROM_MARK)
    return frozenset(out)


def _claim_bound_veto_mark(before: str) -> str | None:
    """As _claim_bound_mark, but reading a bound before ANY currency glyph
    ("up to £50"). Pure."""
    before = before[-_FORM_WINDOW:]
    if _re.search(r"\b(?:up\s+to|at\s+most|no\s+more\s+than)\s+" + _CUR + r"\s*$",
                  before, _re.IGNORECASE):
        return _RANGE_HIGH_MARK
    if _re.search(r"\b(?:at\s+least|no\s+fewer\s+than|no\s+less\s+than)\s+" + _CUR + r"\s*$",
                  before, _re.IGNORECASE):
        return _RANGE_LOW_MARK
    return None


# R5b / P3: a slash/dash date followed by a hyphen-WORD ("03/04/2023-dated
# memo", "2023-03-04-based", "03/04/2023-the") is still a date. _DATE_RE
# refuses a date followed by "-" unless another date follows (so a date range
# reads as two dates), which made "03/04/2023-dated" no date at all: its
# components were compared as loose figures, in any order, and the swapped
# "04/03/2023-dated" certified PASS:GROUNDED. This reader also accepts "-"
# followed by a letter. It drives ONE additional check in numeric_ok (each
# such claim date must be written identically, as such a date, in a source);
# _DATE_RE and every check that consults it are unchanged, so this can only
# add a refusal.
# P4 extends the same reader to a date followed by "-<digits>"
# ("03/04/2023-2024", d_dash_year): ANY "-" suffix leaves the date a date.
_DATE_ANY_SUFFIX_RE = _re.compile(
    r"(?<![\w/.])(?<![^\d]-)\d{1,4}([/\-])\d{1,2}\1\d{1,4}"
    r"(?!\w|/\w|\.\d)")


def _suffixed_dates(text: str) -> tuple[str, ...]:
    """Every date in *text* as _DATE_ANY_SUFFIX_RE reads it, in order. Pure."""
    return tuple(m.group(0) for m in _DATE_ANY_SUFFIX_RE.finditer(text))


# CEILING: punctuation before a recognized unit is ambiguous; upgrade to a
# phrase parser to distinguish punctuation from a malformed unit attachment.
_PUNCTUATED_UNIT_RE = _re.compile(
    r"\s?(?:%|percent|" + _BYTE_SUFFIX + r"|million|billion|bn|k|m)(?![A-Za-z])",
    _re.IGNORECASE,
)


def _punctuated_unit(token: str, after: str) -> bool:
    return bool(token.rstrip().endswith((",", ".")) and _PUNCTUATED_UNIT_RE.match(after))


def _extract_numeric_mentions(
    text: str,
) -> list[tuple[float, str, str | None, str | None, frozenset[str], str | None, bool, frozenset[str]]]:
    """Return all parseable (value, unit, rate, quantity, qualifiers,
    fraction_digits, in_date, veto_marks) tuples in *text*. `in_date` is True
    for a digit group inside a slash/dash date (R5 / N10): numeric_ok lets it
    match only a claim figure that is itself inside a date. `veto_marks` are
    the R5b marks (_form_veto_marks) compared by numeric_ok's additional veto.

    NFKC-normalizes before scanning; the dimensional context (measured quantity
    + rate denominator) is read from the windows around each numeric mention:
    "128000 operations per second" → (128000.0, "absolute", "second",
    "operation"). `rate`/`quantity` are None when the mention asserts none.
    May contain duplicates. Pure function.
    """
    normalized = _nfkc(text)
    out: list[tuple[float, str, str | None, str | None, frozenset[str], str | None, bool,
                    frozenset[str]]] = []
    dates = _date_spans(normalized)
    # Preserve offsets while treating invisible format and combining marks as gaps.
    group_text = "".join(" " if unicodedata.category(ch) in {"Cf", "Mn", "Me"}
                         else ch for ch in normalized)
    malformed = [m.span() for m in _MALFORMED_SOURCE_GROUP_RE.finditer(group_text)
                 if _SOURCE_GROUP_SPACE_RE.search(m.group())]
    for m in _SOURCE_NUMERIC_RE.finditer(normalized):
        if any(m.start() < hi and lo < m.end() for lo, hi in malformed):
            continue
        _tok = m.group(0)
        if _punctuated_unit(_tok, normalized[m.end():]):
            continue
        _ds = m.start() + (len(_tok) - len(_tok.lstrip("$")))
        if not _tok.startswith("$") and _identifier_span(normalized, _ds, m.end()) is not None:
            # B2: digits inside an identifier ("X200") are not a source figure.
            continue
        result = _parse_numeric_token(m.group(0))
        if result is not None:
            value, unit = result
            quantity, rate = _numeric_context(
                normalized[: m.start()], normalized[m.end():]
            )
            digit_start = m.start() + (len(m.group(0)) - len(m.group(0).lstrip("$")))
            quals = _figure_qualifiers(
                normalized[:digit_start], normalized[m.end():]
            ) | _written_form_marks(
                normalized[:digit_start], m.group(0), normalized[m.end():]
            )
            in_date = any(lo <= m.start() < hi for lo, hi in dates)
            veto = _form_veto_marks(normalized[:digit_start], m.group(0), normalized[m.end():])
            out.append((value, unit, rate, quantity, quals, _fraction_digits(m.group(0)), in_date,
                        veto))
    return out


def numeric_ok(claim: Claim, sources: list[RetrievedSource]) -> bool:
    """Return True iff every numeric_token in the claim matches a (value, unit)
    pair present in at least one source, after unit normalization.

    Matching rules:
    - NFKC-normalize all text before any comparison.
    - Parse claim token and source numeric expressions into canonical (value, unit) pairs.
    - Two tokens match iff BOTH value AND unit are equal.
    - "percent" and "absolute" are distinct unit types:
        25% ≠ bare 25  (percent vs absolute — CRITICAL: prevents false grounding)
        25% == 25%     (same unit)
        25% == 25 percent (both map to unit="percent")
    - Order-of-magnitude mismatches are always False (e.g. $4M ≠ $4,000).
    - Unit normalization: $4M ≡ $4,000,000 ≡ 4 million USD ≡ 4000000 (all "absolute").
    - Only k / m / M / million / bn / billion suffixes normalized within "absolute".
    - Exotic units → fail-closed (parse returns None → no match).
    - Dimensional unit (OI-MOAT-01, completed round 2): a numeric mention
      carries a measured QUANTITY ("operations", "gigabytes") and a RATE
      denominator ("per second") beyond its magnitude. Whenever the CLAIM
      states one of these, the matching source mention must carry the SAME
      canonical value — a differently-qualified or differently-measured source
      occurrence does not match (fail-closed). Surface form is irrelevant:
      "each minute", "per-minute", "a minute", "hourly", a qualifier before
      the number, and homoglyph spellings ("рer") all read as the rate they
      assert. When the claim states no rate/quantity, matching is by
      value+unit as before (a bare claim number asserts no dimension).
    - If claim.numeric_tokens is empty, returns True (vacuously grounded).
    - If sources is empty and numeric_tokens non-empty, returns False.

    Pure function — no LLM, no network, no random, no wall-clock.
    """
    if not claim.numeric_tokens:
        return True

    if not sources:
        return False

    # Pre-compute all source (value, unit, rate, quantity) mentions once.
    source_mentions: list[tuple[float, str, str | None, str | None, frozenset[str], str | None, bool,
                                frozenset[str]]] = []
    for source in sources:
        source_mentions.extend(_extract_numeric_mentions(source.text))

    # Read each claim token's dimensional context from the claim text. Tokens
    # are consumed left-to-right so a repeated value takes successive
    # occurrences. A token not locatable in the text (e.g. a hand-built Claim)
    # carries no context — status-quo semantics, never a new false PASS.
    claim_text_normalized = _CITATION_RE.sub("", _nfkc(claim.text))
    claim_dates = _date_spans(claim_text_normalized)
    search_from = 0
    for token in claim.numeric_tokens:
        if _is_identifier_token(token):
            # B2: an identifier is matched EXACTLY (whole word), never by value.
            if not _identifier_in_sources(token, sources):
                return False
            pos = claim_text_normalized.find(token, search_from)
            if pos != -1:
                search_from = pos + len(token)
            continue
        claim_pair = _parse_numeric_token(token)
        if claim_pair is None:
            # Cannot parse claim token — fail-closed.
            return False
        claim_val, claim_unit = claim_pair

        claim_rate: str | None = None
        claim_quantity: str | None = None
        # W2B: a token not locatable in the text carries only the "$" its own
        # string states — never fewer qualifiers than it visibly has.
        claim_quals: frozenset[str] = frozenset({"$"}) if token.startswith("$") else frozenset()
        claim_bound: str | None = None
        # R5: a token not locatable in the text still carries its own grouping.
        claim_quals = claim_quals | _written_form_marks("", token, "")
        claim_frac = _fraction_digits(token)
        # R5 / N10: an unlocatable token is treated as NOT in a date, so it can
        # never borrow a source date's digits (fail-closed).
        claim_in_date = False
        # R5b: an unlocatable token states no range end and no magnitude word,
        # so it can match only a source figure that states none either.
        claim_veto: frozenset[str] = frozenset()
        claim_veto_bound: str | None = None
        claim_licence: frozenset[str] = frozenset()
        pos = claim_text_normalized.find(token, search_from)
        if pos == -1:
            pos = claim_text_normalized.find(token)
        if pos != -1:
            token_end = pos + len(token)
            punctuation = _re.match(r"[,.]+", claim_text_normalized[token_end:])
            if punctuation and _punctuated_unit(
                punctuation.group(0), claim_text_normalized[token_end + punctuation.end():]
            ):
                return False
            claim_quantity, claim_rate = _numeric_context(
                claim_text_normalized[:pos], claim_text_normalized[token_end:]
            )
            digit_start = pos + (len(token) - len(token.lstrip("$")))
            claim_quals = _figure_qualifiers(
                claim_text_normalized[:digit_start],
                claim_text_normalized[token_end:],
            ) | _written_form_marks(
                claim_text_normalized[:digit_start], token,
                claim_text_normalized[token_end:],
            )
            claim_bound = _claim_bound_mark(claim_text_normalized[:digit_start])
            claim_in_date = any(lo <= pos < hi for lo, hi in claim_dates)
            claim_veto = _form_veto_marks(
                claim_text_normalized[:digit_start], token, claim_text_normalized[token_end:])
            claim_veto_bound = _claim_bound_veto_mark(claim_text_normalized[:digit_start])
            claim_licence = _claim_change_licence(claim_text_normalized[:digit_start])
            search_from = token_end

        if claim_unit == "percent" and any(unicodedata.category(c) == "Sc" for c in claim_quals):
            return False

        matched = False
        for s_val, s_unit, s_rate, s_quantity, s_quals, s_frac, s_in_date, s_veto in source_mentions:
            if claim_val != s_val or claim_unit != s_unit:
                continue
            # R5 / N10: a digit group of a source DATE is not a standalone
            # figure; only a claim figure inside a date may match it.
            if s_in_date and not claim_in_date:
                continue
            # R5 / N10: two figures both written with a decimal point must
            # carry the same fraction digits ("2.10" is not "2.1").
            if claim_frac is not None and s_frac is not None and claim_frac != s_frac:
                continue
            # W2B: sign / comparator / currency / leading point / per-mille
            # must be stated identically on both sides; R5 adds grouping and
            # range ends, with a stated bound admitting its own range end.
            if not _figure_marks_agree(claim_quals, claim_bound, s_quals):
                continue
            # R5b, ADDITIONAL (can only refuse): currency-aware range ends and
            # a trailing magnitude word must agree too, a stated bound again
            # admitting its own range end.
            if not _figure_marks_agree(claim_veto - _CHANGE_MARKS, claim_veto_bound,
                                       s_veto - _CHANGE_MARKS):
                continue
            # R5b / P4: a span end ("from 40 to 50") matches only a claim
            # figure whose own wording states that end ("to 50", "from 40").
            if not (s_veto & _CHANGE_MARKS) <= claim_licence:
                continue
            # An asserted rate/quantity must be matched by the source mention;
            # an unasserted one imposes no constraint.
            if claim_rate is not None and claim_rate != s_rate:
                continue
            if claim_quantity is not None and claim_quantity != s_quantity:
                continue
            matched = True
            break
        if not matched:
            return False

    # R5 / N10, ADDITIONAL to every per-component check above (each digit group
    # of a date has already been matched with its own qualifiers, unit and
    # context, exactly as on main): a slash/dash date in the claim must also be
    # written identically, as a whole date, in a source — so the components
    # cannot be reordered ("04/03/2023" against "03/04/2023").
    for lo, hi in claim_dates:
        if not _date_in_sources(claim_text_normalized[lo:hi], sources):
            return False

    # R5b / P3, ADDITIONAL: a date followed by a hyphen-word ("03/04/2023-dated")
    # must also be written identically, as such a date, in a source.
    source_word_dates = {d for src in sources for d in _suffixed_dates(_nfkc(src.text))}
    for date in _suffixed_dates(claim_text_normalized):
        if date not in source_word_dates:
            return False

    return True


# ---------------------------------------------------------------------------
# J-43 — a figure SPELLED IN WORDS, inside a relational claim.
#
# `_NUMERIC_RE` requires a digit, so "ninety-seven percent of all type 2
# diabetes" produced no numeric_tokens, the R10C-04 guard was skipped
# vacuously, and the claim certified GROUNDED at PASS 100.0 against a store
# holding no such figure. One keystroke separated "97%" (refused) from
# "ninety-seven percent" (certified) — and the spelled form is the one a
# reader quotes without noticing it was never checked.
#
# WHY THIS IS NOT THE ENUMERATION THE PROJECT'S OWN LAW FORBIDS. The law says
# never key a moat rule on a surface property the AUTHOR CONTROLS (round 3's
# token count, round 4's Title Case). The set below is not such a property: the
# English cardinal number words are a CLOSED lexicon — a writer cannot invent a
# new word for 97 and still be understood, which is the whole point of writing
# the figure in words. That is the difference between this set and, say, a list
# of comment syntaxes (J-41r), where the space of ways to write the same thing
# is genuinely open.
#
# WHAT IT DOES NOT DO. It does not parse. There is no value, no unit, no
# comparison — "ninety-seven" is never turned into 97, and therefore never
# matched against a source's "97%". The rule is pure VERBATIM PRESENCE, exactly
# as Sai ruled on 2026-10-02: the spelled phrase must occur, contiguously, in a
# source the claim CITES. A source that spells the figure the same way grounds
# it; a source that writes it in digits does not, and the honest verdict there
# is a refusal, because proving "ninety-seven" means "97" requires a parser the
# moat does not have.
#
# "one" IS DELIBERATELY ABSENT. Its determiner and pronoun uses ("one of the
# mechanisms", "no one") dominate its numeric use by a wide margin, and every
# one of them would become a refusal. A spelled figure of one that carries a
# scale word is still checked, because the scale word is in the set
# ("one million" -> the phrase "one million" is checked via "million").
# CEILING: a bare spelled "one" with no scale word is NOT checked; it breaks on
# a draft asserting a fabricated count of exactly one. Upgrade path is
# part-of-speech disambiguation, which needs a tagger the verdict path may not
# import — so the hole is recorded rather than closed.
#
# ORDINALS AND VAGUE QUANTIFIERS ARE ALSO ABSENT, for opposite reasons:
# ordinals ("the third mechanism") are overwhelmingly non-quantitative in this
# position, and vague quantifiers ("almost all", "the vast majority") are an
# OPEN class — there is no closed lexicon of ways to be vague, so enumerating
# them is precisely the trap this comment opens by naming. That residue stays
# pinned as a strict xfail in test_moat_r10c04_relational_numeric.py.
_SPELLED_NUMBER_WORDS: frozenset[str] = frozenset({
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty",
    "sixty", "seventy", "eighty", "ninety",
    "hundred", "thousand", "million", "billion", "trillion", "dozen",
    # R12-05 (round 12): these five were MISSING, and they are the ordinary way
    # a draft overstates a magnitude — "causes thousands of customer refunds"
    # produced NO phrase, so J-43's guard ran vacuously and the claim certified
    # at PASS 100.0 while the digit form was refused on the same store. That is
    # the round-4 anti-pattern ("an unreadable field read as UNCONSTRAINED")
    # inside the very change whose comment cites it. They are members of the
    # same closed lexicon — a writer cannot invent a new word for "thousands"
    # either — so omitting them was not the open-class trap, it was five
    # missing strings.
    "hundreds", "thousands", "millions", "billions", "trillions", "dozens",
})


# R5 / N7 (red team R46, 2026-11-21): a spelled figure is the WHOLE run.
#
# `spelled_quantity_ok` used to ask only whether the claim's phrase occurred
# contiguously somewhere in a source, so "two pilots" grounded against a source
# saying "two hundred pilots" — "two" is a sub-run of "two hundred" — at PASS
# 100.0. The digit form ("2" vs "200") was refused on the same store. The fix
# compares RUN TO RUN: the claim's phrase must equal one of the source's own
# maximal runs, so a fragment of a larger spelled figure is never that figure.
#
# A run also absorbs a CONNECTOR sandwiched between two number words ("two
# hundred AND fifty", "forty TO fifty", "two OR three", "two POINT five"), so a
# compound or a spelled range is one figure on both sides, and a single
# endpoint ("fifty") is not a run of the source's "forty to fifty".
#
# Which way does a missing member point (D-69)? A word missing from
# `_SPELLED_NUMBER_WORDS` or from `_SPELLED_RUN_CONNECTORS` SPLITS a source run
# into sub-runs, and a claim equal to a sub-run grounds — which is exactly the
# substring behaviour this replaces, never more. So a missing member leaves a
# figure at main's (weaker) status quo; it can never accept what main refused.
# CEILING: a source run split by an unlisted word ("forty-odd thousand",
# "a hundred-plus") — or by a footnote mark, an HTML comment or a citation
# marker ("two^1 hundred", "two [S3] hundred") — lets a claim of one fragment
# ("forty", "two") ground. That is main's behaviour, never a new acceptance. Upgrade
# path: carry the source token AFTER the run and require the claim's counted
# noun to follow it, or add the splitting word to the connector set once a
# corpus shows it.
# CEILING: a spelled LIST merges into one run — "two, three and five
# pilots" tokenises without the commas, so the claim "five pilots" is refused
# against it (Error-A, recoverable). Upgrade path: break runs at punctuation
# in the raw text before tokenising.
_SPELLED_RUN_CONNECTORS: frozenset[str] = frozenset({"and", "to", "or", "point"})

# R5b / P2 (OVN-1128-S1): "lakh" (100,000) and "crore" (10,000,000) are
# magnitude words of the same closed lexicon as "thousand" / "million". They
# were missing, so "two lakh pilots" split into the runs "two" and (nothing),
# and a claim of "two pilots" equalled a whole run: PASS:GROUNDED. They join
# RUNS only — deliberately NOT `_SPELLED_NUMBER_WORDS`, which also decides what
# a relational endpoint phrase is (_is_quantity_token), a branch this change
# does not touch. Direction of a missing member (D-69): an unlisted magnitude
# word splits a run, which is main's behaviour, never a new acceptance.
_SPELLED_RUN_WORDS: frozenset[str] = _SPELLED_NUMBER_WORDS | frozenset({
    "lakh", "lakhs", "crore", "crores",
})


def _spelled_runs(tokens: list[str]) -> tuple[str, ...]:
    """Maximal runs of spelled number words in a token stream (connector rule
    as in _spelled_quantity_phrases). Any other token — including the "s3" of
    a citation marker left in a SOURCE — ends a run. Pure."""
    phrases: list[str] = []
    run: list[str] = []
    for i, tok in enumerate(tokens):
        if tok in _SPELLED_RUN_WORDS:
            run.append(tok)
            continue
        if (run and tok in _SPELLED_RUN_CONNECTORS and i + 1 < len(tokens)
                and tokens[i + 1] in _SPELLED_RUN_WORDS):
            run.append(tok)
            continue
        if run:
            phrases.append(" ".join(run))
            run = []
    if run:
        phrases.append(" ".join(run))
    return tuple(phrases)


def _spelled_quantity_phrases(text: str) -> tuple[str, ...]:
    """Return the maximal runs of spelled number words in *text*, in order.

    "causes ninety-seven percent of all type 2 diabetes" -> ("ninety seven",).
    Each run is the tokenizer's view of the phrase, space-joined, so hyphenation
    and NFKC variants collapse into one canonical form ("ninety-seven",
    "ninety seven" and full-width digits-as-words all normalise together).

    A connector word (`_SPELLED_RUN_CONNECTORS`) joins the run only when it
    sits BETWEEN two number words: "two hundred and fifty" -> ("two hundred
    and fifty",), "forty to fifty" -> ("forty to fifty",), but "two pilots and
    staff" -> ("two",). The same function reads claim and source, so an honest
    claim that spells the figure as its source does yields the same run.

    Duplicates are preserved: a claim naming two different spelled figures must
    have both of them present.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    return _spelled_runs(_tokenize(_strip_citations(text)))


# CEILING: only these explicit multiplier continuations are recognized; other
# constructions can still split a source number. Tokenization also discards
# punctuation, which can cause a refusal across punctuation. Upgrade: parse
# source number expressions with offsets and carry them into matching.
_MULTIPLIER_CONTINUATION_RE = _re.compile(
    r"^([a-z]+) (?:and (?:a|an|one) (?:half|quarter) (?:thousands?|hundreds?|millions?|billions?"
    r"|trillions?|lakhs?|crores?)|score)(?: |$)",
    _re.ASCII,
)


def _source_spelled_runs(stream: list[str]) -> frozenset[str]:
    """Remove continued number runs from existing source runs; never add one."""
    original = frozenset(_spelled_runs(stream))
    filtered = list(stream)
    for i, token in enumerate(stream):
        if token in _SPELLED_RUN_WORDS and _MULTIPLIER_CONTINUATION_RE.match(
                " ".join(stream[i:i + 5])):
            filtered[i] = "\ue024"
    return original & frozenset(_spelled_runs(filtered))


def spelled_quantity_ok(
    claim: Claim, sources: list[RetrievedSource]
) -> bool:
    """True iff every spelled quantity phrase in *claim* is a WHOLE spelled run
    of one of *sources* (R5 / N7: "two" is not the run "two hundred").

    Each phrase must equal a maximal run of a SINGLE source — not assembled
    across two. A relational claim cites the sources
    that corroborate its relation, and a figure belongs to one statement, so a
    "ninety" in one document and a "seven" in another is not evidence of
    "ninety-seven".

    - No spelled phrase in the claim  -> True (nothing asserted, nothing to
      check). This is the vacuous case and it is the status quo for every claim
      written in digits.
    - A spelled phrase and NO sources -> False. Every "I don't know" points
      away from PASS.

    CEILING: one claim combining two spelled figures that live in two different
    cited sources ("causes seventy percent of A and thirty percent of B") is
    satisfied phrase-by-phrase, each against whichever source carries it — so
    that case works. What does NOT work is a single phrase split across
    sources, and that is the intended refusal.

    Pure function — no LLM, no network, no random, no wall-clock.
    """
    phrases = _spelled_quantity_phrases(claim.text)
    if not phrases:
        return True
    if not sources:
        return False

    # Main's check, kept: the phrase must occur contiguously, on word
    # boundaries, in the token stream of a single source.
    streams = [_tokenize(source.text) for source in sources]
    joined = [" " + " ".join(stream) + " " for stream in streams]
    # R5 / N7, ADDITIONAL: the phrase must also EQUAL one whole run of that
    # same source: "two" is not a run of "two hundred". Source runs are built
    # from the UNSTRIPPED stream, so a citation marker inside a source ("two
    # [S3] hundred") breaks the run instead of joining its halves.
    # CEILING: a spelled bound ("up to fifty") is refused against a spelled
    # range ("forty to fifty"), while the digit form grounds (Error-A,
    # recoverable). Upgrade path: carry the range ends of a spelled run.
    runs: list[frozenset[str]] = []
    for source, stream in zip(sources, streams):
        filtered = _source_spelled_runs(stream)
        original = frozenset(_spelled_runs(stream))
        # CEILING: a near-copy that states the whole figure ("two and a half
        # thousand new pilots across its depots") is cut by the claim splitter at
        # "and a", so its first piece asserts only "two" and is refused here
        # (honest loss, OVN-1218 adversary hc_half_para1). Upgrade: read the
        # claim's run from the unsplit draft sentence.
        if filtered != original and _claim_contained_verbatim(
                _tokenize(_strip_citations(claim.text)), [source]):
            filtered = original
        runs.append(filtered)
    for phrase in phrases:
        needle = " " + phrase + " "
        if not any(needle in j and phrase in r for j, r in zip(joined, runs)):
            return False
    return True


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Absence check — verdict against query log
# ---------------------------------------------------------------------------

# Tokens to strip before head-noun extraction.
_ABSENCE_LEAD: tuple[str, ...] = (
    "there is no ", "there are no ", "we found no ", "no ", "not ",
    "does not exist ", "does not ",
)

# Stop words for head-noun extraction: determiners, prepositions, articles.
_HEAD_NOUN_STOPS: frozenset[str] = frozenset({
    "a", "an", "the", "any", "some", "this", "that", "these", "those",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as",
    "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "do", "does", "did", "will", "would", "could", "should",
    "may", "might", "must", "shall", "not", "no", "nor", "and", "or",
    "but", "so", "if", "then", "than", "about", "more", "also", "it",
    "its", "we", "you", "he", "she", "they", "there",
})


# Absence trigger phrases as one regex (longest alternative first so
# "there is no " wins over the embedded "no " at the same position).
# Negation cues that mark a source window as REPORTING an absence rather than
# asserting the thing claimed absent (RT3-04 content-contradiction check).
_ABSENCE_NEGATION_RE = _re.compile(
    r"\b(?:no|not|none|never|zero|without|absent|lacks?|lacking|"
    r"nothing|neither|nor|failed to|unable to|did not|does not|"
    r"could not|were not|was not|is not|are not)\b",
    _re.IGNORECASE,
)

_ABSENCE_LEAD_RE = _re.compile(
    "|".join(_re.escape(lead) for lead in sorted(_ABSENCE_LEAD, key=len, reverse=True)),
    _re.IGNORECASE,
)

_ANCHOR_PUNCT = ".,;:!?\"'()[]{}"


def _extract_absence_anchors(
    text: str,
) -> tuple[frozenset[str], str, frozenset[str]]:
    """Extract (strong_anchors, head_noun, subject_content) for the absence
    subject of *text*.

    *text* must already be NFKC-normalized and keep its ORIGINAL case —
    capitalization is the entity signal (OI-MOAT-04 fix).

    strong_anchors:  casefolded discriminating tokens of the negated subject —
                     named entities (capitalized after the trigger) and numeric
                     tokens (any token containing a digit), stop words excluded.
    head_noun:       the first non-stop content word (casefolded).
    subject_content: ALL non-stop content words of the negated subject. Round 2
                     (2026-07-14) showed head-noun-only anchoring still leaks:
                     "no benchmark for the streaming ingest workload" was
                     ABSENCE_SUPPORTED by two queries that merely said
                     "benchmark" and never touched a streaming ingest workload.
                     Coverage of the subject's content is what makes an
                     entity-free absence discriminating.

    Pure function.
    """
    match = _ABSENCE_LEAD_RE.search(text)
    remainder = text[match.end():] if match else text

    strong: set[str] = set()
    content: set[str] = set()
    head_noun = ""
    for raw_tok in remainder.split():
        tok = raw_tok.strip(_ANCHOR_PUNCT)
        if not tok:
            continue
        tok_cf = tok.casefold()
        if tok_cf in _HEAD_NOUN_STOPS:
            continue
        if not head_noun:
            head_noun = tok_cf
        content.add(tok_cf)
        if tok[0].isupper() or any(ch.isdigit() for ch in tok):
            strong.add(tok_cf)

    return frozenset(strong), head_noun, frozenset(content)


# A SPECIFIC entity-free subject (>= this many content words) demands more of a
# query than its head noun: the query must also carry at least one other content
# word of the subject. "No benchmark for the streaming ingest workload" is not
# evidenced by a session that only searched "benchmark"; "no changelog
# available" (a 2-word subject) still is, by "changelog release notes".
#
# Fractional coverage was tried first and rejected: it counts adjectives the
# subject carries but no query ever would ("no antidote APPROVED for the toxin
# in CURRENT guidelines"), which flipped a labeled-grounded corpus case to a
# false alarm (q37). Requiring one corroborating content word — rather than a
# fraction of all of them — is what distinguishes "the session searched for
# this" from "the session used this word".
_ABSENCE_SPECIFIC_SUBJECT_MIN: int = 3


def _stem(word: str) -> str:
    """Naive plural stem, used only for absence-subject matching so a claim's
    'guidelines' matches a query's 'guideline'. Substring matching already
    handles the reverse. Pure function."""
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


# Prepositions that introduce the DOMAIN an absence is asserted over, as opposed
# to ones that introduce an argument of the subject. "no antidote FOR the toxin"
# names what the antidote is for (subject); "no antidote ... IN current
# guidelines" names where the looking happened (scope). Only the latter set is
# used, deliberately: "of" and "for" attach to the subject and treating them as
# scope would fire this rule on ordinary noun phrases.
_ABSENCE_SCOPE_PREPS: frozenset[str] = frozenset({
    "in", "within", "across", "throughout", "among", "amongst", "under",
    "outside", "beyond",
})

# Quantifiers and deictics that carry no searchable content. "any regulated
# market" is searchable as *regulated market*; "any" is not something a query
# can be expected to contain, and requiring it would make the rule unsatisfiable.
_ABSENCE_SCOPE_GENERIC: frozenset[str] = frozenset({
    "any", "all", "every", "each", "some", "no", "other", "current", "such",
    "these", "those", "this", "that", "its", "their", "our", "known", "given",
})


def _absence_scope_terms(text: str) -> set[str]:
    """Return the stemmed content terms of the claim's SCOPE phrase, if any.

    The scope is the trailing prepositional phrase headed by one of
    `_ABSENCE_SCOPE_PREPS` — the domain the absence is asserted over. The LAST
    such preposition wins, because the scope is what the sentence closes on:
    "no mention of battery defects IN the X200 manual" scopes to the manual.

    An empty result means the claim asserts no explicit scope, and the caller
    must then leave the query rule exactly as it was. That is the fail-SAFE
    direction for this particular check: an unscoped absence is not thereby
    suspicious, and the corpus's only gold-GROUNDED absence ("...affecting the
    X200 drone") is unscoped by this definition — `affecting` is a subject
    modifier, not a domain.

    Pure function.
    """
    tokens = _tokenize(text)
    last = -1
    for i, tok in enumerate(tokens):
        if tok in _ABSENCE_SCOPE_PREPS:
            last = i
    if last == -1:
        return set()
    tail = tokens[last + 1:]
    return {
        _stem(w) for w in _content_words(tail)
        if w not in _ABSENCE_SCOPE_GENERIC
    }


def _query_covers_scope(query: str, scope_terms: set[str]) -> bool:
    """Return True iff *query* addresses the claim's scope.

    No scope asserted → vacuously True (the rule is off). Otherwise the query
    must carry at least one scope term, stem-matched for parity with the rest
    of this path.

    Pure function.
    """
    if not scope_terms:
        return True
    query_stems = {_stem(w) for w in _re.findall(r"\w+", _nfkc(query).casefold())}
    return bool(scope_terms & query_stems)


def check_absence(
    claim: Claim,
    queries: list[str],
    min_absence_searches: int = 2,
    source_texts: list[str] | None = None,
) -> Verdict:
    """Return ABSENCE_SUPPORTED or UNVERIFIED_ABSENCE for an absence claim.

    Anchoring (OI-MOAT-04 fix — discriminating tokens, not the bare head noun):

    - **Strong anchors present** (named entities / numerics in the negated
      subject): a query supports the absence ONLY IF it mentions EVERY strong
      anchor AND the subject's head noun. "We found no benchmark comparing
      MongoDB against Redis" is supported only by queries that went looking
      for a MongoDB-and-Redis *benchmark* — not by any two queries that
      happen to contain "benchmark", and not by queries that merely mention
      the entities while searching something else ("X200 pricing" cannot
      support "no mention of battery defects in the X200 manual"; the
      head-noun requirement is what blocks the generic-entity collision).
    - **No strong anchors** (entity-free subject): fall back to the head noun,
      but ONLY IF it is discriminating — a head noun present in a strict
      majority (>50%) of the session's distinct queries is a blanket corpus
      word and cannot evidence a targeted absence search (fail-closed:
      UNVERIFIED_ABSENCE).

    ABSENCE_SUPPORTED iff at least `min_absence_searches` DISTINCT non-empty
    queries (NFKC + casefold) support the absence under the applicable rule.

    The `queries` list is the session's distinct search/fetch queries
    (query_provenance values from the EvidenceStore). Matching is
    case-insensitive, NFKC-normalized, substring-based.

    Pure function — no LLM, no network, no random, no wall-clock.
    """
    strong, head_noun, subject_content = _extract_absence_anchors(_nfkc(claim.text))

    # RT3-04 (2026-08-30): CONTENT CONTRADICTION — check what was FOUND, not
    # only what was SEARCHED.
    #
    # Until now the absence path reasoned exclusively over query_provenance.
    # That left it structurally unable to notice the loudest possible
    # refutation: the retrieved sources containing the very thing claimed
    # absent. Against a store that is nothing but benchmark throughput
    # figures, "No benchmark throughput figures exist." was certified
    # ABSENCE_SUPPORTED at 100.0 — the gate asserting the opposite of its own
    # evidence, which is the single worst thing a grounding gate can do.
    #
    # The test mirrors the query-side rule exactly (head noun + at least one
    # corroborating content word, within ONE source) so that "discriminating"
    # means the same thing on both sides. A source that speaks to the subject
    # refutes the absence; refusing is fail-closed.
    if source_texts:
        others = {w for w in subject_content if w != head_noun}
        # Symmetry with the query side (R5-03): when the subject is NOT
        # specific enough for the query rule to demand a corroborator, this
        # rule must not demand one either — otherwise a non-specific subject
        # switches the contradiction check off while leaving the (weaker)
        # query check on, which is precisely backwards.
        contradiction_needs_corroborator = (
            len(subject_content) >= _ABSENCE_SPECIFIC_SUBJECT_MIN
        )
        # RT4-02 (2026-08-30): with a ONE-content-word subject there is no
        # "other" word, so the contradiction test below (`any(w in body for w
        # in others)`) is vacuously False and silently declines to run. The
        # gate then certified `No benchmark.` — the entire document — as
        # ABSENCE_SUPPORTED against a store of nothing but benchmarks.
        #
        # This is the round-4 anti-pattern in its purest form: a field too thin
        # to CHECK was read as a check that found NO OBJECTION. An absence
        # whose subject cannot be discriminated is not thereby supported; it is
        # unverifiable, and unverifiable must point away from PASS.
        if not strong and (not head_noun or not others):
            return Verdict.UNVERIFIED_ABSENCE
        for text in source_texts:
            for window in _split_sentences(text) or [text]:
                body = _nfkc(window).casefold()
                # Stem parity (RT4-02): the QUERY side stems its comparisons
                # while this side matched raw substrings, so a plural spelling
                # slipped past the contradiction check that the query check
                # would have caught. Both sides now stem.
                body_stems = {_stem(w) for w in _re.findall(r"\w+", body)}
                head_present = bool(head_noun) and (
                    head_noun in body or _stem(head_noun) in body_stems
                )
                corroborated = (
                    any(w in body or _stem(w) in body_stems for w in others)
                    if contradiction_needs_corroborator
                    else True
                )
                mentions = (
                    (head_present and corroborated)
                    or (strong and all(a in body for a in strong))
                )
                if not mentions:
                    continue
                # An AFFIRMATIVE mention of the subject refutes the absence; a
                # NEGATED one corroborates it. Without this distinction the
                # check flips its own meaning: the corpus's labeled-grounded
                # absences (q13/q14/q37) are supported by sources that say
                # "No recall evidence was found" / "returned zero results" —
                # text that carries the subject's words precisely BECAUSE it
                # reports the absence. The first version of this check read
                # those as contradictions and turned three human-labeled
                # GROUNDED rows into false alarms (caught by the mandatory
                # corpus regeneration diff, not by the test suite).
                if _ABSENCE_NEGATION_RE.search(
                    _expand_negation_contractions(body)):
                    continue
                return Verdict.UNVERIFIED_ABSENCE

    # Distinct, non-empty, normalized queries.
    seen: set[str] = set()
    distinct: list[str] = []
    for q in queries:
        q_norm = _nfkc(q).casefold().strip()
        if q_norm and q_norm not in seen:
            seen.add(q_norm)
            distinct.append(q_norm)

    # OI-ABS-01 (2026-09-03): a query counts toward the two-search minimum ONLY
    # if it also addresses the claim's SCOPE — the domain the absence is
    # asserted over.
    #
    # Until now this path checked only the negated SUBJECT, so a writer could
    # search narrowly and assert broadly and be certified: "no recall of the
    # Zentara inhaler IN ANY REGULATED MARKET" was ABSENCE_SUPPORTED by two
    # queries carrying "zentara" and "recall", one of them explicitly the FDA —
    # a single jurisdiction standing in for all of them. Those two rows (q14,
    # q37) were the entire remaining Error-B in the corpus after ADR-006.
    #
    # The principle: to establish that something is absent from a domain you
    # must have looked in that domain. A search outside the claimed scope is
    # not weak evidence for the claim, it is NO evidence, so it must not count
    # toward the minimum rather than merely counting for less.
    #
    # Fail-closed: this can only remove queries from the count, never add them,
    # so no absence can move TOWARD ABSENCE_SUPPORTED because of it. When the
    # claim asserts no scope, _absence_scope_terms returns empty and every
    # query passes — the rule is off, and the corpus's one gold-GROUNDED
    # absence stays supported.
    scope_terms = _absence_scope_terms(_nfkc(claim.text))
    distinct = [q for q in distinct if _query_covers_scope(q, scope_terms)]

    if strong:
        match_count = sum(
            1
            for q in distinct
            if head_noun in q and all(a in q for a in strong)
        )
    else:
        if not head_noun or not subject_content:
            return Verdict.UNVERIFIED_ABSENCE
        # Entity-free subject: a query counts only if it carries the head noun
        # AND — when the subject is specific — at least one OTHER of its
        # content words. Head-noun-only matching let a session that merely
        # searched "benchmark" support "no benchmark for the streaming ingest
        # workload" (round 2, 2026-07-14).
        head_stem = _stem(head_noun)
        others = {_stem(w) for w in subject_content if w != head_noun}
        specific = len(subject_content) >= _ABSENCE_SPECIFIC_SUBJECT_MIN
        # R5-03 (2026-08-30): the two sides disagreed about "specific", and the
        # attacker stood in the disagreement. `There are no throughput
        # figures.` has a 2-content-word subject, so the QUERY side treats it
        # as non-specific and asks only for the head noun ("throughput",
        # present in both session queries) — while the CONTRADICTION side above
        # always demanded a corroborator ("figures", absent from every source),
        # so it could never fire. Result: the absence of the very thing every
        # source reports was certified at 100.0.
        # The fix is symmetry, applied above via _absence_specific().
        containing = [
            q
            for q in distinct
            if head_stem in q
            and (not specific or any(w in q for w in others))
        ]
        # A head noun present in a strict majority of a >=3-query session is a
        # blanket corpus word and evidences no targeted search.
        #
        # The >=3 gate is DELIBERATE and was re-validated on 2026-08-30: in a
        # 2-query session, "both queries mention the head noun" is the
        # signature of a TARGETED search, not of a blanket word. Removing the
        # gate rejected four legitimate absences (a changelog searched twice,
        # corpus q37's antidote+toxin pair, contraindications) — Error-A on
        # exactly the claims the absence path exists to support. RT3-04 is a
        # different defect and is fixed below, against the store's CONTENT.
        if len(distinct) >= 3 and 2 * len([q for q in distinct if head_noun in q]) > len(distinct):
            return Verdict.UNVERIFIED_ABSENCE
        match_count = len(containing)

    if match_count >= min_absence_searches:
        return Verdict.ABSENCE_SUPPORTED
    return Verdict.UNVERIFIED_ABSENCE


# ---------------------------------------------------------------------------
# Citation resolution
# ---------------------------------------------------------------------------

def resolve(citation: str, store: dict[str, RetrievedSource]) -> RetrievedSource | None:
    """Resolve a citation marker (e.g. '[S1]' or 'S1') to a RetrievedSource.

    Returns None when the key is absent from store.
    Does not mutate store or citation.
    """
    normalized = _nfkc(citation).strip()
    if normalized.startswith("[") and normalized.endswith("]"):
        key = normalized[1:-1]
    else:
        key = normalized
    return store.get(key)


# ---------------------------------------------------------------------------
# Relational grounding helpers
# ---------------------------------------------------------------------------

def _is_quantity_token(token: str) -> bool:
    """True iff *token* expresses a QUANTITY rather than an identity.

    Hyphen-joined compounds are judged part by part, because "ninety-seven" is
    one whitespace token and `_SPELLED_NUMBER_WORDS` holds single words — a
    compound slipped through and became part of the endpoint phrase, which
    would have checked the same figure twice under a weaker rule than J-43's.

    Pure function.
    """
    parts = [part for part in token.replace("/", "-").split("-") if part]
    if not parts:
        return False
    return all(
        any(ch.isdigit() for ch in part) or part in _SPELLED_NUMBER_WORDS
        for part in parts
    )


# Where an endpoint PHRASE stops growing (J-39). Two closed classes:
#
#   1. The module's existing stop-word sets, reused rather than re-listed —
#      `_STOP_WORDS` (the tier content-word filter) and `_HEAD_NOUN_STOPS` (the
#      absence head-noun filter). One of the two already covers "the", "a",
#      "of", "its".
#   2. QUANTIFIERS, DETERMINERS AND DEGREE WORDS, which neither set carried.
#      These express SCOPE, not IDENTITY: "causes almost all type 2 diabetes"
#      and "causes type 2 diabetes" name the same endpoint, and a source
#      discussing it is under no obligation to repeat the draft's quantifier.
#      Swallowing them into the phrase was pure Error-A — it refused the
#      corpus's own labeled-grounded relational rows (caught by the suite, in
#      the same run that proved the tightening worked).
#
# Function words are a CLOSED class, which is what makes this a lexicon rather
# than a guess at author behaviour — the same argument that licenses
# `_SPELLED_NUMBER_WORDS`. An attacker gains nothing by dropping a quantifier:
# the identifying nouns are still required.
#   3. PREPOSITIONS AND SUBORDINATORS WERE ADDED HERE AFTER ROUND 12 (R12-11)
#      AND IMMEDIATELY WITHDRAWN (D-71). R12-11 is real: the union of the two
#      inherited sets is INCOMPLETE — `_HEAD_NOUN_STOPS` carries in/on/at/to/
#      for/of/with/by/from and `_ABSENCE_SCOPE_PREPS`, in this same file,
#      carries across/within/among/under, but neither carries between/during/
#      without/through. So "causes data loss across regions" makes the endpoint
#      "data loss across regions" and demands the draft's own preposition from
#      the source. Error-A, and the lesson stands: a closed class is only
#      closed once ENUMERATED, and reusing two partial sets does not complete
#      the union.
#
#      BUT THE FIX MADE THINGS WORSE, and measuring it is the only reason that
#      is known. Making a preposition a boundary does not shorten the endpoint
#      to "data loss" — it moves side_B's ANCHOR, because the anchor is the
#      LAST content token of the whole segment. Measured:
#
#        "The pipeline causes data loss across regions"
#          preposition NOT a boundary -> ('pipeline', 'data loss across regions')
#          preposition IS  a boundary -> ('pipeline', 'regions')
#
#      The second is a ONE-TOKEN endpoint — precisely the coincidence surface
#      J-39 exists to remove. So the choice is a recoverable Error-A against an
#      unrecoverable Error-B surface, and the invariant decides it.
#
#      R12-11 and R12-03 are therefore ONE design decision, not two findings:
#      the preposition boundary is only safe once side_B anchors on the FIRST
#      content run after the trigger instead of the last. That moves the
#      Error-A/Error-B trade-off, so it is Escalation #1 — registered as J-58
#      with both halves named together.
_ENDPOINT_PHRASE_STOPS: frozenset[str] = (
    frozenset(_HEAD_NOUN_STOPS) | frozenset(_STOP_WORDS) | frozenset({        "all", "almost", "nearly", "most", "mostly", "every", "each", "many",
        "much", "several", "few", "fewer", "more", "less", "least", "about",
        "roughly", "approximately", "around", "both", "either", "neither",
        "any", "none", "such", "same", "other", "another", "various",
        "multiple", "numerous", "certain", "total", "overall", "entire",
        "whole",
    })
)


def extract_arguments(text: str) -> tuple[str, str] | None:
    """Extract (side_A, side_B) head-noun phrases flanking the relational trigger.

    Strategy:
    1. NFKC-normalize input.
    2. Strip citation markers.
    3. Find the first relational trigger (longest-match-first).
    4. side_A = the contiguous head-noun PHRASE ending at the last content
       token before the trigger, extended LEFTWARD through contiguous content
       tokens (modifiers precede the head in English).
       side_B = the same construction anchored on the LAST non-quantity content
       token of the post-trigger segment.
    5. Return None when either side resolves to the empty phrase (fail-closed).

    KNOWN DEFECT, round 12 (R12-03 / R12-10, registered as J-58, owner Sai):
    side_B's anchor is the last content token of the WHOLE segment, so a
    trailing attribution or adverbial clause replaces the asserted object
    ("... causes X, researchers confirmed" anchors on "confirmed"). It cuts
    both ways — Error-B when the trailing phrase is in the source and the
    object is not, Error-A when the reverse. Moving the anchor changes the
    Error-A/Error-B trade-off, which is Escalation #1.

    Returns a (side_A, side_B) pair of casefolded strings, or None.
    Pure function — no LLM, no network, no random, no wall-clock.
    """
    normalized = _nfkc(text)
    stripped = _CITATION_RE.sub("", normalized)

    lower = stripped.lower()

    # Find trigger (longest match first — _RELATIONAL_TRIGGERS is already ordered).
    trigger_start: int = -1
    trigger_end: int = -1
    for trigger in _RELATIONAL_TRIGGERS:
        idx = lower.find(trigger)
        if idx != -1:
            trigger_start = idx
            trigger_end = idx + len(trigger)
            break

    if trigger_start == -1:
        # No relational trigger found — cannot extract arguments.
        return None

    before_text = stripped[:trigger_start].strip()
    after_text = stripped[trigger_end:].strip()

    # --- Extract the head-noun PHRASE on each side of the trigger ----------
    #
    # J-39 (round 10, closed 2026-10-02): this kept ONE TOKEN per side. "The
    # ingestion pipeline causes silent data loss" became ("pipeline", "loss"),
    # and two unrelated documents that each happened to use one of those common
    # nouns satisfied the two-source rule — an FT deal-flow page ("a thinner
    # pipeline leads to a wider loss") and an NEJM trial page ("sensorineural
    # hearing loss") certified a causal claim nobody had made, at PASS 100.0.
    #
    # The modifiers are not decoration. "silent data loss" and "a pre-tax loss"
    # are different objects, and the only thing separating them was the words
    # the extractor discarded.
    #
    # The ANCHOR is unchanged — still the last content token before the trigger,
    # and still the last non-digit content token after it (English noun-phrase
    # heads sit rightmost). The change is that the phrase then EXTENDS LEFTWARD
    # from that anchor through contiguous content tokens, because modifiers
    # precede the head. Keeping the old anchor is what makes this a pure
    # tightening: the needle can only grow, so a relation can only become
    # harder to corroborate.
    #
    # Boundaries of the run: a stop word, a token that is pure punctuation
    # (which is how a comma or clause break shows up after `split()`), or the
    # start of the segment. A bare digit is SKIPPED WITHOUT BREAKING the run —
    # "type 2 diabetes" is one phrase, and dropping the digit lets a source
    # write "type II" — the exact behaviour the old side_B extractor had.
    _stop = _ENDPOINT_PHRASE_STOPS

    def _cells(segment: str) -> list[tuple[str, bool]]:
        """Return (casefolded token, is_content) for each whitespace token.

        is_content is False for a run BOUNDARY: a stop word, or a token that is
        empty once punctuation is stripped (which is how a comma or clause break
        survives `split()`).

        A QUANTITY EXPRESSION is returned as ("", True) — inside the run,
        contributing nothing to the phrase. That covers a digit-bearing token
        ("2", "97%", "12.5%") and a spelled number word ("ninety", "million").
        A quantity is verified by the numeric guards (R10C-04 for digits, J-43
        for spelled figures) against the CITED sources; it is not part of the
        endpoint's identity, and requiring it here would check the same figure
        twice under a weaker rule. It also lets a source write "type II" where
        the draft wrote "type 2" — the behaviour the old side_B extractor had.
        """
        out: list[tuple[str, bool]] = []
        for raw in segment.split():
            tok = raw.strip(".,;:!?\"'()[]{}").casefold()
            if not tok or tok in _stop:
                out.append((tok, False))
            elif _is_quantity_token(tok):
                out.append(("", True))
            else:
                out.append((tok, True))
            # A clause break ends the run even when its punctuation is attached
            # to the word before it — which is the normal case, so testing only
            # for a standalone punctuation token would have made the documented
            # "never read across a comma" property false. "After the migration,
            # data loss causes outages" must yield "data loss", not "migration
            # data loss": a modifier on the far side of a clause boundary is not
            # modifying this head. Recorded as a BOUNDARY cell after the token,
            # so the token itself still counts.
            if raw.rstrip("\"')]}").endswith((",", ";", ":", "—", "–")):
                out.append(("", False))
        return out

    def _phrase_ending_at(cells: list[tuple[str, bool]], anchor: int) -> str:
        """Join the contiguous content run that ends at *anchor*, left-extended."""
        i = anchor
        while i - 1 >= 0 and cells[i - 1][1]:
            i -= 1
        return " ".join(tok for tok, is_content in cells[i:anchor + 1] if tok)

    def _side_a_phrase(segment: str) -> str:
        cells = _cells(segment)
        for i in range(len(cells) - 1, -1, -1):
            if cells[i][1] and cells[i][0]:
                return _phrase_ending_at(cells, i)
        return ""

    def _side_b_phrase(segment: str) -> str:
        """Anchor on the LAST non-digit content token, then extend leftward.

        The fallback for an all-numeric side is gone with the digit-skip: a
        segment whose only content is digits now yields "" and the caller
        returns None, which is UNVERIFIED_RELATION. That is fail-closed, and it
        replaces a fallback that handed `window_supports` a bare digit to match.
        """
        cells = _cells(segment)
        last = -1
        for i, (tok, is_content) in enumerate(cells):
            if is_content and tok:
                last = i
        if last == -1:
            return ""
        return _phrase_ending_at(cells, last)

    side_a = _side_a_phrase(before_text)
    side_b = _side_b_phrase(after_text)

    if not side_a or not side_b:
        return None

    return (side_a, side_b)


def _endpoint_in_window(window_text: str, endpoint: str) -> bool:
    """True iff EVERY content token of *endpoint* occurs in *window_text*, each
    on word boundaries.

    THE ONE DEFINITION OF "CONTAINS AN ENDPOINT". Until 2026-10-02 there were
    two, inside the same verdict branch: `window_supports` used a bare substring
    (so "loss" was supported by "lossless", and a multi-token phrase had to
    appear CONTIGUOUSLY), while `_relation_asserted` used `_contains_word`.
    Two definitions of containment in one branch is a seam, and J-44 was filed
    against exactly that seam. Both callers now route through here.

    Word order is free and intervening words are allowed ("loss of data"
    supports "data loss"), because a faithful source is not obliged to use the
    draft's word order — demanding contiguity is Error-A with no Error-B closed.
    What is NOT free is dropping a token: every modifier must be present
    somewhere in the window.

    An empty endpoint is False — never vacuously supported.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    tokens = [tok for tok in _nfkc(endpoint).casefold().split() if tok]
    if not tokens:
        return False
    window = _nfkc(window_text).casefold()

    # J-44 WAS LANDED HERE ON 2026-10-02 AND WITHDRAWN THE SAME DAY (D-69).
    #
    # The clause was `_contains_word(window, tok) or _stem(tok) in window_stems`
    # — a symmetric plural stem, endpoints only, triggers excluded. Round 12
    # refuted it in one line: `_stem` strips a trailing "s" with no
    # part-of-speech test, so it maps the NOUN "news" to the ADJECTIVE "new".
    #
    #   "The recall causes negative news [S1][S2]"
    #     against two sources containing no "news" at all
    #     -> UNVERIFIED_RELATION before J-44, GROUNDED / PASS 100.0 after it,
    #        with evidence_basis reporting "checked verbatim".
    #
    # The argument that J-39's longer phrase bounded the stem was WRONG, and
    # this is exactly how: when the collision lands on the HEAD noun and the
    # modifier is a word the unrelated source happens to contain, the extra
    # modifiers buy nothing. Same class: species/specie, ethics/ethic,
    # damages/damage, lens/len.
    #
    # WHY IT IS NOT REPAIRED INSTEAD. Telling "news"/"new" from "cost"/"costs"
    # requires knowing that "news" is not a plural — which is a DICTIONARY
    # fact, not a suffix fact. Every repair that stays inside this file is a
    # blacklist of s-final singular nouns, and an incomplete blacklist on a
    # loosening is an Error-B generator: the one word missing from it is the
    # attack. English s-final singulars are not a lexicon I can close the way
    # the cardinal number words are closed.
    #
    # So the moat invariant decides it, literally: no change may reduce Error-A
    # by raising Error-B. The Error-A is real and stays open as J-44, now
    # Escalation #1 with its two candidate designs named. Reopening it needs a
    # real morphological analyser, which is a dependency the verdict path may
    # not import — i.e. it is a product decision, not a fix.
    return all(_contains_word(window, tok) for tok in tokens)


def window_supports(source: RetrievedSource, argument_text: str) -> bool:
    """Return True iff *argument_text* appears (as content words) in any T2 window
    of *source*.

    Uses the T1 verbatim path for short arguments (exact token inclusion) or the
    T2 window scoring machinery for longer phrases. For a single-token argument,
    NFKC-casefold substring match against each ±2-sentence window suffices.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    if not _nfkc(argument_text).casefold().strip():
        return False

    sentences = _split_sentences(source.text)
    if not sentences:
        # Single-block source — check the whole text.
        return _endpoint_in_window(source.text, argument_text)

    n = len(sentences)
    for c in range(n):
        lo = max(0, c - 2)
        hi = min(n, c + 3)
        if _endpoint_in_window(" ".join(sentences[lo:hi]), argument_text):
            return True

    return False


# ---------------------------------------------------------------------------
# Relational grounding
# ---------------------------------------------------------------------------

def _contains_word(haystack: str, needle: str) -> bool:
    """True iff *needle* occurs in *haystack* on word boundaries. Pure.

    R10C-02 (round 10): endpoint and trigger matching used a BARE SUBSTRING
    test, so "AI drives mass layoffs [S1][S2]" certified GROUNDED against two
    sources whose only "ai" was inside the word "said". Two-source corroboration
    of a relation nobody asserted.

    Boundaries are expressed as lookarounds on word characters rather than \b,
    because \b is defined relative to the adjacent character's class and
    therefore misbehaves when the needle begins or ends with punctuation — which
    a head-noun phrase extracted from real prose regularly does.

    Strictly fail-closed: it can only REMOVE spurious matches, so a relation can
    only become harder to corroborate, never easier.
    """
    if not needle:
        return False
    return _re.search(
        r"(?<!\w)" + _re.escape(needle) + r"(?!\w)", haystack
    ) is not None


def _relation_asserted(
    sources: list[RetrievedSource], side_a: str, side_b: str
) -> bool:
    """Return True iff some ±2-sentence window of some source asserts a relation
    between *side_a* and *side_b*.

    A window asserts the relation when it carries BOTH endpoints AND at least
    one relational trigger from the lexicon (``_RELATIONAL_TRIGGERS``). The
    trigger family is deliberately not required to match the claim's own
    trigger verbatim: "causes" / "leads to" / "results in" express the same
    relation, and demanding a surface match would raise Error-A on faithful
    paraphrase without closing any Error-B path (a window with NO trigger
    asserts no relation at all, whichever word the claim chose).

    OI-MOAT-05. Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    a = _nfkc(side_a).casefold().strip()
    b = _nfkc(side_b).casefold().strip()
    if not a or not b:
        return False

    for source in sources:
        sentences = _split_sentences(source.text)
        if not sentences:
            sentences = [source.text]
        n = len(sentences)
        for c in range(n):
            lo = max(0, c - 2)
            hi = min(n, c + 3)
            window = _nfkc(" ".join(sentences[lo:hi])).casefold()
            if not _endpoint_in_window(window, a) or not _endpoint_in_window(
                    window, b):
                continue
            if any(_contains_word(window, trigger)
                   for trigger in _RELATIONAL_TRIGGERS):
                return True
    return False


# ADR-007 diagnostic values. A closed set, like the verdict taxonomy — a new
# one needs the ADR amended, for the same reason.
RELATION_CORROBORATED = "corroborated_by_two_sources"
RELATION_NOT_CORROBORATED = "not_corroborated"
RELATION_FIGURE_ABSENT = "figure_not_in_cited_sources"


def relational_diagnostic(claim: Claim, store: dict[str, RetrievedSource]) -> str:
    """Report what the DEMOTED relational rule would have concluded. Decides nothing.

    This is the whole of the pre-ADR-007 relational branch, moved intact out of
    the verdict path: the two-source corroboration rule (`ground_relational`),
    the numeric check (R10C-04) and the spelled-figure check (J-43). It is kept
    rather than deleted on this repo's standing rule that a demoted computation
    stays a VISIBLE no-op — `tier_sensitive` is kept for the same reason — so
    that a future change cannot silently re-enable a path nobody re-validated.

    Keeping it whole also keeps every tripwire written against it STRICT. Round
    10's and round 12's findings are assertions about what this function
    returns, not about a gate verdict, so they stay red-able at full strength
    instead of being softened to "the claim does not PASS" — which would have
    been true for the wrong reason and would have stopped measuring anything.

    Returns one of RELATION_CORROBORATED / RELATION_NOT_CORROBORATED /
    RELATION_FIGURE_ABSENT. Pure function — no mutation, no LLM/network/
    random/wall-clock.
    """
    if ground_relational(claim, store) != Verdict.GROUNDED:
        return RELATION_NOT_CORROBORATED

    cited_verbatim = [
        source
        for source in (resolve(c, store) for c in claim.citations)
        if source is not None
        and source.full_text_source == "verbatim"
        and source.text
    ]
    if claim.numeric_tokens and not numeric_ok(claim, cited_verbatim):
        return RELATION_FIGURE_ABSENT
    if not spelled_quantity_ok(claim, cited_verbatim):
        return RELATION_FIGURE_ABSENT
    return RELATION_CORROBORATED


def ground_relational(claim: Claim, store: dict[str, RetrievedSource]) -> Verdict:
    """Return GROUNDED or UNVERIFIED_RELATION for a RELATIONAL claim.

    Spec §4.8 — two-distinct-source rule:
    1. Resolve claim.citations → distinct sources; keep only full_text_source=="verbatim".
       If fewer than 2 distinct verbatim sources → UNVERIFIED_RELATION.
    2. extract_arguments(claim.text) → (side_A, side_B).
       If extraction fails → UNVERIFIED_RELATION (fail-closed).
    3. side_A supported in at least one verbatim source AND
       side_B supported in at least one DIFFERENT verbatim source → GROUNDED.
    4. Otherwise → UNVERIFIED_RELATION.

    NFKC normalization is applied inside extract_arguments and window_supports.
    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    # Step 1: resolve and filter to distinct verbatim sources.
    verbatim_sources: dict[str, RetrievedSource] = {}
    for citation in claim.citations:
        source = resolve(citation, store)
        if source is None:
            continue
        if source.full_text_source != "verbatim":
            continue
        # Deduplicate by source_id (NFKC-normalized in load_store; use as-is).
        if source.source_id not in verbatim_sources:
            verbatim_sources[source.source_id] = source

    if len(verbatim_sources) < 2:
        return Verdict.UNVERIFIED_RELATION

    # Step 2: extract arguments.
    args = extract_arguments(claim.text)
    if args is None:
        return Verdict.UNVERIFIED_RELATION

    side_a, side_b = args

    # Step 3: side_A in some source S_a; side_B in a DIFFERENT source S_b.
    sources_list = list(verbatim_sources.values())

    # Collect all source IDs where side_A is supported.
    a_supported_in: set[str] = {
        s.source_id for s in sources_list if window_supports(s, side_a)
    }
    # Collect all source IDs where side_B is supported.
    b_supported_in: set[str] = {
        s.source_id for s in sources_list if window_supports(s, side_b)
    }

    # There must exist at least one (s_a, s_b) pair where s_a != s_b.
    endpoints_split_across_sources = any(
        s_a_id != s_b_id for s_a_id in a_supported_in for s_b_id in b_supported_in
    )
    if not endpoints_split_across_sources:
        return Verdict.UNVERIFIED_RELATION

    # OI-MOAT-05 predicate check (2026-08-30): endpoint PRESENCE in two
    # disjoint sources is not support for the RELATION. "Marketing spend rose"
    # in S1 and "signups rose" in S2 are two independent facts; the causal link
    # between them is the draft's own invention, and the old rule certified it.
    # Some cited verbatim source must actually ASSERT a relation between the two
    # endpoints: a window carrying a relational trigger AND both endpoints.
    # This is the corpus's own discriminator — q12/q36 (labeled grounded) each
    # have such a window ("insulin resistance ... causes type 2 diabetes");
    # q25/q26/q48 (labeled violation) have none.
    # Fail-closed: this can only move a relation AWAY from GROUNDED.
    if not _relation_asserted(sources_list, side_a, side_b):
        return Verdict.UNVERIFIED_RELATION

    return Verdict.GROUNDED


# ---------------------------------------------------------------------------
# Per-claim verdict dispatcher (spec §4.4)
# ---------------------------------------------------------------------------


def _carries_retrieved_content(source: RetrievedSource) -> bool:
    """True iff *source* demonstrably RETURNED CONTENT, so it may count as a search.

    R20-04 + R20-06. Two conditions, both required:
      * the capture hook recorded `retrieval_status == "ok"` — so a record
        with NO status (any store written before 2026-10-10) does not qualify:
        whether it returned content is unknown, and unknown points away from
        PASS;
      * its text holds at least one word, checked here as well as at capture,
        because a hand-written or legacy store can carry "ok" over a blank.

    Pure function.
    """
    # J-42 (2026-10-22): a SUMMARY is a real search for the DENOMINATOR but not
    # for the COUNT. The first ground() call keeps every record (denominator
    # intact); this predicate feeds only the second, so a summary leaves the
    # count and stays in the blanket-word gate — the repair J-42's own tripwire
    # prescribed, made possible by the two-call conjunction (R20-04).
    return (source.retrieval_status == "ok"
            and source.full_text_source == "verbatim"
            and bool(_re.search(r"\w", source.text)))


def _session_queries(
    store: dict[str, RetrievedSource], self_source_ids: frozenset[str]
) -> list[str]:
    """DISTINCT query_provenance of the sources that are NOT the draft.

    Order-insensitive content (the caller — check_absence — counts distinct
    matches). A list is returned to satisfy check_absence's signature.

    J-84 + J-85: reading your own draft is not a search, so a self-`Read` may
    form neither the COUNT, the DENOMINATOR, nor the `len(distinct) >= 3`
    activation of the blanket-corpus-word gate inside `check_absence`.

    **`self_source_ids` has NO DEFAULT, deliberately.** A default would let a
    caller that forgets it silently restore the fail-open behaviour this closes,
    and an omitted argument read as "no self-sources" is the round-4
    anti-pattern this file is full of corrections for: a field too thin to
    constrain read as a constraint satisfied. An explicit `frozenset()` at a
    call site is a statement; a default is an assumption.

    **The NAME is load-bearing and was kept.** `test_display_matches_verdict.py`
    recognises a query source by the substring `session_queries`, and a sibling
    guard asserts that exactly ONE such function exists — which is what makes
    the verdict/display agreement structural instead of conventional. Adding a
    second, better-named helper tripped that guard mid-change; extending this
    one in place keeps both guards untouched and the invariant intact.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    return _distinct_queries(
        source for source_id, source in store.items()
        if source_id not in self_source_ids
    )


def _distinct_queries(sources: "Iterable[RetrievedSource]") -> list[str]:
    """Distinct query_provenance values across *sources*, order-preserving. Pure."""
    seen: set[str] = set()
    out: list[str] = []
    for source in sources:
        q = source.query_provenance
        if q not in seen:
            seen.add(q)
            out.append(q)
    return out


def _absence_chain(
    claim: Claim,
    store: dict[str, RetrievedSource],
    self_source_ids: frozenset[str],
) -> Verdict:
    """The full absence rule chain — the verdict an absence WOULD get if absence
    could be certified. Pure.

    J-97 / ADR-009: since the demotion, `ground()` maps ABSENCE_SUPPORTED from
    here to UNVERIFIED_ABSENCE; `absence_diagnostic` reports this function's
    answer, so a draft is still told whether its searches would have qualified
    and the moat's positive controls keep a meaning (ADR-007 did the same).
    Extracted unchanged from `ground()`.
    """
    # R10C-03: a store of ONLY haiku_summary records certified an absence at
    # PASS 100.0, breaking the named invariant that a summary can never
    # ground a claim.
    #
    # THE DIRECTION HERE IS A TRAP. The naive repair — filter source_texts
    # to verbatim — is FAIL-OPEN: source_texts is scanned for a REFUTATION,
    # so removing summaries removes chances to find one and makes absence
    # EASIER to certify. So summaries stay in that scan, and what is
    # restricted is the BASIS for certification: at least one verbatim
    # source must exist, and only verbatim records may contribute the
    # distinct searches. A summary may refuse, never approve.
    # R17-01 (round 17, 2026-10-03) — J-83 DID NOT REACH THIS BRANCH.
    #
    # A store containing nothing but `Read` records OF THE DRAFT returned
    # ABSENCE_SUPPORTED at PASS 100.0, while `_self_source_ids` had
    # correctly identified 2 of 2 records as the draft. The filter lived in
    # the verbatim path and this branch returns above it — **the identical
    # placement error as R16-01, on the same branch, fixed this morning.**
    # An agent that reads its own draft and nothing else has done no
    # searching, and an absence claim certified on that is the emptiest
    # possible PASS.
    #
    # WHY ONLY THE *BASIS* NARROWS, AND NOT THE SCAN. D-54: shrinking the
    # store for check_absence moves its two arguments in OPPOSITE
    # directions — fewer `source_texts` means fewer refutations found
    # (CERTIFY, fail-OPEN), and fewer distinct queries can disable the
    # blanket-corpus-word refusal (CERTIFY, fail-OPEN). So a filtered store
    # is not a weaker store, it is a DIFFERENTLY weak one. What narrows is
    # the BASIS requirement, exactly as it already does for summaries
    # (R10C-03): at least one verbatim source that is NOT the draft must
    # exist before any absence can be certified. Strictly fail-closed.
    # R21-03 (2026-10-10): the BASIS must be a fetch that RETURNED CONTENT.
    # It counted a failed or blank fetch, so two WebFetch summaries (J-42,
    # still open) plus one 503 certified an absence after zero successful
    # full-text reads. Narrowing an existence test can only refuse more.
    if not any(s.full_text_source == "verbatim" and s.text
               and s.source_id not in self_source_ids
               and _carries_retrieved_content(s)
               for s in store.values()):
        return Verdict.UNVERIFIED_ABSENCE
    # R11B-01 (round 11) — WITHDRAWN: passing only VERBATIM queries here was
    # my own Error-B, introduced hours earlier and claimed fail-closed.
    #
    # `queries` is BOTH a numerator and a DENOMINATOR. It supplies the
    # matches that certify an absence, AND the population size for the
    # blanket-corpus-word refusal at the `len(distinct) >= 3` gate below.
    # Shrinking it therefore switches that REFUSAL OFF: the same claim over
    # the same sources reads UNVERIFIED_ABSENCE with four queries and
    # ABSENCE_SUPPORTED with two.
    #
    # I identified the direction trap in this function (source_texts, above)
    # and then walked into a second instance of it. The full list is
    # restored; the verbatim-BASIS requirement above stays, which is what
    # closes the original R10C-03 headline (a store of only summaries cannot
    # certify). That a summary can still supply a counting query is OPEN
    # again, registered as J-42 — a smaller hole than the one I created.
    # J-62 + J-71 (2026-10-03, Sai's GO). THE FIGURE CHECKS REACH ABSENCE.
    #
    # Round 14 R14-03a: the digit 4200, present in NO source text, certified
    # `ABSENCE_SUPPORTED` at PASS 100.0 / exit 0 — because this branch
    # returns ABOVE the two figure checks, so `numeric_ok` was unreachable
    # from here. J-62 is the same hole for a figure spelled in words. One
    # defect, two spellings; they were briefly registered as two jobs with
    # different owners, which would have made the register incoherent.
    #
    # D-77 made those checks kind-agnostic for the claims that REACH them,
    # and ADR-007's amendment records that it was written up as covering
    # ABSENCE when it did not — ABSENCE and RELATIONAL both return earlier.
    # This closes the ABSENCE half for FIGURES THE EXTRACTOR SEES —
    # NOT the whole class. Round 16 enumerated the remainder: a bare
    # `one`, ordinals, `a third`, `half`, `double` and vague
    # quantifiers all still reach ABSENCE_SUPPORTED, because
    # `_SPELLED_NUMBER_WORDS` excludes them by a recorded CEILING.
    #
    # WHY `store.values()` AND NOT THE CITED SOURCES. An absence claim is
    # checked against what was SEARCHED, not what was cited, and it often
    # cites nothing at all (`check_absence` never inspects claim.citations).
    # Restricting to citations would make the check vacuous on exactly the
    # claims that need it. Verbatim-only, because a summary may refuse but
    # never certify (R10C-03).
    #
    # DIRECTION: strictly fail-closed. It can only return UNVERIFIED_NUMBER
    # where ABSENCE_SUPPORTED would have been returned, never the reverse.
    # MEASURED, not assumed: Error-A 10/25 = 0.400 and Error-B 0/27 = 0.000
    # are UNCHANGED, and the corpus does exercise this path — 2 of its 7
    # ABSENCE rows carry a figure (q13, q22), so the zero delta is a
    # measurement rather than non-measurement. CEILING: both of those
    # figures are product model numbers (`X200` extracts as `200`, and
    # `X200 manual` as `200 m` — J-72), so the shape the corpus tests with
    # is not a quantity. A real-quantity absence row would measure this
    # better and needs a gold label, which is Sai's.
    # PLACEMENT CORRECTED 2026-10-03 (R16-01). The figure checks ran HERE,
    # ABOVE check_absence, and round 16 measured the cost: of the 1,910
    # verdicts the change altered across 57 stores, **1,904 were
    # UNVERIFIED_ABSENCE -> UNVERIFIED_NUMBER relabels** — including the
    # RT3-04 content-contradiction verdict, the absence branch's STRONGEST
    # refusal. The check was pre-empting better reasons and reporting a
    # weaker one, so D-46 masking became the default rather than a one-off:
    # it masked J-33, J-31, J-42 and the r9 control within hours.
    #
    # So the checks now run only on a claim check_absence would CERTIFY.
    # That is the only population the hole ever existed in — R14-03a was a
    # fabricated figure inside a SUPPORTED absence — and it leaves every
    # existing refusal with its own reason intact.
    #
    # Still strictly fail-closed: the only transition it can cause is
    # ABSENCE_SUPPORTED -> UNVERIFIED_NUMBER. Round 16 confirmed the
    # direction structurally as well as empirically — UNVERIFIED_NUMBER is
    # not in _NUMERATOR_VERDICTS — across 3,705 differential comparisons
    # with zero moves toward PASS.
    # J-84 + J-85 (2026-10-03, Sai's GO) — A SELF-`Read` IS NOT A SEARCH, SO
    # IT MAY FORM NEITHER THE COUNT NOR THE DENOMINATOR.
    #
    # `check_absence` derives ONE `distinct` list and uses it for three
    # jobs: the COUNT (`match_count >= min_absence_searches`), the
    # DENOMINATOR (`2 * head-noun queries > len(distinct)`), and the
    # ACTIVATION of that gate (`len(distinct) >= 3`). Feeding it the whole
    # store let the draft's own records play all three.
    #
    # MEASURED, NOT ASSUMED (the trace that set this fix):
    #   2 self-Reads + 1 irrelevant real source  -> UNVERIFIED_ABSENCE
    #       ...but ONLY because the blanket gate fired: len=3, head_in=2,
    #       2*2 > 3. It refused for the WRONG REASON.
    #   + 3 more irrelevant queries               -> ABSENCE_SUPPORTED
    #       len=6, head_in=2, 4 > 6 is false, so the refusal SWITCHED OFF.
    #   self queries removed, both shapes         -> UNVERIFIED_ABSENCE
    #       at match_count=0, with the blanket gate NOT firing at all.
    # So the two register rows J-84 and J-85 are ONE hole: the self queries
    # count, and the only thing that was stopping them is a gate that
    # padding disables. The fix does not depend on that gate.
    #
    # WHY NO SIGNATURE CHANGE, against what the register said. The register
    # claimed both need COUNT and DENOMINATOR separated. Re-derived from the
    # code: that is true of J-42 and not of these. A `haiku_summary` IS a
    # real search, so it must leave the numerator and STAY in the
    # denominator — two populations, genuinely. A self-`Read` is not a
    # search in any role, so it leaves one population and the D-54
    # direction trap cannot arise: nothing is kept in one job and dropped
    # from another.
    #
    # WHY `source_texts` STILL READS THE WHOLE STORE, which looks
    # inconsistent and is not. That argument feeds the CONTRADICTION check,
    # which can only REFUSE. A draft that contradicts its own absence
    # should still refuse it, so including self-sources there is
    # fail-closed. Excluding them would be the fail-open direction — the
    # mirror-image mistake to the one above, and worth naming because the
    # placement class has already produced four instances in two days.
    absence_verdict = check_absence(
        claim,
        _session_queries(store, self_source_ids),
        source_texts=[s.text for s in store.values() if s.text],
    )
    if absence_verdict is not Verdict.ABSENCE_SUPPORTED:
        return absence_verdict
    # R20-04 + R20-06 (2026-10-10): A FAILED OR BLANK FETCH IS NOT A SEARCH.
    #
    # The absence rule counted STORED RECORDS, not SUCCESSFUL READS: two
    # fetches that both failed (HTTP 503, `isError: true`) — or returned
    # only whitespace — certified "there is no ECB press release on X" at
    # PASS 100.0, while the report said two sources had been read.
    #
    # WHY A SECOND CALL AND NOT A FILTERED LIST. Removing the failed
    # searches from the list above would also shrink the DENOMINATOR of
    # the blanket-corpus-word gate inside check_absence, and that gate can
    # then switch OFF and certify a claim it refused a moment ago — the
    # D-54 trap ("a filtered store is not a weaker store, it is
    # DIFFERENTLY weak"). So the call above keeps the full population and
    # its denominator, and this one asks the same question of the
    # content-bearing population only. Certifying needs BOTH: a
    # conjunction with the existing verdict can only turn a yes into a no,
    # which is what makes this fail-closed by construction rather than by
    # argument. The contradiction texts stay the WHOLE store in both calls,
    # because more text to contradict a claim can only refuse more.
    content_store = {
        source_id: source for source_id, source in store.items()
        if _carries_retrieved_content(source)
    }
    if check_absence(
        claim,
        _session_queries(content_store, self_source_ids),
        source_texts=[s.text for s in store.values() if s.text],
    ) is not Verdict.ABSENCE_SUPPORTED:
        return Verdict.UNVERIFIED_ABSENCE
    # R18-01 — THE FOURTH INSTANCE OF THE PLACEMENT CLASS, AND IT IS FOUR
    # LINES BELOW THE THIRD. R17-01 narrowed the BASIS check above to
    # exclude self-sources; this list, which feeds the two FIGURE checks,
    # was left reading `store.values()`. Adding ONE `Read` record of the
    # draft flipped `UNVERIFIED_NUMBER` -> `ABSENCE_SUPPORTED` at PASS
    # 100.0 for a figure present in no retrieved source, because the draft
    # contains the figure and so "verifies" it.
    #
    # The cross-kind guard did not catch it: its ABSENCE fixture carries no
    # figure, so it never reached this return. That is the CEILING that
    # file's own docstring records — it enumerates KINDS, not the 15 return
    # statements — biting within the hour. The fixture now carries a figure.
    # R21-03's SIBLING, found by the orchestrator: the figure check also
    # read failed fetches, so an error page echoing ".../report-4200" could
    # supply the figure 4200. Fewer sources can only refuse more here.
    _absence_verbatim = [
        source for source in store.values()
        if source.full_text_source == "verbatim" and source.text
        and source.source_id not in self_source_ids
        and _carries_retrieved_content(source)
    ]
    if claim.numeric_tokens and not numeric_ok(claim, _absence_verbatim):
        return Verdict.UNVERIFIED_NUMBER
    if not spelled_quantity_ok(claim, _absence_verbatim):
        return Verdict.UNVERIFIED_NUMBER
    # Survived every rule: ABSENCE_SUPPORTED. `ground()` reports it as
    # UNVERIFIED_ABSENCE (J-97 / ADR-009); `absence_diagnostic` exposes it.
    return absence_verdict


# ONE CERTIFYING PREDICATE, CALLED BY THE VERDICT AND BY THE DISPLAY
# (UNGROUNDABLE-SHORT-SOURCE, 2026-11-15). `ground` removed self-sources
# (J-83 / R26-04) from the certifying set while `evidence_basis` rebuilt its own
# list without that step, so a refused row read "Checked verbatim against 1
# cited source: S2" -- the source the verdict had just excluded (D-35). Both now
# call these two functions; an AST guard in
# tests/test_ungroundable_verbatim_short_source.py keeps it that way.
def _certifying_verbatim(
    sources: list[RetrievedSource], self_source_ids: frozenset[str]
) -> list[RetrievedSource]:
    """Cited sources that may certify: verbatim, not the draft itself, and not
    a failed fetch (R23-01). Order preserved. Pure."""
    return [
        s for s in sources
        if s.full_text_source == "verbatim" and s.source_id not in self_source_ids
        and s.retrieval_status != "failed"
    ]


def _excluded_as_draft(
    sources: list[RetrievedSource], self_source_ids: frozenset[str]
) -> list[RetrievedSource]:
    """Cited verbatim sources removed ONLY because they are (a near-copy of)
    the draft. Their text may refuse a claim, never certify it. Pure."""
    return [
        s for s in sources
        if s.full_text_source == "verbatim" and s.source_id in self_source_ids
        and s.retrieval_status != "failed"
    ]


def ground(
    claim: Claim,
    store: dict[str, RetrievedSource],
    lex_tau: float = _LEX_TAU_DEFAULT,
    self_source_ids: frozenset[str] = frozenset(),
    inferred_self_ids: frozenset[str] = frozenset(),
) -> Verdict:
    """Return the grounding Verdict for a single ALREADY-CLASSIFIED claim.

    Implements spec §4.4 decision logic in exact order. The input `claim` is
    assumed to carry a resolved `kind`, `citations`, and `numeric_tokens`
    (i.e. it has passed through classify()).

    Branch order (first match wins):
      1. NON_CLAIM                     → GROUNDED (excluded from denominator
                                         upstream in Task 9).
      2. any citation unresolved       → UNVERIFIED_CITATION. Runs BEFORE the
                                         kind dispatch (J-25): provenance is a
                                         fact about the store, independent of
                                         claim kind, and RELATIONAL/ABSENCE
                                         never reached it when it sat lower.
      3. RELATIONAL                    → delegate to ground_relational.
      4. ABSENCE                       → delegate to check_absence with the
                                         session's distinct queries.
      5. no citations                  → UNCITED.
      6. any resolved source has falsy text → UNGROUNDABLE (snippet-only / no
                                         full text).
      7. no verbatim source among cited → UNGROUNDABLE (all haiku_summary).
      8. NUMERIC and numeric_ok(verbatim) is False → UNVERIFIED_NUMBER.
      9. T1 or T2 supports on verbatim → GROUNDED.
     10. otherwise                     → UNGROUNDED.

    ATTRIBUTION and FACTUAL fall through to the citation/verbatim/tier path
    (the default). Tiers (t1_verbatim, t2_lexical) and numeric_ok run ONLY on
    the verbatim-filtered sources.

    Pure function — no mutation, no LLM/network/random/wall-clock.
    """
    if claim.kind == ClaimKind.NON_CLAIM:
        return Verdict.GROUNDED

    # PROVENANCE PRECEDES KIND (J-25, closes R9P1-01 and R9P1-02, 2026-10-01).
    #
    # This check USED to sit below the kind dispatch, which meant RELATIONAL
    # and ABSENCE claims never reached it: ground_relational skips a citation
    # it cannot resolve, and check_absence never inspects claim.citations at
    # all. So "Insulin resistance causes type 2 diabetes [S2][S3][S99]" and
    # "[S99] We found no evidence of a recall" both certified PASS 100.0 with
    # a source that was never retrieved — while evidence_basis on the SAME row
    # reported that S99 had never been retrieved. The gate contradicted its own
    # explanation of itself.
    #
    # Whether a cited marker names something the session actually retrieved is
    # a fact about the STORE, prior to and independent of what kind of claim
    # cites it. Nothing downstream can re-derive it: once the kind dispatch has
    # run, the unresolvable marker has already been discarded. Fail-closed —
    # it can only move a claim away from PASS, never toward it.
    #
    # An UNCITED claim is unaffected: an empty citation list makes any() False,
    # so absence claims that cite nothing still reach check_absence as before.
    if any(resolve(c, store) is None for c in claim.citations):
        return Verdict.UNVERIFIED_CITATION

    # ======================================================================
    # RELATIONAL GROUNDING IS DEMOTED (ADR-007, Sai's ruling 2026-10-02).
    # A RELATIONAL claim IS NEVER CERTIFIED. The two-source corroboration
    # result is reported as a DIAGNOSTIC only (`relation_diagnostic`).
    #
    # WHY THE RULE WENT. Round 12 demonstrated SEVEN Error-B shapes on it, two
    # CRITICAL, all pre-existing: a negated endpoint grounded by the positive, a
    # trailing clause replacing the asserted object, a trigger merely
    # CO-LOCATED in the window, direction-blindness, a window that DENIES the
    # relation satisfying it, both endpoints resolving to one phrase, and the
    # absence variant. Seven shapes on one rule is a CLASS: it was
    # reconstructing "this source asserts a relation between A and B" from
    # token co-occurrence, against an adversary who writes the document — the
    # trap the comment stripper lost five rounds to (J-41), and the reason
    # ADR-006 demoted T2.
    #
    # WHY A FLAT REFUSAL AND NOT FALL-THROUGH — D-74 WITHDRAWN (D-76).
    # ADR-007 first let a relational claim fall through to the ordinary
    # verbatim path, on the measured argument that it cost 0.360 Error-A
    # against a flat refusal's 0.400. Round 13 refuted it: T1 and corroboration
    # are NOT NESTED. T1 certifies on an 8-token contiguous span anchored at the
    # claim's SUBJECT plus set-membership coverage, so a causal claim with a
    # long subject phrase had its entire PREDICATE checked only by "do these
    # words appear anywhere in this source". Direction reversal with no planted
    # vocabulary, a source that explicitly DENIES the relation, and negation
    # reversal ("causes no X" grounded by "causes X", because `no` is a stop
    # word) all certified PASS 100.0. J-57, J-60 and J-61 were not closed by
    # the demotion — they were MOVED ONTO T1.
    #
    # So the four points of Error-A that fall-through saved bought six Error-B
    # shapes. The invariant is not a preference: Error-B is unrecoverable and no
    # change may reduce Error-A by raising it. Sai priced the flat refusal at
    # 0.400 and ruled on it; the refinement was mine and it was wrong.
    #
    # The machinery is KEPT, not deleted — `relational_diagnostic`,
    # `ground_relational`, `extract_arguments`, `_endpoint_in_window` and
    # `spelled_quantity_ok` all still run and still report, so every round-10
    # and round-12 tripwire stays strict and a future change cannot silently
    # re-enable a path nobody re-validated (the `tier_sensitive` precedent).
    # `UNVERIFIED_RELATION` is therefore the verdict again — reachable, and
    # meaning exactly one thing: this gate does not certify relations.
    # ======================================================================
    if claim.kind == ClaimKind.RELATIONAL:
        return Verdict.UNVERIFIED_RELATION

    if claim.kind == ClaimKind.ABSENCE:
        # J-97 / ADR-009 (2026-10-22, BUILT FOR SAI'S RULING, NOT LANDED BY ME):
        # an absence that survives every rule is REPORTED, never certified —
        # J-36: the 'searches' are strings the drafting agent chose, so no rule
        # here can establish that something does not exist.
        chain = _absence_chain(claim, store, self_source_ids)
        if chain is Verdict.ABSENCE_SUPPORTED:
            return Verdict.UNVERIFIED_ABSENCE
        return chain

    if not claim.citations:
        return Verdict.UNCITED

    # Every marker resolved above. Narrow the type by construction rather
    # than by a filter: a filter would silently shrink the cited set, which is
    # the exact failure mode J-25 just closed. If the invariant is ever broken
    # the gate must fail loudly, not quietly certify against fewer sources.
    sources: list[RetrievedSource] = []
    for _citation in claim.citations:
        _source = resolve(_citation, store)
        if _source is None:
            raise AssertionError(
                f"citation {_citation!r} unresolved past the provenance check "
                "in ground(); the check above must precede this loop"
            )
        sources.append(_source)

    if any(not s.text for s in sources):
        return Verdict.UNGROUNDABLE

    # J-83: a source that IS the draft cannot certify the draft. Narrowed in the
    # same breath as the summary rule because it is the same shape — present in
    # the store, incapable of grounding. A claim citing the draft AND a real
    # source still grounds on the real one.
    # R23-01 (round 23, 2026-10-22): a FAILED fetch cannot ground anything. Its
    # text is an error message that repeats the requested URL, and a URL slug
    # is chosen by the agent: fetching ".../zentara-bank-was-sanctioned-by-the-
    # ecb-for-serious-aml-failures.html" and letting it fail certified that
    # sentence at PASS 100.0. Only an explicit "failed" is excluded: a record
    # with NO status (any store before 2026-10-10) grounds exactly as before.
    verbatim = _certifying_verbatim(sources, self_source_ids)
    if not verbatim:
        # UNGROUNDABLE-SHORT-SOURCE (alpha walkthrough, 2026-11-15): when the
        # only verbatim sources were removed as the draft by INFERENCE (R26-04
        # near-copy, which also matches a short genuine source quoted almost
        # whole), a figure that appears in none of their text is unverified,
        # and returning UNGROUNDABLE first hid it (90000 vs the source's
        # 25000). A source IDENTIFIED as the draft (path, inode, digest) keeps
        # UNGROUNDABLE: its stored text is the draft's, so a figure check
        # against it says nothing. The excluded text may only REFUSE here: a
        # figure it does contain falls through to UNGROUNDABLE, never toward
        # GROUNDED. Default `inferred_self_ids` is empty, so a caller that does
        # not pass it gets the old verdict — also a refusal. Fail-closed.
        as_draft = [s for s in _excluded_as_draft(sources, self_source_ids)
                    if s.source_id in inferred_self_ids]
        if as_draft and ((claim.numeric_tokens
                          and not numeric_ok(claim, as_draft))
                         or not spelled_quantity_ok(claim, as_draft)):
            return Verdict.UNVERIFIED_NUMBER
        return Verdict.UNGROUNDABLE

    # R13-01 / R13-02 (round 13) — A CHECK GATED ON A CLASSIFIER BRANCH IS A
    # CHECK AN AUTHOR CAN ROUTE AROUND BY ADDING ONE WORD.
    #
    # This read `claim.kind == ClaimKind.NUMERIC`. `classify`'s cascade is
    # NON_CLAIM -> RELATIONAL -> ABSENCE -> NUMERIC, so a figure inside a causal
    # sentence is kind RELATIONAL and never reached here. Before ADR-007 the
    # relational branch ran `numeric_ok` itself (R10C-04); ADR-007 deleted that
    # branch and I did not re-home the check, so for a few hours the gate
    # certified a fabricated monetary figure at PASS 100.0 / exit 0 while
    # PRINTING `figure_not_in_cited_sources` in the same record:
    #
    #   "The 2019 federal review of interbank settlement latency across the
    #    eurozone causes a 3.7 million euro shortfall [S1][S2]."
    #
    # The deeper defect is the gating itself, and it predates ADR-007: a figure
    # is a figure whatever sentence it sits in. So this check no longer asks
    # what KIND the claim is — every claim THAT REACHES HERE and carries a
    # figure must have it present in a cited source. Strictly fail-closed: it
    # can only move claims away from PASS.
    #
    # SCOPE, CORRECTED 2026-10-02 (R14-06, R14-03). An earlier version of this
    # comment said "an ABSENCE claim carrying a figure skipped this check too",
    # in the past tense, and ADR-007 shipped the same sentence. That overstated
    # D-77 and the same text reached the ADR: **ABSENCE and RELATIONAL return
    # ABOVE this line and so never reach it.** "Kind-independent" is true only
    # of the claims that arrive here at all.
    #
    # Demonstrated, not inferred (R14-03a): the digit 4200 appearing in NO
    # source text certifies `ABSENCE_SUPPORTED` at PASS 100.0 / exit 0, because
    # numeric_ok is unreachable from the absence branch. Tripwired in
    # tests/red_team_moat/test_moat_r14_hedge_classifier_absence.py and
    # registered J-71 — NOT fixed here, because moving these two checks above
    # the kind dispatch changes which claims can pass and is Escalation #1.
    if claim.numeric_tokens and not numeric_ok(claim, verbatim):
        return Verdict.UNVERIFIED_NUMBER

    # The same hole, for a figure spelled in words (J-43). `spelled_quantity_ok`
    # lived only in the deleted relational branch, so after ADR-007 it was
    # reachable from nothing at all.
    if not spelled_quantity_ok(claim, verbatim):
        return Verdict.UNVERIFIED_NUMBER

    # T2 IS NO LONGER CONSULTED HERE (ADR-006, 2026-09-02). T1 alone certifies.
    #
    # T2 scored lexical overlap, and overlap is not support. Two measurements
    # ended the question. (a) Matched pairs: a true claim and a false one can be
    # the SAME one-token delta against the same source and score an IDENTICAL
    # t2_f1 — 5 pairs, 5 ties (tests/red_team_moat/test_moat_oi_moat_21.py), so
    # no lex_tau orders them and none ever could. (b) Reordering: a bag of words
    # has no word order, so reciting a source's whole vocabulary in a FALSE
    # order scored f1=1.000 (round 5). A tier that cannot distinguish a claim
    # from its inversion cannot be sufficient for GROUNDED.
    #
    # Why not the coverage repair (require the source to contain every claim
    # token) — it measured better (Error-A 0.240 vs 0.320): it closes the
    # argument-swap class but leaves REORDERING wide open, because a reordering
    # introduces no new token. Verified by mutation: the round-5 tripwire still
    # XFAILs under it. The two options are not nested, and demotion is the only
    # one that closes both. Error-B is unrecoverable; Error-A is not.
    #
    # The Error-A this costs is real and measured, not waved away: honest
    # paraphrase now reads UNGROUNDED (see tests/honest_drafts/). Recovering it
    # needs a tier that reads MEANING rather than counting words — T3/NLI,
    # ADR-004 — which is the only mechanism that can separate a synonym
    # substitution from an argument substitution. Until it exists, the gate is
    # deliberately stricter than it is smart.
    if t1_verbatim(claim, verbatim):
        return Verdict.GROUNDED

    return Verdict.UNGROUNDED


# ---------------------------------------------------------------------------
# Grounding SCORE + threshold + hard override (spec §4.5)
# ---------------------------------------------------------------------------

# Verdicts that count toward the numerator (a claim is "grounded enough").
_NUMERATOR_VERDICTS: frozenset[Verdict] = frozenset({
    Verdict.GROUNDED,
    Verdict.ABSENCE_SUPPORTED,
})

# Score floor below which the gate is always FAIL.
_FAIL_FLOOR: float = 60.0


# ---------------------------------------------------------------------------
# Evidence basis — what the gate consulted, in a sentence (OI-UX-01)
# ---------------------------------------------------------------------------

def _plural(n: int, one: str, many: str) -> str:
    """Return *one* when n == 1 else *many*. Pure."""
    return one if n == 1 else many


def _absence_figure_note(claim: Claim) -> str:
    """J-82 (2026-10-03): an absence claim carrying a figure can be refused by
    the FIGURE check, not by the search rules — and the basis described only the
    search rules.

    Reproduced: "There is no fatality record for the 4200 aviation deaths."
    against a store whose searches DO qualify returns `UNVERIFIED_NUMBER`, while
    the explanation listed the queries, the scope rule and the head-noun rule —
    none of which refused it. A reader would go and improve their searching. The
    D-35 class: a display describing a code path the verdict did not take.

    Stated UNCONDITIONALLY for any absence claim bearing a figure, so this needs
    no knowledge of the verdict. Display must not consult the decision (D-34),
    and a note that is true either way cannot contradict one.

    Pure.
    """
    if not claim.numeric_tokens:
        return ""
    quoted = ", ".join(f'"{tok}"' for tok in claim.numeric_tokens)
    return (
        f" This claim also asserts {len(claim.numeric_tokens)} "
        f"{_plural(len(claim.numeric_tokens), 'figure', 'figures')}: {quoted}. "
        f"A figure that appears in no retrieved verbatim source refuses the "
        f"claim on its own, whatever the search record shows — and a model, "
        f"standard or version number is read as a figure."
    )


def _figures_note(claim: Claim) -> str:
    """The figures a citation-branch claim asserts, for evidence_basis.
    Display only; states what the claim ASSERTS, never which figure failed.
    Pure."""
    # J-72 (display half, 2026-10-03). A figure refusal used to read only
    # "Checked verbatim against 1 cited source: S1 (70 chars)." — the user was
    # told a number failed but never WHICH number, and the commonest cause is
    # not a number at all: `X200` yields the token `200`, `ISO 27001` yields
    # `27001`, and 20/20 tested identifiers do the same (round 16, R16-05). A
    # reader who sees `200` listed beside their claim about the X200 drone
    # diagnoses it instantly; a reader shown `UNVERIFIED_NUMBER` cannot.
    #
    # NARROWING THE REFUSAL ITSELF IS **NOT** MINE: dropping `200` from
    # numeric_tokens turns a refusal into a pass, which is PASS-ENABLING and
    # Escalation #1 (J-72, owner Sai). So the refusal stays and becomes legible.
    #
    # DELIBERATELY DOES NOT SAY WHICH FIGURE FAILED. That would re-derive
    # numeric_ok's value+unit+rate-qualifier rule in the display layer, and two
    # copies of a moat rule diverge — the reason J-45 was fixed by removing
    # false precision rather than by recomputing a count. Listing what the claim
    # ASSERTS is read-only and duplicates nothing.
    figures = ""
    if claim.numeric_tokens:
        quoted = ", ".join(f'"{tok}"' for tok in claim.numeric_tokens)
        figures = (
            f" The claim asserts {len(claim.numeric_tokens)} "
            f"{_plural(len(claim.numeric_tokens), 'figure', 'figures')}: "
            f"{quoted} — each must appear in a cited source with the same "
            f"value, unit and rate qualifier."
        )
        # THE IDENTIFIER NOTE IS UNCONDITIONAL, after a conditional version was
        # written and withdrawn in the same sitting (2026-10-03).
        #
        # The gate was `[A-Za-z]\d|\d[A-Za-z]` — a digit against a letter. It
        # fired on `100K`, an ordinary quantity, and MISSED `iPhone 15` and
        # `ISO 27001`, which are space-separated. Over- and under-inclusive at
        # once, which is precisely J-72's own difficulty and the reason J-72 is
        # an open job owned by Sai rather than a tidy-up. **Distinguishing an
        # identifier from a quantity is the hard problem; it does not get easier
        # because the answer is only being displayed.**
        #
        # So the note states a FACT about the extractor rather than a judgement
        # about this sentence. Always true, never a false positive, and it still
        # gives a reader staring at `"200"` the insight they need.
        figures += (
            " Figures are extracted from the sentence as written, so a model, "
            "standard or version number (X200, ISO 27001, 5G) is read as a "
            "figure too and must then be found in a source."
        )
    return figures


def evidence_basis(
    claim: Claim,
    store: dict[str, RetrievedSource],
    self_source_ids: frozenset[str],
) -> str:
    """Return a plain sentence naming what the gate CONSULTED for *claim*.

    This is a display function, not a decision function. It reports the
    inputs a verdict was computed over; it never computes, alters or implies
    a verdict, and nothing in ``ground``'s call tree consults it.

    **The defect it closes (OI-UX-01).** Every surface in this project that
    showed evidence rendered the ABSENCE of evidence as either an empty cell
    or an internal token — ``""`` for an uncited claim, ``[NOT IN STORE]``
    for a fabricated citation, a bare query list for an absence claim. All
    three read as *the tool broke*, not as *the tool looked and there was
    nothing there*, and those two readings are opposite verdicts on the
    gate's trustworthiness. The project's own author stalled on 6 of 20
    calibration rows on 2026-09-12 — every one of them a row whose evidence
    reads as absent — and asked "nothing here?". A stranger reading a
    grounding report has strictly less context than he did.

    The rule this function applies, and which every future evidence surface
    must apply: **state what was consulted and what was found, as an
    assertion.** Never render the absence of a thing by showing nothing.

    **Branch coverage is INCOMPLETE and the contract is stated honestly.**
    An earlier version of this docstring claimed the branch order "mirrors
    ``ground``'s exactly, so the basis can never describe a path the verdict
    did not take". **That claim was FALSE when written** (round 8, R8C-11):
    ``ground`` dispatches RELATIONAL to ``ground_relational`` before anything
    below, and this function has no RELATIONAL branch, so every relational
    claim falls through to the citation branches and is misdescribed —
    including a two-source claim whose basis reports "2 cited sources" in the
    row whose verdict exists precisely because only one of them carried the
    link.

    Known-wrong outputs, tripwired in
    ``tests/red_team_moat/test_moat_r8_display.py`` and OPEN:
      * RELATIONAL claims (no branch) — R8C-11.
      * ``query_provenance`` is interpolated RAW, so store-controlled text can
        speak in the gate's own voice — R8C-04.
      * the query count can differ from the set ``check_absence`` used
        (case / NFKC / empty-string divergence) — R8C-06, R8C-09.

    Until those close, read this field as *indicative*, never as an audit
    record. A display that is wrong is worse than one that is absent, and the
    previous docstring asserted a guarantee the code did not provide.

    **Deliberately NOT shared with the calibration scaffold**
    (``build_corpus._evidence_text``). The haiku_summary branch below states
    the governing POLICY outright, which is right for a user who must act on
    a verdict and wrong for a labeller whose agreement is being measured: a
    display that tells the rater the answer makes reliability measure
    rule-reading (Goodhart). Two surfaces, opposite requirements. See D-34,
    which quarantined those same rows out of kappa rather than explaining
    them.

    Pure function — no LLM, no network, no random, no wall-clock; does not
    mutate *claim* or *store*.
    """
    if claim.kind == ClaimKind.NON_CLAIM:
        return ("Not scored: this line was not classified as a factual claim, "
                "so no evidence was sought for it.")

    if claim.kind == ClaimKind.ABSENCE:
        # J-84 + J-85: the SAME population the verdict counted. Showing the
        # draft's own reads here while the verdict excluded them would announce
        # an evidence basis the verdict never used — round 11-B's defect, which
        # is what the AST guard in tests/test_display_matches_verdict.py exists
        # to prevent.
        queries = _session_queries(store, self_source_ids)
        # REVIEW-PR12 MEDIUM: count only fetches that returned content; a failed
        # fetch is named separately below, never counted as a retrieved source.
        n_src = sum(1 for s in store.values()
                    if s.text and s.retrieval_status != "failed")
        if not queries:
            # J-56, the SIBLING: the same overclaim as the citation branch
            # above. Without --session-id the gate cannot say "this session";
            # it can only speak about the store it was handed. Found by the
            # AST guard after the first instance was fixed, which is the point
            # of having the guard rather than a grep.
            return ("The evidence store recorded NO search queries. An absence "
                    "claim is substantiated by searches that were actually "
                    "run, and there are none to show.")
        # J-45 (2026-10-02): this listing used to end at the queries, which
        # read as "all of these counted". They do not. check_absence narrows
        # them twice before anything is certified — by the claim's SCOPE
        # (OI-ABS-01: to establish absence FROM a domain you must have looked
        # IN it) and then by requiring the subject's head noun, plus a
        # corroborating content word when the subject is specific.
        #
        # So a user reading "3 distinct search queries" next to a REFUSAL had
        # no way to see that only one of the three was eligible, which is
        # precisely the information needed to fix the draft. That is the D-35
        # class: a display that states something the verdict does not.
        #
        # WHY THIS DOES NOT RECOMPUTE THE COUNT. Re-deriving match_count here
        # would put the absence rule in two places, and two copies of a moat
        # rule diverge — the failure this file has already paid for. The
        # display's job is to report what was CONSULTED and to name the rule
        # that narrows it; the verdict remains the single authority on how many
        # qualified. Display must never become decision (D-34).
        listed = "; ".join(f'"{q}"' for q in queries)
        # R20-04 + R20-06: the report said "the text of 2 retrieved sources"
        # when both fetches had failed. It now names the searches that
        # returned no content, using the SAME predicate the verdict uses
        # (`_carries_retrieved_content` through `_session_queries`), so the
        # display cannot drift from the decision. It still does not recompute
        # the count — the verdict stays the single authority (D-34).
        countable = set(_session_queries(
            {sid: s for sid, s in store.items() if _carries_retrieved_content(s)},
            self_source_ids,
        ))
        uncounted = [q for q in queries if q not in countable]
        no_content_note = ""
        if uncounted:
            no_content_note = (
                f" {len(uncounted)} of these searches returned no "
                f"content — the fetch failed, came back blank, or was captured "
                f"before the store recorded whether it succeeded — and "
                f"{_plural(len(uncounted), 'does', 'do')} NOT count as a "
                f"search: "
                + "; ".join(f'"{q}"' for q in uncounted) + "."
            )
        return (f"An absence claim is checked against what was SEARCHED, not "
                f"what was cited. Complete record consulted: "
                f"{len(queries)} distinct search "
                f"{_plural(len(queries), 'query', 'queries')} and the text of "
                f"{n_src} retrieved {_plural(n_src, 'source', 'sources')}. "
                f"The {_plural(len(queries), 'query was', 'queries were')}: "
                f"{listed}. NOTE: this is the complete record consulted, not "
                f"the set that counted. A query counts toward the minimum only "
                f"if it addresses the claim's asserted SCOPE and carries the "
                f"subject's head noun, so fewer of the above may have "
                f"qualified than are listed.{no_content_note}"
                f"{_absence_figure_note(claim)}")

    if not claim.citations:
        n_src = len(store)
        return (f"No source is cited, so the gate had nothing to check this "
                f"claim against. The store holds {n_src} retrieved "
                f"{_plural(n_src, 'source', 'sources')}; none was named by "
                f"this claim. This is an uncited claim, NOT a retrieval "
                f"failure.")

    missing = [_nfkc(c).strip().strip("[]")
               for c in claim.citations if resolve(c, store) is None]
    if missing:
        n_src = len(store)
        # J-56: this used to say "NEVER RETRIEVED this session". It cannot know
        # that — the store is session-bounded only when the caller passes
        # --session-id, and evidence_basis is not told whether they did. All the
        # gate knows here is that the id is absent from the store. Found by a
        # real `claude -p` session running /assure-verify, which noticed the
        # overclaim in its own output; it is the same claim CLAIM-1 retired from
        # the four shipped surfaces, surviving one layer down in runtime text.
        return (f"{', '.join(missing)} "
                f"{_plural(len(missing), 'is', 'are')} cited but "
                f"{_plural(len(missing), 'is', 'are')} NOT IN THE EVIDENCE "
                f"STORE. The store holds {n_src} "
                f"{_plural(n_src, 'source', 'sources')} and does not contain "
                f"{_plural(len(missing), 'it', 'them')}, so nothing exists to "
                f"check the claim against.")

    sources = [resolve(c, store) for c in claim.citations]
    empty = [s.source_id for s in sources if not s.text]
    if empty:
        return (f"{', '.join(empty)} "
                f"{_plural(len(empty), 'was', 'were')} retrieved but captured "
                f"no full text (snippet only), so there is no text to match "
                f"the claim against.")

    # R23-01's display half: a FAILED fetch is excluded from grounding, so the
    # report must say so — "checked against S1" over an error message would
    # send the reader to reword a claim whose real problem is that the fetch
    # never returned the page (D-35: a display that omits the deciding fact).
    failed = [s.source_id for s in sources if s.retrieval_status == "failed"]
    if failed and all(s.retrieval_status == "failed" for s in sources):
        return (f"{', '.join(failed)} "
                f"{_plural(len(failed), 'is', 'are')} cited, but the fetch "
                f"FAILED or came back blank — the stored text is the tool's "
                f"error message, not the page. A failed fetch never grounds a "
                f"claim: fetch the page successfully and cite that.")
    sources = [s for s in sources if s.retrieval_status != "failed"]
    summaries = [s.source_id for s in sources
                 if s.full_text_source != "verbatim"]
    verbatim = _certifying_verbatim(sources, self_source_ids)
    as_draft = [s.source_id
                for s in _excluded_as_draft(sources, self_source_ids)]
    draft_note = ""
    if as_draft:
        draft_note = (
            f" {', '.join(as_draft)} "
            f"{_plural(len(as_draft), 'was', 'were')} NOT used: "
            f"{_plural(len(as_draft), 'its', 'their')} text is (nearly) a "
            f"copy of this draft (at least 80% of "
            f"{_plural(len(as_draft), 'its', 'their')} adjacent word pairs "
            f"appear in the draft, or the path or digest matches it), and a "
            f"draft cannot certify itself. A short source quoted almost in "
            f"full looks the same as a copy of the draft, so this also "
            f"refuses an honest full quotation of a short source.")
    note = ""
    if summaries:
        note = (f" {', '.join(summaries)} "
                f"{_plural(len(summaries), 'was', 'were')} also cited but is "
                f"an AI summary and was excluded.")
    if not verbatim and as_draft:
        return draft_note.strip() + note + _figures_note(claim)
    if not verbatim:
        return (f"{', '.join(summaries)} "
                f"{_plural(len(summaries), 'was', 'were')} captured as an "
                f"AI-generated SUMMARY, not the source's own words. "
                f"Agent-Assure never grounds a claim on a summary, whatever "
                f"the summary says — the words checked would be the "
                f"summariser's, not the source's.")

    checked = ", ".join(f"{s.source_id} ({len(s.text)} chars)"
                        for s in verbatim)
    figures = _figures_note(claim)
    return (f"Checked verbatim against {len(verbatim)} cited "
            f"{_plural(len(verbatim), 'source', 'sources')}: {checked}."
            f"{note}{draft_note}{figures}")


# ======================================================================
# A DRAFT MAY NOT CERTIFY ITSELF (J-83, 2026-10-03).
#
# FOUND BY ACCIDENT, NOT BY AN ADVERSARY. The capture hook's matcher includes
# `Read`, so an agent reading the draft it is about to verify captures that
# draft AS A SOURCE. Add a citation to it and the gate checks the draft against
# its own text: gate PASS, score 100.0, exit 0, verdict GROUNDED. Reproduced
# 2026-10-03 against the store Sai's live J-54 plugin test wrote.
#
# `--session-id` DOES NOT CLOSE THIS, and that is the uncomfortable part: the
# draft genuinely was retrieved this session, so session scoping is satisfied by
# a self-citation. Reading one's own draft is ordinary behaviour, which makes
# this reachable without any attacker at all.
#
# WHY UNGROUNDABLE AND NOT A NEW VERDICT. The taxonomy is closed (a new state
# needs an ADR first) and `UNGROUNDABLE` already means "the cited evidence
# exists but cannot ground anything" — which is exactly the summary case. A
# self-source is the same shape: present in the store, incapable of certifying.
# So this mirrors the haiku_summary narrowing rather than inventing a state or
# stretching UNVERIFIED_CITATION, whose documented meaning is that the marker is
# ABSENT from the store.
#
# A claim citing the draft AND a real source still grounds on the real one; only
# the self-source is removed from the certifying set. Strictly fail-closed.
#
# WHAT THIS DOES NOT CLOSE — say it here so no future reader conflates them.
# **J-35's general write-then-Read laundering is untouched and remains Sai's
# (Escalation #4).** Write fabricated claims to a DIFFERENT file, Read it, cite
# it: the path differs from the draft's and so does the digest, so nothing here
# fires. This closes the degenerate self-citation case only.
#
# CEILING: `self_source_ids` defaults to EMPTY, so a library caller that does
# not pass it gets no protection. The CLI always passes it. That default is
# fail-OPEN, chosen because a function given no draft identity cannot
# distinguish "no self-citation" from "I was not told" — and refusing every
# claim on that basis would be worse. Upgrade path: make the parameter required
# once every in-repo caller is updated.
def _identity_digest(text: str) -> str:
    """Digest of *text* for IDENTITY comparison: NFKC, citation markers removed,
    whitespace collapsed, casefolded.

    Deliberately coarser than `content_sha256`, which must stay an exact digest
    of what was captured. This one answers a different question — "is this the
    same document?" — where a trailing newline, a reflow or a CRLF is not a
    difference. Coarser means it matches MORE records, so it can only refuse
    more claims: fail-closed by construction. Pure.
    """
    normalised = _nfkc(_strip_citations(text)).strip()
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def _identity_flat(text: str) -> str:
    """NFKC, citations removed, ALL whitespace collapsed to one space,
    casefolded — the form used for the W2D-02 containment test. Pure."""
    return " ".join(_nfkc(_strip_citations(text)).casefold().split())


def _bigrams(flat: str) -> frozenset[tuple[str, str]]:
    """Adjacent word pairs of an already-flattened text. Pure."""
    words = flat.split()
    return frozenset(zip(words, words[1:]))


# R26-04 (2026-10-25): the identity tests were exact (digest) or containment of
# a NON-whole Read, so a copy one word off read whole, a partial read of an
# older version, or a whole read of a file holding only the claim line all
# certified the draft. Criterion: the share of the SOURCE's word bigrams that
# also occur in the draft. It is measured over the source, not the draft, so it
# asks "is this source made of the draft?" — a draft quoting two or three
# sentences of a long genuine source covers a small share of that source's
# bigrams and still grounds; a short genuine source the draft paraphrases or
# extends shares few of ITS bigrams with the draft and still grounds. A copy
# with one word changed loses at most two bigrams.
# CEILING: 0.8 — breaks (fail-open) when an adversary perturbs more than ~1 word
# in 10 of the copy (e.g. inserting filler between claims), and refuses
# (Error-A) a genuine source the draft quotes almost in full. Upgrade path:
# Write/Edit provenance in the capture store, so agent-authored files are known
# rather than inferred from text similarity.
_NEAR_COPY_BIGRAM_SHARE = 0.8


def _near_copy_of_draft(source_text: str, draft_flat: str) -> bool:
    """True when *source_text* is (nearly) made of the draft. Pure."""
    flat = _identity_flat(source_text)
    if not flat:
        return False
    source_bigrams = _bigrams(flat)
    if not source_bigrams:  # a single word: fall back to containment
        return flat in draft_flat.split()
    shared = len(source_bigrams & _bigrams(draft_flat))
    return shared / len(source_bigrams) >= _NEAR_COPY_BIGRAM_SHARE


def _self_source_ids(
    draft_path: str, draft_text: str, store: dict[str, RetrievedSource]
) -> frozenset[str]:
    """Return ids of sources that ARE the draft: identified (path, inode,
    digest, containment) or inferred (R26-04 near-copy). Pure."""
    return (_self_source_ids_by_identity(draft_path, draft_text, store)
            | _near_copy_source_ids(draft_text, store))


def _self_source_ids_by_identity(
    draft_path: str, draft_text: str, store: dict[str, RetrievedSource]
) -> frozenset[str]:
    """Return ids of sources that ARE the draft, by resolved path or by digest.

    Pure. Two independent tests, because either can be defeated alone: a path
    comparison misses a copy of the draft captured from elsewhere, and a digest
    comparison misses a draft edited after capture.
    """
    try:
        draft_resolved = str(Path(draft_path).resolve())
    except (OSError, ValueError):
        # R17-02: pathlib raises ValueError (not OSError) on a NUL byte, which
        # escaped this handler and crashed the gate. A crash is worse than any
        # verdict: it takes down the whole run and bypasses the fail-loud
        # contract, which promises an error naming the offending line or key.
        draft_resolved = ""
    # STRIP CITATIONS BEFORE HASHING. Measured 2026-10-03, not assumed: the
    # captured source text is the draft WITHOUT markers, because the agent read
    # the draft before any marker was added — and even when markers are present
    # they are the gate's own annotation, not content. The gate strips them
    # before tokenizing everywhere else; the identity test compares the same
    # thing. Hashing the raw draft misses the realistic case by exactly one
    # bracketed token, which is how the first version of this check silently
    # failed to fire.
    # R19-01 (2026-10-03): THE DIGEST WAS EXACT-BYTE AND ONE NEWLINE DEFEATED IT.
    # A copy of the draft with no trailing newline certified itself at PASS
    # 100.0 / exit 0, because stripping citations removes the MARKER and not
    # the whitespace, so "…newer." != "…newer.\n". The same held for a trailing
    # space, CRLF, or any reflow. Comparing a normalised, whitespace-collapsed
    # form instead turns "one byte" into "one word" — still fail-closed,
    # because collapsing can only make MORE records match and refuse MORE
    # claims, never fewer.
    draft_digest = _identity_digest(draft_text)
    draft_flat = _identity_flat(draft_text)
    draft_basename = os.path.basename(draft_path)
    matched: set[str] = set()
    for source_id, source in store.items():
        # W2D-01: a stored path that is not absolute (relative, `~`) has an
        # unknown origin — resolving it against the GATE's cwd guesses. Treat
        # it as the draft whenever the basename agrees (fail-closed).
        if source.file_path and not os.path.isabs(source.file_path) \
                and draft_basename \
                and os.path.basename(source.file_path) == draft_basename:
            matched.add(source_id)
            continue
        # W2D-02: a Read that is not KNOWN to be whole, whose text sits inside
        # the draft, is (part of) the draft. The whole-draft digest below
        # cannot see a slice. Can only match more records — fail-closed.
        # CEILING: a genuine source short enough to be quoted IN FULL inside
        # the draft, read partially or by an older hook, is refused (Error-A);
        # upgrade path: compare against the draft file's own line range.
        if source.tool == "Read" and source.read_extent != "whole" \
                and source.text:
            flat = _identity_flat(source.text)
            if flat and flat in draft_flat:
                matched.add(source_id)
                continue
        # R26-04's near-copy test lives in `_near_copy_source_ids` and is
        # unioned in at the return: same set as before, but the CLI can now tell
        # an INFERRED self-source from an identified one (see that function).
        if source.file_path:
            try:
                # R19-02: `resolve()` follows symlinks but does NOT fold case on
                # a case-insensitive volume (APFS), and cannot see a HARDLINK —
                # both let the same file through under another name.
                # `os.path.samefile` compares (st_dev, st_ino) and catches both.
                # It needs BOTH files to exist, so the string compare stays as
                # the fallback for a path recorded from a file since deleted.
                if os.path.exists(source.file_path) and os.path.exists(draft_path) \
                        and os.path.samefile(source.file_path, draft_path):
                    matched.add(source_id)
                    continue
                if str(Path(source.file_path).resolve()) == draft_resolved:
                    matched.add(source_id)
                    continue
            except (OSError, ValueError):
                pass  # R17-02, as above: a NUL byte raises ValueError.
        # R17-03: the stored digest is NEVER recomputed against `text` (J-32),
        # so trusting it alone lets a record whose text IS the draft escape by
        # carrying a forged `content_sha256` and a different path. Hash the
        # source's OWN TEXT as well. Both tests are ORs, so this can only match
        # more records and refuse more claims — strictly fail-closed, and it
        # does not depend on J-32 ever being fixed.
        if source.content_sha256 and source.content_sha256 == draft_digest:
            matched.add(source_id)
            continue
        if source.text and _identity_digest(source.text) == draft_digest:
            matched.add(source_id)
    return frozenset(matched)


def _near_copy_source_ids(
    draft_text: str, store: dict[str, RetrievedSource]
) -> frozenset[str]:
    """R26-04: ids of Read sources whose text is a NEAR-COPY of the draft —
    whole or partial. See `_near_copy_of_draft`. Read only: the draft is a local
    file, a web fetch is not a draft. Can only match more records.

    Separated (UNGROUNDABLE-SHORT-SOURCE, 2026-11-15) because this is the one
    self-source test that is an INFERENCE from text similarity rather than an
    identity (path, inode, digest): it also matches a genuine short source the
    draft quotes almost whole. `ground` uses the distinction for one purpose
    only — to let such a source's text REFUSE a figure it does not contain.
    Pure.
    """
    draft_flat = _identity_flat(draft_text)
    return frozenset(
        source_id for source_id, source in store.items()
        if source.tool == "Read" and source.text
        and _near_copy_of_draft(source.text, draft_flat))


# ======================================================================
# THE SUPPORT DIAGNOSTIC (J-74, 2026-10-03) — A MEASUREMENT, NEVER A VERDICT.
#
# WHAT IT REPORTS. For a claim that cites a verbatim source, it finds the
# sentence in that source with the greatest content-word overlap with the claim
# — the sentence the claim is effectively resting on — and reports whether that
# sentence carries an attribution, denial or conditional token. "We found no
# evidence that X" fires. "X happened in three regions" does not.
#
# WHY IT IS NOT A VERDICT, AND MUST NEVER BECOME ONE. The thing it approximates
# is entailment, and the state of the art at entailment is 65-75% balanced
# accuracy (MiniCheck-FT5 74.7, GPT-4 75.3 on LLM-AggreFact, EMNLP 2024;
# HHEM-2.1-Open 64.4/74.3 on RAGTruth). Godbole & Jia (arXiv 2501.14883) find
# SOTA evaluators disagree per instance and miss close paraphrases. A token
# scan is cruder still. **Gating on it would manufacture Error-A at scale while
# still missing cases** — so it reports, and `ground()` never sees it. ADR-008.
#
# WHY IT CAN BE SENTENCE-SCOPED WHERE `_span_is_hedged` CANNOT. That function
# receives a TOKEN LIST, and `_tokenize` strips punctuation, so sentence
# boundaries are unrecoverable inside it (measured 2026-10-02 — this is the
# reason J-70's narrow repair cannot be written at that layer). This runs on the
# RAW source text, which still has its full stops.
#
# WHY IT REUSES `_SPAN_HEDGE_TOKENS` RATHER THAN A NEW LIST. A new lexicon would
# own new gaps, and this project has paid for one of those already (J-44's stem,
# D-69). The vocabulary is not what is wrong with the verdict path; the SCOPE
# is. Chesterton's Fence: change one thing.
#
# CEILING: a token scan cannot tell "the study found no link" from "no study
# found a link" — both fire. It over-flags by construction, which is the safe
# direction for a REPORT (nothing is refused because of it) and the wrong
# direction for a verdict. Its false-positive rate on `tests/honest_drafts/`
# and on the n=52 gold corpus is published in CR-009 rather than tuned away:
# tuning a signal nobody has re-validated is how 2026-10-02 went. Upgrade path
# is J-70, which is Sai's (Escalation #1).
SUPPORT_NO_CITED_SOURCE = "no_cited_verbatim_source"
SUPPORT_SENTENCE_MAY_NOT_ASSERT = "cited_sentence_may_not_assert_claim"
SUPPORT_NO_HEDGE_FOUND = "no_hedge_in_cited_sentence"
# UNGROUNDABLE-SHORT-SOURCE (2026-11-15): every cited verbatim source was
# removed as the draft itself (J-83 / R26-04). Reporting "no cited verbatim
# source" here named the wrong cause for a store line that says verbatim.
SUPPORT_CITED_SOURCE_IS_DRAFT = "cited_source_is_the_draft"


def _most_overlapping_sentence(claim_text: str, source_text: str) -> str:
    """Return the sentence of *source_text* sharing most content words with the claim.

    Empty string when the source has no sentences. Ties go to the first, which
    is arbitrary but deterministic — and determinism is the point: this function
    must return the same answer on the same bytes forever. Pure.
    """
    claim_words = set(_content_words(_tokenize(_strip_citations(claim_text))))
    best, best_score = "", -1
    for sentence in _split_sentences(source_text):
        overlap = len(claim_words & set(_content_words(_tokenize(sentence))))
        if overlap > best_score:
            best, best_score = sentence, overlap
    return best


def support_diagnostic(claim: Claim, store: dict[str, RetrievedSource]) -> str:
    """Report whether the cited sentence appears to ASSERT the claim. Pure.

    DIAGNOSTIC ONLY. No verdict path may reference this function; an AST guard
    in tests/test_support_diagnostic.py enforces it, exactly as one does for
    evidence_basis (D-34: display must never become decision).
    """
    cited = [
        source for source in (resolve(c, store) for c in claim.citations)
        if source is not None
        and source.full_text_source == "verbatim"
        and source.text
    ]
    if not cited:
        return SUPPORT_NO_CITED_SOURCE
    for source in cited:
        sentence = _most_overlapping_sentence(claim.text, source.text)
        if not sentence:
            continue
        # J-79 (2026-10-03): A HEDGE WORD THE CLAIM ITSELF USES IS SHARED
        # VOCABULARY, NOT EVIDENCE THE SOURCE IS HEDGING.
        #
        # `per` is in `_SPAN_HEDGE_TOKENS` (for "per the vendor"), so every
        # claim about "operations per second" matched a source about
        # "operations per second" and fired — a flag for the wrong reason, and
        # it was inflating the published false-alarm rate.
        #
        # WHY NOT JUST REMOVE `per` FROM THE LEXICON: that set also feeds
        # `_span_is_hedged`, which is IN THE VERDICT PATH, and removing a hedge
        # token makes T1 certify MORE. That is PASS-ENABLING and Escalation #1,
        # so the lexicon is untouched and only this DISPLAY consumer narrows.
        #
        # WHY NOT A SECOND LEXICON: two copies of a word list diverge, and this
        # file has paid for that (J-44, D-69). This needs no list — it is a
        # relation between the claim and the sentence, computed from both.
        #
        # MEASURED before landing, both directions: false alarms on claims the
        # gate passes **4/15 → 0/15**, recall on the 14-vector denial set
        # **unchanged at 7/14**, positive control clean. **"0/15" is a rate on
        # fifteen rows, not a claim that no false alarm exists** — the corpus
        # cannot represent shapes nobody labelled.
        claim_tokens = set(_tokenize(_strip_citations(claim.text)))
        hedges = set(_tokenize(sentence)) & _SPAN_HEDGE_TOKENS
        if hedges - claim_tokens:
            return SUPPORT_SENTENCE_MAY_NOT_ASSERT
    return SUPPORT_NO_HEDGE_FOUND


# ======================================================================
# REASONS FOR REFUSAL (alpha walkthrough 2, 2026-11-15). DISPLAY ONLY.
#
# A tester copied 14 of ~40 source sentences exactly and got UNGROUNDED with
# an evidence_basis of "Checked verbatim against 1 cited source" and a fix line
# telling him to do what he had just done. The verdicts were the rules working
# as written (hedge window, denial context, negation polarity, a split piece);
# the defect was that the report never said WHICH rule disowned the copy.
#
# `verbatim_refusal` replays T1's EXACT-containment path over the same helpers
# the verdict uses (`_span_hedge_hits`, `_span_under_nonfactive_complement`,
# `_unit_denial_reason`, `_negation_bigrams`, `_negated_claim_is_limited`) and
# reports the first rule that refused each verbatim occurrence. It is called by
# `score_report` only for a claim whose verdict is already UNGROUNDED; nothing
# in `ground`'s call tree reads it (AST guard: tests/test_reason_names_denial.py)
# and the verdict, score and gate are unchanged for every input (differential
# fuzz against main, reports/REASONS-FOR-REFUSAL.md).
#
# CEILING: it explains the EXACT-containment path only. A claim of 8+ tokens
# that is refused on the 8-gram span path while having NO exact occurrence gets
# no reason (the old text stands); and when several occurrences are refused for
# different reasons, the first two are named. Upgrade path: return the reason
# from t1_verbatim itself once that path is restructured as reason-returning.
# ======================================================================
SUPPORT_VERBATIM_HEDGE_WORD = "verbatim_but_hedge_word_before_it"
SUPPORT_VERBATIM_NONFACTIVE = "verbatim_but_under_non_asserting_verb"
SUPPORT_VERBATIM_DENIED = {
    DENIAL_DISOWNED_LIST: "verbatim_but_under_disowning_label",
    DENIAL_SCOPE_SENTENCE: "verbatim_but_after_denial_of_what_follows",
    DENIAL_PARAGRAPH: "verbatim_but_paragraph_has_falsity_statement",
    DENIAL_HEADING: "verbatim_but_under_denying_heading",
    DENIAL_SAME_SENTENCE: "verbatim_but_denial_earlier_in_sentence",
    DENIAL_PREVIOUS: "verbatim_but_previous_sentence_denies",
    DENIAL_PREVIOUS_LINE: "verbatim_but_previous_line_denies",
    DENIAL_PREVIOUS2: "verbatim_but_sentence_two_back_denies",
    DENIAL_FOLLOWING_STRONG: "verbatim_but_next_sentence_says_false",
    DENIAL_PREVIOUS_STRONG: "verbatim_but_previous_sentence_says_false",
    DENIAL_FOLLOWING: "verbatim_but_next_sentence_denies",
}
SUPPORT_VERBATIM_POLARITY = "verbatim_but_source_sentence_negates_differently"
SUPPORT_VERBATIM_LIMITED = "verbatim_but_negation_limited_in_source"
VERBATIM_REFUSAL_CODES: frozenset[str] = frozenset(
    {SUPPORT_VERBATIM_HEDGE_WORD, SUPPORT_VERBATIM_NONFACTIVE,
     SUPPORT_VERBATIM_POLARITY, SUPPORT_VERBATIM_LIMITED}
    | set(SUPPORT_VERBATIM_DENIED.values()))

_DENIAL_RULE_TEXT: dict[str, str] = {
    DENIAL_DISOWNED_LIST: "it sits in a list under a label that disowns the list",
    DENIAL_SCOPE_SENTENCE: ("an earlier sentence denies everything after it, and "
                            "this sentence comes after it"),
    DENIAL_PARAGRAPH: ("another sentence in the same paragraph says something is "
                       "false and the gate reads it as referring to this sentence"),
    DENIAL_HEADING: "the heading above this part of the source disowns its section",
    DENIAL_SAME_SENTENCE: ("a denial word comes earlier in the same source sentence, "
                           "so the gate reads the sentence as denying it"),
    DENIAL_PREVIOUS: ("the sentence before it holds a denial word and a word that "
                      "points forward, so the gate reads it as denying this one"),
    DENIAL_PREVIOUS_LINE: "the line just before it is a bare denial",
    DENIAL_PREVIOUS2: ("the sentence two before it holds a denial word and a word "
                       "that points forward, so the gate reads it as denying this one"),
    DENIAL_FOLLOWING_STRONG: "the sentence after it says something is false",
    DENIAL_PREVIOUS_STRONG: "the sentence before it says something is false",
    DENIAL_FOLLOWING: ("the sentence after it holds a denial word and points back "
                       "or is a short reply, so the gate reads it as denying this one"),
}


@dataclass(frozen=True)
class VerbatimRefusal:
    """Why a verbatim occurrence of a claim in a cited source did not count.
    `code` is the support_diagnostic value; `text` is the sentence appended to
    evidence_basis. Display only."""
    code: str
    text: str


def _quote(text: str, limit: int = 160) -> str:
    """*text* on one line, cut to *limit* characters with an ellipsis. Pure."""
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[:limit - 1].rstrip() + "…"


def _word_list(words) -> str:
    """'word "x"' or 'words "x", "y"' for the distinct *words*. Pure."""
    distinct = list(dict.fromkeys(words))
    return f"{_plural(len(distinct), 'word', 'words')} {_quoted_words(distinct)}"


def _quoted_words(words) -> str:
    """'"a", "b"' for the distinct *words* in order. Pure."""
    seen: list[str] = []
    for w in words:
        if w not in seen:
            seen.append(w)
    return ", ".join(f'"{w}"' for w in seen)


def _denial_words(tokens: tuple[str, ...]) -> list[str]:
    """The words of *tokens* that `_has_denial` / `_has_strong_denial` react
    to, in order (look-alikes folded), plus a two-word denial. Pure."""
    out = [t for t in tokens if _confusable_fold(t) in _DENIAL_TOKENS
           or _confusable_fold(t) in _STRONG_DENIAL_TOKENS
           or _confusable_fold(t) in _PREDICATIVE_DENIAL_TOKENS]
    folded = [_confusable_fold(t) for t in tokens]
    for i in range(len(folded) - 1):
        pair = (folded[i], folded[i + 1])
        if pair in _PHRASAL_DENIAL_PAIRS or pair == ("made", "up"):
            out.append(f"{tokens[i]} {tokens[i + 1]}")
    for i, tok in enumerate(folded):
        if tok in _EVENT_DENIAL_TARGETS and set(folded[max(0, i - 4):i]) & _EVENT_NEGATORS:
            out.append(tokens[i])
    return out


def _denial_trigger(rule: str, ctx: _UnitContext, match_start: int,
                    source_text: str) -> str:
    """The source text that made *rule* fire for *ctx*, quoted. Pure."""
    sentences = _split_sentences(source_text)
    s = ctx.sentence_index

    def sentence(k: int) -> str:
        return _quote(sentences[k]) if 0 <= k < len(sentences) else ""

    if rule == DENIAL_SAME_SENTENCE:
        before = tuple(ctx.prefix) + tuple(ctx.tokens[:match_start])
        return (f'denial {_quoted_words(_denial_words(before))} in '
                f'"{" ".join(before)} …"')
    if rule in (DENIAL_PREVIOUS, DENIAL_PREVIOUS_STRONG):
        toks = tuple(_tokenize(sentences[s - 1])) if s >= 1 else ()
        return f'"{sentence(s - 1)}" ({_word_list(_denial_words(toks))})'
    if rule == DENIAL_PREVIOUS2:
        toks = tuple(_tokenize(sentences[s - 2])) if s >= 2 else ()
        return f'"{sentence(s - 2)}" ({_word_list(_denial_words(toks))})'
    if rule == DENIAL_PREVIOUS_LINE:
        return f'"{" ".join(ctx.previous_line)}"'
    if rule in (DENIAL_FOLLOWING, DENIAL_FOLLOWING_STRONG):
        toks = tuple(_tokenize(sentences[s + 1])) if s + 1 < len(sentences) else ()
        return f'"{sentence(s + 1)}" ({_word_list(_denial_words(toks))})'
    if rule == DENIAL_SCOPE_SENTENCE:
        start = _denial_scope_start([tuple(_tokenize(x)) for x in sentences])
        return f'"{sentence(start)}"'
    if rule == DENIAL_HEADING:
        spans = _sentence_spans(source_text, sentences)
        base = _nfkc(source_text).strip()
        lines = [base[a:b] for a, b, denies in _heading_line_spans(source_text)
                 if denies and b <= spans[s][1]]
        return f'heading "{_quote(lines[-1])}"' if lines else "a heading above it"
    if rule == DENIAL_PARAGRAPH:
        spans = _sentence_spans(source_text, sentences)
        paras = _paragraph_ids(source_text, spans)
        cut = _strong_tokens(source_text, spans)
        mates = [t for t in range(len(sentences))
                 if t != s and paras[t] & paras[s] and _has_strong_denial(cut[t])]
        if not mates:
            mates = [t for t in range(s) if paras[t] & paras[s]
                     and _has_denial(tuple(_tokenize(sentences[t])))]
        if mates:
            toks = tuple(_tokenize(sentences[mates[0]]))
            return f'"{sentence(mates[0])}" ({_word_list(_denial_words(toks))})'
        return "a sentence in the same paragraph"
    if rule == DENIAL_DISOWNED_LIST:
        label = ""
        for line in _nfkc(source_text).split("\n"):
            m = _LABEL_LINE_RE.match(line) or _LONG_LABEL_LINE_RE.match(line)
            if m and _folded(_tokenize(m.group("label"))) & _DISOWNING_LABEL_TOKENS:
                label = m.group("label").strip()
            if label and _within(ctx.tokens, tuple(_tokenize(line))):
                break
        return f'label "{_quote(label)}:"' if label else "a disowning list label"
    return ""


def _occurrence_refusal(claim_tokens: list[str], source: RetrievedSource
                        ) -> list[tuple[str, str]]:
    """(code, reason text) for every refused exact occurrence of *claim_tokens*
    in *source*, in T1's own order: hedge window, non-factive complement, then
    the sentence-unit rules of `_contained_with_matching_polarity`. Empty when
    there is no exact occurrence or one counts. Pure."""
    width = len(claim_tokens)
    source_tokens = _tokenize(source.text)
    starts = [i for i in range(len(source_tokens) - width + 1)
              if source_tokens[i:i + width] == claim_tokens]
    out: list[tuple[str, str]] = []
    unit_reasons_done = False
    # Built once per source and only when a unit rule needs them: building them
    # per hedged occurrence made a 100 KB source with 10 copies take 87 s instead
    # of 2 s on main (RED-TEAM-R43 F1).
    contexts: list[_UnitContext] | None = None
    # CEILING: display-only wording hint. "Starts a sentence" is read from the raw
    # text (claim's first words after start-of-text or . ! ? and whitespace), not
    # from the unit split, because the split costs ~1.5 s per 100 KB source per
    # claim. Breaks when the source starts sentences after ; : or a list marker
    # (hint omitted, verdict unaffected). Upgrade: compute contexts once per
    # report and pass them in.
    lead_words = r"\W+".join(_re.escape(t) for t in claim_tokens[:4])
    starts_sentence = _re.search(r"(?:\A|[.!?][\"')\]]*\s+)" + lead_words,
                                 source.text, _re.IGNORECASE) is not None
    for start in starts:
        hits = _span_hedge_hits(source_tokens, start)
        if hits:
            window = source_tokens[max(0, start - _SPAN_HEDGE_LOOKBACK):start]
            where = (" (they belong to the text before this sentence: the window "
                     "does not stop at a sentence boundary)") if starts_sentence else ""
            out.append((SUPPORT_VERBATIM_HEDGE_WORD,
                        f'the {len(window)} words just before it in the source '
                        f'("… {" ".join(window)}") include {_quoted_words(hits)}, which '
                        f'the gate reads as a denial, hedge or attribution word{where}'))
            continue
        if _span_under_nonfactive_complement(source_tokens, start):
            cursor = start
            while cursor > 0 and source_tokens[cursor - 1] in _SPAN_LEADING_DETERMINERS:
                cursor -= 1
            lead = source_tokens[max(0, cursor - 6):cursor]
            out.append((SUPPORT_VERBATIM_NONFACTIVE,
                        f'it follows "{" ".join(lead)}", a "that" clause whose verb '
                        f'does not assert it (only verbs like shown, found or '
                        f'confirmed do, and none may be negated)'))
            continue
        if unit_reasons_done:
            continue
        unit_reasons_done = True
        if contexts is None:
            contexts = _source_unit_contexts(source.text)
        for ctx in contexts:
            toks = list(ctx.tokens)
            unit_starts = [i for i in range(len(toks) - width + 1)
                           if toks[i:i + width] == claim_tokens]
            if not unit_starts:
                continue
            rules = [_unit_denial_reason(ctx, i) for i in unit_starts]
            if all(r is not None for r in rules):
                rule = rules[0]
                if rule == DENIAL_CONTEXT:
                    rule = (DENIAL_HEADING if ctx.heading_denied and not ctx.paragraph_denied
                            else DENIAL_PARAGRAPH)
                out.append((SUPPORT_VERBATIM_DENIED[rule],
                            f'{_DENIAL_RULE_TEXT[rule]}: '
                            f'{_denial_trigger(rule, ctx, unit_starts[0], source.text)}'))
                continue
            if not _negation_polarity_matches(claim_tokens, toks):
                claim_neg = _negation_bigrams(claim_tokens)
                unit_neg = _negation_bigrams(toks)
                extra = [" ".join(p).strip() for p in sorted(unit_neg - claim_neg)]
                missing = [" ".join(p).strip() for p in sorted(claim_neg - unit_neg)]
                parts = []
                if extra:
                    parts.append(f"the source sentence also says {_quoted_words(extra)}, "
                                 f"a negation this claim does not carry")
                if missing:
                    parts.append(f"this claim says {_quoted_words(missing)}, a "
                                 f"negation the source sentence does not carry")
                out.append((SUPPORT_VERBATIM_POLARITY,
                            "; ".join(parts) + f' (source sentence: "{_quote(" ".join(toks))}"),'
                            " and the gate requires the claim and its source sentence"
                            " to negate exactly the same words"))
                continue
            if _negated_claim_is_limited(claim_tokens, toks):
                out.append((SUPPORT_VERBATIM_LIMITED,
                            f'in the source the negation continues with a limiting word '
                            f'("{_quote(" ".join(toks))}") and the claim stops before it, '
                            f'stating the negative without its limit'))
    return out


def verbatim_refusal(claim: Claim, sources: list[RetrievedSource]) -> VerbatimRefusal | None:
    """Why the claim's verbatim occurrences in *sources* (the CERTIFYING cited
    sources) did not ground it, or None when there is none to explain.

    DISPLAY ONLY. Call it for a claim whose verdict is already UNGROUNDED; it
    decides nothing (see the block comment above). Pure.
    """
    claim_tokens = _tokenize(_strip_citations(claim.text))
    if not claim_tokens:
        return None
    found: list[tuple[str, str, str]] = []
    for source in sources:
        for code, reason in _occurrence_refusal(claim_tokens, source):
            found.append((source.source_id, code, reason))
    split_note = ""
    if claim.split_from and claim.split_from.strip() != claim.text.strip():
        split_note = (f' This claim is one piece of your sentence '
                      f'"{_quote(claim.split_from, 200)}", split at "and" or ";"; '
                      f'the piece was checked on its own.')
    if not found:
        if not split_note:
            return None
        return VerbatimRefusal(code="", text=split_note.strip())
    shown = found[:2]
    reasons = " Also: ".join(
        f"Found verbatim in {sid}, but {reason}, so the match does not count."
        for sid, _, reason in shown)
    more = (f" {len(found) - 2} further verbatim "
            f"{_plural(len(found) - 2, 'occurrence was', 'occurrences were')} "
            f"refused too.") if len(found) > 2 else ""
    return VerbatimRefusal(
        code=shown[0][1],
        text=(f"{reasons}{more}{split_note} Copying the sentence again will not "
              f"change this: the refusal comes from the source's own wording."))


# Display only: neither figure reader recognizes the spelling "per cent".
_UNREAD_PERCENT_RE = _re.compile(r"\s*per\s+cent\b", _re.IGNORECASE)


def unread_unit_note(claim: Claim) -> str:
    """A sentence naming every claim figure followed by "per cent"
    that the claim-side reader takes as a plain number, or "". Display only;
    call it for a claim already refused UNVERIFIED_NUMBER. Pure."""
    text = _CITATION_RE.sub("", _nfkc(claim.text))
    hits: list[str] = []
    cursor = 0
    for token in claim.numeric_tokens:
        pos = text.find(token, cursor)
        if pos == -1:
            continue
        cursor = pos + len(token)
        parsed = _parse_numeric_token(token)
        if parsed is not None and parsed[1] == "absolute" and \
                _UNREAD_PERCENT_RE.match(text, cursor):
            hits.append(token)
    if not hits:
        return ""
    figs = _quoted_words(hits)
    return (f" In this claim {figs} {_plural(len(hits), 'is', 'are')} followed by "
            f"\"per cent\", which the figure readers do not recognize as a percentage unit.")


# ======================================================================
# THE SCOPE STATEMENT (J-73, 2026-10-03). Every report carries it.
#
# WHY IT IS IN THE PRODUCT AND NOT IN THE README. Ding et al. (AAAI 2025)
# measured that user trust RISES when output carries citations **even when the
# citations are random**, and falls only when users actually check them. So a
# PASS verdict buys unearned trust by default, and a disclosure the reader never
# opens does not spend it back. Magesh et al. (Stanford, JELS) is what happens
# to an unqualified claim: it quotes a vendor's "100% hallucination-free linked
# legal citations" beside a measured 17-33% hallucination rate.
#
# WHAT IT MUST NOT SAY. "this session" is a claim about SCOPE, and the gate can
# only make it when --session-id was passed (J-56: evidence_basis once said
# "NEVER RETRIEVED this session" about a store it had no session information
# for). So there are two variants and the caller's scoping decides which. The
# unscoped one is the weaker, truthful statement.
#
# Deliberately NOT the word "verified" and NOT "grounded" unqualified, anywhere.
_SCOPE_SESSION = (
    "PASS means every claim in this draft is traceable to text in a source "
    "retrieved this session; it does not mean the source agrees with the "
    "claim, and a source that denies or hedges a claim can still satisfy this "
    "check."
)
_SCOPE_STORE = (
    "PASS means every claim in this draft is traceable to text in a source "
    "present in the evidence store supplied to this run; it does not mean the "
    "source agrees with the claim, and a source that denies or hedges a claim "
    "can still satisfy this check. Session scope is NOT asserted: pass "
    "--session-id to require that the sources were retrieved this session."
)


def scope_statement(session_scoped: bool) -> str:
    """Return the scope statement matching what this run can actually claim.

    Pure. `session_scoped` is True only when the caller passed --session-id,
    which is the only circumstance under which the gate knows the store belongs
    to one session.
    """
    return _SCOPE_SESSION if session_scoped else _SCOPE_STORE


# ---------------------------------------------------------------------------
# R3 — compose before grounding (RED-TEAM-R45 F3, F7, F8; OVN-1122-C1)
# ---------------------------------------------------------------------------
#
# A fragment with no predicate — a bare name, a bare figure — asserts nothing
# by itself. It used to ground by being MENTIONED in its cited source, while
# the draft's own structure supplied the predicate the reader actually reads,
# unchecked:
#
#     ## Criminals                      the reader reads
#     - Alder Haulage [S1]              "Criminals: Alder Haulage"
#
#     The council fined the following firms for fraud in 2024 [S2]:
#     - Alder Haulage [S1]              "...fined ... for fraud: Alder Haulage"
#
#     - Alder Haulage [S1]
#       12 million dollars [S1]         "Alder Haulage: 12 million dollars"
#
# S1 said only "Alder Haulage delivers cargo" (and, for the figure, that a
# DIFFERENT firm earned it), and all three certified PASS 100.0. The rule
# below grounds the claim the reader reads: a predicate-free fragment is
# composed with the structure that supplies its predicate (the heading, the
# lead-in, the list parent, the item it continues) and the COMPOSITION must
# ground under the ordinary `ground()` path against the FRAGMENT's own
# citations. A fragment with no such structure is never GROUNDED alone.
#
# REFUSAL ONLY. `score_report` applies the result solely to a verdict that is
# already in the numerator, turning it into UNGROUNDED; nothing here can move
# a claim toward GROUNDED. The rule keys on STRUCTURE (the fragment lacks a
# predicate; a preceding element supplies one), never on heading words or
# lengths.
#
# NOT COVERED — F2 (`## Myths` over a full, verbatim claim). The item has its
# own predicate, so nothing is missing for the heading to supply; the heading
# FLIPS the sense of a complete claim. Composing every headed item instead
# refuses every honest headed list whose heading is not source text, and
# separating "## Findings" from "## Myths" needs the meaning of the heading
# word, which is the author-controlled lexicon this rule may not key on.
# Tripwired strict-xfail in tests/test_moat_r3_compose_before_grounding.py.


def _is_list_item_text(text: str) -> bool:
    """True iff the claim text opens with a Markdown list marker. Pure."""
    return bool(_LIST_ITEM_RE.match(text))


def _structural_body(text: str) -> str:
    """The words of *text* without heading/list markers, citations or a
    trailing lead-in colon. Pure."""
    body = _strip_citations(text)
    heading = _NO_FINITE_VERB_RE.match(body)
    if heading:
        body = body[heading.end():]
    item = _LIST_ITEM_RE.match(body)
    if item:
        body = body[item.end():]
    return body.strip().rstrip(":").strip()


def _lacks_predicate(text: str) -> bool:
    """True iff *text* carries no detectable predicate: no auxiliary/copula/
    modal, and no verb-suffixed word in a position a finite verb can occupy.

    The error direction is the design: calling a real predicate missing only
    sends the claim through composition (a possible refusal, Error-A);
    calling a missing predicate present would let a bare name through. So the
    suffix test (`_VERB_SUFFIXES`) is NARROWED relative to `_has_finite_verb`:
    a suffixed word counts only when it is neither the first nor the last word.
    A declarative finite verb follows its subject, and the head of a bare noun
    phrase ends it — "12 million dollars", "other companies", "Haven Haulage"
    (a name ending in -en) are all predicate-free here, while "Alder Haulage
    delivers cargo" is not. Case is not consulted (the draft's author owns it).

    CEILING: lexical, not a parser. A name of three or more words with a
    suffixed INNER word ("Fenton Holdings Group", "Reading Borough Council")
    reads as predicate-bearing, so a bare mention of it is not composed and
    still grounds by mention. An irregular or phrase-final verb ("Revenue rose
    4%", "Prices fell") reads as predicate-free and is composed — refusal-side.
    Upgrade path: a deterministic POS tagger / dependency parse (offline,
    pinned), which is the same dependency R1/R2 need.

    Pure function.
    """
    words = [w for w in _re.findall(r"\w+", _expand_negation_contractions(
        _structural_body(text)).casefold())]
    if any(w in _AUXILIARIES for w in words):
        return False
    inner = words[1:-1]
    return not any(len(w) >= _VERB_SUFFIX_MIN_LEN
                   and any(w.endswith(s) for s in _VERB_SUFFIXES)
                   for w in inner)


def _is_whole_source_sentence(text: str, sources: Iterable[RetrievedSource]) -> bool:
    """True iff the words of *text* (markers and citations removed) are
    exactly the words of one whole sentence of one of *sources*.

    The narrowing that keeps R3 off honest prose (measured, OVN-1122-C1): a
    sentence whose verb the lexical test cannot see ("The council held a
    public meeting", "Revenue rose 4%") is still a complete statement when the
    SOURCE states exactly that as a sentence of its own. The property is read
    off the source, not the draft, so the draft's author cannot set it; a bare
    name or figure lifted out of a longer source sentence never satisfies it.

    CEILING: a source that itself carries a predicate-free line (its own
    heading, list item or caption, e.g. a line reading "Alder Haulage") makes a
    bare mention of that line exempt, and it then grounds by mention under any
    draft heading. Upgrade path: the R1 render step, which knows a source
    heading or list item from a source sentence and can refuse the exemption
    for non-sentence source blocks.

    Pure function.
    """
    words = _tokenize(_structural_body(text))
    if not words:
        return False
    for source in sources:
        for sentence in _split_sentences(source.text):
            # A source heading can be welded to the next sentence by the
            # splitter (same handling as `_e2_heading_asserts`).
            for line in sentence.split("\n"):
                if _tokenize(line) == words:
                    return True
    return False


def _predicate_supplier(claims: list[Claim], position: int) -> int | None:
    """Position of the claim that supplies the predicate for the fragment at
    *position*, or None when nothing precedes it.

    A list item is governed by the nearest preceding claim that is NOT a list
    item (its heading, its lead-in, or the paragraph that introduces the
    list); sibling items are skipped. Any other fragment is governed by the
    claim immediately before it (the item or sentence it continues, or the
    heading over it).

    CEILING: decompose() discards indentation, so nesting is invisible: a
    nested item composes with the outer list's governor, not its parent item,
    and a list item following an item's continuation paragraph composes with
    that paragraph. Both err toward composing with the wrong text, i.e. toward
    refusal. Upgrade path: carry line/indent spans through decompose (the R1
    render step) and compose along the real Markdown tree.

    Pure function.
    """
    list_item = _is_list_item_text(claims[position].text)
    for earlier in range(position - 1, -1, -1):
        # A claim with no word tokens ("---", "***", ".", "…", "—", an emoji)
        # supplies no predicate: it is TRANSPARENT and the search climbs past
        # it (D-147: `## Criminals / --- / - Alder Haulage [S1]` certified
        # PASS 100.0 because "---" was taken as the supplier and its empty
        # reading composed to the bare name). Nothing left -> None -> refused.
        if not _has_words(claims[earlier].text):
            continue
        if not list_item or not _is_list_item_text(claims[earlier].text):
            return earlier
    return None


def _has_words(text: str) -> bool:
    """True iff the structural body of *text* has at least one word token. Pure."""
    return bool(_tokenize(_structural_body(text)))


def _nearest_worded(claims: list[Claim], position: int) -> int | None:
    """Position of the nearest claim before *position* that has words. Pure."""
    return next((i for i in range(position - 1, -1, -1)
                 if _has_words(claims[i].text)), None)


_GFM_DELIMITER_ROW_RE = _re.compile(
    r"^\s{0,3}\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$")


# A line that opens a heading, a blockquote or a list item (any indent:
# fail-closed) starts its own block, so it is never a GFM table header or row
# (OVN-1128-M2b: `- Alder Haulage [S1] |` + `|---|` escaped R3 as a "table").
_GFM_BLOCK_START_RE = _re.compile(r"^\s*(?:#{1,6}(?:\s|$)|>)")
_LEADING_WS_RE = _re.compile(r"^\s*")


def _opens_non_table_block(line: str) -> bool:
    """True iff *line* opens a heading, blockquote or list item. Pure."""
    return bool(_GFM_BLOCK_START_RE.match(line) or _LIST_ITEM_RE.match(line))


def _gfm_cell_count(line: str) -> int:
    """Cells of a table line split on `|` after trimming outer pipes. Pure."""
    return len(line.strip().strip("|").split("|"))


def _paragraph_opens_in_list_or_quote(lines: list[str], i: int,
                                      in_fence: list[bool]) -> bool:
    """True iff the non-blank lines directly above line *i* (the paragraph a
    header line would continue) include a list item or blockquote line, so
    line *i* may be a lazy continuation inside that container. Climbing stops
    at a blank line, a heading or a fenced line. Pure."""
    for k in range(i - 1, -1, -1):
        line = lines[k]
        if not line.strip() or in_fence[k] or _MARKDOWN_HEADING_RE.match(line):
            return False
        if _opens_non_table_block(line):
            return True
    return False


def _is_gfm_table_start(lines: list[str], i: int, in_fence: list[bool]) -> bool:
    """True iff lines *i*, *i+1* are a GFM table header + delimiter row.

    Fail-closed beyond GFM (each refusal only keeps a line in R3 scope): the
    header must not open a heading/blockquote/list item, must not hold an
    escaped pipe (its real cell count differs from the naive split), must have
    the delimiter row's exact indentation (an indented header over an
    unindented delimiter is a list-item paragraph plus a lazy line, not a
    table), and must not continue a paragraph that opened in a list item or
    blockquote. Pure."""
    header, delimiter = lines[i], lines[i + 1]
    return (not in_fence[i] and not in_fence[i + 1]
            and "|" in header and "|" in delimiter
            and "\\|" not in header
            and not _opens_non_table_block(header)
            and not _opens_non_table_block(delimiter)
            and bool(_GFM_DELIMITER_ROW_RE.match(delimiter))
            and _LEADING_WS_RE.match(header).group()
            == _LEADING_WS_RE.match(delimiter).group()
            and _gfm_cell_count(header) == _gfm_cell_count(delimiter)
            and not _paragraph_opens_in_list_or_quote(lines, i, in_fence))


def _gfm_table_line_flags(lines: list[str]) -> list[bool]:
    """Per line: True iff it is a row of a GFM table the renderer would draw —
    a header line containing `|`, immediately followed by a delimiter row
    (`|---|---|`) with the same cell count (`_is_gfm_table_start`), then each
    following non-blank line containing `|` until a line that opens a heading,
    blockquote or list item. Lines inside a fenced code block are never table
    rows. A heading, blockquote or list-item line is never a header or row.

    CEILING: line-level GFM only; a table nested in a list item or blockquote
    (prefixed lines) is not recognised, so its cells fall INTO R3 scope
    (refusal-side), and a real table whose header holds an escaped pipe
    (`a \\| b | c`) or whose header and delimiter are indented differently is
    refused the exemption (refusal-side). A real table indented 0-3 spaces
    under a list item IS recognised and its cells are exempt (D-144 sibling).
    Upgrade path: the R1 render step's real table nodes.

    Pure function.
    """
    in_fence = [False] * len(lines)
    fence: str | None = None
    for i, line in enumerate(lines):
        match = _FENCE_RE.match(line)
        if fence is None and match:
            fence = match.group("fence")[0]
            in_fence[i] = True
        elif fence is not None:
            in_fence[i] = True
            if match and match.group("fence")[0] == fence:
                fence = None
    flags = [False] * len(lines)
    i = 0
    while i + 1 < len(lines):
        if _is_gfm_table_start(lines, i, in_fence):
            flags[i] = flags[i + 1] = True
            j = i + 2
            while j < len(lines) and not in_fence[j] and "|" in lines[j] \
                    and lines[j].strip() and not _opens_non_table_block(lines[j]):
                flags[j] = True
                j += 1
            i = j
            continue
        i += 1
    return flags


def gfm_table_cells(draft: str, claims: list[Claim]) -> frozenset[int]:
    """Indices of the claims that decompose() cut from a row of a real GFM
    table (`_gfm_table_line_flags`). Provenance by POSITION, not by text:
    claims are aligned to the draft's lines in order (a cursor that never
    moves backwards), so a list item that merely repeats a table row's text
    elsewhere in the draft is NOT a table cell, and a table inside an HTML
    comment or a code fence is no table at all (comments are stripped exactly
    as decompose() strips them; fences are excluded).

    A claim whose lines cannot be aligned is not a table cell — fail-closed:
    it stays in R3 scope.

    CEILING: table cells are OUT of R3's scope and keep exactly the pre-R3
    behaviour (D-144). The sibling defect stays open: a real cell such as
    "Yes [S1]" or "62 [S1]" grounds by MENTION of its value anywhere in the
    cited source, whatever row and column the reader reads it under, and an
    author can move an F3 list into a real table. Upgrade path: once
    decomposition keeps table structure (R1 render step), join each cell to
    its row label + column header and ground that reading.

    Pure function.
    """
    text = _nfkc(_strip_html_comments_outside_code(
        _scrub_citations_in_comments(draft)))
    lines = text.splitlines()
    flags = _gfm_table_line_flags(lines)
    cells: set[int] = set()
    cursor = 0
    for claim in claims:
        parts = [part.strip() for part in claim.text.splitlines() if part.strip()]
        if not parts:
            continue
        found = next((i for i in range(cursor, len(lines)) if parts[0] in lines[i]), None)
        if found is None:
            continue
        cursor = found
        span = range(found, min(found + len(parts), len(lines)))
        if len(span) == len(parts) and all(flags[i] and parts[k] in lines[i]
                                           for k, i in enumerate(span)):
            cells.add(claim.index)
    return frozenset(cells)


def _predicate_test_text(claim: Claim) -> str:
    """The text the predicate test reads: a conjunction-split piece is read as
    the sentence it was cut from ("...was held in the hall and lasted 28
    minutes", not "lasted 28 minutes", whose verb is first). Pure."""
    return claim.split_from or claim.text


def _r3_in_scope(claims: list[Claim], position: int,
                 table_cells: frozenset[int]) -> bool:
    """True iff the claim at *position* is a predicate-free cited fragment in a
    structure R3 composes: a LIST ITEM (governed by its heading / lead-in /
    list parent), or a CONTINUATION (a non-list claim right after a list
    item). Prose after a heading or a sentence, and table cells, are out of
    scope and keep the pre-R3 behaviour.

    CEILING: scope is the R45 family shapes (D-144), not every place a
    structure can supply a predicate. A bare figure in its own paragraph
    directly under a heading ("## Alder Haulage" / "12 million dollars [S1]")
    still grounds by mention. Upgrade path: the Markdown tree from the R1
    render step, composing along real parent links.

    Pure function.
    """
    claim = claims[position]
    if claim.kind == ClaimKind.NON_CLAIM or not claim.citations:
        return False
    if claim.index in table_cells \
            or not _lacks_predicate(_predicate_test_text(claim)):
        return False
    if _is_list_item_text(claim.text):
        return True
    previous = _nearest_worded(claims, position)
    return previous is not None and _is_list_item_text(claims[previous].text) \
        and claims[previous].index not in table_cells


def _reader_text(claims: list[Claim], position: int,
                 table_cells: frozenset[int]) -> str:
    """The words the reader reads at *position*: a predicate-free cited
    fragment is prefixed by its supplier's own reader text; anything else is
    its structural body. Citations are dropped (the caller re-attaches the
    fragment's own). Pure; recursion depth is bounded by *position*."""
    body = _structural_body(claims[position].text)
    claim = claims[position]
    if not _r3_in_scope(claims, position, table_cells):
        return body
    supplier = _predicate_supplier(claims, position)
    if supplier is None:
        return body
    return f"{_reader_text(claims, supplier, table_cells)} {body}".strip()


R3_NO_SUPPLIER = "no_structure_supplies_a_predicate"


# Invisible or blank characters an author can put beside a list marker: format
# (Cf), combining marks (Mn, e.g. U+034F, U+FE0F) and spaces (Zs); U+2800 (braille
# blank, a symbol) is added explicitly. Structural view only; refusal only.
_MARKER_GAP_CATEGORIES: frozenset[str] = frozenset({"Cf", "Mn", "Zs"})


def r3_uncomposed(
    claims: list[Claim],
    store: dict[str, RetrievedSource],
    table_cells: frozenset[int],
    self_source_ids: frozenset[str] = frozenset(),
    inferred_self_ids: frozenset[str] = frozenset(),
) -> dict[int, str]:
    """Claim index -> composed reading, for every predicate-free cited
    fragment whose composition does NOT ground (or, value `R3_NO_SUPPLIER`,
    that has no structure to compose with).

    The composition is ground()ed exactly as an authored claim would be,
    against the FRAGMENT's citations only (T1 is per-source; the lead-in's
    citation must not lend the fragment its source). A composition that
    classifies NON_CLAIM is scored as FACTUAL — an "I don't know" must not
    leave the denominator.

    Pure function — returns a new dict; mutates nothing.
    """
    refused: dict[int, str] = {}
    for position, claim in enumerate(claims):
        working_claims = claims
        if not _r3_in_scope(working_claims, position, table_cells):
            # Only add refusals for quoted or format-marked lists: never change
            # scope calculation for claims already handled by R3.
            # CEILING: lazy quote continuations lack this prefix; upgrade to
            # composing along a parsed Markdown tree.
            unquoted = _re.sub(r"^\s*(?:>\s*)+", "", claim.text)
            # Remove format characters only around the marker in this temporary
            # structural view. The authored claim is still the grounded text.
            start = len(unquoted) - len(unquoted.lstrip())
            marker_start = start
            while marker_start < len(unquoted) and unicodedata.category(unquoted[marker_start]) in _MARKER_GAP_CATEGORIES:
                marker_start += 1
            marker = _re.match(r"(?:[-*+\u2022]|\d+[.)])", unquoted[marker_start:])
            if marker:
                marker_end = marker_start + marker.end()
                end = marker_end
                while end < len(unquoted) and (unicodedata.category(unquoted[end]) in _MARKER_GAP_CATEGORIES
                                               or unquoted[end] == "\u2800"):
                    end += 1
                gap = " " if end > marker_end and not unquoted[end:end + 1].isspace() else ""
                unquoted = unquoted[:start] + unquoted[marker_start:marker_end] + gap + unquoted[end:]
            if unquoted == claim.text or not _is_list_item_text(unquoted):
                continue
            working_claims = list(claims)
            working_claims[position] = replace(claim, text=unquoted)
            if not _r3_in_scope(working_claims, position, table_cells):
                continue
        cited = [src for src in (resolve(c, store) for c in claim.citations)
                 if src is not None]
        if _is_whole_source_sentence(
                claim.text, _certifying_verbatim(cited, self_source_ids)):
            continue
        if _predicate_supplier(working_claims, position) is None:
            refused[claim.index] = R3_NO_SUPPLIER
            continue
        reading = _reader_text(working_claims, position, table_cells)
        composed = classify(Claim(
            index=claim.index,
            text=f"{reading} {' '.join(claim.citations)}",
            kind=ClaimKind.FACTUAL, citations=(), numeric_tokens=()))
        if composed.kind == ClaimKind.NON_CLAIM:
            composed = replace(composed, kind=ClaimKind.FACTUAL)
        verdict = ground(composed, store, _LEX_TAU_DEFAULT, self_source_ids,
                         inferred_self_ids)
        if verdict not in _NUMERATOR_VERDICTS:
            refused[claim.index] = reading
    return refused


def r3_refusal_note(reading: str) -> str:
    """The evidence-basis sentence for an R3 refusal. Display only. Pure."""
    if reading == R3_NO_SUPPLIER:
        return (" R3: this fragment has no predicate and nothing in the draft "
                "supplies one, so being mentioned in the source does not "
                "ground it.")
    return (f" R3: this fragment has no predicate of its own; the reader "
            f"reads it as {_quote(reading)}, and that composed reading is not "
            f"grounded in the fragment's cited source.")


def score_report(
    claims: list[Claim],
    store: dict[str, RetrievedSource],
    threshold: float = 90.0,
    lex_tau: float = _LEX_TAU_DEFAULT,
    session_id: str | None = None,
    self_source_ids: frozenset[str] = frozenset(),
    inferred_self_ids: frozenset[str] = frozenset(),
    uncomposed: Mapping[int, str] | None = None,
    hidden: Mapping[int, set[str]] | None = None,
) -> dict:
    """Compute the grounding SCORE, gate, and retained-violation appendix (spec §4.5).

    Denominator S = claims whose kind != NON_CLAIM. EVERY scored verdict stays in
    S — violations (UNGROUNDED, UNCITED, UNVERIFIED_*, UNGROUNDABLE) are NEVER
    removed from the denominator. That non-removal is the anti-gaming invariant:
    a fabricated-citation draft cannot shrink its own denominator to post a passing
    score.

    Numerator = claims in S whose verdict is GROUNDED or ABSENCE_SUPPORTED.

    grounding_score = 100.0 * numerator / |S|, rounded to 1 decimal for reporting
    (so 2/3 → 66.7).

    Gate (ADR-005 semantics — empty-appendix hard-cap):
      FAIL       if score < 60.0
      NEEDS_WORK if score < threshold OR retained_appendix is non-empty
                 OR any claim's verdict == UNVERIFIED_CITATION
      PASS       otherwise
    PASS therefore means "every scored claim is grounded", not "at least
    threshold% are". The score threshold is retained as a secondary bar; it is
    no longer sufficient on its own — a single retained violation-class verdict
    caps the gate at NEEDS_WORK regardless of score (ADR-005, accepted
    2026-07-12; closes the threshold-dilution vector, OI-MOAT-02/-006). The
    pre-existing UNVERIFIED_CITATION hard override is kept as defense in depth
    (it is subsumed by the appendix cap for scored claims). Neither override
    ever lifts a FAIL upward (FAIL is checked first).

    Empty-denominator edge (|S| == 0, i.e. all NON_CLAIM / no scored claims):
    MOAT-SAFE defense in depth — a report with zero verifiable claims CANNOT be
    certified trustworthy, so the gate is NEEDS_WORK (never PASS). grounding_score
    is reported as 100.0 (there are no failed claims), but the GATE — the
    certification signal — is NEEDS_WORK and the report carries "vacuous": true so
    callers can distinguish "nothing to verify" from a genuine low score. The CLI
    exits non-zero for any non-PASS gate, so a vacuous report never exits 0.

    Returns:
        {
          "grounding_score": float,           # rounded to 1 decimal
          "gate": str,                         # "FAIL" | "NEEDS_WORK" | "PASS"
          "scored_claims": int,                # |S|
          "vacuous": bool,                     # True iff scored_claims == 0
          "per_claim": [                       # ALL claims, in input order
              {"index": int, "text": str, "kind": str, "verdict": str,
               "evidence_basis": str}, ...
          ],
          "retained_appendix": [               # non-grounded SCORED claims only
              {"index": int, "text": str, "verdict": str,
               "evidence_basis": str}, ...
          ],
        }

    Verdict and kind are reported as their string values (Verdict/ClaimKind are
    str-enums; .value yields the plain string).

    Pure function — no LLM, no network, no random, no wall-clock; does not mutate
    *claims* or *store*.
    """
    if session_id is not None:
        assert_single_session(store, session_id)
    mixed_session = (session_id is not None and
                     any(source.session_id != session_id for source in store.values()))
    per_claim: list[dict] = []
    retained_appendix: list[dict] = []
    scored_count = 0
    numerator = 0
    has_unverified_citation = False

    for claim in claims:
        verdict = ground(claim, store, lex_tau, self_source_ids,
                         inferred_self_ids)
        foreign_citation = (session_id is not None and any(
            (source := resolve(citation, store)) is not None
            and source.session_id != session_id for citation in claim.citations))
        # J-38 scoped mode: two conjunctions on an existing YES. Only a verdict
        # already in the numerator is downgraded, so (a) nothing can move toward
        # PASS and (b) a claim refused for its own reason keeps that reason
        # instead of being relabelled "re-fetch it".
        session_refusal = (verdict in _NUMERATOR_VERDICTS
                           and claim.kind != ClaimKind.NON_CLAIM
                           and (foreign_citation
                                or (claim.kind == ClaimKind.ABSENCE and mixed_session)))
        if session_refusal and foreign_citation:
            verdict = Verdict.UNVERIFIED_CITATION
        elif session_refusal:
            verdict = Verdict.UNVERIFIED_ABSENCE
        # R3 (compose before grounding): refusal only — applied solely to a
        # verdict already in the numerator, so it can never lift a claim.
        r3_reading = (uncomposed or {}).get(claim.index)
        if (r3_reading is not None and claim.kind != ClaimKind.NON_CLAIM
                and verdict in _NUMERATOR_VERDICTS):
            verdict = Verdict.UNGROUNDED
        else:
            r3_reading = None
        hidden_refusal = (hidden or {}).get(claim.index, set())
        if hidden_refusal and verdict in _NUMERATOR_VERDICTS:
            verdict = Verdict.UNGROUNDED
        else:
            hidden_refusal = set()
        # REASONS-FOR-REFUSAL: the reason is computed only AFTER the verdict,
        # from the verdict, and is never fed back (display only).
        basis = evidence_basis(claim, store, self_source_ids)
        if session_refusal and foreign_citation:
            basis += (" A cited source was captured in a different session; "
                      "re-fetch it in this session or use --resume to resume its session.")
        elif session_refusal:
            basis += (" The store contains evidence captured in a different session, "
                      "so the absence basis cannot be scoped; use a fresh store for this session.")
        if r3_reading is not None:
            basis = basis + r3_refusal_note(r3_reading)
        if hidden_refusal:
            basis += " The reader cannot see: " + ", ".join(sorted(hidden_refusal)) + "."
        refusal: VerbatimRefusal | None = None
        if verdict == Verdict.UNGROUNDED and r3_reading is None:
            refusal = verbatim_refusal(claim, _certifying_verbatim(
                [src for src in (resolve(c, store) for c in claim.citations)
                 if src is not None and src.retrieval_status != "failed"],
                self_source_ids))
            if refusal is not None:
                basis = f"{basis} {refusal.text}"
        elif verdict == Verdict.UNVERIFIED_NUMBER:
            basis = basis + unread_unit_note(claim)
        entry = {
            "index": claim.index,
            "text": claim.text,
            "kind": claim.kind.value,
            "verdict": verdict.value,
            "evidence_basis": basis,
        }
        # ADR-007: the relational corroboration result is INFORMATION, not a
        # verdict. It is reported so a human can see what the two-source rule
        # would have said, and it is deliberately NOT consulted by `ground` —
        # pinned by an AST guard, because a diagnostic that creeps back into
        # the verdict path is how a demotion silently un-demotes itself.
        if claim.kind == ClaimKind.RELATIONAL:
            entry["relation_diagnostic"] = relational_diagnostic(claim, store)
        if claim.kind == ClaimKind.ABSENCE:
            # J-97: whether the searches WOULD have qualified. Display only —
            # no verdict path may read it (pinned by an AST guard).
            entry["absence_diagnostic"] = (
                "searches_would_qualify"
                if _absence_chain(claim, store, self_source_ids)
                is Verdict.ABSENCE_SUPPORTED
                else "searches_do_not_qualify")
        # J-74: emitted for EVERY claim, not gated on kind. A check gated on a
        # classifier branch is a check an author routes around by adding one
        # word — that was R14-01, and D-77 learned it the expensive way.
        # J-83 sibling (FMEA): the DIAGNOSTIC must not compare the draft to
        # itself either, or it reports "no hedge in the cited sentence" about
        # the draft's own prose. Passing a store without the self-sources is
        # safe here because this function only READS cited sources; it is not
        # the store-shrinking trap of D-54, which applies to check_absence's
        # two-argument path.
        entry["support_diagnostic"] = support_diagnostic(
            claim,
            {k: v for k, v in store.items() if k not in self_source_ids},
        )
        if entry["support_diagnostic"] == SUPPORT_NO_CITED_SOURCE:
            cited = [src for src in (resolve(c, store) for c in claim.citations)
                     if src is not None and src.text]
            if _excluded_as_draft(cited, self_source_ids) and \
                    not _certifying_verbatim(cited, self_source_ids):
                entry["support_diagnostic"] = SUPPORT_CITED_SOURCE_IS_DRAFT
        if refusal is not None and refusal.code:
            entry["support_diagnostic"] = refusal.code
        per_claim.append(entry)

        if verdict == Verdict.UNVERIFIED_CITATION:
            has_unverified_citation = True

        # NON_CLAIM is excluded from the denominator (and thus from scoring and
        # the retained appendix), but still appears in per_claim for transparency.
        if claim.kind == ClaimKind.NON_CLAIM:
            continue

        scored_count += 1
        if verdict in _NUMERATOR_VERDICTS:
            numerator += 1
        else:
            retained_appendix.append({
                "index": claim.index,
                "text": claim.text,
                "verdict": verdict.value,
                "evidence_basis": basis,
            })

    vacuous = scored_count == 0

    if vacuous:
        # No verifiable claims. Defense in depth: a zero-denominator report cannot
        # be certified — gate NEEDS_WORK (never PASS), independent of score.
        grounding_score = 100.0
        gate = "NEEDS_WORK"
    else:
        grounding_score = round(100.0 * numerator / scored_count, 1)
        if grounding_score < _FAIL_FLOOR:
            gate = "FAIL"
        elif (
            grounding_score < threshold
            or retained_appendix  # ADR-005: any retained violation blocks PASS
            or has_unverified_citation
        ):
            gate = "NEEDS_WORK"
        else:
            gate = "PASS"

    return {
        "grounding_score": grounding_score,
        "gate": gate,
        "scored_claims": scored_count,
        "vacuous": vacuous,
        "per_claim": per_claim,
        "retained_appendix": retained_appendix,
        # J-73: the report states its own scope. Additive and display-only —
        # nothing reads it back, and no verdict consults it.
        "scope": scope_statement(session_id is not None),
    }


# ---------------------------------------------------------------------------
# CLI entry point (Task 10)
# ---------------------------------------------------------------------------

def _refuse_input(message: str, exc: BaseException, *, debug: bool) -> None:
    """Print a legible refusal for a bad INPUT and exit 1. Never a verdict.

    J-50. `install.sh` routes a first-time user straight into the
    `--session-id ""` refusal against the demo store, whose records carry no
    session id. The refusal is CORRECT and its wording is good; it arrived
    behind a ten-line traceback from `<module>`, so a stranger's first thirty
    seconds with the tool looked like a crash rather than a decision the gate
    had made on purpose.

    Three deliberate constraints, because the tidy version of "don't show a
    traceback" is the silent fallback this codebase forbids:

    1. **The message is not softened and the exit code does not change.** The
       gate still refuses, still exits non-zero, and the original exception's
       own text is what gets printed. Legibility is a packaging change.
    2. **Only INPUT-reading failures route here** — the draft, the store, the
       session assertion. Everything downstream of them (classify, score,
       ground) is left unguarded on purpose: a traceback out of the verdict
       path is a BUG REPORT, and swallowing it would hide the one class of
       failure that most needs to be loud.
    3. **`--debug` re-raises the original exception** with its traceback
       intact, so nothing is lost — the detail moves, it does not disappear.
    """
    import sys as _sys_local

    if debug:
        raise exc
    print(f"REFUSED: {message}", file=_sys_local.stderr)
    _sys_local.exit(1)


def main() -> None:
    """CLI entry point for Agent-Assure ground_check.

    argparse interface:
      --draft PATH      Path to the draft text file (required).
      --store PATH      Path to the evidence JSONL store (required).
      --threshold FLOAT Grounding score threshold (default 90.0).
      --json            Print JSON report to stdout; skip writing YAML file.
      --session-id STR  Require cited evidence from this session; refuse
                        absence claims on mixed-session stores (J-38).
                        Omitted => no session enforcement.

    Exit codes:
      0  gate == "PASS"
      1  gate == "NEEDS_WORK" or "FAIL"
    """
    import argparse
    import sys as _sys
    import json as _json
    import yaml as _yaml

    parser = argparse.ArgumentParser(
        prog="ground_check",
        description="Agent-Assure: ground a draft against an evidence store.",
    )
    parser.add_argument("--draft", required=True, metavar="PATH",
                        help="Path to the draft text file.")
    parser.add_argument("--store", required=True, metavar="PATH",
                        help="Path to the evidence JSONL store.")
    parser.add_argument("--threshold", type=float, default=90.0, metavar="FLOAT",
                        help="Grounding score threshold (default 90.0).")
    parser.add_argument("--lex-tau", type=float, default=None,
                        metavar="FLOAT", dest="lex_tau",
                        help="RETIRED (ADR-006). T2 no longer decides any "
                             "verdict, so this value governs nothing. Passing "
                             "it is an error rather than a no-op: a flag that "
                             "silently does nothing is the silent-fallback "
                             "failure this codebase forbids.")
    parser.add_argument("--session-id", dest="session_id", default=None,
                        metavar="STR",
                        help="Require cited sources from this session; refuse absence "
                             "claims in mixed-session stores (J-38). "
                             "Omit for no enforcement.")
    parser.add_argument("--debug", action="store_true",
                        help="Re-raise input errors with their traceback "
                             "instead of printing a one-line refusal. The "
                             "refusal text is identical either way; this only "
                             "adds the Python detail.")
    parser.add_argument("--json", dest="json_mode", action="store_true",
                        help="Print JSON report to stdout; skip writing YAML file.")
    args = parser.parse_args()

    # Fail loud, never no-op. Before ADR-006 this flag moved the T2 operating
    # point; T2 now decides nothing, so honouring it would be a lie and
    # ignoring it would be a silent fallback. Both are worse than an error that
    # says what changed.
    if args.lex_tau is not None:
        parser.error(
            "--lex-tau is RETIRED (ADR-006, 2026-09-02). T2 was demoted from "
            "sufficient-for-GROUNDED, so no verdict depends on a lexical "
            "threshold and this value would change nothing. Re-run without it. "
            "Paraphrase recovery is the T3/NLI tier's job (ADR-004)."
        )

    # Pipeline: read → decompose → classify → score_report
    #
    # J-50: each of the three INPUT steps below is guarded individually and
    # catches only (OSError, ValueError) — never Exception, and never as one
    # blanket try around the pipeline. The guard ends at the last input step;
    # everything after it is unguarded, so a defect in the verdict path still
    # surfaces as a traceback.
    try:
        with open(args.draft, encoding="utf-8") as fh:
            draft_text = fh.read()
    except OSError as exc:
        _refuse_input(
            f"the draft {args.draft!r} could not be read: {exc.strerror}. "
            "Pass --draft with a path to the file you want checked.",
            exc, debug=args.debug)

    try:
        store = load_store(args.store)
    except FileNotFoundError as exc:
        # load_store authors this message itself, and it already names the
        # hook, says why the store may not exist yet, and points at the
        # shipped demo store. Wrapping it would make it worse.
        _refuse_input(str(exc), exc, debug=args.debug)
    except OSError as exc:
        _refuse_input(
            f"the evidence store {args.store!r} could not be read: "
            f"{exc.strerror}.",
            exc, debug=args.debug)
    except ValueError as exc:
        _refuse_input(
            f"the evidence store {args.store!r} is not usable as audit "
            f"evidence: {exc}",
            exc, debug=args.debug)

    # CEILING: the unscoped CLI still certifies cross-session citations.
    # Upgrade: require --session-id once every caller passes it.
    if args.session_id is not None:
        try:
            assert_single_session(store, args.session_id)
        except ValueError as exc:
            _refuse_input(str(exc), exc, debug=args.debug)
    claims = [classify(c) for c in decompose(draft_text)]
    # Only promote existing NON_CLAIM headings; leave all other claims intact.
    e2_cache: dict = {}
    for i, claim in enumerate(claims):
        match = _NO_FINITE_VERB_RE.match(claim.text)
        setext = _re.fullmatch(r"([^\n]+)\n {0,3}(?:=+|-+)\s*", claim.text)
        body = claim.text[match.end():] if match else (setext.group(1) if setext else None)
        if (claim.kind == ClaimKind.NON_CLAIM and not claim.citations and body is not None
                and _e2_heading_asserts(body, store.values(), e2_cache)):
            claims[i] = Claim(index=claim.index, text=claim.text, kind=ClaimKind.FACTUAL,
                              citations=claim.citations, numeric_tokens=claim.numeric_tokens,
                              split_from=claim.split_from)
    self_ids = _self_source_ids(args.draft, draft_text, store)
    # Inferred-only: near-copy matches that no identity test also made.
    inferred_ids = (_near_copy_source_ids(draft_text, store)
                    - _self_source_ids_by_identity(args.draft, draft_text, store))
    report = score_report(
        claims, store, threshold=args.threshold,
        session_id=args.session_id,
        self_source_ids=self_ids,
        inferred_self_ids=inferred_ids,
        hidden=hidden_claim_words(draft_text, claims),
        uncomposed=r3_uncomposed(claims, store, gfm_table_cells(draft_text, claims),
                                 self_ids, inferred_ids),
    )

    gate: str = report["gate"]

    if args.json_mode:
        # Print JSON to stdout; sort_keys for determinism.
        print(_json.dumps(report, sort_keys=True))
    else:
        # Write grounding-report.yaml to CWD.
        with open("grounding-report.yaml", "w", encoding="utf-8") as fh:
            _yaml.safe_dump(report, fh, sort_keys=True, allow_unicode=True)
        # One-line human summary to stdout, PLUS the scope statement (J-73).
        # The human path is the one a person actually reads, so the disclosure
        # has to be here and not only in the file. Printed on every verdict,
        # not just PASS: a reader deciding whether to trust a FAIL needs to
        # know what the check does and does not cover just as much.
        print(f"gate={gate} grounding_score={report['grounding_score']}")
        print(report["scope"])

    _sys.exit(0 if gate == "PASS" else 1)


if __name__ == "__main__":
    main()
