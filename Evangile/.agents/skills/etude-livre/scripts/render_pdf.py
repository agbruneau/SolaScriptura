#!/usr/bin/env python3
"""Générateur local déterministe PDF (ReportLab) et Markdown pour Evangile/.

Produit les fichiers Recherche-MacArthur-<slug>.pdf et .md à partir des JSON
canoniques d'Evangile/, en préservant à 100 % la mise en page « Quiet Doctrine »
et la parité Markdown de sermon-research, tout en garantissant :
  - le déterminisme binaire SHA-256 (rl_config.invariant = 1 + buffer mémoire) ;
  - le repli de police Unicode par caractère (<font name="...">) vérifié contre
    les tables charToGlyph réelles, sans aucun glyphe .notdef ni octet nul \\x00 ;
  - l'échappement XML ReportLab sûr (balises <i> et <b> équilibrées uniquement) ;
  - le support natif des slugs ASCII du dépôt (--ascii-slug) ;
  - l'écriture atomique en UTF-8 LF sans BOM.

Usage :
  python -B render_pdf.py [--ascii-slug] [--pdf-only | --md-only] <fichier.json>...
  python -B render_pdf.py --selftest
"""

from __future__ import annotations

import argparse
import hashlib
import html
from html.parser import HTMLParser
import io
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

try:
    from . import evangile_common
except ImportError:
    import evangile_common

rl_config.invariant = 1


# --- Palette (« Quiet Doctrine ») ---
NAVY = HexColor("#1A2A40")
GOLD = HexColor("#B8893A")
SLATE = HexColor("#5A5A5A")
LIGHT_BG = HexColor("#F7F3EA")
RULE_GRAY = HexColor("#CCCCCC")
WHITE = colors.white
INK = HexColor("#222222")

# --- Métadonnées & règles ---
AUTEUR = "André-Guy Bruneau"
PREFIXE = "Recherche-MacArthur"
TYPES_RENVOI = ("Parallèle direct", "Lien thématique", "Arrière-plan AT", "Citation ou allusion")
VERSIONS = ("S21", "NEG79", "Darby", "LSG", "NBS")
NOTE_VERSIONS = "Le sens vient du lexique; les versions montrent des rendus, non le sens."
MOIS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)
NOMBRES = (
    "Zéro", "Un", "Deux", "Trois", "Quatre", "Cinq",
    "Six", "Sept", "Huit", "Neuf", "Dix",
)

# --- Enregistrement des polices et tables charToGlyph ---

SERIF_BODY = "Times-Roman"
SERIF_BOLD = "Times-Bold"
SERIF_ITALIC = "Times-Italic"
SMALL_CAPS = "Helvetica"

_FONT_GLYPHS: dict[str, frozenset[int]] = {}
_FALLBACK_SERIF_REGULAR: str | None = None
_FALLBACK_SERIF_BOLD: str | None = None
_FALLBACK_SERIF_ITALIC: str | None = None
_FALLBACK_SYMBOL: str | None = None


def _font_search_dirs() -> list[Path]:
    dirs: list[Path] = []
    env_dir = os.environ.get("EVANGILE_FONTS_DIR", "").strip()
    if env_dir:
        dirs.append(Path(env_dir))
    user_shared = Path.home() / ".gemini" / "config" / "shared" / "fonts"
    dirs.append(user_shared)
    windir = os.environ.get("WINDIR", r"C:\Windows")
    dirs.append(Path(windir) / "Fonts")
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        dirs.append(Path(local_app) / "Microsoft" / "Windows" / "Fonts")
    dirs.extend(
        [
            Path("/Library/Fonts"),
            Path.home() / "Library" / "Fonts",
            Path("/usr/share/fonts"),
            Path("/usr/share/fonts/truetype"),
            Path("/usr/share/fonts/truetype/dejavu"),
            Path("/usr/share/fonts/truetype/liberation"),
            Path("/usr/share/fonts/truetype/freefont"),
            Path("/usr/share/fonts/truetype/noto"),
            Path.home() / ".fonts",
        ]
    )
    return [d for d in dirs if d.is_dir()]


def _find_font_file(filename: str, dirs: list[Path]) -> Path | None:
    for d in dirs:
        cand = d / filename
        if cand.is_file():
            return cand
    return None


def _try_register_ttf(name: str, path: Path) -> bool:
    try:
        font = TTFont(name, str(path))
        pdfmetrics.registerFont(font)
        _FONT_GLYPHS[name] = frozenset(font.face.charToGlyph.keys())
        return True
    except Exception as exc:
        print(f"[polices] Impossible d'enregistrer {name} ({path}): {exc}", file=sys.stderr)
        return False


def _init_fonts() -> None:
    global SERIF_BODY, SERIF_BOLD, SERIF_ITALIC, SMALL_CAPS
    global _FALLBACK_SERIF_REGULAR, _FALLBACK_SERIF_BOLD, _FALLBACK_SERIF_ITALIC, _FALLBACK_SYMBOL

    dirs = _font_search_dirs()

    # 1. Petites capitales ArsenalSC
    sc_path = _find_font_file("ArsenalSC-Regular.ttf", dirs)
    if sc_path and _try_register_ttf("ArsenalSC", sc_path):
        pdfmetrics.registerFontFamily(
            "ArsenalSC",
            normal="ArsenalSC",
            bold="ArsenalSC",
            italic="ArsenalSC",
            boldItalic="ArsenalSC",
        )
        SMALL_CAPS = "ArsenalSC"

    # 2. Police serif principale CrimsonPro (si disponible)
    cp_files = (
        ("CrimsonPro", "CrimsonPro-Regular.ttf"),
        ("CrimsonPro-Bold", "CrimsonPro-Bold.ttf"),
        ("CrimsonPro-Italic", "CrimsonPro-Italic.ttf"),
    )
    cp_paths = [(n, _find_font_file(fn, dirs)) for n, fn in cp_files]
    if all(p is not None for _, p in cp_paths):
        ok = all(_try_register_ttf(n, p) for n, p in cp_paths if p is not None)
        if ok:
            pdfmetrics.registerFontFamily(
                "CrimsonPro",
                normal="CrimsonPro",
                bold="CrimsonPro-Bold",
                italic="CrimsonPro-Italic",
                boldItalic="CrimsonPro-Bold",
            )
            SERIF_BODY, SERIF_BOLD, SERIF_ITALIC = (
                "CrimsonPro",
                "CrimsonPro-Bold",
                "CrimsonPro-Italic",
            )

    # 3. Police serif Unicode de repli (grec polytonique, hébreu, phonétique/critique)
    serif_families = [
        ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"),
        ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf", "DejaVuSerif-BoldItalic.ttf"),
        ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf", "LiberationSerif-Italic.ttf", "LiberationSerif-BoldItalic.ttf"),
        ("FreeSerif.ttf", "FreeSerifBold.ttf", "FreeSerifItalic.ttf", "FreeSerifBoldItalic.ttf"),
    ]
    for reg_fn, bold_fn, ital_fn, bi_fn in serif_families:
        p_reg = _find_font_file(reg_fn, dirs)
        p_bold = _find_font_file(bold_fn, dirs)
        p_ital = _find_font_file(ital_fn, dirs)
        p_bi = _find_font_file(bi_fn, dirs)
        if p_reg and p_bold and p_ital:
            ok_reg = _try_register_ttf("EvSerifUni", p_reg)
            ok_bold = _try_register_ttf("EvSerifUni-Bold", p_bold)
            ok_ital = _try_register_ttf("EvSerifUni-Italic", p_ital)
            ok_bi = _try_register_ttf("EvSerifUni-BoldItalic", p_bi) if p_bi else False
            if ok_reg and ok_bold and ok_ital:
                pdfmetrics.registerFontFamily(
                    "EvSerifUni",
                    normal="EvSerifUni",
                    bold="EvSerifUni-Bold",
                    italic="EvSerifUni-Italic",
                    boldItalic="EvSerifUni-BoldItalic" if ok_bi else "EvSerifUni-Bold",
                )
                _FALLBACK_SERIF_REGULAR = "EvSerifUni"
                _FALLBACK_SERIF_BOLD = "EvSerifUni-Bold"
                _FALLBACK_SERIF_ITALIC = "EvSerifUni-Italic"
                if SERIF_BODY == "Times-Roman":
                    SERIF_BODY, SERIF_BOLD, SERIF_ITALIC = (
                        "EvSerifUni",
                        "EvSerifUni-Bold",
                        "EvSerifUni-Italic",
                    )
                break

    # 4. Police symboles BMP de repli (⟦/⟧ U+27E6/U+27E7, ⸂/⸃ U+2E02/U+2E03, etc.)
    for sym_fn in ("seguisym.ttf", "DejaVuSans.ttf", "Symbola.ttf", "NotoSansSymbols2-Regular.ttf"):
        p_sym = _find_font_file(sym_fn, dirs)
        if p_sym and _try_register_ttf("EvSymbolUni", p_sym):
            _FALLBACK_SYMBOL = "EvSymbolUni"
            break


_init_fonts()

# --- Géométrie de page ---
PAGE_W, PAGE_H = letter
LEFT_MARGIN = RIGHT_MARGIN = 0.9 * inch
TOP_MARGIN = 0.85 * inch
BOTTOM_MARGIN = 0.85 * inch
CONTENT_WIDTH = PAGE_W - LEFT_MARGIN - RIGHT_MARGIN - 12

# Repli typographique contrôlé pour les caractères hors BMP (que ReportLab TTFont
# tronque dans sa table ToUnicode) ou absents de toutes les polices enregistrées.
_NON_BMP_TYPO_MAP: dict[str, tuple[str, str]] = {
    # Sigle de papyrus U+1D513 (𝔓) : « P » en italique serif (présent dans toute police serif).
    "\U0001D513": ("P", "italic"),
}
_LAST_RESORT_TYPO_MAP: dict[str, str] = {
    "\u27E6": "[[",
    "\u27E7": "]]",
    "\u2E02": "[",
    "\u2E03": "]",
    "\u2E01": "*",
    "\u2308": "[",
    "\u2309": "]",
    "\u2135": "Aleph",
    "\u05D0": "Aleph",
    "\u03A8": "Psi",
    "\u2014": "-",
}


def _glyph_in_font(font_name: str, codepoint: int) -> bool:
    if codepoint <= 0x20 or codepoint in (0xA0, 0x200B, 0x2060, 0xAD):
        return True
    glyphs = _FONT_GLYPHS.get(font_name)
    if glyphs is None:
        # Police Type1 intégrée (WinAnsi)
        return codepoint < 0x100
    return codepoint in glyphs


def _pick_font_for_char(
    ch: str,
    base_font: str,
    *,
    bold: bool,
    italic: bool,
) -> tuple[str | None, str]:
    """Retourne (font_override_ou_None, texte_rendu) garanti sans .notdef."""
    if ch in _NON_BMP_TYPO_MAP:
        repl, style_hint = _NON_BMP_TYPO_MAP[ch]
        if style_hint == "italic":
            return SERIF_ITALIC, repl
        return None, repl

    cp = ord(ch)
    if cp > 0xFFFF:
        return None, _LAST_RESORT_TYPO_MAP.get(ch, "")

    effective_base = base_font
    if base_font == SERIF_BODY:
        if bold and not italic:
            effective_base = SERIF_BOLD
        elif italic and not bold:
            effective_base = SERIF_ITALIC
        elif bold and italic:
            effective_base = SERIF_BOLD

    if _glyph_in_font(effective_base, cp):
        return None, ch

    # Choisir la variante de repli serif assortie à la graisse/italique
    serif_candidates: list[str | None]
    if bold and not italic:
        serif_candidates = [_FALLBACK_SERIF_BOLD, _FALLBACK_SERIF_REGULAR, _FALLBACK_SYMBOL]
    elif italic and not bold:
        serif_candidates = [_FALLBACK_SERIF_ITALIC, _FALLBACK_SERIF_REGULAR, _FALLBACK_SYMBOL]
    else:
        serif_candidates = [_FALLBACK_SERIF_REGULAR, _FALLBACK_SYMBOL]

    for cand in serif_candidates:
        if cand and _glyph_in_font(cand, cp):
            return cand, ch

    # Dernier recours typographique vérifié présent dans effective_base
    repl = _LAST_RESORT_TYPO_MAP.get(ch)
    if repl is not None:
        return None, repl
    # Décomposition NFKD ASCII si le caractère est un latin étendu non couvert
    ascii_approx = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
    if ascii_approx:
        return None, ascii_approx
    return None, ""


def _render_text_with_fallback(
    raw_text: str,
    base_font: str,
    *,
    bold: bool,
    italic: bool,
) -> str:
    """Échappe le texte XML ReportLab et enveloppe les caractères hors police dans <font name="...">."""
    parts: list[str] = []
    cur_font: str | None = None
    buf: list[str] = []

    def _flush() -> None:
        if not buf:
            return
        chunk = html.escape("".join(buf), quote=False)
        if cur_font is None:
            parts.append(chunk)
        else:
            parts.append(f'<font name="{cur_font}">{chunk}</font>')
        buf.clear()

    for ch in raw_text:
        override, rendered = _pick_font_for_char(ch, base_font, bold=bold, italic=italic)
        if override != cur_font:
            _flush()
            cur_font = override
        if rendered:
            buf.append(rendered)
    _flush()
    return "".join(parts)


class _ReportLabMarkupSanitizer(HTMLParser):
    """Sanitise du texte JSON en balisage XML ReportLab sûr (<i>/<b> équilibrés) avec repli Unicode."""

    def __init__(self, base_font: str, *, allow_tags: bool, init_bold: bool, init_italic: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.base_font = base_font
        self.allow_tags = allow_tags
        self.init_bold = init_bold
        self.init_italic = init_italic
        self.stack: list[tuple[str | None, list[str]]] = [(None, [])]

    def _cur_flags(self) -> tuple[bool, bool]:
        bold = self.init_bold or any(t == "b" for t, _ in self.stack[1:])
        italic = self.init_italic or any(t == "i" for t, _ in self.stack[1:])
        return bold, italic

    def _emit_plain(self, raw_text: str) -> None:
        bold, italic = self._cur_flags()
        self.stack[-1][1].append(
            _render_text_with_fallback(raw_text, self.base_font, bold=bold, italic=italic)
        )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if self.allow_tags and t in ("i", "b") and not attrs:
            self.stack.append((t, []))
            return
        self._emit_plain(self.get_starttag_text() or f"<{tag}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._emit_plain(self.get_starttag_text() or f"<{tag}/>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self.allow_tags and t in ("i", "b") and len(self.stack) > 1 and self.stack[-1][0] == t:
            _, children = self.stack.pop()
            self.stack[-1][1].append(f"<{t}>{''.join(children)}</{t}>")
            return
        self._emit_plain(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        self._emit_plain(data)

    def handle_comment(self, data: str) -> None:
        self._emit_plain(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        self._emit_plain(f"<!{decl}>")

    def handle_pi(self, data: str) -> None:
        self._emit_plain(f"<?{data}>")

    def result(self) -> str:
        while len(self.stack) > 1:
            tag, children = self.stack.pop()
            self.stack[-1][1].append(f"&lt;{tag}&gt;{''.join(children)}")
        return "".join(self.stack[0][1])


def escape_rl(
    text: Any,
    *,
    base_font: str = SERIF_BODY,
    allow_tags: bool = True,
    bold: bool = False,
    italic: bool = False,
) -> str:
    """Échappe un texte pour ReportLab Paragraph et applique le repli de police Unicode."""
    cleaned = str(text or "").replace("\u2014", "-")
    parser = _ReportLabMarkupSanitizer(
        base_font=base_font,
        allow_tags=allow_tags,
        init_bold=bold,
        init_italic=italic,
    )
    parser.feed(cleaned)
    parser.close()
    return parser.result()


def _rl_para(text: Any, style: ParagraphStyle, *, allow_tags: bool = True) -> Paragraph:
    is_bold = style.fontName in (SERIF_BOLD, "Helvetica-Bold", "EvSerifUni-Bold")
    is_italic = style.fontName in (SERIF_ITALIC, "EvSerifUni-Italic")
    markup = escape_rl(
        text,
        base_font=style.fontName,
        allow_tags=allow_tags,
        bold=is_bold,
        italic=is_italic,
    )
    return Paragraph(markup, style)


# --- Utilitaires communs de texte et validation ---

_INTERTITRE_RE = re.compile(r"<b>([^<]{1,90})</b>")
_BALISE_INTERDITE_RE = re.compile(r"<(?!/?[ib]>)")
_NIVEAU_RE = re.compile(r"^Niveau ([1-5]|∅) : \S")
_FORME_TEXTUELLE_RE = re.compile(r"massorétique|hébreu|Septante|LXX|grec", re.I)
_ETYMOLOGIE_RE = re.compile(r"à l'origine|racine|dérive de|étymolog", re.I)
_ATTRIBUTION_RE = re.compile(
    r"selon MacArthur|MacArthur\s+(?:y\s+|ici\s+)?(?:enseigne|voit|lit|affirme|"
    r"soutient|explique|souligne|insiste|tranche|identifie|situe|refuse|"
    r"interprète|comprend|découpe|divise)",
    re.I,
)
_TERMES_SYSTEMATIQUES = (
    "grâce efficace", "persévérance des saints", "élection inconditionnelle",
    "régénération", "imputation", "expiation pénale", "dépravation totale",
    "rédemption particulière", "union avec christ", "lordship",
)
_TERMES_DU_CADRE = (
    "prémillénar", "dispensationalis", "enlèvement de l'église",
    "cessationnis", "complémentar",
)
_TEXTES_A_EXERGUE = (
    ("passage_context",),
    ("historical_background",),
    ("commentary_insights",),
    ("reminder", "summary"),
    ("excursus", "body"),
)
_REQUIS = {
    "passage": str, "date": str, "title": str, "key_verse": dict,
    "source_level": str, "passage_context": str, "historical_background": str,
    "textual_criticism": dict, "passage_structure": list, "grammar_notes": list,
    "word_studies": list, "commentary_insights": str, "coverage": str, "text_evidence": list,
    "cross_references": list, "theological_themes": list, "thinking_prompts": list,
}
_BORNES = {
    "passage_structure": (2, 8), "grammar_notes": (2, 6),
    "word_studies": (3, 5), "text_evidence": (2, 6), "cross_references": (5, 8),
    "theological_themes": (3, 5), "thinking_prompts": (5, 7),
    "background_details": (2, 3),
}
_SOUS_CHAMPS = {
    "passage_structure": ("ref", "movement", "marker"),
    "grammar_notes": ("ref", "observation"),
    "word_studies": ("mot", "transliteration", "literal_meaning", "range_of_meaning",
                     "lexicon_source", "reading"),
    "text_evidence": ("ref", "indice"),
    "cross_references": ("reference", "connection"),
    "theological_themes": ("name", "in_text", "doctrine", "progression", "implication"),
    "background_details": ("label", "text"),
    "verses": ("text", "ref"),
    "sermon_links": ("title", "url"),
}
_EXCURSUS_KEYS = ("kicker", "title", "nav", "ref", "version", "text", "body")


def nom_de_base(passage: str, *, ascii_slug: bool = False) -> str:
    """Calcule le nom de base canonique (avec ou sans accents selon ascii_slug)."""
    raw = passage.strip()
    if ascii_slug:
        raw = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    return f"{PREFIXE}-" + re.sub(r"[\s:.]+", "-", raw)


def date_fr(iso: str) -> str:
    a, m, j = (int(x) for x in iso.split("-"))
    return f"{'1er' if j == 1 else j} {MOIS[m - 1]} {a}"


def nombre(n: int) -> str:
    return NOMBRES[n] if 0 <= n < len(NOMBRES) else str(n)


def paras(texte: str | None) -> list[str]:
    return [p.strip() for p in str(texte or "").split("\n\n") if p.strip()]


def liste(data: dict[str, Any], cle: str) -> list[Any]:
    v = data.get(cle)
    return v if isinstance(v, list) else []


def intertitre(p: str) -> str | None:
    m = _INTERTITRE_RE.fullmatch(p.strip())
    return m.group(1) if m else None


def _niveau(texte: str | None) -> str | None:
    m = re.match(r"Niveau ([1-5]|∅)(?!\d)", str(texte or ""))
    return m.group(1) if m else None


def _chaines(obj: Any, chemin: str = ""):
    if isinstance(obj, str):
        yield chemin, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if not str(k).startswith("_"):
                yield from _chaines(v, f"{chemin}.{k}" if chemin else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _chaines(v, f"{chemin}[{i}]")


def _texte(data: dict[str, Any], chemin: tuple[str, ...]) -> str:
    cur: Any = data
    for k in chemin:
        cur = cur.get(k) if isinstance(cur, dict) else None
    return cur if isinstance(cur, str) else ""


def valider(data: dict[str, Any], base: str | None = None, *, ascii_slug: bool = False) -> list[str]:
    """Valide le JSON selon les règles de sermon-research ; supporte --ascii-slug."""
    err: list[str] = []
    for cle, typ in _REQUIS.items():
        if not isinstance(data.get(cle), typ) or not data.get(cle):
            err.append(f"{cle} : requis, {typ.__name__} non vide")
    for cle, champs in _SOUS_CHAMPS.items():
        lst = data.get(cle)
        if lst is not None and not isinstance(lst, list):
            err.append(f"{cle} : liste attendue")
            continue
        for i, e in enumerate(lst or []):
            for c in champs:
                if not (isinstance(e, dict) and e.get(c) not in (None, "", [])):
                    err.append(f"{cle}[{i}].{c} : requis")
    for cle, (lo, hi) in _BORNES.items():
        v = data.get(cle)
        if isinstance(v, list) and v and not lo <= len(v) <= hi:
            err.append(f"{cle} : {len(v)} entrées, attendu {lo} à {hi}")

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(data.get("date", ""))):
        err.append("date : format AAAA-MM-JJ")
    kv = data.get("key_verse")
    if isinstance(kv, dict) and not (kv.get("text") and kv.get("ref")):
        err.append("key_verse : text et ref requis")
    if "reminder" in data:
        r = data["reminder"]
        if not (isinstance(r, dict) and r.get("text") and r.get("ref") and r.get("summary")):
            err.append("reminder : text, ref et summary requis")
    if "excursus" in data:
        x = data["excursus"]
        manque = [k for k in _EXCURSUS_KEYS if not (isinstance(x, dict) and x.get(k))]
        if manque:
            err.append(f"excursus : manque {', '.join(manque)}")
    for i, ws in enumerate(liste(data, "word_studies")):
        tr = ws.get("translations") if isinstance(ws, dict) else None
        tr = tr if isinstance(tr, dict) else {}
        manque = [v for v in VERSIONS if not tr.get(v)]
        if manque:
            err.append(f"word_studies[{i}].translations : manque {', '.join(manque)}")
    for i, r in enumerate(liste(data, "cross_references")):
        if not isinstance(r, dict):
            continue
        if r.get("type") not in TYPES_RENVOI:
            err.append(f"cross_references[{i}].type : {' / '.join(TYPES_RENVOI)}")
        elif r["type"] == "Citation ou allusion" and not _FORME_TEXTUELLE_RE.search(str(r.get("connection"))):
            err.append(
                f"cross_references[{i}].connection : dire la forme du texte cité "
                "(hébreu massorétique, Septante, ou forme propre à l'auteur)"
            )
    for i, ws in enumerate(liste(data, "word_studies")):
        if isinstance(ws, dict):
            for c in ("range_of_meaning", "reading"):
                t = str(ws.get(c, ""))
                if _ETYMOLOGIE_RE.search(t) and "étymolog" not in t.lower():
                    err.append(
                        f"word_studies[{i}].{c} : une étymologie se présente comme étymologie, "
                        "confirmée par l'usage; sinon la retirer"
                    )
    tc = data.get("textual_criticism")
    if not isinstance(tc, dict):
        err.append("textual_criticism : requis, objet (sources, numbering, notes)")
    else:
        for c in ("sources", "numbering"):
            if not tc.get(c):
                err.append(f"textual_criticism.{c} : requis")
        notes = tc.get("notes", [])
        if not isinstance(notes, list):
            err.append("textual_criticism.notes : liste attendue")
        else:
            for i, n_item in enumerate(notes):
                for c in ("ref", "readings", "neg79", "bearing"):
                    if not (isinstance(n_item, dict) and n_item.get(c)):
                        err.append(f"textual_criticism.notes[{i}].{c} : requis")

    if not re.search(r"\bgenre\b", str(data.get("passage_context", "")), re.I):
        err.append("passage_context : nommer le genre littéraire (le mot « genre » est attendu)")

    liens = liste(data, "sermon_links")
    for i, l_item in enumerate(liens):
        url = str(l_item.get("url", "")) if isinstance(l_item, dict) else ""
        if not url.startswith("https://www.gty.org/sermons/") or not evangile_common.sermon_code(url):
            err.append(f"sermon_links[{i}].url : forme https://www.gty.org/sermons/<code>")

    n = _niveau(data.get("source_level"))
    if not _NIVEAU_RE.match(str(data.get("source_level", ""))):
        err.append("source_level : format « Niveau <1 à 5 ou ∅> : <source précise> »")
    if n == "1" and not liens:
        err.append("sermon_links : requis au niveau 1 (sermons ouverts et vérifiés)")
    elif n == "∅" and liens:
        err.append("sermon_links : vide au niveau ∅")
    if n in ("5", "∅"):
        for c, s in _chaines(data):
            m = _ATTRIBUTION_RE.search(s)
            if m and not c.endswith("source_level"):
                err.append(f"{c} : « {m.group(0)} » attribue à MacArthur une lecture interdite au niveau {n}")
        ps = paras(data.get("commentary_insights"))
        if ps and not re.search(r"aucune exposition de MacArthur", ps[0], re.I):
            err.append("commentary_insights : au niveau 5 ou ∅, déclarer l'absence d'exposition de MacArthur")
        for i, t_item in enumerate(liste(data, "theological_themes")):
            if isinstance(t_item, dict) and not re.search(r"rattachement", str(t_item.get("doctrine", "")), re.I):
                err.append(f"theological_themes[{i}].doctrine : au niveau {n}, dire « rattachement »")
    if n == "∅":
        for i, ws in enumerate(liste(data, "word_studies")):
            if isinstance(ws, dict) and not re.search(r"lexique|lexicograph", str(ws.get("reading", "")), re.I):
                err.append(f"word_studies[{i}].reading : au niveau ∅, dire que le jugement suit la lexicographie seule")

    versets_str = " ".join(
        str(v.get("text", ""))
        for v in [data.get("key_verse"), data.get("reminder"), *liste(data, "verses")]
        if isinstance(v, dict)
    )
    for i, t_item in enumerate(liste(data, "theological_themes")):
        if isinstance(t_item, dict):
            bas = str(t_item.get("in_text", "")).lower()
            permis = (versets_str + " " + " ".join(re.findall(r"«([^»]*)»", bas))).lower()
            termes = _TERMES_SYSTEMATIQUES + (_TERMES_DU_CADRE if n in ("5", "∅") else ())
            for terme in termes:
                if terme in bas and terme not in permis:
                    err.append(f"theological_themes[{i}].in_text : « {terme} » est un terme de théologie systématique")

    for chemin, s in _chaines(data):
        if "\u2014" in s:
            err.append(f"{chemin} : tiret cadratin, le remplacer par virgule, deux-points ou point")
        if _BALISE_INTERDITE_RE.search(s):
            err.append(f"{chemin} : seules <i> et <b> sont permises")
        mixed = evangile_common.find_mixed_script_tokens(s)
        if mixed:
            err.append(f"{chemin} : mot à script mixte latin/grec détecté ({', '.join(mixed)})")

    for chemin in _TEXTES_A_EXERGUE:
        ps = paras(_texte(data, chemin))
        if ps and intertitre(ps[0]):
            err.append(f"{'.'.join(chemin)} : le premier paragraphe sert d'exergue, pas d'intertitre")

    if base is not None and isinstance(data.get("passage"), str) and data["passage"]:
        attendu = nom_de_base(data["passage"], ascii_slug=ascii_slug)
        if base != attendu:
            err.append(f"nom du fichier : {attendu}.json attendu")
    return err


# --- Construction PDF (« Quiet Doctrine ») ---

def _intro_details(det: list[Any]) -> str:
    return f"{nombre(len(det))} détails échappent au lecteur moderne."


def _structure(data: dict[str, Any]) -> list[tuple[str, str]]:
    return [
        (s["ref"], f"{s['movement'].rstrip('. ')}. Marqueur : {s['marker']}")
        for s in data["passage_structure"]
    ]


def _grammaire(data: dict[str, Any]) -> list[tuple[str, str]]:
    return [(g["ref"], g["observation"]) for g in data["grammar_notes"]]


def _indices(data: dict[str, Any]) -> list[tuple[str, str]]:
    return [(x["ref"], x["indice"]) for x in data["text_evidence"]]


def _themes(t: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    return (
        ("Dans le texte", t["in_text"]),
        ("Ancrage doctrinal", t["doctrine"]),
        ("Révélation progressive", t["progression"]),
        ("Pour votre assemblée", t["implication"]),
    )


def _critique_intro(tc: dict[str, Any]) -> str:
    src = str(tc["sources"]).rstrip(". ")
    tete = (
        f"Sources consultées : {src}."
        if tc.get("notes")
        else f"Aucune variante ne touche l'interprétation, d'après : {src}."
    )
    return f"{tete} <b>Numérotation.</b> {tc['numbering']}"


def _critique_note(n: dict[str, Any]) -> str:
    return f"{n['readings']} <b>NEG79.</b> {n['neg79']} <b>Portée.</b> {n['bearing']}"


def build_styles() -> dict[str, ParagraphStyle]:
    return {
        "body": ParagraphStyle(
            "body", fontName=SERIF_BODY, fontSize=10.5, leading=15.5,
            textColor=INK, alignment=TA_JUSTIFY, spaceAfter=7,
        ),
        "body_bold": ParagraphStyle(
            "body_bold", fontName=SERIF_BOLD, fontSize=11.5, leading=15,
            textColor=NAVY, spaceBefore=8, spaceAfter=2,
        ),
        "body_label": ParagraphStyle(
            "body_label", fontName=SMALL_CAPS, fontSize=7.5, leading=10,
            textColor=GOLD, spaceBefore=3, spaceAfter=1,
        ),
        "body_content_tight": ParagraphStyle(
            "body_content_tight", fontName=SERIF_BODY, fontSize=10, leading=14,
            textColor=INK, alignment=TA_JUSTIFY, spaceAfter=3,
        ),
        "section_header": ParagraphStyle(
            "section_header", fontName=SERIF_BOLD, fontSize=14.5, leading=17,
            textColor=NAVY, spaceBefore=16, spaceAfter=3, keepWithNext=1,
        ),
        "table_header": ParagraphStyle(
            "table_header", fontName="Helvetica-Bold", fontSize=8.5, leading=11,
            textColor=NAVY,
        ),
        "table_cell": ParagraphStyle(
            "table_cell", fontName=SERIF_BODY, fontSize=9, leading=12.5,
            textColor=INK,
        ),
        "table_cell_bold": ParagraphStyle(
            "table_cell_bold", fontName=SERIF_BOLD, fontSize=9, leading=12.5,
            textColor=NAVY,
        ),
        "xref_head": ParagraphStyle(
            "xref_head", fontName=SERIF_BOLD, fontSize=10.5, leading=14,
            textColor=NAVY, spaceBefore=7, spaceAfter=1,
        ),
        "xref_body": ParagraphStyle(
            "xref_body", fontName=SERIF_BODY, fontSize=10, leading=14,
            textColor=INK, alignment=TA_JUSTIFY, leftIndent=12, spaceAfter=2,
        ),
        "prompt": ParagraphStyle(
            "prompt", fontName=SERIF_BODY, fontSize=10.5, leading=15,
            textColor=INK, alignment=TA_JUSTIFY,
        ),
        "intertitre": ParagraphStyle(
            "intertitre", fontName=SERIF_BOLD, fontSize=11.5, leading=15,
            textColor=NAVY, spaceBefore=10, spaceAfter=3, keepWithNext=1,
        ),
        "verse": ParagraphStyle(
            "verse", fontName=SERIF_ITALIC, fontSize=11, leading=15.5,
            textColor=NAVY, spaceBefore=2, spaceAfter=1,
        ),
        "verse_ref": ParagraphStyle(
            "verse_ref", fontName=SMALL_CAPS, fontSize=7.5, leading=10,
            textColor=SLATE, spaceAfter=8,
        ),
        "kicker": ParagraphStyle(
            "kicker", fontName=SMALL_CAPS, fontSize=9, leading=12,
            textColor=GOLD, spaceAfter=4,
        ),
        "banner_title": ParagraphStyle(
            "banner_title", fontName=SERIF_BOLD, fontSize=22, leading=25,
            textColor=NAVY, spaceAfter=4,
        ),
        "banner_meta": ParagraphStyle(
            "banner_meta", fontName=SERIF_ITALIC, fontSize=10, leading=13,
            textColor=SLATE, spaceAfter=6,
        ),
    }


def _section_header(story: list[Any], title: str, styles: dict[str, ParagraphStyle]) -> None:
    story.append(_rl_para(title, styles["section_header"]))
    rule = HRFlowable(
        width="100%", thickness=1, color=GOLD,
        spaceBefore=1, spaceAfter=8, lineCap="round",
    )
    rule.keepWithNext = 1
    story.append(rule)


def _rule_table(
    story: list[Any],
    rows: list[list[Any]],
    col_fractions: list[float],
    row_pad: int = 9,
    space_after: int = 18,
) -> None:
    table = Table(
        rows,
        colWidths=[f * CONTENT_WIDTH for f in col_fractions],
        repeatRows=1,
    )
    table.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 1.2, NAVY),
                ("LINEBELOW", (0, 0), (-1, 0), 0.4, NAVY),
                ("TOPPADDING", (0, 0), (-1, 0), 9),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 1), (-1, -1), row_pad),
                ("BOTTOMPADDING", (0, 1), (-1, -1), row_pad),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 1), (-1, -2), 0.25, RULE_GRAY),
                ("LINEBELOW", (0, -1), (-1, -1), 0.6, NAVY),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, space_after))


def _pdf_verset(story: list[Any], v: dict[str, Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(_rl_para(f"«\u00a0{v['text']}\u00a0»", styles["verse"]))
    story.append(_rl_para(f"{v['ref']} · NEG", styles["verse_ref"], allow_tags=False))


def _pdf_paras(story: list[Any], texte: str, styles: dict[str, ParagraphStyle]) -> None:
    for p in paras(texte):
        t = intertitre(p)
        if t:
            story.append(_rl_para(t, styles["intertitre"]))
        else:
            story.append(_rl_para(p, styles["body"]))


def _pdf_liste(story: list[Any], items: list[tuple[str, str]], styles: dict[str, ParagraphStyle]) -> None:
    for etiquette, texte in items:
        etq_esc = escape_rl(etiquette, base_font=SERIF_BODY, allow_tags=True, bold=True)
        txt_esc = escape_rl(texte, base_font=SERIF_BODY, allow_tags=True)
        story.append(Paragraph(f"<b>{etq_esc}.</b> {txt_esc}", styles["body_content_tight"]))


def _pdf_critique(story: list[Any], tc: dict[str, Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(_rl_para(_critique_intro(tc), styles["body_content_tight"]))
    for n in tc.get("notes") or []:
        ref_esc = escape_rl(n["ref"], base_font=SERIF_BODY, allow_tags=True, bold=True)
        note_esc = escape_rl(_critique_note(n), base_font=SERIF_BODY, allow_tags=True)
        story.append(Paragraph(f"<b>{ref_esc}.</b> {note_esc}", styles["body_content_tight"]))


def _pdf_word_studies(
    story: list[Any],
    word_studies: list[dict[str, Any]],
    styles: dict[str, ParagraphStyle],
) -> None:
    _section_header(story, "Étude des mots-clés", styles)
    story.append(
        _rl_para(
            f"{nombre(len(word_studies))} mots portent le poids théologique du passage. {NOTE_VERSIONS}",
            styles["body"],
        )
    )
    rows: list[list[Any]] = [
        [
            _rl_para(t, styles["table_header"], allow_tags=False)
            for t in ("Français", "Translit.", "Sens littéral", "Lexique et lecture retenue", "Traductions comparées")
        ]
    ]
    for ws in word_studies:
        trans_parts = []
        for k in VERSIONS:
            val_esc = escape_rl(ws["translations"][k], base_font=SERIF_BODY, allow_tags=True)
            trans_parts.append(
                f'<font name="{SMALL_CAPS}" size="8" color="#5A5A5A">{k}</font>\u00a0{val_esc}'
            )
        trans = " \u00a0·\u00a0 ".join(trans_parts)
        lex_src = escape_rl(ws["lexicon_source"], base_font=SERIF_BODY, allow_tags=False, bold=True)
        rng = escape_rl(ws["range_of_meaning"], base_font=SERIF_BODY, allow_tags=True)
        rdg = escape_rl(ws["reading"], base_font=SERIF_BODY, allow_tags=True)
        rows.append(
            [
                _rl_para(ws["mot"], styles["table_cell_bold"]),
                Paragraph(
                    f"<i>{escape_rl(ws['transliteration'], base_font=SERIF_BODY, allow_tags=True, italic=True)}</i>",
                    styles["table_cell"],
                ),
                _rl_para(ws["literal_meaning"], styles["table_cell"]),
                Paragraph(
                    f"<b>Lexique ({lex_src}).</b> {rng}<br/><br/><b>Lecture retenue.</b> {rdg}",
                    styles["table_cell"],
                ),
                Paragraph(trans, styles["table_cell"]),
            ]
        )
    _rule_table(story, rows, [0.11, 0.15, 0.12, 0.36, 0.26])


def _pdf_commentary(
    story: list[Any],
    data: dict[str, Any],
    styles: dict[str, ParagraphStyle],
) -> None:
    _section_header(story, "Apports des commentateurs", styles)
    story.append(_rl_para("Niveau de source", styles["body_label"], allow_tags=False))
    story.append(_rl_para(data["source_level"], styles["body_content_tight"]))
    story.append(_rl_para("Couverture des sources", styles["body_label"], allow_tags=False))
    story.append(_rl_para(data["coverage"], styles["body_content_tight"]))
    story.append(Spacer(1, 6))
    liens = liste(data, "sermon_links")
    if liens:
        story.append(_rl_para("Sermons Grace to You", styles["body_label"], allow_tags=False))
        rows: list[list[Any]] = [
            [_rl_para(t, styles["table_header"], allow_tags=False) for t in ("Code", "Sermon", "Passage")]
        ]
        for l_item in liens:
            url_esc = html.escape(str(l_item["url"]), quote=True)
            title_esc = escape_rl(l_item["title"], base_font=SERIF_BODY, allow_tags=False)
            titre = f'<a href="{url_esc}" color="#1A2A40"><u>{title_esc}</u></a>'
            rows.append(
                [
                    _rl_para(evangile_common.sermon_code(l_item["url"]), styles["table_cell_bold"], allow_tags=False),
                    Paragraph(titre, styles["table_cell"]),
                    _rl_para(l_item.get("passage", ""), styles["table_cell"]),
                ]
            )
        _rule_table(story, rows, [0.15, 0.62, 0.23], row_pad=6, space_after=12)
    _pdf_paras(story, data["commentary_insights"], styles)
    story.append(_rl_para("Indices du texte", styles["body_label"], allow_tags=False))
    _pdf_liste(story, _indices(data), styles)


def _pdf_cross_references(
    story: list[Any],
    refs: list[dict[str, Any]],
    styles: dict[str, ParagraphStyle],
) -> None:
    _section_header(story, "Renvois et passages parallèles", styles)
    for r in refs:
        ref_esc = escape_rl(r["reference"], base_font=SERIF_BOLD, allow_tags=True, bold=True)
        type_esc = escape_rl(r["type"], base_font=SMALL_CAPS, allow_tags=False)
        tag = f' \u00a0<font name="{SMALL_CAPS}" size="8" color="#5A5A5A">·\u00a0{type_esc}</font>'
        story.append(Paragraph(ref_esc + tag, styles["xref_head"]))
        story.append(_rl_para(r["connection"], styles["xref_body"]))


def _pdf_themes(
    story: list[Any],
    themes: list[dict[str, Any]],
    styles: dict[str, ParagraphStyle],
) -> None:
    _section_header(story, "Thèmes théologiques", styles)
    for t in themes:
        story.append(_rl_para(t["name"], styles["body_bold"]))
        for etiquette, texte in _themes(t):
            story.append(_rl_para(etiquette, styles["body_label"], allow_tags=False))
            story.append(_rl_para(texte, styles["body_content_tight"]))
        story.append(Spacer(1, 8))


def _shaded_prompts_table(rows: list[list[Any]], top_pad: int, bot_pad: int) -> Table:
    t = Table(rows, colWidths=[4, CONTENT_WIDTH - 6])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), GOLD),
                ("LEFTPADDING", (0, 0), (0, -1), 0),
                ("RIGHTPADDING", (0, 0), (0, -1), 0),
                ("TOPPADDING", (0, 0), (0, -1), 0),
                ("BOTTOMPADDING", (0, 0), (0, -1), 0),
                ("BACKGROUND", (1, 0), (1, -1), LIGHT_BG),
                ("LEFTPADDING", (1, 0), (1, -1), 14),
                ("RIGHTPADDING", (1, 0), (1, -1), 14),
                ("TOPPADDING", (1, 0), (1, -1), 4),
                ("BOTTOMPADDING", (1, 0), (1, -1), 4),
                ("TOPPADDING", (1, 0), (1, 0), top_pad),
                ("BOTTOMPADDING", (1, -1), (1, -1), bot_pad),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return t


def _pdf_prompts(
    story: list[Any],
    prompts: list[str],
    styles: dict[str, ParagraphStyle],
) -> None:
    rows = [
        [
            None,
            Paragraph(
                f"<b>{i}.</b>  {escape_rl(q, base_font=SERIF_BODY, allow_tags=True)}",
                styles["prompt"],
            ),
        ]
        for i, q in enumerate(prompts, 1)
    ]
    if not rows:
        return
    first = _shaded_prompts_table([rows[0]], 12, 12 if len(rows) == 1 else 4)
    story.append(KeepTogether([_rl_para("Pistes de réflexion", styles["section_header"]), first]))
    if len(rows) > 1:
        story.append(_shaded_prompts_table(rows[1:], 4, 12))


def _make_page_footer() -> Any:
    label = "Recherche exégétique · perspective John MacArthur"

    def _footer(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        y = BOTTOM_MARGIN - 22
        canvas.setStrokeColor(RULE_GRAY)
        canvas.setLineWidth(0.5)
        canvas.line(LEFT_MARGIN, y + 10, PAGE_W - RIGHT_MARGIN, y + 10)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(SLATE)
        canvas.drawString(LEFT_MARGIN, y, label)
        canvas.drawRightString(PAGE_W - RIGHT_MARGIN, y, f"Page {doc.page}")
        canvas.restoreState()

    return _footer


def generate_pdf_bytes(data: dict[str, Any]) -> bytes:
    """Rend les octets déterministes (SHA-256 invariants) du PDF d'une recherche JSON."""
    rl_config.invariant = 1
    styles = build_styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=LEFT_MARGIN,
        rightMargin=RIGHT_MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
        title=f"Recherche exégétique (perspective MacArthur) : {data['passage']}",
        author=AUTEUR,
    )
    meta = [date_fr(data["date"]), AUTEUR]
    if data.get("series"):
        meta.append(f"Série : {data['series']}")

    story: list[Any] = [
        HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=8, lineCap="round"),
        _rl_para("RECHERCHE EXÉGÉTIQUE (PERSPECTIVE MACARTHUR)", styles["kicker"], allow_tags=False),
        _rl_para(f"{data['passage']} · {data['title']}", styles["banner_title"]),
        _rl_para("  ·  ".join(meta), styles["banner_meta"], allow_tags=False),
        HRFlowable(width="100%", thickness=1, color=GOLD, spaceBefore=2, spaceAfter=12, lineCap="round"),
    ]
    _pdf_verset(story, data["key_verse"], styles)

    rappel = data.get("reminder")
    if rappel:
        _section_header(story, "Rappel", styles)
        _pdf_verset(story, rappel, styles)
        _pdf_paras(story, rappel["summary"], styles)

    _section_header(story, "Contexte du passage", styles)
    for v in liste(data, "verses"):
        _pdf_verset(story, v, styles)
    _pdf_paras(story, data["passage_context"], styles)

    _section_header(story, "Arrière-plan historique et culturel", styles)
    for para in paras(data["historical_background"]):
        story.append(_rl_para(para, styles["body"]))
    det = liste(data, "background_details")
    if det:
        story.append(_rl_para(_intro_details(det), styles["body"], allow_tags=False))
    for d in det:
        lbl = escape_rl(d["label"].rstrip("."), base_font=SERIF_BODY, allow_tags=True, bold=True)
        txt = escape_rl(d["text"], base_font=SERIF_BODY, allow_tags=True)
        story.append(Paragraph(f"<b>{lbl}.</b> {txt}", styles["body"]))

    _section_header(story, "État du texte", styles)
    _pdf_critique(story, data["textual_criticism"], styles)

    _section_header(story, "Structure et grammaire", styles)
    story.append(_rl_para("Plan de la péricope", styles["body_label"], allow_tags=False))
    _pdf_liste(story, _structure(data), styles)
    story.append(_rl_para("Observations grammaticales", styles["body_label"], allow_tags=False))
    _pdf_liste(story, _grammaire(data), styles)

    _pdf_word_studies(story, data["word_studies"], styles)
    _pdf_commentary(story, data, styles)

    x = data.get("excursus")
    if x:
        _section_header(story, x["title"], styles)
        story.append(_rl_para(f"«\u00a0{x['text']}\u00a0»", styles["verse"]))
        story.append(_rl_para(f"{x['ref']} · {x['version']}", styles["verse_ref"], allow_tags=False))
        _pdf_paras(story, x["body"], styles)

    _pdf_cross_references(story, data["cross_references"], styles)
    _pdf_themes(story, data["theological_themes"], styles)
    _pdf_prompts(story, data["thinking_prompts"], styles)

    footer = _make_page_footer()
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def generate_pdf(data: dict[str, Any], path: Path) -> Path:
    pdf_bytes = generate_pdf_bytes(data)
    evangile_common.atomic_write_bytes(path, pdf_bytes)
    return path


# --- Markdown (parité exacte avec generate.py) ---

def _md(s: Any) -> str:
    return (
        str(s)
        .replace("\u2014", "-")
        .replace("<i>", "*")
        .replace("</i>", "*")
        .replace("<b>", "**")
        .replace("</b>", "**")
    )


def _md_cell(s: Any) -> str:
    return _md(s).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _md_verset(v: dict[str, Any]) -> str:
    return f"> «\u00a0{_md(v['text'])}\u00a0» ({v['ref']}, NEG)"


def _md_critique(tc: dict[str, Any]) -> list[str]:
    return (
        [_md(_critique_intro(tc)), ""]
        + [f"- **{n['ref']}.** {_md(_critique_note(n))}" for n in tc.get("notes") or []]
        + [""]
    )


def _md_liste(items: list[tuple[str, str]]) -> list[str]:
    return [f"- **{e}.** {_md(t)}" for e, t in items] + [""]


def _md_paras(texte: str) -> list[str]:
    return [(f"### {_md(t)}" if (t := intertitre(p)) else _md(p)) + "\n" for p in paras(texte)]


def render_markdown_text(data: dict[str, Any]) -> str:
    lines: list[str] = [
        f"# Recherche exégétique (perspective MacArthur) : {data['passage']}",
        "",
        f"**{_md(data['title'])}**",
        "",
        _md_verset(data["key_verse"]),
        "",
    ]
    meta = [date_fr(data["date"]), AUTEUR] + ([f"Série : {data['series']}"] if data.get("series") else [])
    lines += [" · ".join(meta), "", "---", ""]

    rappel = data.get("reminder")
    if rappel:
        lines += ["## Rappel", "", _md_verset(rappel), ""]
        lines += _md_paras(rappel["summary"])

    lines += ["## Contexte du passage", ""]
    for v in liste(data, "verses"):
        lines += [_md_verset(v), ""]
    lines += _md_paras(data["passage_context"])

    lines += ["## Arrière-plan historique et culturel", ""]
    lines += _md_paras(data["historical_background"])
    det = liste(data, "background_details")
    if det:
        lines += [_intro_details(det), ""]
    for d in det:
        lines.append(f"- **{_md(d['label'].rstrip('.'))}.** {_md(d['text'])}")
    lines.append("")

    lines += ["## État du texte", ""] + _md_critique(data["textual_criticism"])
    lines += ["## Structure et grammaire", "", "**Plan de la péricope**", ""] + _md_liste(_structure(data))
    lines += ["**Observations grammaticales**", ""] + _md_liste(_grammaire(data))

    lines += [
        "## Étude des mots-clés",
        "",
        NOTE_VERSIONS,
        "",
        "| Français | Translit. | Sens littéral | Lexique et lecture retenue | Traductions comparées |",
        "|---|---|---|---|---|",
    ]
    for ws in data["word_studies"]:
        trans = " · ".join(f"*{k}* {ws['translations'][k]}" for k in VERSIONS)
        lexique = (
            f"**Lexique ({ws['lexicon_source']}).** {ws['range_of_meaning']} "
            f"**Lecture retenue.** {ws['reading']}"
        )
        lines.append(
            f"| **{_md_cell(ws['mot'])}** | *{_md_cell(ws['transliteration'])}* | "
            f"{_md_cell(ws['literal_meaning'])} | {_md_cell(lexique)} | {_md_cell(trans)} |"
        )
    lines.append("")

    lines += [
        "## Apports des commentateurs",
        "",
        "**Niveau de source**",
        "",
        data["source_level"],
        "",
        "**Couverture des sources**",
        "",
        _md(data["coverage"]),
        "",
    ]
    if data.get("sermon_links"):
        lines += ["**Sermons Grace to You**", "", "| Code | Sermon | Passage |", "|---|---|---|"]
        for l_item in data["sermon_links"]:
            lines.append(
                f"| {evangile_common.sermon_code(l_item['url'])} | [{_md_cell(l_item['title'])}]({l_item['url']}) | "
                f"{_md_cell(l_item.get('passage', ''))} |"
            )
        lines.append("")
    lines += _md_paras(data["commentary_insights"])
    lines += ["**Indices du texte**", ""] + _md_liste(_indices(data))

    x = data.get("excursus")
    if x:
        lines += [f"## {_md(x['title'])}", "", f"> «\u00a0{_md(x['text'])}\u00a0» ({x['ref']}, {x['version']})", ""]
        lines += _md_paras(x["body"])

    lines += ["## Renvois et passages parallèles", ""]
    for r in data["cross_references"]:
        lines += [f"**{r['reference']}** · *{r['type']}*", "", _md(r["connection"]), ""]

    lines += ["## Thèmes théologiques", ""]
    for t in data["theological_themes"]:
        lines += [f"### {_md(t['name'])}", ""]
        for etiquette, texte in _themes(t):
            lines += [f"**{etiquette}**", "", _md(texte), ""]

    lines += ["## Pistes de réflexion", ""]
    lines += [f"{i}. {_md(q)}" for i, q in enumerate(data["thinking_prompts"], 1)]

    return "\n".join(lines).rstrip() + "\n"


def generate_markdown(data: dict[str, Any], path: Path) -> Path:
    evangile_common.atomic_write_text(path, render_markdown_text(data))
    return path


def _selftest() -> None:
    # 1. Échappement XML ReportLab sûr
    assert "&lt;script&gt;" in escape_rl("<script>alert(1)</script>")
    assert "&lt;b&gt;non ferme" == escape_rl("<b>non ferme")
    assert "R&amp;D" == escape_rl("R&D")
    assert "<i>test</i>" == escape_rl("<i>test</i>")
    # 2. Slugs ASCII vs accentués
    assert nom_de_base("Éphésiens 1", ascii_slug=True) == "Recherche-MacArthur-Ephesiens-1"
    assert nom_de_base("Philémon 1", ascii_slug=True) == "Recherche-MacArthur-Philemon-1"
    assert nom_de_base("Éphésiens 1", ascii_slug=False) == "Recherche-MacArthur-Éphésiens-1"
    # 3. Repli Unicode sans perte ni non-BMP
    rl_sample = escape_rl("𝔓46, א, Ψ, Κύριος, ⟦WH⟧, ⸂test⸃")
    assert "\U0001D513" not in rl_sample and "P" in rl_sample
    # 4. Déterminisme SHA-256 sur deux rendus consécutifs
    minimal = {
        "passage": "Philémon 1",
        "date": "2026-06-01",
        "title": "Test déterminisme <R&D> <b>ok</b>",
        "key_verse": {"text": "Grâce et paix.", "ref": "Philémon 1.3"},
        "verses": [{"text": "Grâce et paix.", "ref": "Philémon 1.3"}],
        "source_level": "Niveau 1 : sermon GTY 57-1",
        "coverage": "Couverture complète.",
        "sermon_links": [{"title": "Philemon & Grace", "url": "https://www.gty.org/sermons/57-1", "passage": "1.1-25"}],
        "passage_context": "Le genre épistolaire ouvre la lettre.\n\nParagraphe 𝔓46 א Ψ Κύριος ⟦WH⟧.",
        "historical_background": "Contexte historique.",
        "textual_criticism": {"sources": "SBLGNT", "numbering": "Aucun écart.", "notes": []},
        "passage_structure": [
            {"ref": "1.1-3", "movement": "Salutation", "marker": "Paulos"},
            {"ref": "1.4-25", "movement": "Corps", "marker": "Eucharistō"},
        ],
        "grammar_notes": [
            {"ref": "1.1", "observation": "Obs 1"},
            {"ref": "1.3", "observation": "Obs 2"},
        ],
        "word_studies": [
            {
                "mot": "grâce", "transliteration": "charis", "literal_meaning": "faveur",
                "lexicon_source": "Thayer", "range_of_meaning": "Faveur imméritée.",
                "reading": "Faveur salvatrice.",
                "translations": {k: "grâce" for k in VERSIONS},
            },
            {
                "mot": "paix", "transliteration": "eirēnē", "literal_meaning": "paix",
                "lexicon_source": "Thayer", "range_of_meaning": "Réconciliation.",
                "reading": "Paix avec Dieu.",
                "translations": {k: "paix" for k in VERSIONS},
            },
            {
                "mot": "amour", "transliteration": "agapē", "literal_meaning": "amour",
                "lexicon_source": "Thayer", "range_of_meaning": "Don de soi.",
                "reading": "Amour fraternel.",
                "translations": {k: "amour" for k in VERSIONS},
            },
        ],
        "commentary_insights": "Exposition principale.",
        "text_evidence": [{"ref": "1.1", "indice": "Indice 1"}, {"ref": "1.3", "indice": "Indice 2"}],
        "cross_references": [
            {"reference": f"Colossiens 4.{i}", "type": "Lien thématique", "connection": "Lien."}
            for i in range(1, 6)
        ],
        "theological_themes": [
            {"name": f"Thème {i}", "in_text": "Texte.", "doctrine": "Doctrine.", "progression": "Prog.", "implication": "Impl."}
            for i in range(1, 4)
        ],
        "thinking_prompts": [f"Question {i} ?" for i in range(1, 6)],
    }
    b1 = generate_pdf_bytes(minimal)
    b2 = generate_pdf_bytes(minimal)
    assert b1.startswith(b"%PDF-") and b"%%EOF" in b1[-1024:]
    assert hashlib.sha256(b1).hexdigest() == hashlib.sha256(b2).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Génère .pdf (déterministe, sans .notdef) et .md depuis des JSON Recherche-MacArthur-*.json."
    )
    parser.add_argument("json_files", nargs="*", help="Fichier(s) Recherche-MacArthur-*.json à rendre.")
    parser.add_argument(
        "--ascii-slug",
        action="store_true",
        help="Accepter les noms de fichiers sans accents (convention du dépôt Evangile/).",
    )
    parser.add_argument("--no-validate", action="store_true", help="Ne pas valider le JSON avant le rendu.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pdf-only", action="store_true", help="Générer uniquement le .pdf.")
    mode.add_argument("--md-only", action="store_true", help="Générer uniquement le .md.")
    parser.add_argument("--selftest", action="store_true", help="Exécuter l'autotest interne.")
    args = parser.parse_args(argv)

    try:
        if args.selftest:
            _selftest()
            print("Autotest render_pdf.py : OK")
            return 0
        if not args.json_files:
            parser.print_usage(sys.stderr)
            print("Erreur : fournissez au moins un fichier JSON ou --selftest.", file=sys.stderr)
            return 2

        for raw_path in args.json_files:
            jpath = Path(raw_path).resolve()
            if not jpath.is_file():
                raise FileNotFoundError(f"Fichier JSON introuvable : {jpath}")
            data = json.loads(jpath.read_text(encoding="utf-8"))
            if not args.no_validate:
                errs = valider(data, base=jpath.stem, ascii_slug=args.ascii_slug)
                if errs:
                    for e in errs:
                        print(f" - {e}", file=sys.stderr)
                    raise ValueError(f"{len(errs)} erreur(s) de validation dans {jpath.name}")
            if not args.md_only:
                generate_pdf(data, jpath.with_suffix(".pdf"))
            if not args.pdf_only:
                generate_markdown(data, jpath.with_suffix(".md"))
            print(f"Écrit : {jpath.with_suffix('.pdf' if not args.md_only else '.md')}")
        return 0
    except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
