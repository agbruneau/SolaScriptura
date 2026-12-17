# -*- coding: utf-8 -*-
"""Lecture des pages de péricope : le HTML est la source canonique (décision D2).

    python tools/pages.py <dossier de péricope>     affiche le JSON extrait
    python tools/pages.py --selftest

Le JSON produit suit la structure du skill sermon-research ; `generate-pdf.py`
en tire le .md et le .pdf. `source_hash` résume ce JSON : il est écrit dans le .md
et dans les métadonnées du .pdf, et check.py le compare pour détecter un dérivé périmé.
"""
import argparse
import glob
import hashlib
import html
from html.parser import HTMLParser
import json
import os
import re
import sys

if __package__:
    from . import common
else:
    import common

ROOT = common.CORAM_ROOT
CORPUS = common.CORPUS
MOIS = {m: i for i, m in enumerate(
    'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(), 1)}

_VOID_TAGS = frozenset({
    'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
    'link', 'meta', 'param', 'source', 'track', 'wbr',
})


class _Node:
    """Nœud DOM minimal construit depuis html.parser (stdlib)."""

    __slots__ = ('tag', 'attrs', 'children', 'classes')

    def __init__(self, tag, attrs=None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children = []
        cls = self.attrs.get('class', '')
        self.classes = frozenset(cls.split()) if cls else frozenset()

    def has_class(self, name):
        return name in self.classes

    def iter_elements(self, tag=None, cls=None, id_=None):
        for child in self.children:
            if isinstance(child, _Node):
                if ((tag is None or child.tag == tag)
                        and (cls is None or cls in child.classes)
                        and (id_ is None or child.attrs.get('id') == id_)):
                    yield child
                yield from child.iter_elements(tag=tag, cls=cls, id_=id_)

    def find_first(self, tag=None, cls=None, id_=None):
        for elem in self.iter_elements(tag=tag, cls=cls, id_=id_):
            return elem
        return None

    def _collect_text(self, parts):
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag == 'br':
                parts.append(' ')
            else:
                child._collect_text(parts)

    def text(self):
        parts = []
        self._collect_text(parts)
        return re.sub(r'[ \t\r\n]+', ' ', ''.join(parts)).strip()


class _DOMBuilder(HTMLParser):
    """Parseur HTML stdlib produisant un arbre de `_Node` indépendant de l'indentation."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node('#document')
        self._stack = [self.root]

    def handle_starttag(self, tag, attrs):
        tag_l = tag.lower()
        attr_map = {k.lower(): ('' if v is None else v) for k, v in attrs}
        node = _Node(tag_l, attr_map)
        self._stack[-1].children.append(node)
        if tag_l not in _VOID_TAGS:
            self._stack.append(node)

    def handle_startendtag(self, tag, attrs):
        tag_l = tag.lower()
        attr_map = {k.lower(): ('' if v is None else v) for k, v in attrs}
        self._stack[-1].children.append(_Node(tag_l, attr_map))

    def handle_endtag(self, tag):
        tag_l = tag.lower()
        for i in range(len(self._stack) - 1, 0, -1):
            if self._stack[i].tag == tag_l:
                del self._stack[i:]
                break

    def handle_data(self, data):
        if data:
            self._stack[-1].children.append(data)


def parse_html(page_html):
    """Parse un document HTML en arbre `_Node` via html.parser."""
    parser = _DOMBuilder()
    parser.feed(page_html)
    parser.close()
    return parser.root


def pericope_dirs():
    """Les 886 dossiers de péricope, triés."""
    return sorted(d for d in glob.glob(os.path.join(CORPUS, '[0-9][0-9] - *', '[0-9]*'))
                  if os.path.isdir(d) and not os.path.basename(d).startswith('00 - '))


def research_md(d):
    found = glob.glob(os.path.join(d, 'Recherche-*.md'))
    if len(found) != 1:
        raise ValueError(f'{d}: {len(found)} fichiers Recherche-*.md')
    return found[0]


def text(fragment):
    """HTML en ligne vers texte brut (espaces insécables conservés)."""
    t = re.sub(r'<br\s*/?>', ' ', fragment)
    t = re.sub(r'<[^>]+>', '', t)
    return re.sub(r'[ \t\r\n]+', ' ', html.unescape(t)).strip()


def _require_node(node, what):
    if node is None:
        raise ValueError(f'élément introuvable : {what}')
    return node


def _section_node(doc, sid):
    return _require_node(doc.find_first(tag='article', cls='section', id_=sid), '#' + sid)


def _source_level_parts(p_node):
    """Si `p_node` est le paragraphe « Niveau de source : », retourne son texte après <b>."""
    if p_node.tag != 'p' or not p_node.has_class('lead'):
        return None
    for idx, child in enumerate(p_node.children):
        if isinstance(child, str):
            if child.strip():
                return None
            continue
        if child.tag == 'b' and child.text() == 'Niveau de source :':
            parts = []
            for rest in p_node.children[idx + 1:]:
                if isinstance(rest, str):
                    parts.append(rest)
                elif rest.tag == 'br':
                    parts.append(' ')
                else:
                    rest._collect_text(parts)
            return re.sub(r'[ \t\r\n]+', ' ', ''.join(parts)).strip()
        return None
    return None


def _prose_node(article):
    """Paragraphes d'une section de prose, dans l'ordre : lead, body, p, points.

    Les versets affichés (div.verses) sont une illustration de mise en page : exclus.
    Le bloc « Niveau de source » et son tableau de sermons sont lus à part.
    """
    paras = []

    def _walk(node):
        for child in node.children:
            if not isinstance(child, _Node):
                continue
            if child.tag == 'header' and child.has_class('sec-head'):
                continue
            if child.tag == 'div' and (child.has_class('verses') or child.has_class('table-wrap')):
                continue
            if _source_level_parts(child) is not None:
                continue
            if (child.tag == 'p' and (not child.classes or child.classes == frozenset({'lead'}))) or child.tag == 'li':
                t = child.text()
                if t:
                    paras.append(t)
                continue
            _walk(child)

    _walk(article)
    return '\n\n'.join(paras)


def _date(meta):
    m = re.search(r'(\d{4}-\d{2}-\d{2})', meta)
    if m:
        return m.group(1)
    m = re.search(r'(\d{1,2}) (\w+) (\d{4})', meta)
    if m and m.group(2) in MOIS:
        return f'{m.group(3)}-{MOIS[m.group(2)]:02d}-{int(m.group(1)):02d}'
    raise ValueError(f'date illisible : {meta!r}')


def _row_has_mot_fr_header(row):
    th = row.find_first(tag='th')
    if th is None or th.attrs.get('scope') != 'row':
        return False
    return th.find_first(tag='span', cls='mot-fr') is not None


def _extract_translations(td_node):
    """Extrait les paires {version: rendu} depuis `<span><b>Version</b> rendu</span>`."""
    translations = {}
    for span in td_node.iter_elements(tag='span'):
        b_idx = None
        for idx, child in enumerate(span.children):
            if isinstance(child, _Node) and child.tag == 'b':
                b_idx = idx
                break
        if b_idx is None:
            continue
        key = span.children[b_idx].text()
        parts = []
        for rest in span.children[b_idx + 1:]:
            if isinstance(rest, str):
                parts.append(rest)
            elif rest.tag == 'br':
                parts.append(' ')
            else:
                rest._collect_text(parts)
        val = re.sub(r'[ \t\r\n]+', ' ', ''.join(parts)).strip()
        translations[key] = val
    return translations


def extract(page_html):
    doc = parse_html(page_html)
    meta_node = _require_node(doc.find_first(tag='p', cls='hero__meta'), 'hero__meta')
    meta = meta_node.text()
    parts = [p.strip() for p in meta.split('·')]
    if len(parts) < 2:
        raise ValueError(f'hero__meta incomplet (attendu « date · pasteur · église ») : {meta!r}')

    kicker_node = _require_node(doc.find_first(tag='p', cls='hero__kicker'), 'hero__kicker')
    kicker = kicker_node.text()
    if not kicker.startswith('Recherche · '):
        raise ValueError(f'hero__kicker sans préfixe « Recherche · » : {kicker!r}')
    passage = kicker[len('Recherche · '):].strip()

    data = {
        'passage': passage,
        'date': _date(meta),
        'pastor_name': parts[-2],
        'church_name': parts[-1],
    }

    comm = _section_node(doc, 'commentateurs')
    for p_node in comm.iter_elements(tag='p', cls='lead'):
        lvl = _source_level_parts(p_node)
        if lvl is not None:
            data['source_level'] = lvl
            break

    links = []
    table_wrap = comm.find_first(tag='div', cls='table-wrap')
    if table_wrap is not None:
        for row in table_wrap.iter_elements(tag='tr'):
            if not _row_has_mot_fr_header(row):
                continue
            cells = [c for c in row.children if isinstance(c, _Node) and c.tag == 'td']
            if len(cells) < 2:
                raise ValueError(f'ligne de sermon incomplète ({len(cells)} cellule(s) td)')
            a_tag = cells[0].find_first(tag='a')
            links.append({
                'title': cells[0].text(),
                'passage': cells[1].text(),
                'url': a_tag.attrs.get('href', '') if a_tag is not None else '',
            })
    if links:
        data['sermon_links'] = links

    data['passage_context'] = _prose_node(_section_node(doc, 'contexte'))
    data['historical_background'] = _prose_node(_section_node(doc, 'arriere-plan'))

    words = []
    for row in _section_node(doc, 'mots-cles').iter_elements(tag='tr'):
        if not _row_has_mot_fr_header(row):
            continue
        tds = [c for c in row.children if isinstance(c, _Node) and c.tag == 'td']
        if len(tds) < 3:
            raise ValueError(f'ligne de mot-clé incomplète ({len(tds)} cellule(s) td)')
        mot_fr = _require_node(row.find_first(tag='span', cls='mot-fr'), 'mot-fr')
        mot_gr = _require_node(row.find_first(tag='span', cls='mot-gr'), 'mot-gr')
        words.append({
            'english': mot_fr.text(),
            'transliteration': mot_gr.text(),
            'literal_meaning': tds[0].text(),
            'range_of_meaning': tds[1].text(),
            'translations': _extract_translations(tds[2]),
        })
    data['word_studies'] = words
    data['commentary_insights'] = _prose_node(comm)

    cross_refs = []
    renvois_sec = _section_node(doc, 'renvois')
    renvoi_cards = list(renvois_sec.iter_elements(cls='renvoi'))
    if renvoi_cards:
        for card in renvoi_cards:
            ref_n = card.find_first(tag='span', cls='renvoi__ref')
            tag_n = card.find_first(tag='span', cls='renvoi__tag')
            desc_n = card.find_first(tag='p', cls='renvoi__desc')
            if ref_n is None or tag_n is None or desc_n is None:
                raise ValueError('carte de renvoi incomplète dans #renvois')
            cross_refs.append({
                'reference': ref_n.text(),
                'connection': desc_n.text(),
                'type': tag_n.text(),
            })
    else:
        refs = list(renvois_sec.iter_elements(tag='span', cls='renvoi__ref'))
        tags = list(renvois_sec.iter_elements(tag='span', cls='renvoi__tag'))
        descs = list(renvois_sec.iter_elements(tag='p', cls='renvoi__desc'))
        if not (len(refs) == len(tags) == len(descs)):
            raise ValueError('éléments #renvois désalignés')
        for ref_n, tag_n, desc_n in zip(refs, tags, descs):
            cross_refs.append({
                'reference': ref_n.text(),
                'connection': desc_n.text(),
                'type': tag_n.text(),
            })
    data['cross_references'] = cross_refs

    themes = []
    for t_node in _section_node(doc, 'themes').iter_elements(tag='section', cls='theme'):
        title_n = _require_node(t_node.find_first(tag='h3', cls='theme__title'), 'theme__title')
        ps = [p for p in t_node.iter_elements(tag='p') if not p.classes]
        if len(ps) < 2:
            raise ValueError(f'thème incomplet ({len(ps)} paragraphe(s)) : {title_n.text()!r}')
        themes.append({
            'name': title_n.text(),
            'in_text': ps[0].text(),
            'implication': ps[1].text(),
        })
    data['theological_themes'] = themes

    questions = _require_node(_section_node(doc, 'reflexion').find_first(tag='ol', cls='questions'), 'questions')
    data['thinking_prompts'] = [li.text() for li in questions.iter_elements(tag='li')]
    data['key_verse'] = _require_node(doc.find_first(tag='p', cls='hero__verse'), 'hero__verse').text()
    return data


def _md_sections(md):
    return {m.group(1): m.group(2).strip() for m in re.finditer(r'^## (.+?)\n(.*?)(?=^## |\Z)', md, re.M | re.S)}


def _md_cell(c):
    return common.md_unescape_cell(c)


def parse_md(md):
    """Recherche au format du générateur (.md) vers JSON : pour les recherches globales, dont le .md est la source."""
    md = md.replace('\r\n', '\n')
    md = re.sub(r'\n<!-- source_hash: \w+ -->\s*$', '\n', md)
    head, _, _ = md.partition('\n---\n')
    lines = head.strip().splitlines()
    if not lines or ' : ' not in lines[0]:
        raise ValueError('en-tête Markdown sans titre « # ... : <passage> »')
    meta = re.findall(r'\*\*(.+?)\*\*', lines[2]) if len(lines) > 2 else []
    data = {
        'passage': lines[0].split(' : ', 1)[1].strip(),
        'date': meta[0] if meta else '',
        'pastor_name': meta[1] if len(meta) > 1 else '',
        'church_name': meta[2] if len(meta) > 2 else '',
    }
    sec = _md_sections(md)
    data['passage_context'] = sec.get('Contexte du passage', '')
    data['historical_background'] = sec.get('Arrière-plan historique et culturel', '')
    words = []
    for row in sec.get('Étude des mots-clés', '').splitlines()[2:]:
        if not row.strip().startswith('|'):
            continue
        c = [_md_cell(x) for x in re.split(r'(?<!\\)\|', row.strip()[1:-1])]
        if len(c) < 5:
            raise ValueError(f'ligne de tableau mots-clés incomplète : {row!r}')
        words.append({
            'english': c[0].strip('*'),
            'transliteration': c[1].strip('_'),
            'literal_meaning': c[2],
            'range_of_meaning': c[3],
            'translations': dict(re.findall(r'_(.+?)_ (.*?)(?= · _|$)', c[4])),
        })
    data['word_studies'] = words
    comm = sec.get('Apports des commentateurs', '')
    m = re.match(r'\*\*Niveau de source\*\*\n\n(.*?)(?:\n\n|$)', comm, re.S)
    if m:
        level = m.group(1).strip()
        if not level.startswith('Non déclaré.'):
            data['source_level'] = level
        comm = comm[m.end():]
    m = re.match(r'\*\*Sermons Grace to You\*\*\n\n((?:\|.*\n?)+)', comm)
    if m:
        links = []
        for row in m.group(1).strip().splitlines()[2:]:
            if not row.strip().startswith('|'):
                continue
            c = [_md_cell(x) for x in re.split(r'(?<!\\)\|', row.strip()[1:-1])]
            if len(c) < 3:
                raise ValueError(f'ligne de tableau sermons incomplète : {row!r}')
            t = re.fullmatch(r'\[(.*)\]\((.*)\)', c[1])
            links.append({'title': t.group(1) if t else c[1], 'passage': c[2], 'url': t.group(2) if t else ''})
        data['sermon_links'] = links
        comm = comm[m.end():]
    data['commentary_insights'] = comm.strip()
    refs = []
    for m in re.finditer(r'^\*\*(.+?)\*\*(?: · _(.+?)_)?\n(?:\n(?!\*\*)(.+?))?(?=\n\n\*\*|\Z)',
                         sec.get('Renvois et passages parallèles', ''), re.M | re.S):
        refs.append({'reference': m.group(1), 'connection': (m.group(3) or '').strip(), 'type': m.group(2) or ''})
    data['cross_references'] = refs
    themes = []
    for m in re.finditer(r'^### (.+?)\n(.*?)(?=^### |\Z)', sec.get('Thèmes théologiques', ''), re.M | re.S):
        body = m.group(2)
        it = re.search(r'\*\*Dans le texte\*\*\n\n(.*?)(?=\n\n\*\*Pour votre assemblée\*\*|\Z)', body, re.S)
        im = re.search(r'\*\*Pour votre assemblée\*\*\n\n(.*)', body, re.S)
        themes.append({
            'name': m.group(1).strip(),
            'in_text': it.group(1).strip() if it else '',
            'implication': im.group(1).strip() if im else '',
        })
    data['theological_themes'] = themes
    data['thinking_prompts'] = re.findall(r'^\d+\. (.+)$', sec.get('Pistes de réflexion', ''), re.M)
    return data


def source_hash(data):
    payload = json.dumps({k: v for k, v in data.items() if k != 'source_hash'},
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(payload.encode('utf-8')).hexdigest()[:16]


def load(d):
    with open(os.path.join(d, 'index.html'), encoding='utf-8') as f:
        return extract(f.read())


def _selftest():
    dirs = pericope_dirs()
    # 1. Péricope de référence : Jacques 1.1-12
    jac = next(d for d in dirs if 'Jacques 1.1-12' in d)
    data = load(jac)
    assert data['passage'] == 'Jacques 1.1-12', data['passage']
    assert data['date'] == '2026-06-06' and data['pastor_name'] == 'AGB'
    assert len(data['word_studies']) == 5 and data['word_studies'][0]['translations']['Darby'] == 'tentations'
    assert len(data['cross_references']) == 8 and data['cross_references'][0]['type'] == 'Parallèle direct'
    assert len(data['theological_themes']) == 5 and len(data['thinking_prompts']) == 7
    assert data['passage_context'].count('\n\n') == 3, 'lead + 3 paragraphes'
    assert 'Heureux l' not in data['passage_context'], 'versets affichés exclus'
    assert "L'épreuve de l'or." in data['historical_background'], 'points conservés'
    assert data['source_level'].startswith('Niveau 1, sermons Grace to You'), data.get('source_level')
    assert data['sermon_links'][0]['url'] == 'https://www.gty.org/sermons/59-1'
    assert 'Niveau de source' not in data['commentary_insights'] and 'Purpose of Trials' not in data['commentary_insights']
    assert data['commentary_insights'].startswith('La question interprétative centrale')
    h_ref = source_hash(data)
    assert h_ref == source_hash(dict(data, source_hash='x'))

    # 2. Invariance sur HTML minifié + div imbriqué + attributs lang sur .mot-gr et liens GTY
    with open(os.path.join(jac, 'index.html'), encoding='utf-8') as f:
        raw_html = f.read()
    mutated = re.sub(r'\n[ \t]+', '', raw_html)
    mutated = mutated.replace('<span class="mot-gr">', '<span class="mot-gr" lang="el">')
    mutated = mutated.replace('target="_blank" rel="noopener">', 'lang="en" target="_blank" rel="noopener">')
    mutated = mutated.replace('<div class="table-wrap">', '<div class="table-wrap"><div class="nested"></div>', 1)
    assert source_hash(extract(mutated)) == h_ref, 'source_hash doit résister à la minification, <div> imbriqué et lang'

    # 3. Livre à 1 chapitre (Philémon / Jude) et numéro de péricope à 3 chiffres (Luc 100+)
    one_ch = next(d for d in dirs if '57 - Philémon' in d)
    d_one = load(one_ch)
    assert d_one['passage'].startswith('Philémon 1.'), d_one['passage']
    three_dig = next(d for d in dirs if re.match(r'\d{3} - ', os.path.basename(d)))
    d_three = load(three_dig)
    assert d_three['passage'] and d_three['word_studies']

    # 4. parse_md() sur une recherche globale réelle (59 - Jacques/00 - Introduction/Recherche.md)
    intro_md = os.path.join(CORPUS, '59 - Jacques', '00 - Introduction', 'Recherche.md')
    with open(intro_md, encoding='utf-8') as f:
        parsed = parse_md(f.read())
    assert parsed['passage'] == 'Jacques 1.1 à 5.20', parsed['passage']
    assert parsed['passage_context'] and parsed['word_studies'] and parsed['thinking_prompts']

    print('selftest OK')


def _build_parser():
    p = argparse.ArgumentParser(description='Extrait le JSON canonique d\'une péricope CoramDeo.')
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--selftest', action='store_true', help='Exécute les auto-tests d\'extraction.')
    group.add_argument('pericope_dir', nargs='?', help='Dossier de péricope contenant index.html.')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    if args.selftest:
        _selftest()
        return 0
    print(json.dumps(load(args.pericope_dir), ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
