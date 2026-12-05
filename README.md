# Sola Scriptura

Ressources d'étude biblique et de préparation de prédication expositive d'André-Guy Bruneau, dans
un cadre baptiste réformé conforme à la théologie de John MacArthur, sur le texte de la Nouvelle
Édition de Genève 1979 (NEG79).

| Projet | Contenu | Point d'entrée |
|---|---|---|
| [`CoramDeo/`](CoramDeo) | Ressource de l'Église Baptiste de Charlesbourg (Québec) en trois volets : **Vision** (4 traités de doctrine), **Mission** (4 pages sur la vie de l'homme racheté) et **Pérégrination** (886 péricopes en exposition suivie : le Nouveau Testament au complet, 27 livres et 848 péricopes, et 38 péricopes de l'Ancien Testament en trois séries : Genèse 1-11, Psaume 19, Psaume 119). | [`CoramDeo/index.html`](CoramDeo/index.html) |
| [`Evangile/`](Evangile) | Étude consacrée à l'**Évangile** sur l'ensemble des **27 livres du Nouveau Testament** dans l'ordre canonique (`01 - Matthieu/` à `27 - Apocalypse/`, 260 chapitres au total) : **26 études complètes** (les quatre Évangiles Matthieu, Marc, Luc et Jean, les Actes, les treize épîtres de Paul et les huit épîtres générales, soit tous les livres historiques et les vingt et une épîtres du Nouveau Testament au complet; 238 chapitres / sermons) et **1 dossier prêt** pour l'étude à venir (Apocalypse; 22 chapitres). Pour chaque livre étudié : une recherche globale, une recherche par chapitre, un plan de série à raison d'un sermon par chapitre et un portail HTML. S'y ajoute une page d'accueil qui présente l'ensemble du Nouveau Testament, une synthèse historique sur la vie de Paul et mène aux études. | [`Evangile/index.html`](Evangile/index.html) |

Le détail de chaque projet (méthode, sources, conventions, couverture, audits) se trouve dans son
propre README : [`CoramDeo/README.md`](CoramDeo/README.md) et [`Evangile/README.md`](Evangile/README.md).
Les conventions de production d'Evangile sont dans [`Evangile/AGENTS.md`](Evangile/AGENTS.md).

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
└── Evangile/
    ├── index.html            accueil : Nouveau Testament (27 livres), vie de Paul, accès aux études
    ├── 01 - Matthieu/ … 27 - Apocalypse/   27 livres du NT (26 étudiés : 238 chapitres / sermons, 1 134 fichiers; 1 à venir)
    │   ├── index.html        portail de l'étude
    │   ├── Plan-Serie-*.md   plan de série (et PDF)
    │   ├── Sommaire/         recherche sur le livre entier
    │   └── NN-<Livre>-N/     une recherche par chapitre (MD, HTML, PDF, JSON)
    └── .agents/skills/etude-livre/
```

## Consultation

Les pages sont des fichiers HTML autonomes : il suffit d'ouvrir un `index.html` dans un navigateur,
sans serveur ni installation (`CoramDeo/index.html` ou `Evangile/index.html` pour commencer). Les recherches existent aussi en Markdown, lisible directement sur
GitHub, et en PDF pour l'impression.

## Production et contrôle

Les recherches et les pages ont été produites avec Claude Code (Anthropic) et, pour l'ajout de Matthieu, de Marc, de Luc, de Jean, des Actes et des épîtres de Pierre, de Jean et de Jude dans `Evangile/`, avec Antigravity (Google), à partir de skills
versionnés (`CoramDeo/.claude/skills/`, `Evangile/.agents/skills/etude-livre/`), sous la direction
de l'auteur, qui en a fixé le cadre théologique, les sources autorisées et les règles de
vérification. La portée des relectures et des audits est documentée dans chaque projet.

Le dépôt n'a pas d'intégration continue. Les contrôles de CoramDeo se lancent localement, depuis
`CoramDeo/`, avec Python 3 (et `reportlab` pour régénérer les PDF) :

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
- **Code** (fichiers `*.py`, `CoramDeo/tools/`, `CoramDeo/.claude/`, `Evangile/.agents/`) : MIT.
- **Exclus** : la confession de foi et les logos appartiennent à leurs titulaires, et les
  citations bibliques et celles de John MacArthur restent sous le droit de leurs éditeurs.

**Réserve.** Les pages condensent et paraphrasent des ouvrages protégés. La licence CC ne vaut que
pour l'apport propre de l'auteur, dans les limites de l'utilisation équitable. Il faut obtenir
l'avis des éditeurs concernés avant toute republication publique.
