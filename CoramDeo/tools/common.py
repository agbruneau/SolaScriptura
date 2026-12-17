# -*- coding: utf-8 -*-
"""Constantes canoniques, écriture atomique LF et résolution des sources pour CoramDeo."""
import json
import os
import sys
import tempfile

CORAM_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(CORAM_ROOT)
CORPUS = os.path.join(CORAM_ROOT, '3 - Pérégrination')

# Table canonique des 30 dossiers du corpus :
# dossier -> (nom français dans les passages, nom anglais gty.org, abréviation des notes)
BOOKS = {
    '01 - Genèse': ('Genèse', 'Genesis', 'Gn'),
    '19 - Psaume 19': ('Psaume', 'Psalm', 'Ps'),
    '19 - Psaume 119': ('Psaume', 'Psalm', 'Ps'),
    '40 - Matthieu': ('Matthieu', 'Matthew', 'Mt'),
    '41 - Marc': ('Marc', 'Mark', 'Mc'),
    '42 - Luc': ('Luc', 'Luke', 'Lc'),
    '43 - Jean': ('Jean', 'John', 'Jn'),
    '44 - Actes': ('Actes', 'Acts', 'Ac'),
    '45 - Romains': ('Romains', 'Romans', 'Rm'),
    '46 - 1 Corinthiens': ('1 Corinthiens', '1 Corinthians', '1 Co'),
    '47 - 2 Corinthiens': ('2 Corinthiens', '2 Corinthians', '2 Co'),
    '48 - Galates': ('Galates', 'Galatians', 'Ga'),
    '49 - Éphésiens': ('Éphésiens', 'Ephesians', 'Ep'),
    '50 - Philippiens': ('Philippiens', 'Philippians', 'Ph'),
    '51 - Colossiens': ('Colossiens', 'Colossians', 'Col'),
    '52 - 1 Thessaloniciens': ('1 Thessaloniciens', '1 Thessalonians', '1 Th'),
    '53 - 2 Thessaloniciens': ('2 Thessaloniciens', '2 Thessalonians', '2 Th'),
    '54 - 1 Timothée': ('1 Timothée', '1 Timothy', '1 Tm'),
    '55 - 2 Timothée': ('2 Timothée', '2 Timothy', '2 Tm'),
    '56 - Tite': ('Tite', 'Titus', 'Tt'),
    '57 - Philémon': ('Philémon', 'Philemon', 'Phm'),
    '58 - Hébreux': ('Hébreux', 'Hebrews', 'Hé'),
    '59 - Jacques': ('Jacques', 'James', 'Jc'),
    '60 - 1 Pierre': ('1 Pierre', '1 Peter', '1 P'),
    '61 - 2 Pierre': ('2 Pierre', '2 Peter', '2 P'),
    '62 - 1 Jean': ('1 Jean', '1 John', '1 Jn'),
    '63 - 2 Jean': ('2 Jean', '2 John', '2 Jn'),
    '64 - 3 Jean': ('3 Jean', '3 John', '3 Jn'),
    '65 - Jude': ('Jude', 'Jude', 'Jude'),
    '66 - Apocalypse': ('Apocalypse', 'Revelation', 'Ap'),
}

EN_FR = {en: fr for fr, en, _ in BOOKS.values()}
SINGLE = {'Philemon', '2 John', '3 John', 'Jude', 'Obadiah'}

AT_LABELS = {
    '01 - Genèse': 'Genèse 1 à 11',
    '19 - Psaume 19': 'Psaume 19',
    '19 - Psaume 119': 'Psaume 119',
}

NT_BOOKS = tuple(
    (int(folder.split(' - ', 1)[0]), folder.split(' - ', 1)[1])
    for folder in BOOKS
    if int(folder.split(' - ', 1)[0]) >= 40
)


def sources_dir():
    """Répertoire racine des sources locales protégées (variable CORAMDEO_SOURCES)."""
    return os.environ.get('CORAMDEO_SOURCES') or os.path.join(os.path.expanduser('~'), 'CoramDeo-sources')


def require_sources_path(*parts):
    """Retourne un chemin sous CORAMDEO_SOURCES ou quitte proprement (code 2) s'il manque."""
    base = sources_dir()
    path = os.path.join(base, *parts) if parts else base
    if not os.path.exists(path):
        print(
            f"Erreur : ressource source introuvable : {path}\n"
            "Définissez la variable d'environnement CORAMDEO_SOURCES vers le répertoire "
            "contenant les sources locales hors dépôt (ex. NEG - MacArthur.pdf et notes JMA).",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return path


def atomic_write_text(path, text, encoding='utf-8'):
    """Écrit `text` en UTF-8 / LF de manière atomique via fichier temporaire adjacent."""
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    os.makedirs(parent, exist_ok=True)
    normalized = text.replace('\r\n', '\n').replace('\r', '\n')
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w',
            encoding=encoding,
            newline='\n',
            dir=parent,
            prefix='.tmp-',
            delete=False,
        ) as tmp:
            tmp_path = tmp.name
            tmp.write(normalized)
        os.replace(tmp_path, abs_path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


def atomic_write_json(path, data, indent=2):
    """Sérialise `data` en JSON UTF-8 / LF de manière atomique."""
    payload = json.dumps(data, ensure_ascii=False, indent=indent) + '\n'
    atomic_write_text(path, payload)


def md_escape_cell(text):
    """Échappe antislashs, barres verticales et retours ligne pour une cellule Markdown."""
    if text is None:
        return ''
    return str(text).replace('\\', '\\\\').replace('|', '\\|').replace('\n', ' ')


def md_unescape_cell(cell):
    """Inverse `md_escape_cell` lors de la lecture d'un tableau Markdown."""
    return cell.strip().replace('\\|', '|').replace('\\\\', '\\')
