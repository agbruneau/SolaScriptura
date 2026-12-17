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
              absence d'orphelins, PDF sains sans .notdef, liens/ancres sensibles à la casse,
              unicité des id, JSON valides, continuité NEG79 1..V_max, script mixte, tirets).
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import html
from html.parser import HTMLParser
import json
import os
import re
import shutil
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

try:
    from . import evangile_common, nav_evangile
except ImportError:
    import evangile_common
    import nav_evangile

try:
    import pymupdf
except ImportError:
    pymupdf = None


BOOKS_TABLE = evangile_common.BOOKS_TABLE
PLURIEL_DE = evangile_common.PLURIEL_DE
preposition_de = evangile_common.preposition_de
resolve_book = evangile_common.resolve_book
RESEARCH_SECTIONS = evangile_common.RESEARCH_SECTIONS


class RateLimitError(RuntimeError):
    """Erreur levée lorsque le serveur distant renvoie HTTP 429 (Too Many Requests)."""


def _parse_retry_after(header_value: str | None) -> float | None:
    """Parse l'en-tête HTTP Retry-After (secondes entières ou date HTTP) en secondes >= 0."""
    if not header_value:
        return None
    raw = header_value.strip()
    if re.fullmatch(r"\d+", raw):
        return float(int(raw))
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = (dt - datetime.now(timezone.utc)).total_seconds()
        return max(0.0, delta)
    except (TypeError, ValueError):
        return None


class HttpClient:
    """Client HTTP avec limitation de débit par domaine, respect de Retry-After et réessais exponentiels."""

    def __init__(
        self,
        rate_limit_rps: float = 2.0,
        max_retries: int = 3,
        max_retry_after: float = 60.0,
    ) -> None:
        self.min_interval = 1.0 / max(rate_limit_rps, 0.1)
        self.max_retries = max_retries
        self.max_retry_after = max_retry_after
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
                except (OSError, ValueError):
                    body = ""
                if exc.code == 429:
                    retry_header = exc.headers.get("Retry-After") if exc.headers else None
                    retry_s = _parse_retry_after(retry_header)
                    if (
                        retry_s is not None
                        and retry_s <= self.max_retry_after
                        and attempt < self.max_retries
                    ):
                        wait_s = max(retry_s, self.min_interval)
                        print(
                            f"[retry {attempt}/{self.max_retries}] HTTP 429 sur {url}, "
                            f"Retry-After={retry_s:.1f}s, attente {wait_s:.1f}s...",
                            file=sys.stderr,
                        )
                        time.sleep(wait_s)
                        continue
                    raise RateLimitError(
                        f"HTTP 429 (Too Many Requests) sur {url} "
                        f"(Retry-After={retry_header!r}, intervalle min={self.min_interval:.2f}s). "
                        f"Corps: {body}"
                    ) from exc
                if 500 <= exc.code < 600 and attempt < self.max_retries:
                    delay = 1.5**attempt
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
                    delay = 1.5**attempt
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
            evangile_common.atomic_write_text(out_dir / f"intro_{book['mob']}.txt", intro_clean + "\n")
        except RateLimitError:
            raise
        except (RuntimeError, urllib.error.URLError, OSError) as exc:
            print(f"[info] Introduction non récupérée sur {intro_url}: {exc}", file=sys.stderr)

    if book["sbl"]:
        app_url = f"https://raw.githubusercontent.com/LogosBible/SBLGNT/master/data/sblgntapp/text/{book['sbl']}.txt"
        try:
            app_txt = client.get(app_url)
            evangile_common.atomic_write_text(out_dir / f"sblgntapp_{book['sbl']}.txt", app_txt)
        except RateLimitError:
            raise
        except (RuntimeError, urllib.error.URLError, OSError) as exc:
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
        except RateLimitError:
            raise
        except (RuntimeError, urllib.error.URLError, OSError) as exc:
            print(f"[info] Sermon {code} non récupéré sur {url}: {exc}", file=sys.stderr)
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
        evangile_common.atomic_write_text(sermons_dir / f"{code}.txt", text + "\n")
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
    evangile_common.atomic_write_text(
        sermons_dir / "summary.json",
        json.dumps(s_results, ensure_ascii=False, indent=2) + "\n",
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
                for m in re.finditer(
                    rf'<span[^>]*class="text [A-Za-z0-9]+-{c}-{v}"[^>]*>(.*?)</span>', raw_bg, re.S
                )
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

    evangile_common.atomic_write_text(
        out_dir / "interlinear_parsed.json",
        json.dumps(il_data, ensure_ascii=False, indent=2) + "\n",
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
    evangile_common.atomic_write_text(
        verses_path,
        json.dumps(all_data, ensure_ascii=False, indent=2) + "\n",
    )
    print(f"Succès! Données collectées dans : {out_dir} ({len(all_data)} versets, {len(s_results)} sermons)")


def cmd_lexicon(args: argparse.Namespace) -> None:
    client = HttpClient(rate_limit_rps=args.rate_limit)
    lang = args.lang.lower()
    if lang not in ("greek", "hebrew"):
        raise ValueError("--lang doit être 'greek' ou 'hebrew'")
    numbers = [s.strip() for s in args.strong.split(",") if s.strip()]
    if not numbers:
        raise ValueError("--strong doit contenir au moins un numéro Strong numérique")
    for num in numbers:
        if not re.fullmatch(r"\d+", num):
            raise ValueError(f"Numéro Strong invalide (chiffres uniquement attendus) : {num!r}")

    results: dict[str, str] = {}
    for num in numbers:
        url = f"https://biblehub.com/{lang}/{num}.htm"
        raw = client.get(url)
        if lang == "greek":
            m = re.search(
                r"Thayer's Greek Lexicon(.*?)(?:Strong's Exhaustive Concordance|Forms and Transliterations|Englishman's Concordance)",
                raw,
                re.S,
            )
        else:
            m = re.search(
                r"Brown-Driver-Briggs(.*?)(?:Strong's Exhaustive Concordance|Forms and Transliterations|Englishman's Concordance)",
                raw,
                re.S,
            )
        if not m:
            raise RuntimeError(
                f"Échec d'extraction de l'entrée lexicale ({lang} Strong #{num}) depuis {url} : "
                "balise de lexique introuvable dans la réponse HTTP."
            )
        extracted = clean_inline(m.group(1))
        if not extracted:
            raise RuntimeError(f"Entrée lexicale vide ({lang} Strong #{num}) sur {url}")
        results[num] = extracted

    out_path = Path(args.output)
    evangile_common.atomic_write_text(
        out_path,
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
    )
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
th { color: #7A5300; font-variant: small-caps; }
a { color: #1A2A40; }
header#title-block-header { display: none; }
"""


def find_browser_binary() -> str | None:
    """Résout le binaire Chrome/Chromium/Edge via CHROME_BIN, PATH ou emplacements système."""
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin:
        if os.path.isfile(env_bin):
            return env_bin
        resolved = shutil.which(env_bin)
        if resolved:
            return resolved

    for cmd in ("chrome", "google-chrome", "chromium", "chromium-browser", "msedge", "microsoft-edge"):
        found = shutil.which(cmd)
        if found:
            return found

    local_app = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(local_app, r"Google\Chrome\Application\chrome.exe") if local_app else "",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    return next((p for p in candidates if p and os.path.isfile(p)), None)


def render_pdf_from_md(md_path: Path, title: str, timeout: int = 120) -> Path:
    pandoc_bin = shutil.which("pandoc")
    if not pandoc_bin:
        raise RuntimeError(
            "Binaire 'pandoc' introuvable dans le PATH. Installez Pandoc puis réessayez."
        )
    chrome = find_browser_binary()
    if not chrome:
        raise RuntimeError(
            "Navigateur Chrome, Chromium ou Edge introuvable pour le rendu PDF "
            "(définissez la variable d'environnement CHROME_BIN au besoin)."
        )

    pdf_path = md_path.with_suffix(".pdf")
    with tempfile.TemporaryDirectory(prefix="evangile-plan-") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        css_path = tmp_dir / f"plan-{md_path.stem}.css"
        html_path = tmp_dir / f"plan-{md_path.stem}.html"
        tmp_pdf = tmp_dir / f"{md_path.stem}.pdf"

        evangile_common.atomic_write_text(css_path, PLAN_PDF_CSS)
        subprocess.run(
            [
                pandoc_bin,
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
            timeout=timeout,
        )
        subprocess.run(
            [
                chrome,
                "--headless",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={tmp_pdf}",
                html_path.as_uri(),
            ],
            check=True,
            timeout=timeout,
        )
        if not tmp_pdf.exists() or tmp_pdf.stat().st_size == 0:
            raise RuntimeError(f"Échec de la génération du PDF : {pdf_path}")
        evangile_common.atomic_write_bytes(pdf_path, tmp_pdf.read_bytes())
    return pdf_path


def cmd_render(args: argparse.Namespace) -> None:
    """Rend le PDF d'un fichier Plan-Serie Markdown et vérifie l'absence de tiret cadratin."""
    md_path = Path(args.plan_md).resolve()
    if not md_path.exists():
        raise FileNotFoundError(f"Fichier Markdown introuvable : {md_path}")
    raw = md_path.read_text(encoding="utf-8", newline="")
    txt = raw.replace("\r\n", "\n").replace("\r", "\n").replace("\u2014", "-")
    if txt != raw:
        evangile_common.atomic_write_text(md_path, txt)
    m_title = re.search(r"^#\s+(.+)$", txt, re.M)
    title = m_title.group(1).strip() if m_title else md_path.stem
    pdf_path = render_pdf_from_md(md_path, title)
    print(f"Succès! PDF généré dans : {pdf_path} ({pdf_path.stat().st_size} octets)")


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


def _esc_plain(val: Any) -> str:
    """Échappe strictement tout champ texte brut non-HTML."""
    return html.escape(str(val).replace("\u2014", "-"), quote=False)


class _SafePortalInlineParser(HTMLParser):
    """Autorise uniquement les balises typographiques bénignes des champs inline de portail.

    Balises permises : <span class="nw">, <abbr lang="en" title="Grace to You">, <em>, <strong>.
    Toute autre balise ou attribut (<script>, <img onerror=...>, onclick, etc.) est neutralisé.
    """

    _ALLOWED: dict[str, dict[str, str]] = {
        "em": {},
        "strong": {},
        "span": {"class": "nw"},
        "abbr": {"lang": "en", "title": "Grace to You"},
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str | None, str, list[str]]] = [(None, "", [])]

    def _emit_text(self, s: str) -> None:
        self.stack[-1][2].append(html.escape(s, quote=False))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        expected = self._ALLOWED.get(tag)
        attr_dict = {k: (v or "") for k, v in attrs}
        if expected is not None and attr_dict == expected:
            if expected:
                rendered_attrs = "".join(
                    f' {k}="{html.escape(v, quote=True)}"' for k, v in expected.items()
                )
                open_tag = f"<{tag}{rendered_attrs}>"
            else:
                open_tag = f"<{tag}>"
            self.stack.append((tag, open_tag, []))
            return
        self._emit_text(self.get_starttag_text() or f"<{tag}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._emit_text(self.get_starttag_text() or f"<{tag}/>")

    def handle_endtag(self, tag: str) -> None:
        if len(self.stack) > 1 and self.stack[-1][0] == tag:
            _, open_tag, children = self.stack.pop()
            self.stack[-1][2].append(f"{open_tag}{''.join(children)}</{tag}>")
            return
        self._emit_text(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        self._emit_text(data)

    def handle_comment(self, data: str) -> None:
        self._emit_text(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        self._emit_text(f"<!{decl}>")

    def handle_pi(self, data: str) -> None:
        self._emit_text(f"<?{data}>")

    def result(self) -> str:
        while len(self.stack) > 1:
            _, open_tag, children = self.stack.pop()
            self.stack[-1][2].append(html.escape(open_tag, quote=False) + "".join(children))
        return "".join(self.stack[0][2])


def _esc_portal_inline(val: Any) -> str:
    """Échappe le HTML dangereux tout en préservant <span class="nw">, <em>, <strong> et <abbr> GTY."""
    parser = _SafePortalInlineParser()
    parser.feed(str(val).replace("\u2014", "-"))
    parser.close()
    return parser.result()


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
    date_fr = _esc_plain(spec["date_fr"])
    research_date_fr = _esc_plain(spec.get("research_date_fr", spec["date_fr"]))
    series_title = _esc_plain(spec["series_title"])
    series_phrase = _esc_plain(spec["series_phrase"])
    pied_meta_html = spec.get(
        "pied_meta_html",
        f'Étude {de_livre}<span class="nw">{html.escape(range_label)}</span> · '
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
        f'<li><span class="mv__ref"><span class="nw">{_esc_plain(m["ref"])}</span></span> '
        f'<span class="mv__lib">{_esc_portal_inline(m["label"])}</span></li>'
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
            f'<li><a href="#sermon-{int(s["num"])}"><span class="sommaire__n" aria-hidden="true">{int(s["num"])}</span>'
            f'<span class="sommaire__ref">Dimanche {int(s["num"])} · <span class="nw">{html.escape(bname)} {int(s["num"])}</span></span>'
            f'<span class="vh">\u00a0: </span><span class="sommaire__lib">{_esc_portal_inline(s["title"])}</span></a></li>'
            for s in b["sermons"]
        )
        sommaire_blocs_html.append(
            f'<li class="sommaire__bloc"><p class="sommaire__nom">'
            f'<span class="sommaire__ch">{_esc_plain(b["ch_label"])}</span><span class="vh">\u00a0: </span>'
            f'<span class="sommaire__titre">{_esc_plain(b["short_title"])}</span></p>'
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
        f'<li data-ev-dialog-item data-search="sommaire livre entier {html.escape(bname.lower(), quote=True)}">'
        f'<a class="ev-chapters__item" href="{sommaire_base}.html">'
        f'<span class="ev-chapters__num" aria-hidden="true">S</span>'
        f'<span class="ev-chapters__label">Sommaire · {html.escape(range_label)}</span></a></li>'
    ]
    for b_idx, b in enumerate(blocks, start=1):
        cards_html = []
        for s in b["sermons"]:
            snum = int(s["num"])
            stitle_plain = _strip_tags(s["title"])
            ch_dir = f"{snum:0{pad}d}-{slug}-{snum}"
            ch_base = f"{ch_dir}/Recherche-MacArthur-{slug}-{snum}"
            ch_sections = "".join(
                f'<li><a href="{ch_base}.html#{sec_id}">{sec_label}'
                f'<span class="vh"> (recherche du dimanche {snum}\u00a0: {html.escape(stitle_plain)})</span></a></li>'
                for sec_id, sec_label in RESEARCH_SECTIONS
            )
            steps_html = "".join(
                f'<li><span class="etape__num" aria-hidden="true">{_esc_plain(st["num"])}</span>'
                f'<span><span class="vh">{_esc_plain(st["num"])} </span>'
                f'<span class="etape__nom">{_esc_plain(st["name"])}</span> '
                f'<span class="etape__ref">{_esc_portal_inline(st["ref"])}</span></span></li>'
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
                    f'<li><span class="gty__code"><span class="nw">{_esc_plain(g["code"])}</span></span> '
                    f'<span><span class="gty__titre" lang="en">{_esc_portal_inline(g["title"])}</span> '
                    f'<span class="gty__ref"><span class="nw">{_esc_plain(g["ref"])}</span></span></span></li>'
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
                next_num = int(tr["next_num"])
                trans_html = (
                    f'<div class="transition">'
                    f'<p class="etiquette">Transition</p>'
                    f'<p class="transition__texte">{_esc_portal_inline(tr["text"])}</p>'
                    f'<p><a class="transition__lien" href="#sermon-{next_num}">'
                    f'Vers le dimanche {next_num}\u00a0: {_esc_plain(tr["next_title"])}'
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
                f'<h4 class="s-titre"><span class="s-kicker">Dimanche {snum} · <span class="nw">{html.escape(bname)} {snum}</span></span>'
                f'<span class="vh">\u00a0: </span><a href="{ch_base}.html">{_esc_portal_inline(s["title"])}<span class="vh"> (recherche exégétique)</span></a></h4>'
                f'<p class="s-gty">{_esc_portal_inline(s["gty_range"])}</p>'
                f'<p class="s-phrase"><span class="etiquette">Phrase à faire retenir</span> '
                f'<span class="s-phrase__txt"><span class="q">«</span>\u00a0{_esc_plain(s["phrase"])}\u00a0<span class="q">»</span></span></p>'
                f'<div class="s-docs">'
                f'<a class="ev-btn ev-btn--primary" href="{ch_base}.html"><span>Lire la recherche<span class="vh"> du dimanche {snum}\u00a0: {html.escape(stitle_plain)}</span></span></a>'
                f'<a class="ev-btn" href="{ch_base}.pdf" target="_blank" rel="noopener"><span><span class="vh">Recherche du dimanche {snum}\u00a0: {html.escape(stitle_plain)}, version </span>PDF</span></a>'
                f"</div>"
                f'<div class="corps">'
                f'<div class="corps__col">'
                f'<p class="etiquette">Verset clé</p>'
                f'<figure class="verse"><blockquote><p class="verse__text"><span class="q">«</span>\u00a0{_esc_portal_inline(s["key_verse"]["text"])}\u00a0<span class="q">»</span></p></blockquote>'
                f'<figcaption class="verse__ref"><span class="nw">{_esc_plain(s["key_verse"]["ref"])}</span> · NEG79</figcaption></figure>'
                f"</div>"
                f'<div class="corps__col">'
                f'<p class="etiquette">Idée centrale</p><p class="idee">{_esc_portal_inline(s["central_idea"])}</p>'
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
            f'<h3 class="bloc__titre" id="bloc-{b_idx}-titre"><span class="bloc__ch">{_esc_plain(b["ch_label"])}</span>'
            f'<span class="vh">\u00a0: </span><span class="bloc__nom">{_esc_plain(b["full_title"])}</span></h3>'
            f'<ol class="sermons" role="list">{"".join(cards_html)}</ol></section>'
        )

    rappel_html = "".join(
        f'<li><a href="#sermon-{int(s["num"])}"><span class="rappel__n" aria-hidden="true">{int(s["num"])}</span>'
        f'<span class="vh">Dimanche {int(s["num"])}\u00a0: </span><span class="rappel__t">{_esc_plain(s["rappel_short"])}</span></a></li>'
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
<title>Étude {de_livre}{html.escape(range_label)}</title>
<meta name="description" content="{html.escape(meta_description, quote=True)}">
<meta name="author" content="André-Guy Bruneau">
<meta name="color-scheme" content="dark light">
<meta name="text-scale" content="scale">
{ss_head}</head>
<body{body_attr}>
{ss_bar}<div class="ev-progress" aria-hidden="true"></div>

<div class="ev-subbar" role="region" aria-label="Navigation du livre">
  <div class="ev-subbar__in">
    <a class="ev-subbar__brand" href="#haut"><span class="nw">{html.escape(range_label)}</span><span class="vh">\u00a0: haut de la page</span></a>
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
    <p class="tete__kicker">Étude · <span class="nw">{html.escape(range_label)}</span></p>
    <h1>{series_title}</h1>
    <figure class="tete__verset">
      <blockquote><p><span class="q">«</span>\u00a0{_esc_portal_inline(spec["header_verse"]["text"])}\u00a0<span class="q">»</span></p></blockquote>
      <figcaption><span class="nw">{_esc_plain(spec["header_verse"]["ref"])}</span> · NEG79</figcaption>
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
        <p class="etiquette"><span class="nw">{html.escape(range_label)}</span><span class="carte__sep"> · </span><span class="carte__date nw">{research_date_fr}</span></p>
        <h3 id="carte-recherche">Recherche sur tout le livre</h3>
        <p class="carte__texte">{spec["book_card"]["summary_html"]}</p>
        <p class="carte__question">{spec["book_card"]["question_html"]}</p>
        <div class="actions">
          <a class="ev-btn ev-btn--primary" href="{sommaire_base}.html"><span>Lire la recherche<span class="vh"> sur tout le livre, <span class="nw">{html.escape(range_label)}</span></span></span></a>
          <a class="ev-btn" href="{sommaire_base}.pdf" target="_blank" rel="noopener"><span><span class="vh">Recherche sur tout le livre, version </span>PDF</span></a>
        </div>
        <p class="etiquette">Sections de la recherche</p>
        <ul class="sections" role="list">{sommaire_sections}</ul>
      </article>
      <article class="carte" aria-labelledby="carte-plan">
        <p class="etiquette">Plan de série<span class="carte__sep"> · </span><span class="carte__date nw">{date_fr}</span></p>
        <h3 id="carte-plan">{_esc_plain(spec["plan_card"]["heading"])}</h3>
        <p class="carte__texte">{spec["plan_card"]["summary_html"]}</p>
        <p class="carte__duree"><span class="etiquette">Durée visée</span><span class="vh">\u00a0: </span>{duree}</p>
        <p class="etiquette">Pour chaque sermon</p>
        <ul class="rubriques" role="list"><li>Sermons <abbr lang="en" title="Grace to You">GTY</abbr></li><li>Textes d'appui</li><li>Idée centrale</li><li>Phrase à faire retenir</li><li>But</li><li>Étapes</li></ul>
        <div class="actions">
          <a class="ev-btn ev-btn--primary" href="Plan-Serie-{slug}-{range_suffix}.pdf" target="_blank" rel="noopener"><span>Lire le plan (PDF)<span class="vh"> de la série</span></span></a>
        </div>
      </article>
    </div>
    <section class="mouvements" aria-labelledby="mouvements-titre">
      <div class="mouvements__tete">
        <h3 id="mouvements-titre">{_esc_plain(spec["movements_heading"])}</h3>
        <a class="mouvements__lien" href="{sommaire_base}.html#structure">Structure et grammaire<span class="vh"> (recherche sur tout le livre)</span>\u00a0<span aria-hidden="true">→</span></a>
      </div>
      <ol class="mv" role="list">{mv_items}</ol>
    </section>
  </section>

  <div class="ev-divider" aria-hidden="true"><span>◆</span></div>

  <section class="sec" id="sermons" aria-labelledby="sermons-titre" data-nav="sermons" tabindex="-1">
    <div class="sec-tete">
      <p class="kicker">Plan de série</p>
      <h2 id="sermons-titre">{_esc_plain(spec["sermons_section"]["heading"])}</h2>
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
      <h2 id="conclusion-titre">{_esc_plain(spec["conclusion"]["heading"])}</h2>
    </div>
    <ol class="rappel" role="list">{rappel_html}</ol>
    <div class="ev-divider" aria-hidden="true"><span>◆</span></div>
    <p class="etiquette">Phrase de la série</p>
    <p class="conclusion__phrase">{series_phrase}</p>
    <div class="benediction">
      <p class="etiquette">Bénédiction</p>
      <figure class="verse">
        <blockquote><p class="verse__text"><span class="q">«</span>\u00a0{_esc_portal_inline(spec["conclusion"]["benediction"]["text"])}\u00a0<span class="q">»</span></p></blockquote>
        <figcaption class="verse__ref"><span class="nw">{_esc_plain(spec["conclusion"]["benediction"]["ref"])}</span> · NEG79</figcaption>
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
  <p class="footer__ia">{html.escape(evangile_common.FOOTER_IA_TEXT)}</p>
  <p>{evangile_common.footer_license_html("../../LICENSE")}</p>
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
    evangile_common.atomic_write_text(out_path, out_html)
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
        evangile_common.atomic_write_text(out_path, out_html)
        count += 1
        total_bytes += len(out_html.encode("utf-8"))

    print(
        f"Succès! {count} portails HTML régénérés ({total_bytes:,} octets au total) "
        f"depuis : {specs_dir}"
    )


# --- Analyseur DOM minimal sur html.parser (stdlib) pour extract_portal_spec et verify ---

_VOID_TAGS: frozenset[str] = frozenset(
    {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
)


class _DomNode:
    """Nœud léger construit par html.parser conservant le balisage interne exact."""

    __slots__ = ("tag", "attrs", "raw_start", "children", "void")

    def __init__(self, tag: str, attrs: dict[str, str], raw_start: str = "", void: bool = False) -> None:
        self.tag = tag
        self.attrs = attrs
        self.raw_start = raw_start
        self.children: list[_DomNode | str] = []
        self.void = void

    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    def has_class(self, cls: str) -> bool:
        return cls in self.classes()

    def matches(
        self,
        tag: str | None = None,
        cls: str | None = None,
        id_: str | None = None,
        attrs: dict[str, str] | None = None,
    ) -> bool:
        if tag is not None and self.tag != tag:
            return False
        if cls is not None and not self.has_class(cls):
            return False
        if id_ is not None and self.attrs.get("id") != id_:
            return False
        if attrs:
            for k, v in attrs.items():
                if self.attrs.get(k) != v:
                    return False
        return True

    def find_all(
        self,
        tag: str | None = None,
        cls: str | None = None,
        id_: str | None = None,
        attrs: dict[str, str] | None = None,
        direct_only: bool = False,
    ) -> list[_DomNode]:
        out: list[_DomNode] = []
        for ch in self.children:
            if isinstance(ch, _DomNode):
                if ch.matches(tag=tag, cls=cls, id_=id_, attrs=attrs):
                    out.append(ch)
                if not direct_only:
                    out.extend(ch.find_all(tag=tag, cls=cls, id_=id_, attrs=attrs))
        return out

    def find(
        self,
        tag: str | None = None,
        cls: str | None = None,
        id_: str | None = None,
        attrs: dict[str, str] | None = None,
        direct_only: bool = False,
    ) -> _DomNode | None:
        for ch in self.children:
            if isinstance(ch, _DomNode):
                if ch.matches(tag=tag, cls=cls, id_=id_, attrs=attrs):
                    return ch
                if not direct_only:
                    hit = ch.find(tag=tag, cls=cls, id_=id_, attrs=attrs)
                    if hit is not None:
                        return hit
        return None

    def outer_html(self) -> str:
        if self.void:
            return self.raw_start
        return f"{self.raw_start}{self.inner_html()}</{self.tag}>"

    def inner_html(self, *, skip_classes: frozenset[str] = frozenset(), skip_aria_hidden: bool = False) -> str:
        parts: list[str] = []
        for ch in self.children:
            if isinstance(ch, str):
                parts.append(ch)
            else:
                if skip_classes and (ch.classes() & skip_classes):
                    continue
                if skip_aria_hidden and ch.attrs.get("aria-hidden") == "true":
                    continue
                parts.append(ch.outer_html())
        return "".join(parts)

    def inner_inline_unescaped(
        self, *, skip_classes: frozenset[str] = frozenset(), skip_aria_hidden: bool = False
    ) -> str:
        """Reconstruit le contenu inline en déséchappant les nœuds texte (round-trip &amp; -> &)."""
        parts: list[str] = []
        for ch in self.children:
            if isinstance(ch, str):
                parts.append(html.unescape(ch))
            else:
                if skip_classes and (ch.classes() & skip_classes):
                    continue
                if skip_aria_hidden and ch.attrs.get("aria-hidden") == "true":
                    continue
                if ch.void:
                    parts.append(ch.raw_start)
                else:
                    parts.append(f"{ch.raw_start}{ch.inner_inline_unescaped()}</{ch.tag}>")
        return "".join(parts)

    def plain_text(self, *, skip_classes: frozenset[str] = frozenset()) -> str:
        parts: list[str] = []
        for ch in self.children:
            if isinstance(ch, str):
                parts.append(html.unescape(ch))
            else:
                if skip_classes and (ch.classes() & skip_classes):
                    continue
                parts.append(ch.plain_text(skip_classes=skip_classes))
        return "".join(parts)


class _DomBuilder(HTMLParser):
    """Parseur HTML stdlib bâtissant un arbre _DomNode sans altérer les entités brutes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.root = _DomNode("#document", {})
        self.stack: list[_DomNode] = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): html.unescape(v or "") for k, v in attrs}
        raw_start = self.get_starttag_text() or f"<{tag}>"
        is_void = t in _VOID_TAGS
        node = _DomNode(t, attr_map, raw_start=raw_start, void=is_void)
        self.stack[-1].children.append(node)
        if not is_void:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): html.unescape(v or "") for k, v in attrs}
        raw_start = self.get_starttag_text() or f"<{tag}/>"
        node = _DomNode(t, attr_map, raw_start=raw_start, void=True)
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == t:
                del self.stack[idx:]
                return

    def handle_data(self, data: str) -> None:
        self.stack[-1].children.append(data)

    def handle_entityref(self, name: str) -> None:
        self.stack[-1].children.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.stack[-1].children.append(f"&#{name};")


def _parse_dom(html_text: str) -> _DomNode:
    builder = _DomBuilder()
    builder.feed(html_text)
    builder.close()
    return builder.root


def _require_node(node: _DomNode | None, label: str, book_name: str) -> _DomNode:
    if node is None:
        raise ValueError(f"[{book_name}] Champ introuvable lors de l'extraction du portail : {label}")
    return node


def _extract_quoted_inline(node: _DomNode) -> str:
    """Extrait le contenu entre <span class="q">«</span>\\u00a0...\\u00a0<span class="q">»</span>."""
    raw = node.inner_inline_unescaped(skip_classes=frozenset({"q"}))
    return raw.strip("\u00a0")


def _extract_verse_figure(fig: _DomNode, label: str, book_name: str) -> dict[str, str]:
    bq = _require_node(fig.find(tag="blockquote"), f"{label}.blockquote", book_name)
    p = _require_node(bq.find(tag="p"), f"{label}.p", book_name)
    fc = _require_node(fig.find(tag="figcaption"), f"{label}.figcaption", book_name)
    nw = _require_node(fc.find(tag="span", cls="nw"), f"{label}.ref", book_name)
    return {
        "text": _extract_quoted_inline(p),
        "ref": nw.plain_text().strip(),
    }


def extract_portal_spec(html_text: str, book: dict[str, Any]) -> dict[str, Any]:
    """Extrait sans perte la spécification JSON complète depuis un portail <Livre>/index.html via html.parser."""
    text = html_text.replace("\r\n", "\n").replace("\r", "\n")
    dom = _parse_dom(text)
    bname = book["name"]
    n_chapters = book["chapters"]
    range_suffix = f"1-{n_chapters}" if n_chapters > 1 else "1"
    range_label = f"{bname} {range_suffix}"
    de_livre = preposition_de(bname)

    meta_node = _require_node(
        dom.find(tag="meta", attrs={"name": "description"}), "meta_description", bname
    )
    meta_desc = meta_node.attrs.get("content", "")

    header = _require_node(dom.find(tag="header", cls="tete"), "header.tete", bname)
    series_title = _require_node(header.find(tag="h1"), "series_title", bname).plain_text().strip()
    series_phrase = (
        _require_node(header.find(tag="span", cls="tete__phrase"), "series_phrase", bname)
        .plain_text()
        .strip()
    )
    hv_fig = _require_node(header.find(tag="figure", cls="tete__verset"), "header_verse", bname)
    header_verse = _extract_verse_figure(hv_fig, "header_verse", bname)

    # Carte « Recherche sur tout le livre »
    rc_art = _require_node(
        dom.find(tag="article", cls="carte", attrs={"aria-labelledby": "carte-recherche"}),
        "book_card",
        bname,
    )
    research_date_fr = (
        _require_node(rc_art.find(tag="span", cls="carte__date"), "research_date_fr", bname)
        .plain_text()
        .strip()
    )
    book_card = {
        "summary_html": _require_node(
            rc_art.find(tag="p", cls="carte__texte"), "book_card.summary_html", bname
        ).inner_html().strip(),
        "question_html": _require_node(
            rc_art.find(tag="p", cls="carte__question"), "book_card.question_html", bname
        ).inner_html().strip(),
    }

    # Carte « Plan de série »
    pc_art = _require_node(
        dom.find(tag="article", cls="carte", attrs={"aria-labelledby": "carte-plan"}),
        "plan_card",
        bname,
    )
    date_fr = (
        _require_node(pc_art.find(tag="span", cls="carte__date"), "date_fr", bname)
        .plain_text()
        .strip()
    )
    plan_card = {
        "heading": _require_node(
            pc_art.find(tag="h3", id_="carte-plan"), "plan_card.heading", bname
        ).plain_text().strip(),
        "summary_html": _require_node(
            pc_art.find(tag="p", cls="carte__texte"), "plan_card.summary_html", bname
        ).inner_html().strip(),
    }
    duree_p = _require_node(pc_art.find(tag="p", cls="carte__duree"), "duree_html", bname)
    duree_html = duree_p.inner_html(skip_classes=frozenset({"etiquette", "vh"})).strip()

    # Mouvements
    mv_sec = _require_node(dom.find(tag="section", cls="mouvements"), "mouvements", bname)
    movements_heading = (
        _require_node(mv_sec.find(tag="h3", id_="mouvements-titre"), "movements_heading", bname)
        .plain_text()
        .strip()
    )
    mv_ol = _require_node(mv_sec.find(tag="ol", cls="mv"), "movements.ol", bname)
    movements: list[dict[str, str]] = []
    for li in mv_ol.find_all(tag="li", direct_only=True):
        mv_ref_span = _require_node(li.find(tag="span", cls="mv__ref"), "movements.ref", bname)
        mv_lib_span = _require_node(li.find(tag="span", cls="mv__lib"), "movements.label", bname)
        movements.append(
            {
                "ref": mv_ref_span.plain_text().strip(),
                "label": mv_lib_span.inner_inline_unescaped().strip(),
            }
        )
    if not movements:
        raise ValueError(f"[{bname}] Liste movements vide")

    # Section sermons
    serm_sec = _require_node(dom.find(tag="section", id_="sermons"), "sermons_section", bname)
    sermons_section = {
        "heading": _require_node(
            serm_sec.find(tag="h2", id_="sermons-titre"), "sermons_section.heading", bname
        ).plain_text().strip(),
        "lead_html": _require_node(
            serm_sec.find(tag="p", cls="lead"), "sermons_section.lead_html", bname
        ).inner_html().strip(),
        "question_html": _require_node(
            serm_sec.find(tag="p", cls="question"), "sermons_section.question_html", bname
        ).inner_html().strip(),
    }

    # Sommaire (titres courts des blocs)
    som_nav = _require_node(serm_sec.find(tag="nav", cls="sommaire-nav"), "sommaire-nav", bname)
    som_blocks: list[tuple[str, str]] = []
    for li in som_nav.find_all(tag="li", cls="sommaire__bloc"):
        s_ch = _require_node(li.find(tag="span", cls="sommaire__ch"), "sommaire__ch", bname)
        s_tit = _require_node(li.find(tag="span", cls="sommaire__titre"), "sommaire__titre", bname)
        som_blocks.append((s_ch.plain_text().strip(), s_tit.plain_text().strip()))

    # Conclusion & rappel
    concl_sec = _require_node(dom.find(tag="section", id_="conclusion"), "conclusion", bname)
    rappel_ol = _require_node(concl_sec.find(tag="ol", cls="rappel"), "conclusion.rappel", bname)
    rappel_map: dict[int, str] = {}
    for li in rappel_ol.find_all(tag="li", direct_only=True):
        a = _require_node(li.find(tag="a"), "rappel.a", bname)
        m_href = re.fullmatch(r"#sermon-(\d+)", a.attrs.get("href", ""))
        if not m_href:
            raise ValueError(f"[{bname}] Lien rappel inattendu : {a.attrs.get('href')!r}")
        rt = _require_node(a.find(tag="span", cls="rappel__t"), "rappel__t", bname)
        rappel_map[int(m_href.group(1))] = rt.plain_text().strip()

    # Blocs et sermons
    bloc_nodes = serm_sec.find_all(tag="section", cls="bloc")
    if not bloc_nodes:
        raise ValueError(f"[{bname}] Aucun bloc structurel trouvé")
    if len(bloc_nodes) != len(som_blocks):
        raise ValueError(
            f"[{bname}] Décalage blocs ({len(bloc_nodes)}) vs sommaire ({len(som_blocks)})"
        )

    blocks: list[dict[str, Any]] = []
    seen_nums: list[int] = []
    for idx, bloc_node in enumerate(bloc_nodes):
        som_ch, short_title = som_blocks[idx]
        h3 = _require_node(bloc_node.find(tag="h3", cls="bloc__titre"), f"bloc-{idx + 1}.h3", bname)
        ch_label = _require_node(h3.find(tag="span", cls="bloc__ch"), "bloc__ch", bname).plain_text().strip()
        full_title = _require_node(h3.find(tag="span", cls="bloc__nom"), "bloc__nom", bname).plain_text().strip()

        sermons_ol = _require_node(bloc_node.find(tag="ol", cls="sermons"), f"bloc-{idx + 1}.sermons", bname)
        sermon_lis = sermons_ol.find_all(tag="li", cls="sermon", direct_only=True)
        if not sermon_lis:
            raise ValueError(f"[{bname}] Aucun sermon trouvé dans le bloc {idx + 1}")

        sermons_list: list[dict[str, Any]] = []
        for s_li in sermon_lis:
            m_sid = re.fullmatch(r"sermon-(\d+)", s_li.attrs.get("id", ""))
            if not m_sid:
                raise ValueError(f"[{bname}] Attribut id de sermon invalide : {s_li.attrs.get('id')!r}")
            snum = int(m_sid.group(1))
            seen_nums.append(snum)

            h4 = _require_node(s_li.find(tag="h4", cls="s-titre"), f"sermon-{snum}.h4", bname)
            a_title = _require_node(h4.find(tag="a"), f"sermon-{snum}.title", bname)
            stitle = a_title.inner_inline_unescaped(skip_classes=frozenset({"vh"})).strip()

            gty_range = _require_node(
                s_li.find(tag="p", cls="s-gty"), f"sermon-{snum}.gty_range", bname
            ).inner_inline_unescaped().strip()

            phrase_span = _require_node(
                s_li.find(tag="span", cls="s-phrase__txt"), f"sermon-{snum}.phrase", bname
            )
            phrase = phrase_span.plain_text(skip_classes=frozenset({"q"})).strip("\u00a0")

            kv_fig = s_li.find(tag="figure", cls="verse") or s_li.find(tag="figure", cls="verset")
            key_verse = _extract_verse_figure(
                _require_node(kv_fig, f"sermon-{snum}.key_verse", bname),
                f"sermon-{snum}.key_verse",
                bname,
            )

            central_idea = _require_node(
                s_li.find(tag="p", cls="idee"), f"sermon-{snum}.central_idea", bname
            ).inner_inline_unescaped().strip()

            etapes_ol = _require_node(s_li.find(tag="ol", cls="etapes"), f"sermon-{snum}.steps", bname)
            steps: list[dict[str, str]] = []
            for st_li in etapes_ol.find_all(tag="li", direct_only=True):
                st_num = _require_node(st_li.find(tag="span", cls="etape__num"), "etape__num", bname)
                st_nom = _require_node(st_li.find(tag="span", cls="etape__nom"), "etape__nom", bname)
                st_ref = _require_node(st_li.find(tag="span", cls="etape__ref"), "etape__ref", bname)
                steps.append(
                    {
                        "num": st_num.plain_text().strip(),
                        "name": st_nom.plain_text().strip(),
                        "ref": st_ref.inner_inline_unescaped().strip(),
                    }
                )
            if not steps:
                raise ValueError(f"[{bname}] Sermon {snum} : aucune étape extraite")

            gty_note_node = s_li.find(tag="p", cls="repli__note")
            gty_note_html = gty_note_node.inner_html().strip() if gty_note_node is not None else ""

            gty_sermons: list[dict[str, str]] = []
            gty_ul = s_li.find(tag="ul", cls="gty")
            if gty_ul is not None:
                for g_li in gty_ul.find_all(tag="li", direct_only=True):
                    g_code = _require_node(g_li.find(tag="span", cls="gty__code"), "gty__code", bname)
                    g_tit = _require_node(g_li.find(tag="span", cls="gty__titre"), "gty__titre", bname)
                    g_ref = _require_node(g_li.find(tag="span", cls="gty__ref"), "gty__ref", bname)
                    gty_sermons.append(
                        {
                            "code": g_code.plain_text().strip(),
                            "title": g_tit.inner_inline_unescaped().strip(),
                            "ref": g_ref.plain_text().strip(),
                        }
                    )

            transition: dict[str, Any] | None = None
            tr_div = s_li.find(tag="div", cls="transition")
            if tr_div is not None:
                tr_text = _require_node(
                    tr_div.find(tag="p", cls="transition__texte"),
                    f"sermon-{snum}.transition.text",
                    bname,
                ).inner_inline_unescaped().strip()
                tr_a = _require_node(
                    tr_div.find(tag="a", cls="transition__lien"),
                    f"sermon-{snum}.transition.link",
                    bname,
                )
                m_tn = re.fullmatch(r"#sermon-(\d+)", tr_a.attrs.get("href", ""))
                if not m_tn:
                    raise ValueError(f"[{bname}] Sermon {snum} : lien transition invalide")
                tr_label = html.unescape(tr_a.inner_html(skip_aria_hidden=True)).strip()
                m_tt = re.match(r"Vers le dimanche \d+\u00a0:\s*(.*)$", tr_label)
                if not m_tt:
                    raise ValueError(f"[{bname}] Sermon {snum} : libellé transition inattendu : {tr_label!r}")
                transition = {
                    "text": tr_text,
                    "next_num": int(m_tn.group(1)),
                    "next_title": m_tt.group(1),
                }

            if snum not in rappel_map:
                raise ValueError(f"[{bname}] Sermon {snum} absent de .rappel")

            s_obj: dict[str, Any] = {
                "num": snum,
                "title": stitle,
                "gty_range": gty_range,
                "phrase": phrase,
                "key_verse": key_verse,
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

    concl_heading = (
        _require_node(concl_sec.find(tag="h2", id_="conclusion-titre"), "conclusion.heading", bname)
        .plain_text()
        .strip()
    )
    bened_div = _require_node(concl_sec.find(tag="div", cls="benediction"), "conclusion.benediction", bname)
    bened_fig = bened_div.find(tag="figure", cls="verse") or bened_div.find(tag="figure", cls="verset")
    benediction = _extract_verse_figure(
        _require_node(bened_fig, "conclusion.benediction.figure", bname),
        "conclusion.benediction",
        bname,
    )
    conclusion = {
        "heading": concl_heading,
        "benediction": benediction,
    }

    pied_footer = _require_node(dom.find(tag="footer", cls="pied"), "footer.pied", bname)
    pied_ps = pied_footer.find_all(tag="p", direct_only=True)
    std_pied_meta = (
        f'Étude {de_livre}<span class="nw">{html.escape(range_label)}</span> · '
        f'Recherches exégétiques et plan de série du <span class="nw">{html.escape(date_fr)}</span>'
    )
    pied_meta_html = pied_ps[1].inner_html().strip() if len(pied_ps) >= 2 else std_pied_meta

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
        evangile_common.atomic_write_text(spec_path, payload)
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


# --- Vérification durcie (cmd_verify) : 8 angles morts PROTO-04 + script mixte ---


class _HtmlAuditParser(HTMLParser):
    """Collecte tous les attributs id (avec doublons) et liens relatifs (href/src) d'un fichier HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.hrefs: list[str] = []
        self.srcs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        for k, v in attrs:
            kl = k.lower()
            if kl == "id":
                self.ids.append("" if v is None else v)
            elif kl == "href" and t in ("a", "link", "area") and v is not None:
                self.hrefs.append(v)
            elif kl == "src" and t in ("img", "script", "source") and v is not None:
                self.srcs.append(v)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)


def _exists_case_sensitive(
    base_dir: Path,
    rel_posix: str,
    dir_cache: dict[Path, set[str]],
) -> Path | None:
    """Résout rel_posix depuis base_dir en vérifiant la casse exacte de chaque segment (même sous Windows)."""
    cur = base_dir.resolve()
    for seg in rel_posix.split("/"):
        if not seg or seg == ".":
            continue
        if seg == "..":
            cur = cur.parent
            continue
        if not cur.is_dir():
            return None
        entries = dir_cache.get(cur)
        if entries is None:
            try:
                entries = set(os.listdir(cur))
            except OSError:
                return None
            dir_cache[cur] = entries
        if seg not in entries:
            return None
        cur = cur / seg
    return cur if cur.exists() else None


def _md_heading_slug(title: str) -> str:
    """Calcule l'ancre Markdown/GitHub/Pandoc standard d'un titre."""
    s = re.sub(r"[`*_~]", "", title)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _check_pdf_integrity(pdf_path: Path, rel: str, errors: list[str]) -> None:
    """Vérifie l'en-tête %PDF-, la fin %%EOF, la lecture PyMuPDF et l'absence de \\x00 / .notdef."""
    try:
        raw = pdf_path.read_bytes()
    except OSError as exc:
        errors.append(f"PDF illisible ({rel}) : {exc}")
        return
    if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-2048:]:
        errors.append(f"PDF structurellement invalide (%PDF-/%%EOF absent) : {rel}")
        return
    if pymupdf is None:
        return
    try:
        doc = pymupdf.open(str(pdf_path))
        try:
            if len(doc) == 0:
                errors.append(f"PDF sans aucune page : {rel}")
                return
            null_count = 0
            for page in doc:
                txt = page.get_text("text")
                null_count += txt.count("\x00")
            if null_count > 0:
                errors.append(
                    f"PDF contenant des glyphes .notdef (\\x00) dans {rel} : {null_count} occurrence(s)"
                )
        finally:
            doc.close()
    except Exception as exc:
        errors.append(f"PDF corrompu (échec PyMuPDF) dans {rel} : {exc}")


def _check_chapter_verses_coverage(
    data: dict[str, Any],
    book: dict[str, Any],
    ch_num: int,
    rel: str,
    errors: list[str],
) -> None:
    """Vérifie que le tableau verses d'un chapitre couvre exactement 1..V_max NEG79 sans omission ni regroupement."""
    verses = data.get("verses")
    if not isinstance(verses, list) or not verses:
        errors.append(f"Tableau 'verses' vide ou manquant dans {rel}")
        return

    bname = book["name"]
    actual_nums: list[int] = []
    for idx, item in enumerate(verses):
        if not isinstance(item, dict):
            errors.append(f"verses[{idx}] invalide dans {rel}")
            continue
        v_text = str(item.get("text", "")).strip()
        v_ref = str(item.get("ref", "")).strip()
        if not v_text:
            errors.append(f"Verset vide à verses[{idx}] dans {rel}")
        m = re.fullmatch(rf"{re.escape(bname)}\s+{ch_num}\.(\d+)", v_ref)
        if not m:
            errors.append(
                f"Référence de verset non individuelle ou mal formée dans {rel} : {v_ref!r} "
                f"(attendu '{bname} {ch_num}.<n>')"
            )
            continue
        actual_nums.append(int(m.group(1)))

    expected_nums = evangile_common.expected_chapter_verses(book["num"], ch_num)
    if expected_nums is not None and actual_nums != expected_nums:
        missing = sorted(set(expected_nums) - set(actual_nums))
        extra = sorted(set(actual_nums) - set(expected_nums))
        errors.append(
            f"Couverture de versets NEG79 incomplète ou non conforme dans {rel} : "
            f"{len(actual_nums)}/{len(expected_nums)} versets "
            f"(manquants={missing[:10]}, en trop={extra[:10]})"
        )


def cmd_verify(args: argparse.Namespace) -> None:
    book_dir = Path(args.book_dir).resolve()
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
    chapter_json_map: dict[str, int] = {}
    for i in range(1, n_chapters + 1):
        prefix = f"{i:0{pad}d}-{slug}-{i}"
        for ext in ("json", "md", "html", "pdf"):
            rel = f"{prefix}/Recherche-MacArthur-{slug}-{i}.{ext}"
            expected.append(rel)
            if ext == "json":
                chapter_json_map[rel] = i

    expected_set = set(expected)
    errors: list[str] = []
    dir_cache: dict[Path, set[str]] = {}

    # 1. Existence, non-vacuité et casse exacte des 4*N+7 fichiers attendus
    for rel in expected:
        resolved = _exists_case_sensitive(book_dir, rel, dir_cache)
        if resolved is None:
            errors.append(f"Fichier manquant (ou casse incorrecte) : {rel}")
        elif resolved.stat().st_size == 0:
            errors.append(f"Fichier vide : {rel}")

    # 2. Détection de tout fichier orphelin / inattendu dans book_dir (angle mort #1)
    if book_dir.is_dir():
        for root_str, _dirs, files in os.walk(book_dir):
            root_path = Path(root_str)
            for fname in files:
                rel_posix = (root_path / fname).relative_to(book_dir).as_posix()
                if rel_posix not in expected_set:
                    errors.append(f"Fichier orphelin inattendu : {rel_posix}")

    # 3. Contrôles PDF structurels + PyMuPDF .notdef (angle mort #2)
    for rel in expected:
        if rel.endswith(".pdf"):
            p = book_dir / rel
            if p.exists() and p.stat().st_size > 0:
                _check_pdf_integrity(p, rel, errors)

    # 4. Tirets cadratins (\u2014), script mixte latin/grec, et parsing JSON systématique (angles morts #6, #7, #9)
    parsed_jsons: dict[str, dict[str, Any]] = {}
    for rel in expected:
        p = book_dir / rel
        if not p.exists():
            continue
        if rel.endswith((".json", ".md", ".html")):
            txt = p.read_text(encoding="utf-8")
            if "\u2014" in txt:
                errors.append(f"Tiret cadratin (\\u2014) détecté dans : {rel}")
            mixed = evangile_common.find_mixed_script_tokens(txt)
            if mixed:
                errors.append(
                    f"Mot à script mixte latin/grec détecté dans {rel} : {', '.join(sorted(set(mixed)))}"
                )
            if rel.endswith(".json"):
                try:
                    j_obj = json.loads(txt)
                except json.JSONDecodeError as exc:
                    errors.append(f"JSON invalide dans {rel} : {exc}")
                    continue
                if not isinstance(j_obj, dict):
                    errors.append(f"Objet JSON racine attendu dans {rel}")
                    continue
                parsed_jsons[rel] = j_obj
                if rel in chapter_json_map:
                    _check_chapter_verses_coverage(j_obj, book, chapter_json_map[rel], rel, errors)
                else:
                    # Sommaire : tableau verses non vide requis
                    sv = j_obj.get("verses")
                    if not isinstance(sv, list) or not sv:
                        errors.append(f"Tableau 'verses' vide ou manquant dans {rel}")

    # 5. Recoupement textuel NEG79 si --verses fourni
    if args.verses:
        vdata = json.loads(Path(args.verses).read_text(encoding="utf-8"))
        full_book_neg = " ".join(clean_neg(vdata[k]["NEG79_BG"]) for k in vdata)
        full_book_raw = " ".join(vdata[k]["NEG79_BG"] for k in vdata)
        for rel, j in parsed_jsons.items():
            kv = j.get("key_verse", {}).get("text", "")
            if kv and kv not in full_book_neg and kv not in full_book_raw:
                errors.append(f"key_verse non conforme à la NEG79 dans {rel} : {kv}")
            for v_item in j.get("verses", []):
                vt = v_item.get("text", "") if isinstance(v_item, dict) else ""
                if not vt or (vt not in full_book_neg and vt not in full_book_raw):
                    errors.append(f"Verset {v_item.get('ref') if isinstance(v_item, dict) else '?'} non conforme dans {rel} : {vt}")

    # 6. Audit HTML complet : index.html + TOUTES les feuilles HTML (angles morts #3, #4, #5)
    html_ids_cache: dict[Path, set[str]] = {}

    def _get_html_ids(target_html: Path) -> set[str]:
        resolved = target_html.resolve()
        cached = html_ids_cache.get(resolved)
        if cached is not None:
            return cached
        p_audit = _HtmlAuditParser()
        p_audit.feed(resolved.read_text(encoding="utf-8"))
        p_audit.close()
        id_set = {i for i in p_audit.ids if i}
        html_ids_cache[resolved] = id_set
        return id_set

    for rel in expected:
        if not rel.endswith(".html"):
            continue
        html_path = book_dir / rel
        if not html_path.exists():
            continue
        parser = _HtmlAuditParser()
        parser.feed(html_path.read_text(encoding="utf-8"))
        parser.close()

        # Unicité des id (compteur, pas set)
        id_counts = Counter(parser.ids)
        for id_val, cnt in id_counts.items():
            if id_val == "":
                errors.append(f"Attribut id vide dans {rel}")
            elif cnt > 1:
                errors.append(f"Attribut id dupliqué dans {rel} : {id_val!r} ({cnt}×)")
        own_ids = {i for i in parser.ids if i}
        html_ids_cache[html_path.resolve()] = own_ids

        # Vérification des liens href et src avec résolution sensible à la casse
        for href in parser.hrefs:
            if href.startswith(("http://", "https://", "mailto:", "tel:")):
                continue
            if href.startswith("#"):
                aid = href[1:]
                if aid not in own_ids:
                    errors.append(f"Ancre interne introuvable dans {rel} : {href}")
                continue
            parts = href.split("#", 1)
            rel_target = urllib.parse.unquote(parts[0])
            target_file = _exists_case_sensitive(html_path.parent, rel_target, dir_cache)
            if target_file is None:
                errors.append(f"Lien relatif brisé (ou casse incorrecte) dans {rel} : {href}")
            elif len(parts) == 2 and parts[1] and target_file.suffix.lower() == ".html":
                target_ids = _get_html_ids(target_file)
                if parts[1] not in target_ids:
                    errors.append(f"Ancre cible #{parts[1]} introuvable dans {parts[0]} (depuis {rel})")

        for src in parser.srcs:
            if src.startswith(("http://", "https://", "data:")):
                continue
            rel_target = urllib.parse.unquote(src.split("#", 1)[0].split("?", 1)[0])
            if rel_target and _exists_case_sensitive(html_path.parent, rel_target, dir_cache) is None:
                errors.append(f"Ressource src introuvable (ou casse incorrecte) dans {rel} : {src}")

    # 7. Liens et ancres #fragment dans Plan-Serie-*.md (angle mort #8 + casse stricte)
    md_path = book_dir / f"Plan-Serie-{slug}-{range_suffix}.md"
    if md_path.exists():
        md_txt = md_path.read_text(encoding="utf-8")
        md_heading_slugs = {
            _md_heading_slug(m.group(1))
            for m in re.finditer(r"^#{1,6}\s+(.+)$", md_txt, re.M)
        }
        for m_chevrons, m_simple in re.findall(r"\]\(<([^>]+)>\)|\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", md_txt):
            m_target = m_chevrons or m_simple
            if m_target.startswith(("http://", "https://", "mailto:")):
                continue
            parts = m_target.split("#", 1)
            cible = urllib.parse.unquote(parts[0])
            frag = urllib.parse.unquote(parts[1]) if len(parts) == 2 else ""
            if not cible:
                if frag and frag not in md_heading_slugs:
                    errors.append(f"Ancre interne brisée dans {md_path.name} : #{frag}")
                continue
            target_file = _exists_case_sensitive(book_dir, cible, dir_cache)
            if target_file is None:
                errors.append(f"Lien brisé (ou casse incorrecte) dans {md_path.name} : {m_target}")
            elif frag and target_file.suffix.lower() == ".html":
                target_ids = _get_html_ids(target_file)
                if frag not in target_ids:
                    errors.append(
                        f"Ancre #{frag} introuvable dans {cible} (depuis {md_path.name})"
                    )
            elif frag and target_file.suffix.lower() == ".md":
                t_md = target_file.read_text(encoding="utf-8")
                t_slugs = {
                    _md_heading_slug(hm.group(1))
                    for hm in re.finditer(r"^#{1,6}\s+(.+)$", t_md, re.M)
                }
                if frag not in t_slugs:
                    errors.append(
                        f"Ancre Markdown #{frag} introuvable dans {cible} (depuis {md_path.name})"
                    )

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
    evangile_common.atomic_write_text(
        out_path,
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
    )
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
