# -*- coding: utf-8 -*-
"""Migration idempotente des pages HTML de CoramDeo/ vers le design system MWG.

    python tools/modernize.py              applique aux 924 pages + Puritains.html + 2 gabarits .claude/
    python tools/modernize.py --check      vérifie sans modifier (retourne 1 si des pages diffèrent)

Ce script nettoie le HTML historique (CSS/JS inline, overlays .grain/.vignette/.scrollcue/.hero__frame,
ancien <header class="nav">, classe .reveal, attributs style="..." inline), pose les classes de mode
(<body class="cd-treatise|cd-intro|cd-pericope">), aligne <meta name="color-scheme" content="dark light">,
ajoute tabindex="-1" sur #hero, les attributs lang ("la", "en", "el"/"he"), les attributs data-label
statiques sur les tableaux de traités, les dimensions réelles 336x506 de LogoEBC.avif, les chemins
dédupliqués vers ../../../LogoEBC.avif et ../../../LogoScriptura.webp, et les outils .cd-intro-tools.

Invariants absolus sur les 886 péricopes :
- <main> reste strictement nu (zéro attribut).
- Les 7 <article class="section" id="..."> restent 100 % compatibles avec tools/pages.py
  (0 source_hash modifié).
"""
import argparse
import html as html_lib
import os
import re
import sys

if __package__:
    from . import common, pages
else:
    import common
    import pages

CORAM_ROOT = pages.ROOT
PEREG_ROOT = pages.CORPUS
PURITAINS_HTML = os.path.join(PEREG_ROOT, '00 - Avant-propos', 'Puritains', 'Puritains.html')

TEMPLATES = [
    ('template_research', os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-research', 'assets', 'template-presentation.html')),
    ('template_series', os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-series', 'assets', 'template-presentation.html')),
]


def read_text(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write_text(path, content):
    common.atomic_write_text(path, content)


def esc(text):
    return html_lib.escape(text, quote=True)


def clean_label(fragment):
    t = re.sub(r'<[^>]+>', '', fragment)
    t = re.sub(r'\s+', ' ', html_lib.unescape(t)).strip()
    return t.replace('\u2014', ' : ')


def _ensure_modern_metas(s):
    """Aligne color-scheme="dark light" et text-scale="scale" après viewport."""
    s = re.sub(
        r'<meta\s+name="color-scheme"\s+content="[^"]*"\s*/?>',
        '<meta name="color-scheme" content="dark light">',
        s,
        count=1,
    )
    add = []
    if 'name="color-scheme"' not in s:
        add.append('<meta name="color-scheme" content="dark light">')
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
    """Retire .grain, .vignette, .progress, .scrollcue, .hero__frame et ancien <header class="nav">."""
    s = re.sub(r'\n?[ \t]*<div class="grain"[^>]*></div>', '', s)
    s = re.sub(r'\n?[ \t]*<div class="vignette"[^>]*></div>', '', s)
    s = re.sub(r'\n?[ \t]*<div class="progress"[^>]*></div>', '', s)
    s = re.sub(r'\n?[ \t]*<div class="hero__frame"[^>]*></div>', '', s)
    s = re.sub(r'\n?[ \t]*<div class="scrollcue"[^>]*>.*?</div>', '', s, flags=re.S)
    s = re.sub(r'\n?<header class="nav" id="nav">.*?</header>\n?', '\n', s, flags=re.S)
    return s


def _ensure_hero_tabindex(s):
    """Pose tabindex="-1" statique sur <section class="hero" id="hero">."""
    def _repl(m):
        tag = m.group(0)
        if 'tabindex=' in tag:
            return tag
        return tag[:-1] + ' tabindex="-1">'

    return re.sub(r'<section\b[^>]*\bid="hero"[^>]*>', _repl, s, count=1)


def _fix_logos(s, kind):
    """Corrige les dimensions de LogoEBC.avif (336x506) et déduplique les chemins des logos."""
    def _fix_img(m):
        tag = m.group(0)
        if 'LogoEBC.avif' in tag:
            tag = re.sub(r'\bwidth="80"\s+height="250"', 'width="336" height="506"', tag)
            if kind in ('intro', 'pericope', 'template_research', 'template_series'):
                tag = tag.replace('src="../00%20-%20Introduction/LogoEBC.avif"', 'src="../../../LogoEBC.avif"')
                tag = tag.replace('src="LogoEBC.avif"', 'src="../../../LogoEBC.avif"')
        elif 'LogoScriptura.webp' in tag:
            if kind in ('intro', 'pericope', 'template_research', 'template_series'):
                tag = tag.replace('src="../00%20-%20Introduction/LogoScriptura.webp"', 'src="../../../LogoScriptura.webp"')
                tag = tag.replace('src="LogoScriptura.webp"', 'src="../../../LogoScriptura.webp"')
        return tag

    return re.sub(r'<img\b[^>]*Logo(?:EBC\.avif|Scriptura\.webp)[^>]*>', _fix_img, s)


def _is_at_pericope(page_path):
    if not page_path:
        return False
    book_folder = os.path.basename(os.path.dirname(os.path.dirname(page_path)))
    m = re.match(r'^(\d+)\s+-', book_folder)
    return bool(m and int(m.group(1)) < 40)


def _ensure_lang_attributes(s, kind, page_path=None):
    """Pose lang="la" sur .footer__sdg, lang="el"/"he" sur .mot-gr, lang="en" sur GTY et titres anglais."""
    s = re.sub(
        r'<p class="footer__sdg"(?!\s+lang=)>',
        '<p class="footer__sdg" lang="la">',
        s,
    )
    if kind in ('pericope', 'template_research'):
        mot_lang = 'he' if _is_at_pericope(page_path) else 'el'
        s = re.sub(
            r'<span class="mot-gr"(?![^>]*\blang=)>',
            f'<span class="mot-gr" lang="{mot_lang}">',
            s,
        )

        def _add_gty_lang(m):
            tag = m.group(0)
            if 'lang=' in tag:
                return tag
            return re.sub(r'(href="https://www\.gty\.org/[^"]+")', r'\1 lang="en"', tag, count=1)

        s = re.sub(r'<a\b[^>]*href="https://www\.gty\.org/sermons/[^"]+"[^>]*>', _add_gty_lang, s)

    if kind == 'vm':
        s = s.replace('<i>The Redeemed Man</i>', '<i lang="en">The Redeemed Man</i>')
        s = s.replace('<i>Lordship salvation</i>', '<i lang="en">Lordship salvation</i>')
        s = s.replace('<i>Lordship Salvation</i>', '<i lang="en">Lordship Salvation</i>')

    return s


def _strip_reveal_class(s):
    """Retire la classe .reveal des <article class="section ..."> sans changer le reste."""
    def _repl(m):
        classes = [c for c in m.group(1).split() if c != 'reveal']
        return f'<article class="{" ".join(classes)}"'

    return re.sub(r'<article class="([^"]*)"', _repl, s)


def _ensure_treatise_table_labels(s):
    """Ajoute les attributs data-label statiques sur les <td> des <figure class="tableau">."""
    def _patch_figure(fm):
        fig = fm.group(0)
        thead_m = re.search(r'<thead\b[^>]*>(.*?)</thead>', fig, re.S)
        if not thead_m:
            return fig
        headers = [
            re.sub(r'\s+', ' ', html_lib.unescape(re.sub(r'<[^>]+>', '', th))).strip()
            for th in re.findall(r'<th\b[^>]*>(.*?)</th>', thead_m.group(1), re.S)
        ]
        if not headers:
            return fig

        def _patch_tbody(bm):
            tbody = bm.group(0)

            def _patch_tr(trm):
                tr_open, tr_inner = trm.group(1), trm.group(2)
                if 't-sect' in tr_open:
                    return trm.group(0)
                has_row_th = bool(re.search(r'<th\b[^>]*scope="row"', tr_inner))
                col_idx = 1 if has_row_th else 0

                def _patch_td(tdm):
                    nonlocal col_idx
                    attrs = tdm.group(1)
                    label = headers[col_idx] if col_idx < len(headers) else ''
                    col_idx += 1
                    if not label or 'data-label=' in attrs:
                        return tdm.group(0)
                    return f'<td{attrs} data-label="{esc(label)}">'

                new_inner = re.sub(r'<td([^>]*)>', _patch_td, tr_inner)
                return f'{tr_open}{new_inner}</tr>'

            return re.sub(r'(<tr\b[^>]*>)(.*?)</tr>', _patch_tr, tbody, flags=re.S)

        return re.sub(r'<tbody\b[^>]*>.*?</tbody>', _patch_tbody, fig, count=1, flags=re.S)

    return re.sub(r'<figure\b[^>]*class="[^"]*\btableau\b[^"]*"[^>]*>.*?</figure>', _patch_figure, s, flags=re.S)


def _clean_treatise_main(s):
    """Nettoie le hero pill redondant, les style= inline et pose data-label sur .tableau."""
    s = re.sub(
        r'\n?[ \t]*<p style="margin:0 0 1\.6rem;">\s*'
        r'<a href="\.\./\.\./\.\./index\.html#(?:vision|mission)" class="pill">.*?</a>\s*</p>',
        '',
        s,
        flags=re.S,
    )
    s = s.replace('<p style="margin-bottom:0;">', '<p>')
    s = _ensure_treatise_table_labels(s)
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
    """Nettoie les style= inline et injecte CD:INTRO_TOOLS de façon idempotente."""
    s = re.sub(
        r'<p class="hero__series" style="margin-top:1rem;font-size:\.78rem;">',
        '<p class="hero__meta">',
        s,
    )
    s = re.sub(r'\n?<!-- CD:INTRO_TOOLS:START -->.*?<!-- CD:INTRO_TOOLS:END -->\n?', '\n', s, flags=re.S)

    total_semaines = len(re.findall(r'<li class="semaine">', s))
    if total_semaines == 0:
        return s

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

    if re.search(r'<article[^>]*id="predication"[^>]*>', s):
        block = _build_intro_tools_block(total_semaines, ())

        def _ins_pred(m):
            return re.sub(r'([ \t]*<ul class="semaines">)', lambda um: f'{block}\n{um.group(1)}', m.group(0), count=1)

        s = re.sub(r'<article[^>]*id="predication"[^>]*>.*?</article>', _ins_pred, s, count=1, flags=re.S)
        return s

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
    """Nettoie les style= sur section.theme et les wrappers themes-stack/themes-wrap."""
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
        'puritains': 'cd-treatise',
        'intro': 'cd-intro',
        'pericope': 'cd-pericope',
        'template_research': 'cd-pericope',
        'template_series': 'cd-treatise',
    }[kind]

    out = _ensure_modern_metas(s)
    out = _strip_inline_style_and_script(out)
    out = _set_body_class(out, body_class)
    out = _strip_legacy_chrome(out)
    out = _ensure_hero_tabindex(out)
    out = _strip_reveal_class(out)
    out = _fix_logos(out, kind)
    out = _ensure_lang_attributes(out, kind, page_path)

    if kind == 'vm':
        out = _clean_treatise_main(out)
    elif kind == 'intro':
        out = _clean_intro_main(out)
    elif kind in ('pericope', 'template_research'):
        out = _clean_pericope_main(out)
    elif kind == 'template_series':
        out = _ensure_treatise_table_labels(out)

    if kind != 'puritains':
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
    if os.path.isfile(PURITAINS_HTML):
        items.append(('puritains', PURITAINS_HTML))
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


def _build_parser():
    p = argparse.ArgumentParser(description='Migration idempotente MWG des pages CoramDeo.')
    p.add_argument('--check', action='store_true', help='Vérifie sans modifier (code 1 si différence).')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    check_only = args.check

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
    for tpl_kind, tpath in TEMPLATES:
        if not os.path.isfile(tpath):
            continue
        old = read_text(tpath)
        new = modernize_html(old, tpl_kind, tpath)
        if new != old:
            tpl_changed += 1
            if not check_only:
                write_text(tpath, new)

    verb = 'à migrer' if check_only else 'migrées'
    print(f'{changed}/{len(items)} pages publiées {verb} ; {tpl_changed}/{len(TEMPLATES)} gabarits {verb}')
    return 1 if (check_only and (changed or tpl_changed)) else 0


if __name__ == '__main__':
    sys.exit(main())
