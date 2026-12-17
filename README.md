# Sola Scriptura

Ressources d'étude biblique et de préparation de prédication expositive d'André-Guy Bruneau, dans
un cadre baptiste réformé conforme à la théologie de John MacArthur, sur le texte de la Nouvelle
Édition de Genève 1979 (NEG79).

Le portail web unifié [`index.html`](index.html), à la racine du dépôt, fédère `CoramDeo/`
([`index.html#coram-deo`](index.html#coram-deo)) et `Evangile/`
([`index.html#evangile`](index.html#evangile)).

| Projet | Contenu | Point d'entrée |
|---|---|---|
| [`CoramDeo/`](CoramDeo) | Ressource de l'Église Baptiste de Charlesbourg (Québec) en trois volets : **Vision** (4 traités de doctrine), **Mission** (4 pages sur la vie de l'homme racheté) et **Pérégrination** (avant-propos confessionnel et pastoral incluant le **Programme académique d'études puritaines** de 2e/3e cycle sur 8 puritains, puis 886 péricopes en exposition suivie : le Nouveau Testament au complet, 27 livres et 848 péricopes, et 38 péricopes de l'Ancien Testament en trois séries : Genèse 1-11, Psaume 19, Psaume 119). | [`index.html#coram-deo`](index.html#coram-deo) |
| [`Evangile/`](Evangile) | Démarche de **théologie biblique thématique appliquée aux corpus**, consacrée à l'**Évangile** sur l'ensemble des **27 livres du Nouveau Testament** dans l'ordre canonique (`01 - Matthieu/` à `27 - Apocalypse/`) : **27 études complètes** (les quatre corpus canoniques : Évangiles et Actes, treize épîtres de Paul, huit épîtres générales et Apocalypse, soit l'intégralité du Nouveau Testament : 260 chapitres / sermons, 1 229 fichiers). Pour chaque livre : une recherche globale, une recherche par chapitre, un plan de série à raison d'un sermon par chapitre et un portail HTML. Le portail racine en présente les quatre divisions canoniques et donne un accès direct aux vingt-sept études. | [`index.html#evangile`](index.html#evangile) |

Le détail de chaque projet (méthode, sources, conventions, couverture, audits) se trouve dans son
propre README : [`CoramDeo/README.md`](CoramDeo/README.md) et [`Evangile/README.md`](Evangile/README.md).
Les conventions de production d'Evangile sont dans [`Evangile/AGENTS.md`](Evangile/AGENTS.md).

## Structure

```
SolaScriptura/
├── index.html                portail web unifié (CoramDeo et Évangile)
├── README.md
├── LICENSE                   licence de tout le dépôt
├── .gitattributes            fins de ligne LF et binaires protégés
├── .gitignore                caches, artefacts temporaires et sources protégées
├── .github/workflows/        intégration continue (Ubuntu + Windows)
├── assets/                   navigation globale et thèmes partagés (nav.css, nav.js)
├── scripts/                  orchestrateur de vérification global (verify_all.py)
├── tests/                    tests automatisés de la couche Web partagée
├── CoramDeo/
│   ├── 1 - Vision/           bibliologie, christologie, pneumatologie, ecclésiologie
│   ├── 2 - Mission/          Trinité, autrui, travail, héritage
│   ├── 3 - Pérégrination/    avant-propos, puis un dossier par livre (01 - Genèse … 66 - Apocalypse)
│   │   └── 00 - Avant-propos/Puritains/   programme académique d'études puritaines (2e/3e cycle : .html, .md, .pdf)
│   ├── tools/                génération et contrôle (Python)
│   ├── .claude/skills/       skills sermon-research et sermon-series
│   └── LICENSE
└── Evangile/
    ├── README.md                   théologie biblique thématique appliquée aux corpus, table des 27 livres et méthode
    ├── AGENTS.md                   conventions de production du dossier
    ├── 01 - Matthieu/ … 05 - Actes/            Évangiles et Actes (5 livres, 117 sermons)
    ├── 06 - Romains/ … 18 - Philémon/          Épîtres de Paul (13 livres, 87 sermons)
    ├── 19 - Hébreux/ … 26 - Jude/              Épîtres générales (8 livres, 34 sermons)
    ├── 27 - Apocalypse/                        Apocalypse (1 livre, 22 sermons)
    │   └── (chaque livre : 4 × N + 7 fichiers; 27/27 livres au complet, 260 sermons, 1 229 fichiers)
    │       ├── index.html                      portail autonome de l'étude
    │       ├── Plan-Serie-<Livre>-<Plage>.md   plan de série (et PDF)
    │       ├── Sommaire/                       recherche sur le livre entier (MD, HTML, PDF, JSON)
    │       └── NN-<Livre>-<n>/                 une recherche par chapitre (MD, HTML, PDF, JSON)
    └── .agents/skills/etude-livre/             skill locale et outil CLI etude_livre.py
```

## Consultation

Les pages sont des fichiers HTML autonomes : il suffit d'ouvrir [`index.html`](index.html) à la
racine du dépôt dans un navigateur, sans serveur ni installation (ou directement
[`index.html#coram-deo`](index.html#coram-deo) / [`index.html#evangile`](index.html#evangile)). Les
recherches existent aussi en Markdown, lisible directement sur GitHub, et en PDF pour l'impression.

## Production et contrôle

Les recherches et les pages ont été produites avec Claude Code (Anthropic) et, pour l'ajout de Matthieu, de Marc, de Luc, de Jean, des Actes, des épîtres de Pierre, de Jean et de Jude ainsi que de l'Apocalypse dans `Evangile/`, avec Antigravity (Google), à partir de skills
versionnés (`CoramDeo/.claude/skills/`, `Evangile/.agents/skills/etude-livre/`), sous la direction
de l'auteur, qui en a fixé le cadre théologique, les sources autorisées et les règles de
vérification. La portée des relectures et des audits est documentée dans chaque projet.

Le dépôt dispose d'un orchestrateur de vérification global en lecture seule (`scripts/verify_all.py`)
et d'une intégration continue GitHub Actions (`.github/workflows/verify.yml`, matrice Ubuntu +
Windows) vérifiant l'hygiène EOL/BOM, les liens/ancres, les contrastes WCAG AA, toutes les portes
`Evangile/` et `CoramDeo/`, les suites `pytest` et la suite navigateur Chrome CDP :

```bash
python -B scripts/verify_all.py --all
```

Les contrôles de CoramDeo peuvent aussi se lancer directement depuis `CoramDeo/` avec Python 3 (et
`reportlab` pour régénérer les PDF) :

```bash
python tools/pages.py --selftest
python tools/check.py
```

Ceux d'Evangile se lancent depuis `Evangile/`, un dossier de livre étudié à la fois : `verify` contrôle les
`4 × N + 7` fichiers attendus, l'absence de tiret cadratin et les liens et ancres du portail et du
plan de série.

```bash
python .agents/skills/etude-livre/scripts/etude_livre.py verify --book "Luc" --book-dir "03 - Luc" --output "$TEMP/verify-luc.json"
```

Les dérivés `.md`, `.html` et `.pdf` des recherches d'Evangile sont produits depuis leur `.json` par
le générateur `generate.py` de la skill `sermon-research` de l'auteur, qui vit hors dépôt
(`%USERPROFILE%\.gemini\config\skills\sermon-research\`) : le dépôt seul ne suffit pas à les
régénérer (voir `Evangile/.agents/skills/etude-livre/SKILL.md`).

## Licence

Une licence unique couvre tout le dépôt, CoramDeo et Evangile compris : texte complet dans
[`LICENSE`](LICENSE).

- **Contenu** (pages, recherches, plans de série, présentations) :
  [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/deed.fr), © 2026 André-Guy
  Bruneau.
- **Code** (fichiers `*.py`, `*.css`, `*.js`, `*.mjs`, `assets/`, `Evangile/assets/`, `CoramDeo/assets/`, `CoramDeo/tools/`, `CoramDeo/.claude/`, `Evangile/.agents/`, `scripts/`, `tests/`) : MIT.
- **Exclus** : la confession de foi et les logos appartiennent à leurs titulaires, et les
  citations bibliques et celles de John MacArthur restent sous le droit de leurs éditeurs.

**Réserve.** Les pages condensent et paraphrasent des ouvrages protégés. La licence CC ne vaut que
pour l'apport propre de l'auteur, dans les limites de l'utilisation équitable. Il faut obtenir
l'avis des éditeurs concernés avant toute republication publique.
