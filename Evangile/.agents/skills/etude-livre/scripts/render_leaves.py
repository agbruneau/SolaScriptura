#!/usr/bin/env python3
"""Générateur HTML autonome des 287 feuilles de recherche d'Evangile/.

Lit les 287 fichiers Recherche-MacArthur-*.json (27 Sommaires + 260 chapitres)
et produit des pages HTML conformes au design system Modern Web Guidance
« Black Dark Orange Brûlée » (body.ev-leaf, evangile.css + evangile.js),
sans aucune dépendance hors du dépôt.

Ne modifie jamais les fichiers .json, .md, .pdf ni les 27 portails index.html.
"""

from __future__ import annotations

import argparse
import html
from html.parser import HTMLParser
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

try:
    from . import evangile_common, nav_evangile
except ImportError:
    import evangile_common
    import nav_evangile


AUTEUR = "André-Guy Bruneau"
VERSIONS = ("S21", "NEG79", "Darby", "LSG", "NBS")
NOTE_VERSIONS = "Le sens vient du lexique; les versions montrent des rendus, non le sens."

MOIS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)
NOMBRES = (
    "Zéro", "Un", "Deux", "Trois", "Quatre", "Cinq",
    "Six", "Sept", "Huit", "Neuf", "Dix",
)

NAV_SECTIONS = evangile_common.NAV_SECTIONS
preposition_de = evangile_common.preposition_de
sermon_code = evangile_common.sermon_code

_INTERTITRE_RE = re.compile(r"<b>([^<]{1,90})</b>")
_ABREVIATION_FINALE_RE = re.compile(r"\b(?:éd|etc|cf|vol|chap|trad|p|v)\.$")

# Classification de langue pour les balises <i>...</i> issues des JSON.
_SEMITIC_CHARS_RE = re.compile(r"[ḥṣšʾʿəṭḍṯḏġḵḇḤṢŠṬāūĕśăŏĀĪŪĔŚᵉ\u0590-\u05FF]")
_HEBREW_CIRCUMFLEX_RE = re.compile(r"[âêîôûÂÊÎÔÛ]")
_HEBREW_CIRCUMFLEX_HINTS_RE = re.compile(
    r"(?:['’ʾʿ]|sh|ts|kh|bh|yhwh|yahweh|hinn[ôō]m|berît|ashrê|pidyôn|rahamîm|"
    r"rabbîm|taznût|kāvôd|malqôsh|yôreh|yehî|kôs|dôr|mûl|sîm|hôy|hêlîl|hêkāl|\bgê\b)",
    re.I,
)
_HEBREW_TERMS = {
    "shekinah", "shékinah", "halakha", "halakhah", "qal", "hiphil", "piel",
    "niphal", "hithpael", "pual", "hophal", "torah", "talmud", "midrash",
    "mishna", "mishnah", "shema", "hosanna", "maranatha", "abba", "talitha",
    "talitha koumi", "talitha koum", "ephphatha", "éphphatha", "corban",
    "qorban", "raca", "gehenna", "shalom", "chesed", "hesed", "goel",
    "targum", "targumim", "pesher", "qumran", "shéol", "sheol", "yahvé",
    "yahweh", "yhwh", "berakhah", "qiddush", "mezuzah", "tefillin", "tzitzit",
    "eloï, eloï, lama sabachthani", "eli, eli, lema sabachthani",
    "adonaï", "el shaddaï", "shaddaï", "gê hinnôm", "gê ben-hinnôm",
    "gê (ben-)hinnom", "gê hinnōm", "gê ben-hinnōm", "yahweh tsebâ'ôth",
    "berît chadashah", "ashrê", "dôr", "kôs", "mûl", "sîm", "hôy",
    "hêkāl", "hêlîl", "pidyôn", "rabbîm", "rahamîm", "taznût", "tsaddîq",
    "tsûr", "yehî 'ôr", "yôreh", "malqôsh", "kāvôd", "kayyôlēdâ", "'ôth",
}
_GREEK_EXPLICIT_TERMS = {
    "iouniân",
}
_LATIN_TERMS = {
    "sola fide", "sola gratia", "sola scriptura", "solus christus",
    "soli deo gloria", "ex nihilo", "imago dei", "fugitivus", "coram deo",
    "simul iustus et peccator", "textus receptus", "terminus technicus",
    "a fortiori", "a priori", "a posteriori", "per se", "in situ", "de facto",
    "de jure", "ad hoc", "prima facie", "sine qua non", "lex talionis",
    "ex opere operato", "status constructus", "pro bono", "passim",
    "sub specie", "sui generis", "ceteris paribus", "via egnatia",
    "pax romana", "romanitas", "paterfamilias", "cursus honorum",
    "senatus consultum", "damnatio memoriae", "casus belli", "modus operandi",
    "verbatim", "ibidem", "mutatis mutandis", "vice versa", "in extenso",
    "sitz im leben", "extra nos", "pro nobis", "in christo", "lex orandi",
    "creatio ex nihilo", "fides quaerens intellectum", "ordo salutis",
    "historia salutis", "pactum salutis", "unio mystica", "communicatio idiomatum",
    "patria potestas", "lectio difficilior", "lectio brevior",
    "servile supplicium", "pro rabirio",
}
_ENGLISH_HINTS_RE = re.compile(
    r"\b(?:MacArthur|Study Bible|Biblical Doctrine|Grace to You|King James|"
    r"New American|Master's|Gospel|Lordship|Kingdom|Materialism|Salvation|"
    r"Christian|Scripture|Church|Harvest|Laborers|Preview|Second Coming|"
    r"Overcoming|Equality|Forgiveness|Freedom|The|of|and|for|with|from|into|"
    r"Part|Book|Commentary|Sermon|Series|Epistle|Letters|Christ's|God's|Paul's|"
    r"What Happens to Christians Who Die)\b"
)
_FRENCH_ACCENTS_RE = re.compile(r"[éèêëàâçùûïîôœæÉÈÊËÀÂÇÙÛÏÎÔŒÆ]")
_FRENCH_WORDS_RE = re.compile(
    r"\b(?:le|la|les|du|des|un|une|et|dans|sur|pour|avec|par|notre|votre|"
    r"sans|contre|selon|histoire|antiquites|homelie|evangile|epitre|lettre|"
    r"decision|interpretation|souvenir|exemple|devant|hommes|dieu|seigneur|"
    r"pourquoi|comment|qui|quoi|quand|mais|foi|amour|joie|assomption|moise|"
    r"abstenir|exige|est-ce)\b",
    re.I,
)
_FRENCH_ONLY_WORDS: frozenset[str] = frozenset({
    "avec", "mais", "foi", "amour", "joie", "quand", "pourquoi", "qui",
    "comment", "quoi", "avant", "comme", "dans", "et", "le", "la", "les",
    "un", "une", "du", "des", "au", "aux", "par", "pour", "sur", "sous",
    "sans", "vers", "chez", "donc", "car", "or", "ni", "si", "est", "sont",
    "soit", "dieu", "christ", "seigneur", "esprit", "homme", "hommes",
    "femme", "femmes", "fils", "maison", "monde", "terre", "ciel", "roi",
    "royaume", "peuple", "vie", "mort", "paix", "loi", "salut", "parole",
    "corps", "sang", "jour", "nuit", "temps", "oui", "non", "rien", "tout",
    "toute", "toutes", "plus", "moins", "bien", "mal", "bon", "bonne",
    "vrai", "vraie", "faux", "saint", "sainte", "saints", "seul", "seule",
    "autre", "autres", "grand", "grande", "petit", "petite", "nouveau",
    "vieux", "faire", "dire", "voir", "savoir", "pouvoir", "vouloir",
    "devoir", "aller", "venir", "prendre", "donner", "aimer", "croire",
    "vivre", "mourir", "suivre", "garder", "porter", "parler", "chercher",
    "trouver", "demander", "recevoir", "rendre", "tenir", "mettre",
    "laisser", "passer", "rester", "celui", "celle", "ceux", "celles",
    "ceci", "cela", "notre", "votre", "leur", "leurs", "mon", "son", "mes",
    "tes", "ses", "vous", "elle", "elles", "ils", "moi", "toi", "lui",
    "eux", "ici", "loin", "encore", "toujours", "jamais", "maintenant",
    "alors", "aussi", "contre", "entre", "selon", "puisque", "parce",
})
_GREEK_MACRONS_RE = re.compile(r"[ēōĒŌ\u0370-\u03FF\u1F00-\u1FFF]")
_GREEK_CLAUSE_HINTS_RE = re.compile(
    r"\b(?:ho|to|tou|ton|hoi|hai|ta|tois|tais|tous|tas|kai|gar|oun|eis|ek|ex|"
    r"dia|pros|kata|meta|para|peri|hypo|hyper|epi|apo|hina|hoti|ouk|ouch|alla|"
    r"pasa|panta|hou|autou|auton|theou|theon|christou|kyriou)\b",
    re.I,
)
_ABBREV_RE = re.compile(r"^(?:LXX|MT|TM|SBLGNT|NA28|NA27|TR|BHS|NEG79|LSG|S21|NBS|GTY|AT|NT)$")
_GREEK_TOKEN_RE = re.compile(r"^[A-Za-zēōĒŌïüÏÜ'’\-.,;:?!…\s/()]+$")


def date_fr(iso: str) -> str:
    a, m, j = (int(x) for x in iso.split("-"))
    return f"{'1er' if j == 1 else j} {MOIS[m - 1]} {a}"


def nombre(n: int) -> str:
    return NOMBRES[n] if 0 <= n < len(NOMBRES) else str(n)


def paras(texte: str | None) -> list[str]:
    return [p.strip() for p in str(texte or "").split("\n\n") if p.strip()]


def liste(data: dict[str, Any], cle: str) -> list[Any]:
    v = data.get(cle)
    return v if isinstance(v, list) else []


def niveau(texte: str | None) -> str:
    m = re.match(r"Niveau ([1-5]|∅)(?!\d)", str(texte or ""))
    return m.group(1) if m else "1"


def intertitre(p: str) -> str | None:
    m = _INTERTITRE_RE.fullmatch(p.strip())
    return m.group(1) if m else None


def _insecables(v: Any) -> Any:
    """Espaces insécables du français (« », :, ;, !, ?) et tirets insécables."""
    if isinstance(v, str):
        v = v.replace("\u2014", "-")
        v = re.sub(r" ([:;!?»])", "\u00a0\\1", v.replace("« ", "«\u00a0"))
        v = re.sub(r"(?<=[A-Z\d])-(?=\d)", "-\u2060", v)
        return re.sub(r"(\d) à (\d)", "\\1\u00a0à\u00a0\\2", v)
    if isinstance(v, list):
        return [_insecables(x) for x in v]
    if isinstance(v, dict):
        return {k: x if k in ("url", "date") else _insecables(x) for k, x in v.items()}
    return v


def _ancre(texte: str) -> str:
    s = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _majuscule(s: str) -> str:
    return s[:1].upper() + s[1:]


def _classify_italic_lang(content: str, greek_context: bool = False) -> str | None:
    """Détermine l'attribut lang pour un fragment <i>...</i> (el, he, la, en ou None=fr)."""
    raw = content.replace("\u00a0", " ").replace("\u2060", "").strip()
    if not raw or _ABBREV_RE.match(raw):
        return None
    low = raw.lower().strip(" .,;:?!«»\"'()")
    if not low:
        return None

    # 1. Hébreu / araméen (diacritiques sémitiques, circonf. sémitiques ou lexique connu)
    if _SEMITIC_CHARS_RE.search(raw) or low in _HEBREW_TERMS:
        return "he"
    if ("ī" in raw or "Ī" in raw) and not _GREEK_MACRONS_RE.search(raw) and not low.startswith(("poieī", "homoī")):
        return "he"
    if _HEBREW_CIRCUMFLEX_RE.search(raw) and _HEBREW_CIRCUMFLEX_HINTS_RE.search(raw):
        return "he"

    # 2. Translittérations grecques explicites portant un circonflexe (ex. Iouniân)
    if low in _GREEK_EXPLICIT_TERMS:
        return "el"

    # 3. Latin connu
    if low in _LATIN_TERMS:
        return "la"

    # 4. Anglais (titres d'ouvrages / expressions anglaises)
    if _ENGLISH_HINTS_RE.search(raw) and not _GREEK_MACRONS_RE.search(raw):
        return "en"

    # 5. Français accentué (y compris ï comme « Assomption de Moïse »)
    if _FRENCH_ACCENTS_RE.search(raw):
        return None

    # 6. Grec explicite (macrons ē/ō ou script grec)
    if _GREEK_MACRONS_RE.search(raw):
        return "el"

    # 7. Mots uniques français non ambigus (avec, mais, foi, amour, Pourquoi?, Qui?, Comment?, joie, quand...)
    if low in _FRENCH_ONLY_WORDS:
        return None

    # 8. Phrases françaises sans accents (ex. titres, questions ou locutions)
    if " " in raw and _FRENCH_WORDS_RE.search(raw) and not greek_context:
        return None

    # 9. Translittérations grecques NT (mots ou expressions latines non françaises)
    if _GREEK_TOKEN_RE.match(raw):
        if greek_context:
            return "el"
        words = raw.split()
        if (len(words) <= 6 or _GREEK_CLAUSE_HINTS_RE.search(raw)) and not raw.isupper():
            return "el"

    return None


class _SafeInlineParser(HTMLParser):
    """Parseur HTML stdlib n'autorisant que les balises équilibrées <i> et <b> sans attributs.

    Toute autre balise (<script>, <img onerror=...>, attributs, commentaires) est neutralisée
    en texte échappé. Les balises <i> (même contenant <b>...</b>) reçoivent leur attribut lang.
    """

    def __init__(self, greek_context: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.greek_context = greek_context
        # Pile de cadres : (tag_ou_None, morceaux_html, morceaux_texte_brut)
        self.stack: list[tuple[str | None, list[str], list[str]]] = [(None, [], [])]

    def _emit_escaped_text(self, raw_text: str) -> None:
        esc = html.escape(raw_text, quote=False)
        self.stack[-1][1].append(esc)
        self.stack[-1][2].append(raw_text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("i", "b") and not attrs:
            self.stack.append((tag, [], []))
            return
        raw = self.get_starttag_text() or f"<{tag}>"
        self._emit_escaped_text(raw)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        raw = self.get_starttag_text() or f"<{tag}/>"
        self._emit_escaped_text(raw)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("i", "b") and len(self.stack) > 1 and self.stack[-1][0] == tag:
            _, inner_html_parts, inner_text_parts = self.stack.pop()
            inner_html = "".join(inner_html_parts)
            inner_plain = "".join(inner_text_parts)
            if tag == "i":
                lang = _classify_italic_lang(inner_plain, greek_context=self.greek_context)
                rendered = f'<i lang="{lang}">{inner_html}</i>' if lang else f"<i>{inner_html}</i>"
            else:
                rendered = f"<b>{inner_html}</b>"
            self.stack[-1][1].append(rendered)
            self.stack[-1][2].append(inner_plain)
            return
        self._emit_escaped_text(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        self._emit_escaped_text(data)

    def handle_comment(self, data: str) -> None:
        self._emit_escaped_text(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        self._emit_escaped_text(f"<!{decl}>")

    def handle_pi(self, data: str) -> None:
        self._emit_escaped_text(f"<?{data}>")

    def result(self) -> str:
        # Toute balise <i>/<b> non refermée est neutralisée en texte échappé.
        while len(self.stack) > 1:
            tag, inner_html_parts, inner_text_parts = self.stack.pop()
            self.stack[-1][1].append(f"&lt;{tag}&gt;{''.join(inner_html_parts)}")
            self.stack[-1][2].append(f"<{tag}>{''.join(inner_text_parts)}")
        return "".join(self.stack[0][1])


def h(s: Any, *, greek_context: bool = False) -> str:
    """Échappe le HTML dangereux et ne conserve que les balises équilibrées <i> et <b>."""
    text = str(s).replace("\u2014", "-")
    parser = _SafeInlineParser(greek_context=greek_context)
    parser.feed(text)
    parser.close()
    return parser.result()


def attr(s: Any) -> str:
    clean = re.sub(r"</?[ib]>", "", str(s)).replace("\u2014", "-")
    return html.escape(clean, quote=True)


def groupes_sources(s: str) -> list[str]:
    """Découpe « sources » sur les « ; » hors parenthèses, crochets et guillemets."""
    text = str(s).strip()
    if not _ABREVIATION_FINALE_RE.search(text):
        text = text.rstrip(". ")
    groupes: list[str] = []
    cour = ""
    prof = 0
    droits = False
    for c in text:
        prof += (c in "(«“‹[") - (c in ")»”›]")
        if c == '"':
            droits = not droits
        if c == ";" and prof <= 0 and not droits and not re.search(r"&#?\w+$", cour):
            groupes.append(cour)
            cour = ""
        else:
            cour += c
    return [g.strip() for g in groupes + [cour] if g.strip()]


def html_corps(
    texte: str,
    *,
    seen_ids: set[str] | None = None,
    greek_context: bool = False,
) -> tuple[str, str, list[tuple[str, str, str]]]:
    """Renvoie (lead_html, body_html, titres) en préservant les ancres #t<k>-<slug>."""
    ps = paras(texte)
    if not ps:
        return "", "", []
    titres: list[tuple[str, str, str]] = []
    out: list[str] = []
    used = seen_ids if seen_ids is not None else set()

    for p in ps[1:]:
        t = intertitre(p)
        if t:
            ref, _, lib = t.rpartition(" · ")
            base_ancre = f"t{len(titres) + 1}-{_ancre(t)}"
            ancre = base_ancre
            suffix = 2
            while ancre in used:
                ancre = f"{base_ancre}-{suffix}"
                suffix += 1
            used.add(ancre)
            titres.append((ancre, ref, lib))
            ref_span = f'<span class="intertitre__ref">{h(ref)}</span>' if ref else ""
            out.append(
                f'<h3 class="intertitre" id="{ancre}">{ref_span}{h(_majuscule(lib))}</h3>'
            )
        else:
            cls = ' class="p-cle"' if p.startswith("<b>") else ""
            out.append(f"<p{cls}>{h(p, greek_context=greek_context)}</p>")

    corps = f'<div class="body">{"".join(out)}</div>' if out else ""
    return f'<p class="lead">{h(ps[0], greek_context=greek_context)}</p>', corps, titres


def html_sommaire(titres: list[tuple[str, str, str]]) -> str:
    if len(titres) < 2:
        return ""
    items = "".join(
        f'<li><a href="#{a}">'
        + (f'<span class="sommaire__ref">{h(r)}</span>' if r else "")
        + f'<span class="sommaire__lib">{h(_majuscule(lib))}</span></a></li>'
        for a, r, lib in titres
    )
    return (
        '<nav class="sommaire" aria-label="Dans cette section">'
        '<p class="sommaire__titre">Dans cette section</p>'
        f"<ol>{items}</ol></nav>"
    )


def html_verse_figure(text: str, ref: str, version: str = "NEG79") -> str:
    """Citation biblique isolée conforme au contrat MWG (#15)."""
    return (
        '<figure class="verse">'
        f'<blockquote><p class="verse__text"><span class="q">«</span>\u00a0{h(text)}\u00a0<span class="q">»</span></p></blockquote>'
        f'<figcaption class="verse__ref">{h(ref)} · {h(version)}</figcaption>'
        "</figure>"
    )


def _strip_book_prefix(ref: str, book_name: str) -> str:
    r = ref.replace("\u00a0", " ").replace("\u2060", "").strip()
    if r.startswith(book_name + " "):
        return r[len(book_name) + 1 :].strip()
    return r


def html_passage_box(verses: list[dict[str, Any]], passage: str, book_name: str) -> str:
    """Lecteur biblique continu repliable (.ev-passage-box) pour #contexte."""
    if not verses:
        return ""

    chapters_seen: set[str] = set()
    single_nums: list[int] = []
    all_single = True
    for v in verses:
        short = _strip_book_prefix(str(v["ref"]), book_name)
        m = re.fullmatch(r"(\d+)\.(\d+)", short)
        if m:
            chapters_seen.add(m.group(1))
            single_nums.append(int(m.group(2)))
        else:
            all_single = False
            cm = re.match(r"(\d+)\.", short)
            if cm:
                chapters_seen.add(cm.group(1))

    is_single_chapter = len(chapters_seen) == 1
    is_consecutive = (
        all_single
        and is_single_chapter
        and len(single_nums) >= 2
        and (
            single_nums == list(range(single_nums[0], single_nums[0] + len(single_nums)))
            or (
                book_name == "Marc"
                and next(iter(chapters_seen)) == "9"
                and single_nums == [n for n in range(1, 52) if n not in (44, 46)]
            )
        )
    )

    n_verses = len(verses)
    if is_consecutive:
        ch = next(iter(chapters_seen))
        heading = f"Texte du passage · {book_name} {ch}.{single_nums[0]}-{single_nums[-1]}"
        meta = f"{n_verses} versets · NEG79"
        default_view = "flow"
    else:
        heading = f"Versets clés · {passage}"
        unit = "verset" if n_verses == 1 else "versets"
        meta = f"{n_verses} {unit} · NEG79"
        default_view = "list"

    open_attr = " open" if n_verses <= 5 else ""
    flow_pressed = "true" if default_view == "flow" else "false"
    list_pressed = "true" if default_view == "list" else "false"

    spans: list[str] = []
    for v in verses:
        short = _strip_book_prefix(str(v["ref"]), book_name)
        if is_consecutive and "." in short:
            vlabel = short.split(".", 1)[1]
        else:
            vlabel = short
        spans.append(
            f'<span class="ev-passage__v">'
            f'<sup class="ev-vnum">{h(vlabel)}</sup>{h(v["text"])}'
            f"</span>"
        )

    return (
        f'<details class="ev-passage-box" data-view="{default_view}"{open_attr}>\n'
        "  <summary>\n"
        f'    <span class="ev-passage-box__ref">{h(heading)}</span>\n'
        f'    <span class="ev-passage-box__meta">{h(meta)}</span>\n'
        "  </summary>\n"
        '  <div class="ev-passage-box__body">\n'
        '    <div class="ev-passage-box__tools" role="group" aria-label="Mode d\'affichage des versets">\n'
        f'      <button class="ev-chip" type="button" data-ev-passage-view="flow" aria-pressed="{flow_pressed}">Lecture continue</button>\n'
        f'      <button class="ev-chip" type="button" data-ev-passage-view="list" aria-pressed="{list_pressed}">Verset par verset</button>\n'
        "    </div>\n"
        '    <div class="ev-passage-box__scroll" tabindex="0" aria-label="Texte biblique du passage">\n'
        f'      <p class="ev-passage__flow">{"".join(spans)}</p>\n'
        "    </div>\n"
        "  </div>\n"
        "</details>"
    )


def html_critique(tc: dict[str, Any]) -> tuple[str, str, str]:
    notes = tc.get("notes") or []
    lead = (
        "Les variantes qui touchent le sens, la leçon que suit la NEG79 et leur portée, "
        "puis les témoins consultés et la numérotation."
        if notes
        else "Aucune variante ne touche l'interprétation, d'après les témoins consultés."
    )
    rubriques = (
        ("Leçons", "readings", "", True),
        ("NEG79", "neg79", "", False),
        ("Portée", "bearing", ' class="rangs__portee"', False),
    )
    variantes = (
        '<h3 class="marge__titre">Variantes</h3>'
        + "".join(
            f'<section class="variante"><h4 class="variante__ref">{h(n["ref"])}</h4><dl class="rangs">'
            + "".join(
                f'<div><dt class="mot__label">{e}</dt><dd{c}>{h(n[k], greek_context=gc)}</dd></div>'
                for e, k, c, gc in rubriques
            )
            + "</dl></section>"
            for n in notes
        )
        if notes
        else ""
    )
    temoins = "".join(f"<li>{h(g)}</li>" for g in groupes_sources(tc["sources"]))
    apparat = (
        f'<h3 class="marge__titre">Témoins consultés</h3><ul class="temoins" role="list">{temoins}</ul>'
        f'<div class="encadre"><h3 class="marge__titre">Numérotation</h3><p>{h(tc["numbering"])}</p></div>'
    )
    return f'<p class="lead">{lead}</p>', variantes, apparat


def html_ref_plan(ref: str) -> str:
    if "<" in str(ref):
        return h(ref)
    mots = re.sub(r"^(\d)\s+", "\\1\u00a0", str(ref).strip()).split(" ")
    return " ".join(f"<span>{h(m)}</span>" for m in mots if m)


def html_plan(structure: list[dict[str, Any]]) -> str:
    items = "".join(
        f'<li><p class="plan__ref">{html_ref_plan(s["ref"])}</p><div class="plan__corps">'
        f'<p class="plan__titre">{h(s["movement"])}</p>'
        f'<p class="plan__marqueur"><span class="mot__label">Marqueur</span> {h(s["marker"], greek_context=True)}</p>'
        f"</div></li>"
        for s in structure
    )
    return f'<h3 class="marge__titre">Plan de la péricope</h3><ol class="plan" role="list">{items}</ol>'


def html_observations(notes: list[dict[str, Any]]) -> str:
    items = "".join(
        f'<div><dt>{h(g["ref"])}</dt><dd>{h(g["observation"], greek_context=True)}</dd></div>'
        for g in notes
    )
    return f'<h3 class="marge__titre">Observations grammaticales</h3><dl class="observations">{items}</dl>'


def html_mots(ws: list[dict[str, Any]]) -> str:
    """Cartes de mots-clés avec .mot__lexique et .mot__lecture séparés (zéro style inline)."""
    index = "".join(f'<a href="#mot-{i}">{h(w["mot"])}</a>' for i, w in enumerate(ws, 1))
    cartes: list[str] = []
    ecarts = False
    for i, w in enumerate(ws, 1):
        tr = w["translations"]
        puces: list[str] = []
        for k in VERSIONS:
            ecart = tr[k].strip().lower() != tr["NEG79"].strip().lower()
            ecarts |= ecart
            cls = ' class="ecart"' if ecart else ""
            puces.append(f"<li{cls}><b>{k}</b> {h(tr[k])}</li>")
        cartes.append(
            f'<article class="mot" id="mot-{i}">'
            f'<header class="mot__tete">'
            f'<h3 class="mot__fr">{h(w["mot"])}</h3>'
            f'<p class="mot__translit" lang="el">{h(w["transliteration"], greek_context=True)}</p>'
            f"</header>"
            f'<p class="mot__sens"><span class="mot__label">Sens littéral</span>{h(w["literal_meaning"])}</p>'
            f'<p class="mot__lexique"><span class="mot__label">Lexique · {h(w["lexicon_source"])}</span>'
            f'{h(w["range_of_meaning"], greek_context=True)}</p>'
            f'<p class="mot__lecture"><span class="mot__label">Lecture retenue</span>'
            f'{h(w["reading"], greek_context=True)}</p>'
            f'<ul class="mot__trad" aria-label="Traductions comparées">{"".join(puces)}</ul>'
            f"</article>"
        )
    legende = (
        '<p class="mots-legende">Traductions comparées : en relief, les versions qui s\'écartent de la NEG79.</p>'
        if ecarts
        else ""
    )
    return (
        f'<p class="lead">{nombre(len(ws))} mots portent le poids théologique du passage. {NOTE_VERSIONS}</p>'
        f'<nav class="mots-index" aria-label="Mots étudiés">{index}</nav>{legende}'
        f'<div class="mots-cartes">{"".join(cartes)}</div>'
    )


def html_sources(data: dict[str, Any], n: str) -> str:
    """Sources de l'exposition : niveau, couverture et tableau responsive des sermons GTY."""
    liens = liste(data, "sermon_links")
    if liens:
        plural = "sermon" if len(liens) == 1 else "sermons"
        resume = f'Sources de l\'exposition : {nombre(len(liens)).lower()} {plural} <span lang="en">Grace to You</span>'
    else:
        resume = "Sources de l'exposition"

    coverage_html = ""
    if data.get("coverage"):
        coverage_html = (
            '<p class="mot__label">Couverture des sources</p>'
            f'<p>{h(data["coverage"])}</p>'
        )

    table_html = ""
    if liens:
        rows = "".join(
            "<tr>"
            f'<th scope="row">{h(sermon_code(lien["url"]))}</th>'
            f'<td data-label="Sermon"><a href="{attr(lien["url"])}" target="_blank" rel="noopener" lang="en">{h(lien["title"])}</a></td>'
            f'<td data-label="Passage">{h(lien.get("passage", ""))}</td>'
            "</tr>"
            for lien in liens
        )
        table_html = (
            '<div class="table-wrap" tabindex="0" role="region" aria-labelledby="cap-sermons-gty">'
            '<table class="ev-table">'
            '<caption id="cap-sermons-gty">Sermons <span lang="en">Grace to You</span></caption>'
            '<thead><tr><th scope="col">Code</th><th scope="col">Sermon</th><th scope="col">Passage</th></tr></thead>'
            f"<tbody>{rows}</tbody>"
            "</table></div>"
        )

    return (
        '<details class="sources">'
        f'<summary><span class="sources__niveau">Niveau {h(n)}</span><span>{resume}</span></summary>'
        '<div class="sources__corps">'
        f'<p>{h(data["source_level"])}</p>'
        f"{coverage_html}"
        f"{table_html}"
        "</div></details>"
    )


def html_liste(items: list[tuple[str, str]], *, greek_context: bool = False) -> str:
    lis = "".join(
        f"<li><b>{h(e)}.</b> {h(t, greek_context=greek_context)}</li>" for e, t in items
    )
    return f'<ul class="points">{lis}</ul>'


def grille(*parts: tuple[str, str], variante: str = "") -> str:
    blocs: list[str] = []
    for role, contenu in parts:
        if not contenu:
            continue
        balise = "aside" if role.startswith("marge") and variante != "apparat" else "div"
        cls = "grille__" + role.split("-")[0]
        blocs.append(f'<{balise} class="{cls}">{contenu}</{balise}>')
    var_cls = f" grille--{variante}" if variante else ""
    return f'<div class="grille{var_cls}">{"".join(blocs)}</div>'


def html_section(
    id_: str,
    num: int,
    kicker: str,
    titre: str,
    ref: str,
    corps: str,
) -> str:
    return (
        f'<article class="section" id="{id_}" tabindex="-1">\n'
        f'  <header class="sec-head">\n'
        f'    <p class="kicker"><span class="sec-num">{num:02d}</span>{kicker}</p>\n'
        f'    <h2 class="sec-title">{titre}</h2>\n'
        f'    <p class="ref">{h(ref)}</p>\n'
        f"  </header>\n"
        f"  {corps}\n"
        f"</article>"
    )


def _themes_volets(t: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    return (
        ("Dans le texte", t["in_text"]),
        ("Ancrage doctrinal", t["doctrine"]),
        ("Révélation progressive", t["progression"]),
        ("Pour votre assemblée", t["implication"]),
    )


def render_chapters_dialog(
    book: dict[str, Any],
    chapter_num: int | None,
    chapter_titles: dict[int, str],
) -> str:
    """Construit #ev-chapters-dialog avec Portail + Sommaire + Chapitres 1..N."""
    bname = book["name"]
    slug = book["slug"]
    n_chapters = book["chapters"]
    pad = 3 if n_chapters >= 100 else 2
    range_suffix = nav_evangile.book_range_suffix(book)
    de_livre = preposition_de(bname)

    items: list[str] = []
    items.append(
        f'<li data-ev-dialog-item data-search="portail accueil plan serie {attr(bname)}">'
        f'<a class="ev-chapters__item" href="../index.html">'
        f'<span class="ev-chapters__num" aria-hidden="true">P</span>'
        f'<span class="ev-chapters__label">Portail · {h(bname)}</span>'
        f"</a></li>"
    )
    som_file = f"Recherche-MacArthur-{slug}-{range_suffix}.html"
    som_href = f"../Sommaire/{som_file}"
    som_cur = ' aria-current="page"' if chapter_num is None else ""
    items.append(
        f'<li data-ev-dialog-item data-search="sommaire livre entier {attr(bname)} {attr(range_suffix)}">'
        f'<a class="ev-chapters__item" href="{attr(som_href)}"{som_cur}>'
        f'<span class="ev-chapters__num" aria-hidden="true">S</span>'
        f'<span class="ev-chapters__label">Sommaire · {h(bname)} {h(range_suffix)}</span>'
        f"</a></li>"
    )
    for ch in range(1, n_chapters + 1):
        ch_dir = f"{ch:0{pad}d}-{slug}-{ch}"
        ch_file = f"Recherche-MacArthur-{slug}-{ch}.html"
        ch_href = f"../{ch_dir}/{ch_file}"
        raw_t = chapter_titles.get(ch, "")
        short_t = nav_evangile.shorten_title(raw_t, max_len=56) if raw_t else ""
        label = f"{bname} {ch} · {short_t}" if short_t else f"{bname} {ch}"
        search_txt = f"{ch} {bname} {ch} {raw_t}"
        cur = ' aria-current="page"' if chapter_num == ch else ""
        items.append(
            f'<li data-ev-dialog-item data-search="{attr(search_txt)}">'
            f'<a class="ev-chapters__item" href="{attr(ch_href)}"{cur}>'
            f'<span class="ev-chapters__num" aria-hidden="true">{ch}</span>'
            f'<span class="ev-chapters__label">{h(label)}</span>'
            f"</a></li>"
        )

    filter_block = ""
    if n_chapters >= 4:
        filter_block = (
            '    <div class="ev-dialog__filter">\n'
            '      <label class="vh" for="ev-chap-filter">Filtrer les chapitres</label>\n'
            '      <input class="ev-dialog__input" id="ev-chap-filter" type="search" '
            'data-ev-dialog-filter placeholder="Filtrer un chapitre ou un titre...">\n'
            "    </div>\n"
        )

    return (
        '<dialog class="ev-dialog" id="ev-chapters-dialog" closedby="any" aria-labelledby="ev-chapters-title">\n'
        '  <div class="ev-dialog__head">\n'
        f'    <h2 class="ev-dialog__title" id="ev-chapters-title">Chapitres {h(de_livre)}{h(bname)}</h2>\n'
        '    <button class="ev-dialog__close" type="button" data-ev-close-dialog aria-label="Fermer">&times;</button>\n'
        "  </div>\n"
        '  <div class="ev-dialog__body">\n'
        f"{filter_block}"
        '    <ul class="ev-chapters" role="list">\n'
        + "\n".join(f"      {it}" for it in items)
        + "\n    </ul>\n"
        "  </div>\n"
        "</dialog>"
    )


def render_leaf_html(
    raw_data: dict[str, Any],
    *,
    book: dict[str, Any],
    chapter_num: int | None,
    stem: str,
    chapter_titles: dict[int, str],
) -> str:
    """Rend une page HTML complète <body class='ev-leaf'> depuis son JSON."""
    data = _insecables(raw_data)
    p = data["passage"]
    date = date_fr(data["date"])
    author = data.get("author") or AUTEUR
    serie = data.get("series")
    n = niveau(data["source_level"])
    bname = book["name"]
    de_livre = preposition_de(bname)

    pdf_name = f"{stem}.pdf"

    seen_ids: set[str] = {
        "contenu", "hero", "rappel", "contexte", "arriere-plan", "texte",
        "structure", "mots-cles", "commentateurs", "excursus", "renvois",
        "themes", "reflexion", "ev-toc-dialog", "ev-toc-dialog-title",
        "ev-chapters-dialog", "ev-chapters-title", "ev-chap-filter",
        "cap-sermons-gty",
    }

    nav_entries: list[tuple[str, str]] = []
    sections_html: list[str] = []
    sec_num = 0

    rappel = data.get("reminder")
    if isinstance(rappel, dict) and rappel.get("text"):
        sec_num += 1
        nav_entries.append(("rappel", "Rappel"))
        r_lead, r_body, _ = html_corps(rappel["summary"], seen_ids=seen_ids)
        r_corps = html_verse_figure(rappel["text"], rappel["ref"]) + r_lead + r_body
        sections_html.append(
            html_section("rappel", sec_num, "Avant d'ouvrir le texte", "Rappel", rappel["ref"], r_corps)
        )

    # 1. Contexte
    sec_num += 1
    nav_entries.append(("contexte", "Contexte"))
    c_lead, c_body, _ = html_corps(data["passage_context"], seen_ids=seen_ids)
    passage_box = html_passage_box(liste(data, "verses"), p, bname)
    sections_html.append(
        html_section("contexte", sec_num, "Le passage", "Contexte du passage", p, c_lead + passage_box + c_body)
    )

    # 2. Arrière-plan
    sec_num += 1
    nav_entries.append(("arriere-plan", "Arrière-plan"))
    a_lead, a_body, _ = html_corps(data["historical_background"], seen_ids=seen_ids)
    det = liste(data, "background_details")
    det_html = ""
    if det:
        det_intro = f"{nombre(len(det))} détails échappent au lecteur moderne."
        det_items = "".join(
            f'<li><b>{h(d["label"].rstrip("."))}.</b> {h(d["text"])}</li>' for d in det
        )
        det_html = f'<h3 class="marge__titre">{h(det_intro)}</h3><ul class="points">{det_items}</ul>'
    sections_html.append(
        html_section("arriere-plan", sec_num, "Monde du texte", "Arrière-plan historique et culturel", p, a_lead + a_body + det_html)
    )

    # 3. État du texte
    sec_num += 1
    nav_entries.append(("texte", "Texte"))
    lead_critique, variantes, apparat = html_critique(data["textual_criticism"])
    texte_corps = grille(("tete", lead_critique), ("texte", variantes), ("marge", apparat), variante="apparat")
    sections_html.append(
        html_section("texte", sec_num, "Établir le texte", "État du texte", p, texte_corps)
    )

    # 4. Structure et grammaire
    sec_num += 1
    nav_entries.append(("structure", "Structure"))
    structure_corps = grille(
        (
            "tete",
            '<p class="lead">Le plan de la péricope, appuyé sur les marqueurs du texte, puis les '
            "observations grammaticales qui portent le sens.</p>",
        ),
        ("texte", html_plan(data["passage_structure"])),
        ("marge", html_observations(data["grammar_notes"])),
        variante="apparat",
    )
    sections_html.append(
        html_section("structure", sec_num, "Lire le texte", "Structure et grammaire", p, structure_corps)
    )

    # 5. Étude des mots-clés
    sec_num += 1
    nav_entries.append(("mots-cles", "Mots-clés"))
    ws = data["word_studies"]
    sections_html.append(
        html_section("mots-cles", sec_num, "Vocabulaire", "Étude des mots-clés", f"{nombre(len(ws))} mots-clés", html_mots(ws))
    )

    # 6. Apports des commentateurs
    sec_num += 1
    nav_entries.append(("commentateurs", "Commentateurs"))
    kicker_comm = {"5": "Cercle Grace / Master's Seminary", "∅": "Lacune déclarée"}.get(n, "Perspective MacArthur")
    cm_lead, cm_body, cm_titres = html_corps(data["commentary_insights"], seen_ids=seen_ids)
    indices_items = [(x["ref"], x["indice"]) for x in data["text_evidence"]]
    appuis = '<h3 class="marge__titre">Indices du texte</h3>' + html_liste(indices_items, greek_context=True)
    comm_corps = cm_lead + html_sommaire(cm_titres) + html_sources(data, n) + cm_body + appuis
    sections_html.append(
        html_section("commentateurs", sec_num, kicker_comm, "Apports des commentateurs", p, comm_corps)
    )

    # Excursus facultatif
    excursus = data.get("excursus")
    if isinstance(excursus, dict) and excursus.get("body"):
        sec_num += 1
        nav_entries.append(("excursus", excursus.get("nav", "Excursus")))
        x_lead, x_body, _ = html_corps(excursus["body"], seen_ids=seen_ids)
        x_corps = (
            html_verse_figure(excursus["text"], excursus["ref"], excursus.get("version", "NEG79"))
            + x_lead
            + x_body
        )
        sections_html.append(
            html_section("excursus", sec_num, h(excursus["kicker"]), h(excursus["title"]), excursus["ref"], x_corps)
        )

    # 7. Renvois et passages parallèles
    sec_num += 1
    nav_entries.append(("renvois", "Parallèles"))
    refs = data["cross_references"]
    renvois_cards = "".join(
        '<article class="renvoi"><div class="renvoi__head">'
        f'<span class="renvoi__ref">{h(r["reference"])}</span>'
        f'<span class="renvoi__tag">{h(r["type"])}</span></div>'
        f'<p class="renvoi__desc">{h(r["connection"])}</p></article>'
        for r in refs
    )
    renvois_corps = (
        f'<p class="lead">{nombre(len(refs))} passages éclairent le texte.</p>'
        f'<div class="renvois">{renvois_cards}</div>'
    )
    sections_html.append(
        html_section("renvois", sec_num, "Échos bibliques", "Renvois et passages parallèles", f"{nombre(len(refs))} passages", renvois_corps)
    )

    # 8. Thèmes théologiques
    sec_num += 1
    nav_entries.append(("themes", "Thèmes"))
    t_list = data["theological_themes"]
    themes_cards = "".join(
        f'<section class="theme"><h3 class="theme__title">{h(t["name"])}</h3><div class="theme__grid">'
        + "".join(
            f'<div class="theme__part{" theme__part--app" if e == "Pour votre assemblée" else ""}">'
            f'<p class="theme__label">{e}</p><p>{h(val)}</p></div>'
            for e, val in _themes_volets(t)
        )
        + "</div></section>"
        for t in t_list
    )
    themes_corps = (
        '<p class="lead">Pour chaque thème, ce que le texte affirme, puis ce qu\'il demande à l\'assemblée.</p>'
        f'<div class="themes">{themes_cards}</div>'
    )
    sections_html.append(
        html_section("themes", sec_num, "Doctrine", "Thèmes théologiques", f"{nombre(len(t_list))} axes", themes_corps)
    )

    # 9. Pistes de réflexion
    sec_num += 1
    nav_entries.append(("reflexion", "Réflexion"))
    qs = data["thinking_prompts"]
    reflexion_corps = (
        '<p class="lead">Non des réponses toutes faites, mais les tensions que la prédication devra tenir.</p>'
        '<ol class="questions">' + "".join(f"<li>{h(q)}</li>" for q in qs) + "</ol>"
    )
    sections_html.append(
        html_section("reflexion", sec_num, "Vers la chaire", "Pistes de réflexion", f"{nombre(len(qs))} questions", reflexion_corps)
    )

    toc_items = "\n".join(
        f'        <li><a class="ev-toc__link" href="#{sec_id}">'
        f'<span class="ev-toc__num">{idx:02d}</span><span>{h(sec_lbl)}</span></a></li>'
        for idx, (sec_id, sec_lbl) in enumerate(nav_entries, 1)
    )
    n_sec = len(nav_entries)

    kv = data["key_verse"]
    meta_parts = ["Recherche exégétique"]
    if serie:
        meta_parts.append(f"Série : {serie}")
    meta_parts.extend([date, author])
    hero_meta = " · ".join(meta_parts)

    footer_lines = [
        f'  <p class="footer__church">{h(author)}</p>',
        f'  <p class="footer__line">Recherche exégétique · {h(p)} · {h(date)}</p>',
    ]
    if serie:
        footer_lines.append(f'  <p class="footer__line">Série «\u00a0{h(serie)}\u00a0»</p>')
    footer_lines.append('  <p class="footer__line">Citations bibliques\u00a0: Nouvelle Édition de Genève 1979 (NEG79)</p>')
    if isinstance(excursus, dict) and excursus.get("version") and excursus["version"] not in ("NEG", "NEG79"):
        footer_lines.append(f'  <p class="footer__line">{h(excursus["ref"])}\u00a0: {h(excursus["version"])}</p>')
    footer_lines.append(f'  <p class="footer__line footer__ia">{html.escape(evangile_common.FOOTER_IA_TEXT)}</p>')
    footer_lines.append(f'  <p class="footer__line">{evangile_common.footer_license_html("../../../LICENSE")}</p>')
    footer_lines.append(
        '  <div class="footer__retour">\n'
        f'    <a class="ev-btn ev-btn--compact" href="{attr(pdf_name)}" target="_blank" rel="noopener">Version PDF\u00a0↗</a>\n'
        f'    <a class="ev-btn ev-btn--compact" href="../index.html">Portail {h(de_livre)}{h(bname)}</a>\n'
        '    <a class="ev-btn ev-btn--compact" href="#hero">Haut de page</a>\n'
        "  </div>"
    )
    footer_lines.append('  <p class="footer__sdg" lang="la">Soli Deo Gloria</p>')

    toc_dialog = (
        '<dialog class="ev-dialog ev-dialog--drawer" id="ev-toc-dialog" closedby="any" aria-labelledby="ev-toc-dialog-title">\n'
        '  <div class="ev-dialog__head">\n'
        '    <h2 class="ev-dialog__title" id="ev-toc-dialog-title">Plan de la recherche</h2>\n'
        '    <button class="ev-dialog__close" type="button" data-ev-close-dialog aria-label="Fermer">&times;</button>\n'
        "  </div>\n"
        '  <div class="ev-dialog__body">\n'
        '    <ul class="ev-toc__list" role="list">\n'
        f"{toc_items}\n"
        "    </ul>\n"
        '    <div class="ev-toc__formats">\n'
        f'      <a class="ev-btn ev-btn--compact" href="{attr(pdf_name)}" target="_blank" rel="noopener">PDF</a>\n'
        "    </div>\n"
        "  </div>\n"
        "</dialog>"
    )
    chapters_dialog = render_chapters_dialog(book, chapter_num, chapter_titles)

    doc_title = f"{p} · {data['title']} · Recherche exégétique"
    doc_desc = f"Recherche exégétique de {p} dans la perspective de John MacArthur : {data['title']}."

    head_block = nav_evangile.render_head_block("../../../")
    script_block = nav_evangile.render_script_block("../../../")

    divider = '<div class="ev-divider" aria-hidden="true"><span>◆</span></div>'
    sections_joined = f"\n{divider}\n".join(sections_html)

    page = f"""<!doctype html>
<html lang="fr" data-ss-root="../../../">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark light">
<meta name="text-scale" content="scale">
<title>{attr(doc_title)}</title>
<meta name="description" content="{attr(doc_desc)}">
<meta name="author" content="{attr(author)}">
{head_block}
</head>
<body class="ev-leaf">
<div class="ev-progress" aria-hidden="true"></div>
<div class="ev-subbar" role="region" aria-label="Navigation de l'étude">
  <div class="ev-subbar__in">
    <a class="ev-subbar__brand" href="#hero">{h(p)}</a>
    <div class="ev-subbar__group">
      <button class="ev-btn ev-btn--compact ev-subbar__toc-btn" type="button" data-ev-open-dialog="ev-toc-dialog">Plan ({n_sec})</button>
      <button class="ev-btn ev-btn--compact" type="button" data-ev-open-dialog="ev-chapters-dialog">Chapitres</button>
      <a class="ev-btn ev-btn--compact" href="{attr(pdf_name)}" target="_blank" rel="noopener">PDF</a>
    </div>
  </div>
</div>

<div class="ev-shell">
  <aside class="ev-toc" aria-label="Plan de la recherche">
    <p class="ev-toc__title">Sections</p>
    <ul class="ev-toc__list" role="list">
{toc_items}
    </ul>
    <div class="ev-toc__formats">
      <a class="ev-btn ev-btn--compact" href="{attr(pdf_name)}" target="_blank" rel="noopener">PDF</a>
    </div>
  </aside>

  <main class="ev-main" id="contenu" tabindex="-1">
    <section class="hero" id="hero">
      <p class="hero__kicker">Recherche · <span class="nw">{h(p)}</span></p>
      <h1 class="hero__title">{h(data["title"])}</h1>
      <p class="hero__verse"><span class="q">«</span>\u00a0{h(kv["text"])}\u00a0<span class="q">»</span></p>
      <p class="hero__ref">{h(kv["ref"])} · NEG79</p>
      <p class="hero__meta">{h(hero_meta)}</p>
      <div class="hero__actions">
        <a class="ev-btn ev-btn--primary ev-btn--compact" href="#contexte">Commencer la lecture</a>
        <a class="ev-btn ev-btn--compact" href="../index.html">Portail {h(de_livre)}{h(bname)}</a>
        <a class="ev-btn ev-btn--compact" href="{attr(pdf_name)}" target="_blank" rel="noopener">Version PDF</a>
      </div>
    </section>

{sections_joined}
  </main>
</div>

<footer class="footer">
{chr(10).join(footer_lines)}
</footer>

{toc_dialog}

{chapters_dialog}

{script_block}
</body>
</html>
"""
    return page.replace("\u2014", "-")


def render_book_leaves(
    evangile_dir: Path,
    book: dict[str, Any],
    *,
    dry_run: bool = False,
) -> dict[str, int]:
    """Régénère le Sommaire et les N chapitres HTML d'un livre depuis leurs JSON."""
    bdir = evangile_dir / nav_evangile.book_ev_dir(book)
    if not bdir.is_dir():
        raise FileNotFoundError(f"Dossier de livre introuvable : {bdir}")

    slug = book["slug"]
    n_chapters = book["chapters"]
    pad = 3 if n_chapters >= 100 else 2
    range_suffix = nav_evangile.book_range_suffix(book)

    ch_records: list[tuple[int, Path, Path, dict[str, Any]]] = []
    chapter_titles: dict[int, str] = {}
    for ch in range(1, n_chapters + 1):
        ch_dir = f"{ch:0{pad}d}-{slug}-{ch}"
        stem = f"Recherche-MacArthur-{slug}-{ch}"
        json_path = bdir / ch_dir / f"{stem}.json"
        html_path = bdir / ch_dir / f"{stem}.html"
        if not json_path.exists():
            raise FileNotFoundError(f"JSON chapitre introuvable : {json_path}")
        data = json.loads(json_path.read_text(encoding="utf-8"))
        chapter_titles[ch] = str(data.get("title", ""))
        ch_records.append((ch, json_path, html_path, data))

    stats = {"sommaires": 0, "chapters": 0, "written": 0}

    som_stem = f"Recherche-MacArthur-{slug}-{range_suffix}"
    som_json = bdir / "Sommaire" / f"{som_stem}.json"
    som_html = bdir / "Sommaire" / f"{som_stem}.html"
    if not som_json.exists():
        raise FileNotFoundError(f"JSON sommaire introuvable : {som_json}")
    som_data = json.loads(som_json.read_text(encoding="utf-8"))
    rendered_som = render_leaf_html(
        som_data,
        book=book,
        chapter_num=None,
        stem=som_stem,
        chapter_titles=chapter_titles,
    )
    stats["sommaires"] += 1
    if not dry_run:
        evangile_common.atomic_write_text(som_html, rendered_som)
        stats["written"] += 1

    for ch, _json_path, html_path, data in ch_records:
        stem = f"Recherche-MacArthur-{slug}-{ch}"
        rendered_ch = render_leaf_html(
            data,
            book=book,
            chapter_num=ch,
            stem=stem,
            chapter_titles=chapter_titles,
        )
        stats["chapters"] += 1
        if not dry_run:
            evangile_common.atomic_write_text(html_path, rendered_ch)
            stats["written"] += 1

    return stats


def render_all_leaves(
    evangile_dir: Path,
    *,
    book_filter: str = "",
    dry_run: bool = False,
    with_nav: bool = True,
) -> dict[str, int]:
    """Régénère les 287 feuilles HTML d'Evangile/ (ou d'un seul livre si book_filter)."""
    totals = {"books": 0, "sommaires": 0, "chapters": 0, "written": 0}
    target_ident = book_filter.strip()

    books_to_run = (
        [evangile_common.resolve_nt_book(target_ident)]
        if target_ident
        else list(nav_evangile.NT_BOOKS)
    )

    for book in books_to_run:
        st = render_book_leaves(evangile_dir, book, dry_run=dry_run)
        totals["books"] += 1
        totals["sommaires"] += st["sommaires"]
        totals["chapters"] += st["chapters"]
        totals["written"] += st["written"]

    if with_nav and not dry_run:
        nav_evangile.process_evangile(
            evangile_dir,
            dry_run=False,
            leaves_only=True,
            book_filter=target_ident,
        )

    return totals


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Génère les 287 feuilles HTML Recherche-MacArthur-*.html d'Evangile/ depuis leurs JSON."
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
    parser.add_argument(
        "--no-nav",
        action="store_true",
        help="Ne pas lancer nav_evangile.py --leaves-only automatiquement après le rendu.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Rendre en mémoire sans écrire sur disque.",
    )
    args = parser.parse_args(argv)

    ev_dir = Path(args.evangile_dir).resolve()
    try:
        stats = render_all_leaves(
            ev_dir,
            book_filter=args.book,
            dry_run=args.dry_run,
            with_nav=not args.no_nav,
        )
    except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    total = stats["sommaires"] + stats["chapters"]
    mode = "[dry-run] " if args.dry_run else ""
    print(
        f"{mode}Terminé : {total} feuilles rendues sur {stats['books']} livre(s) "
        f"({stats['sommaires']} sommaires, {stats['chapters']} chapitres), "
        f"{stats['written']} écrites."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
