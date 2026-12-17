# -*- coding: utf-8 -*-
"""Régénère les dérivés d'une péricope depuis son index.html (décision D2 : HTML canonique).

    python tools/regen.py [--only-md] [--footers] [--intros] [dossier ...]

Sans dossier : tout le corpus. Chaque péricope reçoit son .md et son .pdf,
produits par le générateur du skill sermon-research avec le `source_hash` du HTML.
--only-md  : saute le PDF (passe rapide ; check.py signalera les PDF périmés).
--footers  : réécrit seulement la ligne de déclaration dans le pied des 924 pages.
--intros   : recherches globales (00 - Introduction/Recherche.md, source) vers leur .pdf.

Le pied de chaque page porte la déclaration d'usage de l'IA et, pour une péricope,
l'état de la vérification d'attribution lu dans tools/couverture.json. Corriger le
contenu dans le HTML, jamais dans le .md ni le .pdf.
"""
import argparse
import glob
import importlib.util
import json
import os
import re
import sys
import tempfile

if __package__:
    from . import common, pages, sources
else:
    import common
    import pages
    import sources

GEN = os.path.join(pages.ROOT, '.claude', 'skills', 'sermon-research', 'assets', 'generate-pdf.py')
COUVERTURE = os.path.join(pages.ROOT, 'tools', 'couverture.json')
IA = ("Texte produit avec l'assistance de l'IA générative (Claude, Anthropic) "
      "sous la direction d'André-Guy Bruneau · méthode : README du dépôt")


def generator():
    from reportlab import rl_config
    rl_config.invariant = 1
    spec = importlib.util.spec_from_file_location('generate_pdf', GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rel(path):
    return os.path.relpath(path, pages.ROOT).replace(os.sep, '/')


def couverture():
    with open(COUVERTURE, encoding='utf-8') as f:
        return json.load(f)


def footer_line(page_dir, cov, pericopes):
    """Texte de la ligne de déclaration pour la page du dossier donné (chemin relatif)."""
    if page_dir not in pericopes:
        return IA
    date = cov.get(page_dir)
    return IA + (f' · Attribution à John MacArthur vérifiée le {date}' if date
                 else ' · Attribution à John MacArthur non vérifiée')


def stamp_footer(page_html, line):
    """Pose (ou remplace) la ligne de déclaration juste avant licence/retour/sdg du pied."""
    tag = f'  <p class="footer__line footer__ia">{line}</p>\n'
    s = re.sub(r'[ \t]*<p class="footer__line footer__ia">.*?</p>\r?\n?', '', page_html, flags=re.S)
    anchor = re.search(r'[ \t]*(?:<!-- SS:LICENSE:START -->|<p class="footer__(?:licence|retour|sdg)")', s)
    if not anchor:
        raise ValueError('pied sans footer__licence, footer__retour ni footer__sdg')
    return s[:anchor.start()] + tag + s[anchor.start():]


def stamp_all(cov, targets=()):
    pericopes = {rel(d) for d in pages.pericope_dirs()}
    changed = 0
    for p in sorted(glob.glob(os.path.join(pages.ROOT, '**', 'index.html'), recursive=True)):
        if os.sep + '.claude' + os.sep in p:
            continue
        if targets and not any(p.startswith(t + os.sep) for t in targets):
            continue
        with open(p, encoding='utf-8') as f:
            s = f.read()
        new = stamp_footer(s, footer_line(rel(os.path.dirname(p)), cov, pericopes))
        if new != s:
            common.atomic_write_text(p, new)
            changed += 1
    return changed


def regen(d, gen, only_md=False):
    data = pages.load(d)
    data['source_hash'] = pages.source_hash(data)
    md = pages.research_md(d)
    if only_md:
        gen.generate_markdown(data, md)
        return
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8', newline='\n') as tmp:
        json.dump(data, tmp, ensure_ascii=False)
        tmp_name = tmp.name
    try:
        gen.generate_pdf(tmp_name, os.path.splitext(md)[0] + '.pdf')
    finally:
        os.unlink(tmp_name)


def regen_intro(book_dir, gen, index):
    """Recherche globale d'un livre : le .md est la source ; niveau de source posé s'il manque."""
    md = os.path.join(book_dir, '00 - Introduction', 'Recherche.md')
    with open(md, encoding='utf-8') as f:
        data = pages.parse_md(f.read())
    if not data.get('source_level'):
        fr, en, _ = sources.BOOKS[os.path.basename(book_dir)]
        n = sum(1 for e in index if any(r[0] == en for r in e['refs']))
        data['source_level'] = (
            f"Niveau 1, sermons Grace to You sur {data['passage']} ({n} sermons dans l'archive par Écriture, "
            "voir la page de chaque péricope) ; introduction et notes de La Bible d'étude MacArthur." if n and en != 'Psalm'
            else "Niveau 3, introduction et notes de La Bible d'étude MacArthur.")
    data['source_hash'] = pages.source_hash(data)
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8', newline='\n') as tmp:
        json.dump(data, tmp, ensure_ascii=False)
        tmp_name = tmp.name
    try:
        gen.generate_pdf(tmp_name, os.path.splitext(md)[0] + '.pdf')
    finally:
        os.unlink(tmp_name)


def _build_parser():
    p = argparse.ArgumentParser(description='Régénère les dérivés .md et .pdf de CoramDeo.')
    p.add_argument('--only-md', action='store_true', help='Régénère uniquement les fichiers .md.')
    p.add_argument('--footers', action='store_true', help='Met à jour la ligne IA dans les 924 pieds de page.')
    p.add_argument('--intros', action='store_true', help='Régénère les 30 Recherche.pdf depuis Recherche.md.')
    p.add_argument('targets', nargs='*', help='Dossiers ciblés (défaut : tout le corpus).')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    targets = [os.path.abspath(a) for a in args.targets]

    if args.footers:
        print(f'{stamp_all(couverture(), targets)} pages : ligne de déclaration posée ou mise à jour')
        return 0
    if args.intros:
        books = sorted(d for d in glob.glob(os.path.join(pages.CORPUS, '[0-9][0-9] - *'))
                       if os.path.isfile(os.path.join(d, '00 - Introduction', 'Recherche.md'))
                       and (not targets or d in targets))
        gen, index = generator(), sources.load_index()
        for d in books:
            regen_intro(d, gen, index)
        print(f'{len(books)} recherches globales régénérées')
        return 0
    dirs = [d for d in pages.pericope_dirs() if not targets or any(
        d == t or d.startswith(t + os.sep) for t in targets)]
    if not dirs:
        print('aucun dossier de péricope ne correspond', file=sys.stderr)
        return 1
    gen = generator()
    failures = []
    for i, d in enumerate(dirs, 1):
        try:
            regen(d, gen, args.only_md)
        except Exception as e:
            failures.append((rel(d), repr(e)))
        if i % 50 == 0:
            print(f'{i}/{len(dirs)}', flush=True)
    print(f'{len(dirs) - len(failures)}/{len(dirs)} péricopes régénérées' + (' (.md seulement)' if args.only_md else ''))
    for f in failures:
        print('ÉCHEC', *f)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
