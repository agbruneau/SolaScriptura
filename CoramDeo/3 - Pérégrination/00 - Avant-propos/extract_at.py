# -*- coding: utf-8 -*-
"""Extraction AT ciblée depuis « NEG - MacArthur.pdf » pour les 3 séries AT de CoramDeo.
Réutilise intégralement la machinerie de extract_nt.py (séparation des flux par police).
Produit, par passage visé : NEG - <nom>.md (texte) + JMA - <nom>.md (intro livre + notes).

Usage : python extract_at.py [--inspect]
  --inspect : écrit dans _at_tmp/ et affiche les diagnostics (ne touche pas aux dossiers finaux).
"""
import argparse
import importlib.util
import os
import re
import sys

import pymupdf


def _load_extract_nt():
    if 'coramdeo_extract_nt' in sys.modules:
        return sys.modules['coramdeo_extract_nt']
    root = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location('coramdeo_extract_nt', os.path.join(root, 'extract_nt.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules['coramdeo_extract_nt'] = mod
    spec.loader.exec_module(mod)
    return mod


ent = _load_extract_nt()

# Intro du livre des Psaumes (commune aux 2 séries de Psaumes) : p.766-767
PS_INTRO = (766, 769)

# nom affiché | dossier | fichier NEG | fichier JMA | (intro_start, txt_start, txt_end) | chapitres à garder
JOBS = [
    dict(name='Genèse', folder='01 - Genèse',
         neg='NEG - Genèse.md', jma='JMA - Genèse.md',
         intro=32, txt=(46, 62), chapters={str(i) for i in range(1, 12)},
         ps_intro=None),
    dict(name='Psaume 19', folder='19 - Psaume 19',
         neg='NEG - Psaume 19.md', jma='JMA - Psaume 19.md',
         intro=781, txt=(781, 783), chapters={'19'},
         ps_intro=PS_INTRO),
    dict(name='Psaume 119', folder='19 - Psaume 119',
         neg='NEG - Psaume 119.md', jma='JMA - Psaume 119.md',
         intro=863, txt=(863, 869), chapters={'119'},
         ps_intro=PS_INTRO),
]


def keep_neg(neg, chapters):
    out, keep = [], False
    for ev in neg:
        if ev['t'] == 'chap':
            keep = ev['n'] in chapters
        if keep:
            out.append(ev)
    while out and out[-1]['t'] == 'head':
        out.pop()
    return out


def chap_of_block(block):
    m = re.match(r'\*\*(\d+)[.\s]', block.strip())
    return m.group(1) if m else None


def trim_jma_notes(jma_md, chapters):
    head, sep, notes = jma_md.partition('## Notes verset par verset')
    if not sep:
        return jma_md
    blocks = [b.strip() for b in notes.split('\n\n') if b.strip()]
    last_in = max((i for i, b in enumerate(blocks) if chap_of_block(b) in chapters), default=-1)
    if last_in < 0:
        return head + sep + '\n'
    current_in, kept = False, []
    for b in blocks[:last_in + 1]:
        c = chap_of_block(b)
        if c is not None:
            current_in = c in chapters
        if current_in:
            kept.append(b)
    return head + sep + '\n\n' + '\n\n'.join(kept) + '\n'


def build(doc, job):
    name = job['name']
    neg, p_intro, notes, app = ent.extract_book(doc, job['intro'], job['txt'][1])
    neg = keep_neg(neg, job['chapters'])
    if job['ps_intro']:
        _, p_intro, _, app = ent.extract_book(doc, job['ps_intro'][0], job['ps_intro'][1])
    neg_md = ent.render_neg(name, neg)
    jma_md = ent.render_jma(name, p_intro, notes, app)
    jma_md = trim_jma_notes(jma_md, job['chapters'])
    return neg_md, jma_md


def accents(s):
    a = sum(1 for c in s if c in 'éèêëàâäîïôöûùüçÉÈÊËÀÂÄÎÏÔÖÛÙÜÇ')
    return round(a / (len(s.encode('utf-8')) / 1000), 1) if s else 0


def _build_parser():
    p = argparse.ArgumentParser(description='Extrait Genèse 1-11, Psaume 19 et Psaume 119 depuis NEG - MacArthur.pdf.')
    p.add_argument('--inspect', action='store_true', help='Écrit dans _at_tmp/ sans toucher aux dossiers finaux.')
    return p


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8')
    args = _build_parser().parse_args(argv)
    pdf_path = ent.require_pdf_path()
    sources_root = ent._common.sources_dir()

    with pymupdf.open(pdf_path) as doc:
        for job in JOBS:
            neg_md, jma_md = build(doc, job)
            outdir = os.path.join(sources_root, '_at_tmp' if args.inspect else job['folder'])
            ent._common.atomic_write_text(os.path.join(outdir, job['neg']), neg_md)
            ent._common.atomic_write_text(os.path.join(outdir, job['jma']), jma_md)
            chaps = re.findall(r'## Chapitre (\d+)', neg_md)
            nverse = neg_md.count('\n**') + (1 if neg_md.lstrip().startswith('**') else 0)
            nnotes = jma_md.partition('## Notes verset par verset')[2].count('\n\n**')
            print(f"[{job['name']:11s}] NEG: chap={chaps} versets~{nverse} acc={accents(neg_md)}/Ko "
                  f"| JMA: notes~{nnotes} acc={accents(jma_md)}/Ko | -> {outdir}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
