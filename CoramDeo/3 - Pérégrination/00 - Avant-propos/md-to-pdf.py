#!/usr/bin/env python3
"""Rend un .md de synthèse doctrinale en .pdf au style maison (noir + orange, serif).

Usage : python md-to-pdf.py <fichier.md> [sortie.pdf] [--byline "..."]
Couvre les constructions présentes dans les documents de 00 - Avant-propos :
titre (#), sous-titre (### avant le premier ##), sections (##), sous-sections (###),
citations (>), listes (-, *, 1.), tableaux (|), liens ([texte](url)), gras (**),
italique (*). Pas un parseur Markdown général.
"""
import argparse
import hashlib
import os
import re
import sys

from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# Déterminisme binaire garanti pour toutes les invocations CLI.
rl_config.invariant = 1

# Palette maison (extraite de 59 - Jacques/00 - Introduction/index.html)
INK = HexColor("#1b1b1b")
BROWN = HexColor("#7a4218")   # titres
ORANGE = HexColor("#e8843c")  # accents, filets
CREAM = HexColor("#faf3ec")   # fond des encadrés
MUTE = HexColor("#8a7f72")    # byline, labels
RULE = HexColor("#c9c2ba")

DEFAULT_BYLINE = "21 juin 2026  ·  AGB  ·  EBC"


def _register_unicode_serif():
    """Enregistre une famille serif Unicode (regular/bold/italic/bold-italic) + cmap."""
    families = [
        ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"),
        ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf",
         "DejaVuSerif-Italic.ttf", "DejaVuSerif-BoldItalic.ttf"),
        ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf",
         "LiberationSerif-Italic.ttf", "LiberationSerif-BoldItalic.ttf"),
    ]
    search_dirs = [
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
        "/Library/Fonts",
        os.path.expanduser("~/Library/Fonts"),
        "/usr/share/fonts",
        "/usr/share/fonts/truetype",
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/liberation",
        os.path.expanduser("~/.fonts"),
    ]

    def find(filename):
        for d in search_dirs:
            if d and os.path.exists(os.path.join(d, filename)):
                return os.path.join(d, filename)
        return None

    names = ("MdSerif", "MdSerif-Bold", "MdSerif-Italic", "MdSerif-BoldItalic")
    for faces in families:
        paths = [find(fn) for fn in faces]
        if not all(paths):
            continue
        try:
            fonts = []
            for name, path in zip(names, paths):
                tt = TTFont(name, path)
                pdfmetrics.registerFont(tt)
                fonts.append(tt)
            pdfmetrics.registerFontFamily(
                "MdSerif",
                normal=names[0],
                bold=names[1],
                italic=names[2],
                boldItalic=names[3],
            )
            cmap = set(fonts[0].face.charToGlyph.keys())
            return names[0], names[1], names[2], names[3], cmap
        except Exception as exc:
            print(
                f"Avertissement md-to-pdf : impossible d'enregistrer {faces[0]} ({exc})",
                file=sys.stderr,
            )
    return None


_UNI = _register_unicode_serif()
if _UNI:
    SERIF_REG, SERIF_BOLD, SERIF_ITAL, SERIF_BI, UNICODE_CMAP = _UNI
else:
    SERIF_REG = "Times-Roman"
    SERIF_BOLD = "Times-Bold"
    SERIF_ITAL = "Times-Italic"
    SERIF_BI = "Times-BoldItalic"
    UNICODE_CMAP = None

S = {
    "title": ParagraphStyle("title", fontName=SERIF_BOLD, fontSize=23, leading=27,
                            textColor=BROWN, alignment=TA_CENTER, spaceAfter=4),
    "sub": ParagraphStyle("sub", fontName=SERIF_ITAL, fontSize=12.5, leading=16,
                          textColor=INK, alignment=TA_CENTER, spaceAfter=6),
    "byline": ParagraphStyle("byline", fontName=SERIF_REG, fontSize=9, leading=12,
                             textColor=MUTE, alignment=TA_CENTER, spaceAfter=2),
    "h2": ParagraphStyle("h2", fontName=SERIF_BOLD, fontSize=14.5, leading=18,
                         textColor=BROWN, spaceBefore=11, spaceAfter=4, keepWithNext=True),
    "h3": ParagraphStyle("h3", fontName=SERIF_BI, fontSize=11.5, leading=15,
                         textColor=BROWN, spaceBefore=9, spaceAfter=3, keepWithNext=True),
    "h4": ParagraphStyle("h4", fontName=SERIF_BOLD, fontSize=10.5, leading=14,
                         textColor=BROWN, spaceBefore=7, spaceAfter=2, keepWithNext=True),
    "body": ParagraphStyle("body", fontName=SERIF_REG, fontSize=10.5, leading=15,
                           textColor=INK, alignment=TA_JUSTIFY, spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName=SERIF_REG, fontSize=10.5, leading=15,
                             textColor=INK, alignment=TA_JUSTIFY, leftIndent=16,
                             firstLineIndent=-11, spaceAfter=4),
    "subbullet": ParagraphStyle("subbullet", fontName=SERIF_REG, fontSize=10, leading=14,
                                textColor=INK, alignment=TA_JUSTIFY, leftIndent=28,
                                firstLineIndent=-10, spaceAfter=3),
    "ol": ParagraphStyle("ol", fontName=SERIF_REG, fontSize=10.5, leading=15,
                         textColor=INK, alignment=TA_JUSTIFY, leftIndent=18,
                         firstLineIndent=-14, spaceAfter=4),
    "quote": ParagraphStyle("quote", fontName=SERIF_REG, fontSize=10, leading=14.5,
                            textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=8.0, leading=11.2,
                           textColor=INK, spaceAfter=0),
    "th": ParagraphStyle("th", fontName=SERIF_BOLD, fontSize=9.0, leading=11.5,
                         textColor=BROWN),
    "td": ParagraphStyle("td", fontName=SERIF_REG, fontSize=9.0, leading=12,
                         textColor=INK),
}

SYMBOL_FALLBACK = {
    "→": "->",
    "←": "<-",
    "⇄": "<->",
    "⇒": "=>",
    "⤵": "[R]",
    "≈": "~",
    "≥": ">=",
    "≤": "<=",
    "△": "[T]",
    "✝": "[+]",
    "Π": "[P]",
    "⊙": "[O]",
    "♡": "[C]",
    "✓": "[OK]",
    "◆": "*",
    "\u2011": "-",
    "\u202f": "\u00a0",
    "\u2009": " ",
}


def sanitize_glyphs(text, force_winansi=False):
    """Préserve les glyphes Unicode couverts par la police TTF ; journalise tout repli."""
    text = text.replace("\u2011", "-").replace("\u202f", "\u00a0").replace("\u2009", " ")
    out = []
    warned = set()
    use_unicode = (UNICODE_CMAP is not None) and not force_winansi
    for ch in text:
        if use_unicode:
            if ord(ch) in UNICODE_CMAP:
                out.append(ch)
                continue
            if ch in SYMBOL_FALLBACK:
                out.append(SYMBOL_FALLBACK[ch])
                continue
            if ch not in warned:
                warned.add(ch)
                print(
                    f"Avertissement md-to-pdf : glyphe U+{ord(ch):04X} ({ch!r}) absent de {SERIF_REG}",
                    file=sys.stderr,
                )
            out.append(f"[U+{ord(ch):04X}]")
        else:
            if ch in SYMBOL_FALLBACK:
                out.append(SYMBOL_FALLBACK[ch])
                continue
            try:
                ch.encode("cp1252")
                out.append(ch)
            except UnicodeEncodeError:
                if ch not in warned:
                    warned.add(ch)
                    print(
                        f"Avertissement md-to-pdf : caractère hors WinAnsi U+{ord(ch):04X} ({ch!r})",
                        file=sys.stderr,
                    )
                out.append(f"[U+{ord(ch):04X}]")
    return "".join(out)


def md_source_hash(raw_text):
    """Empreinte SHA-1 courte du Markdown source (fins de ligne normalisées LF)."""
    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:16]


def inline(text):
    """Échappe XML puis applique code inline, gras, italique, liens et <br/>."""
    text = re.sub(r"<br\s*/?>", "@@BR@@", text, flags=re.I)
    text = sanitize_glyphs(text)
    text = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    text = re.sub(r"\(\)\[([^\]]+)\]\((https?://[^)]+)\)\)", r"([\1](\2))", text)
    codes = []

    def _stash_code(m):
        codes.append(sanitize_glyphs(m.group(1), force_winansi=True))
        return f"@@CODE{len(codes) - 1}@@"

    text = re.sub(r"`([^`]+)`", _stash_code, text)
    text = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<b><i>\1</i></b>", text)
    text = re.sub(r"\*\*((?:[^*]|\*[^*]+\*)+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<a href="\2" color="#7a4218"><u>\1</u></a>',
        text,
    )
    for idx, snippet in enumerate(codes):
        text = text.replace(f"@@CODE{idx}@@", f'<font name="Courier" size="8.8">{snippet}</font>')
    text = text.replace("@@BR@@", "<br/>")
    return text


def callout(lines):
    """Encadré crème + barre orange à gauche (un paragraphe par ligne >)."""
    paras = [Paragraph(inline(line), S["quote"]) for line in lines]
    t = Table([[None, paras]], colWidths=[4, None])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), ORANGE),
        ("BACKGROUND", (1, 0), (1, -1), CREAM),
        ("LEFTPADDING", (0, 0), (0, -1), 0), ("RIGHTPADDING", (0, 0), (0, -1), 0),
        ("LEFTPADDING", (1, 0), (1, -1), 12), ("RIGHTPADDING", (1, 0), (1, -1), 12),
        ("TOPPADDING", (1, 0), (1, -1), 9), ("BOTTOMPADDING", (1, 0), (1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def code_block(lines):
    """Bloc de code chasse fixe sur fond crème avec filet brun à gauche."""
    paras = []
    for line in lines:
        safe = (
            sanitize_glyphs(line, force_winansi=True)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )
        safe = safe.replace(" ", "&nbsp;") if safe else "&nbsp;"
        paras.append(Paragraph(safe, S["code"]))
    t = Table([[None, paras]], colWidths=[3, None])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), BROWN),
        ("BACKGROUND", (1, 0), (1, -1), CREAM),
        ("LEFTPADDING", (0, 0), (0, -1), 0), ("RIGHTPADDING", (0, 0), (0, -1), 0),
        ("LEFTPADDING", (1, 0), (1, -1), 9), ("RIGHTPADDING", (1, 0), (1, -1), 9),
        ("TOPPADDING", (1, 0), (1, -1), 7), ("BOTTOMPADDING", (1, 0), (1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def table(rows, width):
    header = rows[0]
    ncol = len(header)
    norm_rows = [header] + [
        (r + [""] * ncol)[:ncol] for r in rows[1:]
    ]
    body = norm_rows[1:]
    if header[0].strip() == "#":
        w0 = 0.05 * width
        cols = [w0] + [(width - w0) / (ncol - 1)] * (ncol - 1)
    elif ncol == 2:
        m0 = max(len(r[0]) for r in norm_rows)
        m1 = max(len(r[1]) for r in norm_rows)
        ratio = max(0.28, min(0.50, m0 / max(1, m0 + m1)))
        cols = [width * ratio, width * (1.0 - ratio)]
    else:
        weights = []
        for c in range(ncol):
            lens = [
                len(re.sub(r"[*`\[\]]|<br\s*/?>", "", r[c]))
                for r in norm_rows
            ]
            mx = min(52, max(lens) if lens else 8)
            avg = min(40, sum(lens) / max(1, len(lens)))
            weights.append(max(7.0, 0.55 * mx + 0.45 * avg))
        total = sum(weights) or 1.0
        raw_ratios = [max(0.11, w / total) for w in weights]
        rsum = sum(raw_ratios)
        cols = [width * (r / rsum) for r in raw_ratios]
    data = [[Paragraph(inline(c), S["th"]) for c in header]]
    data += [[Paragraph(inline(c), S["td"]) for c in r] for r in body]
    t = Table(data, colWidths=cols, repeatRows=1)
    t.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.2, BROWN),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, BROWN),
        ("LINEBELOW", (0, 1), (-1, -2), 0.25, RULE),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, BROWN),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def split_row(line):
    cells = line.strip().strip("|").split("|")
    return [c.strip() for c in cells]


def is_sep(line):
    return bool(re.match(r"^\s*\|[\s:\-|]+\|\s*$", line))


def _draw_footer(canvas, doc):
    canvas.saveState()
    y = 0.34 * inch
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.4)
    canvas.line(doc.leftMargin, y + 10, doc.pagesize[0] - doc.rightMargin, y + 10)
    canvas.setFont(SERIF_REG, 8)
    canvas.setFillColor(MUTE)
    title_txt = sanitize_glyphs(doc.title or "Coram Deo")
    canvas.drawString(doc.leftMargin, y, title_txt[:95])
    canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, y, f"Page {doc.page}")
    canvas.restoreState()


def build(md_path, pdf_path, byline=None):
    with open(md_path, encoding="utf-8") as f:
        raw_text = f.read()
    raw = raw_text.splitlines()
    doc_title = next((line[2:].strip() for line in raw if line.startswith("# ")), "")
    src_hash = md_source_hash(raw_text)
    active_byline = byline if byline is not None else os.environ.get("MD2PDF_BYLINE", DEFAULT_BYLINE)
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.58 * inch,
        title=sanitize_glyphs(doc_title),
        keywords=src_hash,
    )
    cw = doc.width
    story, i, first_h = [], 0, True
    while i < len(raw):
        line = raw[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.lstrip().startswith("```"):
            buf = []
            i += 1
            while i < len(raw) and not raw[i].lstrip().startswith("```"):
                buf.append(raw[i].rstrip())
                i += 1
            if i < len(raw):
                i += 1
            story.append(Spacer(1, 2))
            story.append(code_block(buf))
            story.append(Spacer(1, 6))
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), S["title"]))
        elif line.startswith("#### "):
            first_h = False
            story.append(Paragraph(inline(line[5:]), S["h4"]))
        elif line.startswith("### "):
            if first_h:
                story.append(Paragraph(inline(line[4:]), S["sub"]))
                story.append(Spacer(1, 4))
                story.append(Paragraph(sanitize_glyphs(active_byline), S["byline"]))
                story.append(HRFlowable(width="40%", thickness=0.8, color=ORANGE,
                                        spaceBefore=8, spaceAfter=4, hAlign="CENTER"))
                first_h = False
            else:
                story.append(Paragraph(inline(line[4:]), S["h3"]))
        elif line.startswith("## "):
            first_h = False
            story.append(Paragraph(inline(line[3:]), S["h2"]))
            story.append(HRFlowable(width="100%", thickness=0.8, color=ORANGE,
                                    spaceBefore=1, spaceAfter=6))
        elif line.strip() == "<!-- pagebreak -->":
            story.append(PageBreak())
        elif line.strip() == "---":
            pass
        elif line.startswith(">"):
            buf = []
            while i < len(raw) and raw[i].lstrip().startswith(">"):
                buf.append(raw[i].lstrip()[1:].strip())
                i += 1
            story.append(Spacer(1, 2))
            story.append(callout(buf))
            story.append(Spacer(1, 6))
            continue
        elif line.lstrip().startswith("|"):
            rows = []
            while i < len(raw) and raw[i].lstrip().startswith("|"):
                if not is_sep(raw[i]):
                    rows.append(split_row(raw[i]))
                i += 1
            story.append(Spacer(1, 2))
            story.append(table(rows, cw))
            story.append(Spacer(1, 8))
            continue
        elif line.startswith(("- ", "* ")) or re.match(r"^\s{2,}[-*]\s+", line):
            while i < len(raw):
                cur = raw[i].rstrip()
                if cur.startswith(("- ", "* ")):
                    story.append(Paragraph("•\u00a0\u00a0" + inline(cur[2:]), S["bullet"]))
                    i += 1
                elif re.match(r"^\s{2,}[-*]\s+", cur):
                    m = re.match(r"^\s{2,}[-*]\s+(.*)$", cur)
                    story.append(Paragraph("–\u00a0\u00a0" + inline(m.group(1)), S["subbullet"]))
                    i += 1
                else:
                    break
            continue
        elif re.match(r"^\d+\.\s+", line):
            while i < len(raw):
                m = re.match(r"^(\d+\.)\s+(.*)$", raw[i].rstrip())
                if not m:
                    break
                story.append(Paragraph(f"<b>{m.group(1)}</b>\u00a0" + inline(m.group(2)), S["ol"]))
                i += 1
            continue
        else:
            story.append(Paragraph(inline(line), S["body"]))
        i += 1
    doc.build(story, onLaterPages=_draw_footer)
    return src_hash


def _build_parser():
    p = argparse.ArgumentParser(description="Convertit un fichier Markdown d'Avant-propos en PDF ReportLab.")
    p.add_argument("input_md", help="Fichier Markdown source.")
    p.add_argument("output_pdf", nargs="?", help="Fichier PDF de sortie (défaut : même nom .pdf).")
    p.add_argument("--byline", default=None, help="Ligne d'auteur/date (surcharge MD2PDF_BYLINE).")
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    args = _build_parser().parse_args(argv)
    out = args.output_pdf or (os.path.splitext(args.input_md)[0] + ".pdf")
    src_hash = build(args.input_md, out, byline=args.byline)
    print(f"PDF généré : {os.path.abspath(out)} (source_hash={src_hash})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
