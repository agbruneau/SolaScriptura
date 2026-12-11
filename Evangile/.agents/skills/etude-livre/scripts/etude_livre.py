#!/usr/bin/env python3
"""Outil CLI pour l'étude exégétique et homilétique d'un livre entier de la Bible.

Sous-commandes :
  - collect : récupère les textes bibliques (NEG79, LSG, S21, Darby, NBS, grec/hébreu),
              l'interlinéaire morphologique, l'apparat SBLGNT, l'introduction MacArthur
              et les transcriptions de sermons Grace to You.
  - lexicon : récupère intégralement une entrée Thayer (grec) ou BDB (hébreu).
  - render  : génère Plan-Serie-<Livre>-1-<N>.pdf à partir de son fichier Markdown.
  - portal          : génère le portail index.html (design system MWG Black Dark Orange Brûlée).
  - extract-portals : extrait sans perte les spécifications JSON des 27 portails existants.
  - build-portals   : régénère en lot les 27 portails d'Evangile/ depuis leurs spécifications JSON.
  - nav             : injecte de façon idempotente la navigation unifiée dans Evangile/.
  - verify  : exécute les contrôles de clôture sur un dossier <Livre>/ (4*N+7 fichiers,
              absence de tiret cadratin, résolution des liens et ancres, exactitude NEG79).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import nav_evangile  # noqa: E402


class RateLimitError(RuntimeError):
    """Erreur levée lorsque le serveur distant renvoie HTTP 429 (Too Many Requests)."""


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


PLURIEL_DE = {"Nombres", "Juges", "Psaumes", "Proverbes", "Lamentations", "Actes"}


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


class HttpClient:
    """Client HTTP avec limitation de débit par domaine et réessais exponentiels."""

    def __init__(self, rate_limit_rps: float = 2.0, max_retries: int = 3) -> None:
        self.min_interval = 1.0 / max(rate_limit_rps, 0.1)
        self.max_retries = max_retries
        self.last_call_by_host: dict[str, float] = {}

    def _wait_rate_limit(self, host: str) -> None:
        now = time.monotonic()
        last = self.last_call_by_host.get(host, 0.0)
        elapsed = now - last
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_call_by_host[host] = time.monotonic()

    def get(self, url: str) -> str:
        parsed = urllib.parse.urlparse(url)
        host = parsed.netloc
        for attempt in range(1, self.max_retries + 1):
            self._wait_rate_limit(host)
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                    )
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as exc:
                body = ""
                try:
                    body = exc.read().decode("utf-8", errors="replace")[:400]
                except Exception:
                    pass
                if exc.code == 429:
                    raise RateLimitError(
                        f"HTTP 429 (Too Many Requests) sur {url} "
                        f"(intervalle min={self.min_interval:.2f}s). Corps: {body}"
                    ) from exc
                if 500 <= exc.code < 600 and attempt < self.max_retries:
                    delay = 1.5 ** attempt
                    print(
                        f"[retry {attempt}/{self.max_retries}] HTTP {exc.code} sur {url}, "
                        f"attente {delay:.1f}s...",
                        file=sys.stderr,
                    )
                    time.sleep(delay)
                    continue
                raise RuntimeError(
                    f"Erreur HTTP {exc.code} sur {url}. Détails: {body}"
                ) from exc
            except urllib.error.URLError as exc:
                if attempt < self.max_retries:
                    delay = 1.5 ** attempt
                    print(
                        f"[retry {attempt}/{self.max_retries}] Erreur réseau sur {url} ({exc}), "
                        f"attente {delay:.1f}s...",
                        file=sys.stderr,
                    )
                    time.sleep(delay)
                    continue
                raise RuntimeError(f"Erreur réseau sur {url}: {exc}") from exc
        raise RuntimeError(f"Échec après {self.max_retries} tentatives sur {url}")


def clean_html(s: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = s.replace("\xa0", " ")
    return re.sub(r"[ \t]+", " ", s).strip()


def clean_inline(s: str) -> str:
    s = re.sub(r"<button[^>]*>.*?</button>", "", s, flags=re.S)
    s = re.sub(r'<span class="note">.*?</span>', "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = s.replace("\xa0", " ").replace("\u202f", " ")
    return re.sub(r"\s+", " ", s).strip()


def clean_neg(s: str) -> str:
    return re.sub(r"\[[a-z]\]", "", s).strip()


def cmd_collect(args: argparse.Namespace) -> None:
    book = resolve_book(args.book)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sermons_dir = out_dir / "sermons"
    sermons_dir.mkdir(parents=True, exist_ok=True)

    client = HttpClient(rate_limit_rps=args.rate_limit)
    bnum = book["num"]
    ch_start = args.chapter_start or 1
    ch_end = args.chapter_end or book["chapters"]

    if book["mob"]:
        intro_url = f"https://www.myopenbible.com/bible/intro/gty/{book['mob']}"
        try:
            intro_raw = client.get(intro_url)
            intro_text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", intro_raw, flags=re.S)
            intro_paras = [
                clean_inline(p)
                for p in re.findall(r"<(?:p|h[1-6]|li|tr)[^>]*>(.*?)</(?:p|h[1-6]|li|tr)>", intro_text, re.S)
            ]
            intro_clean = "\n".join(p for p in intro_paras if p)
            (out_dir / f"intro_{book['mob']}.txt").write_text(intro_clean, encoding="utf-8")
        except Exception as exc:
            print(f"[info] Introduction non récupérée sur {intro_url}: {exc}", file=sys.stderr)

    if book["sbl"]:
        app_url = f"https://raw.githubusercontent.com/LogosBible/SBLGNT/master/data/sblgntapp/text/{book['sbl']}.txt"
        try:
            app_txt = client.get(app_url)
            (out_dir / f"sblgntapp_{book['sbl']}.txt").write_text(app_txt, encoding="utf-8")
        except Exception as exc:
            print(f"[info] Apparat SBLGNT non récupéré: {exc}", file=sys.stderr)

    sermon_codes: list[str] = []
    if args.sermon_codes:
        sermon_codes = [c.strip() for c in args.sermon_codes.split(",") if c.strip()]
    elif bnum >= 40 and args.max_sermons > 0:
        sermon_codes = [f"{bnum}-{i}" for i in range(1, args.max_sermons + 1)]

    s_results = []
    for code in sermon_codes:
        url = f"https://www.gty.org/sermons/{code}"
        try:
            raw = client.get(url)
        except Exception:
            if not args.sermon_codes:
                break
            continue
        title_m = re.search(r'<h1[^>]*class="media-page--title"[^>]*>(.*?)</h1>', raw, re.S)
        if not title_m:
            title_m = re.search(r"<title>(.*?)</title>", raw, re.S)
        title = clean_html(title_m.group(1)) if title_m else ""
        date_m = re.search(
            r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+\d{4}", raw
        )
        date_str = date_m.group(0) if date_m else ""
        desc_m = re.search(
            r'<div class="media-page--description"[^>]*>(.*?)<div class="media-page--side">', raw, re.S
        )
        if not desc_m:
            desc_m = re.search(r'<div class="media-page--description"[^>]*>(.*)', raw, re.S)
        block = desc_m.group(1) if desc_m else raw
        paras = [clean_html(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", block, re.S)]
        paras = [p for p in paras if p and not p.startswith("ListenWatchRead")]
        text = "\n\n".join(paras)
        if len(text.split()) < 200:
            if not args.sermon_codes:
                break
            continue
        (sermons_dir / f"{code}.txt").write_text(text, encoding="utf-8")
        s_results.append(
            {
                "code": code,
                "url": url,
                "title": title,
                "date": date_str,
                "words": len(text.split()),
                "paras": len(paras),
            }
        )
    (sermons_dir / "summary.json").write_text(
        json.dumps(s_results, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    bg_neg: dict[str, str] = {}
    nbs_vers: dict[str, str] = {}
    il_data: dict[str, Any] = {}
    chapter_len: dict[int, int] = {}

    for c in range(ch_start, ch_end + 1):
        q = urllib.parse.quote_plus(f"{book['name']} {c}")
        raw_bg = client.get(f"https://www.biblegateway.com/passage/?search={q}&version=NEG1979")
        raw_bg = re.sub(r"<h[1-6][^>]*>.*?</h[1-6]>", "", raw_bg, flags=re.S)
        raw_bg = re.sub(
            r'<sup class="(?:footnote|crossreference|versenum)"[^>]*>.*?</sup>', "", raw_bg, flags=re.S
        )
        raw_bg = re.sub(r'<span class="chapternum">.*?</span>', "", raw_bg, flags=re.S)
        raw_bg = re.sub(r'<div class="(?:footnotes|crossrefs)"[^>]*>.*?</div>', "", raw_bg, flags=re.S)
        v_nums = sorted(
            {
                int(m.group(1))
                for m in re.finditer(rf'class="text [A-Za-z0-9]+-{c}-(\d+)"', raw_bg)
            }
        )
        max_v = max(v_nums) if v_nums else 0
        chapter_len[c] = max_v
        for v in range(1, max_v + 1):
            chunks = [
                clean_inline(m.group(1))
                for m in re.finditer(rf'<span[^>]*class="text [A-Za-z0-9]+-{c}-{v}"[^>]*>(.*?)</span>', raw_bg, re.S)
            ]
            bg_neg[f"{c}.{v}"] = clean_neg(" ".join(x for x in chunks if x))

        raw_nbs = client.get(f"https://www.bible.com/bible/104/{book['usfm']}.{c}.NBS")
        for v in range(1, max_v + 1):
            chunks = []
            for m in re.finditer(
                rf'data-usfm="{book["usfm"]}\.{c}\.{v}">(.*?)(?=<span class="[^"]*_verse"|</div>)',
                raw_nbs,
                re.S,
            ):
                block = m.group(1)
                for cm in re.finditer(r'<span class="[^"]*_content">(.*?)</span>', block, re.S):
                    t = clean_inline(cm.group(1))
                    if t:
                        chunks.append(t)
            nbs_vers[f"{c}.{v}"] = " ".join(chunks).strip()

        raw_il = client.get(f"https://biblehub.com/interlinear/{book['bh']}/{c}.htm")
        cur_v = 1
        il_data[str(c)] = {}
        for m in re.finditer(r'<table class="tablefloat">(.*?)</table>', raw_il, re.S):
            tb = m.group(1)
            vm = re.search(r'<span class="reftop3">(\d+)', tb)
            if vm:
                cur_v = int(vm.group(1))
            vkey = f"{c}.{cur_v}"
            il_data[str(c)].setdefault(vkey, [])
            strong_m = re.search(r'href="/(?:greek|hebrew)/(\d+)\.htm"', tb)
            trans_m = re.search(r'<span class="translit"><a[^>]*>(.*?)</a></span>', tb)
            orig_m = re.search(r'<span class="(?:greek|hebrew)">(.*?)</span>', tb)
            eng_m = re.search(r'<span class="eng">(.*?)</span>', tb)
            gram_m = re.search(r'href="/grammar/[^"]*"\s+title="([^"]*)">(.*?)</a>', tb)
            il_data[str(c)][vkey].append(
                {
                    "strong": strong_m.group(1) if strong_m else "",
                    "translit": clean_inline(trans_m.group(1)) if trans_m else "",
                    "orig": clean_inline(orig_m.group(1)) if orig_m else "",
                    "eng": clean_inline(eng_m.group(1)) if eng_m else "",
                    "morph_code": clean_inline(gram_m.group(2)) if gram_m else "",
                    "morph_desc": clean_inline(gram_m.group(1)) if gram_m else "",
                }
            )

    (out_dir / "interlinear_parsed.json").write_text(
        json.dumps(il_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    all_data: dict[str, Any] = {}
    for c in range(ch_start, ch_end + 1):
        for v in range(1, chapter_len.get(c, 0) + 1):
            ref = f"{c}.{v}"
            ba_raw = client.get(f"https://www.bible.audio/comparateur-bible-{bnum}-{c}-{v}.htm")
            bh_raw = client.get(f"https://biblehub.com/texts/{book['bh']}/{c}-{v}.htm")
            ba_vers: dict[str, str] = {}
            for m in re.finditer(
                rf'<div class="card-body"><strong><a href="bible-([A-Z0-9]+)-{bnum}-\d+-\d+-complet-contexte-non\.htm">.*?</a>\s*-\s*</strong>(.*?)</div>',
                ba_raw,
                re.S,
            ):
                ba_vers[m.group(1)] = clean_inline(m.group(2))
            for m in re.finditer(
                r'<div class="card-header"><h3[^>]*>(.*?)</h3></div>\s*<div class="card-body">(.*?)</div>',
                ba_raw,
                re.S,
            ):
                t = clean_inline(m.group(1))
                if "grec" in t.lower() or "sbl" in t.lower() or "hébreu" in t.lower():
                    ba_vers["ORIG"] = clean_inline(m.group(2))
            bh_eds: dict[str, str] = {}
            for m in re.finditer(
                r'<span class="versiontext"><a[^>]*>(.*?)</a><br></span><span class="(?:greek|hebrew)">(.*?)</span>',
                bh_raw,
                re.S,
            ):
                bh_eds[clean_inline(m.group(1))] = clean_inline(m.group(2))

            all_data[ref] = {
                "NEG79_BG": bg_neg.get(ref, ""),
                "NEG79_BA": ba_vers.get("NEG", ""),
                "LSG": ba_vers.get("LSG", ""),
                "S21": ba_vers.get("S21", ""),
                "Darby": ba_vers.get("DBY", ""),
                "NBS": nbs_vers.get(ref, ""),
                "ORIG_BA": ba_vers.get("ORIG", ""),
                "editions": bh_eds,
            }

    verses_path = out_dir / "verses_data.json"
    verses_path.write_text(json.dumps(all_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Succès! Données collectées dans : {out_dir} ({len(all_data)} versets, {len(s_results)} sermons)")


def cmd_lexicon(args: argparse.Namespace) -> None:
    client = HttpClient(rate_limit_rps=args.rate_limit)
    lang = args.lang.lower()
    if lang not in ("greek", "hebrew"):
        raise ValueError("--lang doit être 'greek' ou 'hebrew'")
    numbers = [s.strip() for s in args.strong.split(",") if s.strip()]
    results: dict[str, str] = {}
    for num in numbers:
        url = f"https://biblehub.com/{lang}/{num}.htm"
        raw = client.get(url)
        if lang == "greek":
            m = re.search(
                r"Thayer's Greek Lexicon(.*?)(?:Strong's Exhaustive Concordance|Forms and Transliterations| Englishman's Concordance)",
                raw,
                re.S,
            )
        else:
            m = re.search(
                r"Brown-Driver-Briggs(.*?)(?:Strong's Exhaustive Concordance|Forms and Transliterations|Englishman's Concordance)",
                raw,
                re.S,
            )
        results[num] = clean_inline(m.group(1)) if m else clean_inline(raw)[:2000]
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Succès! Entrées lexicales écrites dans : {out_path}")


PLAN_PDF_CSS = """@page { size: Letter; margin: 18mm 18mm 16mm; }
body { font-family: Georgia, "Times New Roman", serif; font-size: 11pt; line-height: 1.45; color: #1a1a1a; max-width: none; margin: 0; }
h1 { font-size: 22pt; color: #1A2A40; margin: 0 0 4pt; border-bottom: 2px solid #B8862B; padding-bottom: 4pt; }
h2 { font-size: 13.5pt; color: #1A2A40; margin: 16pt 0 5pt; border-bottom: 1px solid #d9c9a3; padding-bottom: 2pt; page-break-after: avoid; }
p, li { margin: 3pt 0; text-align: justify; hyphens: auto; }
ul, ol { margin: 3pt 0 3pt 16pt; padding: 0; }
em { color: #5a4a2a; }
strong { color: #1A2A40; }
hr { border: 0; border-top: 1px solid #d9c9a3; margin: 10pt 0; }
table { border-collapse: collapse; margin: 6pt 0; font-size: 10pt; }
th, td { border-bottom: 1px solid #e3d6b8; padding: 3pt 10pt 3pt 0; text-align: left; }
th { color: #B8862B; font-variant: small-caps; }
a { color: #1A2A40; }
header#title-block-header { display: none; }
"""


def render_pdf_from_md(md_path: Path, title: str) -> Path:
    css_path = Path(tempfile.gettempdir()) / f"plan-{md_path.stem}.css"
    html_path = Path(tempfile.gettempdir()) / f"plan-{md_path.stem}.html"
    css_path.write_text(PLAN_PDF_CSS, encoding="utf-8")
    subprocess.run(
        [
            "pandoc",
            str(md_path),
            "-f",
            "markdown+lists_without_preceding_blankline",
            "-s",
            "--embed-resources",
            "--css",
            str(css_path),
            "--metadata",
            f"title={title} · Plan de prédication",
            "--metadata",
            "lang=fr",
            "-o",
            str(html_path),
        ],
        check=True,
    )
    chrome_candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    chrome = next((p for p in chrome_candidates if os.path.exists(p)), None)
    if not chrome:
        raise RuntimeError("Navigateur Chrome ou Edge introuvable pour le rendu PDF.")
    pdf_path = md_path.with_suffix(".pdf")
    if pdf_path.exists():
        pdf_path.unlink()
    subprocess.run(
        [
            chrome,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=True,
    )
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise RuntimeError(f"Échec de la génération du PDF : {pdf_path}")
    return pdf_path


def cmd_render(args: argparse.Namespace) -> None:
    """Rend le PDF d'un fichier Plan-Serie Markdown et vérifie l'absence de tiret cadratin."""
    md_path = Path(args.plan_md).resolve()
    if not md_path.exists():
        raise FileNotFoundError(f"Fichier Markdown introuvable : {md_path}")
    txt = md_path.read_text(encoding="utf-8").replace("\u2014", "-")
    md_path.write_text(txt, encoding="utf-8")
    m_title = re.search(r"^#\s+(.+)$", txt, re.M)
    title = m_title.group(1).strip() if m_title else md_path.stem
    pdf_path = render_pdf_from_md(md_path, title)
    print(f"Succès! PDF généré dans : {pdf_path} ({pdf_path.stat().st_size} octets)")


RESEARCH_SECTIONS = [
    ("contexte", "Contexte du passage"),
    ("arriere-plan", "Arrière-plan historique et culturel"),
    ("texte", "État du texte"),
    ("structure", "Structure et grammaire"),
    ("mots-cles", "Étude des mots-clés"),
    ("commentateurs", "Apports des commentateurs"),
    ("renvois", "Renvois et passages parallèles"),
    ("themes", "Thèmes théologiques"),
    ("reflexion", "Pistes de réflexion"),
]

DEFAULT_DUREE_HTML = "environ 45 minutes par sermon, plus la lecture publique du chapitre"


def accueil_blocs(href: str, libelle: str) -> tuple[str, str]:
    """Renvoie (lien d'en-tête autonome, ligne du pied) du lien de retour; deux chaînes vides si href est vide."""
    if not href:
        return "", ""
    h = html.escape(href, quote=True)
    lib = html.escape(libelle)
    nav = (
        f'  <nav class="ss-crumb" aria-label="Retour à l\'accueil"><div class="ss-crumb__in">'
        f'<ol class="ss-crumb__list"><li><a href="{h}"><span aria-hidden="true">←</span> Accueil · {lib}</a></li></ol>'
        f"</div></nav>\n"
    )
    pied = f'  <p class="pied__retour"><a href="{h}">Retour à l\'accueil · {lib}</a></p>\n'
    return nav, pied


def _strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _ensure_evangile_head(ss_head_block: str) -> str:
    """Garantit la présence de ../assets/evangile.css juste après assets/nav.css dans SS:HEAD."""
    if not ss_head_block:
        return '<link rel="stylesheet" href="../assets/evangile.css">\n'
    if "evangile.css" in ss_head_block:
        return f"{ss_head_block}\n"
    return (
        ss_head_block.replace(
            "<!-- SS:HEAD:END -->",
            '<link rel="stylesheet" href="../assets/evangile.css">\n<!-- SS:HEAD:END -->',
            1,
        )
        + "\n"
    )


def _ensure_evangile_bar(ss_bar_block: str) -> str:
    """Garantit un unique lien d'évitement .ss-skip vers #contenu dans SS:BAR (ou en mode autonome)."""
    skip_tag = '<a class="ss-skip" href="#contenu">Aller au contenu</a>\n'
    if not ss_bar_block:
        return skip_tag
    if 'class="ss-skip"' in ss_bar_block:
        patched = re.sub(
            r'(<a class="ss-skip"[^>]*href=")[^"]*(")',
            r"\1#contenu\2",
            ss_bar_block,
            count=1,
        )
        return f"{patched}\n"
    return (
        ss_bar_block.replace(
            "<!-- SS:BAR:START -->\n",
            f"<!-- SS:BAR:START -->\n{skip_tag}",
            1,
        )
        + "\n"
    )


def _ensure_evangile_script(ss_script_block: str) -> str:
    """Garantit la présence de ../assets/evangile.js juste après assets/nav.js dans SS:SCRIPT."""
    if not ss_script_block:
        return '<script src="../assets/evangile.js" defer></script>\n'
    if "evangile.js" in ss_script_block:
        return f"{ss_script_block}\n"
    return (
        ss_script_block.replace(
            "<!-- SS:SCRIPT:END -->",
            '<script src="../assets/evangile.js" defer></script>\n<!-- SS:SCRIPT:END -->',
            1,
        )
        + "\n"
    )


def render_portal_html(
    spec: dict[str, Any],
    accueil_href: str = "../../index.html#evangile",
    accueil_libelle: str = "Évangile",
) -> str:
    """Rend le portail HTML complet d'un livre selon le contrat MWG Black Dark Orange Brûlée."""
    book = resolve_book(spec["book"])
    slug = book["slug"]
    bname = book["name"]
    n_chapters = book["chapters"]
    is_single = n_chapters == 1
    pad = 3 if n_chapters >= 100 else 2
    range_suffix = f"1-{n_chapters}" if n_chapters > 1 else "1"
    range_label = f"{bname} {range_suffix}"
    de_livre = preposition_de(bname)
    meta_description = spec.get(
        "meta_description",
        f"Accueil de l'étude {de_livre}{range_label} dans la perspective de John MacArthur.",
    )
    duree = spec.get("duree_html", DEFAULT_DUREE_HTML)
    date_fr = spec["date_fr"]
    research_date_fr = spec.get("research_date_fr", date_fr)
    series_title = spec["series_title"]
    series_phrase = spec["series_phrase"]
    pied_meta_html = spec.get(
        "pied_meta_html",
        f'Étude {de_livre}<span class="nw">{range_label}</span> · '
        f'Recherches exégétiques et plan de série du <span class="nw">{date_fr}</span>',
    )

    accueil_nav, accueil_pied = accueil_blocs(accueil_href, accueil_libelle)
    ss_blocks = (
        nav_evangile.portal_nav_blocks(book["num"], root_prefix="../../")
        if accueil_href and book["num"] >= 40
        else {"root_attr": "", "head": "", "bar": "", "crumb": "", "pager": "", "script": ""}
    )
    ss_root_attr = ss_blocks["root_attr"]
    ss_head = _ensure_evangile_head(ss_blocks["head"])
    ss_bar = _ensure_evangile_bar(ss_blocks["bar"])
    header_nav = f"{ss_blocks['crumb']}\n" if ss_blocks["crumb"] else accueil_nav
    ss_pager = f"\n{ss_blocks['pager']}\n" if ss_blocks["pager"] else ""
    ss_script = _ensure_evangile_script(ss_blocks["script"])

    blocks = spec["blocks"]
    all_sermons = [s for b in blocks for s in b["sermons"]]

    sommaire_base = f"Sommaire/Recherche-MacArthur-{slug}-{range_suffix}"
    sommaire_sections = "".join(
        f'<li><a href="{sommaire_base}.html#{sec_id}">{sec_label}'
        f'<span class="vh"> (recherche sur tout le livre)</span></a></li>'
        for sec_id, sec_label in RESEARCH_SECTIONS
    )

    mv_items = "".join(
        f'<li><span class="mv__ref"><span class="nw">{m["ref"]}</span></span> '
        f'<span class="mv__lib">{m["label"]}</span></li>'
        for m in spec["movements"]
    )

    sommaire_blocs_html = []
    bloc_filter_btns = [
        f'<button class="ev-chip" type="button" data-ev-bloc-filter="tous" aria-pressed="true">Tous ({n_chapters})</button>'
    ]
    for b_idx, b in enumerate(blocks, start=1):
        ch_label_plain = _strip_tags(b["ch_label"])
        short_title_plain = _strip_tags(b["short_title"])
        bloc_filter_btns.append(
            f'<button class="ev-chip" type="button" data-ev-bloc-filter="bloc-{b_idx}" aria-pressed="false">'
            f'{html.escape(ch_label_plain)}<span class="vh">\u00a0: {html.escape(short_title_plain)}</span></button>'
        )
        s_items = "".join(
            f'<li><a href="#sermon-{s["num"]}"><span class="sommaire__n" aria-hidden="true">{s["num"]}</span>'
            f'<span class="sommaire__ref">Dimanche {s["num"]} · <span class="nw">{bname} {s["num"]}</span></span>'
            f'<span class="vh">\u00a0: </span><span class="sommaire__lib">{s["title"]}</span></a></li>'
            for s in b["sermons"]
        )
        sommaire_blocs_html.append(
            f'<li class="sommaire__bloc"><p class="sommaire__nom">'
            f'<span class="sommaire__ch">{b["ch_label"]}</span><span class="vh">\u00a0: </span>'
            f'<span class="sommaire__titre">{b["short_title"]}</span></p>'
            f'<ol role="list">{s_items}</ol></li>'
        )
    sommaire_nav_html = "".join(sommaire_blocs_html)
    bloc_filters_html = (
        f'<div class="ev-portal-tools__blocs" role="group" aria-label="Filtrer par bloc">'
        f'{"".join(bloc_filter_btns)}</div>'
        if len(blocks) > 1
        else ""
    )

    blocs_sections_html = []
    dialog_chapters_items = [
        f'<li data-ev-dialog-item data-search="sommaire livre entier {html.escape(bname.lower())}">'
        f'<a class="ev-chapters__item" href="{sommaire_base}.html">'
        f'<span class="ev-chapters__num" aria-hidden="true">S</span>'
        f'<span class="ev-chapters__label">Sommaire · {html.escape(range_label)}</span></a></li>'
    ]
    for b_idx, b in enumerate(blocks, start=1):
        cards_html = []
        for s in b["sermons"]:
            snum = s["num"]
            stitle_plain = _strip_tags(s["title"])
            ch_dir = f"{snum:0{pad}d}-{slug}-{snum}"
            ch_base = f"{ch_dir}/Recherche-MacArthur-{slug}-{snum}"
            ch_sections = "".join(
                f'<li><a href="{ch_base}.html#{sec_id}">{sec_label}'
                f'<span class="vh"> (recherche du dimanche {snum}\u00a0: {html.escape(stitle_plain)})</span></a></li>'
                for sec_id, sec_label in RESEARCH_SECTIONS
            )
            steps_html = "".join(
                f'<li><span class="etape__num" aria-hidden="true">{st["num"]}</span>'
                f'<span><span class="vh">{st["num"]} </span><span class="etape__nom">{st["name"]}</span> '
                f'<span class="etape__ref">{st["ref"]}</span></span></li>'
                for st in s["steps"]
            )
            gty_details = ""
            if s.get("gty_sermons"):
                gty_note_block = (
                    f'<p class="repli__note">{s["gty_note_html"]}</p>'
                    if s.get("gty_note_html")
                    else ""
                )
                gty_list = "".join(
                    f'<li><span class="gty__code"><span class="nw">{g["code"]}</span></span> '
                    f'<span><span class="gty__titre" lang="en">{g["title"]}</span> '
                    f'<span class="gty__ref"><span class="nw">{g["ref"]}</span></span></span></li>'
                    for g in s["gty_sermons"]
                )
                gty_details = (
                    f'<details class="repli">'
                    f'<summary><span>Sermons <abbr lang="en" title="Grace to You">GTY</abbr> de la '
                    f'<span class="nw">recherche ({len(s["gty_sermons"])})</span>'
                    f'<span class="vh"> du dimanche {snum}\u00a0: {html.escape(stitle_plain)}</span></span></summary>'
                    f'<div class="repli__corps">{gty_note_block}<ul class="gty" role="list">{gty_list}</ul></div>'
                    f"</details>"
                )
            trans_html = ""
            if s.get("transition"):
                tr = s["transition"]
                trans_html = (
                    f'<div class="transition">'
                    f'<p class="etiquette">Transition</p>'
                    f'<p class="transition__texte">{tr["text"]}</p>'
                    f'<p><a class="transition__lien" href="#sermon-{tr["next_num"]}">'
                    f'Vers le dimanche {tr["next_num"]}\u00a0: {tr["next_title"]}'
                    f'<span aria-hidden="true">\u00a0↓</span></a></p>'
                    f"</div>"
                )

            search_tokens = " ".join(
                [
                    f"chapitre {snum}",
                    f"dimanche {snum}",
                    f"{bname} {snum}",
                    stitle_plain,
                    _strip_tags(s["phrase"]),
                    _strip_tags(s["key_verse"]["ref"]),
                    _strip_tags(s["central_idea"]),
                    _strip_tags(b["short_title"]),
                ]
            )
            retour_href = "#haut" if is_single else "#sommaire"
            retour_label = "Haut de page" if is_single else "Retour au sommaire"

            cards_html.append(
                f'<li class="sermon" id="sermon-{snum}" data-nav="sermon-{snum}" '
                f'data-bloc="bloc-{b_idx}" data-search="{html.escape(search_tokens, quote=True)}" tabindex="-1">'
                f'<span class="s-n" aria-hidden="true">{snum}</span>'
                f'<h4 class="s-titre"><span class="s-kicker">Dimanche {snum} · <span class="nw">{bname} {snum}</span></span>'
                f'<span class="vh">\u00a0: </span><a href="{ch_base}.html">{s["title"]}<span class="vh"> (recherche exégétique)</span></a></h4>'
                f'<p class="s-gty">{s["gty_range"]}</p>'
                f'<p class="s-phrase"><span class="etiquette">Phrase à faire retenir</span> '
                f'<span class="s-phrase__txt"><span class="q">«</span>\u00a0{s["phrase"]}\u00a0<span class="q">»</span></span></p>'
                f'<div class="s-docs">'
                f'<a class="ev-btn ev-btn--primary" href="{ch_base}.html"><span>Lire la recherche<span class="vh"> du dimanche {snum}\u00a0: {html.escape(stitle_plain)}</span></span></a>'
                f'<a class="ev-btn" href="{ch_base}.pdf" target="_blank" rel="noopener"><span><span class="vh">Recherche du dimanche {snum}\u00a0: {html.escape(stitle_plain)}, version </span>PDF</span></a>'
                f'<a class="ev-btn" href="{ch_base}.md"><span><span class="vh">Recherche du dimanche {snum}\u00a0: {html.escape(stitle_plain)}, version </span>Texte (.md)</span></a>'
                f"</div>"
                f'<div class="corps">'
                f'<div class="corps__col">'
                f'<p class="etiquette">Verset clé</p>'
                f'<figure class="verse"><blockquote><p class="verse__text"><span class="q">«</span>\u00a0{s["key_verse"]["text"]}\u00a0<span class="q">»</span></p></blockquote>'
                f'<figcaption class="verse__ref"><span class="nw">{s["key_verse"]["ref"]}</span> · NEG79</figcaption></figure>'
                f"</div>"
                f'<div class="corps__col">'
                f'<p class="etiquette">Idée centrale</p><p class="idee">{s["central_idea"]}</p>'
                f'<p class="etiquette">Étapes</p><ol class="etapes" role="list">{steps_html}</ol>'
                f"</div></div>"
                f'<div class="pied-fiche">'
                f'<details class="repli"><summary><span>Sections de la recherche<span class="vh"> du dimanche {snum}\u00a0: {html.escape(stitle_plain)}</span></span></summary>'
                f'<div class="repli__corps"><ul class="sections" role="list">{ch_sections}</ul></div></details>'
                f"{gty_details}{trans_html}"
                f'<a class="retour" href="{retour_href}">{retour_label}\u00a0<span aria-hidden="true">↑</span></a>'
                f"</div></li>"
            )
            dialog_chapters_items.append(
                f'<li data-ev-dialog-item data-search="{html.escape(f"{snum} {bname} {snum} {stitle_plain}", quote=True)}">'
                f'<a class="ev-chapters__item" href="#sermon-{snum}">'
                f'<span class="ev-chapters__num" aria-hidden="true">{snum}</span>'
                f'<span class="ev-chapters__label">{html.escape(bname)} {snum} · {html.escape(stitle_plain)}</span></a></li>'
            )
        blocs_sections_html.append(
            f'<section class="bloc" id="bloc-{b_idx}" aria-labelledby="bloc-{b_idx}-titre" tabindex="-1">'
            f'<h3 class="bloc__titre" id="bloc-{b_idx}-titre"><span class="bloc__ch">{b["ch_label"]}</span>'
            f'<span class="vh">\u00a0: </span><span class="bloc__nom">{b["full_title"]}</span></h3>'
            f'<ol class="sermons" role="list">{"".join(cards_html)}</ol></section>'
        )

    rappel_html = "".join(
        f'<li><a href="#sermon-{s["num"]}"><span class="rappel__n" aria-hidden="true">{s["num"]}</span>'
        f'<span class="vh">Dimanche {s["num"]}\u00a0: </span><span class="rappel__t">{s["rappel_short"]}</span></a></li>'
        for s in all_sermons
    )

    body_attr = ' class="ev-portal" data-ev-single="true"' if is_single else ' class="ev-portal"'
    sermons_nav_label = "Sermon" if is_single else "Sermons"
    cta_sermons_label = "Voir le sermon" if is_single else f"Voir les {n_chapters} sermons"
    status_default = (
        "1 sermon affiché." if is_single else f"{n_chapters} sermons affichés."
    )
    dialog_filter_html = (
        '<div class="ev-dialog__filter">'
        '<label class="vh" for="ev-chap-filter">Filtrer les chapitres</label>'
        '<input class="ev-dialog__input" id="ev-chap-filter" type="search" data-ev-dialog-filter '
        'placeholder="Filtrer par numéro ou titre de chapitre...">'
        "</div>"
        if n_chapters > 4
        else ""
    )

    out_html = f"""<!doctype html>
<html lang="fr"{ss_root_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Étude {de_livre}{range_label}</title>
<meta name="description" content="{html.escape(meta_description)}">
<meta name="author" content="André-Guy Bruneau">
<meta name="color-scheme" content="dark">
<meta name="text-scale" content="scale">
{ss_head}</head>
<body{body_attr}>
{ss_bar}<div class="ev-progress" aria-hidden="true"></div>

<div class="ev-subbar" role="region" aria-label="Navigation du livre">
  <div class="ev-subbar__in">
    <a class="ev-subbar__brand" href="#haut"><span class="nw">{range_label}</span><span class="vh">\u00a0: haut de la page</span></a>
    <nav aria-label="Sections du portail">
      <ul class="ev-subbar__links" role="list">
        <li><a href="#livre">Livre et plan</a></li>
        <li><a href="#sermons">{sermons_nav_label}</a></li>
        <li><a href="#conclusion">Conclusion</a></li>
      </ul>
    </nav>
    <div class="ev-subbar__group">
      <a class="ev-btn ev-btn--compact" href="{sommaire_base}.html">Sommaire</a>
      <a class="ev-btn ev-btn--compact" href="Plan-Serie-{slug}-{range_suffix}.pdf" target="_blank" rel="noopener">Plan PDF</a>
      <button class="ev-btn ev-btn--compact ev-subbar__chapters-btn" type="button" data-ev-open-dialog="ev-chapters-dialog">Chapitres ({n_chapters})</button>
    </div>
  </div>
</div>

<header class="tete" id="haut" data-nav="">
{header_nav}  <div class="tete__cadre">
    <p class="tete__kicker">Étude · <span class="nw">{range_label}</span></p>
    <h1>{series_title}</h1>
    <figure class="tete__verset">
      <blockquote><p><span class="q">«</span>\u00a0{spec["header_verse"]["text"]}\u00a0<span class="q">»</span></p></blockquote>
      <figcaption><span class="nw">{spec["header_verse"]["ref"]}</span> · NEG79</figcaption>
    </figure>
    <p class="tete__serie"><span class="etiquette">Phrase de la série</span><span class="vh">\u00a0: </span><span class="tete__phrase">{series_phrase}</span></p>
    <p class="tete__meta">Recherche exégétique et plan de série · Perspective John MacArthur · <span class="nw">André-Guy Bruneau</span></p>
    <div class="tete__actions">
      <a class="ev-btn ev-btn--primary" href="{sommaire_base}.html">Lire la recherche sur tout le livre</a>
      <a class="ev-btn" href="Plan-Serie-{slug}-{range_suffix}.pdf" target="_blank" rel="noopener">Plan de série (PDF)</a>
      <a class="ev-btn ev-btn--ghost" href="#sermons">{cta_sermons_label}</a>
    </div>
  </div>
</header>

<main id="contenu" tabindex="-1">
  <section class="sec" id="livre" aria-labelledby="livre-titre" data-nav="livre" tabindex="-1">
    <div class="sec-tete">
      <p class="kicker">Vue d'ensemble</p>
      <h2 id="livre-titre">Le livre entier</h2>
    </div>
    <div class="livre">
      <article class="carte" aria-labelledby="carte-recherche">
        <p class="etiquette"><span class="nw">{range_label}</span><span class="carte__sep"> · </span><span class="carte__date nw">{research_date_fr}</span></p>
        <h3 id="carte-recherche">Recherche sur tout le livre</h3>
        <p class="carte__texte">{spec["book_card"]["summary_html"]}</p>
        <p class="carte__question">{spec["book_card"]["question_html"]}</p>
        <div class="actions">
          <a class="ev-btn ev-btn--primary" href="{sommaire_base}.html"><span>Lire la recherche<span class="vh"> sur tout le livre, <span class="nw">{range_label}</span></span></span></a>
          <a class="ev-btn" href="{sommaire_base}.pdf" target="_blank" rel="noopener"><span><span class="vh">Recherche sur tout le livre, version </span>PDF</span></a>
          <a class="ev-btn" href="{sommaire_base}.md"><span><span class="vh">Recherche sur tout le livre, version </span>Texte (.md)</span></a>
        </div>
        <p class="etiquette">Sections de la recherche</p>
        <ul class="sections" role="list">{sommaire_sections}</ul>
      </article>
      <article class="carte" aria-labelledby="carte-plan">
        <p class="etiquette">Plan de série<span class="carte__sep"> · </span><span class="carte__date nw">{date_fr}</span></p>
        <h3 id="carte-plan">{spec["plan_card"]["heading"]}</h3>
        <p class="carte__texte">{spec["plan_card"]["summary_html"]}</p>
        <p class="carte__duree"><span class="etiquette">Durée visée</span><span class="vh">\u00a0: </span>{duree}</p>
        <p class="etiquette">Pour chaque sermon</p>
        <ul class="rubriques" role="list"><li>Sermons <abbr lang="en" title="Grace to You">GTY</abbr></li><li>Textes d'appui</li><li>Idée centrale</li><li>Phrase à faire retenir</li><li>But</li><li>Étapes</li></ul>
        <div class="actions">
          <a class="ev-btn ev-btn--primary" href="Plan-Serie-{slug}-{range_suffix}.pdf" target="_blank" rel="noopener"><span>Lire le plan (PDF)<span class="vh"> de la série</span></span></a>
          <a class="ev-btn" href="Plan-Serie-{slug}-{range_suffix}.md"><span><span class="vh">Plan de série, version </span>Texte (.md)</span></a>
        </div>
      </article>
    </div>
    <section class="mouvements" aria-labelledby="mouvements-titre">
      <div class="mouvements__tete">
        <h3 id="mouvements-titre">{spec["movements_heading"]}</h3>
        <a class="mouvements__lien" href="{sommaire_base}.html#structure">Structure et grammaire<span class="vh"> (recherche sur tout le livre)</span>\u00a0<span aria-hidden="true">→</span></a>
      </div>
      <ol class="mv" role="list">{mv_items}</ol>
    </section>
  </section>

  <div class="ev-divider" aria-hidden="true"><span>◆</span></div>

  <section class="sec" id="sermons" aria-labelledby="sermons-titre" data-nav="sermons" tabindex="-1">
    <div class="sec-tete">
      <p class="kicker">Plan de série</p>
      <h2 id="sermons-titre">{spec["sermons_section"]["heading"]}</h2>
    </div>
    <p class="lead">{spec["sermons_section"]["lead_html"]}</p>
    <p class="question">{spec["sermons_section"]["question_html"]}</p>
    <div class="ev-portal-tools">
      <div class="ev-portal-tools__row">
        <label class="vh" for="ev-sermon-search">Filtrer les sermons</label>
        <input class="ev-portal-tools__search" id="ev-sermon-search" type="search" placeholder="Filtrer par chapitre, titre, verset ou mot-clé...">
        <button class="ev-btn ev-btn--compact is-hidden" type="button" data-ev-search-clear>Effacer</button>
        <button class="ev-btn ev-btn--compact" type="button" data-ev-toggle-all aria-expanded="false"><span data-ev-toggle-label>Tout déplier</span></button>
      </div>
      {bloc_filters_html}
      <p class="ev-portal-tools__status" data-ev-filter-status aria-live="polite">{status_default}</p>
    </div>
    <nav class="sommaire-nav" id="sommaire" aria-label="Sommaire de la série"><ol class="sommaire" role="list">{sommaire_nav_html}</ol></nav>
    {"".join(blocs_sections_html)}
  </section>

  <div class="ev-divider" aria-hidden="true"><span>◆</span></div>

  <section class="sec conclusion" id="conclusion" aria-labelledby="conclusion-titre" data-nav="conclusion" tabindex="-1">
    <div class="sec-tete">
      <p class="kicker">Conclusion de la série</p>
      <h2 id="conclusion-titre">{spec["conclusion"]["heading"]}</h2>
    </div>
    <ol class="rappel" role="list">{rappel_html}</ol>
    <div class="ev-divider" aria-hidden="true"><span>◆</span></div>
    <p class="etiquette">Phrase de la série</p>
    <p class="conclusion__phrase">{series_phrase}</p>
    <div class="benediction">
      <p class="etiquette">Bénédiction</p>
      <figure class="verse">
        <blockquote><p class="verse__text"><span class="q">«</span>\u00a0{spec["conclusion"]["benediction"]["text"]}\u00a0<span class="q">»</span></p></blockquote>
        <figcaption class="verse__ref"><span class="nw">{spec["conclusion"]["benediction"]["ref"]}</span> · NEG79</figcaption>
      </figure>
    </div>
  </section>
</main>

<dialog class="ev-dialog" id="ev-chapters-dialog" closedby="any" aria-labelledby="ev-chapters-title">
  <div class="ev-dialog__head">
    <h2 class="ev-dialog__title" id="ev-chapters-title">Chapitres {de_livre}{html.escape(bname)}</h2>
    <button class="ev-dialog__close" type="button" data-ev-close-dialog aria-label="Fermer">&times;</button>
  </div>
  <div class="ev-dialog__body">
    {dialog_filter_html}
    <ul class="ev-chapters" role="list">{"".join(dialog_chapters_items)}</ul>
  </div>
</dialog>
{ss_pager}
<footer class="pied">
  <div class="ev-divider" aria-hidden="true"><span>◆</span></div>
  <p class="pied__nom">André-Guy Bruneau</p>
  <p>{pied_meta_html}</p>
  <p>Citations bibliques\u00a0: Nouvelle Édition de Genève <span class="nw">1979 (NEG79)</span></p>
{accueil_pied}  <p class="pied__sdg" lang="la">Soli Deo Gloria</p>
</footer>
{ss_script}</body>
</html>
"""
    return out_html.replace("\u2014", "-")


def cmd_portal(args: argparse.Namespace) -> None:
    """Génère le portail index.html à partir d'une spécification JSON."""
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    out_html = render_portal_html(
        spec,
        accueil_href=getattr(args, "accueil", "../../index.html#evangile"),
        accueil_libelle=getattr(args, "accueil_libelle", "Évangile"),
    )
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    print(f"Succès! Portail HTML écrit dans : {out_path} ({out_path.stat().st_size} octets)")


def cmd_build_portals(args: argparse.Namespace) -> None:
    """Régénère en lot les 27 portails <Rang> - <Livre>/index.html depuis specs/*.portal.json."""
    ev_dir = Path(args.evangile_dir).resolve()
    specs_dir = Path(args.specs_dir).resolve()
    accueil_href = getattr(args, "accueil", "../../index.html#evangile")
    accueil_libelle = getattr(args, "accueil_libelle", "Évangile")

    count = 0
    total_bytes = 0
    for nt_book in nav_evangile.NT_BOOKS:
        spec_path = specs_dir / f"{nt_book['rank']:02d}-{nt_book['slug']}.portal.json"
        if not spec_path.exists():
            raise FileNotFoundError(f"Spécification de portail introuvable : {spec_path}")
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        out_html = render_portal_html(spec, accueil_href=accueil_href, accueil_libelle=accueil_libelle)
        out_path = ev_dir / nav_evangile.book_ev_dir(nt_book) / "index.html"
        out_path.write_text(out_html, encoding="utf-8")
        count += 1
        total_bytes += len(out_html.encode("utf-8"))

    print(
        f"Succès! {count} portails HTML régénérés ({total_bytes:,} octets au total) "
        f"depuis : {specs_dir}"
    )


def _require_match(pattern: str, text: str, label: str, book_name: str) -> re.Match[str]:
    m = re.search(pattern, text, re.S)
    if not m:
        raise ValueError(f"[{book_name}] Champ introuvable lors de l'extraction du portail : {label}")
    return m


def _extract_sermon_blocks(bloc_body: str, book_name: str) -> list[tuple[int, str]]:
    """Découpe proprement les <li class="sermon" id="sermon-N"> dans une section .bloc."""
    starts = list(re.finditer(r'<li class="sermon" id="sermon-(\d+)"[^>]*>', bloc_body))
    if not starts:
        raise ValueError(f"[{book_name}] Aucun sermon trouvé dans un bloc du portail")
    end_ol = bloc_body.rfind("</ol>")
    if end_ol == -1:
        end_ol = len(bloc_body)
    out: list[tuple[int, str]] = []
    for idx, m in enumerate(starts):
        snum = int(m.group(1))
        seg_start = m.end()
        seg_end = starts[idx + 1].start() if idx + 1 < len(starts) else end_ol
        seg = bloc_body[seg_start:seg_end]
        # Retirer la balise fermante </li> du sermon en fin de segment
        seg = re.sub(r"</li>\s*$", "", seg.rstrip())
        out.append((snum, seg))
    return out


def extract_portal_spec(html_text: str, book: dict[str, Any]) -> dict[str, Any]:
    """Extrait sans perte la spécification JSON complète depuis un portail <Livre>/index.html."""
    text = html_text.replace("\r\n", "\n")
    bname = book["name"]
    n_chapters = book["chapters"]
    range_suffix = f"1-{n_chapters}" if n_chapters > 1 else "1"
    range_label = f"{bname} {range_suffix}"
    de_livre = preposition_de(bname)

    meta_desc = html.unescape(
        _require_match(r'<meta name="description" content="([^"]*)"', text, "meta_description", bname).group(1)
    )
    series_title = _require_match(r"<h1>(.*?)</h1>", text, "series_title", bname).group(1).strip()
    series_phrase = _require_match(
        r'<span class="tete__phrase">(.*?)</span>', text, "series_phrase", bname
    ).group(1).strip()

    hv_m = _require_match(
        r'<figure class="tete__verset">\s*<blockquote><p><span class="q">«</span>\u00a0(.*?)\u00a0<span class="q">»</span></p></blockquote>\s*'
        r'<figcaption><span class="nw">(.*?)</span> · NEG79</figcaption>\s*</figure>',
        text,
        "header_verse",
        bname,
    )
    header_verse = {"text": hv_m.group(1), "ref": hv_m.group(2)}

    # Carte « Recherche sur tout le livre »
    rc_art = _require_match(
        r'<article class="carte" aria-labelledby="carte-recherche">(.*?)</article>',
        text,
        "book_card",
        bname,
    ).group(1)
    research_date_fr = _require_match(
        r'<span class="carte__date nw">([^<]+)</span>', rc_art, "research_date_fr", bname
    ).group(1).strip()
    book_card = {
        "summary_html": _require_match(
            r'<p class="carte__texte">(.*?)</p>', rc_art, "book_card.summary_html", bname
        ).group(1).strip(),
        "question_html": _require_match(
            r'<p class="carte__question">(.*?)</p>', rc_art, "book_card.question_html", bname
        ).group(1).strip(),
    }

    # Carte « Plan de série »
    pc_art = _require_match(
        r'<article class="carte" aria-labelledby="carte-plan">(.*?)</article>',
        text,
        "plan_card",
        bname,
    ).group(1)
    date_fr = _require_match(
        r'<span class="carte__date nw">([^<]+)</span>', pc_art, "date_fr", bname
    ).group(1).strip()
    plan_card = {
        "heading": _require_match(
            r'<h3 id="carte-plan">(.*?)</h3>', pc_art, "plan_card.heading", bname
        ).group(1).strip(),
        "summary_html": _require_match(
            r'<p class="carte__texte">(.*?)</p>', pc_art, "plan_card.summary_html", bname
        ).group(1).strip(),
    }
    duree_html = _require_match(
        r'<p class="carte__duree"><span class="etiquette">Durée visée</span><span class="vh">\u00a0: </span>(.*?)</p>',
        pc_art,
        "duree_html",
        bname,
    ).group(1).strip()

    # Mouvements
    mv_sec = _require_match(
        r'<section class="mouvements"[^>]*>(.*?)</section>', text, "mouvements", bname
    ).group(1)
    movements_heading = _require_match(
        r'<h3 id="mouvements-titre">(.*?)</h3>', mv_sec, "movements_heading", bname
    ).group(1).strip()
    movements = [
        {"ref": m.group(1), "label": m.group(2)}
        for m in re.finditer(
            r'<li><span class="mv__ref"><span class="nw">(.*?)</span></span> <span class="mv__lib">(.*?)</span></li>',
            mv_sec,
            re.S,
        )
    ]
    if not movements:
        raise ValueError(f"[{bname}] Liste movements vide")

    # Section sermons (en-tête jusqu'au sommaire inclus, compatible ancien et nouveau gabarit)
    serm_head = _require_match(
        r'<section class="sec" id="sermons"[^>]*>(.*?<nav class="sommaire-nav"[^>]*>.*?</nav>)',
        text,
        "sermons_section",
        bname,
    ).group(1)
    sermons_section = {
        "heading": _require_match(
            r'<h2 id="sermons-titre">(.*?)</h2>', serm_head, "sermons_section.heading", bname
        ).group(1).strip(),
        "lead_html": _require_match(
            r'<p class="lead">(.*?)</p>', serm_head, "sermons_section.lead_html", bname
        ).group(1).strip(),
        "question_html": _require_match(
            r'<p class="question">(.*?)</p>', serm_head, "sermons_section.question_html", bname
        ).group(1).strip(),
    }

    # Sommaire (titres courts des blocs)
    som_blocks = [
        (m.group(1), m.group(2))
        for m in re.finditer(
            r'<li class="sommaire__bloc"><p class="sommaire__nom">'
            r'<span class="sommaire__ch">(.*?)</span><span class="vh">\u00a0: </span>'
            r'<span class="sommaire__titre">(.*?)</span></p>',
            serm_head,
            re.S,
        )
    ]

    # Rappel dans la conclusion (rappel_short par numéro de sermon)
    rappel_map: dict[int, str] = {}
    for rm in re.finditer(
        r'<li><a href="#sermon-(\d+)"><span class="rappel__n" aria-hidden="true">\d+</span>'
        r'<span class="vh">[^<]*</span><span class="rappel__t">(.*?)</span></a></li>',
        text,
        re.S,
    ):
        rappel_map[int(rm.group(1))] = rm.group(2)

    # Blocs et sermons
    bloc_matches = list(
        re.finditer(
            r'<section class="bloc" id="bloc-(\d+)"[^>]*>'
            r'\s*<h3 class="bloc__titre"[^>]*><span class="bloc__ch">(.*?)</span>'
            r'<span class="vh">\u00a0: </span><span class="bloc__nom">(.*?)</span></h3>(.*?)</section>',
            text,
            re.S,
        )
    )
    if not bloc_matches:
        raise ValueError(f"[{bname}] Aucun bloc structurel trouvé")
    if len(bloc_matches) != len(som_blocks):
        raise ValueError(
            f"[{bname}] Décalage blocs ({len(bloc_matches)}) vs sommaire ({len(som_blocks)})"
        )

    blocks: list[dict[str, Any]] = []
    seen_nums: list[int] = []
    for idx, bm in enumerate(bloc_matches):
        som_ch, short_title = som_blocks[idx]
        ch_label = bm.group(2)
        full_title = bm.group(3)
        bloc_body = bm.group(4)

        sermons_list: list[dict[str, Any]] = []
        for snum, seg in _extract_sermon_blocks(bloc_body, bname):
            seen_nums.append(snum)
            stitle = _require_match(
                r'<h4 class="s-titre">.*?<a href="[^"]+">(.*?)<span class="vh"> \(recherche exégétique\)</span></a></h4>',
                seg,
                f"sermon-{snum}.title",
                bname,
            ).group(1)
            gty_range = _require_match(
                r'<p class="s-gty">(.*?)</p>', seg, f"sermon-{snum}.gty_range", bname
            ).group(1)
            phrase = _require_match(
                r'<span class="s-phrase__txt"><span class="q">«</span>\u00a0(.*?)\u00a0<span class="q">»</span></span>',
                seg,
                f"sermon-{snum}.phrase",
                bname,
            ).group(1)
            kv_m = _require_match(
                r'<figure class="(?:verset|verse)">\s*<blockquote><p[^>]*><span class="q">«</span>\u00a0(.*?)\u00a0<span class="q">»</span></p></blockquote>\s*'
                r'<figcaption[^>]*><span class="nw">(.*?)</span> · NEG79</figcaption>\s*</figure>',
                seg,
                f"sermon-{snum}.key_verse",
                bname,
            )
            central_idea = _require_match(
                r'<p class="idee">(.*?)</p>', seg, f"sermon-{snum}.central_idea", bname
            ).group(1)

            etapes_m = _require_match(
                r'<ol class="etapes"[^>]*>(.*?)</ol>', seg, f"sermon-{snum}.steps", bname
            ).group(1)
            steps = [
                {"num": sm.group(1), "name": sm.group(2), "ref": sm.group(3)}
                for sm in re.finditer(
                    r'<li><span class="etape__num" aria-hidden="true">(.*?)</span>'
                    r'<span><span class="vh">.*?</span><span class="etape__nom">(.*?)</span> '
                    r'<span class="etape__ref">(.*?)</span></span></li>',
                    etapes_m,
                    re.S,
                )
            ]
            if not steps:
                raise ValueError(f"[{bname}] Sermon {snum} : aucune étape extraite")

            gty_note_html = ""
            gty_note_m = re.search(r'<p class="repli__note">(.*?)</p>', seg, re.S)
            if gty_note_m:
                gty_note_html = gty_note_m.group(1).strip()

            gty_sermons: list[dict[str, str]] = []
            gty_ul = re.search(r'<ul class="gty"[^>]*>(.*?)</ul>', seg, re.S)
            if gty_ul:
                gty_sermons = [
                    {"code": gm.group(1), "title": gm.group(2), "ref": gm.group(3)}
                    for gm in re.finditer(
                        r'<li><span class="gty__code"><span class="nw">(.*?)</span></span> '
                        r'<span><span class="gty__titre" lang="en">(.*?)</span> '
                        r'<span class="gty__ref"><span class="nw">(.*?)</span></span></span></li>',
                        gty_ul.group(1),
                        re.S,
                    )
                ]

            transition: dict[str, Any] | None = None
            tr_div = re.search(r'<div class="transition">(.*?)</div>', seg, re.S)
            if tr_div:
                tr_body = tr_div.group(1)
                tr_text = _require_match(
                    r'<p class="transition__texte">(.*?)</p>',
                    tr_body,
                    f"sermon-{snum}.transition.text",
                    bname,
                ).group(1)
                tr_link = _require_match(
                    r'<a class="transition__lien" href="#sermon-(\d+)">Vers le dimanche \d+\u00a0: (.*?)<span aria-hidden="true">\u00a0↓</span></a>',
                    tr_body,
                    f"sermon-{snum}.transition.link",
                    bname,
                )
                transition = {
                    "text": tr_text,
                    "next_num": int(tr_link.group(1)),
                    "next_title": tr_link.group(2),
                }

            if snum not in rappel_map:
                raise ValueError(f"[{bname}] Sermon {snum} absent de .rappel")

            s_obj: dict[str, Any] = {
                "num": snum,
                "title": stitle,
                "gty_range": gty_range,
                "phrase": phrase,
                "key_verse": {"text": kv_m.group(1), "ref": kv_m.group(2)},
                "central_idea": central_idea,
                "steps": steps,
            }
            if gty_note_html:
                s_obj["gty_note_html"] = gty_note_html
            if gty_sermons:
                s_obj["gty_sermons"] = gty_sermons
            s_obj["transition"] = transition
            s_obj["rappel_short"] = rappel_map[snum]
            sermons_list.append(s_obj)

        blocks.append(
            {
                "ch_label": ch_label or som_ch,
                "short_title": short_title,
                "full_title": full_title,
                "sermons": sermons_list,
            }
        )

    expected_nums = list(range(1, n_chapters + 1))
    if seen_nums != expected_nums:
        raise ValueError(f"[{bname}] Numéros de sermons extraits {seen_nums} != {expected_nums}")

    # Conclusion & bénédiction
    concl_sec = _require_match(
        r'<section class="sec conclusion"[^>]*>(.*?)</section>', text, "conclusion", bname
    ).group(1)
    concl_heading = _require_match(
        r'<h2 id="conclusion-titre">(.*?)</h2>', concl_sec, "conclusion.heading", bname
    ).group(1).strip()
    bened_m = _require_match(
        r'<div class="benediction">.*?<blockquote><p[^>]*><span class="q">«</span>\u00a0(.*?)\u00a0<span class="q">»</span></p></blockquote>\s*'
        r'<figcaption[^>]*><span class="nw">(.*?)</span> · NEG79</figcaption>',
        concl_sec,
        "conclusion.benediction",
        bname,
    )
    conclusion = {
        "heading": concl_heading,
        "benediction": {"text": bened_m.group(1), "ref": bened_m.group(2)},
    }

    # Pied de page : vérifier s'il diffère du texte standard généré par cmd_portal
    pied_sec = _require_match(
        r'<footer class="pied">(.*?)</footer>', text, "footer.pied", bname
    ).group(1)
    pied_ps = re.findall(r"<p[^>]*>(.*?)</p>", pied_sec, re.S)
    std_pied_meta = (
        f'Étude {de_livre}<span class="nw">{range_label}</span> · '
        f'Recherches exégétiques et plan de série du <span class="nw">{date_fr}</span>'
    )
    pied_meta_html = pied_ps[1].strip() if len(pied_ps) >= 2 else std_pied_meta

    spec: dict[str, Any] = {
        "book": bname,
        "date_fr": date_fr,
    }
    if research_date_fr != date_fr:
        spec["research_date_fr"] = research_date_fr
    if pied_meta_html != std_pied_meta:
        spec["pied_meta_html"] = pied_meta_html
    spec["meta_description"] = meta_desc
    if duree_html != DEFAULT_DUREE_HTML:
        spec["duree_html"] = duree_html
    spec.update(
        {
            "series_title": series_title,
            "series_phrase": series_phrase,
            "header_verse": header_verse,
            "book_card": book_card,
            "plan_card": plan_card,
            "movements_heading": movements_heading,
            "movements": movements,
            "sermons_section": sermons_section,
            "blocks": blocks,
            "conclusion": conclusion,
        }
    )
    return spec


def cmd_extract_portals(args: argparse.Namespace) -> None:
    """Extrait les spécifications JSON des 27 portails NT d'Evangile/ sans perte."""
    ev_dir = Path(args.evangile_dir).resolve()
    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    total_books = 0
    total_sermons = 0
    em_dash_errors: list[str] = []

    for nt_book in nav_evangile.NT_BOOKS:
        book = resolve_book(str(nt_book["cd_num"]))
        bdir = ev_dir / nav_evangile.book_ev_dir(nt_book)
        portal_path = bdir / "index.html"
        if not portal_path.exists():
            raise FileNotFoundError(f"Portail introuvable : {portal_path}")
        raw = portal_path.read_text(encoding="utf-8")
        spec = extract_portal_spec(raw, book)
        payload = json.dumps(spec, ensure_ascii=False, indent=2) + "\n"
        if "\u2014" in payload:
            em_dash_errors.append(nt_book["name"])
            payload = payload.replace("\u2014", "-")
        spec_path = out_dir / f"{nt_book['rank']:02d}-{nt_book['slug']}.portal.json"
        spec_path.write_text(payload, encoding="utf-8")
        total_books += 1
        total_sermons += sum(len(b["sermons"]) for b in spec["blocks"])

    if em_dash_errors:
        raise RuntimeError(f"Tiret cadratin détecté lors de l'extraction : {em_dash_errors}")
    print(
        f"Succès! {total_books} spécifications de portails extraites ({total_sermons} sermons) "
        f"dans : {out_dir}"
    )


def cmd_nav(args: argparse.Namespace) -> None:
    """Injecte de façon idempotente la navigation unifiée dans l'arborescence Evangile/."""
    ev_dir = Path(args.evangile_dir).resolve()
    stats = nav_evangile.process_evangile(ev_dir, dry_run=args.dry_run)
    total = stats["portals"] + stats["sommaires"] + stats["chapters"]
    mode = "[dry-run] " if args.dry_run else ""
    print(
        f"{mode}Succès! {total} fichiers HTML traités "
        f"({stats['portals']} portails, {stats['sommaires']} sommaires, {stats['chapters']} chapitres), "
        f"{stats['changed']} modifiés."
    )


def cmd_verify(args: argparse.Namespace) -> None:
    book_dir = Path(args.book_dir)
    book = resolve_book(args.book)
    n_chapters = book["chapters"]
    slug = book["slug"]
    pad = 3 if n_chapters >= 100 else 2

    range_suffix = f"1-{n_chapters}" if n_chapters > 1 else "1"
    expected: list[str] = [
        "index.html",
        f"Plan-Serie-{slug}-{range_suffix}.md",
        f"Plan-Serie-{slug}-{range_suffix}.pdf",
        f"Sommaire/Recherche-MacArthur-{slug}-{range_suffix}.json",
        f"Sommaire/Recherche-MacArthur-{slug}-{range_suffix}.md",
        f"Sommaire/Recherche-MacArthur-{slug}-{range_suffix}.html",
        f"Sommaire/Recherche-MacArthur-{slug}-{range_suffix}.pdf",
    ]
    for i in range(1, n_chapters + 1):
        prefix = f"{i:0{pad}d}-{slug}-{i}"
        for ext in ("json", "md", "html", "pdf"):
            expected.append(f"{prefix}/Recherche-MacArthur-{slug}-{i}.{ext}")

    errors: list[str] = []
    for rel in expected:
        p = book_dir / rel
        if not p.exists():
            errors.append(f"Fichier manquant : {rel}")
        elif p.stat().st_size == 0:
            errors.append(f"Fichier vide : {rel}")

    for rel in expected:
        p = book_dir / rel
        if p.exists() and rel.endswith((".json", ".md", ".html")):
            txt = p.read_text(encoding="utf-8")
            if "\u2014" in txt:
                errors.append(f"Tiret cadratin (\\u2014) détecté dans : {rel}")

    if args.verses:
        vdata = json.loads(Path(args.verses).read_text(encoding="utf-8"))
        full_book_neg = " ".join(clean_neg(vdata[k]["NEG79_BG"]) for k in vdata)
        full_book_raw = " ".join(vdata[k]["NEG79_BG"] for k in vdata)
        for rel in expected:
            p = book_dir / rel
            if p.exists() and rel.endswith(".json"):
                j = json.loads(p.read_text(encoding="utf-8"))
                kv = j.get("key_verse", {}).get("text", "")
                if kv and kv not in full_book_neg and kv not in full_book_raw:
                    errors.append(f"key_verse non conforme à la NEG79 dans {rel} : {kv}")
                for v_item in j.get("verses", []):
                    vt = v_item.get("text", "")
                    if vt not in full_book_neg and vt not in full_book_raw:
                        errors.append(f"Verset {v_item.get('ref')} non conforme dans {rel} : {vt}")

    idx_path = book_dir / "index.html"
    if idx_path.exists():
        idx_txt = idx_path.read_text(encoding="utf-8")
        idx_ids = set(re.findall(r'id="([^"]+)"', idx_txt))
        for href in re.findall(r'href="([^"]+)"', idx_txt):
            if href.startswith(("http://", "https://", "mailto:")):
                continue
            if href.startswith("#"):
                aid = href[1:]
                if aid not in idx_ids:
                    errors.append(f"Ancre interne introuvable dans index.html : {href}")
            else:
                parts = href.split("#", 1)
                target_file = book_dir / urllib.parse.unquote(parts[0])
                if not target_file.exists():
                    errors.append(f"Lien relatif brisé dans index.html : {href}")
                elif len(parts) == 2 and target_file.suffix == ".html":
                    t_txt = target_file.read_text(encoding="utf-8")
                    t_ids = set(re.findall(r'id="([^"]+)"', t_txt))
                    if parts[1] not in t_ids:
                        errors.append(f"Ancre cible #{parts[1]} introuvable dans {parts[0]}")

    md_path = book_dir / f"Plan-Serie-{slug}-{range_suffix}.md"
    if md_path.exists():
        md_txt = md_path.read_text(encoding="utf-8")
        # Liens [texte](cible) et [texte](<cible avec espaces>); l'ancre éventuelle est ignorée.
        for m_chevrons, m_simple in re.findall(r"\]\(<([^>]+)>\)|\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", md_txt):
            m = m_chevrons or m_simple
            if m.startswith(("http://", "https://", "mailto:")):
                continue
            cible = urllib.parse.unquote(m.split("#", 1)[0])
            if cible and not (book_dir / cible).exists():
                errors.append(f"Lien brisé dans {md_path.name} : {m}")

    report = {
        "book": book["name"],
        "slug": slug,
        "chapters": n_chapters,
        "expected_files_count": len(expected),
        "errors_count": len(errors),
        "errors": errors,
        "passed": len(errors) == 0,
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if errors:
        print(f"Échec de la vérification ({len(errors)} erreurs). Rapport : {out_path}", file=sys.stderr)
        sys.exit(1)
    print(f"Succès! Les {len(expected)} fichiers de {slug} ont passé tous les contrôles. Rapport : {out_path}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Outil CLI pour l'étude complète d'un livre biblique (perspective John MacArthur)."
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_col = sub.add_parser("collect", help="Collecter textes, variantes, morphologie et sermons GTY.")
    p_col.add_argument("--book", required=True, help="Nom, slug, code USFM ou numéro (1-66) du livre.")
    p_col.add_argument("--output-dir", required=True, help="Répertoire de sortie pour les fichiers JSON/TXT.")
    p_col.add_argument("--chapter-start", type=int, default=1, help="Chapitre de début (défaut: 1).")
    p_col.add_argument("--chapter-end", type=int, default=0, help="Chapitre de fin (défaut: dernier chapitre).")
    p_col.add_argument(
        "--max-sermons",
        type=int,
        required=True,
        help="Nombre maximal de sermons séquentiels GTY à sonder (requis, ex: 50).",
    )
    p_col.add_argument(
        "--sermon-codes",
        default="",
        help="Liste explicite de codes de sermons GTY séparés par des virgules (ex: 90-210,90-211).",
    )
    p_col.add_argument("--rate-limit", type=float, default=2.0, help="Requêtes max par seconde par hôte.")
    p_col.set_defaults(func=cmd_collect)

    p_lex = sub.add_parser("lexicon", help="Récupérer des entrées Thayer (grec) ou BDB (hébreu).")
    p_lex.add_argument("--lang", required=True, choices=["greek", "hebrew"], help="Langue du lexique.")
    p_lex.add_argument("--strong", required=True, help="Numéros Strong séparés par des virgules.")
    p_lex.add_argument("--output", required=True, help="Fichier JSON de sortie.")
    p_lex.add_argument("--rate-limit", type=float, default=2.0, help="Requêtes max par seconde.")
    p_lex.set_defaults(func=cmd_lexicon)

    p_ren = sub.add_parser("render", help="Générer le PDF du plan de série à partir de son fichier Markdown.")
    p_ren.add_argument("--plan-md", required=True, help="Chemin du fichier Plan-Serie-<Livre>-1-<N>.md.")
    p_ren.set_defaults(func=cmd_render)

    p_por = sub.add_parser("portal", help="Générer le portail index.html à partir d'une spécification JSON.")
    p_por.add_argument("--spec", required=True, help="Chemin du fichier JSON de spécification du portail.")
    p_por.add_argument("--output", required=True, help="Chemin du fichier index.html de sortie.")
    p_por.add_argument(
        "--accueil",
        default="../../index.html#evangile",
        help="Lien relatif vers le portail racine du dépôt, placé en tête et en pied du portail "
        "(défaut : ../../index.html#evangile; chaîne vide pour l'omettre).",
    )
    p_por.add_argument("--accueil-libelle", default="Évangile", help="Nom de la collection dans le lien de retour.")
    p_por.set_defaults(func=cmd_portal)

    p_ext = sub.add_parser(
        "extract-portals",
        help="Extraire les 27 spécifications JSON de portails depuis les index.html existants d'Evangile/.",
    )
    p_ext.add_argument(
        "--evangile-dir",
        default=str(Path(__file__).resolve().parents[4]),
        help="Chemin du dossier Evangile/ (défaut : détecté depuis ce script).",
    )
    p_ext.add_argument(
        "--output-dir",
        default=str(Path(__file__).resolve().parents[1] / "specs"),
        help="Dossier de sortie des fichiers <rang>-<slug>.portal.json (défaut : .agents/skills/etude-livre/specs).",
    )
    p_ext.set_defaults(func=cmd_extract_portals)

    p_bpor = sub.add_parser(
        "build-portals",
        help="Régénérer en lot les 27 portails index.html d'Evangile/ depuis leurs spécifications JSON.",
    )
    p_bpor.add_argument(
        "--evangile-dir",
        default=str(Path(__file__).resolve().parents[4]),
        help="Chemin du dossier Evangile/ (défaut : détecté depuis ce script).",
    )
    p_bpor.add_argument(
        "--specs-dir",
        default=str(Path(__file__).resolve().parents[1] / "specs"),
        help="Dossier des fichiers <rang>-<slug>.portal.json (défaut : .agents/skills/etude-livre/specs).",
    )
    p_bpor.add_argument(
        "--accueil",
        default="../../index.html#evangile",
        help="Lien relatif vers le portail racine (défaut : ../../index.html#evangile).",
    )
    p_bpor.add_argument("--accueil-libelle", default="Évangile", help="Nom de la collection dans le lien de retour.")
    p_bpor.set_defaults(func=cmd_build_portals)

    p_nav = sub.add_parser(
        "nav",
        help="Injecter de façon idempotente la navigation unifiée Sola Scriptura dans Evangile/.",
    )
    p_nav.add_argument(
        "--evangile-dir",
        default=str(Path(__file__).resolve().parents[4]),
        help="Chemin du dossier Evangile/ (défaut : détecté depuis ce script).",
    )
    p_nav.add_argument("--dry-run", action="store_true", help="Simuler sans écrire sur disque.")
    p_nav.set_defaults(func=cmd_nav)

    p_ver = sub.add_parser("verify", help="Vérifier l'intégrité des 4*N+7 fichiers d'un dossier de livre.")
    p_ver.add_argument("--book", required=True, help="Nom, slug ou numéro du livre.")
    p_ver.add_argument("--book-dir", required=True, help="Chemin du dossier <Livre>/ à vérifier.")
    p_ver.add_argument("--verses", default="", help="Chemin optionnel vers verses_data.json pour recouper la NEG79.")
    p_ver.add_argument("--output", required=True, help="Chemin du rapport JSON de vérification.")
    p_ver.set_defaults(func=cmd_verify)

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as exc:
        print(f"Erreur: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
