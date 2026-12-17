# -*- coding: utf-8 -*-
"""Dossier de vérification d'attribution d'une péricope (lot 7).

    python tools/attributions.py <dossier> [...]

Imprime, pour chaque péricope : les phrases qui nomment MacArthur (avec leur section), les
transcriptions locales des sermons retenus et le texte des notes de la Bible d'étude qui couvrent
le passage. Les sources vivent hors dépôt (CORAMDEO_SOURCES) : ce dossier ne s'écrit pas dans le dépôt.
"""
import argparse
import os
import re
import sys

if __package__:
    from . import common, pages, sources
else:
    import common
    import pages
    import sources

SECTIONS = [('passage_context', 'contexte'), ('historical_background', 'arriere-plan'),
            ('word_studies', 'mots-cles'), ('commentary_insights', 'commentateurs'),
            ('cross_references', 'renvois'), ('theological_themes', 'themes'), ('thinking_prompts', 'reflexion')]


def flatten(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [t for v in value.values() for t in flatten(v)]
    return [t for v in value for t in flatten(v)]


def sentences_naming(data):
    out = []
    for key, sid in SECTIONS:
        for block in flatten(data.get(key, [])):
            for s in re.split(r'(?<=[.!?»])\s+(?=[A-ZÀ-ÖÉÈ«])', block):
                if re.search(r'MacArthur', s):
                    out.append((sid, s.strip()))
    return out


def note_texts(d, passage):
    folder = os.path.basename(os.path.dirname(d))
    path = common.require_sources_path(folder, f'JMA - {folder.split(" - ", 1)[1]}.md')
    with open(path, encoding='utf-8') as f:
        notes = f.read().partition('## Notes verset par verset')[2]
    wanted = set(sources.jma_notes(d, passage))
    kept, keep = [], False
    for para in notes.split('\n\n'):
        m = re.match(r'\*\*(\d+(?:\.\d+)?(?:[-–](?:\d+\.)?\d+)?)', para.strip())
        if m:
            head = m.group(1).replace('–', '-')
            single = '.' not in head.split('-')[0]
            label = f'1.{head}' if single and sources.book_of(d)[1] in sources.SINGLE else head
            keep = label in wanted or head in wanted
        if keep and para.strip():
            kept.append(para.strip())
    return path, kept


def dossier(d):
    data = pages.load(d)
    passage = data['passage']
    lines = [f'# {passage}', '', f'Page : {os.path.join(d, "index.html")}', '']
    lines += ['## Phrases qui nomment MacArthur', '']
    for i, (sid, s) in enumerate(sentences_naming(data), 1):
        lines.append(f'{i}. [#{sid}] {s}')
    lines += ['', '## Sermons Grace to You retenus (transcriptions locales)', '']
    sources_root = common.sources_dir()
    for link in data.get('sermon_links', []):
        code = link['url'].rsplit('/', 1)[-1]
        path = os.path.join(sources_root, 'gty', f'{code}.txt')
        state = path if os.path.exists(path) else 'TRANSCRIPTION ABSENTE'
        lines.append(f'- {code} « {link["title"]} » ({link["passage"]}) : {state}')
    path, notes = note_texts(d, passage)
    lines += ['', f'## Notes de la Bible d\'étude couvrant le passage ({path})', ''] + notes
    return '\n'.join(lines) + '\n'


def _build_parser():
    p = argparse.ArgumentParser(description='Imprime le dossier de vérification d\'attribution d\'une péricope.')
    p.add_argument('dossiers', nargs='+', help='Un ou plusieurs dossiers de péricope.')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    for arg in args.dossiers:
        print(dossier(os.path.abspath(arg)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
