"""Outline titles and typeset headings need not use the same notation.

A PDF outline carries the chapter title in its own style — often just the
number (``2. Grundlagen der Prüftechnik``) while the body heading repeats the
language's label word (``Kapitel 2. Grundlagen der Prüftechnik``) and may wrap
onto three lines.  Matching only stripped the English ``Chapter N`` prefix,
so every such chapter failed to anchor and the previous range swallowed it.

The matcher must not grow one prefix per language: it compares the title
text and (when both sides carry one) the ordinal, with one leading label
word stripped from either side.  Synthetic fixture (no source-book text).
"""

from __future__ import annotations

import pytest

from book_to_skill.utils import chapter_line_ranges

_LINES = [
    "Vorwort",                                        # 1
    "Ein Vorwort über Prüfstände.",                   # 2
    "Kapitel 1. Aufbau und Betrieb eines Prüfstands", # 3
    "für verteilte Systeme mit",                      # 4
    "Messreihen",                                     # 5
    "Dieses Kapitel beginnt mit einem Überblick.",    # 6
    "Kapitel 2. Grundlagen der Prüftechnik",          # 7
    "Text von Kapitel zwei.",                         # 8
    "Kapitel 3. Messverfahren im Überblick",          # 9
    "Text von Kapitel drei.",                         # 10
    "Epilog",                                         # 11
    "Schluss.",                                       # 12
]

_TITLES = [
    "Vorwort",
    "1. Aufbau und Betrieb eines Prüfstands für verteilte Systeme mit Messreihen",
    "2. Grundlagen der Prüftechnik",
    "3. Messverfahren im Überblick",
    "Epilog",
]


def test_outline_number_anchors_a_german_body_heading():
    ranges = chapter_line_ranges("\n".join(_LINES), _TITLES)
    starts = {entry["title"]: entry["start_line"] for entry in ranges}
    assert starts == {
        _TITLES[0]: 1,
        _TITLES[1]: 3,
        _TITLES[2]: 7,
        _TITLES[3]: 9,
        _TITLES[4]: 11,
    }


def test_wrapped_three_line_heading_matches_the_outline_title():
    ranges = chapter_line_ranges("\n".join(_LINES), [_TITLES[1], _TITLES[2]])
    by_title = {entry["title"]: entry for entry in ranges}
    assert by_title[_TITLES[1]]["start_line"] == 3
    # the wrapped title must not let chapter 1 swallow chapter 2
    assert by_title[_TITLES[1]]["end_line"] < 7
    assert by_title[_TITLES[2]]["start_line"] == 7


@pytest.mark.parametrize(
    "outline_title, line",
    [
        ("4. Testing things", "Chapter 4. Testing things"),
        ("Chapter 4. Testing things", "Kapitel 4. Testing things"),
        ("Chapitre 4 Testing things", "Chapitre 4. Testing things"),
        ("Capítulo 4. Probando cosas", "CAPÍTULO 4 — PROBANDO COSAS"),
        ("Hoofdstuk 4. Testen", "Hoofdstuk 4 Testen"),
        ("Kapitel 4: Testen", "4. Testen"),
        # a Roman numeral is the same ordinal in either notation
        ("Chapter IV. Testing things", "Kapitel IV. Testing things"),
        ("IV. Testing things", "Kapitel IV. Testing things"),
    ],
)
def test_label_word_punctuation_and_numeral_notation_do_not_matter(outline_title, line):
    text = "\n".join([line, "body text of that chapter"])
    ranges = chapter_line_ranges(text, [outline_title])
    assert [entry["start_line"] for entry in ranges] == [1]


def test_a_different_number_is_not_a_match():
    # same title text, different ordinal: must not anchor the wrong chapter
    text = "\n".join(["Kapitel 3. Grundlagen der Prüftechnik", "body"])
    assert chapter_line_ranges(text, ["2. Grundlagen der Prüftechnik"]) == []


def test_a_missing_chapter_is_reported_and_does_not_swallow_the_next_one():
    lines = [
        "Kapitel 1. Erstes Kapitel",        # 1
        "Inhalt von Kapitel eins.",         # 2
        "Kapitel 3. Drittes Kapitel",       # 3
        "Inhalt von Kapitel drei.",         # 4
    ]
    titles = ["1. Erstes Kapitel", "2. Fehlt im Text", "3. Drittes Kapitel"]
    ranges = chapter_line_ranges("\n".join(lines), titles)
    by_title = {entry["title"]: entry for entry in ranges}
    assert set(by_title) == {"1. Erstes Kapitel", "3. Drittes Kapitel"}
    assert by_title["1. Erstes Kapitel"]["end_line"] == 2
    assert by_title["3. Drittes Kapitel"]["start_line"] == 3


def test_outline_titles_that_are_not_in_the_text_give_no_range():
    text = "\n".join(["Ein beliebiger Absatz.", "Noch ein Absatz."])
    assert chapter_line_ranges(text, ["1. Etwas anderes", "2. Noch etwas anderes"]) == []


def test_toc_leader_rows_are_still_not_chapter_starts():
    text = "\n".join(
        [
            "Kapitel 2. Grundlagen der Prüftechnik ........ 45",
            "Inhalt.",
            "Kapitel 2. Grundlagen der Prüftechnik",
            "Echter Kapitelanfang.",
        ]
    )
    ranges = chapter_line_ranges(text, ["2. Grundlagen der Prüftechnik"])
    assert [entry["start_line"] for entry in ranges] == [3]


def test_english_marker_title_still_works_after_the_change():
    # regression guard for the older "CHAPTER N" + title-on-next-line shape
    lines = ["CHAPTER 1", "Alpha", "body one", "CHAPTER 2", "Beta", "body two"]
    ranges = chapter_line_ranges("\n".join(lines), ["Chapter 1. Alpha", "Chapter 2. Beta"])
    starts = {entry["title"]: entry["start_line"] for entry in ranges}
    assert starts == {"Chapter 1. Alpha": 1, "Chapter 2. Beta": 4}
