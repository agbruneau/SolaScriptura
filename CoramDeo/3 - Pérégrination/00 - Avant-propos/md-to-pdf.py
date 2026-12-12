#!/usr/bin/env python3
"""Rend un .md de synthese doctrinale en .pdf au style maison (noir + orange, serif).

Usage: python md-to-pdf.py <fichier.md> [sortie.pdf]
Couvre les constructions presentes dans les documents de 00 - Avant-propos :
titre (#), sous-titre (### avant le premier ##), sections (##), sous-sections (###),
citations (>), listes (-, *, 1.), tableaux (|), liens ([texte](url)), gras (**),
italique (*). Pas un parseur Markdown general.
"""
import re
import sys
import os

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak,
)

# Palette maison (extraite de 59 - Jacques/00 - Introduction/index.html)
INK    = HexColor("#1b1b1b")
BROWN  = HexColor("#7a4218")   # titres
ORANGE = HexColor("#e8843c")   # accents, filets
CREAM  = HexColor("#faf3ec")   # fond des encadres
MUTE   = HexColor("#8a7f72")   # byline, labels
RULE   = HexColor("#c9c2ba")

BYLINE = os.environ.get("MD2PDF_BYLINE", "21 juin 2026  ·  AGB  ·  EBC")

S = {
    "title":  ParagraphStyle("title", fontName="Times-Bold", fontSize=23, leading=27,
                             textColor=BROWN, alignment=TA_CENTER, spaceAfter=4),
    "sub":    ParagraphStyle("sub", fontName="Times-Italic", fontSize=12.5, leading=16,
                             textColor=INK, alignment=TA_CENTER, spaceAfter=6),
    "byline": ParagraphStyle("byline", fontName="Times-Roman", fontSize=9, leading=12,
                             textColor=MUTE, alignment=TA_CENTER, spaceAfter=2),
    "h2":     ParagraphStyle("h2", fontName="Times-Bold", fontSize=14.5, leading=18,
                             textColor=BROWN, spaceBefore=11, spaceAfter=4, keepWithNext=True),
    "h3":     ParagraphStyle("h3", fontName="Times-BoldItalic", fontSize=11.5, leading=15,
                             textColor=BROWN, spaceBefore=9, spaceAfter=3, keepWithNext=True),
    "h4":     ParagraphStyle("h4", fontName="Times-Bold", fontSize=10.5, leading=14,
                             textColor=BROWN, spaceBefore=7, spaceAfter=2, keepWithNext=True),
    "body":   ParagraphStyle("body", fontName="Times-Roman", fontSize=10.5, leading=15,
                             textColor=INK, alignment=TA_JUSTIFY, spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName="Times-Roman", fontSize=10.5, leading=15,
                             textColor=INK, alignment=TA_JUSTIFY, leftIndent=16,
                             firstLineIndent=-11, spaceAfter=4),
    "subbullet": ParagraphStyle("subbullet", fontName="Times-Roman", fontSize=10, leading=14,
                                textColor=INK, alignment=TA_JUSTIFY, leftIndent=28,
                                firstLineIndent=-10, spaceAfter=3),
    "ol":     ParagraphStyle("ol", fontName="Times-Roman", fontSize=10.5, leading=15,
                             textColor=INK, alignment=TA_JUSTIFY, leftIndent=18,
                             firstLineIndent=-14, spaceAfter=4),
    "quote":  ParagraphStyle("quote", fontName="Times-Roman", fontSize=10, leading=14.5,
                             textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5),
    "code":   ParagraphStyle("code", fontName="Courier", fontSize=8.0, leading=11.2,
                             textColor=INK, spaceAfter=0),
    "th":     ParagraphStyle("th", fontName="Times-Bold", fontSize=9.0, leading=11.5,
                             textColor=BROWN),
    "td":     ParagraphStyle("td", fontName="Times-Roman", fontSize=9.0, leading=12,
                             textColor=INK),
}

WINANSI_MAP = {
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


def winansi_safe(text):
    """Remplace les glyphes hors WinAnsi (CP1252) pour eviter tout carre .notdef."""
    for src, dst in WINANSI_MAP.items():
        if src in text:
            text = text.replace(src, dst)
    out = []
    for ch in text:
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            out.append("?")
    return "".join(out)


def inline(text):
    """Echappe XML puis applique code inline, gras, italique, liens et <br/>."""
    text = re.sub(r"<br\s*/?>", "@@BR@@", text, flags=re.I)
    text = winansi_safe(text)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\(\)\[([^\]]+)\]\((https?://[^)]+)\)\)", r"([\1](\2))", text)
    codes = []

    def _stash_code(m):
        codes.append(m.group(1))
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
    """Encadre cream + barre orange a gauche (un paragraphe par ligne >)."""
    paras = [Paragraph(inline(l), S["quote"]) for l in lines]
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
    """Bloc de code chasse fixe sur fond creme avec filet brun a gauche."""
    paras = []
    for l in lines:
        safe = winansi_safe(l).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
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
    if header[0].strip() == "#":          # colonne numero etroite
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
    canvas.setFont("Times-Roman", 8)
    canvas.setFillColor(MUTE)
    title_txt = winansi_safe(doc.title or "Coram Deo")
    canvas.drawString(doc.leftMargin, y, title_txt[:95])
    canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, y, f"Page {doc.page}")
    canvas.restoreState()


def build(md_path, pdf_path):
    raw = open(md_path, encoding="utf-8").read().splitlines()
    doc_title = next((l[2:].strip() for l in raw if l.startswith("# ")), "")
    doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                            leftMargin=0.5 * inch, rightMargin=0.5 * inch,
                            topMargin=0.5 * inch, bottomMargin=0.58 * inch,
                            title=winansi_safe(doc_title))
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
            story.append(Spacer(1, 2)); story.append(code_block(buf)); story.append(Spacer(1, 6))
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), S["title"]))
        elif line.startswith("#### "):
            first_h = False
            story.append(Paragraph(inline(line[5:]), S["h4"]))
        elif line.startswith("### "):
            if first_h:                       # le premier ### avant tout ## est le sous-titre + byline
                story.append(Paragraph(inline(line[4:]), S["sub"]))
                story.append(Spacer(1, 4))
                story.append(Paragraph(winansi_safe(BYLINE), S["byline"]))
                story.append(HRFlowable(width="40%", thickness=0.8, color=ORANGE,
                                        spaceBefore=8, spaceAfter=4, hAlign="CENTER"))
                first_h = False
            else:                             # les suivants sont des sous-sections
                story.append(Paragraph(inline(line[4:]), S["h3"]))
        elif line.startswith("## "):
            first_h = False
            story.append(Paragraph(inline(line[3:]), S["h2"]))
            story.append(HRFlowable(width="100%", thickness=0.8, color=ORANGE,
                                    spaceBefore=1, spaceAfter=6))
        elif line.strip() == "<!-- pagebreak -->":
            story.append(PageBreak())
        elif line.strip() == "---":
            pass  # les filets de section sont portes par les en-tetes
        elif line.startswith(">"):
            buf = []
            while i < len(raw) and raw[i].lstrip().startswith(">"):
                buf.append(raw[i].lstrip()[1:].strip())
                i += 1
            story.append(Spacer(1, 2)); story.append(callout(buf)); story.append(Spacer(1, 6))
            continue
        elif line.lstrip().startswith("|"):
            rows = []
            while i < len(raw) and raw[i].lstrip().startswith("|"):
                if not is_sep(raw[i]):
                    rows.append(split_row(raw[i]))
                i += 1
            story.append(Spacer(1, 2)); story.append(table(rows, cw)); story.append(Spacer(1, 8))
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


if __name__ == "__main__":
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + ".pdf"
    build(src, out)
    print("PDF genere :", os.path.abspath(out))
