#!/usr/bin/env python3
"""Utilitaires PDF partagés pour les générateurs ReportLab de CoramDeo.

Implémentation minimale mais complète de l'API importée par les générateurs
de skills (palette, polices Unicode serif, CONTENT_WIDTH, échappement XML
ReportLab, écriture atomique LF et aides de mise en page).
"""

import os
import sys
import tempfile
from xml.sax.saxutils import escape as _xml_escape

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate

# Sortie PDF déterministe octet pour octet entre deux exécutions sur même contenu.
rl_config.invariant = 1

# --- Palette ("Quiet Doctrine") ---
NAVY = HexColor("#1A2A40")
GOLD = HexColor("#B8893A")
SLATE = HexColor("#5A5A5A")
LIGHT_BG = HexColor("#F7F3EA")
RULE_GRAY = HexColor("#CCCCCC")
WHITE = colors.white
INK = HexColor("#222222")

# --- Polices ---
SERIF_BODY = "Times-Roman"
SERIF_BOLD = "Times-Bold"
SERIF_ITALIC = "Times-Italic"
SERIF_BOLD_ITALIC = "Times-BoldItalic"
SMALL_CAPS = "Helvetica"  # substitut aux petites capitales (~8 pt)
UNICODE_CMAP = None


def escape_rl(text):
    """Échappe une chaîne brute pour un balisage XML ReportLab `Paragraph()`."""
    if text is None:
        return ""
    return _xml_escape(str(text), {'"': "&quot;"})


def md_escape_cell(text):
    """Échappe antislashs, barres verticales et sauts de ligne pour une cellule Markdown."""
    if text is None:
        return ""
    return str(text).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def atomic_write_text(path, text, encoding="utf-8"):
    """Écrit `text` en UTF-8 / LF de façon atomique via un fichier temporaire adjacent."""
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    os.makedirs(parent, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding=encoding,
            newline="\n",
            dir=parent,
            prefix=".tmp-",
            delete=False,
        ) as tmp:
            tmp_path = tmp.name
            tmp.write(normalized)
        os.replace(tmp_path, abs_path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


def _register_unicode_serif():
    """Enregistre une famille serif Unicode système (Windows, macOS, Linux).

    Retourne `(regular, bold, italic, bold_italic, cmap)` ou `None` si aucune
    famille système n'est trouvée (repli sur les polices Type1 intégrées).
    """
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

    names = ("SerifUni", "SerifUni-Bold", "SerifUni-Italic", "SerifUni-BoldItalic")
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
                "SerifUni",
                normal=names[0],
                bold=names[1],
                italic=names[2],
                boldItalic=names[3],
            )
            cmap = set(fonts[0].face.charToGlyph.keys())
            return names[0], names[1], names[2], names[3], cmap
        except Exception as exc:
            print(
                f"Avertissement pdf_utils : impossible d'enregistrer {faces[0]} ({exc})",
                file=sys.stderr,
            )
    return None


_uni_serif = _register_unicode_serif()
if _uni_serif:
    SERIF_BODY, SERIF_BOLD, SERIF_ITALIC, SERIF_BOLD_ITALIC, UNICODE_CMAP = _uni_serif

# --- Géométrie de page ---
PAGE_W, PAGE_H = letter
LEFT_MARGIN = RIGHT_MARGIN = 0.9 * inch
TOP_MARGIN = 0.85 * inch
BOTTOM_MARGIN = 0.85 * inch
CONTENT_WIDTH = PAGE_W - LEFT_MARGIN - RIGHT_MARGIN


def create_doc(output_path, title="", author="", keywords=""):
    """Retourne un SimpleDocTemplate dimensionné selon la géométrie partagée."""
    return SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=LEFT_MARGIN,
        rightMargin=RIGHT_MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
        title=title,
        author=author,
        keywords=keywords,
    )


def build_styles():
    """Retourne le dictionnaire de styles utilisé par tous les générateurs."""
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
            textColor=NAVY, spaceBefore=16, spaceAfter=3,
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
    }


def section_header(story, title, styles):
    """Titre de section marine en serif suivi d'un filet doré."""
    story.append(Paragraph(escape_rl(title), styles["section_header"]))
    story.append(HRFlowable(
        width="100%", thickness=1, color=GOLD,
        spaceBefore=1, spaceAfter=8, lineCap="round",
    ))


def add_section(story, title, text, styles):
    """En-tête suivi des paragraphes de corps séparés par ligne vide."""
    section_header(story, title, styles)
    for para in str(text).split("\n\n"):
        para = para.strip()
        if para:
            story.append(Paragraph(escape_rl(para), styles["body"]))


def add_title_banner(story, banner_title, passage, meta_parts, styles):
    """Bandeau de tête : surtitre, passage, métadonnées et filet doré."""
    kicker = ParagraphStyle(
        "kicker", fontName=SMALL_CAPS, fontSize=9, leading=12,
        textColor=GOLD, spaceAfter=4,
    )
    title_style = ParagraphStyle(
        "banner_title", fontName=SERIF_BOLD, fontSize=22, leading=25,
        textColor=NAVY, spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "banner_meta", fontName=SERIF_ITALIC, fontSize=10, leading=13,
        textColor=SLATE, spaceAfter=6,
    )

    story.append(HRFlowable(width="100%", thickness=2, color=NAVY,
                            spaceAfter=8, lineCap="round"))
    story.append(Paragraph(escape_rl(banner_title), kicker))
    if passage:
        story.append(Paragraph(escape_rl(passage), title_style))
    meta_parts = [escape_rl(p) for p in (meta_parts or []) if p]
    if meta_parts:
        story.append(Paragraph("  ·  ".join(meta_parts), meta_style))
    story.append(HRFlowable(width="100%", thickness=1, color=GOLD,
                            spaceBefore=2, spaceAfter=12, lineCap="round"))


def make_page_footer(scope="church", language="fr", label=None):
    """Retourne un rappel onPage dessinant un filet et le numéro de page."""
    page_word = "Page"
    if label is None:
        if language == "fr":
            label = "Recherche exégétique · perspective John MacArthur"
        else:
            label = "Sermon research · John MacArthur perspective"

    def _footer(canvas, doc):
        canvas.saveState()
        y = BOTTOM_MARGIN - 22
        canvas.setStrokeColor(RULE_GRAY)
        canvas.setLineWidth(0.5)
        canvas.line(LEFT_MARGIN, y + 10, PAGE_W - RIGHT_MARGIN, y + 10)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(SLATE)
        canvas.drawString(LEFT_MARGIN, y, label)
        canvas.drawRightString(
            PAGE_W - RIGHT_MARGIN, y, f"{page_word} {doc.page}"
        )
        canvas.restoreState()

    return _footer
