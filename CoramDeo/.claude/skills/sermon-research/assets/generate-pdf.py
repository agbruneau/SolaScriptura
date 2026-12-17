#!/usr/bin/env python3
"""
Générateur PDF de recherche exégétique (perspective John MacArthur).
Convertit un JSON structuré de recherche exégétique en document PDF formaté
et en document Markdown miroir.

Usage : python generate-pdf.py <input.json> [output.pdf]
        python generate-pdf.py --selftest
"""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile

from reportlab.platypus import KeepTogether, Paragraph, Spacer, Table, TableStyle


def _load_pdf_utils():
    if "coramdeo_pdf_utils" in sys.modules:
        return sys.modules["coramdeo_pdf_utils"]
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.normpath(os.path.join(here, "..", "..", "..", "shared", "pdf_utils.py"))
    spec = importlib.util.spec_from_file_location("coramdeo_pdf_utils", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["coramdeo_pdf_utils"] = mod
    spec.loader.exec_module(mod)
    return mod


_pdf = _load_pdf_utils()
NAVY = _pdf.NAVY
GOLD = _pdf.GOLD
LIGHT_BG = _pdf.LIGHT_BG
RULE_GRAY = _pdf.RULE_GRAY
CONTENT_WIDTH = _pdf.CONTENT_WIDTH
SMALL_CAPS = _pdf.SMALL_CAPS
build_styles = _pdf.build_styles
section_header = _pdf.section_header
add_section = _pdf.add_section
add_title_banner = _pdf.add_title_banner
make_page_footer = _pdf.make_page_footer
create_doc = _pdf.create_doc
escape_rl = _pdf.escape_rl
md_escape_cell = _pdf.md_escape_cell
atomic_write_text = _pdf.atomic_write_text


# Map des types de renvois utilisés dans `cross_references[].type`.
# Accepte les anciennes valeurs anglaises pour rétro-compatibilité.
CROSS_REF_TYPE_LABELS = {
    "Direct parallel": "Parallèle direct",
    "Thematic connection": "Lien thématique",
    "OT background": "Arrière-plan AT",
    "Parallèle direct": "Parallèle direct",
    "Lien thématique": "Lien thématique",
    "Arrière-plan AT": "Arrière-plan AT",
}


def add_word_studies(story, word_studies, styles):
    """Tableau « Quiet Doctrine » : éditorial ouvert, sans aplat, filets fins."""
    section_header(story, "Étude des mots-clés", styles)

    if not word_studies:
        story.append(Paragraph("Aucune étude de mots fournie.", styles["body"]))
        return

    headers = [
        "Français", "Translit.",
        "Sens littéral", "Champ sémantique", "Traductions comparées",
    ]

    header_row = [Paragraph(escape_rl(h), styles["table_header"]) for h in headers]
    table_data = [header_row]

    for ws in word_studies:
        translations = ws.get("translations", {}) or {}
        trans_parts = []
        for k, v in translations.items():
            trans_parts.append(
                f'<font name="{SMALL_CAPS}" size="8" color="#5A5A5A">{escape_rl(k)}</font>'
                f'&nbsp;{escape_rl(v)}'
            )
        trans_text = " &nbsp;·&nbsp; ".join(trans_parts) if trans_parts else ""

        row = [
            Paragraph(escape_rl(ws.get("english", "")), styles["table_cell_bold"]),
            Paragraph(f'<i>{escape_rl(ws.get("transliteration", ""))}</i>', styles["table_cell"]),
            Paragraph(escape_rl(ws.get("literal_meaning", "")), styles["table_cell"]),
            Paragraph(escape_rl(ws.get("range_of_meaning", "")), styles["table_cell"]),
            Paragraph(trans_text, styles["table_cell"]),
        ]
        table_data.append(row)

    col_fractions = [0.146, 0.131, 0.162, 0.277, 0.284]
    col_widths = [f * CONTENT_WIDTH for f in col_fractions]

    table = Table(table_data, colWidths=col_widths, repeatRows=1)

    style_commands = [
        ("LINEABOVE", (0, 0), (-1, 0), 1.2, NAVY),
        ("LINEBELOW", (0, 0), (-1, 0), 0.4, NAVY),
        ("TOPPADDING", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 1), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 1), (-1, -2), 0.25, RULE_GRAY),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, NAVY),
    ]

    table.setStyle(TableStyle(style_commands))
    story.append(table)
    story.append(Spacer(1, 18))


def add_commentary_insights(story, insights, source_level, styles, sermon_links=None):
    """Section d'exposition précédée de la déclaration obligatoire du niveau de source."""
    section_header(story, "Apports des commentateurs", styles)

    story.append(Paragraph("Niveau de source", styles["body_label"]))
    if source_level:
        story.append(Paragraph(escape_rl(source_level), styles["body_content_tight"]))
    else:
        story.append(Paragraph(
            "Non déclaré. Traiter cette section comme non attribuée à John MacArthur.",
            styles["body_content_tight"],
        ))
    story.append(Spacer(1, 6))

    if sermon_links:
        add_sermon_links(story, sermon_links, styles)

    for para in str(insights or "").split("\n\n"):
        para = para.strip()
        if para:
            story.append(Paragraph(escape_rl(para), styles["body"]))


def sermon_code(url):
    """Extrait le code Grace to You de l'URL pour la colonne « Code » du tableau."""
    url = str(url or "")
    m = re.search(r"/sermons/series/(\d+)", url)
    if m:
        return "Série " + m.group(1)
    m = re.search(r"/(?:sermons|sermons-library)/([^/?#]+)", url)
    if m:
        return m.group(1)
    return ""


def add_sermon_links(story, links, styles):
    """Tableau des sermons Grace to You qui appuient l'exposition."""
    story.append(Paragraph("Sermons Grace to You", styles["body_label"]))

    headers = ["Code", "Sermon", "Passage"]
    table_data = [[Paragraph(escape_rl(h), styles["table_header"]) for h in headers]]

    for link in links:
        url = str(link.get("url", "")).strip()
        title_raw = str(link.get("title", "")).strip() or url
        passage = str(link.get("passage", "")).strip()
        if url:
            title_cell = (
                f'<a href="{escape_rl(url)}" color="#1A2A40">'
                f'<u>{escape_rl(title_raw)}</u></a>'
            )
        else:
            title_cell = escape_rl(title_raw)
        table_data.append([
            Paragraph(escape_rl(sermon_code(url)), styles["table_cell_bold"]),
            Paragraph(title_cell, styles["table_cell"]),
            Paragraph(escape_rl(passage), styles["table_cell"]),
        ])

    col_fractions = [0.15, 0.62, 0.23]
    table = Table(
        table_data,
        colWidths=[f * CONTENT_WIDTH for f in col_fractions],
        repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.2, NAVY),
        ("LINEBELOW", (0, 0), (-1, 0), 0.4, NAVY),
        ("TOPPADDING", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 1), (-1, -2), 0.25, RULE_GRAY),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, NAVY),
    ]))

    story.append(table)
    story.append(Spacer(1, 12))


def add_cross_references(story, cross_refs, styles):
    """Renvois au format liste de définitions."""
    section_header(story, "Renvois et passages parallèles", styles)

    if not cross_refs:
        story.append(Paragraph("Aucun renvoi fourni.", styles["body"]))
        return

    for ref in cross_refs:
        reference = escape_rl(ref.get("reference", ""))
        connection = escape_rl(ref.get("connection", ""))
        conn_type = ref.get("type", "")
        conn_type_fr = CROSS_REF_TYPE_LABELS.get(conn_type, conn_type)

        type_html = (
            f' &nbsp;<font name="{SMALL_CAPS}" size="8" color="#5A5A5A">'
            f'·&nbsp;{escape_rl(conn_type_fr)}</font>'
        ) if conn_type_fr else ""

        story.append(Paragraph(reference + type_html, styles["xref_head"]))
        story.append(Paragraph(connection, styles["xref_body"]))


def add_theological_themes(story, themes, styles):
    """Thèmes théologiques : titre serif gras et étiquettes discrètes."""
    section_header(story, "Thèmes théologiques", styles)

    if not themes:
        story.append(Paragraph("Aucun thème fourni.", styles["body"]))
        return

    for theme in themes:
        name = theme.get("name", "")
        in_text = theme.get("in_text", "")
        implication = theme.get("implication", "")

        story.append(Paragraph(escape_rl(name), styles["body_bold"]))

        if in_text:
            story.append(Paragraph("Dans le texte", styles["body_label"]))
            story.append(Paragraph(escape_rl(in_text), styles["body_content_tight"]))

        if implication:
            story.append(Paragraph("Pour votre assemblée", styles["body_label"]))
            story.append(Paragraph(escape_rl(implication), styles["body_content_tight"]))

        story.append(Spacer(1, 8))


def _shaded_prompts_table(rows, top_pad, bot_pad):
    """Segment de l'encadré crème à filet doré pour les pistes de réflexion."""
    gold_bar_width = 4
    content_col_width = CONTENT_WIDTH - gold_bar_width - 2
    t = Table(rows, colWidths=[gold_bar_width, content_col_width])
    cmds = [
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
    t.setStyle(TableStyle(cmds))
    return t


def add_thinking_prompts(story, prompts, styles):
    """Pistes de réflexion dans un encadré crème fractionnable sans titre orphelin."""
    if not prompts:
        section_header(story, "Pistes de réflexion", styles)
        story.append(Paragraph("Aucune piste fournie.", styles["body"]))
        return

    rows = [
        [None, Paragraph(f"<b>{i}.</b>  {escape_rl(prompt)}", styles["prompt"])]
        for i, prompt in enumerate(prompts, 1)
    ]

    section_para = Paragraph("Pistes de réflexion", styles["section_header"])
    first_table = _shaded_prompts_table(
        [rows[0]],
        top_pad=12,
        bot_pad=12 if len(rows) == 1 else 4,
    )
    story.append(KeepTogether([section_para, first_table]))

    if len(rows) > 1:
        rest_table = _shaded_prompts_table(rows[1:], top_pad=4, bot_pad=12)
        story.append(rest_table)


# --- Générateur Markdown ---


def _md_escape_cell(text):
    """Alias conservé pour compatibilité ; délègue à `pdf_utils.md_escape_cell`."""
    return md_escape_cell(text)


def _md_paragraphs(text):
    if not text:
        return ""
    return text.strip()


def generate_markdown(data, output_path):
    """Écrit le fichier Markdown miroir en UTF-8 / LF de façon atomique."""
    lines = []

    passage = data.get("passage", "")
    lines.append(f"# Recherche exégétique (perspective MacArthur) : {passage}".rstrip())
    lines.append("")

    meta_parts = [p for p in [data.get("date"), data.get("pastor_name"), data.get("church_name")] if p]
    if meta_parts:
        lines.append(" · ".join(f"**{p}**" for p in meta_parts))
        lines.append("")

    lines.append("---")
    lines.append("")

    if data.get("passage_context"):
        lines.append("## Contexte du passage")
        lines.append("")
        lines.append(_md_paragraphs(data["passage_context"]))
        lines.append("")

    if data.get("historical_background"):
        lines.append("## Arrière-plan historique et culturel")
        lines.append("")
        lines.append(_md_paragraphs(data["historical_background"]))
        lines.append("")

    if data.get("word_studies"):
        lines.append("## Étude des mots-clés")
        lines.append("")
        lines.append("| Français | Translit. | Sens littéral | Champ sémantique | Traductions comparées |")
        lines.append("|---|---|---|---|---|")
        for ws in data["word_studies"]:
            translations = ws.get("translations", {}) or {}
            trans_text = " · ".join(f"_{k}_ {v}" for k, v in translations.items())
            lines.append(
                "| {english} | {translit} | {literal} | {range_} | {trans} |".format(
                    english=f"**{md_escape_cell(ws.get('english', ''))}**",
                    translit=f"_{md_escape_cell(ws.get('transliteration', ''))}_",
                    literal=md_escape_cell(ws.get("literal_meaning", "")),
                    range_=md_escape_cell(ws.get("range_of_meaning", "")),
                    trans=md_escape_cell(trans_text),
                )
            )
        lines.append("")

    if data.get("commentary_insights") or data.get("source_level"):
        lines.append("## Apports des commentateurs")
        lines.append("")
        lines.append("**Niveau de source**")
        lines.append("")
        lines.append(
            data.get("source_level")
            or "Non déclaré. Traiter cette section comme non attribuée à John MacArthur."
        )
        lines.append("")
        if data.get("sermon_links"):
            lines.append("**Sermons Grace to You**")
            lines.append("")
            lines.append("| Code | Sermon | Passage |")
            lines.append("|---|---|---|")
            for link in data["sermon_links"]:
                url = str(link.get("url", "")).strip()
                title = md_escape_cell(str(link.get("title", "")).strip() or url)
                passage = md_escape_cell(str(link.get("passage", "")).strip())
                if url:
                    title = f"[{title}]({url})"
                lines.append(f"| {sermon_code(url)} | {title} | {passage} |")
            lines.append("")
        if data.get("commentary_insights"):
            lines.append(_md_paragraphs(data["commentary_insights"]))
            lines.append("")

    if data.get("cross_references"):
        lines.append("## Renvois et passages parallèles")
        lines.append("")
        for ref in data["cross_references"]:
            reference = ref.get("reference", "")
            connection = ref.get("connection", "")
            conn_type = ref.get("type", "")
            conn_type_fr = CROSS_REF_TYPE_LABELS.get(conn_type, conn_type)
            head = f"**{reference}**"
            if conn_type_fr:
                head += f" · _{conn_type_fr}_"
            lines.append(head)
            if connection:
                lines.append("")
                lines.append(connection)
            lines.append("")

    if data.get("theological_themes"):
        lines.append("## Thèmes théologiques")
        lines.append("")
        for theme in data["theological_themes"]:
            name = theme.get("name", "")
            in_text = theme.get("in_text", "")
            implication = theme.get("implication", "")
            if name:
                lines.append(f"### {name}")
                lines.append("")
            if in_text:
                lines.append("**Dans le texte**")
                lines.append("")
                lines.append(in_text)
                lines.append("")
            if implication:
                lines.append("**Pour votre assemblée**")
                lines.append("")
                lines.append(implication)
                lines.append("")

    if data.get("thinking_prompts"):
        lines.append("## Pistes de réflexion")
        lines.append("")
        for i, prompt in enumerate(data["thinking_prompts"], 1):
            lines.append(f"{i}. {prompt}")
        lines.append("")

    if data.get("source_hash"):
        lines.append(f"<!-- source_hash: {data['source_hash']} -->")

    atomic_write_text(output_path, "\n".join(lines).rstrip() + "\n")
    return os.path.abspath(output_path)


# --- Générateur principal ---

def generate_pdf(json_path, output_path=None):
    """Génère le PDF formaté et le Markdown miroir depuis le JSON de recherche."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not output_path:
        passage = data.get("passage", "recherche")
        safe_name = passage.replace(":", "-").replace(" ", "-")
        output_path = f"Recherche-MacArthur-{safe_name}.pdf"

    doc = create_doc(
        output_path,
        title=f"Recherche exégétique (perspective MacArthur) : {data.get('passage', '')}",
        author=data.get("pastor_name", ""),
        keywords=data.get("source_hash", ""),
    )

    styles = build_styles()
    story = []

    meta_parts = [p for p in (data.get("date"), data.get("pastor_name"), data.get("church_name")) if p]
    add_title_banner(
        story,
        "RECHERCHE EXÉGÉTIQUE (PERSPECTIVE MACARTHUR)",
        data.get("passage", ""),
        meta_parts,
        styles,
    )

    if data.get("passage_context"):
        add_section(story, "Contexte du passage", data["passage_context"], styles)

    if data.get("historical_background"):
        add_section(
            story,
            "Arrière-plan historique et culturel",
            data["historical_background"],
            styles,
        )

    if data.get("word_studies"):
        add_word_studies(story, data["word_studies"], styles)

    if data.get("commentary_insights") or data.get("source_level"):
        add_commentary_insights(
            story,
            data.get("commentary_insights", ""),
            data.get("source_level", ""),
            styles,
            data.get("sermon_links"),
        )

    if data.get("cross_references"):
        add_cross_references(story, data["cross_references"], styles)

    if data.get("theological_themes"):
        add_theological_themes(story, data["theological_themes"], styles)

    if data.get("thinking_prompts"):
        add_thinking_prompts(story, data["thinking_prompts"], styles)

    page_footer = make_page_footer(
        "church",
        language="fr",
        label="Recherche exégétique · perspective John MacArthur · produit avec l'assistance de l'IA",
    )
    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)

    md_path = os.path.splitext(output_path)[0] + ".md"
    md_result = generate_markdown(data, md_path)

    return os.path.abspath(output_path), md_result


# --- Entrée CLI ---

def _selftest():
    """Vérifie sermon_code(), l'échappement XML ReportLab et le déterminisme binaire."""
    cases = {
        "https://www.gty.org/sermons/90-226": "90-226",
        "https://www.gty.org/sermons/90-208/creation-believe-it-or-not-part-1": "90-208",
        "https://www.gty.org/library/sermons-library/90-221/the-rest-of-creation": "90-221",
        "https://www.gty.org/sermons/series/255/the-battle-for-the-beginning": "Série 255",
        "https://www.gty.org/sermons/1615": "1615",
        "https://example.org/quelque-chose": "",
        "": "",
        None: "",
    }
    for url, expected in cases.items():
        got = sermon_code(url)
        assert got == expected, f"sermon_code({url!r}) = {got!r}, attendu {expected!r}"

    # Test d'échappement XML ReportLab (&, <, >, ") et déterminisme binaire
    sample = {
        "passage": 'Jacques 1.1-12 "test"',
        "date": "2026-06-06",
        "pastor_name": "R&D",
        "church_name": "EBC",
        "passage_context": 'Texte avec <b>non ferme. Comparaison <mot> en contexte. R&D et "quote".',
        "historical_background": "A < B & C > D",
        "word_studies": [{
            "english": "<b>mot</b>",
            "transliteration": "pōs <gr>",
            "literal_meaning": "R&D",
            "range_of_meaning": '"sens"',
            "translations": {"NEG": "R&D <1>"},
        }],
        "source_level": "Niveau 1 & <test>",
        "sermon_links": [{
            "title": 'Grace & Peace <Part 1> "live"',
            "passage": "Jc 1.1-12",
            "url": "https://www.gty.org/sermons/59-1?a=1&b=2",
        }],
        "commentary_insights": "Exposition <b>non ferme. R&D <mot>.",
        "cross_references": [{"reference": "1 P 1.6-7", "type": "Parallèle direct", "connection": "A & B < C"}],
        "theological_themes": [{"name": "Thème & <test>", "in_text": "<b>ouvert", "implication": '"quote"'}],
        "thinking_prompts": ['Question <b>non ferme. <mot> R&D "quote"'],
        "source_hash": "0123456789abcdef",
    }
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "in.json")
        p1 = os.path.join(td, "out1.pdf")
        p2 = os.path.join(td, "out2.pdf")
        atomic_write_text(jp, json.dumps(sample, ensure_ascii=False))
        _, md1 = generate_pdf(jp, p1)
        generate_pdf(jp, p2)
        with open(p1, "rb") as f1, open(p2, "rb") as f2:
            b1, b2 = f1.read(), f2.read()
        assert hashlib.sha256(b1).hexdigest() == hashlib.sha256(b2).hexdigest(), "PDF non déterministe"
        with open(md1, "rb") as fm:
            assert b"\r\n" not in fm.read(), "CRLF détecté dans le .md généré"
        try:
            import pymupdf
        except ImportError:
            pymupdf = None
        if pymupdf is not None:
            with pymupdf.open(p1) as doc:
                full = "\n".join(page.get_text("text") for page in doc)
            for expected in ("<b>non ferme.", "<mot>", "R&D", '"quote"'):
                assert expected in full, f"Chaîne absente du PDF : {expected!r}"
    print("selftest OK :", len(cases), "cas + échappement XML + déterminisme")


def _build_parser():
    p = argparse.ArgumentParser(description="Génère un PDF et un Markdown de recherche exégétique.")
    p.add_argument("--selftest", action="store_true", help="Exécute les auto-tests.")
    p.add_argument("input_json", nargs="?", help="Fichier JSON de recherche.")
    p.add_argument("output_pdf", nargs="?", help="Chemin du PDF de sortie (optionnel).")
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.selftest:
        _selftest()
        return 0
    if not args.input_json:
        parser.error("argument requis : <input.json> (ou --selftest)")
    pdf_path, md_path = generate_pdf(args.input_json, args.output_pdf)
    print(f"PDF généré : {pdf_path}")
    print(f"Markdown généré : {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
