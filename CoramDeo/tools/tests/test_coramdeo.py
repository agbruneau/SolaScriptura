# -*- coding: utf-8 -*-
"""Suite pytest complète pour CoramDeo (PROTO-04 16/16, XML ReportLab, déterminisme, CLI, pages.py)."""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time

import pymupdf
import pytest

TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORAM_ROOT = os.path.dirname(TOOLS_DIR)
REPO_ROOT = os.path.dirname(CORAM_ROOT)
PY = sys.executable

RESEARCH_GEN = os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-research', 'assets', 'generate-pdf.py')
SERIES_GEN = os.path.join(CORAM_ROOT, '.claude', 'skills', 'sermon-series', 'assets', 'generate-pdf.py')
MD_TO_PDF = os.path.join(CORAM_ROOT, '3 - Pérégrination', '00 - Avant-propos', 'md-to-pdf.py')
EXTRACT_AT = os.path.join(CORAM_ROOT, '3 - Pérégrination', '00 - Avant-propos', 'extract_at.py')
EXTRACT_NT = os.path.join(CORAM_ROOT, '3 - Pérégrination', '00 - Avant-propos', 'extract_nt.py')


def _run(args, cwd=CORAM_ROOT, env=None):
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [PY, '-B', *args],
        cwd=cwd,
        env=merged_env,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _build_mini_repo(base_dir):
    """Construit une copie isolée autonome de SolaScriptura/CoramDeo dans `base_dir` (hors dépôt)."""
    repo = os.path.join(base_dir, 'repo')
    coram = os.path.join(repo, 'CoramDeo')
    os.makedirs(coram, exist_ok=True)

    # Fichiers racine nécessaires aux liens relatifs (index.html, LICENSE, assets/, Evangile/)
    for rel_file in (
        'index.html',
        'LICENSE',
        'README.md',
        os.path.join('assets', 'nav.css'),
        os.path.join('assets', 'nav.js'),
        os.path.join('Evangile', 'assets', 'evangile.css'),
        os.path.join('Evangile', 'assets', 'evangile.js'),
        os.path.join('Evangile', 'README.md'),
        os.path.join('Evangile', '20 - Jacques', 'index.html'),
    ):
        src = os.path.join(REPO_ROOT, rel_file)
        dst = os.path.join(repo, rel_file)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)

    # Actifs CoramDeo racine
    for rel_file in ('LICENSE', 'LogoEBC.avif', 'LogoScriptura.webp', 'Coram Deo.pdf'):
        shutil.copy2(os.path.join(CORAM_ROOT, rel_file), os.path.join(coram, rel_file))
    shutil.copytree(os.path.join(CORAM_ROOT, 'assets'), os.path.join(coram, 'assets'))

    # tools/ (sans tests/ ni __pycache__)
    tools_dst = os.path.join(coram, 'tools')
    os.makedirs(tools_dst, exist_ok=True)
    for fn in os.listdir(TOOLS_DIR):
        fp = os.path.join(TOOLS_DIR, fn)
        if os.path.isfile(fp):
            shutil.copy2(fp, os.path.join(tools_dst, fn))

    # .claude/skills/
    shutil.copytree(
        os.path.join(CORAM_ROOT, '.claude', 'skills'),
        os.path.join(coram, '.claude', 'skills'),
        ignore=shutil.ignore_patterns('__pycache__'),
    )
    shutil.copytree(
        os.path.join(CORAM_ROOT, '.claude', 'shared'),
        os.path.join(coram, '.claude', 'shared'),
        ignore=shutil.ignore_patterns('__pycache__'),
    )

    # 1 - Vision/ (4), 2 - Mission/ (4), 00 - Avant-propos/, 59 - Jacques/ (12 péricopes + intro)
    shutil.copytree(os.path.join(CORAM_ROOT, '1 - Vision'), os.path.join(coram, '1 - Vision'))
    shutil.copytree(os.path.join(CORAM_ROOT, '2 - Mission'), os.path.join(coram, '2 - Mission'))
    shutil.copytree(
        os.path.join(CORAM_ROOT, '3 - Pérégrination', '00 - Avant-propos'),
        os.path.join(coram, '3 - Pérégrination', '00 - Avant-propos'),
        ignore=shutil.ignore_patterns('__pycache__'),
    )
    shutil.copytree(
        os.path.join(CORAM_ROOT, '3 - Pérégrination', '59 - Jacques'),
        os.path.join(coram, '3 - Pérégrination', '59 - Jacques'),
    )

    # Références croisées citées dans Puritains.html (pages cibles minimales avec ids requis)
    for book_dir in ('01 - Genèse', '19 - Psaume 19', '19 - Psaume 119', '43 - Jean', '44 - Actes', '45 - Romains', '49 - Éphésiens', '58 - Hébreux'):
        src_intro = os.path.join(CORAM_ROOT, '3 - Pérégrination', book_dir, '00 - Introduction', 'index.html')
        dst_intro = os.path.join(coram, '3 - Pérégrination', book_dir, '00 - Introduction', 'index.html')
        os.makedirs(os.path.dirname(dst_intro), exist_ok=True)
        shutil.copy2(src_intro, dst_intro)
    for ev_dir in ('04 - Jean', '06 - Romains', '10 - Éphésiens', '19 - Hébreux', '23 - 1 Jean', '27 - Apocalypse'):
        src_ev = os.path.join(REPO_ROOT, 'Evangile', ev_dir, 'index.html')
        dst_ev = os.path.join(repo, 'Evangile', ev_dir, 'index.html')
        os.makedirs(os.path.dirname(dst_ev), exist_ok=True)
        shutil.copy2(src_ev, dst_ev)

    # Puritains.html pointe aussi vers ces 8 intros qui elles-mêmes ont des liens vers leurs péricopes :
    # garder Puritains.html avec des liens internes pointant uniquement vers ce qui existe dans la copie,
    # ou copier un README adapté aux comptes de la copie isolée (8 VM + 1 intro Jacques + 12 péricopes Jacques = 21 index.html).
    # Pour éviter des liens cassés depuis les 8 intros copiées, supprimons les 8 intros externes et
    # pointons les liens de Puritains.html vers 59 - Jacques/00 - Introduction/index.html dans la fixture.
    for book_dir in ('01 - Genèse', '19 - Psaume 19', '19 - Psaume 119', '43 - Jean', '44 - Actes', '45 - Romains', '49 - Éphésiens', '58 - Hébreux'):
        shutil.rmtree(os.path.join(coram, '3 - Pérégrination', book_dir))
    pur_p = os.path.join(coram, '3 - Pérégrination', '00 - Avant-propos', 'Puritains', 'Puritains.html')
    with open(pur_p, encoding='utf-8') as f:
        pur_s = f.read()
    pur_s = re.sub(
        r'\.\./\.\./(?:01|19|43|44|45|49|58)%20-[^"]+/00%20-%20Introduction/index\.html',
        '../../59%20-%20Jacques/00%20-%20Introduction/index.html',
        pur_s,
    )
    with open(pur_p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(pur_s)

    # Dans 59 - Jacques, le pager pointe vers le livre précédent/suivant (58 - Hébreux / 60 - 1 Pierre) :
    # ré-exécuter nav.py dans la copie isolée pour recalculer des liens de navigation 100 % internes à la copie !
    # Et écrire un README minimal cohérent avec les comptes de la copie (21 pages index.html, 12 péricopes).
    n_idx = 4 + 4 + 1 + 12
    readme_txt = (
        f'# Coram Deo (fixture)\n\n'
        f'{n_idx} pages `index.html` et 12 péricopes.\n\n'
        'Dossiers : 1 - Vision, 1 - Bibliologie, 2 - Christologie, 3 - Pneumatologie, 4 - Ecclésiologie, '
        '2 - Mission, 1 - Trinité, 2 - Autrui, 3 - Travail, 4 - Héritage, 3 - Pérégrination, 00 - Avant-propos.\n'
    )
    with open(os.path.join(coram, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(readme_txt)

    r_nav = _run(['tools/nav.py'], cwd=coram)
    assert r_nav.returncode == 0, r_nav.stdout + r_nav.stderr
    r_base = _run(['tools/check.py', '--strict'], cwd=coram)
    assert r_base.returncode == 0, f'Fixture de base non verte :\n{r_base.stdout}\n{r_base.stderr}'
    return coram


@pytest.fixture
def mini_coram(tmp_path):
    return _build_mini_repo(str(tmp_path))


# ============================================================================
# 1. PROTO-04 : 16/16 mutations (M1..M8 + FN1..FN8) + nouveaux invariants
# ============================================================================

def _jac_pericope(coram):
    return os.path.join(
        coram, '3 - Pérégrination', '59 - Jacques',
        "01 - La joie au creuset de l'épreuve (Jacques 1.1-12)",
    )


def test_proto04_M1_broken_link(mini_coram):
    p = os.path.join(mini_coram, '1 - Vision', '1 - Bibliologie', 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('</main>', '<p><a href="n_existe_pas.pdf">doc</a></p>\n</main>', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'liens' in r.stdout


def test_proto04_M2_stale_md_pdf(mini_coram):
    p = os.path.join(_jac_pericope(mini_coram), 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('La joie au creuset', 'Mutation prose non régénérée', 1)
    s = s.replace('La question interprétative centrale', 'Question mutée sans regen', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'md-perime' in r.stdout and 'pdf-perime' in r.stdout


def test_proto04_M3_missing_ligature(mini_coram):
    p = os.path.join(mini_coram, '1 - Vision', '1 - Bibliologie', 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('</main>', '<p>Le coeur sans ligature.</p>\n</main>', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'ligatures' in r.stdout


def test_proto04_M4_em_dash(mini_coram):
    p = os.path.join(_jac_pericope(mini_coram), 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('</main>', '<p>Tiret interdit \u2014 ici.</p>\n</main>', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'tiret-cadratin' in r.stdout


def test_proto04_M5_invalid_gty_code(mini_coram):
    p = os.path.join(_jac_pericope(mini_coram), 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('https://www.gty.org/sermons/59-1', 'https://www.gty.org/sermons/99-9999', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'code-hors-index' in r.stdout


def test_proto04_M6_forbidden_series_section(mini_coram):
    p = os.path.join(mini_coram, '3 - Pérégrination', '59 - Jacques', '00 - Introduction', 'Serie.md')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s + '\n## Arc narratif\n')
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'serie-sections-interdites' in r.stdout


def test_proto04_M7_inline_style(mini_coram):
    p = os.path.join(_jac_pericope(mini_coram), 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('</head>', '<style>body{color:red}</style>\n</head>', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/modernize.py', '--check'], cwd=mini_coram)
    assert r.returncode == 1


def test_proto04_M8_altered_ss_root(mini_coram):
    p = os.path.join(_jac_pericope(mini_coram), 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('data-ss-root="../../../../"', 'data-ss-root="../../../"', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/nav.py', '--check'], cwd=mini_coram)
    assert r.returncode == 1


def test_proto04_FN1_empty_aria_label(mini_coram):
    p = os.path.join(mini_coram, '1 - Vision', '1 - Bibliologie', 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('</main>', '<p><a href="index.html" aria-label=""></a></p>\n</main>', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'liens-sans-nom' in r.stdout


def test_proto04_FN2_broken_fragment_anchor(mini_coram):
    p = os.path.join(mini_coram, '1 - Vision', '1 - Bibliologie', 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('</main>', '<p><a href="#ancre-totalement-inexistante">saut</a></p>\n</main>', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'ancres' in r.stdout


def test_proto04_FN3_case_sensitive_path_windows(mini_coram):
    p = os.path.join(mini_coram, '1 - Vision', '1 - Bibliologie', 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    assert '../../LogoEBC.avif' in s
    s = s.replace('../../LogoEBC.avif', '../../logoebc.avif', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'liens' in r.stdout


def test_proto04_FN4_puritains_checked(mini_coram):
    p = os.path.join(mini_coram, '3 - Pérégrination', '00 - Avant-propos', 'Puritains', 'Puritains.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('</main>', '<p>Le coeur <a href="lien-casse-404.pdf">cassé</a></p>\n</main>', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'liens' in r.stdout and 'ligatures' in r.stdout


def test_proto04_FN5_intro_and_avant_propos_pdf_hash(mini_coram):
    # 1. Mutation de 00 - Introduction/Recherche.md sans régénérer .pdf
    intro_md = os.path.join(mini_coram, '3 - Pérégrination', '59 - Jacques', '00 - Introduction', 'Recherche.md')
    with open(intro_md, encoding='utf-8') as f:
        s = f.read()
    with open(intro_md, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s.replace('Contexte du passage\n\n', 'Contexte du passage\n\nPhrase mutée. ', 1))
    # 2. Mutation de PrecisDicipulat.md sans régénérer .pdf
    ap_md = os.path.join(mini_coram, '3 - Pérégrination', '00 - Avant-propos', 'PrecisDicipulat.md')
    with open(ap_md, encoding='utf-8') as f:
        s2 = f.read()
    with open(ap_md, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s2 + '\nLigne ajoutée.\n')
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1
    assert 'intro-pdf-perime' in r.stdout
    assert 'avant-propos-pdf-perime' in r.stdout


def test_proto04_FN6_corrupted_pdf_with_fake_keywords(mini_coram):
    d = _jac_pericope(mini_coram)
    md = next(f for f in os.listdir(d) if f.startswith('Recherche-') and f.endswith('.md'))
    md_s = open(os.path.join(d, md), encoding='utf-8').read()
    h = re.search(r'<!-- source_hash: (\w+) -->', md_s).group(1)
    pdf = os.path.join(d, os.path.splitext(md)[0] + '.pdf')
    with open(pdf, 'wb') as f:
        f.write(f'CORRUPTED-NOT-A-PDF /Keywords ({h})'.encode('ascii'))
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'pdf-invalide' in r.stdout


def test_proto04_FN7_invalid_cli_option():
    r = _run(['tools/check.py', '--strictt'])
    assert r.returncode == 2


def test_proto04_FN8_main_with_attribute(mini_coram):
    p = os.path.join(_jac_pericope(mini_coram), 'index.html')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = s.replace('<main>', '<main id="mut">', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1 and 'main-attributs' in r.stdout


def test_extra_invariants_heading_skip_img_dims_noqa_serie(mini_coram):
    # Saut de titre h2 -> h4 + mauvaise dimension <img> + # noqa dans tools/
    p = os.path.join(mini_coram, '2 - Mission', '1 - Trinité', 'index.html')
    s = open(p, encoding='utf-8').read()
    s = s.replace('<h3>Ce qui suit et sous quelle lentille</h3>', '<h4>Ce qui suit et sous quelle lentille</h4>', 1)
    s = s.replace('width="336" height="506"', 'width="80" height="250"', 1)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    py_p = os.path.join(mini_coram, 'tools', 'pages.py')
    with open(py_p, 'a', encoding='utf-8', newline='\n') as f:
        f.write('# ' + 'noqa: E402\n')
    r = _run(['tools/check.py', '--strict'], cwd=mini_coram)
    assert r.returncode == 1
    assert 'hierarchie-titres' in r.stdout
    assert 'images-dimensions' in r.stdout
    assert 'lint-noqa' in r.stdout


# ============================================================================
# 2. Injection XML ReportLab (&, <, >, ") + Déterminisme SHA-256 des 3 CLIs PDF
# ============================================================================

def test_reportlab_xml_injection_and_determinism_research(tmp_path):
    payload = {
        'passage': 'Jacques 1.1-12 "test"',
        'date': '2026-06-06',
        'pastor_name': 'R&D',
        'church_name': 'EBC',
        'passage_context': 'Texte avec <b>non ferme. Comparaison <mot> en contexte. R&D et "quote".',
        'historical_background': 'A < B & C > D',
        'word_studies': [{
            'english': '<b>mot</b>',
            'transliteration': 'pōs <gr>',
            'literal_meaning': 'R&D',
            'range_of_meaning': '"quote"',
            'translations': {'NEG': 'R&D <1>'},
        }],
        'source_level': 'Niveau 1 & <mot>',
        'sermon_links': [{
            'title': 'Grace & Peace <Part 1> "live"',
            'passage': 'Jc 1.1-12',
            'url': 'https://www.gty.org/sermons/59-1?a=1&b=2',
        }],
        'commentary_insights': 'Exposition <b>non ferme. <mot> R&D "quote".',
        'cross_references': [{'reference': '1 P 1.6-7', 'type': 'Parallèle direct', 'connection': 'A & B < C'}],
        'theological_themes': [{'name': 'Thème & <mot>', 'in_text': '<b>non ferme.', 'implication': '"quote"'}],
        'thinking_prompts': ['Question <b>non ferme. <mot> R&D "quote"'],
        'source_hash': '0123456789abcdef',
    }
    jp = tmp_path / 'in.json'
    jp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
    p1 = tmp_path / 'r1.pdf'
    p2 = tmp_path / 'r2.pdf'

    r1 = _run([RESEARCH_GEN, str(jp), str(p1)])
    time.sleep(1.1)
    r2 = _run([RESEARCH_GEN, str(jp), str(p2)])
    assert r1.returncode == 0, r1.stderr
    assert r2.returncode == 0, r2.stderr
    assert hashlib.sha256(p1.read_bytes()).hexdigest() == hashlib.sha256(p2.read_bytes()).hexdigest()
    assert b'\r\n' not in (tmp_path / 'r1.md').read_bytes()

    with pymupdf.open(str(p1)) as doc:
        txt = '\n'.join(pg.get_text('text') for pg in doc)
    for needle in ('<b>non ferme.', '<mot>', 'R&D', '"quote"'):
        assert needle in txt
    assert 'R&D;' not in txt


def test_reportlab_xml_injection_and_determinism_series(tmp_path):
    payload = {
        'book': 'Jacques',
        'series_title': 'R&D <mot> "quote"',
        'date': '2026-06-06',
        'pastor_name': 'AGB',
        'source_level': 'Niveau 1 <b>non ferme.',
        'book_survey': '<b>non ferme. <mot> R&D "quote".',
        'argument_structure': 'Structure A & B < C.',
        'pericope_division': [{
            'unit': '129',
            'passage': 'Jacques 1.1-12',
            'unit_basis': 'Base <b>non ferme.',
            'exposition_title': '<mot> & "quote"',
            'main_point': 'R&D en contexte.',
            'macarthur_source': 'GTY 59-1',
        }],
        'difficult_texts': [{
            'passage': 'Jc 2.14-26',
            'issue': '<b>non ferme. <mot>',
            'macarthur_reading': 'R&D "quote"',
            'source_level': 'Niveau 1',
        }],
        'preaching_notes': {'cadence': 'R&D', 'unit_sizing': '<mot>', 'gaps': '"aucune"'},
        'source_hash': 'abcdef0123456789',
    }
    jp = tmp_path / 's.json'
    jp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
    p1 = tmp_path / 's1.pdf'
    p2 = tmp_path / 's2.pdf'

    r1 = _run([SERIES_GEN, str(jp), str(p1)])
    time.sleep(1.1)
    r2 = _run([SERIES_GEN, str(jp), str(p2)])
    assert r1.returncode == 0, r1.stderr
    assert r2.returncode == 0, r2.stderr
    assert hashlib.sha256(p1.read_bytes()).hexdigest() == hashlib.sha256(p2.read_bytes()).hexdigest()
    assert b'\r\n' not in (tmp_path / 's1.md').read_bytes()

    with pymupdf.open(str(p1)) as doc:
        txt = '\n'.join(pg.get_text('text') for pg in doc)
    assert 'N\no' not in txt
    for needle in ('<b>non ferme.', '<mot>', 'R&D', '"quote"'):
        assert needle in txt
    assert 'R&D;' not in txt


def test_md_to_pdf_determinism_unicode_and_keywords(tmp_path):
    md = tmp_path / 'doc.md'
    md.write_text(
        '# Titre R&D\n\n### Sous-titre\n\n## Section\n\nFlèche → macron ō et <b>non ferme.\n',
        encoding='utf-8',
    )
    p1 = tmp_path / 'd1.pdf'
    p2 = tmp_path / 'd2.pdf'
    r1 = _run([MD_TO_PDF, str(md), str(p1), '--byline', '17 décembre 2026  ·  AGB'])
    time.sleep(1.1)
    r2 = _run([MD_TO_PDF, str(md), str(p2), '--byline', '17 décembre 2026  ·  AGB'])
    assert r1.returncode == 0, r1.stderr
    assert r2.returncode == 0, r2.stderr
    assert hashlib.sha256(p1.read_bytes()).hexdigest() == hashlib.sha256(p2.read_bytes()).hexdigest()
    expected_h = hashlib.sha1(md.read_text(encoding='utf-8').encode('utf-8')).hexdigest()[:16]
    with pymupdf.open(str(p1)) as doc:
        assert (doc.metadata or {}).get('keywords') == expected_h
        txt = '\n'.join(pg.get_text('text') for pg in doc)
    assert 'R&D' in txt and '<b>non ferme.' in txt and 'ō' in txt


# ============================================================================
# 3. CLI argparse, package -m tools.*, CORAMDEO_SOURCES, extract_nt.clean()
# ============================================================================

@pytest.mark.parametrize('cmd', [
    ['tools/sources.py'],
    ['tools/attributions.py'],
    ['tools/check.py', '--strictt'],
    ['tools/series.py', '--inconnue'],
    ['tools/pages.py', '--inconnue'],
    ['tools/modernize.py', '--inconnue'],
    ['tools/nav.py', '--inconnue'],
    [MD_TO_PDF],
    [RESEARCH_GEN],
    [SERIES_GEN],
])
def test_cli_argparse_rejects_bad_usage_with_code_2(cmd):
    r = _run(cmd)
    assert r.returncode == 2
    assert 'Traceback' not in r.stderr


@pytest.mark.parametrize('mod', ['pages', 'sources', 'check', 'series', 'regen', 'modernize', 'nav', 'attributions'])
def test_tools_package_module_help(mod):
    r = _run(['-m', f'tools.{mod}', '--help'])
    assert r.returncode == 0
    assert 'usage:' in r.stdout.lower()


def test_missing_coramdeo_sources_exits_2_without_traceback(tmp_path):
    missing_env = {'CORAMDEO_SOURCES': str(tmp_path / 'absent')}
    # L'import de extract_at.py ne doit plus ouvrir le PDF au niveau module
    mod = _load_module('test_extract_at_import', EXTRACT_AT)
    assert hasattr(mod, 'JOBS')

    jac = os.path.join(
        CORAM_ROOT, '3 - Pérégrination', '59 - Jacques',
        "01 - La joie au creuset de l'épreuve (Jacques 1.1-12)",
    )
    for cmd in (
        [EXTRACT_AT],
        [EXTRACT_NT],
        ['tools/sources.py', 'match', jac],
        ['tools/attributions.py', jac],
    ):
        r = _run(cmd, env=missing_env)
        assert r.returncode == 2, f'{cmd}: rc={r.returncode}, stderr={r.stderr}'
        assert 'CORAMDEO_SOURCES' in r.stderr
        assert 'Traceback' not in r.stderr


def test_extract_nt_clean_unicode_spaces():
    ent = _load_module('test_extract_nt', EXTRACT_NT)
    raw = 'a\u00a0b\u2002c\u2003d\u2004e\u2005f\u2009g\u202fh\xadi\u2011j'
    assert ent.clean(raw) == 'a b c d e f g hi-j'


# ============================================================================
# 4. pages.py : HTML minifié / imbriqué / gardes d'erreur + échappement HTML
# ============================================================================

def test_pages_html_parser_minified_nested_and_guards():
    sys.path.insert(0, TOOLS_DIR)
    import nav
    import pages
    import sources

    jac = next(d for d in pages.pericope_dirs() if 'Jacques 1.1-12' in d)
    raw = open(os.path.join(jac, 'index.html'), encoding='utf-8').read()
    h_base = pages.source_hash(pages.extract(raw))

    # Minifié + balises imbriquées dans .table-wrap + attributs réordonnés
    minified = re.sub(r'\n[ \t]*', '', raw)
    minified = minified.replace('<div class="table-wrap">', '<div class="table-wrap"><div class="wrap2"><span></span></div>', 1)
    assert pages.source_hash(pages.extract(minified)) == h_base

    # Gardes d'erreur sur cellules manquantes (ValueError, jamais IndexError)
    broken_row = re.sub(r'(<th scope="row"><span class="mot-fr">épreuves</span>.*?</th>)\s*<td.*?</tr>', r'\1</tr>', raw, count=1, flags=re.S)
    with pytest.raises(ValueError):
        pages.extract(broken_row)

    # Échappement complet des attributs HTML dans sources.py et nav.py
    assert nav.esc('a "b" <c> & d') == 'a &quot;b&quot; &lt;c&gt; &amp; d'
    html_blk = sources.level_html(
        jac,
        [{'code': '59-1', 'title': 'A & "B" <C>', 'passage': 'Jc 1.1', 'url': 'https://www.gty.org/sermons/59-1?x="1"&y=2'}],
        ['1.1'],
    )
    assert 'lang="en"' in html_blk
    assert '&quot;' in html_blk and '&lt;C&gt;' in html_blk and '&amp;' in html_blk
