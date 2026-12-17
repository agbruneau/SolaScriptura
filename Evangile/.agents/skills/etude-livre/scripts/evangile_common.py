#!/usr/bin/env python3
"""Constantes canoniques et utilitaires partagés par les scripts d'Evangile/.

Centralise :
  - la table canonique des 66 livres de la Bible (BOOKS_TABLE) et des 27 livres du NT (NT_BOOKS) ;
  - les comptes canoniques NEG79 de versets par chapitre pour les 260 chapitres du NT ;
  - le formatage grammatical français (preposition_de) et les codes de sermons GTY ;
  - l'écriture atomique UTF-8 sans BOM en fins de ligne LF (atomic_write_text / atomic_write_bytes) ;
  - la détection des mots à script mixte latin/grec.
"""

from __future__ import annotations

import os
import re
import tempfile
import time
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Any


BOOKS_TABLE: list[dict[str, Any]] = [
    {"num": 1, "name": "Genèse", "slug": "Genese", "usfm": "GEN", "bh": "genesis", "sbl": "", "mob": "gen", "chapters": 50},
    {"num": 2, "name": "Exode", "slug": "Exode", "usfm": "EXO", "bh": "exodus", "sbl": "", "mob": "exo", "chapters": 40},
    {"num": 3, "name": "Lévitique", "slug": "Levitique", "usfm": "LEV", "bh": "leviticus", "sbl": "", "mob": "lev", "chapters": 27},
    {"num": 4, "name": "Nombres", "slug": "Nombres", "usfm": "NUM", "bh": "numbers", "sbl": "", "mob": "num", "chapters": 36},
    {"num": 5, "name": "Deutéronome", "slug": "Deuteronome", "usfm": "DEU", "bh": "deuteronomy", "sbl": "", "mob": "deu", "chapters": 34},
    {"num": 6, "name": "Josué", "slug": "Josue", "usfm": "JOS", "bh": "joshua", "sbl": "", "mob": "jos", "chapters": 24},
    {"num": 7, "name": "Juges", "slug": "Juges", "usfm": "JDG", "bh": "judges", "sbl": "", "mob": "jdg", "chapters": 21},
    {"num": 8, "name": "Ruth", "slug": "Ruth", "usfm": "RUT", "bh": "ruth", "sbl": "", "mob": "rut", "chapters": 4},
    {"num": 9, "name": "1 Samuel", "slug": "1-Samuel", "usfm": "1SA", "bh": "1_samuel", "sbl": "", "mob": "1sa", "chapters": 31},
    {"num": 10, "name": "2 Samuel", "slug": "2-Samuel", "usfm": "2SA", "bh": "2_samuel", "sbl": "", "mob": "2sa", "chapters": 24},
    {"num": 11, "name": "1 Rois", "slug": "1-Rois", "usfm": "1KI", "bh": "1_kings", "sbl": "", "mob": "1ki", "chapters": 22},
    {"num": 12, "name": "2 Rois", "slug": "2-Rois", "usfm": "2KI", "bh": "2_kings", "sbl": "", "mob": "2ki", "chapters": 25},
    {"num": 13, "name": "1 Chroniques", "slug": "1-Chroniques", "usfm": "1CH", "bh": "1_chronicles", "sbl": "", "mob": "1ch", "chapters": 29},
    {"num": 14, "name": "2 Chroniques", "slug": "2-Chroniques", "usfm": "2CH", "bh": "2_chronicles", "sbl": "", "mob": "2ch", "chapters": 36},
    {"num": 15, "name": "Esdras", "slug": "Esdras", "usfm": "EZR", "bh": "ezra", "sbl": "", "mob": "ezr", "chapters": 10},
    {"num": 16, "name": "Néhémie", "slug": "Nehemie", "usfm": "NEH", "bh": "nehemiah", "sbl": "", "mob": "neh", "chapters": 13},
    {"num": 17, "name": "Esther", "slug": "Esther", "usfm": "EST", "bh": "esther", "sbl": "", "mob": "est", "chapters": 10},
    {"num": 18, "name": "Job", "slug": "Job", "usfm": "JOB", "bh": "job", "sbl": "", "mob": "job", "chapters": 42},
    {"num": 19, "name": "Psaumes", "slug": "Psaumes", "usfm": "PSA", "bh": "psalms", "sbl": "", "mob": "psa", "chapters": 150},
    {"num": 20, "name": "Proverbes", "slug": "Proverbes", "usfm": "PRO", "bh": "proverbs", "sbl": "", "mob": "pro", "chapters": 31},
    {"num": 21, "name": "Ecclésiaste", "slug": "Ecclesiaste", "usfm": "ECC", "bh": "ecclesiastes", "sbl": "", "mob": "ecc", "chapters": 12},
    {"num": 22, "name": "Cantique des Cantiques", "slug": "Cantique-des-Cantiques", "usfm": "SNG", "bh": "songs", "sbl": "", "mob": "sng", "chapters": 8},
    {"num": 23, "name": "Ésaïe", "slug": "Esaie", "usfm": "ISA", "bh": "isaiah", "sbl": "", "mob": "isa", "chapters": 66},
    {"num": 24, "name": "Jérémie", "slug": "Jeremie", "usfm": "JER", "bh": "jeremiah", "sbl": "", "mob": "jer", "chapters": 52},
    {"num": 25, "name": "Lamentations", "slug": "Lamentations", "usfm": "LAM", "bh": "lamentations", "sbl": "", "mob": "lam", "chapters": 5},
    {"num": 26, "name": "Ézéchiel", "slug": "Ezechiel", "usfm": "EZK", "bh": "ezekiel", "sbl": "", "mob": "eze", "chapters": 48},
    {"num": 27, "name": "Daniel", "slug": "Daniel", "usfm": "DAN", "bh": "daniel", "sbl": "", "mob": "dan", "chapters": 12},
    {"num": 28, "name": "Osée", "slug": "Osee", "usfm": "HOS", "bh": "hosea", "sbl": "", "mob": "hos", "chapters": 14},
    {"num": 29, "name": "Joël", "slug": "Joel", "usfm": "JOL", "bh": "joel", "sbl": "", "mob": "joe", "chapters": 3},
    {"num": 30, "name": "Amos", "slug": "Amos", "usfm": "AMO", "bh": "amos", "sbl": "", "mob": "amo", "chapters": 9},
    {"num": 31, "name": "Abdias", "slug": "Abdias", "usfm": "OBA", "bh": "obadiah", "sbl": "", "mob": "oba", "chapters": 1},
    {"num": 32, "name": "Jonas", "slug": "Jonas", "usfm": "JON", "bh": "jonah", "sbl": "", "mob": "jon", "chapters": 4},
    {"num": 33, "name": "Michée", "slug": "Michee", "usfm": "MIC", "bh": "micah", "sbl": "", "mob": "mic", "chapters": 7},
    {"num": 34, "name": "Nahum", "slug": "Nahum", "usfm": "NAM", "bh": "nahum", "sbl": "", "mob": "nah", "chapters": 3},
    {"num": 35, "name": "Habacuc", "slug": "Habacuc", "usfm": "HAB", "bh": "habakkuk", "sbl": "", "mob": "hab", "chapters": 3},
    {"num": 36, "name": "Sophonie", "slug": "Sophonie", "usfm": "ZEP", "bh": "zephaniah", "sbl": "", "mob": "zep", "chapters": 3},
    {"num": 37, "name": "Aggée", "slug": "Aggee", "usfm": "HAG", "bh": "haggai", "sbl": "", "mob": "hag", "chapters": 2},
    {"num": 38, "name": "Zacharie", "slug": "Zacharie", "usfm": "ZEC", "bh": "zechariah", "sbl": "", "mob": "zec", "chapters": 14},
    {"num": 39, "name": "Malachie", "slug": "Malachie", "usfm": "MAL", "bh": "malachi", "sbl": "", "mob": "mal", "chapters": 4},
    {"num": 40, "name": "Matthieu", "slug": "Matthieu", "usfm": "MAT", "bh": "matthew", "sbl": "Matt", "mob": "mat", "chapters": 28},
    {"num": 41, "name": "Marc", "slug": "Marc", "usfm": "MRK", "bh": "mark", "sbl": "Mark", "mob": "mar", "chapters": 16},
    {"num": 42, "name": "Luc", "slug": "Luc", "usfm": "LUK", "bh": "luke", "sbl": "Luke", "mob": "luk", "chapters": 24},
    {"num": 43, "name": "Jean", "slug": "Jean", "usfm": "JHN", "bh": "john", "sbl": "John", "mob": "joh", "chapters": 21},
    {"num": 44, "name": "Actes", "slug": "Actes", "usfm": "ACT", "bh": "acts", "sbl": "Acts", "mob": "act", "chapters": 28},
    {"num": 45, "name": "Romains", "slug": "Romains", "usfm": "ROM", "bh": "romans", "sbl": "Rom", "mob": "rom", "chapters": 16},
    {"num": 46, "name": "1 Corinthiens", "slug": "1-Corinthiens", "usfm": "1CO", "bh": "1_corinthians", "sbl": "1Cor", "mob": "1co", "chapters": 16},
    {"num": 47, "name": "2 Corinthiens", "slug": "2-Corinthiens", "usfm": "2CO", "bh": "2_corinthians", "sbl": "2Cor", "mob": "2co", "chapters": 13},
    {"num": 48, "name": "Galates", "slug": "Galates", "usfm": "GAL", "bh": "galatians", "sbl": "Gal", "mob": "gal", "chapters": 6},
    {"num": 49, "name": "Éphésiens", "slug": "Ephesiens", "usfm": "EPH", "bh": "ephesians", "sbl": "Eph", "mob": "eph", "chapters": 6},
    {"num": 50, "name": "Philippiens", "slug": "Philippiens", "usfm": "PHP", "bh": "philippians", "sbl": "Phil", "mob": "phi", "chapters": 4},
    {"num": 51, "name": "Colossiens", "slug": "Colossiens", "usfm": "COL", "bh": "colossians", "sbl": "Col", "mob": "col", "chapters": 4},
    {"num": 52, "name": "1 Thessaloniciens", "slug": "1-Thessaloniciens", "usfm": "1TH", "bh": "1_thessalonians", "sbl": "1Thess", "mob": "1th", "chapters": 5},
    {"num": 53, "name": "2 Thessaloniciens", "slug": "2-Thessaloniciens", "usfm": "2TH", "bh": "2_thessalonians", "sbl": "2Thess", "mob": "2th", "chapters": 3},
    {"num": 54, "name": "1 Timothée", "slug": "1-Timothee", "usfm": "1TI", "bh": "1_timothy", "sbl": "1Tim", "mob": "1ti", "chapters": 6},
    {"num": 55, "name": "2 Timothée", "slug": "2-Timothee", "usfm": "2TI", "bh": "2_timothy", "sbl": "2Tim", "mob": "2ti", "chapters": 4},
    {"num": 56, "name": "Tite", "slug": "Tite", "usfm": "TIT", "bh": "titus", "sbl": "Titus", "mob": "tit", "chapters": 3},
    {"num": 57, "name": "Philémon", "slug": "Philemon", "usfm": "PHM", "bh": "philemon", "sbl": "Phlm", "mob": "phm", "chapters": 1},
    {"num": 58, "name": "Hébreux", "slug": "Hebreux", "usfm": "HEB", "bh": "hebrews", "sbl": "Heb", "mob": "heb", "chapters": 13},
    {"num": 59, "name": "Jacques", "slug": "Jacques", "usfm": "JAS", "bh": "james", "sbl": "Jas", "mob": "jas", "chapters": 5},
    {"num": 60, "name": "1 Pierre", "slug": "1-Pierre", "usfm": "1PE", "bh": "1_peter", "sbl": "1Pet", "mob": "1pe", "chapters": 5},
    {"num": 61, "name": "2 Pierre", "slug": "2-Pierre", "usfm": "2PE", "bh": "2_peter", "sbl": "2Pet", "mob": "2pe", "chapters": 3},
    {"num": 62, "name": "1 Jean", "slug": "1-Jean", "usfm": "1JN", "bh": "1_john", "sbl": "1John", "mob": "1jn", "chapters": 5},
    {"num": 63, "name": "2 Jean", "slug": "2-Jean", "usfm": "2JN", "bh": "2_john", "sbl": "2John", "mob": "2jn", "chapters": 1},
    {"num": 64, "name": "3 Jean", "slug": "3-Jean", "usfm": "3JN", "bh": "3_john", "sbl": "3John", "mob": "3jn", "chapters": 1},
    {"num": 65, "name": "Jude", "slug": "Jude", "usfm": "JUD", "bh": "jude", "sbl": "Jude", "mob": "jde", "chapters": 1},
    {"num": 66, "name": "Apocalypse", "slug": "Apocalypse", "usfm": "REV", "bh": "revelation", "sbl": "Rev", "mob": "rev", "chapters": 22},
]


NT_BOOKS: list[dict[str, Any]] = [
    {"rank": 1, "cd_num": 40, "name": "Matthieu", "slug": "Matthieu", "chapters": 28, "corpus_id": "bloc-evangiles", "corpus_label": "Évangiles et Actes"},
    {"rank": 2, "cd_num": 41, "name": "Marc", "slug": "Marc", "chapters": 16, "corpus_id": "bloc-evangiles", "corpus_label": "Évangiles et Actes"},
    {"rank": 3, "cd_num": 42, "name": "Luc", "slug": "Luc", "chapters": 24, "corpus_id": "bloc-evangiles", "corpus_label": "Évangiles et Actes"},
    {"rank": 4, "cd_num": 43, "name": "Jean", "slug": "Jean", "chapters": 21, "corpus_id": "bloc-evangiles", "corpus_label": "Évangiles et Actes"},
    {"rank": 5, "cd_num": 44, "name": "Actes", "slug": "Actes", "chapters": 28, "corpus_id": "bloc-evangiles", "corpus_label": "Évangiles et Actes"},
    {"rank": 6, "cd_num": 45, "name": "Romains", "slug": "Romains", "chapters": 16, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 7, "cd_num": 46, "name": "1 Corinthiens", "slug": "1-Corinthiens", "chapters": 16, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 8, "cd_num": 47, "name": "2 Corinthiens", "slug": "2-Corinthiens", "chapters": 13, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 9, "cd_num": 48, "name": "Galates", "slug": "Galates", "chapters": 6, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 10, "cd_num": 49, "name": "Éphésiens", "slug": "Ephesiens", "chapters": 6, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 11, "cd_num": 50, "name": "Philippiens", "slug": "Philippiens", "chapters": 4, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 12, "cd_num": 51, "name": "Colossiens", "slug": "Colossiens", "chapters": 4, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 13, "cd_num": 52, "name": "1 Thessaloniciens", "slug": "1-Thessaloniciens", "chapters": 5, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 14, "cd_num": 53, "name": "2 Thessaloniciens", "slug": "2-Thessaloniciens", "chapters": 3, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 15, "cd_num": 54, "name": "1 Timothée", "slug": "1-Timothee", "chapters": 6, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 16, "cd_num": 55, "name": "2 Timothée", "slug": "2-Timothee", "chapters": 4, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 17, "cd_num": 56, "name": "Tite", "slug": "Tite", "chapters": 3, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 18, "cd_num": 57, "name": "Philémon", "slug": "Philemon", "chapters": 1, "corpus_id": "bloc-paul", "corpus_label": "Épîtres de Paul"},
    {"rank": 19, "cd_num": 58, "name": "Hébreux", "slug": "Hebreux", "chapters": 13, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 20, "cd_num": 59, "name": "Jacques", "slug": "Jacques", "chapters": 5, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 21, "cd_num": 60, "name": "1 Pierre", "slug": "1-Pierre", "chapters": 5, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 22, "cd_num": 61, "name": "2 Pierre", "slug": "2-Pierre", "chapters": 3, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 23, "cd_num": 62, "name": "1 Jean", "slug": "1-Jean", "chapters": 5, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 24, "cd_num": 63, "name": "2 Jean", "slug": "2-Jean", "chapters": 1, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 25, "cd_num": 64, "name": "3 Jean", "slug": "3-Jean", "chapters": 1, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 26, "cd_num": 65, "name": "Jude", "slug": "Jude", "chapters": 1, "corpus_id": "bloc-generales", "corpus_label": "Épîtres générales"},
    {"rank": 27, "cd_num": 66, "name": "Apocalypse", "slug": "Apocalypse", "chapters": 22, "corpus_id": None, "corpus_label": None},
]

NT_BY_CD_NUM: dict[int, dict[str, Any]] = {b["cd_num"]: b for b in NT_BOOKS}
NT_BY_RANK: dict[int, dict[str, Any]] = {b["rank"]: b for b in NT_BOOKS}

# Dernier numéro de verset NEG79 par chapitre pour chacun des 27 livres du NT (numéros 40..66).
NT_CHAPTER_MAX_VERSES: dict[int, tuple[int, ...]] = {
    40: (25, 23, 17, 25, 48, 34, 29, 34, 38, 42, 30, 50, 58, 36, 39, 28, 27, 35, 30, 34, 46, 46, 39, 51, 46, 75, 66, 20),
    41: (45, 28, 35, 41, 43, 56, 37, 38, 51, 53, 33, 44, 37, 72, 47, 20),
    42: (80, 52, 38, 44, 39, 49, 50, 56, 62, 42, 54, 59, 35, 35, 32, 31, 37, 43, 48, 47, 38, 71, 56, 53),
    43: (51, 25, 36, 54, 47, 71, 53, 59, 41, 42, 57, 50, 38, 31, 27, 33, 26, 40, 42, 31, 25),
    44: (26, 47, 26, 37, 42, 15, 60, 40, 43, 48, 30, 25, 52, 28, 41, 40, 34, 28, 40, 38, 40, 30, 35, 27, 27, 32, 44, 31),
    45: (32, 29, 31, 25, 21, 23, 25, 39, 33, 21, 36, 21, 14, 23, 33, 27),
    46: (31, 16, 23, 21, 13, 20, 40, 13, 27, 33, 34, 31, 13, 40, 58, 24),
    47: (24, 17, 18, 18, 21, 18, 16, 24, 15, 18, 33, 21, 13),
    48: (24, 21, 29, 31, 26, 18),
    49: (23, 22, 21, 32, 33, 24),
    50: (30, 30, 21, 23),
    51: (29, 23, 25, 18),
    52: (10, 20, 13, 18, 28),
    53: (12, 17, 18),
    54: (20, 15, 16, 16, 25, 21),
    55: (18, 26, 17, 22),
    56: (16, 15, 15),
    57: (25,),
    58: (14, 18, 19, 16, 14, 20, 28, 13, 28, 39, 40, 29, 25),
    59: (27, 26, 18, 17, 20),
    60: (25, 25, 22, 19, 14),
    61: (21, 22, 18),
    62: (10, 29, 24, 21, 21),
    63: (13,),
    64: (15,),
    65: (25,),
    66: (20, 29, 22, 11, 14, 17, 17, 13, 21, 11, 19, 18, 18, 20, 8, 21, 18, 24, 21, 15, 27, 21),
}

# Versets absents de la versification NEG79 authentique (ex. Marc 9.44 et 9.46).
NT_OMITTED_VERSES: dict[tuple[int, int], frozenset[int]] = {
    (41, 9): frozenset({44, 46}),
}


def expected_chapter_verses(book_num: int, chapter: int) -> list[int] | None:
    """Retourne la liste exacte des numéros de versets NEG79 attendus pour un chapitre du NT."""
    ch_maxes = NT_CHAPTER_MAX_VERSES.get(book_num)
    if ch_maxes is None or not (1 <= chapter <= len(ch_maxes)):
        return None
    vmax = ch_maxes[chapter - 1]
    omitted = NT_OMITTED_VERSES.get((book_num, chapter), frozenset())
    return [v for v in range(1, vmax + 1) if v not in omitted]


PLURIEL_DE: frozenset[str] = frozenset(
    {"Nombres", "Juges", "Psaumes", "Proverbes", "Lamentations", "Actes"}
)


def preposition_de(nom: str) -> str:
    """« de », « d' » ou « des » selon le nom français du livre : « des Actes », « d'Éphésiens », « de Tite »."""
    if nom in PLURIEL_DE:
        return "des "
    initiale = unicodedata.normalize("NFD", nom)[:1].lower()
    return "d'" if initiale in "aeiouyh" else "de "


def resolve_book(identifier: str) -> dict[str, Any]:
    """Résout un livre biblique par son numéro (1-66), son nom français, son slug ou son code USFM."""
    ident = identifier.strip().lower()
    for b in BOOKS_TABLE:
        if (
            str(b["num"]) == ident
            or b["name"].lower() == ident
            or b["slug"].lower() == ident
            or b["usfm"].lower() == ident
            or b["bh"].lower() == ident
        ):
            return b
    raise ValueError(f"Livre biblique introuvable : {identifier!r}")


def resolve_nt_book(identifier: str) -> dict[str, Any]:
    """Résout un livre du Nouveau Testament par son rang (1-27), numéro (40-66), nom ou slug."""
    ident = identifier.strip().lower()
    for b in NT_BOOKS:
        if ident in (
            str(b["rank"]),
            str(b["cd_num"]),
            b["name"].lower(),
            b["slug"].lower(),
        ):
            return b
    raise ValueError(f"Livre du Nouveau Testament introuvable : {identifier!r}")


def quote_segments(*segments: str) -> str:
    """Percent-encode chaque segment de chemin relatif (UTF-8, espaces -> %20)."""
    return "/".join(urllib.parse.quote(seg, safe="") for seg in segments)


def book_ev_dir(book: dict[str, Any]) -> str:
    return f"{book['rank']:02d} - {book['name']}"


def book_cd_dir(book: dict[str, Any]) -> str:
    return f"{book['cd_num']:02d} - {book['name']}"


def book_range_suffix(book: dict[str, Any]) -> str:
    n = book["chapters"]
    return f"1-{n}" if n > 1 else "1"


RESEARCH_SECTIONS: tuple[tuple[str, str], ...] = (
    ("contexte", "Contexte du passage"),
    ("arriere-plan", "Arrière-plan historique et culturel"),
    ("texte", "État du texte"),
    ("structure", "Structure et grammaire"),
    ("mots-cles", "Étude des mots-clés"),
    ("commentateurs", "Apports des commentateurs"),
    ("renvois", "Renvois et passages parallèles"),
    ("themes", "Thèmes théologiques"),
    ("reflexion", "Pistes de réflexion"),
)

NAV_SECTIONS: tuple[tuple[str, str], ...] = (
    ("contexte", "Contexte"),
    ("arriere-plan", "Arrière-plan"),
    ("texte", "Texte"),
    ("structure", "Structure"),
    ("mots-cles", "Mots-clés"),
    ("commentateurs", "Commentateurs"),
    ("renvois", "Parallèles"),
    ("themes", "Thèmes"),
    ("reflexion", "Réflexion"),
)


def sermon_code(url: str | None) -> str:
    """Extrait le code Grace to You d'une URL GTY (ex. 48-1, 2218 ou Série 255)."""
    u = str(url or "")
    m = re.search(r"/sermons/series/(\d+)", u)
    if m:
        return "Série " + m.group(1)
    m = re.search(r"/(?:sermons|sermons-library)/([^/?#]+)", u)
    return m.group(1) if m else ""


def sermon_url(code: str) -> str:
    return f"https://www.gty.org/sermons/{code}"


FOOTER_IA_TEXT = (
    "Texte et portail produits avec l'assistance de l'IA générative "
    "(Claude, Anthropic et Antigravity, Google) sous la direction d'André-Guy Bruneau"
)


def footer_license_html(license_href: str) -> str:
    """Ligne de pied de page uniforme mentionnant CC BY-NC-ND 4.0 et le lien LICENSE."""
    return (
        'Contenu sous licence <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.fr" '
        'target="_blank" rel="noopener">CC BY-NC-ND 4.0</a> · code sous licence MIT\u00a0: '
        f'voir <a href="{license_href}">LICENSE</a>'
    )


MIXED_LATIN_GREEK_RE = re.compile(
    r"\b(?=\w*[A-Za-z])(?=\w*[\u0370-\u03FF\u1F00-\u1FFF])\w+\b"
)


def find_mixed_script_tokens(text: str) -> list[str]:
    """Détecte les mots mêlant alphabet latin et caractères grecs (ex. Kύριος, antitasσεtai)."""
    return MIXED_LATIN_GREEK_RE.findall(text)


def atomic_write_bytes(path: Path, data: bytes, retries: int = 5) -> None:
    """Écrit un fichier binaire atomiquement via fichier temporaire adjacent + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=path.suffix)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        for attempt in range(retries):
            try:
                os.replace(tmp_path, path)
                return
            except OSError:
                if attempt == retries - 1:
                    raise
                time.sleep(0.06 * (attempt + 1))
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def atomic_write_text(path: Path, content: str, retries: int = 5) -> None:
    """Écrit un fichier texte UTF-8 sans BOM en fins de ligne LF via fichier temporaire adjacent + os.replace."""
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=path.suffix)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
        for attempt in range(retries):
            try:
                os.replace(tmp_path, path)
                return
            except OSError:
                if attempt == retries - 1:
                    raise
                time.sleep(0.06 * (attempt + 1))
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
