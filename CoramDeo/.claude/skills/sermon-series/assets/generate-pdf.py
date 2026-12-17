#!/usr/bin/env python3
"""
Générateur de plan de série expositive (perspective John MacArthur).

Convertit un JSON de plan de série en PDF formaté et en Markdown miroir.
Modèle : exposition suivie d'un livre (lectio continua), découpée selon les
unités du texte et non selon un nombre de semaines fixé d'avance.

Usage : python generate-pdf.py <input.json> [output.pdf]
        python generate-pdf.py --selftest
"""

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import tempfile

from reportlab.platypus import Paragraph, Spacer, Table, TableStyle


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
RULE_GRAY = _pdf.RULE_GRAY
CONTENT_WIDTH = _pdf.CONTENT_WIDTH
build_styles = _pdf.build_styles
section_header = _pdf.section_header
add_section = _pdf.add_section
add_title_banner = _pdf.add_title_banner
make_page_footer = _pdf.make_page_footer
create_doc = _pdf.create_doc
escape_rl = _pdf.escape_rl
md_escape_cell = _pdf.md_escape_cell
atomic_write_text = _pdf.atomic_write_text

FOOTER_LABEL = "Plan de série expositive · perspective John MacArthur · produit avec l'assistance de l'IA"


def _rule_table(story, headers, rows, col_fractions, styles):
    """Tableau « Quiet Doctrine » : sans aplat, filets fins entre les lignes."""
    header_row = [Paragraph(escape_rl(h), styles["table_header"]) for h in headers]
    data = [header_row]
    for row in rows:
        data.append([Paragraph(escape_rl(c or ""), styles["table_cell"]) for c in row])

    col_widths = [f * CONTENT_WIDTH for f in col_fractions]
    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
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
    ]))
    story.append(table)
    story.append(Spacer(1, 18))


def add_source_level(story, source_level, styles):
    """Niveau de l'échelle de sources MacArthur atteint pour cette série."""
    section_header(story, "Niveau de source", styles)
    story.append(Paragraph(
        escape_rl(
            source_level
            or "Non déclaré. Traiter ce plan comme non attribué à John MacArthur."
        ),
        styles["body"],
    ))


def add_pericopes(story, pericopes, styles):
    """Le cœur du plan : le découpage en unités de texte."""
    section_header(story, "Découpage en unités d'exposition", styles)
    if not pericopes:
        story.append(Paragraph("Aucune unité fournie.", styles["body"]))
        return

    headers = ["No", "Passage", "Base du découpage", "Titre", "Propos central", "Source"]
    rows = [
        [
            p.get("unit", ""),
            p.get("passage", ""),
            p.get("unit_basis", ""),
            p.get("exposition_title", ""),
            p.get("main_point", ""),
            p.get("macarthur_source", ""),
        ]
        for p in pericopes
    ]
    # Colonne « No » à 0.065 (> 31 pt, 17 pt utiles) : empêche toute coupure « N\no ».
    _rule_table(story, headers, rows, [0.065, 0.14, 0.205, 0.16, 0.28, 0.15], styles)


def add_doctrinal_map(story, entries, styles):
    """Où chaque locus doctrinal tombe dans le livre."""
    section_header(story, "Carte doctrinale du livre", styles)
    if not entries:
        story.append(Paragraph("Aucun locus fourni.", styles["body"]))
        return
    headers = ["Locus (Biblical Doctrine)", "Unités", "Note"]
    rows = [[e.get("locus", ""), e.get("units", ""), e.get("note", "")] for e in entries]
    _rule_table(story, headers, rows, [0.28, 0.14, 0.58], styles)


def add_difficult_texts(story, entries, styles):
    """Textes qui exigent un traitement doctrinal explicite avant d'y arriver."""
    section_header(story, "Textes exigeants", styles)
    if not entries:
        story.append(Paragraph("Aucun texte signalé.", styles["body"]))
        return

    for e in entries:
        story.append(Paragraph(escape_rl(e.get("passage", "")), styles["body_bold"]))
        if e.get("issue"):
            story.append(Paragraph("Difficulté", styles["body_label"]))
            story.append(Paragraph(escape_rl(e["issue"]), styles["body_content_tight"]))
        if e.get("macarthur_reading"):
            story.append(Paragraph("Lecture retenue", styles["body_label"]))
            story.append(Paragraph(escape_rl(e["macarthur_reading"]), styles["body_content_tight"]))
        if e.get("source_level"):
            story.append(Paragraph("Niveau de source", styles["body_label"]))
            story.append(Paragraph(escape_rl(e["source_level"]), styles["body_content_tight"]))
        story.append(Spacer(1, 8))


def add_preaching_notes(story, notes, styles):
    section_header(story, "Notes de mise en œuvre", styles)
    labels = [
        ("cadence", "Cadence"),
        ("unit_sizing", "Calibrage des unités"),
        ("gaps", "Lacunes du corpus"),
    ]
    for key, label in labels:
        if notes.get(key):
            story.append(Paragraph(label, styles["body_label"]))
            story.append(Paragraph(escape_rl(notes[key]), styles["body_content_tight"]))


# --- Markdown ---

def _md_cell(text):
    """Alias conservé pour compatibilité ; délègue à `pdf_utils.md_escape_cell`."""
    return md_escape_cell(text)


def generate_markdown(data, output_path):
    lines = []
    book = data.get("book", "")
    lines.append(f"# Série expositive : {book}".rstrip())
    lines.append("")

    if data.get("series_title"):
        lines.append(f"**{data['series_title']}**")
        lines.append("")

    meta = [p for p in [data.get("date"), data.get("pastor_name")] if p]
    if meta:
        lines.append(" · ".join(meta))
        lines.append("")

    lines.append("---")
    lines.append("")

    lines.append("## Niveau de source")
    lines.append("")
    lines.append(
        data.get("source_level")
        or "Non déclaré. Traiter ce plan comme non attribué à John MacArthur."
    )
    lines.append("")

    if data.get("book_survey"):
        lines.append("## Introduction au livre")
        lines.append("")
        lines.append(data["book_survey"].strip())
        lines.append("")

    if data.get("argument_structure"):
        lines.append("## Structure de l'argument")
        lines.append("")
        lines.append(data["argument_structure"].strip())
        lines.append("")

    if data.get("pericope_division"):
        lines.append("## Découpage en unités d'exposition")
        lines.append("")
        lines.append("| No | Passage | Base du découpage | Titre | Propos central | Source |")
        lines.append("|---|---|---|---|---|---|")
        for p in data["pericope_division"]:
            lines.append("| {} | {} | {} | {} | {} | {} |".format(
                md_escape_cell(p.get("unit", "")),
                f"**{md_escape_cell(p.get('passage', ''))}**",
                md_escape_cell(p.get("unit_basis", "")),
                md_escape_cell(p.get("exposition_title", "")),
                md_escape_cell(p.get("main_point", "")),
                md_escape_cell(p.get("macarthur_source", "")),
            ))
        lines.append("")

    if data.get("doctrinal_map"):
        lines.append("## Carte doctrinale du livre")
        lines.append("")
        lines.append("| Locus (Biblical Doctrine) | Unités | Note |")
        lines.append("|---|---|---|")
        for e in data["doctrinal_map"]:
            lines.append("| {} | {} | {} |".format(
                md_escape_cell(e.get("locus", "")),
                md_escape_cell(e.get("units", "")),
                md_escape_cell(e.get("note", "")),
            ))
        lines.append("")

    if data.get("difficult_texts"):
        lines.append("## Textes exigeants")
        lines.append("")
        for e in data["difficult_texts"]:
            lines.append(f"### {e.get('passage', '')}")
            lines.append("")
            for key, label in [("issue", "Difficulté"),
                               ("macarthur_reading", "Lecture retenue"),
                               ("source_level", "Niveau de source")]:
                if e.get(key):
                    lines.append(f"**{label}**")
                    lines.append("")
                    lines.append(e[key])
                    lines.append("")

    notes = data.get("preaching_notes") or {}
    if any(notes.values()):
        lines.append("## Notes de mise en œuvre")
        lines.append("")
        for key, label in [("cadence", "Cadence"),
                           ("unit_sizing", "Calibrage des unités"),
                           ("gaps", "Lacunes du corpus")]:
            if notes.get(key):
                lines.append(f"**{label}**")
                lines.append("")
                lines.append(notes[key])
                lines.append("")

    if data.get("source_hash"):
        lines.append(f"<!-- source_hash: {data['source_hash']} -->")

    atomic_write_text(output_path, "\n".join(lines).rstrip() + "\n")
    return os.path.abspath(output_path)


# --- Générateur principal ---

def generate_pdf(json_path, output_path=None):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not output_path:
        book = data.get("book", "serie")
        safe = book.replace(":", "-").replace(" ", "-").replace(".", "-")
        output_path = f"Serie-MacArthur-{safe}.pdf"

    doc = create_doc(
        output_path,
        title=f"Série expositive : {data.get('book', '')}",
        author=data.get("pastor_name", ""),
        keywords=data.get("source_hash", ""),
    )
    styles = build_styles()
    story = []

    meta_parts = [p for p in [data.get("date"), data.get("pastor_name")] if p]
    subtitle = data.get("book", "")
    if data.get("series_title"):
        subtitle = f"{subtitle} · {data['series_title']}"
    add_title_banner(
        story,
        "SÉRIE EXPOSITIVE (PERSPECTIVE MACARTHUR)",
        subtitle,
        meta_parts,
        styles,
    )

    add_source_level(story, data.get("source_level", ""), styles)

    if data.get("book_survey"):
        add_section(story, "Introduction au livre", data["book_survey"], styles)

    if data.get("argument_structure"):
        add_section(story, "Structure de l'argument", data["argument_structure"], styles)

    add_pericopes(story, data.get("pericope_division", []), styles)

    if data.get("doctrinal_map"):
        add_doctrinal_map(story, data["doctrinal_map"], styles)

    if data.get("difficult_texts"):
        add_difficult_texts(story, data["difficult_texts"], styles)

    if data.get("preaching_notes"):
        add_preaching_notes(story, data["preaching_notes"], styles)

    page_footer = make_page_footer(language="fr", label=FOOTER_LABEL)
    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)

    md_path = os.path.splitext(output_path)[0] + ".md"
    md_result = generate_markdown(data, md_path)
    return os.path.abspath(output_path), md_result


def _selftest():
    """Vérifie échappement XML ReportLab, en-tête « No » sans césure et déterminisme."""
    sample = {
        "book": "Jacques",
        "series_title": 'Foi & Œuvres <test> "quote"',
        "date": "2026-06-06",
        "pastor_name": "R&D",
        "source_level": "Niveau 1 & <b>non ferme.",
        "book_survey": 'Survey avec <mot>, R&D et "quote".',
        "argument_structure": "Structure <b>non ferme.",
        "pericope_division": [{
            "unit": "129",
            "passage": "Jacques 1.1-12",
            "unit_basis": "Inclusio & <mot>",
            "exposition_title": 'Joie & "épreuve"',
            "main_point": "Propos <b>non ferme.",
            "macarthur_source": "GTY 59-1",
        }],
        "doctrinal_map": [{"locus": "Sotériologie & <foi>", "units": "1", "note": '"quote"'}],
        "difficult_texts": [{
            "passage": "Jc 2.14-26",
            "issue": "<b>non ferme. <mot>",
            "macarthur_reading": "R&D & justification",
            "source_level": "Niveau 1",
        }],
        "preaching_notes": {"cadence": "R&D", "unit_sizing": "<mot>", "gaps": '"aucune"'},
        "source_hash": "fedcba9876543210",
    }
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "serie.json")
        p1 = os.path.join(td, "serie1.pdf")
        p2 = os.path.join(td, "serie2.pdf")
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
            assert "N\no" not in full, "En-tête 'No' coupé sur deux lignes"
            for expected in ("<b>non ferme.", "<mot>", "R&D", '"quote"'):
                assert expected in full, f"Chaîne absente du PDF : {expected!r}"
    print("selftest OK")


def _build_parser():
    p = argparse.ArgumentParser(description="Génère un PDF et un Markdown de plan de série expositive.")
    p.add_argument("--selftest", action="store_true", help="Exécute les auto-tests.")
    p.add_argument("input_json", nargs="?", help="Fichier JSON du plan de série.")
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
