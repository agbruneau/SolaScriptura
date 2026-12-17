#!/usr/bin/env python3
"""Injection idempotente de la navigation unifiée Sola Scriptura dans Evangile/.

Traite les 314 fichiers HTML de l'arborescence Evangile/ :
  - 27 portails de livres : Evangile/<Rang> - <Livre>/index.html (prof. 2, ROOT="../../")
  - 27 recherches globales : .../Sommaire/Recherche-MacArthur-<Slug>-<Plage>.html (prof. 3, ROOT="../../../")
  - 260 recherches par chapitre : .../<pad>-<Slug>-<n>/Recherche-MacArthur-<Slug>-<n>.html (prof. 3, ROOT="../../../")

Respecte strictement :
  - Contrat HTML unifié (marqueurs SS:HEAD, SS:BAR, SS:CRUMB, SS:PAGER, SS:SCRIPT)
  - 100 % chemins relatifs percent-encodés (compatible file://, localhost et GitHub Pages)
  - Zéro tiret cadratin (\\u2014)
  - Fins de ligne LF UTF-8 sans BOM et écriture atomique
  - Idempotence complète (ré-exécutable sans duplication, y compris par livre)
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

try:
    from . import evangile_common
except ImportError:
    import evangile_common


NT_BOOKS = evangile_common.NT_BOOKS
NT_BY_CD_NUM = evangile_common.NT_BY_CD_NUM
NT_BY_RANK = evangile_common.NT_BY_RANK
quote_segments = evangile_common.quote_segments
book_ev_dir = evangile_common.book_ev_dir
book_cd_dir = evangile_common.book_cd_dir
book_range_suffix = evangile_common.book_range_suffix


def cross_href_coram_deo(book: dict[str, Any], root_prefix: str) -> str:
    return root_prefix + quote_segments(
        "CoramDeo",
        "3 - Pérégrination",
        book_cd_dir(book),
        "00 - Introduction",
        "index.html",
    )


def shorten_title(raw: str, max_len: int = 66) -> str:
    """Raccourcit proprement un titre de chapitre pour les cartes du pager."""
    t = re.sub(r"\s+", " ", raw.replace("\xa0", " ").replace("\u2060", "")).strip()
    t = t.replace("\u2014", "-")
    if len(t) <= max_len:
        return t
    if ":" in t:
        head = t.split(":", 1)[0].strip()
        if 12 <= len(head) <= max_len:
            return head
    cut = t[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return f"{cut}…"


def extract_hero_title(html_text: str) -> str:
    m = re.search(r'<h1 class="hero__title"[^>]*>(.*?)</h1>', html_text, re.S)
    if not m:
        return ""
    plain = re.sub(r"<[^>]+>", "", m.group(1))
    return html.unescape(plain).strip()


def _resolve_evangile_prefix(root_prefix: str, evangile_prefix: str | None = None) -> str:
    if evangile_prefix is not None:
        return evangile_prefix
    if root_prefix == "../../":
        return "../"
    if root_prefix == "../../../":
        return "../../"
    return f"{root_prefix}Evangile/"


def render_head_block(root_prefix: str, evangile_prefix: str | None = None) -> str:
    ev_prefix = _resolve_evangile_prefix(root_prefix, evangile_prefix)
    nav_href = html.escape(f"{root_prefix}assets/nav.css", quote=True)
    ev_href = html.escape(f"{ev_prefix}assets/evangile.css", quote=True)
    return (
        "<!-- SS:HEAD:START -->\n"
        f'<link rel="stylesheet" href="{nav_href}">\n'
        f'<link rel="stylesheet" href="{ev_href}">\n'
        "<!-- SS:HEAD:END -->"
    )


def render_bar_block(
    root_prefix: str,
    include_skip: bool = True,
    skip_target: str = "#contenu",
) -> str:
    r = html.escape(root_prefix, quote=True)
    tgt = html.escape(skip_target, quote=True)
    skip = f'<a class="ss-skip" href="{tgt}">Aller au contenu</a>\n' if include_skip else ""
    return (
        "<!-- SS:BAR:START -->\n"
        f"{skip}"
        '<nav class="ss-bar" aria-label="Navigation du site">\n'
        '  <div class="ss-bar__in">\n'
        f'    <a class="ss-bar__brand" href="{r}index.html" aria-label="Sola Scriptura : accueil du site">\n'
        f'      <img src="{r}CoramDeo/LogoEBC.avif" width="336" height="506" alt="" decoding="async">\n'
        "      <span>Sola Scriptura</span>\n"
        "    </a>\n"
        '    <ul class="ss-bar__links" id="ss-nav-menu" role="list">\n'
        f'      <li><a href="{r}index.html">Accueil</a></li>\n'
        f'      <li><a href="{r}index.html#vision">Vision</a></li>\n'
        f'      <li><a href="{r}index.html#mission">Mission</a></li>\n'
        f'      <li><a href="{r}index.html#peregrination">Pérégrination</a></li>\n'
        f'      <li><a href="{r}index.html#coramdeo-nt">NT · Péricopes</a></li>\n'
        f'      <li><a href="{r}index.html#evangile" aria-current="page">NT · Chapitres</a></li>\n'
        "    </ul>\n"
        '    <div class="ss-bar__actions">\n'
        f'      <a class="ss-bar__jump" href="{r}index.html#recherche" data-ss-jump aria-label="Accès rapide aux livres et traités">\n'
        '        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>\n'
        '        <span class="ss-bar__jump-txt">Explorer</span>\n'
        '        <kbd class="ss-bar__kbd" aria-hidden="true">Ctrl+K</kbd>\n'
        "      </a>\n"
        '      <button class="ss-bar__toggle" type="button" aria-expanded="false" aria-controls="ss-nav-menu" aria-label="Ouvrir le menu">\n'
        '        <svg viewBox="0 0 24 24" aria-hidden="true"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>\n'
        "      </button>\n"
        "    </div>\n"
        "  </div>\n"
        "</nav>\n"
        "<!-- SS:BAR:END -->"
    )


def render_crumb_block(
    items: list[tuple[str, str | None]],
    cross_href: str | None = None,
    cross_label: str | None = None,
    indent: str = "",
) -> str:
    li_lines = []
    for label, href in items:
        esc_label = html.escape(label)
        if href is None:
            li_lines.append(f'{indent}      <li><span aria-current="page">{esc_label}</span></li>')
        else:
            esc_href = html.escape(href, quote=True)
            li_lines.append(f'{indent}      <li><a href="{esc_href}">{esc_label}</a></li>')
    cross_line = ""
    if cross_href and cross_label:
        cross_line = (
            f'\n{indent}    <a class="ss-crumb__cross" href="{html.escape(cross_href, quote=True)}">'
            f'<span aria-hidden="true">&#8644;</span> <span>{html.escape(cross_label)}</span></a>'
        )
    return (
        f"{indent}<!-- SS:CRUMB:START -->\n"
        f'{indent}<nav class="ss-crumb" aria-label="Fil d\'Ariane">\n'
        f'{indent}  <div class="ss-crumb__in">\n'
        f'{indent}    <ol class="ss-crumb__list">\n'
        + "\n".join(li_lines)
        + f"\n{indent}    </ol>"
        + cross_line
        + f"\n{indent}  </div>\n"
        f"{indent}</nav>\n"
        f"{indent}<!-- SS:CRUMB:END -->"
    )


def render_pager_block(
    prev_item: tuple[str, str] | None,
    up_item: tuple[str, str, str],
    next_item: tuple[str, str] | None,
) -> str:
    parts = [
        "<!-- SS:PAGER:START -->",
        '<nav class="ss-pager" aria-label="Navigation entre pages">',
        '  <div class="ss-pager__grid">',
    ]
    if prev_item is not None:
        href, title = prev_item
        parts.extend(
            [
                f'    <a class="ss-pager__link ss-pager__link--prev" href="{html.escape(href, quote=True)}">',
                '      <span class="ss-pager__label">&#8592; Précédent</span>',
                f'      <span class="ss-pager__title">{html.escape(title)}</span>',
                "    </a>",
            ]
        )
    up_href, up_label, up_title = up_item
    parts.extend(
        [
            f'    <a class="ss-pager__link ss-pager__link--up" href="{html.escape(up_href, quote=True)}">',
            f'      <span class="ss-pager__label">&#8593; {html.escape(up_label)}</span>',
            f'      <span class="ss-pager__title">{html.escape(up_title)}</span>',
            "    </a>",
        ]
    )
    if next_item is not None:
        href, title = next_item
        parts.extend(
            [
                f'    <a class="ss-pager__link ss-pager__link--next" href="{html.escape(href, quote=True)}">',
                '      <span class="ss-pager__label">Suivant &#8594;</span>',
                f'      <span class="ss-pager__title">{html.escape(title)}</span>',
                "    </a>",
            ]
        )
    parts.extend(
        [
            "  </div>",
            "</nav>",
            "<!-- SS:PAGER:END -->",
        ]
    )
    return "\n".join(parts)


def render_script_block(root_prefix: str, evangile_prefix: str | None = None) -> str:
    ev_prefix = _resolve_evangile_prefix(root_prefix, evangile_prefix)
    nav_src = html.escape(f"{root_prefix}assets/nav.js", quote=True)
    ev_src = html.escape(f"{ev_prefix}assets/evangile.js", quote=True)
    return (
        "<!-- SS:SCRIPT:START -->\n"
        f'<script src="{nav_src}" defer></script>\n'
        f'<script src="{ev_src}" defer></script>\n'
        "<!-- SS:SCRIPT:END -->"
    )


def portal_nav_blocks(book_num: int, root_prefix: str = "../../") -> dict[str, str]:
    """Produit les cinq blocs SS:* pour un portail de livre NT (book_num = 40..66)."""
    book = NT_BY_CD_NUM.get(book_num)
    if book is None:
        return {"head": "", "bar": "", "crumb": "", "pager": "", "script": "", "root_attr": ""}

    rank = book["rank"]
    crumb_items: list[tuple[str, str | None]] = [
        ("Accueil", f"{root_prefix}index.html"),
        ("Évangile", f"{root_prefix}index.html#evangile"),
    ]
    if book["corpus_id"] and book["corpus_label"]:
        crumb_items.append((book["corpus_label"], f"{root_prefix}index.html#{book['corpus_id']}"))
    crumb_items.append((book["name"], None))

    prev_book = NT_BY_RANK.get(rank - 1)
    next_book = NT_BY_RANK.get(rank + 1)
    prev_item = (
        ("../" + quote_segments(book_ev_dir(prev_book), "index.html"), prev_book["name"])
        if prev_book
        else None
    )
    next_item = (
        ("../" + quote_segments(book_ev_dir(next_book), "index.html"), next_book["name"])
        if next_book
        else None
    )
    up_item = (f"{root_prefix}index.html#evangile", "Collection", "Évangile · 27 livres du NT")

    return {
        "root_attr": f' data-ss-root="{html.escape(root_prefix, quote=True)}"',
        "head": render_head_block(root_prefix),
        "bar": render_bar_block(root_prefix, include_skip=True, skip_target="#contenu"),
        "crumb": render_crumb_block(
            crumb_items,
            cross_href=cross_href_coram_deo(book, root_prefix),
            cross_label="Péricopes · Coram Deo",
            indent="  ",
        ),
        "pager": render_pager_block(prev_item, up_item, next_item),
        "script": render_script_block(root_prefix),
    }


def _replace_or_insert_block(
    text: str,
    marker: str,
    block: str,
    insert_fn: Callable[[str, str], str],
) -> str:
    pat = re.compile(
        rf"[ \t]*<!-- SS:{marker}:START -->.*?<!-- SS:{marker}:END -->",
        re.S,
    )
    if pat.search(text):
        return pat.sub(lambda _m: block, text, count=1)
    return insert_fn(text, block)


def _strip_outside_marker(text: str, marker: str, pattern: re.Pattern[str]) -> str:
    """Supprime les occurrences correspondant à pattern en dehors d'un bloc SS:<marker>."""
    blk_pat = re.compile(
        rf"([ \t]*<!-- SS:{marker}:START -->.*?<!-- SS:{marker}:END -->)",
        re.S,
    )
    parts = blk_pat.split(text)
    for i in range(0, len(parts), 2):
        parts[i] = pattern.sub("", parts[i])
    return "".join(parts)


_DUP_CSS_RE = re.compile(
    r'[ \t]*<link\b[^>]*rel=["\']stylesheet["\'][^>]*href=["\'][^"\']*(?:assets/nav\.css|assets/evangile\.css)["\'][^>]*>\n?',
    re.I,
)
_DUP_JS_RE = re.compile(
    r'[ \t]*<script\b[^>]*src=["\'][^"\']*(?:assets/nav\.js|assets/evangile\.js)["\'][^>]*></script>\n?',
    re.I,
)
_DUP_SKIP_RE = re.compile(
    r'[ \t]*<a\b[^>]*class=["\'](?:ss-skip|evitement)["\'][^>]*>.*?</a>\n?',
    re.I | re.S,
)


def _ensure_meta_tags(text: str) -> str:
    """Garantit color-scheme='dark light' et text-scale='scale' dans <head> sans duplication."""
    for meta_name, meta_tag in (
        ("color-scheme", '<meta name="color-scheme" content="dark light">'),
        ("text-scale", '<meta name="text-scale" content="scale">'),
    ):
        existing_re = re.compile(
            rf'<meta\b[^>]*name=["\']{meta_name}["\'][^>]*>',
            re.I,
        )
        if existing_re.search(text):
            if meta_name == "color-scheme":
                text = existing_re.sub(meta_tag, text, count=1)
            continue
        out, n = re.subn(
            r'(<meta\b[^>]*name=["\']viewport["\'][^>]*>\n)',
            lambda m, tag=meta_tag: f"{m.group(1)}{tag}\n",
            text,
            count=1,
            flags=re.I,
        )
        if n == 1:
            text = out
        else:
            text = re.sub(
                r"</head>",
                lambda _m, tag=meta_tag: f"{tag}\n</head>",
                text,
                count=1,
                flags=re.I,
            )
    return text


def _set_html_root_attr(text: str, root_prefix: str) -> str:
    def _repl(m: re.Match[str]) -> str:
        attrs = m.group(1)
        if re.search(r'\bdata-ss-root="[^"]*"', attrs):
            attrs = re.sub(r'\bdata-ss-root="[^"]*"', f'data-ss-root="{root_prefix}"', attrs)
        else:
            attrs = f'{attrs} data-ss-root="{root_prefix}"'
        return f"<html{attrs}>"

    out, n = re.subn(r"<html([^>]*)>", _repl, text, count=1, flags=re.I)
    if n != 1:
        raise ValueError("Balise <html> introuvable")
    return out


def inject_portal(html_text: str, book: dict[str, Any]) -> str:
    """Injecte de façon idempotente la navigation unifiée dans un portail <Livre>/index.html (sortie LF)."""
    text = html_text.replace("\r\n", "\n").replace("\r", "\n")

    blocks = portal_nav_blocks(book["cd_num"], root_prefix="../../")
    text = _set_html_root_attr(text, "../../")
    text = _ensure_meta_tags(text)

    # 1. HEAD (juste avant </head>, sans dupliquer nav.css / evangile.css)
    text = _strip_outside_marker(text, "HEAD", _DUP_CSS_RE)

    def insert_head(s: str, blk: str) -> str:
        out, n = re.subn(r"</head>", lambda _m: f"{blk}\n</head>", s, count=1, flags=re.I)
        if n != 1:
            raise ValueError("Balise </head> introuvable dans portail")
        return out

    text = _replace_or_insert_block(text, "HEAD", blocks["head"], insert_head)

    # 2. BAR (un seul skip-link .ss-skip vers #contenu, juste après <body>)
    text = _strip_outside_marker(text, "BAR", _DUP_SKIP_RE)

    def insert_bar(s: str, blk: str) -> str:
        out, n = re.subn(
            r"(<body[^>]*>\n)",
            lambda m: f"{m.group(1)}{blk}\n",
            s,
            count=1,
            flags=re.I,
        )
        if n != 1:
            raise ValueError("Balise <body> introuvable dans portail")
        return out

    text = _replace_or_insert_block(text, "BAR", blocks["bar"], insert_bar)

    # 3. CRUMB (remplace <nav class="fil">...</nav> ou insère dans <header class="tete"> / avant <main>)
    def insert_crumb(s: str, blk: str) -> str:
        out, n = re.subn(
            r'[ \t]*<nav class="fil"[^>]*>.*?</nav>',
            lambda _m: blk,
            s,
            count=1,
            flags=re.S,
        )
        if n == 1:
            return out
        out, n = re.subn(
            r'(<header class="tete"[^>]*>\n)',
            lambda m: f"{m.group(1)}{blk}\n",
            s,
            count=1,
        )
        if n == 1:
            return out
        out, n = re.subn(
            r"(<main\b)",
            lambda m: f"{blk}\n\n{m.group(1)}",
            s,
            count=1,
            flags=re.I,
        )
        if n != 1:
            raise ValueError('En-tête <header class="tete"> ou <main> introuvable dans portail')
        return out

    text = _replace_or_insert_block(text, "CRUMB", blocks["crumb"], insert_crumb)

    # 4. PAGER (avant <footer)
    def insert_pager(s: str, blk: str) -> str:
        out, n = re.subn(
            r"(</main>\n)(\n*<footer\b)",
            lambda m: f"{m.group(1)}\n{blk}\n{m.group(2)}",
            s,
            count=1,
            flags=re.I,
        )
        if n == 1:
            return out
        out, n = re.subn(
            r"(<footer\b)",
            lambda m: f"{blk}\n\n{m.group(1)}",
            s,
            count=1,
            flags=re.I,
        )
        if n != 1:
            raise ValueError("Balise <footer> introuvable dans portail")
        return out

    text = _replace_or_insert_block(text, "PAGER", blocks["pager"], insert_pager)

    # 5. SCRIPT (juste avant </body>, sans dupliquer nav.js / evangile.js)
    text = _strip_outside_marker(text, "SCRIPT", _DUP_JS_RE)

    def insert_script(s: str, blk: str) -> str:
        out, n = re.subn(r"</body>", lambda _m: f"{blk}\n</body>", s, count=1, flags=re.I)
        if n != 1:
            raise ValueError("Balise </body> introuvable dans portail")
        return out

    text = _replace_or_insert_block(text, "SCRIPT", blocks["script"], insert_script)

    return text.replace("\u2014", "-")


def inject_leaf(
    html_text: str,
    book: dict[str, Any],
    chapter_num: int | None,
    prev_item: tuple[str, str] | None,
    next_item: tuple[str, str] | None,
) -> str:
    """Injecte de façon idempotente la navigation unifiée dans une feuille Recherche-MacArthur-*.html (sortie LF)."""
    text = html_text.replace("\r\n", "\n").replace("\r", "\n")

    root_prefix = "../../../"
    text = _set_html_root_attr(text, root_prefix)
    text = _ensure_meta_tags(text)

    # 1. HEAD (juste avant </head>, sans dupliquer nav.css / evangile.css)
    head_blk = render_head_block(root_prefix)
    text = _strip_outside_marker(text, "HEAD", _DUP_CSS_RE)

    def insert_head(s: str, blk: str) -> str:
        out, n = re.subn(r"</head>", lambda _m: f"{blk}\n</head>", s, count=1, flags=re.I)
        if n != 1:
            raise ValueError("Balise </head> introuvable dans feuille")
        return out

    text = _replace_or_insert_block(text, "HEAD", head_blk, insert_head)

    # 2. BAR (juste après <body>, un seul skip-link .ss-skip vers #contenu)
    bar_blk = render_bar_block(root_prefix, include_skip=True, skip_target="#contenu")
    text = _strip_outside_marker(text, "BAR", _DUP_SKIP_RE)

    def insert_bar(s: str, blk: str) -> str:
        out, n = re.subn(
            r"(<body[^>]*>\n)",
            lambda m: f"{m.group(1)}{blk}\n",
            s,
            count=1,
            flags=re.I,
        )
        if n != 1:
            raise ValueError("Balise <body> introuvable dans feuille")
        return out

    text = _replace_or_insert_block(text, "BAR", bar_blk, insert_bar)

    # 3. CRUMB (juste avant <div class="ev-shell"> ou <main>)
    range_suffix = book_range_suffix(book)
    if chapter_num is None:
        current_label = f"Sommaire ({book['name']} {range_suffix})"
    else:
        current_label = f"Chapitre {chapter_num}"

    crumb_items: list[tuple[str, str | None]] = [
        ("Accueil", f"{root_prefix}index.html"),
        ("Évangile", f"{root_prefix}index.html#evangile"),
        (book["name"], "../index.html"),
        (current_label, None),
    ]
    crumb_blk = render_crumb_block(
        crumb_items,
        cross_href=cross_href_coram_deo(book, root_prefix),
        cross_label=f"{book['name']} · Péricopes (Coram Deo)",
        indent="",
    )

    def insert_crumb(s: str, blk: str) -> str:
        out, n = re.subn(
            r'(<div\b[^>]*class="ev-shell"[^>]*>)',
            lambda m: f"{blk}\n\n{m.group(1)}",
            s,
            count=1,
            flags=re.I,
        )
        if n == 1:
            return out
        out, n = re.subn(
            r"(<main\b)",
            lambda m: f"{blk}\n\n{m.group(1)}",
            s,
            count=1,
            flags=re.I,
        )
        if n != 1:
            raise ValueError("Conteneur .ev-shell ou <main> introuvable dans feuille")
        return out

    text = _replace_or_insert_block(text, "CRUMB", crumb_blk, insert_crumb)

    # 4. PAGER (juste avant <footer)
    up_item = ("../index.html", "Sommaire", f"{book['name']} · Portail de l'étude")
    pager_blk = render_pager_block(prev_item, up_item, next_item)

    def insert_pager(s: str, blk: str) -> str:
        out, n = re.subn(
            r"(<footer\b)",
            lambda m: f"{blk}\n\n{m.group(1)}",
            s,
            count=1,
            flags=re.I,
        )
        if n != 1:
            raise ValueError("Balise <footer> introuvable dans feuille")
        return out

    text = _replace_or_insert_block(text, "PAGER", pager_blk, insert_pager)

    # 5. SCRIPT (juste avant </body>, sans dupliquer nav.js / evangile.js)
    script_blk = render_script_block(root_prefix)
    text = _strip_outside_marker(text, "SCRIPT", _DUP_JS_RE)

    def insert_script(s: str, blk: str) -> str:
        out, n = re.subn(r"</body>", lambda _m: f"{blk}\n</body>", s, count=1, flags=re.I)
        if n != 1:
            raise ValueError("Balise </body> introuvable dans feuille")
        return out

    text = _replace_or_insert_block(text, "SCRIPT", script_blk, insert_script)

    return text.replace("\u2014", "-")


def process_evangile(
    evangile_dir: Path,
    dry_run: bool = False,
    leaves_only: bool = False,
    portals_only: bool = False,
    book_filter: str = "",
) -> dict[str, int]:
    """Met à jour de façon idempotente les 314 fichiers HTML sous Evangile/ (ou un livre ciblé)."""
    stats = {"portals": 0, "sommaires": 0, "chapters": 0, "changed": 0}
    books = (
        [evangile_common.resolve_nt_book(book_filter)]
        if book_filter.strip()
        else list(NT_BOOKS)
    )

    for book in books:
        bdir = evangile_dir / book_ev_dir(book)
        if not bdir.is_dir():
            raise FileNotFoundError(f"Dossier de livre introuvable : {bdir}")

        slug = book["slug"]
        n_chapters = book["chapters"]
        pad = 3 if n_chapters >= 100 else 2
        range_suffix = book_range_suffix(book)
        next_book = NT_BY_RANK.get(book["rank"] + 1)

        # 1. Portail index.html
        if not leaves_only:
            portal_path = bdir / "index.html"
            if not portal_path.is_file():
                raise FileNotFoundError(f"Portail introuvable : {portal_path}")
            raw_portal = portal_path.read_text(encoding="utf-8", newline="")
            new_portal = inject_portal(raw_portal, book)
            stats["portals"] += 1
            if new_portal != raw_portal:
                stats["changed"] += 1
                if not dry_run:
                    evangile_common.atomic_write_text(portal_path, new_portal)

        if portals_only:
            continue

        # Pré-lecture des titres de chapitres pour des libellés de pager explicites
        ch_paths: dict[int, Path] = {}
        ch_rel_from_sibling: dict[int, str] = {}
        ch_titles: dict[int, str] = {}
        for ch in range(1, n_chapters + 1):
            ch_dir_name = f"{ch:0{pad}d}-{slug}-{ch}"
            ch_file_name = f"Recherche-MacArthur-{slug}-{ch}.html"
            ch_path = bdir / ch_dir_name / ch_file_name
            if not ch_path.exists():
                raise FileNotFoundError(f"Feuille chapitre introuvable : {ch_path}")
            ch_paths[ch] = ch_path
            ch_rel_from_sibling[ch] = f"../{ch_dir_name}/{ch_file_name}"
            hero_t = extract_hero_title(ch_path.read_text(encoding="utf-8", newline=""))
            short_t = shorten_title(hero_t) if hero_t else ""
            ch_titles[ch] = f"{book['name']} {ch} · {short_t}" if short_t else f"{book['name']} {ch}"

        # 2. Sommaire
        som_file_name = f"Recherche-MacArthur-{slug}-{range_suffix}.html"
        som_path = bdir / "Sommaire" / som_file_name
        if not som_path.exists():
            raise FileNotFoundError(f"Feuille sommaire introuvable : {som_path}")
        som_rel_from_sibling = f"../Sommaire/{som_file_name}"
        som_label = f"Sommaire · {book['name']} {range_suffix}"

        raw_som = som_path.read_text(encoding="utf-8", newline="")
        new_som = inject_leaf(
            raw_som,
            book=book,
            chapter_num=None,
            prev_item=None,
            next_item=(ch_rel_from_sibling[1], ch_titles[1]),
        )
        stats["sommaires"] += 1
        if new_som != raw_som:
            stats["changed"] += 1
            if not dry_run:
                evangile_common.atomic_write_text(som_path, new_som)

        # 3. Chapitres 1..N
        for ch in range(1, n_chapters + 1):
            if ch == 1:
                prev_item: tuple[str, str] | None = (som_rel_from_sibling, som_label)
            else:
                prev_item = (ch_rel_from_sibling[ch - 1], ch_titles[ch - 1])

            if ch < n_chapters:
                next_item: tuple[str, str] | None = (ch_rel_from_sibling[ch + 1], ch_titles[ch + 1])
            elif next_book is not None:
                next_href = "../../" + quote_segments(book_ev_dir(next_book), "index.html")
                next_item = (next_href, f"Livre suivant : {next_book['name']}")
            else:
                next_item = None

            ch_path = ch_paths[ch]
            raw_ch = ch_path.read_text(encoding="utf-8", newline="")
            new_ch = inject_leaf(
                raw_ch,
                book=book,
                chapter_num=ch,
                prev_item=prev_item,
                next_item=next_item,
            )
            stats["chapters"] += 1
            if new_ch != raw_ch:
                stats["changed"] += 1
                if not dry_run:
                    evangile_common.atomic_write_text(ch_path, new_ch)

    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Injecte la navigation unifiée Sola Scriptura dans les 314 HTML d'Evangile/."
    )
    parser.add_argument(
        "--evangile-dir",
        default=str(Path(__file__).resolve().parents[4]),
        help="Chemin du dossier Evangile/ (défaut : détecté depuis ce script).",
    )
    parser.add_argument(
        "--book",
        default="",
        help="Filtrer sur un seul livre (nom, slug, rang 1-27 ou numéro 40-66).",
    )
    parser.add_argument("--dry-run", action="store_true", help="Analyse sans écrire sur disque.")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "--leaves-only",
        action="store_true",
        help="Traite uniquement les 287 feuilles (27 sommaires + 260 chapitres), sans toucher aux 27 portails.",
    )
    scope.add_argument(
        "--portals-only",
        action="store_true",
        help="Traite uniquement les 27 portails de livres, sans toucher aux 287 feuilles.",
    )
    args = parser.parse_args(argv)

    ev_dir = Path(args.evangile_dir).resolve()
    try:
        stats = process_evangile(
            ev_dir,
            dry_run=args.dry_run,
            leaves_only=args.leaves_only,
            portals_only=args.portals_only,
            book_filter=args.book,
        )
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    total = stats["portals"] + stats["sommaires"] + stats["chapters"]
    mode = "[dry-run] " if args.dry_run else ""
    print(
        f"{mode}Termine : {total} HTML traites "
        f"({stats['portals']} portails, {stats['sommaires']} sommaires, {stats['chapters']} chapitres), "
        f"{stats['changed']} modifies."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
