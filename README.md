# Sola Scriptura

Ressources d'étude biblique et de préparation de prédication expositive d'André-Guy Bruneau, dans
un cadre baptiste réformé conforme à la théologie de John MacArthur, sur le texte de la Nouvelle
Édition de Genève 1979 (NEG79).

| Projet | Contenu | Point d'entrée |
|---|---|---|
| [`CoramDeo/`](CoramDeo) | Ressource de l'Église Baptiste de Charlesbourg (Québec) en trois volets : **Vision** (4 traités de doctrine), **Mission** (4 pages sur la vie de l'homme racheté) et **Pérégrination** (886 péricopes en exposition suivie : le Nouveau Testament au complet, 27 livres et 848 péricopes, et 38 péricopes de l'Ancien Testament en trois séries : Genèse 1-11, Psaume 19, Psaume 119). | [`CoramDeo/index.html`](CoramDeo/index.html) |
| [`EgliseApostolique/`](EgliseApostolique) | Étude fondée sur l'**Église Apostolique**, réunissant **Luc** (`00 - Luc/` et `01 - Actes/`, en préparation), **Paul** (les treize épîtres dans l'ordre chronologique de rédaction selon MacArthur, prolongées par **Hébreux**) et **Jacques** (17 livres au total, dont 15 étudiés de Galates à Jacques) : pour chaque livre étudié, une recherche globale, une recherche par chapitre (105 au total), un plan de série à raison d'un sermon par chapitre et un portail HTML. S'y ajoute une page d'accueil qui présente le corpus apostolique, une synthèse historique sur la vie de Paul et mène aux études. | [`EgliseApostolique/index.html`](EgliseApostolique/index.html) |

Le détail de chaque projet (méthode, sources, conventions, couverture, audits) se trouve dans son
propre README : [`CoramDeo/README.md`](CoramDeo/README.md) et [`EgliseApostolique/README.md`](EgliseApostolique/README.md).
Les conventions de production d'EgliseApostolique sont dans [`EgliseApostolique/AGENTS.md`](EgliseApostolique/AGENTS.md).

## Structure

```
SolaScriptura/
├── README.md
├── LICENSE                   licence de tout le dépôt
├── .gitattributes            PDF et images traités en binaire
├── .gitignore                caches Python
├── CoramDeo/
│   ├── index.html            index de navigation
│   ├── 1 - Vision/           bibliologie, christologie, pneumatologie, ecclésiologie
│   ├── 2 - Mission/          Trinité, autrui, travail, héritage
│   ├── 3 - Pérégrination/    avant-propos, puis un dossier par livre (01 - Genèse … 66 - Apocalypse)
│   ├── tools/                génération et contrôle (Python)
│   ├── .claude/skills/       skills sermon-research et sermon-series
│   └── LICENSE
└── EgliseApostolique/
    ├── index.html            accueil : Église Apostolique (Luc, Paul, Jacques), vie de Paul, accès aux 17 livres
    ├── 00 - Luc/             Évangile selon Luc (en préparation)
    ├── 01 - Actes/           Actes des Apôtres (en préparation)
    ├── 02 - Galates/ … 16 - Jacques/
    │   ├── index.html        portail de l'étude
    │   ├── Plan-Serie-*.md   plan de série (et PDF)
    │   ├── Sommaire/         recherche sur le livre entier
    │   └── NN-<Livre>-N/     une recherche par chapitre (MD, HTML, PDF, JSON)
    └── .agents/skills/etude-livre/
```

## Consultation

Les pages sont des fichiers HTML autonomes : il suffit d'ouvrir un `index.html` dans un navigateur,
sans serveur ni installation (`CoramDeo/index.html` ou `EgliseApostolique/index.html` pour commencer). Les recherches existent aussi en Markdown, lisible directement sur
GitHub, et en PDF pour l'impression.

## Production et contrôle

Les recherches et les pages ont été produites avec Claude Code (Anthropic) à partir de skills
versionnés (`CoramDeo/.claude/skills/`, `EgliseApostolique/.agents/skills/etude-livre/`), sous la direction
de l'auteur, qui en a fixé le cadre théologique, les sources autorisées et les règles de
vérification. La portée des relectures et des audits est documentée dans chaque projet.

Le dépôt n'a pas d'intégration continue. Les contrôles de CoramDeo se lancent localement, depuis
`CoramDeo/`, avec Python 3 (et `reportlab` pour régénérer les PDF) :

```bash
python tools/pages.py --selftest
python tools/check.py
```

Ceux d'EgliseApostolique se lancent depuis `EgliseApostolique/`, un dossier de livre à la fois : `verify` contrôle les
`4 × N + 7` fichiers attendus, l'absence de tiret cadratin et les liens et ancres du portail et du
plan de série.

```bash
python .agents/skills/etude-livre/scripts/etude_livre.py verify --book "Galates" --book-dir "02 - Galates" --output "$TEMP/verify-galates.json"
```

Les dérivés `.md`, `.html` et `.pdf` des recherches d'EgliseApostolique sont produits depuis leur `.json` par
le générateur `generate.py` de la skill `sermon-research` de l'auteur, qui vit hors dépôt
(`%USERPROFILE%\.gemini\config\skills\sermon-research\`) : le dépôt seul ne suffit pas à les
régénérer (voir `EgliseApostolique/.agents/skills/etude-livre/SKILL.md`).

## Licence

Une licence unique couvre tout le dépôt, CoramDeo et EgliseApostolique compris : texte complet dans
[`LICENSE`](LICENSE).

- **Contenu** (pages, recherches, plans de série, présentations) :
  [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/deed.fr), © 2026 André-Guy
  Bruneau.
- **Code** (fichiers `*.py`, `CoramDeo/tools/`, `CoramDeo/.claude/`, `EgliseApostolique/.agents/`) : MIT. Les
  polices de `CoramDeo/.claude/shared/fonts/` restent sous SIL OFL 1.1.
- **Exclus** : la confession de foi et les logos appartiennent à leurs titulaires, et les
  citations bibliques et celles de John MacArthur restent sous le droit de leurs éditeurs.

**Réserve.** Les pages condensent et paraphrasent des ouvrages protégés. La licence CC ne vaut que
pour l'apport propre de l'auteur, dans les limites de l'utilisation équitable. Il faut obtenir
l'avis des éditeurs concernés avant toute republication publique.
