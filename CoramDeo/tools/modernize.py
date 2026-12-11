# -*- coding: utf-8 -*-
"""Migration idempotente des pages HTML de CoramDeo/ vers le design system MWG.

    python tools/modernize.py              applique aux 924 pages publiees + 2 gabarits .claude/
    python tools/modernize.py --check      verifie sans modifier (retourne 1 si des pages diffèrent)

Ce script nettoie le HTML historique (CSS/JS inline, overlays .grain/.vignette/.scrollcue,
ancien <header class="nav">, classe .reveal, attributs style="..." inline) et pose les
classes de mode (<body class="cd-treatise|cd-intro|cd-pericope">), les balises <meta>
modernes, et les outils de filtrage (.cd-intro-tools) sur les 30 introductions de livres.

Invariants absolus sur les 886 pericopes :
- <main> reste strictement nu (zero attribut).
- Les 7 <article class="section" id="...">, <td>, .verses, .mots, .renvois, .theme et
  .questions restent 100 % compatibles avec tools/pages.py (0 source_hash modifie).
"""
import html as html_lib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pages  # noqa: E402

CORAM_ROOT = pages.ROOT
PEREG_ROOT = pages.CORPUS

TEMPLATES = [
    os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-research', 'assets', 'template-presentation.html'),
    os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-series', 'assets', 'template-presentation.html'),
]


def read_text(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write_text(path, content):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(content)


def esc(text):
    return html_lib.escape(text, quote=False)


def clean_label(fragment):
    t = re.sub(r'<[^>]+>', '', fragment)
    t = re.sub(r'\s+', ' ', html_lib.unescape(t)).strip()
    return t.replace('\u2014', ' : ')


def _ensure_modern_metas(s):
    """Ajoute color-scheme=dark et text-scale=scale apres viewport s'ils manquent."""
    add = []
    if 'name="color-scheme"' not in s:
        add.append('<meta name="color-scheme" content="dark">')
    if 'name="text-scale"' not in s:
        add.append('<meta name="text-scale" content="scale">')
    if not add:
        return s
    block = '\n'.join(add)
    s, n = re.subn(
        r'(<meta\s+name="viewport"[^>]*>)',
        r'\1\n' + block,
        s,
        count=1,
    )
    if n != 1:
        raise ValueError('balise <meta name="viewport"> introuvable')
    return s


def _strip_inline_style_and_script(s):
    """Supprime les <style>...</style> et <script>...</script> inline (hors src=)."""
    s = re.sub(r'\n?<style\b[^>]*>.*?</style>\n?', '\n', s, flags=re.S)
    s = re.sub(r'\n?<script(?![^>]*\bsrc=)[^>]*>.*?</script>\n?', '\n', s, flags=re.S)
    return s


def _set_body_class(s, body_class):
    s, n = re.subn(
        r'<body\b[^>]*>',
        f'<body class="{body_class}">',
        s,
        count=1,
    )
    if n != 1:
        raise ValueError('balise <body> introuvable')
    return s


def _strip_legacy_chrome(s):
    """Retire .grain, .vignette, .progress, .scrollcue et ancien <header class="nav">."""
    s = re.sub(r'\n?[ \t]*<div class="grain"[^>]*></div>', '', s)
    s = re.sub(r'\n?[ \t]*<div class="vignette"[^>]*></div>', '', s)
    s = re.sub(r'\n?[ \t]*<div class="progress"[^>]*></div>', '', s)
    s = re.sub(r'\n?[ \t]*<div class="scrollcue"[^>]*>.*?</div>', '', s, flags=re.S)
    s = re.sub(r'\n?<header class="nav" id="nav">.*?</header>\n?', '\n', s, flags=re.S)
    return s


def _strip_reveal_class(s):
    """Retire la classe .reveal des <article class="section ..."> sans changer le reste."""
    def _repl(m):
        classes = [c for c in m.group(1).split() if c != 'reveal']
        return f'<article class="{" ".join(classes)}"'

    return re.sub(r'<article class="([^"]*)"', _repl, s)


def _clean_treatise_main(s):
    """Nettoie le hero pill redondant et les style= inline dans Vision/Mission."""
    s = re.sub(
        r'\n?[ \t]*<p style="margin:0 0 1\.6rem;">\s*'
        r'<a href="\.\./\.\./\.\./index\.html#(?:vision|mission)" class="pill">.*?</a>\s*</p>',
        '',
        s,
        flags=re.S,
    )
    s = s.replace('<p style="margin-bottom:0;">', '<p>')
    return s


def _build_intro_tools_block(total_semaines, mvt_chips):
    lines = [
        '<!-- CD:INTRO_TOOLS:START -->',
        '    <div class="cd-intro-tools" role="region" aria-label="Filtrer les péricopes">',
        '      <div class="cd-intro-tools__row">',
        '        <label class="vh" for="cd-pericope-search">Rechercher une péricope</label>',
        '        <input class="cd-intro-tools__search" id="cd-pericope-search" type="search" autocomplete="off" placeholder="Filtrer par titre, passage ou mot-clé...">',
        '        <button class="ev-btn ev-btn--compact is-hidden" type="button" data-cd-search-clear>Effacer</button>',
        f'        <button class="ev-btn ev-btn--compact" type="button" data-ev-open-dialog="cd-pericopes-dialog">Péricopes ({total_semaines})</button>',
        '      </div>',
    ]
    if mvt_chips:
        lines.append('      <div class="cd-intro-tools__mvts" role="group" aria-label="Filtrer par mouvement">')
        lines.append(
            f'        <button class="ev-chip" type="button" data-cd-mvt-filter="tous" aria-pressed="true">'
            f'Tous ({total_semaines})</button>'
        )
        for idx, (mvt_id, title) in enumerate(mvt_chips, 1):
            lines.append(
                f'        <button class="ev-chip" type="button" data-cd-mvt-filter="{mvt_id}" aria-pressed="false">'
                f'{idx}. {esc(title)}</button>'
            )
        lines.append('      </div>')
    else:
        lines.append('      <div class="cd-intro-tools__mvts"></div>')
    label_pl = 'péricope affichée.' if total_semaines == 1 else 'péricopes affichées.'
    lines += [
        f'      <p class="cd-intro-tools__status" data-cd-filter-status aria-live="polite">{total_semaines} {label_pl}</p>',
        '    </div>',
        '<!-- CD:INTRO_TOOLS:END -->',
    ]
    return '\n'.join(lines)


def _clean_intro_main(s):
    """Nettoie les style= inline et injecte CD:INTRO_TOOLS de facon idempotente."""
    s = re.sub(
        r'<p class="hero__series" style="margin-top:1rem;font-size:\.78rem;">',
        '<p class="hero__meta">',
        s,
    )
    # Retirer un eventuel bloc CD:INTRO_TOOLS precedent
    s = re.sub(r'\n?<!-- CD:INTRO_TOOLS:START -->.*?<!-- CD:INTRO_TOOLS:END -->\n?', '\n', s, flags=re.S)

    total_semaines = len(re.findall(r'<li class="semaine">', s))
    if total_semaines == 0:
        return s

    # Cas 1 : #serie (Luc, Actes) -> dans #serie juste apres <p class="lead">...</p>
    if re.search(r'<article[^>]*id="serie"[^>]*>', s):
        block = _build_intro_tools_block(total_semaines, ())

        def _ins_serie(m):
            body = m.group(0)
            body2, n = re.subn(
                r'(<p class="lead">.*?</p>)',
                lambda lm: f'{lm.group(1)}\n{block}',
                body,
                count=1,
                flags=re.S,
            )
            if n == 1:
                return body2
            return re.sub(
                r'(<h3 class="mouvement-titre"|<ul class="semaines">)',
                lambda hm: f'{block}\n    {hm.group(1)}',
                body,
                count=1,
            )

        s = re.sub(r'<article[^>]*id="serie"[^>]*>.*?</article>', _ins_serie, s, count=1, flags=re.S)
        return s

    # Cas 2 : #predication (17 livres) -> dans #predication juste avant <ul class="semaines">
    if re.search(r'<article[^>]*id="predication"[^>]*>', s):
        block = _build_intro_tools_block(total_semaines, ())

        def _ins_pred(m):
            return re.sub(r'([ \t]*<ul class="semaines">)', lambda um: f'{block}\n{um.group(1)}', m.group(0), count=1)

        s = re.sub(r'<article[^>]*id="predication"[^>]*>.*?</article>', _ins_pred, s, count=1, flags=re.S)
        return s

    # Cas 3 : #mvt1..#mvtK (11 livres) -> en fin de #intro + puces pre-calculees par mouvement
    mvt_chips = []
    idx = 0
    for m in re.finditer(r'<article[^>]*id="(mvt\d+)"[^>]*>(.*?)</article>', s, re.S):
        if 'class="semaines"' not in m.group(2):
            continue
        idx += 1
        h2 = re.search(r'<h2[^>]*>(.*?)</h2>', m.group(2), re.S)
        title = clean_label(h2.group(1)) if h2 else f'Mouvement {idx}'
        mvt_chips.append((f'mvt-{idx}', title))

    block = _build_intro_tools_block(total_semaines, mvt_chips)

    def _ins_intro(m):
        body = m.group(0)
        return re.sub(r'(\n[ \t]*</article>)$', lambda em: f'\n{block}{em.group(1)}', body, count=1)

    s = re.sub(r'<article[^>]*id="intro"[^>]*>.*?</article>', _ins_intro, s, count=1, flags=re.S)
    return s


def _clean_pericope_main(s):
    """Nettoie les 3 style= sur section.theme et les 4 wrappers themes-stack/themes-wrap.

    Garantit 100 % de compatibilite avec tools/pages.py (0 source_hash modifie).
    """
    s = s.replace('<section class="theme" style="margin-top:1.6rem;">', '<section class="theme">')

    def _unwrap_themes(m):
        body = m.group(0)
        if 'class="themes-stack"' not in body and 'class="themes-wrap"' not in body:
            return body
        body = re.sub(r'\n[ \t]*<div class="themes-(?:stack|wrap)">\s*\n', '\n\n', body, count=1)
        body = re.sub(r'\n[ \t]*</div>(\n  </article>)$', r'\1', body, count=1)
        return body

    s = re.sub(r'<article class="section[^"]*" id="themes">.*?\n  </article>', _unwrap_themes, s, count=1, flags=re.S)
    return s


def _clean_footer(s, kind, page_path=None):
    """Supprime les style= inline et liens .md dans .footer__retour et assure .pill + Serie.pdf sur intros."""
    def _clean_retour(m):
        inner = m.group(1)
        inner = re.sub(
            r'\n?[ \t]*<a\b[^>]*\bhref="[^"]*\.md(?:[#?][^"]*)?"[^>]*>.*?</a>',
            '',
            inner,
            flags=re.S | re.I,
        )

        def _clean_a(am):
            attrs = am.group(1)
            body = am.group(2)
            attrs = re.sub(r'\s+style="[^"]*"', '', attrs)
            if 'class="' not in attrs:
                attrs = attrs + ' class="pill"'
            elif 'pill' not in attrs:
                attrs = re.sub(r'class="([^"]*)"', r'class="\1 pill"', attrs, count=1)
            return f'<a{attrs}>{body}</a>'

        inner = re.sub(r'<a\b([^>]*)>(.*?)</a>', _clean_a, inner, flags=re.S)

        if kind == 'intro' and page_path and 'href="Serie.pdf"' not in inner:
            serie_pdf = os.path.join(os.path.dirname(page_path), 'Serie.pdf')
            if os.path.isfile(serie_pdf):
                inner = inner.rstrip() + '\n    <a href="Serie.pdf" target="_blank" rel="noopener" class="pill">Plan de série (PDF)&nbsp;&#8599;</a>\n  '

        return f'  <p class="footer__retour">{inner}</p>'

    s = re.sub(
        r'[ \t]*<p class="footer__retour"[^>]*>(.*?)</p>',
        _clean_retour,
        s,
        count=1,
        flags=re.S,
    )
    return s


def modernize_html(s, kind, page_path=None):
    body_class = {
        'vm': 'cd-treatise',
        'intro': 'cd-intro',
        'pericope': 'cd-pericope',
        'template': 'cd-pericope',
    }[kind]

    out = _ensure_modern_metas(s)
    out = _strip_inline_style_and_script(out)
    out = _set_body_class(out, body_class)
    out = _strip_legacy_chrome(out)
    out = _strip_reveal_class(out)

    if kind == 'vm':
        out = _clean_treatise_main(out)
    elif kind == 'intro':
        out = _clean_intro_main(out)
    elif kind in ('pericope', 'template'):
        out = _clean_pericope_main(out)

    out = _clean_footer(out, kind, page_path)
    out = re.sub(r'\n{3,}', '\n\n', out)
    return out


def collect_pages():
    items = []
    for sec in ('1 - Vision', '2 - Mission'):
        base = os.path.join(CORAM_ROOT, sec)
        for sub in sorted(os.listdir(base)):
            p = os.path.join(base, sub, 'index.html')
            if os.path.isfile(p):
                items.append(('vm', p))
    for book in sorted(os.listdir(PEREG_ROOT)):
        bdir = os.path.join(PEREG_ROOT, book)
        intro = os.path.join(bdir, '00 - Introduction', 'index.html')
        if not os.path.isfile(intro):
            continue
        items.append(('intro', intro))
        for sub in sorted(os.listdir(bdir)):
            if sub.startswith('00 - '):
                continue
            p = os.path.join(bdir, sub, 'index.html')
            if os.path.isfile(p):
                items.append(('pericope', p))
    return items


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    check_only = '--check' in argv
    unknown = [a for a in argv if a not in ('--check',)]
    if unknown:
        sys.exit(f'option inconnue : {" ".join(unknown)}\n{__doc__}')

    items = collect_pages()
    changed = 0
    for kind, path in items:
        old = read_text(path)
        new = modernize_html(old, kind, path)
        if new != old:
            changed += 1
            if not check_only:
                write_text(path, new)

    tpl_changed = 0
    for tpath in TEMPLATES:
        if not os.path.isfile(tpath):
            continue
        old = read_text(tpath)
        new = modernize_html(old, 'template', tpath)
        if new != old:
            tpl_changed += 1
            if not check_only:
                write_text(tpath, new)

    verb = 'à migrer' if check_only else 'migrées'
    print(f'{changed}/{len(items)} pages publiées {verb} ; {tpl_changed}/{len(TEMPLATES)} gabarits {verb}')
    return 1 if (check_only and (changed or tpl_changed)) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
