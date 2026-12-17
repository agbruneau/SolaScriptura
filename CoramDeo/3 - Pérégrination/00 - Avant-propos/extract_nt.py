# -*- coding: utf-8 -*-
"""
Extraction du Nouveau Testament depuis « NEG - MacArthur.pdf ».

Pour chaque livre du NT, produit deux fichiers dans son dossier :
  - NEG - <Livre>.md : texte biblique NEG (chapitres, péricopes, versets numérotés)
  - JMA - <Livre>.md : notes d'étude MacArthur (intro, plan, notes verset par verset)

Sources protégées, hors dépôt (licence d'usage personnel, non redistribuées) :
le PDF et les fichiers produits vivent dans CORAMDEO_SOURCES
(défaut : %USERPROFILE%\\CoramDeo-sources), sous la même arborescence que le dépôt.

Séparation par police + taille + région (haut texte / bas commentaire) :
  Utopia-Regular 8.5 / capitale 24      -> texte biblique NEG
  Humanist BoldCond ~7.1 (région haut)  -> numéro de verset (NEG)
  Utopia-Semibold 8.0-8.9 inline        -> en-tête de péricope (NEG)
  Humanist Light ~6.7 (bande étroite)   -> renvois marginaux (exclus par défaut)
  Humanist Light ~7.8 (région bas)      -> commentaire MacArthur (JMA)
  Humanist BoldCond ~7.4 (région bas)   -> amorce de note c:v + lemme (JMA)
  Humanist Roman/Bold ~8.8              -> plan + tableaux d'étude (JMA)
"""
import argparse
import importlib.util
import os
import re
import sys

import pymupdf


def _load_common():
    if "coramdeo_tools_common" in sys.modules:
        return sys.modules["coramdeo_tools_common"]
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.normpath(os.path.join(here, "..", "..", "tools", "common.py"))
    spec = importlib.util.spec_from_file_location("coramdeo_tools_common", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["coramdeo_tools_common"] = mod
    spec.loader.exec_module(mod)
    return mod


_common = _load_common()
SOURCES = _common.sources_dir()
PDF_REL = ("00 - Avant-propos", "NEG - MacArthur.pdf")
PDF = os.path.join(SOURCES, *PDF_REL)

# Index de page PyMuPDF du début de l'introduction de chaque livre du NT dans NEG - MacArthur.pdf.
_NT_PDF_PAGES = {
    40: 1374, 41: 1439, 42: 1493, 43: 1560, 44: 1623, 45: 1684, 46: 1724,
    47: 1762, 48: 1791, 49: 1809, 50: 1827, 51: 1841, 52: 1854, 53: 1865,
    54: 1872, 55: 1890, 56: 1901, 57: 1908, 58: 1912, 59: 1945, 60: 1958,
    61: 1973, 62: 1986, 63: 2003, 64: 2007, 65: 2011, 66: 2018,
}

# (num, nom de dossier/livre, page index PyMuPDF du début de l'intro) — noms depuis la table canonique.
BOOKS = [(num, name, _NT_PDF_PAGES[num]) for num, name in _common.NT_BOOKS]
BACK_MATTER = 2057  # 1re page après l'Apocalypse (Table des matières / index)

TOP_MARGIN = 28      # y0 < TOP_MARGIN -> en-tête courant / pagination (rejeté)
KEEP_XREF = False    # inclure les renvois marginaux (False = exclus)

_UNICODE_SPACES = (
    '\u00a0',  # NO-BREAK SPACE
    '\u2002',  # EN SPACE
    '\u2003',  # EM SPACE
    '\u2004',  # THREE-PER-EM SPACE
    '\u2005',  # FOUR-PER-EM SPACE
    '\u2009',  # THIN SPACE
    '\u202f',  # NARROW NO-BREAK SPACE
)


def require_pdf_path():
    """Retourne le chemin vers NEG - MacArthur.pdf ou quitte proprement (code 2)."""
    return _common.require_sources_path(*PDF_REL)


def cat(s):
    """Catégorie brute d'un span selon police + taille (région traitée ailleurs)."""
    f, sz = s['font'], s['size']
    if f.startswith('Utopia'):
        if 'Semibold' in f:
            return 'runhead' if sz > 9.05 else 'header'
        return 'chapnum' if sz >= 16 else 'bible'
    if f.startswith('Humanist'):
        if 'Light' in f:
            return 'commentary' if sz >= 7.3 else 'xref'
        if 'Bold' in f and 'Cond' in f:
            return 'boldcond'        # 7.1 num verset / 7.4 amorce note / 6.6 clé renvoi
        return 'apparatus'           # Roman/Bold ~8.8 : plan, tableaux
    return 'other'                   # ArialMT (filigrane), etc.


def clean(t):
    for ch in _UNICODE_SPACES:
        t = t.replace(ch, ' ')
    t = t.replace('\xad', '')        # soft hyphen résiduel
    t = t.replace('\u2011', '-')     # tiret insécable -> tiret
    return t


def smart_join(acc, frag):
    """Concatène en gérant la césure de fin de ligne.
    \xad (texte biblique) et \u2011 (commentaire) = césure -> ôter le tiret.
    - (U+002D) = vrai trait d'union composé (ex. Jésus-Christ) -> garder, sans espace."""
    if not acc:
        return frag
    a = acc.rstrip()
    f = frag.lstrip()
    if a.endswith('\xad') or a.endswith('\u2011'):  # soft hyphen / U+2011 = césure
        return a[:-1] + f
    if a.endswith('-'):                             # U+002D
        if f[:1].islower():                         # césure (ex. Sal-mon) -> ôter
            return a[:-1] + f
        return a + f                                # composé (Jésus-Christ) / plage (1-17) -> garder
    if acc.endswith(' ') or frag.startswith(' '):
        return acc + frag
    return acc + ' ' + frag


def page_spans(page):
    W = page.rect.width
    divider = W * 0.5
    raw = []
    for b in page.get_text('dict')['blocks']:
        if b.get('type') != 0:
            continue
        for line in b['lines']:
            for s in line['spans']:
                if not s['text'].strip():
                    continue
                y0 = s['bbox'][1]
                if y0 < TOP_MARGIN:
                    continue
                raw.append({'text': s['text'], 'x0': s['bbox'][0], 'y0': y0,
                            'size': s['size'], 'cat': cat(s)})
    cy = min([s['y0'] for s in raw if s['cat'] == 'commentary'], default=1e9)
    for s in raw:
        s['col'] = 0 if s['x0'] < divider else 1
        if s['cat'] == 'boldcond':
            if s['y0'] >= cy:
                s['cat'] = 'comment_ref'
            elif s['size'] < 6.85:
                s['cat'] = 'xref_key'
            else:
                s['cat'] = 'versenum'
    return raw


def vlines(spans):
    """Groupe des spans en lignes visuelles, ordre de lecture (y puis x)."""
    spans = sorted(spans, key=lambda s: (round(s['y0']), s['x0']))
    out, cur, cy = [], [], None
    for s in spans:
        if cy is None or abs(s['y0'] - cy) <= 4:
            cur.append(s)
            if cy is None:
                cy = s['y0']
        else:
            out.append(sorted(cur, key=lambda z: z['x0']))
            cur, cy = [s], s['y0']
    if cur:
        out.append(sorted(cur, key=lambda z: z['x0']))
    return out


def extract_book(doc, start, end):
    first_bible = start
    for p in range(start, end + 1):
        if any(s['cat'] in ('chapnum', 'versenum') and re.fullmatch(r'\d{1,3}', s['text'].strip())
               for s in page_spans(doc[p])):
            first_bible = p
            break

    neg = []
    intro = []
    notes = []
    apparatus = []

    for p in range(start, end + 1):
        spans = page_spans(doc[p])
        if not spans:
            continue

        if p < first_bible:
            for col in (0, 1):
                for vl in vlines([s for s in spans if s['col'] == col and s['cat'] != 'other']):
                    txt = ''.join(z['text'] for z in vl)
                    if not txt.strip():
                        continue
                    is_head = all(z['cat'] in ('header', 'runhead') for z in vl)
                    is_app = any(z['cat'] == 'apparatus' for z in vl)
                    intro.append(('H' if is_head else ('A' if is_app else 'P'), txt))
            continue

        for col in (0, 1):
            colspans = [s for s in spans if s['col'] == col]

            bible = [s for s in colspans if s['cat'] in ('bible', 'chapnum', 'header', 'versenum')]
            for vl in vlines(bible):
                cats = {z['cat'] for z in vl}
                for z in vl:
                    if z['cat'] == 'chapnum' and re.fullmatch(r'\d{1,3}', z['text'].strip()):
                        neg.append({'t': 'chap', 'n': z['text'].strip()})
                if cats == {'header'} or cats == {'header', 'chapnum'}:
                    t = ''.join(z['text'] for z in vl if z['cat'] == 'header')
                    if t.strip():
                        neg.append({'t': 'head', 'text': t})
                    continue
                buf = ''
                for z in vl:
                    if z['cat'] == 'chapnum':
                        continue
                    if z['cat'] == 'versenum' and re.fullmatch(r'\d{1,3}(-\d{1,3})?', z['text'].strip()):
                        if buf.strip():
                            neg.append({'t': 'text', 'text': buf})
                            buf = ''
                        neg.append({'t': 'verse', 'n': z['text'].strip()})
                    else:
                        buf += z['text']
                if buf.strip():
                    neg.append({'t': 'text', 'text': buf})

            comm = [s for s in colspans if s['cat'] in ('comment_ref', 'commentary')]
            for vl in vlines(comm):
                for z in vl:
                    kind = 'ref' if z['cat'] == 'comment_ref' else 'note'
                    notes.append((kind, z['text']))

            for vl in vlines([s for s in colspans if s['cat'] == 'apparatus']):
                apparatus.append(''.join(z['text'] for z in vl))

            if KEEP_XREF:
                for vl in vlines([s for s in colspans if s['cat'] in ('xref', 'xref_key')]):
                    apparatus.append('RENVOI ' + ''.join(z['text'] for z in vl))

    return neg, intro, notes, apparatus


def fmt_ref(t):
    """Normalise « 1: 1 » -> « 1.1 » dans une amorce de note."""
    t = clean(t)
    t = re.sub(r'(\d)\s*:\s*(\d)', r'\1.\2', t)
    return t


MARKER = re.compile(r'^(\d{1,2}\.|[A-Z]\.|[IVXLC]+\.)\s')


def render_neg(name, neg):
    out = [f'# NEG - {name}', '',
           '> Texte biblique - Nouvelle Édition de Genève 1979.  '
           'Source : *La Sainte Bible avec commentaires de John MacArthur* (Société Biblique de Genève).',
           '']
    verse = None
    buf = ''
    pend_head = ''

    def flush_verse():
        nonlocal buf
        s = re.sub(r'[ \t]+', ' ', clean(buf)).strip()
        if verse is not None and s:
            out.append(f'**{verse}** {s}')
        buf = ''

    def flush_head():
        nonlocal pend_head
        h = re.sub(r'[ \t]+', ' ', clean(pend_head)).strip()
        if h:
            out.extend(['', f'### {h}', ''])
        pend_head = ''

    for ev in neg:
        if ev['t'] == 'head':
            if not pend_head:
                flush_verse()
            tx = ev['text']
            if pend_head and MARKER.match(clean(tx).strip()):
                flush_head()
                pend_head = tx
            else:
                pend_head = smart_join(pend_head, tx) if pend_head else tx
            continue
        if pend_head:
            flush_head()
        if ev['t'] == 'chap':
            flush_verse()
            out.extend(['', f'## Chapitre {ev["n"]}', ''])
            verse = '1'
            buf = ''
        elif ev['t'] == 'verse':
            if ev['n'] != verse:
                flush_verse()
                verse = ev['n']
        elif ev['t'] == 'text':
            buf = smart_join(buf, ev['text'])
    if pend_head:
        flush_head()
    flush_verse()
    return '\n'.join(out).rstrip() + '\n'


def render_jma(name, intro, notes, apparatus):
    out = [f'# JMA - {name}', '',
           '> Notes d\'étude de *La Sainte Bible avec commentaires de John MacArthur* '
           '(Société Biblique de Genève), texte NEG 1979.', '', '## Introduction', '']

    def finish(parts):
        return re.sub(r'[ \t]+', ' ', clean(smart_reduce(parts))).strip()

    para = []
    for kind, txt in intro:
        if kind == 'H' and 0 < len(txt.strip()) < 55:
            if para:
                out.extend([finish(para), ''])
                para = []
            out.extend([f'### {clean(txt).strip()}', ''])
        else:
            para.append(txt)
    if para:
        out.append(finish(para))

    if apparatus:
        out.extend(['', '## Plan et tableaux', '', finish(apparatus)])

    out.append('')
    out.append('## Notes verset par verset')
    out.append('')
    cur_ref = ''
    cur_body = ''
    blocks = []

    def push():
        if cur_ref or cur_body.strip():
            r = fmt_ref(cur_ref).strip()
            b = re.sub(r'[ \t]+', ' ', clean(cur_body)).strip()
            blocks.append(f'**{r}** {b}'.strip())

    prev = None
    for kind, txt in notes:
        if kind == 'ref':
            if prev == 'note':
                push()
                cur_ref, cur_body = '', ''
            cur_ref = smart_join(cur_ref, txt)
        else:
            cur_body = smart_join(cur_body, txt)
        prev = kind
    push()
    out.append('\n\n'.join(blocks))
    return '\n'.join(out).rstrip() + '\n'


def smart_reduce(lines):
    acc = ''
    for line in lines:
        acc = smart_join(acc, line)
    return acc


def _build_parser():
    p = argparse.ArgumentParser(description='Extrait le Nouveau Testament depuis NEG - MacArthur.pdf.')
    p.add_argument('--debug', type=int, metavar='PAGE', help='Affiche les spans classés d\'une page PDF.')
    p.add_argument('book', nargs='?', help='Numéro (40..66) ou nom du livre à extraire (défaut : tout le NT).')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    pdf_path = require_pdf_path()
    sources_root = _common.sources_dir()

    with pymupdf.open(pdf_path) as doc:
        if args.debug is not None:
            for s in sorted(page_spans(doc[args.debug]), key=lambda z: (z['col'], round(z['y0']), z['x0'])):
                print(f"col{s['col']} y={s['y0']:5.0f} x={s['x0']:4.0f} sz={s['size']:4.1f} "
                      f"{s['cat']:11s}| {clean(s['text'])[:52]}")
            return 0

        targets = BOOKS
        if args.book:
            targets = [b for b in BOOKS if b[1] == args.book or str(b[0]) == args.book]
            if not targets:
                print(f'Erreur : livre introuvable : {args.book!r}', file=sys.stderr)
                return 2

        for num, name, start in targets:
            idx = next(k for k, b in enumerate(BOOKS) if b[0] == num)
            end = (BOOKS[idx + 1][2] - 1) if idx + 1 < len(BOOKS) else BACK_MATTER - 1
            neg, intro, notes, apparatus = extract_book(doc, start, end)
            d = os.path.join(sources_root, f'{num} - {name}')
            _common.atomic_write_text(os.path.join(d, f'NEG - {name}.md'), render_neg(name, neg))
            _common.atomic_write_text(os.path.join(d, f'JMA - {name}.md'), render_jma(name, intro, notes, apparatus))
            nverse = sum(1 for e in neg if e['t'] == 'verse')
            print(f'{num} - {name}: p.{start}-{end} | {nverse} versets, '
                  f'{len(notes)} frag. notes, {len(intro)} l. intro, {len(apparatus)} l. plan')
    return 0


if __name__ == '__main__':
    sys.exit(main())
