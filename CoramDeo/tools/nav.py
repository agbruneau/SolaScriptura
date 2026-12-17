# -*- coding: utf-8 -*-
"""Déploiement idempotent de la navigation et coquille MWG Sola Scriptura dans CoramDeo/.

    python tools/nav.py              applique aux 924 pages + Puritains.html + 2 gabarits .claude/
    python tools/nav.py --check      vérifie sans modifier (retourne 1 si des pages diffèrent)

Injecte, entre marqueurs idempotents (SS:HEAD, SS:BAR, SS:SUBBAR, SS:CRUMB, SS:LAYOUT_START,
SS:LAYOUT_END, SS:PAGER, SS:LICENSE, SS:DIALOGS, SS:SCRIPT) :
- data-ss-root sur <html>
- <link rel="stylesheet"> : assets/nav.css -> Evangile/assets/evangile.css -> CoramDeo/assets/coramdeo.css (+ locaux)
- lien d'évitement + barre de progression .ev-progress + barre globale .ss-bar en début de <body>
- barre locale .ev-subbar (marque, bouton Plan, bouton Péricopes, accès rapide PDF)
- fil d'Ariane .ss-crumb (+ lien croisé NT vers Evangile/)
- coquille 2 colonnes <div class="ev-layout"><aside class="ev-toc">...</aside><main>...</main></div>
  (en préservant strictement <main> nu sans aucun attribut pour tools/pages.py et tools/check.py)
- navigation contextuelle .ss-pager (Précédent / Sommaire / Suivant) entre </div> et <footer>
- mention de licence CC BY-NC-ND 4.0 / MIT (lien vers LICENSE) dans le <footer>
- dialogues natifs #ev-toc-dialog et #cd-pericopes-dialog hors <main>
- <script defer> : assets/nav.js -> Evangile/assets/evangile.js -> CoramDeo/assets/coramdeo.js (+ locaux)

Harmonise aussi les ancres et libellés de .footer__retour sans modifier <main> ni les champs
extraits par tools/pages.py (source_hash inchangé sur les 886 péricopes).
"""
import argparse
import html as html_lib
import os
import re
import sys
import urllib.parse

if __package__:
    from . import common, pages
else:
    import common
    import pages

CORAM_ROOT = pages.ROOT
REPO_ROOT = common.REPO_ROOT
PEREG_ROOT = pages.CORPUS
AT_LABELS = common.AT_LABELS
PURITAINS_HTML = os.path.join(PEREG_ROOT, '00 - Avant-propos', 'Puritains', 'Puritains.html')

TEMPLATES = [
    os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-research', 'assets', 'template-presentation.html'),
    os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-series', 'assets', 'template-presentation.html'),
]

PERICOPE_TOC_LABELS = {
    'contexte': 'Contexte',
    'arriere-plan': 'Arrière-plan',
    'mots-cles': 'Mots-clés',
    'commentateurs': 'Commentateurs',
    'renvois': 'Renvois',
    'themes': 'Thèmes',
    'reflexion': 'Réflexion',
}

SERIES_TOC_LABELS = {
    'introduction': 'Introduction',
    'argument': 'Structure',
    'unites': 'Unités',
    'doctrine': 'Carte doctrinale',
    'textes-exigeants': 'Textes exigeants',
    'mise-en-oeuvre': 'Mise en œuvre',
}

PURITAINS_TOC_LABELS = {
    'vocation': 'Calibrage académique & objet',
    'architecture': 'Architecture & garde-fous',
    'corpus': 'Les huit puritains',
    'cadence': 'Charge & simulateur',
    'parcours': 'Syllabus triennal (18 mod.)',
    'livrables': 'Jalons & variantes',
}


def quote_path(*segments):
    """Encode chaque segment d'un chemin relatif (espaces, accents, apostrophes, parenthèses)."""
    out = []
    for seg in segments:
        if seg in ('.', '..'):
            out.append(seg)
        else:
            out.append(urllib.parse.quote(seg, safe=''))
    return '/'.join(out)


def natural_key(name):
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r'(\d+)', name)]


def esc(text):
    return html_lib.escape(str(text), quote=True)


def clean_text(fragment):
    t = re.sub(r'<[^>]+>', '', fragment)
    t = re.sub(r'\s+', ' ', html_lib.unescape(t)).strip()
    return t.replace('\u2014', ' : ')


def extract_h1(page_html, fallback):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', page_html, re.S)
    if not m:
        return fallback
    return clean_text(m.group(1)) or fallback


def extract_passage(page_html, fallback=''):
    m = re.search(r'<p class="hero__kicker">Recherche · (.*?)</p>', page_html, re.S)
    return clean_text(m.group(1)) if m else fallback


def extract_toc_items(page_html, kind):
    """Extrait la liste (id, libellé) des <article class="section..." id="..."> dans <main>."""
    items = []
    main_m = re.search(r'<main>(.*?)</main>', page_html, re.S)
    body = main_m.group(1) if main_m else page_html
    for m in re.finditer(r'<article\b([^>]*)>(.*?)</article>', body, re.S):
        idm = re.search(r'\bid="([^"]+)"', m.group(1))
        if not idm:
            continue
        sid = idm.group(1)
        if kind in ('pericope', 'template_research') and sid in PERICOPE_TOC_LABELS:
            label = PERICOPE_TOC_LABELS[sid]
        elif kind == 'template_series' and sid in SERIES_TOC_LABELS:
            label = SERIES_TOC_LABELS[sid]
        elif kind == 'puritains' and sid in PURITAINS_TOC_LABELS:
            label = PURITAINS_TOC_LABELS[sid]
        else:
            h2 = re.search(r'<h2[^>]*>(.*?)</h2>', m.group(2), re.S)
            if h2:
                label = clean_text(h2.group(1))
            elif sid == 'introduction':
                label = 'Introduction'
            else:
                label = sid.replace('-', ' ').capitalize()
        items.append((sid, label))
    return items


def book_label(folder):
    if folder in AT_LABELS:
        return AT_LABELS[folder]
    return folder.split(' - ', 1)[1] if ' - ' in folder else folder


def book_num(folder):
    return int(folder.split(' - ', 1)[0])


def evangile_folder_for_nt(cd_folder):
    """40 - Matthieu -> 01 - Matthieu, ..., 66 - Apocalypse -> 27 - Apocalypse."""
    num = book_num(cd_folder)
    if num < 40:
        return None
    name = cd_folder.split(' - ', 1)[1]
    return f'{num - 39:02d} - {name}'


def render_head(root_prefix, extra_css=()):
    lines = [
        '<!-- SS:HEAD:START -->',
        f'<link rel="stylesheet" href="{esc(root_prefix)}assets/nav.css">',
        f'<link rel="stylesheet" href="{esc(root_prefix)}Evangile/assets/evangile.css">',
        f'<link rel="stylesheet" href="{esc(root_prefix)}CoramDeo/assets/coramdeo.css">',
    ]
    for href in extra_css:
        lines.append(f'<link rel="stylesheet" href="{esc(href)}">')
    lines.append('<!-- SS:HEAD:END -->')
    return '\n'.join(lines)


def render_bar(root_prefix, active_anchor):
    def cur(anchor):
        return ' aria-current="page"' if anchor == active_anchor else ''

    rp = esc(root_prefix)
    return (
        '<!-- SS:BAR:START -->\n'
        '<a class="ss-skip" href="#hero">Aller au contenu</a>\n'
        '<div class="ev-progress" aria-hidden="true"></div>\n'
        '<nav class="ss-bar" aria-label="Navigation du site">\n'
        '  <div class="ss-bar__in">\n'
        f'    <a class="ss-bar__brand" href="{rp}index.html" aria-label="Sola Scriptura : accueil du site">\n'
        f'      <img src="{rp}CoramDeo/LogoEBC.avif" width="336" height="506" alt="" decoding="async">\n'
        '      <span>Sola Scriptura</span>\n'
        '    </a>\n'
        '    <ul class="ss-bar__links" id="ss-nav-menu" role="list">\n'
        f'      <li><a href="{rp}index.html">Accueil</a></li>\n'
        f'      <li><a href="{rp}index.html#vision"{cur("#vision")}>Vision</a></li>\n'
        f'      <li><a href="{rp}index.html#mission"{cur("#mission")}>Mission</a></li>\n'
        f'      <li><a href="{rp}index.html#peregrination"{cur("#peregrination")}>Pérégrination</a></li>\n'
        f'      <li><a href="{rp}index.html#coramdeo-nt"{cur("#coramdeo-nt")}>NT · Péricopes</a></li>\n'
        f'      <li><a href="{rp}index.html#evangile"{cur("#evangile")}>NT · Chapitres</a></li>\n'
        '    </ul>\n'
        '    <div class="ss-bar__actions">\n'
        f'      <a class="ss-bar__jump" href="{rp}index.html#recherche" data-ss-jump aria-label="Accès rapide aux livres et traités">\n'
        '        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>\n'
        '        <span class="ss-bar__jump-txt">Explorer</span>\n'
        '        <kbd class="ss-bar__kbd" aria-hidden="true">Ctrl+K</kbd>\n'
        '      </a>\n'
        '      <button class="ss-bar__toggle" type="button" aria-expanded="false" aria-controls="ss-nav-menu" aria-label="Ouvrir le menu">\n'
        '        <svg viewBox="0 0 24 24" aria-hidden="true"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>\n'
        '      </button>\n'
        '    </div>\n'
        '  </div>\n'
        '</nav>\n'
        '<!-- SS:BAR:END -->'
    )


def render_subbar(brand_label, toc_count, pericope_count, format_links,
                  prefix_html='', suffix_html='', aria_label="Navigation de l'étude"):
    lines = [
        '<!-- SS:SUBBAR:START -->',
        f'<div class="ev-subbar" role="region" aria-label="{esc(aria_label)}">',
        '  <div class="ev-subbar__in">',
        f'    <a class="ev-subbar__brand" href="#hero">{esc(brand_label)}</a>',
        '    <div class="ev-subbar__group">',
    ]
    if prefix_html:
        lines.append(f'      {prefix_html}')
    lines.append(
        f'      <button class="ev-btn ev-btn--compact ev-subbar__toc-btn" type="button" data-ev-open-dialog="ev-toc-dialog">Plan ({toc_count})</button>'
    )
    if pericope_count:
        lines.append(
            f'      <button class="ev-btn ev-btn--compact ev-subbar__chapters-btn" type="button" data-ev-open-dialog="cd-pericopes-dialog">Péricopes ({pericope_count})</button>'
        )
    for href, label, is_external in format_links:
        extra = ' target="_blank" rel="noopener"' if is_external else ''
        lines.append(f'      <a class="ev-btn ev-btn--compact" href="{esc(href)}"{extra}>{esc(label)}</a>')
    if suffix_html:
        lines.append(f'      {suffix_html}')
    lines += [
        '    </div>',
        '  </div>',
        '</div>',
        '<!-- SS:SUBBAR:END -->',
    ]
    return '\n'.join(lines)


def render_crumb(items, cross=None):
    lines = [
        '<!-- SS:CRUMB:START -->',
        '<nav class="ss-crumb" aria-label="Fil d\'Ariane">',
        '  <div class="ss-crumb__in">',
        '    <ol class="ss-crumb__list">',
    ]
    for label, href in items:
        if href is None:
            lines.append(f'      <li><span aria-current="page">{esc(label)}</span></li>')
        else:
            lines.append(f'      <li><a href="{esc(href)}">{esc(label)}</a></li>')
    lines.append('    </ol>')
    if cross:
        cross_href, cross_label = cross
        lines.append(
            f'    <a class="ss-crumb__cross" href="{esc(cross_href)}">'
            f'<span aria-hidden="true">&#8644;</span> <span>{esc(cross_label)}</span></a>'
        )
    lines += [
        '  </div>',
        '</nav>',
        '<!-- SS:CRUMB:END -->',
    ]
    return '\n'.join(lines)


def _render_toc_list_lines(toc_items, indent='      '):
    out = []
    for idx, (sid, label) in enumerate(toc_items, 1):
        out.append(
            f'{indent}<li><a class="ev-toc__link" href="#{esc(sid)}">'
            f'<span class="ev-toc__num">{idx:02d}</span><span>{esc(label)}</span></a></li>'
        )
    return out


def render_layout_start(toc_items, format_links, toc_title='Plan de la page'):
    lines = [
        '<!-- SS:LAYOUT_START:START -->',
        '<div class="ev-layout">',
        '  <aside class="ev-toc" aria-label="Plan de la page">',
        f'    <p class="ev-toc__title">{esc(toc_title)}</p>',
        '    <ul class="ev-toc__list" role="list">',
    ]
    lines += _render_toc_list_lines(toc_items, '      ')
    lines.append('    </ul>')
    if format_links:
        lines.append('    <div class="ev-toc__formats">')
        for href, label, is_external in format_links:
            extra = ' target="_blank" rel="noopener"' if is_external else ''
            lines.append(f'      <a class="ev-btn ev-btn--compact" href="{esc(href)}"{extra}>{esc(label)}</a>')
        lines.append('    </div>')
    lines += [
        '  </aside>',
        '<!-- SS:LAYOUT_START:END -->',
    ]
    return '\n'.join(lines)


def render_layout_end():
    return (
        '<!-- SS:LAYOUT_END:START -->\n'
        '</div>\n'
        '<!-- SS:LAYOUT_END:END -->'
    )


def render_pager(prev_item, up_item, next_item, extra_links=(),
                 prev_label='&#8592; Précédent', up_label='&#8593; Sommaire', next_label='Suivant &#8594;'):
    lines = [
        '<!-- SS:PAGER:START -->',
        '<nav class="ss-pager" aria-label="Navigation entre pages">',
        '  <div class="ss-pager__grid">',
    ]
    if prev_item:
        href, title = prev_item
        lines += [
            f'    <a class="ss-pager__link ss-pager__link--prev" href="{esc(href)}">',
            f'      <span class="ss-pager__label">{prev_label}</span>',
            f'      <span class="ss-pager__title">{esc(title)}</span>',
            '    </a>',
        ]
    up_href, up_title = up_item
    lines += [
        f'    <a class="ss-pager__link ss-pager__link--up" href="{esc(up_href)}">',
        f'      <span class="ss-pager__label">{up_label}</span>',
        f'      <span class="ss-pager__title">{esc(up_title)}</span>',
        '    </a>',
    ]
    if next_item:
        href, title = next_item
        lines += [
            f'    <a class="ss-pager__link ss-pager__link--next" href="{esc(href)}">',
            f'      <span class="ss-pager__label">{next_label}</span>',
            f'      <span class="ss-pager__title">{esc(title)}</span>',
            '    </a>',
        ]
    lines.append('  </div>')
    if extra_links:
        lines.append('  <div class="ss-pager__extra">')
        for href, label in extra_links:
            lines.append(f'    <a href="{esc(href)}">{esc(label)}</a>')
        lines.append('  </div>')
    lines += [
        '</nav>',
        '<!-- SS:PAGER:END -->',
    ]
    return '\n'.join(lines)


def render_license(root_prefix):
    return (
        '<!-- SS:LICENSE:START -->\n'
        '  <p class="footer__line footer__licence">Contenu sous licence '
        '<a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.fr" target="_blank" rel="noopener">CC BY-NC-ND 4.0</a> '
        f'· code sous licence MIT : voir <a href="{esc(root_prefix)}LICENSE">LICENSE</a></p>\n'
        '<!-- SS:LICENSE:END -->'
    )


def render_dialogs(toc_items, format_links, pericopes_dialog=None, toc_title='Plan de la page'):
    lines = [
        '<!-- SS:DIALOGS:START -->',
        '<dialog class="ev-dialog ev-dialog--drawer" id="ev-toc-dialog" closedby="any" aria-labelledby="ev-toc-dialog-title">',
        '  <div class="ev-dialog__head">',
        f'    <h2 class="ev-dialog__title" id="ev-toc-dialog-title">{esc(toc_title)}</h2>',
        '    <button class="ev-dialog__close" type="button" data-ev-close-dialog aria-label="Fermer">&times;</button>',
        '  </div>',
        '  <div class="ev-dialog__body">',
        '    <ul class="ev-toc__list" role="list">',
    ]
    lines += _render_toc_list_lines(toc_items, '      ')
    lines.append('    </ul>')
    if format_links:
        lines.append('    <div class="ev-toc__formats">')
        for href, label, is_external in format_links:
            extra = ' target="_blank" rel="noopener"' if is_external else ''
            lines.append(f'      <a class="ev-btn ev-btn--compact" href="{esc(href)}"{extra}>{esc(label)}</a>')
        lines.append('    </div>')
    lines += [
        '  </div>',
        '</dialog>',
    ]

    if pericopes_dialog:
        b_label, intro_href, intro_is_cur, entries = pericopes_dialog
        lines += [
            '<dialog class="ev-dialog" id="cd-pericopes-dialog" closedby="any" aria-labelledby="cd-pericopes-title">',
            '  <div class="ev-dialog__head">',
            f'    <h2 class="ev-dialog__title" id="cd-pericopes-title">Péricopes · {esc(b_label)} ({len(entries)})</h2>',
            '    <button class="ev-dialog__close" type="button" data-ev-close-dialog aria-label="Fermer">&times;</button>',
            '  </div>',
            '  <div class="ev-dialog__body">',
            '    <div class="ev-dialog__filter">',
            '      <label class="vh" for="cd-pericopes-filter">Filtrer les péricopes</label>',
            '      <input class="ev-dialog__input" id="cd-pericopes-filter" type="search" data-ev-dialog-filter placeholder="Filtrer par numéro, titre ou passage...">',
            '    </div>',
            '    <ul class="ev-chapters" role="list">',
        ]
        cur_attr = ' aria-current="page"' if intro_is_cur else ''
        lines.append(
            f'      <li data-ev-dialog-item><a class="ev-chapters__item" href="{esc(intro_href)}"{cur_attr}>'
            f'<span class="ev-chapters__num" aria-hidden="true">Intro</span>'
            f'<span class="ev-chapters__label">Vue d\'ensemble · {esc(b_label)}</span></a></li>'
        )
        for num_str, title_txt, href, is_cur in entries:
            c_attr = ' aria-current="page"' if is_cur else ''
            lines.append(
                f'      <li data-ev-dialog-item><a class="ev-chapters__item" href="{esc(href)}"{c_attr}>'
                f'<span class="ev-chapters__num" aria-hidden="true">{esc(num_str)}</span>'
                f'<span class="ev-chapters__label">{esc(title_txt)}</span></a></li>'
            )
        lines += [
            '    </ul>',
            '  </div>',
            '</dialog>',
        ]

    lines.append('<!-- SS:DIALOGS:END -->')
    return '\n'.join(lines)


def render_script(root_prefix, extra_js=()):
    rp = esc(root_prefix)
    lines = [
        '<!-- SS:SCRIPT:START -->',
        f'<script src="{rp}assets/nav.js" defer></script>',
        f'<script src="{rp}Evangile/assets/evangile.js" defer></script>',
        f'<script src="{rp}CoramDeo/assets/coramdeo.js" defer></script>',
    ]
    for src in extra_js:
        lines.append(f'<script src="{esc(src)}" defer></script>')
    lines.append('<!-- SS:SCRIPT:END -->')
    return '\n'.join(lines)


def strip_marked(s, name):
    return re.sub(rf'\n?<!-- SS:{name}:START -->.*?<!-- SS:{name}:END -->\n?', '\n', s, flags=re.S)


def _inject_license(s, license_block):
    s = re.sub(r'[ \t]*<p class="footer__line footer__licence">.*?</p>\r?\n?', '', s, flags=re.S)
    anchor = re.search(r'([ \t]*<p class="footer__(?:retour|sdg)")', s)
    if not anchor:
        raise ValueError('pied sans footer__retour ni footer__sdg pour SS:LICENSE')
    return s[:anchor.start()] + license_block + '\n' + s[anchor.start():]


def inject_blocks(s, root_prefix, head_block, bar_block, subbar_block, crumb_block,
                  layout_start_block, layout_end_block, pager_block, license_block,
                  dialogs_block, script_block):
    # 1. Attribut data-ss-root sur <html>
    s, n = re.subn(r'<html\b([^>]*)>', lambda m: _set_html_root(m.group(1), root_prefix), s, count=1)
    if n != 1:
        raise ValueError('balise <html> introuvable')

    # 2. Retirer tous les anciens blocs marqués SS:*
    for name in ('HEAD', 'BAR', 'SUBBAR', 'CRUMB', 'LAYOUT_START', 'LAYOUT_END', 'PAGER', 'LICENSE', 'DIALOGS', 'SCRIPT'):
        s = strip_marked(s, name)

    # 3. <head> : insérer SS:HEAD juste avant </head>
    s, n = re.subn(r'[ \t]*</head>', lambda _: f'{head_block}\n</head>', s, count=1)
    if n != 1:
        raise ValueError('balise </head> introuvable')

    # 4. <body> : insérer SS:BAR + SS:SUBBAR + SS:CRUMB juste après <body...>
    s, n = re.subn(
        r'(<body\b[^>]*>)\s*\n',
        lambda m: f'{m.group(1)}\n{bar_block}\n\n{subbar_block}\n\n{crumb_block}\n',
        s,
        count=1,
    )
    if n != 1:
        raise ValueError('balise <body> introuvable')

    # 5. Coquille 2 colonnes juste avant <main> (strictement nu, tolère indentation horizontale)
    s, n = re.subn(r'\n*[ \t]*<main>', lambda _: f'\n\n{layout_start_block}\n\n<main>', s, count=1)
    if n != 1:
        raise ValueError('balise <main> nue introuvable')

    # 6. Fermeture coquille + Pager entre </main> et <footer class="footer">
    s, n = re.subn(
        r'</main>\s*<footer class="footer">',
        lambda _: f'</main>\n\n{layout_end_block}\n\n{pager_block}\n\n<footer class="footer">',
        s,
        count=1,
    )
    if n != 1:
        raise ValueError('séquence </main> ... <footer class="footer"> introuvable')

    # 7. Mention de licence dans <footer>
    s = _inject_license(s, license_block)

    # 8. Dialogues + Scripts partagés juste avant </body>
    s, n = re.subn(r'[ \t]*</body>', lambda _: f'{dialogs_block}\n\n{script_block}\n</body>', s, count=1)
    if n != 1:
        raise ValueError('balise </body> introuvable')

    s = re.sub(r'\n{3,}', '\n\n', s)
    return s


def _set_html_root(attrs, root_prefix):
    cleaned = re.sub(r'\s+data-ss-root="[^"]*"', '', attrs)
    return f'<html{cleaned} data-ss-root="{esc(root_prefix)}">'


def harmonize_intro_footer(s, is_at):
    anchor = '#at' if is_at else '#coramdeo-nt'
    label = 'Ancien Testament' if is_at else 'Nouveau Testament · Péricopes'

    def _repl(m):
        return re.sub(
            r'<a href="\.\./\.\./\.\./\.\./index\.html#(?:coram-deo|at|coramdeo-nt|peregrination)" class="pill">.*?</a>',
            f'<a href="../../../../index.html{anchor}" class="pill">&#8598;&nbsp;{label}</a>',
            m.group(0),
            count=1,
        )

    return re.sub(r'<p class="footer__retour"[^>]*>.*?</p>', _repl, s, count=1, flags=re.S)


def harmonize_pericope_footer(s, b_label):
    def _repl(m):
        return re.sub(
            r'(<a href="\.\./00%20-%20Introduction/index\.html"[^>]*>).*?(</a>)',
            lambda a: f'{a.group(1)}&#8592;&nbsp;Vue d\'ensemble · {esc(b_label)}{a.group(2)}',
            m.group(0),
            count=1,
            flags=re.S,
        )

    return re.sub(r'<p class="footer__retour"[^>]*>.*?</p>', _repl, s, count=1, flags=re.S)


def read_text(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write_text(path, content):
    common.atomic_write_text(path, content)


def build_plan():
    """Construit la liste ordonnée des 924 pages index.html + Puritains.html."""
    plan = []

    # 1. Vision (4) et Mission (4)
    for sec_dir, sec_label, sec_anchor, up_title in [
        ('1 - Vision', 'Vision', '#vision', 'Vision · Doctrine'),
        ('2 - Mission', 'Mission', '#mission', "Mission · L'homme racheté"),
    ]:
        base = os.path.join(CORAM_ROOT, sec_dir)
        subs = sorted(
            [d for d in os.listdir(base) if os.path.isfile(os.path.join(base, d, 'index.html'))],
            key=natural_key,
        )
        items = [(d, d.split(' - ', 1)[1] if ' - ' in d else d) for d in subs]
        for idx, (folder, title) in enumerate(items):
            root_prefix = '../../../'
            prev_item = (quote_path('..', items[idx - 1][0], 'index.html'), items[idx - 1][1]) if idx > 0 else None
            next_item = (
                (quote_path('..', items[idx + 1][0], 'index.html'), items[idx + 1][1])
                if idx + 1 < len(items)
                else None
            )
            crumb_items = [
                ('Accueil', f'{root_prefix}index.html'),
                ('Coram Deo', f'{root_prefix}index.html#coram-deo'),
                (sec_label, f'{root_prefix}index.html{sec_anchor}'),
                (title, None),
            ]
            plan.append({
                'kind': 'vm',
                'path': os.path.join(base, folder, 'index.html'),
                'root': root_prefix,
                'active': sec_anchor,
                'brand': title,
                'formats': (('../../Coram%20Deo.pdf', 'Coram Deo · PDF', True),),
                'pericopes_dialog': None,
                'crumb': crumb_items,
                'cross': None,
                'prev': prev_item,
                'up': (f'{root_prefix}index.html{sec_anchor}', up_title),
                'next': next_item,
                'extra': (),
            })

    # 1b. Puritains.html (Avant-propos)
    if os.path.isfile(PURITAINS_HTML):
        root_prefix = '../../../../'
        plan.append({
            'kind': 'puritains',
            'path': PURITAINS_HTML,
            'root': root_prefix,
            'active': '#peregrination',
            'brand': 'Études puritaines · Coram Deo',
            'subbar_aria': "Actions du programme d'études puritaines",
            'subbar_prefix': '<span class="pur-subbar-badge" id="pur-subbar-prog" aria-live="polite">0 / 18 modules</span>',
            'subbar_suffix': '<button class="ev-btn ev-btn--compact no-print" type="button" id="pur-print-btn">Imprimer</button>',
            'toc_title': 'Plan du programme',
            'formats': (('Puritains.pdf', 'PDF vectoriel', True),),
            'toc_formats': (
                ('Puritains.pdf', 'Version PDF', True),
                ('../../../Coram%20Deo.pdf', 'Affiche Coram Deo', True),
            ),
            'extra_css': ('puritains.css',),
            'extra_js': ('puritains.js',),
            'pericopes_dialog': None,
            'crumb': [
                ('Accueil', f'{root_prefix}index.html'),
                ('Coram Deo', f'{root_prefix}index.html#coram-deo'),
                ('Avant-propos', f'{root_prefix}index.html#avant-propos'),
                ("Programme académique d'études puritaines", None),
            ],
            'cross': None,
            'prev': (f'{root_prefix}index.html#avant-propos', 'Fondations confessionnelles'),
            'prev_label': '&#8592; Avant-propos',
            'up': (f'{root_prefix}index.html#coram-deo', 'Coram Deo · Sola Scriptura'),
            'up_label': '&#8593; Portail',
            'next': ('../../../1%20-%20Vision/1%20-%20Bibliologie/index.html', 'La Parole de Dieu'),
            'next_label': 'Vision · Bibliologie &#8594;',
            'extra': (),
        })

    # 2. Pérégrination : séparation AT (tri numérique) et NT (ordre canonique 40..66)
    all_books = [
        d for d in os.listdir(PEREG_ROOT)
        if os.path.isfile(os.path.join(PEREG_ROOT, d, '00 - Introduction', 'index.html'))
    ]
    at_books = sorted([b for b in all_books if book_num(b) < 40], key=natural_key)
    nt_books = sorted([b for b in all_books if book_num(b) >= 40], key=natural_key)

    for is_at, books in [(True, at_books), (False, nt_books)]:
        root_prefix = '../../../../'
        sec_anchor = '#at' if is_at else '#coramdeo-nt'
        bar_active = '#peregrination' if is_at else '#coramdeo-nt'
        sec_label = 'Ancien Testament' if is_at else 'NT · Péricopes'
        up_books_title = 'Ancien Testament' if is_at else 'Nouveau Testament · Péricopes'

        for b_idx, b_folder in enumerate(books):
            b_path = os.path.join(PEREG_ROOT, b_folder)
            b_lab = book_label(b_folder)
            ev_folder = evangile_folder_for_nt(b_folder)
            ev_href = f'{root_prefix}{quote_path("Evangile", ev_folder, "index.html")}' if ev_folder else None

            p_folders = sorted(
                [
                    d for d in os.listdir(b_path)
                    if not d.startswith('00 - ') and os.path.isfile(os.path.join(b_path, d, 'index.html'))
                ],
                key=natural_key,
            )
            pericopes = []
            for pf in p_folders:
                pdir = os.path.join(b_path, pf)
                ppath = os.path.join(pdir, 'index.html')
                phtml = read_text(ppath)
                num_str = pf.split(' - ', 1)[0]
                h1 = extract_h1(phtml, pf)
                passage = extract_passage(phtml)
                pdf_file = os.path.splitext(os.path.basename(pages.research_md(pdir)))[0] + '.pdf'
                pericopes.append((pf, num_str, h1, passage, ppath, pdf_file))

            prev_book = (
                (quote_path('..', '..', books[b_idx - 1], '00 - Introduction', 'index.html'), book_label(books[b_idx - 1]))
                if b_idx > 0
                else None
            )
            next_book = (
                (quote_path('..', '..', books[b_idx + 1], '00 - Introduction', 'index.html'), book_label(books[b_idx + 1]))
                if b_idx + 1 < len(books)
                else None
            )
            intro_extra = []
            if pericopes:
                p0 = pericopes[0]
                intro_extra.append((quote_path('..', p0[0], 'index.html'), f'Commencer la série : {p0[1]} · {p0[2]}'))
            if ev_href:
                intro_extra.append((ev_href, f'Voir {b_lab} par chapitres (Évangile)'))

            intro_dir = os.path.join(b_path, '00 - Introduction')
            intro_formats = []
            if os.path.isfile(os.path.join(intro_dir, 'Recherche.pdf')):
                intro_formats.append(('Recherche.pdf', 'Recherche PDF', True))
            if os.path.isfile(os.path.join(intro_dir, 'Serie.pdf')):
                intro_formats.append(('Serie.pdf', 'Série PDF', True))

            intro_dialog_entries = [
                (
                    num_str,
                    f'{h1} ({passage})' if passage else h1,
                    quote_path('..', pf, 'index.html'),
                    False,
                )
                for pf, num_str, h1, passage, _, _ in pericopes
            ]

            plan.append({
                'kind': 'intro',
                'is_at': is_at,
                'book_label': b_lab,
                'path': os.path.join(intro_dir, 'index.html'),
                'root': root_prefix,
                'active': bar_active,
                'brand': b_lab,
                'formats': tuple(intro_formats),
                'pericopes_dialog': (b_lab, '#hero', True, intro_dialog_entries),
                'crumb': [
                    ('Accueil', f'{root_prefix}index.html'),
                    ('Coram Deo', f'{root_prefix}index.html#coram-deo'),
                    (sec_label, f'{root_prefix}index.html{sec_anchor}'),
                    (b_lab, None),
                ],
                'cross': (ev_href, 'Chapitres · Évangile') if ev_href else None,
                'prev': prev_book,
                'up': (f'{root_prefix}index.html{sec_anchor}', up_books_title),
                'next': next_book,
                'extra': tuple(intro_extra),
            })

            intro_rel = quote_path('..', '00 - Introduction', 'index.html')
            for p_idx, (pf, num_str, h1, passage, ppath, pdf_file) in enumerate(pericopes):
                p_label = f'{num_str} · {h1}'
                if p_idx == 0:
                    prev_p = (intro_rel, f'Introduction · {b_lab}')
                else:
                    pp = pericopes[p_idx - 1]
                    prev_p = (quote_path('..', pp[0], 'index.html'), f'{pp[1]} · {pp[2]}')

                if p_idx + 1 < len(pericopes):
                    np = pericopes[p_idx + 1]
                    next_p = (quote_path('..', np[0], 'index.html'), f'{np[1]} · {np[2]}')
                elif next_book is not None:
                    next_p = (next_book[0], f'Livre suivant : {next_book[1]}')
                else:
                    next_p = None

                p_dialog_entries = [
                    (
                        n_s,
                        f'{t_h1} ({t_pass})' if t_pass else t_h1,
                        '#hero' if j == p_idx else quote_path('..', t_pf, 'index.html'),
                        j == p_idx,
                    )
                    for j, (t_pf, n_s, t_h1, t_pass, _, _) in enumerate(pericopes)
                ]

                plan.append({
                    'kind': 'pericope',
                    'is_at': is_at,
                    'book_label': b_lab,
                    'path': ppath,
                    'root': root_prefix,
                    'active': bar_active,
                    'brand': passage or f'{b_lab} · {num_str}',
                    'formats': (
                        (quote_path(pdf_file), 'PDF', True),
                    ),
                    'pericopes_dialog': (b_lab, intro_rel, False, p_dialog_entries),
                    'crumb': [
                        ('Accueil', f'{root_prefix}index.html'),
                        ('Coram Deo', f'{root_prefix}index.html#coram-deo'),
                        (sec_label, f'{root_prefix}index.html{sec_anchor}'),
                        (b_lab, intro_rel),
                        (p_label, None),
                    ],
                    'cross': (ev_href, f'{b_lab} · Chapitres (Évangile)') if ev_href else None,
                    'prev': prev_p,
                    'up': (intro_rel, f"Vue d'ensemble · {b_lab}"),
                    'next': next_p,
                    'extra': (),
                })

    return plan


def process_page(item):
    s = read_text(item['path'])
    toc_items = extract_toc_items(s, item['kind'])
    pdlg = item.get('pericopes_dialog')
    p_count = len(pdlg[3]) if pdlg else 0
    formats = item.get('formats', ())
    toc_formats = item.get('toc_formats', formats)
    toc_title = item.get('toc_title', 'Plan de la page')

    new = inject_blocks(
        s,
        item['root'],
        render_head(item['root'], item.get('extra_css', ())),
        render_bar(item['root'], item['active']),
        render_subbar(
            item['brand'],
            len(toc_items),
            p_count,
            formats,
            prefix_html=item.get('subbar_prefix', ''),
            suffix_html=item.get('subbar_suffix', ''),
            aria_label=item.get('subbar_aria', "Navigation de l'étude"),
        ),
        render_crumb(item['crumb'], item['cross']),
        render_layout_start(toc_items, toc_formats, toc_title=toc_title),
        render_layout_end(),
        render_pager(
            item['prev'],
            item['up'],
            item['next'],
            item['extra'],
            prev_label=item.get('prev_label', '&#8592; Précédent'),
            up_label=item.get('up_label', '&#8593; Sommaire'),
            next_label=item.get('next_label', 'Suivant &#8594;'),
        ),
        render_license(item['root']),
        render_dialogs(toc_items, toc_formats, pdlg, toc_title=toc_title),
        render_script(item['root'], item.get('extra_js', ())),
    )
    if item['kind'] == 'intro':
        new = harmonize_intro_footer(new, item['is_at'])
    elif item['kind'] == 'pericope':
        new = harmonize_pericope_footer(new, item['book_label'])
    return s, new


def process_template(path):
    """Met à jour les gabarits .claude/skills/*/assets/template-presentation.html."""
    s = read_text(path)
    is_series = (os.sep + 'sermon-series' + os.sep) in path
    root_prefix = '../../../../'
    ev_href = f'{root_prefix}{quote_path("Evangile", "20 - Jacques", "index.html")}'

    if is_series:
        toc_items = extract_toc_items(s, 'template_series')
        formats = (('Serie.pdf', 'Série PDF', True),)
        new = inject_blocks(
            s,
            root_prefix,
            render_head(root_prefix),
            render_bar(root_prefix, '#coramdeo-nt'),
            render_subbar('Série · Jacques', len(toc_items), 0, formats),
            render_crumb(
                [
                    ('Accueil', f'{root_prefix}index.html'),
                    ('Coram Deo', f'{root_prefix}index.html#coram-deo'),
                    ('NT · Péricopes', f'{root_prefix}index.html#coramdeo-nt'),
                    ('Plan de série · Jacques', None),
                ],
                (ev_href, 'Jacques · Chapitres (Évangile)'),
            ),
            render_layout_start(toc_items, formats),
            render_layout_end(),
            render_pager(
                None,
                (f'{root_prefix}index.html#coramdeo-nt', 'Nouveau Testament · Péricopes'),
                None,
            ),
            render_license(root_prefix),
            render_dialogs(toc_items, formats, None),
            render_script(root_prefix),
        )
        return s, new

    toc_items = extract_toc_items(s, 'template_research')
    intro_rel = quote_path('..', '00 - Introduction', 'index.html')
    formats = (('Recherche-MacArthur-Jacques-1-1-12.pdf', 'PDF', True),)
    pdlg = (
        'Jacques',
        intro_rel,
        False,
        [('01', "La joie au creuset de l'épreuve (Jacques 1.1-12)", '#hero', True)],
    )
    new = inject_blocks(
        s,
        root_prefix,
        render_head(root_prefix),
        render_bar(root_prefix, '#coramdeo-nt'),
        render_subbar('Jacques 1.1-12', len(toc_items), 1, formats),
        render_crumb(
            [
                ('Accueil', f'{root_prefix}index.html'),
                ('Coram Deo', f'{root_prefix}index.html#coram-deo'),
                ('NT · Péricopes', f'{root_prefix}index.html#coramdeo-nt'),
                ('Jacques', intro_rel),
                ("01 · La joie au creuset de l'épreuve", None),
            ],
            (ev_href, 'Jacques · Chapitres (Évangile)'),
        ),
        render_layout_start(toc_items, formats),
        render_layout_end(),
        render_pager(
            (intro_rel, 'Introduction · Jacques'),
            (intro_rel, "Vue d'ensemble · Jacques"),
            None,
        ),
        render_license(root_prefix),
        render_dialogs(toc_items, formats, pdlg),
        render_script(root_prefix),
    )
    new = harmonize_pericope_footer(new, 'Jacques')
    return s, new


def _build_parser():
    p = argparse.ArgumentParser(description='Déploiement idempotent de la coquille MWG dans CoramDeo.')
    p.add_argument('--check', action='store_true', help='Vérifie sans modifier (code 1 si différence).')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    check_only = args.check

    plan = build_plan()
    changed = 0
    for item in plan:
        old, new = process_page(item)
        if new != old:
            changed += 1
            if not check_only:
                write_text(item['path'], new)

    tpl_changed = 0
    for tpath in TEMPLATES:
        if not os.path.isfile(tpath):
            continue
        old, new = process_template(tpath)
        if new != old:
            tpl_changed += 1
            if not check_only:
                write_text(tpath, new)

    verb = 'à mettre à jour' if check_only else 'mises à jour'
    print(f'{changed}/{len(plan)} pages publiées {verb} ; {tpl_changed}/{len(TEMPLATES)} gabarits {verb}')
    return 1 if (check_only and (changed or tpl_changed)) else 0


if __name__ == '__main__':
    sys.exit(main())
