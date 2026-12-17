# -*- coding: utf-8 -*-
"""Contrôle complet de CoramDeo (liens, casse, ancres, DOM, images, PDF, empreintes, séries).

    python tools/check.py            erreurs -> code de retour 1
    python tools/check.py --strict   les avertissements comptent aussi comme erreurs
    python tools/check.py --fix      corrige les ligatures (seule règle corrigible sans jugement)

Chaque règle rapporte un compte et quelques exemples. Les règles de EN_COURS sont des
avertissements tant que le lot qui les satisfait n'est pas terminé.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys
import urllib.parse

from PIL import Image
import pymupdf

if __package__:
    from . import common, pages
else:
    import common
    import pages

ROOT = pages.ROOT
EN_COURS = set()
SECTIONS_MD = ['Contexte du passage', 'Arrière-plan historique et culturel', 'Étude des mots-clés',
               'Apports des commentateurs', 'Renvois et passages parallèles', 'Thèmes théologiques',
               'Pistes de réflexion']
IDS = ['contexte', 'arriere-plan', 'mots-cles', 'commentateurs', 'renvois', 'themes', 'reflexion']
# Liste fermée : « coexister », « goel », « Zoé », « coercition » et ancres « #mise-en-oeuvre » exclus.
LIGATURES = re.compile(r'(?<![#-])\b(?:contre|ran|é)?coeurs?\b|(?<![#-])\bchoeurs?\b|'
                       r'(?<![#-])\b(?:dés)?oeuvr\w*|(?<![#-])\bmanoeuvr\w*|'
                       r'(?<![#-])\boeil\b|(?<![#-])\bvoeux?\b|(?<![#-])\bsoeurs?\b|'
                       r'(?<![#-])\bboeufs?\b|(?<![#-])\bnoeuds?\b|(?<![#-])\bmoeurs\b|'
                       r'(?<![#-])\boecum\w*',
                       re.I)
SERIE_INTERDITS = ['Propositions de titre', 'Arc narratif', 'Recommandation pour le lancement']
GTY = re.compile(r'https?://(?:www\.)?gty\.org/(?:[^\s"\')<>]*/)?sermons(?:-library)?/([A-Za-z]*\d[\w-]*)')
NOQA_RE = re.compile(r'#\s*' + 'noqa' + r'\b', re.I)
PURITAINS_HTML = os.path.join(ROOT, '3 - Pérégrination', '00 - Avant-propos', 'Puritains', 'Puritains.html')


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, '/')


def index_pages():
    """Les 924 pages index.html publiées (hors gabarits .claude/)."""
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)
                  if os.sep + '.claude' + os.sep not in p)


def html_pages():
    """Toutes les pages HTML publiées de CoramDeo/ (924 index.html + Puritains.html)."""
    items = index_pages()
    if os.path.isfile(PURITAINS_HTML):
        items.append(PURITAINS_HTML)
    return sorted(set(items))


def _exists_case_sensitive(path, dir_cache):
    """Vérifie l'existence d'un chemin de manière sensible à la casse (y compris sous Windows)."""
    norm = os.path.normpath(os.path.abspath(path))
    if not os.path.exists(norm):
        return False
    parts = []
    cur = norm
    while True:
        parent, name = os.path.split(cur)
        if not name or parent == cur:
            break
        parts.append((parent, name))
        cur = parent
    for parent, name in reversed(parts):
        entries = dir_cache.get(parent)
        if entries is None:
            try:
                entries = set(os.listdir(parent))
            except OSError:
                entries = set()
            dir_cache[parent] = entries
        if name not in entries:
            return False
    return True


def _collect_ids(doc):
    ids = set()
    for node in doc.iter_elements():
        val = node.attrs.get('id', '').strip()
        if val:
            ids.add(val)
    return ids


class _CheckContext:
    """Cache partagé des DOM parsés, ensembles d'ids, répertoires et tailles d'images."""

    def __init__(self):
        self.html_text = {}
        self.dom_cache = {}
        self.id_cache = {}
        self.dir_cache = {}
        self.img_size_cache = {}
        self.pdf_ok_cache = {}

    def text(self, path):
        norm = os.path.normpath(os.path.abspath(path))
        if norm not in self.html_text:
            self.html_text[norm] = read(norm)
        return self.html_text[norm]

    def dom(self, path):
        norm = os.path.normpath(os.path.abspath(path))
        if norm not in self.dom_cache:
            self.dom_cache[norm] = pages.parse_html(self.text(norm))
        return self.dom_cache[norm]

    def ids(self, path):
        norm = os.path.normpath(os.path.abspath(path))
        if norm not in self.id_cache:
            self.id_cache[norm] = _collect_ids(self.dom(norm))
        return self.id_cache[norm]

    def exists_cs(self, path):
        return _exists_case_sensitive(path, self.dir_cache)

    def image_size(self, path):
        norm = os.path.normpath(os.path.abspath(path))
        if norm not in self.img_size_cache:
            with Image.open(norm) as img:
                self.img_size_cache[norm] = img.size
        return self.img_size_cache[norm]

    def validate_pdf(self, pdf_path, expected_hash=None):
        """Valide la structure binaire PDF (%PDF-, %%EOF, PyMuPDF) et l'empreinte /Keywords."""
        norm = os.path.normpath(os.path.abspath(pdf_path))
        if not self.exists_cs(norm):
            return 'absent'
        if norm not in self.pdf_ok_cache:
            try:
                with open(norm, 'rb') as f:
                    raw = f.read()
                if not raw.startswith(b'%PDF-') or b'%%EOF' not in raw[-1024:]:
                    self.pdf_ok_cache[norm] = ('structure', None, raw)
                else:
                    with pymupdf.open(norm) as doc:
                        if len(doc) < 1:
                            self.pdf_ok_cache[norm] = ('vide', None, raw)
                        else:
                            kw = (doc.metadata or {}).get('keywords', '') or ''
                            self.pdf_ok_cache[norm] = ('ok', kw, raw)
            except Exception as exc:
                self.pdf_ok_cache[norm] = (f'invalide ({exc})', None, b'')
        status, kw, raw = self.pdf_ok_cache[norm]
        if status != 'ok':
            return status
        if expected_hash is not None:
            if kw != expected_hash or f'/Keywords ({expected_hash})'.encode('utf-8') not in raw:
                return 'perime'
        return 'ok'


def _is_external_ref(ref):
    return bool(re.match(r'^[a-z][a-z0-9+.-]*:', ref, re.I)) or ref.startswith('//')


def check_links(add, ctx):
    # 1. Liens, ressources et ancres #fragment sur toutes les pages HTML (dont Puritains.html)
    for p in html_pages():
        doc = ctx.dom(p)
        base = os.path.dirname(p)
        for node in doc.iter_elements():
            if node.tag in ('a', 'link', 'area'):
                attr = 'href'
            elif node.tag in ('img', 'script', 'source', 'iframe'):
                attr = 'src'
            else:
                continue
            raw = node.attrs.get(attr, '').strip()
            if not raw or _is_external_ref(raw):
                continue
            target_part, has_hash, frag = raw.partition('#')
            target_file = target_part.split('?', 1)[0]
            if target_file:
                resolved = os.path.normpath(os.path.join(base, urllib.parse.unquote(target_file)))
                if not ctx.exists_cs(resolved):
                    add('liens', f'{rel(p)} -> {raw}')
                    continue
                frag_target = resolved
            else:
                frag_target = p
            if has_hash and frag and node.tag == 'a' and frag_target.lower().endswith(('.html', '.htm')):
                wanted_id = urllib.parse.unquote(frag)
                if wanted_id not in ctx.ids(frag_target):
                    add('ancres', f'{rel(p)} -> {raw}')

    # 2. Liens relatifs dans CoramDeo/README.md
    readme_p = os.path.join(ROOT, 'README.md')
    if os.path.isfile(readme_p):
        s = read(readme_p)
        base = os.path.dirname(readme_p)
        for m in re.finditer(r'\]\(<([^>]+)>\)|\]\(([^)<\s]+)\)', s):
            raw = m.group(1) or m.group(2)
            if not raw or _is_external_ref(raw):
                continue
            target_part, has_hash, frag = raw.partition('#')
            target_file = target_part.split('?', 1)[0]
            if not target_file:
                continue
            resolved = os.path.normpath(os.path.join(base, urllib.parse.unquote(target_file)))
            if not ctx.exists_cs(resolved):
                add('liens', f'{rel(readme_p)} -> {raw}')
            elif has_hash and frag and resolved.lower().endswith(('.html', '.htm')):
                if urllib.parse.unquote(frag) not in ctx.ids(resolved):
                    add('ancres', f'{rel(readme_p)} -> {raw}')


def _has_print_css(page_path, doc, page_html, css_cache, ctx):
    if '@media print' in page_html:
        return True
    base = os.path.dirname(page_path)
    for link in doc.iter_elements(tag='link'):
        rels = set(link.attrs.get('rel', '').lower().split())
        if 'stylesheet' not in rels:
            continue
        href = link.attrs.get('href', '').split('#', 1)[0].split('?', 1)[0]
        if not href or _is_external_ref(href):
            continue
        css_path = os.path.normpath(os.path.join(base, urllib.parse.unquote(href)))
        if css_path not in css_cache:
            css_cache[css_path] = ctx.exists_cs(css_path) and os.path.isfile(css_path) and ('@media print' in read(css_path))
        if css_cache[css_path]:
            return True
    return False


def _accessible_link_name(a_node, doc_by_id):
    if a_node.text():
        return True
    aria_label = a_node.attrs.get('aria-label', '').strip()
    if aria_label:
        return True
    labelledby = a_node.attrs.get('aria-labelledby', '').strip()
    if labelledby:
        for ref_id in labelledby.split():
            target = doc_by_id.get(ref_id)
            if target is not None and target.text():
                return True
    for img in a_node.iter_elements(tag='img'):
        if img.attrs.get('alt', '').strip():
            return True
    return False


def check_pages(add, ctx):
    css_print_cache = {}
    for p in html_pages():
        s = ctx.text(p)
        doc = ctx.dom(p)
        by_id = {n.attrs['id']: n for n in doc.iter_elements() if n.attrs.get('id')}

        # FN1 : parsing HTML réel, rejette aria-label="" ou lien sans nom accessible
        for a in doc.iter_elements(tag='a'):
            if not _accessible_link_name(a, by_id):
                add('liens-sans-nom', rel(p))

        # FN8 : <main> strictement nu (0 attribut) sur toutes les pages
        mains = list(doc.iter_elements(tag='main'))
        if len(mains) != 1 or mains[0].attrs:
            add('main-attributs', rel(p))

        # Hiérarchie des titres h1..h6 sans saut dans <main>
        if mains:
            prev_lv = 0
            for node in mains[0].iter_elements():
                if node.tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
                    lv = int(node.tag[1])
                    if prev_lv and lv > prev_lv + 1:
                        add('hierarchie-titres', f'{rel(p)} : h{prev_lv}->h{lv}')
                    prev_lv = lv

        # Dimensions width/height exactes des <img> locales via Pillow
        base = os.path.dirname(p)
        for img in doc.iter_elements(tag='img'):
            src = img.attrs.get('src', '').split('#', 1)[0].split('?', 1)[0]
            if not src or _is_external_ref(src):
                continue
            img_path = os.path.normpath(os.path.join(base, urllib.parse.unquote(src)))
            if not ctx.exists_cs(img_path) or not os.path.isfile(img_path):
                continue
            rw, rh = ctx.image_size(img_path)
            w_attr = img.attrs.get('width', '').strip()
            h_attr = img.attrs.get('height', '').strip()
            if not (w_attr.isdigit() and h_attr.isdigit() and int(w_attr) == rw and int(h_attr) == rh):
                add('images-dimensions', f'{rel(p)} -> {src} ({w_attr}x{h_attr} != {rw}x{rh})')

        if 'class="footer__line footer__ia"' not in s:
            add('declaration-ia', rel(p))
        if not _has_print_css(p, doc, s, css_print_cache, ctx):
            add('impression', rel(p))

        # Ligatures et tirets cadratins sur toutes les pages publiées (hors liens GTY)
        no_code = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', '', s, flags=re.S | re.I)
        for m in LIGATURES.finditer(no_code):
            add('ligatures', f'{rel(p)} : {m.group(0)}')
        no_gty = re.sub(r'<a\b[^>]*href="https://www\.gty\.org[^>]*>.*?</a>', '', no_code, flags=re.S | re.I)
        if '\u2014' in no_gty:
            add('tiret-cadratin', rel(p))


def check_pericopes(add, ctx):
    index = set()
    idx_path = os.path.join(ROOT, 'tools', 'gty-index.json')
    if os.path.exists(idx_path):
        index = {e['code'] for e in json.loads(read(idx_path))}
    else:
        add('index-sermons', 'tools/gty-index.json absent')
    couverture = json.loads(read(os.path.join(ROOT, 'tools', 'couverture.json')))
    for d in pages.pericope_dirs():
        r = rel(d)
        html_p = os.path.join(d, 'index.html')
        s = ctx.text(html_p)
        ids = re.findall(r'<article class="section[^"]*" id="([^"]+)"', s)
        if ids != IDS:
            add('sections-html', f'{r} : {ids}')
        try:
            md_path = pages.research_md(d)
        except ValueError as e:
            add('sections-md', str(e))
            continue
        md = read(md_path)
        heads = re.findall(r'^## (.+)$', md, re.M)
        if heads != SECTIONS_MD:
            add('sections-md', f'{r} : {heads}')
        if '\u2014' in re.sub(r'\[[^\]]*\]\(https://www\.gty\.org[^)]*\)', '', md):
            add('tiret-cadratin', rel(md_path))
        for m in LIGATURES.finditer(md):
            add('ligatures', f'{rel(md_path)} : {m.group(0)}')
        try:
            h = pages.source_hash(pages.extract(s))
        except ValueError as e:
            add('extraction', f'{r} : {e}')
            continue
        if f'<!-- source_hash: {h} -->' not in md:
            add('md-perime', r)
        pdf = os.path.splitext(md_path)[0] + '.pdf'
        pdf_st = ctx.validate_pdf(pdf, expected_hash=h)
        if pdf_st == 'perime':
            add('pdf-perime', r)
        elif pdf_st != 'ok':
            add('pdf-invalide', f'{rel(pdf)} : {pdf_st}')
        if 'Niveau de source :</b>' not in s:
            add('niveau-source', r)
        for code in GTY.findall(s):
            if index and code not in index:
                add('code-hors-index', f'{r} : {code}')
        if r not in couverture:
            add('attribution-verifiee', r)


def check_series(add, ctx):
    for p in sorted(glob.glob(os.path.join(ROOT, '3 - Pérégrination', '*', '00 - Introduction', 'Serie.md'))):
        book_dir = os.path.dirname(os.path.dirname(p))
        s = read(p)
        for t in SERIE_INTERDITS:
            if t in s:
                add('serie-sections-interdites', f'{rel(p)} : {t}')
        for m in LIGATURES.finditer(s):
            add('ligatures', f'{rel(p)} : {m.group(0)}')
        if '\u2014' in s:
            add('tiret-cadratin', rel(p))
        src = os.path.join(os.path.dirname(p), 'Serie.json')
        if not os.path.exists(src):
            add('serie-source', f'{rel(p)} : Serie.json absent')
            continue
        data = json.loads(read(src))
        h = pages.source_hash(data)
        if f'<!-- source_hash: {h} -->' not in s:
            add('serie-md-perime', rel(p))
        pdf_p = os.path.splitext(p)[0] + '.pdf'
        pdf_st = ctx.validate_pdf(pdf_p, expected_hash=h)
        if pdf_st == 'perime':
            add('serie-pdf-perime', rel(p))
        elif pdf_st != 'ok':
            add('pdf-invalide', f'{rel(pdf_p)} : {pdf_st}')
        units = data.get('pericope_division', [])
        if not units or any(not u.get('unit_basis') for u in units):
            add('serie-base-decoupage', rel(p))
        if not data.get('argument_structure'):
            add('serie-structure-argument', rel(p))
        texts = data.get('difficult_texts', [])
        if len(texts) < 3 or any(not all(t.get(k) for k in ('passage', 'issue', 'macarthur_reading', 'source_level'))
                                 for t in texts):
            add('serie-textes-exigeants', rel(p))

        # Concordance Serie.json <-> dossiers de péricopes sur disque
        disk_dirs = sorted(
            d for d in glob.glob(os.path.join(book_dir, '[0-9]*'))
            if os.path.isdir(d) and not os.path.basename(d).startswith('00 - ')
        )
        if len(units) != len(disk_dirs):
            add('serie-concordance', f'{rel(src)} : {len(units)} unités != {len(disk_dirs)} péricopes')
        else:
            for u, d in zip(units, disk_dirs):
                try:
                    p_html = pages.extract(ctx.text(os.path.join(d, 'index.html')))['passage']
                except ValueError:
                    continue
                if u.get('passage', '').strip() != p_html.strip():
                    add('serie-concordance', f'{rel(src)} u.{u.get("unit")}: {u.get("passage")!r} != {p_html!r}')


def check_intros_and_avant_propos(add, ctx):
    # FN5 (1) : 30 recherches globales 00 - Introduction/Recherche.md -> Recherche.pdf
    for md_path in sorted(glob.glob(os.path.join(ROOT, '3 - Pérégrination', '*', '00 - Introduction', 'Recherche.md'))):
        md = read(md_path)
        for m in LIGATURES.finditer(md):
            add('ligatures', f'{rel(md_path)} : {m.group(0)}')
        if '\u2014' in re.sub(r'\[[^\]]*\]\(https://www\.gty\.org[^)]*\)', '', md):
            add('tiret-cadratin', rel(md_path))
        try:
            h = pages.source_hash(pages.parse_md(md))
        except ValueError as e:
            add('intro-md-invalide', f'{rel(md_path)} : {e}')
            continue
        pdf_path = os.path.splitext(md_path)[0] + '.pdf'
        st = ctx.validate_pdf(pdf_path, expected_hash=h)
        if st == 'perime':
            add('intro-pdf-perime', rel(pdf_path))
        elif st != 'ok':
            add('pdf-invalide', f'{rel(pdf_path)} : {st}')

    # FN5 (2) : PDF 00 - Avant-propos/ générés par md-to-pdf.py (hash du .md dans /Keywords)
    ap_dir = os.path.join(ROOT, '3 - Pérégrination', '00 - Avant-propos')
    if os.path.isdir(ap_dir):
        for md_path in sorted(glob.glob(os.path.join(ap_dir, '**', '*.md'), recursive=True)):
            md = read(md_path)
            for m in LIGATURES.finditer(md):
                add('ligatures', f'{rel(md_path)} : {m.group(0)}')
            if '\u2014' in md:
                add('tiret-cadratin', rel(md_path))
            pdf_path = os.path.splitext(md_path)[0] + '.pdf'
            if os.path.exists(pdf_path):
                norm_md = md.replace('\r\n', '\n').replace('\r', '\n')
                expected = hashlib.sha1(norm_md.encode('utf-8')).hexdigest()[:16]
                st = ctx.validate_pdf(pdf_path, expected_hash=expected)
                if st == 'perime':
                    add('avant-propos-pdf-perime', rel(pdf_path))
                elif st != 'ok':
                    add('pdf-invalide', f'{rel(pdf_path)} : {st}')

        # Valider structurellement tous les autres PDF (Confession de foi, Coram Deo.pdf)
        for extra_pdf in sorted(glob.glob(os.path.join(ap_dir, '**', '*.pdf'), recursive=True)):
            st = ctx.validate_pdf(extra_pdf)
            if st != 'ok':
                add('pdf-invalide', f'{rel(extra_pdf)} : {st}')
    affiche = os.path.join(ROOT, 'Coram Deo.pdf')
    if os.path.exists(affiche):
        st = ctx.validate_pdf(affiche)
        if st != 'ok':
            add('pdf-invalide', f'{rel(affiche)} : {st}')


def check_skills_and_tools(add, ctx):
    # Contrôle SKILL.md et references .claude/ (zéro cadratin, zéro ligature manquante)
    skills_root = os.path.join(ROOT, '.claude', 'skills')
    if os.path.isdir(skills_root):
        for md_path in sorted(glob.glob(os.path.join(skills_root, '**', '*.md'), recursive=True)):
            s = read(md_path)
            if '\u2014' in s:
                add('tiret-cadratin', rel(md_path))
            for m in LIGATURES.finditer(s):
                add('ligatures', f'{rel(md_path)} : {m.group(0)}')

    # Zéro directive de suppression lint dans CoramDeo/tools/*.py
    tools_dir = os.path.join(ROOT, 'tools')
    if os.path.isdir(tools_dir):
        for py_path in sorted(glob.glob(os.path.join(tools_dir, '*.py'))):
            s = read(py_path)
            if NOQA_RE.search(s):
                add('lint-noqa', rel(py_path))


def check_readme(add, ctx):
    readme_p = os.path.join(ROOT, 'README.md')
    if not os.path.isfile(readme_p):
        return
    s = read(readme_p)
    n_pages = len(index_pages())
    n_peri = len(pages.pericope_dirs())
    for needle in (f'{n_pages} pages `index.html`', f'{n_peri} péricopes'):
        if needle not in s:
            add('readme-comptes', f'README ne contient pas « {needle} »')
    dirs = glob.glob(os.path.join(ROOT, '[1-4] - *' + os.sep)) + \
        glob.glob(os.path.join(ROOT, '[12] - *', '*' + os.sep)) + \
        glob.glob(os.path.join(ROOT, '3 - *', '00 - *' + os.sep))
    for d in sorted(dirs):
        if os.path.basename(os.path.dirname(d)) not in s:
            add('readme-dossiers', f'dossier non documenté : {rel(d)}')


def ligature(m):
    w = m.group(0)
    i = w.lower().index('oe')
    return w[:i] + ('Œ' if w[i] == 'O' else 'œ') + w[i + 2:]


def fix_ligatures():
    files = (
        html_pages()
        + glob.glob(os.path.join(ROOT, '[1-4] - *', '**', '*.md'), recursive=True)
        + glob.glob(os.path.join(ROOT, '3 - *', '*', '00 - Introduction', 'Serie.json'))
        + glob.glob(os.path.join(ROOT, '.claude', 'skills', '**', '*.md'), recursive=True)
    )
    changed = 0
    for p in sorted(set(files)):
        s = read(p)
        new = LIGATURES.sub(ligature, s)
        if new != s:
            common.atomic_write_text(p, new)
            changed += 1
    print(f'ligatures corrigées dans {changed} fichiers')


def _build_parser():
    p = argparse.ArgumentParser(description='Contrôle intégral du corpus CoramDeo.')
    p.add_argument('--strict', action='store_true', help='Traite aussi les avertissements comme erreurs.')
    p.add_argument('--fix', action='store_true', help='Corrige automatiquement les ligatures manquantes.')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    if args.fix:
        fix_ligatures()
        return 0
    found = {}

    def add(rule, detail):
        found.setdefault(rule, []).append(detail)

    ctx = _CheckContext()
    for check in (
        check_links,
        check_pages,
        check_pericopes,
        check_series,
        check_intros_and_avant_propos,
        check_skills_and_tools,
        check_readme,
    ):
        check(add, ctx)
    errors = 0
    for rule, details in sorted(found.items()):
        level = 'AVERT' if rule in EN_COURS and not args.strict else 'ERREUR'
        errors += level == 'ERREUR'
        print(f'{level:6} {rule:28} {len(details):5}   ex. {details[0]}')
    print('OK' if not errors else f'{errors} règle(s) en erreur')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
