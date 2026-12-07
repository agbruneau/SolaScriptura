# -*- coding: utf-8 -*-
"""Déploiement idempotent de la navigation unifiée Sola Scriptura dans CoramDeo/.

    python tools/nav.py              applique aux 924 pages publiées + 2 gabarits .claude/
    python tools/nav.py --check      vérifie sans modifier (retourne 1 si des pages diffèrent)

Injecte, entre marqueurs idempotents (SS:HEAD, SS:BAR, SS:CRUMB, SS:PAGER, SS:SCRIPT) :
- data-ss-root sur <html>
- <link rel="stylesheet" href="<ROOT>assets/nav.css"> en fin de <head>
- lien d'évitement + barre globale .ss-bar en début de <body>
- fil d'Ariane .ss-crumb (+ lien croisé NT vers Evangile/) juste avant <main>
- navigation contextuelle .ss-pager (Précédent / Sommaire / Suivant) entre </main> et <footer>
- <script src="<ROOT>assets/nav.js" defer></script> en fin de <body>

Harmonise aussi les ancres et libellés de .footer__retour sans modifier <main> ni les champs
extraits par tools/pages.py (source_hash inchangé sur les 886 péricopes).
"""
import html as html_lib
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pages  # noqa: E402

CORAM_ROOT = pages.ROOT
REPO_ROOT = os.path.dirname(CORAM_ROOT)
PEREG_ROOT = pages.CORPUS

AT_LABELS = {
    '01 - Genèse': 'Genèse 1 à 11',
    '19 - Psaume 19': 'Psaume 19',
    '19 - Psaume 119': 'Psaume 119',
}

TEMPLATES = [
    os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-research', 'assets', 'template-presentation.html'),
    os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-series', 'assets', 'template-presentation.html'),
]

PRINT_STYLE_FALLBACK = """  /* Impression : noir sur blanc, décor et navigation masqués, adresses des liens externes en clair */
  @media print{
    :root{--nuit:#fff;--nuit-1:#fff;--nuit-2:#fff;--encre:#000;--encre-doux:#222;--or:#000;--or-clair:#000;
      --feuille:#000;--feuille-vif:#000;--filet:#999;--filet-fort:#555;--max:100%;}
    html,body{background:#fff !important;color:#000 !important;}
    body{font-size:12pt;line-height:1.5;}
    .grain,.vignette,.progress,.nav,.scrollcue,.divider,.footer__retour{display:none !important;}
    *,*::before,*::after{animation:none !important;transition:none !important;box-shadow:none !important;text-shadow:none !important;}
    .reveal,.reveal > *{opacity:1 !important;transform:none !important;}
    .hero{min-height:0 !important;}
    main a[href^="http"]::after{content:" (" attr(href) ")";font-size:.8em;}
    h1,h2,h3{break-after:avoid;}
    tr,figure,.theme,.renvoi{break-inside:avoid;}
  }
"""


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
    return html_lib.escape(text, quote=False)


def extract_h1(page_html, fallback):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', page_html, re.S)
    if not m:
        return fallback
    t = re.sub(r'<[^>]+>', '', m.group(1))
    t = re.sub(r'\s+', ' ', html_lib.unescape(t)).strip()
    t = t.replace('\u2014', ' : ')
    return t or fallback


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


def render_head(root_prefix):
    return (
        '<!-- SS:HEAD:START -->\n'
        f'<link rel="stylesheet" href="{root_prefix}assets/nav.css">\n'
        '<!-- SS:HEAD:END -->'
    )


def render_bar(root_prefix, active_anchor):
    def cur(anchor):
        return ' aria-current="page"' if anchor == active_anchor else ''

    return (
        '<!-- SS:BAR:START -->\n'
        '<a class="ss-skip" href="#hero">Aller au contenu</a>\n'
        '<nav class="ss-bar" aria-label="Navigation du site">\n'
        '  <div class="ss-bar__in">\n'
        f'    <a class="ss-bar__brand" href="{root_prefix}index.html" aria-label="Sola Scriptura : accueil du site">\n'
        f'      <img src="{root_prefix}CoramDeo/LogoEBC.avif" width="336" height="506" alt="" decoding="async">\n'
        '      <span>Sola Scriptura</span>\n'
        '    </a>\n'
        '    <ul class="ss-bar__links" id="ss-nav-menu" role="list">\n'
        f'      <li><a href="{root_prefix}index.html">Accueil</a></li>\n'
        f'      <li><a href="{root_prefix}index.html#vision"{cur("#vision")}>Vision</a></li>\n'
        f'      <li><a href="{root_prefix}index.html#mission"{cur("#mission")}>Mission</a></li>\n'
        f'      <li><a href="{root_prefix}index.html#peregrination"{cur("#peregrination")}>Pérégrination</a></li>\n'
        f'      <li><a href="{root_prefix}index.html#coramdeo-nt"{cur("#coramdeo-nt")}>NT · Péricopes</a></li>\n'
        f'      <li><a href="{root_prefix}index.html#evangile"{cur("#evangile")}>NT · Chapitres</a></li>\n'
        f'      <li><a href="{root_prefix}index.html#ressources">Ressources</a></li>\n'
        '    </ul>\n'
        '    <div class="ss-bar__actions">\n'
        f'      <a class="ss-bar__jump" href="{root_prefix}index.html#recherche" data-ss-jump aria-label="Accès rapide aux livres et traités">\n'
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
            lines.append(f'      <li><a href="{href}">{esc(label)}</a></li>')
    lines.append('    </ol>')
    if cross:
        cross_href, cross_label = cross
        lines.append(
            f'    <a class="ss-crumb__cross" href="{cross_href}">'
            f'<span aria-hidden="true">&#8644;</span> <span>{esc(cross_label)}</span></a>'
        )
    lines += [
        '  </div>',
        '</nav>',
        '<!-- SS:CRUMB:END -->',
    ]
    return '\n'.join(lines)


def render_pager(prev_item, up_item, next_item, extra_links=()):
    lines = [
        '<!-- SS:PAGER:START -->',
        '<nav class="ss-pager" aria-label="Navigation entre pages">',
        '  <div class="ss-pager__grid">',
    ]
    if prev_item:
        href, title = prev_item
        lines += [
            f'    <a class="ss-pager__link ss-pager__link--prev" href="{href}">',
            '      <span class="ss-pager__label">&#8592; Précédent</span>',
            f'      <span class="ss-pager__title">{esc(title)}</span>',
            '    </a>',
        ]
    up_href, up_title = up_item
    lines += [
        f'    <a class="ss-pager__link ss-pager__link--up" href="{up_href}">',
        '      <span class="ss-pager__label">&#8593; Sommaire</span>',
        f'      <span class="ss-pager__title">{esc(up_title)}</span>',
        '    </a>',
    ]
    if next_item:
        href, title = next_item
        lines += [
            f'    <a class="ss-pager__link ss-pager__link--next" href="{href}">',
            '      <span class="ss-pager__label">Suivant &#8594;</span>',
            f'      <span class="ss-pager__title">{esc(title)}</span>',
            '    </a>',
        ]
    lines.append('  </div>')
    if extra_links:
        lines.append('  <div class="ss-pager__extra">')
        for href, label in extra_links:
            lines.append(f'    <a href="{href}">{esc(label)}</a>')
        lines.append('  </div>')
    lines += [
        '</nav>',
        '<!-- SS:PAGER:END -->',
    ]
    return '\n'.join(lines)


def render_script(root_prefix):
    return (
        '<!-- SS:SCRIPT:START -->\n'
        f'<script src="{root_prefix}assets/nav.js" defer></script>\n'
        '<!-- SS:SCRIPT:END -->'
    )


def strip_marked(s, name):
    return re.sub(rf'\n?<!-- SS:{name}:START -->.*?<!-- SS:{name}:END -->\n?', '\n', s, flags=re.S)


def inject_blocks(s, root_prefix, head_block, bar_block, crumb_block, pager_block, script_block):
    # 1. Attribut data-ss-root sur <html>
    s, n = re.subn(r'<html\b([^>]*)>', lambda m: _set_html_root(m.group(1), root_prefix), s, count=1)
    if n != 1:
        raise ValueError('balise <html> introuvable')

    # 2. <head> : retirer ancien bloc puis insérer juste avant </head>
    s = re.sub(r'\n?<!-- SS:HEAD:START -->.*?<!-- SS:HEAD:END -->\n?', '\n', s, flags=re.S)
    s, n = re.subn(r'[ \t]*</head>', f'{head_block}\n</head>', s, count=1)
    if n != 1:
        raise ValueError('balise </head> introuvable')

    # 3. <body> : retirer ancien bloc puis insérer juste après <body>
    s = re.sub(r'\n?<!-- SS:BAR:START -->.*?<!-- SS:BAR:END -->\n?', '\n', s, flags=re.S)
    s, n = re.subn(r'<body>\s*\n', f'<body>\n{bar_block}\n', s, count=1)
    if n != 1:
        raise ValueError('balise <body> introuvable')

    # 4. Fil d'Ariane juste avant <main> (sans jamais ajouter d'attribut à <main>)
    s = re.sub(r'\n?<!-- SS:CRUMB:START -->.*?<!-- SS:CRUMB:END -->\n?', '\n', s, flags=re.S)
    s, n = re.subn(r'\n*<main>', f'\n\n{crumb_block}\n\n<main>', s, count=1)
    if n != 1:
        raise ValueError('balise <main> introuvable')

    # 5. Pager entre </main> et <footer class="footer">
    s = re.sub(r'\n?<!-- SS:PAGER:START -->.*?<!-- SS:PAGER:END -->\n?', '\n', s, flags=re.S)
    s, n = re.subn(
        r'</main>\s*<footer class="footer">',
        f'</main>\n\n{pager_block}\n\n<footer class="footer">',
        s,
        count=1,
    )
    if n != 1:
        raise ValueError('séquence </main> ... <footer class="footer"> introuvable')

    # 6. Script partagé juste avant </body>
    s = re.sub(r'\n?<!-- SS:SCRIPT:START -->.*?<!-- SS:SCRIPT:END -->\n?', '\n', s, flags=re.S)
    s, n = re.subn(r'[ \t]*</body>', f'{script_block}\n</body>', s, count=1)
    if n != 1:
        raise ValueError('balise </body> introuvable')

    return s


def _set_html_root(attrs, root_prefix):
    cleaned = re.sub(r'\s+data-ss-root="[^"]*"', '', attrs)
    return f'<html{cleaned} data-ss-root="{root_prefix}">'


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
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(content)


def build_plan():
    """Construit la liste ordonnée des 924 pages publiées et leurs métadonnées de navigation."""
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
                'crumb': crumb_items,
                'cross': None,
                'prev': prev_item,
                'up': (f'{root_prefix}index.html{sec_anchor}', up_title),
                'next': next_item,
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

            # Péricopes de ce livre (tri numérique)
            p_folders = sorted(
                [
                    d for d in os.listdir(b_path)
                    if not d.startswith('00 - ') and os.path.isfile(os.path.join(b_path, d, 'index.html'))
                ],
                key=natural_key,
            )
            pericopes = []
            for pf in p_folders:
                ppath = os.path.join(b_path, pf, 'index.html')
                num_str = pf.split(' - ', 1)[0]
                h1 = extract_h1(read_text(ppath), pf)
                pericopes.append((pf, f'{num_str} · {h1}', ppath))

            # Intro du livre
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
                intro_extra.append((quote_path('..', pericopes[0][0], 'index.html'), f'Commencer la série : {pericopes[0][1]}'))
            if ev_href:
                intro_extra.append((ev_href, f'Voir {b_lab} par chapitres (Évangile)'))

            plan.append({
                'kind': 'intro',
                'is_at': is_at,
                'book_label': b_lab,
                'path': os.path.join(b_path, '00 - Introduction', 'index.html'),
                'root': root_prefix,
                'active': bar_active,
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

            # Péricopes du livre
            intro_rel = quote_path('..', '00 - Introduction', 'index.html')
            for p_idx, (pf, p_label, ppath) in enumerate(pericopes):
                if p_idx == 0:
                    prev_p = (intro_rel, f'Introduction · {b_lab}')
                else:
                    prev_p = (quote_path('..', pericopes[p_idx - 1][0], 'index.html'), pericopes[p_idx - 1][1])

                if p_idx + 1 < len(pericopes):
                    next_p = (quote_path('..', pericopes[p_idx + 1][0], 'index.html'), pericopes[p_idx + 1][1])
                elif next_book is not None:
                    next_p = (next_book[0], f'Livre suivant : {next_book[1]}')
                else:
                    next_p = None

                plan.append({
                    'kind': 'pericope',
                    'is_at': is_at,
                    'book_label': b_lab,
                    'path': ppath,
                    'root': root_prefix,
                    'active': bar_active,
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
    new = inject_blocks(
        s,
        item['root'],
        render_head(item['root']),
        render_bar(item['root'], item['active']),
        render_crumb(item['crumb'], item['cross']),
        render_pager(item['prev'], item['up'], item['next'], item['extra']),
        render_script(item['root']),
    )
    if item['kind'] == 'intro':
        new = harmonize_intro_footer(new, item['is_at'])
    elif item['kind'] == 'pericope':
        new = harmonize_pericope_footer(new, item['book_label'])
    return s, new


def process_template(path):
    """Met à jour les gabarits .claude/skills/*/assets/template-presentation.html."""
    s = read_text(path)
    new = s
    if '@media print' not in new:
        new, n = re.subn(r'</style>', PRINT_STYLE_FALLBACK + '</style>', new, count=1)
        if n != 1:
            raise ValueError(f'{path}: </style> introuvable')
    root_prefix = '../../../../'
    intro_rel = quote_path('..', '00 - Introduction', 'index.html')
    ev_href = f'{root_prefix}{quote_path("Evangile", "20 - Jacques", "index.html")}'
    new = inject_blocks(
        new,
        root_prefix,
        render_head(root_prefix),
        render_bar(root_prefix, '#coramdeo-nt'),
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
        render_pager(
            (intro_rel, 'Introduction · Jacques'),
            (intro_rel, "Vue d'ensemble · Jacques"),
            None,
        ),
        render_script(root_prefix),
    )
    new = harmonize_pericope_footer(new, 'Jacques')
    return s, new


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    check_only = '--check' in argv
    unknown = [a for a in argv if a not in ('--check',)]
    if unknown:
        sys.exit(f'option inconnue : {" ".join(unknown)}\n{__doc__}')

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
    sys.exit(main(sys.argv[1:]))
