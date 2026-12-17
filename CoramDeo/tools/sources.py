# -*- coding: utf-8 -*-
"""Sources MacArthur d'une péricope : sermons Grace to You (index) et notes de la Bible d'étude.

    python tools/sources.py index <capture.json>      reconstruit tools/gty-index.json
    python tools/sources.py match [dossier ...]       sermons et notes retenus, par péricope
    python tools/sources.py inject [dossier ...]      pose le niveau de source dans le HTML
    python tools/sources.py --selftest

La capture vient de l'archive gty.org par Écriture (https://www.gty.org/sermons/archive?tab=scripture),
dont la page interroge /api/website/sermons-by-field?book=<livre> ; un objet par sermon
(code, date, scripture, title, series). Aucun code de sermon ne s'écrit ailleurs que depuis cet index.

Règle d'appariement : un sermon est retenu si l'un de ses passages chevauche la péricope ; les
sermons au niveau du verset priment, ceux qui portent sur un chapitre entier ou plus ne sont retenus
qu'à défaut ; un sermon sans chapitre (« Matthew ») n'est jamais retenu.
"""
import argparse
import html as html_lib
import json
import os
import re
import sys

if __package__:
    from . import common, pages
else:
    import common
    import pages

INDEX = os.path.join(pages.ROOT, 'tools', 'gty-index.json')
SOURCES = common.sources_dir()
END = 999  # « fin du chapitre »

BOOKS = common.BOOKS
EN_FR = common.EN_FR
SINGLE = common.SINGLE
PSALM_TITLE_SHIFT = {19: 1}  # psaumes du corpus dont la suscription est le verset 1 en NEG


def parse_scripture(s):
    """« Matthew 26:57, 59–61; 1 Corinthians 7:1–7 » -> [(livre, (c, v), (c, v)) ...] ; (livre, None, None) si sans chapitre."""
    refs, book = [], None
    s = s.replace('\xad', '').replace('–', '-').replace('—', '-')
    s = re.sub(r'\s*:\s*', ':', s)
    s = re.sub(r'\s*-\s*', '-', s)
    s = re.sub(r'(\d)[a-d]-[a-d]\b', r'\1', s).replace(' and ', ', ')
    for seg in s.split(';'):
        seg = seg.strip()
        m = re.match(r'^((?:[123] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)?)\s*(.*)$', seg)
        if m:
            book, seg = m.group(1), m.group(2)
        if book is None:
            continue
        if not seg:
            refs.append((book, None, None))
            continue
        ch = 1 if book in SINGLE else None
        for part in seg.split(','):
            part = re.sub(r'(\d)[a-d]\b', r'\1', part.strip())
            part = re.sub(r'^(\d+:\d+) (\d+)$', r'\1-\2', part)
            if m := re.fullmatch(r'(\d+):(\d+)-(\d+):(\d+)', part):
                c, v, c2, v2 = map(int, m.groups())
                refs.append((book, (c, v), (c2, v2)))
                ch = c2
            elif m := re.fullmatch(r'(\d+):(\d+)(?:-(\d+))?', part):
                c, v = int(m.group(1)), int(m.group(2))
                refs.append((book, (c, v), (c, int(m.group(3) or v))))
                ch = c
            elif m := re.fullmatch(r'(\d+)(?:-(\d+))?', part):
                a, b = int(m.group(1)), int(m.group(2) or m.group(1))
                if ch is not None:
                    refs.append((book, (ch, a), (ch, b)))
                else:
                    refs.append((book, (a, 1), (b, END)))
    return refs


def parse_passage(passage):
    """« Genèse 1.3-2.3 » -> ('Genèse', (1, 3), (2, 3))."""
    m = re.fullmatch(r'((?:[123] )?\D+?) (\d+)\.(\d+)[ab]?(?:(?:-| à )(?:(\d+)\.)?(\d+)[ab]?)?', passage.strip())
    if not m:
        raise ValueError(f'passage illisible : {passage!r}')
    c, v = int(m.group(2)), int(m.group(3))
    c2 = int(m.group(4) or c)
    v2 = int(m.group(5) or v)
    return m.group(1), (c, v), (c2, v2)


def overlaps(a1, a2, b1, b2):
    return a1 <= b2 and b1 <= a2


def fr_ref(book, start, end):
    fr = EN_FR.get(book, book)
    if start[0] == end[0]:
        if start[1] == 1 and end[1] == END:
            return f'{fr} {start[0]}'
        return f'{fr} {start[0]}.{start[1]}' + (f'-{end[1]}' if end[1] != start[1] else '')
    if start[1] == 1 and end[1] == END:
        return f'{fr} {start[0]}-{end[0]}'
    return f'{fr} {start[0]}.{start[1]}-{end[0]}.{end[1] if end[1] != END else "fin"}'


def build_index(capture):
    out = []
    for e in capture:
        refs = parse_scripture(e['scripture'])
        out.append({'code': e['code'], 'title': e['title'], 'date': e['date'], 'scripture': e['scripture'],
                    'series': e.get('series', ''),
                    'refs': [[b, *(s or (None, None)), *(t or (None, None))] for b, s, t in refs]})
    return sorted(out, key=lambda x: x['code'])


REF_OVERRIDES = {'63-1': [['2 John', 1, 1, 1, 4]], '63-2': [['2 John', 1, 1, 1, 4]]}


def load_index():
    with open(INDEX, encoding='utf-8') as f:
        index = json.load(f)
    for e in index:
        e['refs'] = REF_OVERRIDES.get(e['code'], e['refs'])
    return index


def book_of(d):
    return BOOKS[os.path.basename(os.path.dirname(d))]


def to_english(en, start, end):
    """La NEG numérote la suscription d'un psaume comme verset 1 ; la numérotation anglaise, non."""
    shift = PSALM_TITLE_SHIFT.get(start[0], 0) if en == 'Psalm' else 0
    return (start[0], max(1, start[1] - shift)), (end[0], max(1, end[1] - shift))


def sermons_for(d, index, passage=None):
    fr, en, _ = book_of(d)
    _, p1, p2 = parse_passage(passage or pages.load(d)['passage'])
    p1, p2 = to_english(en, p1, p2)
    verse_level, chapter_level = [], []
    for e in index:
        hits = [(tuple(r[1:3]), tuple(r[3:5])) for r in e['refs']
                if r[0] == en and r[1] is not None and overlaps(tuple(r[1:3]), tuple(r[3:5]), p1, p2)]
        if not hits:
            continue
        start, end = min(hits)[0], max(h[1] for h in hits)
        broad = all(s[1] == 1 and t[1] == END for s, t in hits)
        shift = PSALM_TITLE_SHIFT.get(start[0], 0) if en == 'Psalm' and not broad else 0
        start, end = (start[0], start[1] + shift), (end[0], end[1] + shift if end[1] != END else END)
        (chapter_level if broad else verse_level).append((start, e['code'], e, fr_ref(en, start, end)))
    chosen = verse_level or chapter_level
    return [{'code': c, 'title': e['title'], 'passage': p, 'url': f'https://www.gty.org/sermons/{c}'}
            for _, c, e, p in sorted(chosen, key=lambda x: (x[0], x[1]))]


def jma_notes(d, passage=None):
    """Amorces des notes de la Bible d'étude qui couvrent la péricope : ['1.1', '1.2', '1.9-10', ...]."""
    folder = os.path.basename(os.path.dirname(d))
    fr, en, abbr = BOOKS[folder]
    path = common.require_sources_path(folder, f'JMA - {folder.split(" - ", 1)[1]}.md')
    with open(path, encoding='utf-8') as f:
        notes = f.read().partition('## Notes verset par verset')[2]
    _, p1, p2 = parse_passage(passage or pages.load(d)['passage'])
    single = en in SINGLE
    found = []
    for m in re.finditer(r'^\*\*(\d+)(?:\.(\d+))?(?:[-–](?:(\d+)\.)?(\d+))?', notes, re.M):
        a, b, c, e = m.groups()
        if single and b is None:
            s, t = (1, int(a)), (1, int(e or a))
        elif b is None:
            continue
        else:
            s = (int(a), int(b))
            t = (int(c or a), int(e or b))
        if overlaps(s, t, p1, p2):
            label = f'{s[0]}.{s[1]}' + ('' if t == s else (f'-{t[1]}' if t[0] == s[0] else f'-{t[0]}.{t[1]}'))
            if label not in found:
                found.append(label)
    return found


def level_html(d, sermons, notes):
    fr, en, abbr = book_of(d)
    passage = html_lib.escape(pages.load(d)['passage'], quote=True)
    abbr_esc = html_lib.escape(abbr, quote=True)
    notes_esc = html_lib.escape(', '.join(notes), quote=True)
    note_txt = (f'notes de <i>La Bible d\'étude MacArthur</i> sur {abbr_esc} {notes_esc}' if notes
                else 'aucune note de <i>La Bible d\'étude MacArthur</i> sur ce passage')
    if sermons:
        lead = f'Niveau 1, sermons Grace to You sur {passage} (tableau ci-dessous) ; {note_txt}.'
    elif notes:
        lead = f'Niveau 3, {note_txt}. Aucun sermon Grace to You n\'expose {passage}.'
    else:
        lead = f'Niveau ∅, aucune exposition de John MacArthur trouvée sur {passage}.'
    out = [f'    <p class="lead"><b>Niveau de source :</b> {lead}</p>']
    if sermons:
        out += ['    <div class="table-wrap">', '      <table class="mots">', '        <thead>',
                '          <tr><th scope="col">Code</th><th scope="col">Sermon</th><th scope="col">Passage</th></tr>',
                '        </thead>', '        <tbody>']
        for s in sermons:
            code = html_lib.escape(str(s['code']), quote=True)
            url = html_lib.escape(str(s['url']), quote=True)
            title = html_lib.escape(str(s['title']), quote=True)
            p_txt = html_lib.escape(str(s['passage']), quote=True)
            out += ['          <tr>', f'            <th scope="row"><span class="mot-fr">{code}</span></th>',
                    f'            <td><a href="{url}" lang="en" target="_blank" rel="noopener">{title}</a></td>',
                    f'            <td>{p_txt}</td>', '          </tr>']
        out += ['        </tbody>', '      </table>', '    </div>']
    return '\n'.join(out) + '\n'


def _strip_leading_table_wrap(rest):
    """Retire un éventuel `<div class="table-wrap">...</div>` équilibré en tête de `rest`."""
    m = re.match(r'^[ \t]*<div\b[^>]*class="[^"]*\btable-wrap\b[^"]*"[^>]*>', rest)
    if not m:
        return rest
    depth = 1
    pos = m.end()
    for tag_m in re.finditer(r'<(/?)div\b[^>]*>', rest[pos:], re.I):
        depth += -1 if tag_m.group(1) else 1
        if depth == 0:
            end_pos = pos + tag_m.end()
            nl_m = re.match(r'[ \t]*\r?\n?', rest[end_pos:])
            return rest[end_pos + (nl_m.end() if nl_m else 0):]
    return rest


def inject(page_html, block):
    """Remplace (ou pose) le bloc de niveau de source en tête de #commentateurs."""
    m = re.search(r'(<article\b[^>]*\bid="commentateurs"[^>]*>.*?</header>\r?\n)', page_html, re.S)
    if not m:
        raise ValueError('#commentateurs introuvable')
    rest = page_html[m.end():]
    lead_m = re.match(r'^[ \t]*<p class="lead"><b>Niveau de source :</b>.*?</p>[ \t]*\r?\n?', rest, re.S)
    if lead_m:
        rest = _strip_leading_table_wrap(rest[lead_m.end():])
    return page_html[:m.end()] + block + rest


def _selftest():
    assert parse_scripture('Matthew 26:57, 59–61; 1 Corinthians 7:1–7') == [
        ('Matthew', (26, 57), (26, 57)), ('Matthew', (26, 59), (26, 61)), ('1 Corinthians', (7, 1), (7, 7))]
    assert parse_scripture('Jude 14–16') == [('Jude', (1, 14), (1, 16))]
    assert parse_scripture('Romans 9–11') == [('Romans', (9, 1), (11, END))]
    assert parse_scripture('Matthew') == [('Matthew', None, None)]
    assert parse_scripture('Romans 3: 21–31') == [('Romans', (3, 21), (3, 31))]
    assert parse_scripture('1 John 3:11 – 18') == [('1 John', (3, 11), (3, 18))]
    assert parse_scripture('1 Peter 2:13a–b') == [('1 Peter', (2, 13), (2, 13))]
    assert parse_scripture('1 Corinthians 13:4d–5c') == [('1 Corinthians', (13, 4), (13, 5))]
    assert parse_scripture('1 Corinthians 10 and 11') == [('1 Corinthians', (10, 1), (10, END)),
                                                          ('1 Corinthians', (11, 1), (11, END))]
    assert parse_scripture('Genesis 1:26–2:3') == [('Genesis', (1, 26), (2, 3))]
    assert parse_scripture('Matthew 13:3a, 10–17') == [('Matthew', (13, 3), (13, 3)), ('Matthew', (13, 10), (13, 17))]
    assert parse_passage('Genèse 1.3-2.3') == ('Genèse', (1, 3), (2, 3))
    assert parse_passage('Jacques 1.12') == ('Jacques', (1, 12), (1, 12))
    assert parse_passage('Actes 21.37 à 22.21') == ('Actes', (21, 37), (22, 21))
    assert parse_passage('1 Corinthiens 6.1-8') == ('1 Corinthiens', (6, 1), (6, 8))
    assert to_english('Psalm', (19, 8), (19, 15)) == ((19, 7), (19, 14))
    assert to_english('Psalm', (119, 1), (119, 8)) == ((119, 1), (119, 8))
    assert overlaps((1, 1), (1, 12), (1, 12), (1, 20)) and not overlaps((1, 1), (1, 11), (1, 12), (1, 20))
    assert fr_ref('James', (1, 1), (1, END)) == 'Jacques 1'
    sample = '<article class="section" id="commentateurs">\n  <header>h</header>\n  <p class="lead">x</p>'
    b = '    <p class="lead"><b>Niveau de source :</b> Niveau 3, a.</p>\n'
    once = inject(sample, b)
    assert inject(once, b) == once and once.count('Niveau de source') == 1
    nested = (
        '<article class="section" id="commentateurs">\n<header>h</header>\n'
        '<p class="lead"><b>Niveau de source :</b> ancien</p>\n'
        '<div class="table-wrap"><div class="inner">x</div></div>\n<p>suite</p>'
    )
    replaced = inject(nested, b)
    assert 'ancien' not in replaced and 'inner' not in replaced and '<p>suite</p>' in replaced
    print('selftest OK')


def _build_parser():
    p = argparse.ArgumentParser(description='Gestion de l\'index GTY et des niveaux de source MacArthur.')
    p.add_argument('--selftest', action='store_true', help='Exécute les auto-tests.')
    sub = p.add_subparsers(dest='cmd')
    p_idx = sub.add_parser('index', help='Reconstruit tools/gty-index.json depuis une capture JSON.')
    p_idx.add_argument('capture', help='Fichier capture.json issu de gty.org.')
    p_match = sub.add_parser('match', help='Affiche les sermons et notes retenus par péricope.')
    p_match.add_argument('targets', nargs='*', help='Dossiers de péricopes ou livres ciblés.')
    p_inj = sub.add_parser('inject', help='Pose le bloc de niveau de source dans les HTML.')
    p_inj.add_argument('targets', nargs='*', help='Dossiers de péricopes ou livres ciblés.')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.selftest:
        _selftest()
        return 0
    if not args.cmd:
        parser.error('commande requise : index | match | inject (ou --selftest)')
    if args.cmd == 'index':
        with open(args.capture, encoding='utf-8') as f:
            idx = build_index(json.load(f))
        common.atomic_write_json(INDEX, idx, indent=0)
        print(len(idx), 'sermons indexés')
        return 0
    targets = [os.path.abspath(a) for a in args.targets]
    dirs = [d for d in pages.pericope_dirs()
            if not targets or any(d == t or d.startswith(t + os.sep) for t in targets)]
    index = load_index()
    for d in dirs:
        sermons, notes = sermons_for(d, index), jma_notes(d)
        if args.cmd == 'match':
            print(f'{pages.load(d)["passage"]} | {len(sermons)} sermon(s) : '
                  + ', '.join(f'{s["code"]} ({s["passage"]})' for s in sermons) + f' | notes : {", ".join(notes)}')
        elif args.cmd == 'inject':
            p = os.path.join(d, 'index.html')
            with open(p, encoding='utf-8') as f:
                s = f.read()
            new = inject(s, level_html(d, sermons, notes))
            if new != s:
                common.atomic_write_text(p, new)
    return 0


if __name__ == '__main__':
    sys.exit(main())
