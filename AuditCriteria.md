# Critères d'audit détaillé du code · Sola Scriptura

Référentiel de validation pour conduire un audit exhaustif, déterministe et vérifiable par preuve réelle de l'ensemble du code, des gabarits, des feuilles de style, de l'outillage de génération et des pipelines de données du dépôt `SolaScriptura`.

---

## 1. Périmètre vérifié et règles d'exécution de l'audit

### 1.1 Inventaire technique cible (4 219 fichiers hors `.git/` et `__pycache__/`)

| Couche | Volume | Composants et emplacements exacts |
|---|---:|---|
| **Python (`.py`)** | 17 | `CoramDeo/tools/` (`pages.py`, `regen.py`, `check.py`, `modernize.py`, `nav.py`, `series.py`, `sources.py`, `attributions.py`) · `CoramDeo/.claude/` (`shared/pdf_utils.py`, `skills/sermon-research/assets/generate-pdf.py`, `skills/sermon-series/assets/generate-pdf.py`) · `CoramDeo/3 - Pérégrination/00 - Avant-propos/` (`extract_nt.py`, `extract_at.py`, `md-to-pdf.py`) · `Evangile/.agents/skills/etude-livre/scripts/` (`etude_livre.py`, `nav_evangile.py`, `render_leaves.py`) |
| **JavaScript (`.js` + inline)** | 3 + 1 | `assets/nav.js` · `Evangile/assets/evangile.js` · `CoramDeo/assets/coramdeo.js` · script applicatif embarqué dans `CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/Puritains.html` |
| **CSS (`.css` + inline)** | 3 + 2 | `assets/nav.css` · `Evangile/assets/evangile.css` · `CoramDeo/assets/coramdeo.css` · bloc `<style>` dédié de `Puritains.html` · `PLAN_PDF_CSS` dans `etude_livre.py` |
| **HTML (`.html`)** | 1 242 | `index.html` racine (`1`, `body.ev-home`) · `CoramDeo/` publiées (`924` `index.html` : `8` `body.cd-treatise`, `30` `body.cd-intro`, `886` `body.cd-pericope`) · `Puritains.html` (`1`, `body.cd-treatise`) · gabarits `.claude/` (`2`, `body.cd-pericope`) · portails `Evangile/` (`27`, `body.ev-portal`) · feuilles `Evangile/` (`287`, `body.ev-leaf`) |
| **Données JSON (`.json`)** | 347 | Recherches canoniques `Evangile/` (`287`) · spécifications de portails `Evangile/.agents/skills/etude-livre/specs/*.portal.json` (`27` + `1` exemple) · plans `CoramDeo/.../Serie.json` (`30`) · `CoramDeo/tools/gty-index.json` (`1`) · `CoramDeo/tools/couverture.json` (`1`) |
| **Dérivés et médias** | 2 601 | Markdown `.md` (`1 272`) · PDF `.pdf` (`1 265`) · images `.webp` (`32`), `.avif` (`31`), `.jpeg` (`1`) |
| **Gouvernance & Git** | 6 | `.gitattributes` (racine + `CoramDeo/`) · `.gitignore` (racine + `CoramDeo/`) · `LICENSE` (racine + `CoramDeo/`) |

### 1.2 Exigences méthodologiques (régime Production)

- **Exhaustivité sans filtre de gravité** : rapporter chaque constat, du blocage critique à l'écart mineur de typage, de spécificité CSS, d'accessibilité ou de duplication.
- **Preuve exécutée obligatoire** : aucun critère n'est validé par simple lecture statique lorsqu'une commande, un test d'idempotence, une analyse DOM/AST ou un rendu navigateur headless permet de le prouver.
- **Zéro contournement** : refuser tout commentaire-alibi, toute exception avalée silencieusement (`except Exception: pass`), toute suppression de lint (`# noqa`, `@ts-ignore`) masquant une cause racine, et tout `!important` compensant un ordre de cascade défectueux.
- **Taxonomie des constats** :
  - `CRITIQUE` : corruption de données ou de PDF, perte de contenu lors d'une régénération, faille XSS/injection DOM, lien ou actif brisé, page illisible ou inaccessible au clavier, fuite de source protégée.
  - `MAJEUR` : non-idempotence d'un script, dérive entre source canonique et dérivé, contraste sous WCAG AA, rupture de mise en page (`320 px` à `2560 px` ou `@media print`), erreur runtime JS/Python sur cas limite, angle mort d'un vérificateur existant.
  - `MINEUR` : code mort, duplication entre scripts, règle CSS obsolète, absence d'annotation de type, incohérence de nommage ou micro-défaut typographique.

---

## 2. Architecture des pipelines, sources de vérité et idempotence (`ARCH`)

Le dépôt repose sur cinq flux de dérivation distincts. L'audit doit prouver l'absence de dérive et l'idempotence stricte de chacun.

- [ ] **`ARCH-01` · Respect des sources canoniques par sous-système**
  - *Péricopes `CoramDeo` (886 dossiers)* : `index.html` est l'unique source canonique; `Recherche-*.md` porte `<!-- source_hash: <16 hex> -->` et `Recherche-*.pdf` porte `/Keywords (<16 hex>)` correspondant exactement à `pages.source_hash(pages.extract(html))`.
  - *Introductions `CoramDeo` (30 dossiers)* : `00 - Introduction/Recherche.md` est la source de `Recherche.pdf` (`regen.py --intros`), et `Serie.json` est la source de `Serie.md` et `Serie.pdf` (`series.py`), tous estampillés `source_hash`.
  - *Recherches `Evangile` (287 feuilles)* : `Recherche-MacArthur-*.json` est l'unique source de vérité de `.html` (`render_leaves.py`), `.md` et `.pdf` (`generate.py` externe). Vérifier qu'aucune modification manuelle dans `.html` ou `.md` n'a divergé du `.json`.
  - *Portails `Evangile` (27 livres)* : vérifier la bijection sans perte entre `Evangile/<Rang> - <Livre>/index.html` et `Evangile/.agents/skills/etude-livre/specs/<rang>-<slug>.portal.json` (`extract-portals` suivi de `build-portals` + `nav` doit produire un diff Git vide).
  - *Plans `Evangile` (27 livres) et Avant-propos `CoramDeo` (3 dossiers)* : vérifier que chaque `.pdf` est à jour par rapport à son `.md` source (`Plan-Serie-*.md`, `PrecisDicipulat.md`, `PlanEvangélisation.md`, `Puritains/Puritains.md`) et que `Puritains.html` et `Puritains.md` ne présentent aucune divergence de structure ou de chiffres.

- [ ] **`ARCH-02` · Préservation du contrat DOM de `CoramDeo/tools/pages.py`**
  - Sur les 886 péricopes et les 2 gabarits `.claude/`, la balise `<main>` doit rester strictement nue (`<main>` sans aucun attribut `id`, `class` ou `tabindex` statique).
  - Vérifier que `modernize.py` et `CoramDeo/tools/nav.py` ne modifient aucun des 886 `source_hash` calculés par `pages.py`.

- [ ] **`ARCH-03` · Idempotence complète des transformateurs en lot**
  - L'exécution de `python tools/modernize.py --check`, `python tools/nav.py --check` (depuis `CoramDeo/`), `python .agents/skills/etude-livre/scripts/nav_evangile.py --dry-run` et `render_leaves.py` suivi de `git diff` (depuis `Evangile/`) doit rapporter `0` fichier modifié.
  - Une double exécution consécutive de tout script d'écriture (`regen.py --footers`, `series.py`, `build-portals`, `render_leaves.py`) doit être un point fixe exact octet pour octet (fins de ligne LF comprises).

- [ ] **`ARCH-04` · Dépendances hors dépôt et reproductibilité du build**
  - Documenter et auditer le couplage avec les deux ressources non versionnées : `CORAMDEO_SOURCES` (`extract_nt.py`, `extract_at.py`, `sources.py`, `attributions.py`) et `%USERPROFILE%\.gemini\config\skills\sermon-research\assets\generate.py` (y compris l'écart documenté sur les slugs sans accents `Ephesiens`, `Philemon`, `1-Timothee`, `2-Timothee`, `Hebreux`).
  - Vérifier le comportement dégradé propre (message d'erreur explicite et code de sortie non nul, sans trace brute ni corruption partielle) lorsque `CORAMDEO_SOURCES`, `reportlab`, `fitz` (PyMuPDF), `pandoc` ou Chrome/Edge sont absents.

- [ ] **`ARCH-05` · Couverture des angles morts de l'outillage de contrôle actuel**
  - Auditer explicitement tout ce que `CoramDeo/tools/check.py` et `etude_livre.py verify` ne vérifient pas aujourd'hui :
    1. Le portail racine `index.html` et `README.md` racine (aucun script de vérification dédié).
    2. `CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/Puritains.html` (exclu de `check.py` qui ne cherche que `**/index.html`).
    3. Les cibles d'ancres `#fragment` dans `CoramDeo/` (`check_links` tronque `#` sans vérifier l'existence de l'`id` cible).
    4. Les liens, ancres internes `#t<k>-<slug>` et dérivation `.json` -> `.html`/`.md`/`.pdf` à l'intérieur des `287` feuilles de recherche d'`Evangile/`.
    5. Les liens Markdown et ancres dans `Plan-Serie-*.md` (où les fragments `#` sont ignorés) et dans les `.md` de `00 - Avant-propos/`.
    6. La concordance exacte entre les unités de `Serie.json` (`pericope_division`) et les sous-dossiers de péricopes réellement présents sur disque dans chaque livre de `CoramDeo/`.

---

## 3. Code Python : robustesse, sûreté et maintenabilité (`PY`)

Cibles : les `17` fichiers `.py` du dépôt.

- [ ] **`PY-01` · Fragilité du parsing HTML et Markdown par expressions régulières**
  - Auditer chaque regex d'extraction ou d'injection dans `pages.py`, `check.py`, `modernize.py`, `CoramDeo/tools/nav.py`, `series.py`, `sources.py`, `attributions.py`, `etude_livre.py`, `nav_evangile.py`, `render_leaves.py` et `md-to-pdf.py`.
  - Vérifier les hypothèses implicites d'indentation (ex. `\n  </article>` et `\n    </div>` dans `pages.py`), de balises imbriquées de même nom (`<div>`, `<section>`, `<article>`), d'ordre des attributs HTML, de guillemets simples vs doubles et de retours chariot `\r\n` vs `\n`.

- [ ] **`PY-02` · Échappement XML/HTML dans les générateurs PDF ReportLab et HTML**
  - ReportLab `Paragraph()` interprète son entrée comme du balisage XML interne : vérifier dans `CoramDeo/.claude/skills/sermon-research/assets/generate-pdf.py`, `sermon-series/assets/generate-pdf.py`, `shared/pdf_utils.py` et `md-to-pdf.py` que les caractères `&`, `<`, `>` issus des champs JSON ou Markdown sont systématiquement échappés (ou les balises autorisées `<b>`, `<i>`, `<u>`, `<a href="...">` validées et équilibrées) avant construction du `Paragraph`.
  - Vérifier dans `render_leaves.py` (`h()`, `attr()`), `etude_livre.py` (`render_portal_html`), `nav_evangile.py` et `CoramDeo/tools/nav.py` (`esc()`) qu'aucun champ texte ou attribut `data-search` / `href` / `title` ne permet d'injecter du HTML non échappé ou des entités doublement échappées (`&amp;amp;`).

- [ ] **`PY-03` · Gestion des erreurs, validation des arguments CLI et codes de sortie**
  - Vérifier que chacun des 17 scripts valide `sys.argv` proprement (sans `IndexError` brut lorsque lancé sans argument ou avec `--help`, notamment `sources.py`, `md-to-pdf.py`, `attributions.py`, `extract_nt.py`).
  - Bannir les captures silencieuses trop larges (`except Exception: continue` / `pass` dans `pdf_utils.py:_register_unicode_serif` et `etude_livre.py:cmd_collect`) lorsqu'elles masquent des erreurs de lecture, de parsing ou de réseau; journaliser clairement sur `sys.stderr` et retourner un code de sortie `!= 0` en cas d'échec.

- [ ] **`PY-04` · Fichiers temporaires, concurrence d'E/S et encodage**
  - Vérifier que tout fichier ouvert en lecture/écriture déclare explicitement `encoding="utf-8"` et gère de manière cohérente `newline="\n"` (éviter le mélange CRLF/LF entre `regen.py` qui passe `newline=""` et `modernize.py`/`nav.py` qui passent `newline="\n"`).
  - Auditer la création et le nettoyage des fichiers temporaires : dans `etude_livre.py:render_pdf_from_md`, `plan-<stem>.css` et `plan-<stem>.html` sont écrits à emplacement fixe dans `tempfile.gettempdir()` sans bloc `try/finally` de suppression (risque de résidus et de collision en exécution parallèle).
  - Vérifier que l'écriture sur disque sous Windows gère les verrous transitoires ou utilise une écriture atomique (fichier temporaire + `os.replace`) pour éviter de tronquer un HTML/JSON en cas d'interruption.

- [ ] **`PY-05` · Sous-processus externes et portabilité multiplateforme**
  - Dans `etude_livre.py:render_pdf_from_md`, auditer les appels `subprocess.run` vers `pandoc` et Chrome/Edge headless : ajout d'un `timeout` explicite, résolution portable du binaire navigateur (`shutil.which`, variables d'environnement, chemins macOS/Linux au-delà des deux chemins `C:\Program Files...` codés en dur), et nettoyage préalable sûr du PDF cible.

- [ ] **`PY-06` · Robustesse du client HTTP et de la collecte (`etude_livre.py`)**
  - Auditer `HttpClient` : validation des certificats TLS par défaut, gestion de `Retry-After` lors d'un `HTTP 429` (`RateLimitError`), encodage sûr des paramètres d'URL, détection des pages d'erreur ou de blocage renvoyées avec `HTTP 200` (ex. dans `cmd_lexicon`, le repli `clean_inline(raw)[:2000]` écrit silencieusement du bruit HTML de page entière dans le JSON lexical si la regex Thayer/BDB échoue).

- [ ] **`PY-07` · Déterminisme binaire des PDF et gestion des polices Unicode**
  - Vérifier que `rl_config.invariant = 1` est activé dans tous les points d'entrée ReportLab (`generate-pdf.py` exécutés directement en CLI, `md-to-pdf.py`, pas uniquement via `regen.py` et `series.py`) afin d'éliminer tout churn Git d'horodatage ou d'identifiants internes PDF.
  - Auditer `_register_unicode_serif()` (`pdf_utils.py`) et `winansi_safe()` (`md-to-pdf.py`) : vérifier qu'aucun glyphe grec, hébreu, translittéré à macron (`ā`, `ē`, `ī`, `ō`, `ū`, `ḥ`, `ṣ`, `š`, `ʾ`, `ʿ`, `ṭ`) ou symbole typographique ne produit de caractère `?` silencieux ou de glyphe `.notdef` (carré vide) selon l'OS.

- [ ] **`PY-08` · Duplication, qualité statique (`ruff` / `mypy`) et tests unitaires**
  - Recenser et évaluer la duplication des tables canoniques des livres bibliques (`etude_livre.BOOKS_TABLE`, `nav_evangile.NT_BOOKS`, `sources.BOOKS`, `extract_nt.BOOKS`, `assets/nav.js:NT_BOOKS`) et des utilitaires dupliqués (`preposition_de`, `sermon_code`, `_write_text_retry`, échappements Markdown).
  - Valider l'ensemble des 17 fichiers avec `ruff check` (zéro avertissement non justifié) et vérifier la cohérence du typage statique (`mypy` sur `Evangile/.agents/skills/etude-livre/scripts/`).
  - Vérifier et étendre la couverture des `--selftest` (`pages.py`, `sources.py`, `sermon-research/assets/generate-pdf.py`) aux cas limites : livres à chapitre unique (`Philémon`, `2 Jean`, `3 Jean`, `Jude`), décalage de suscription du `Psaume 19` (`PSALM_TITLE_SHIFT`), numérotation à 3 chiffres (`Luc` 129 péricopes, `Psaume 119`), sous-versets (`13:4d-5c`), charnières inter-chapitres et `extract_portal_spec` / `render_portal_html`.

---

## 4. HTML sémantique, contrats DOM et intégrité des liens (`HTML`)

Cibles : les `1 242` fichiers `.html` (6 familles de pages).

- [ ] **`HTML-01` · Autonomie hors ligne stricte (`0` ressource réseau à l'exécution)**
  - Vérifier sur les 1 242 fichiers HTML (et les 3 fichiers CSS / 3 fichiers JS) l'absence totale de requête réseau externe au chargement : aucun `<link href="http...">`, `<script src="http...">`, `<img src="http...">`, `@import url("http...")`, Google Fonts, CDN, `fetch()`, `XMLHttpRequest`, `navigator.sendBeacon` ou WebSocket.
  - Tester l'ouverture directe en protocole `file://`, sous `http://localhost` et sous un sous-chemin de type GitHub Pages (`/SolaScriptura/`).

- [ ] **`HTML-02` · Résolution à 100 % des liens relatifs, images, PDF et sensibilité à la casse**
  - Résoudre chaque attribut `href`, `src` et `srcset` relatif des 1 242 pages HTML et des 1 272 fichiers Markdown contre le système de fichiers réel **avec comparaison sensible à la casse** (Windows masque les erreurs de casse `LogoEBC.avif` vs `logoebc.avif` qui provoquent des `HTTP 404` sur GitHub Pages/Linux).
  - Vérifier le percent-encoding UTF-8 systématique des segments comportant espaces, accents, apostrophes ou parenthèses (`%20`, `%C3%A9`, `%27`, `%28`, `%29`).

- [ ] **`HTML-03` · Unicité des `id` et résolution exhaustive des ancres (`#fragment`)**
  - Sur chacune des 1 242 pages HTML, vérifier qu'aucun attribut `id="..."` n'est vide ni dupliqué.
  - Vérifier que chaque lien interne `href="#ancre"` et chaque lien inter-pages `href="cible.html#ancre"` pointe vers un `id` existant dans le document cible (y compris les ancres générées `#t1-...`, `#mot-1`, `#sermon-1`, `#bloc-1`, `#livre-01`, `#coramdeo-nt`, `#evangile`, `#avant-propos`, `#hero`, `#contenu`).

- [ ] **`HTML-04` · Conformité des marqueurs d'injection `SS:*` et `CD:*` et profondeur `data-ss-root`**
  - Vérifier sur toutes les pages que `<html lang="fr" data-ss-root="...">` pointe exactement vers la racine du dépôt (`""` à la racine, `"../../"` sur les portails `Evangile/`, `"../../../"` sur Vision/Mission et feuilles `Evangile/`, `"../../../../"` sur Introductions, Péricopes et `Puritains.html`).
  - Vérifier la présence, l'ordre et la non-duplication des blocs `SS:HEAD`, `SS:BAR`, `SS:SUBBAR`, `SS:CRUMB`, `SS:LAYOUT_START`/`END`, `SS:PAGER`, `SS:DIALOGS`, `SS:SCRIPT` et `CD:INTRO_TOOLS`, ainsi que l'alignement des pages maintenues hors pipeline (`index.html` racine et `Puritains.html`).

- [ ] **`HTML-05` · Validité HTML5, métadonnées `<head>` et hiérarchie des titres**
  - Vérifier sur les 1 242 pages : `<!doctype html>`, `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`, `<meta name="color-scheme" ...>`, `<meta name="text-scale" content="scale">`, `<title>` non vide et distinctif, `<meta name="description">`, `<meta name="author">`.
  - Vérifier l'unicité de `<h1>` par page et l'absence de saut hiérarchique illégal dans les niveaux de titres (`h1` -> `h2` -> `h3` -> `h4` -> `h5`), ainsi que la validité d'imbrication des éléments (`<figure>` / `<blockquote>` / `<figcaption>`, `<dl>` / `<div>` / `<dt>` / `<dd>`, `<ul role="list">`, `<table class="mots|ev-table|pur-table">`).

- [ ] **`HTML-06` · Balisage linguistique (`lang`) et sécurité des liens externes**
  - Vérifier que les termes et citations en langue étrangère portent le bon attribut `lang` (`lang="la"` sur *Sola Scriptura*, *Coram Deo*, *Soli Deo Gloria*; `lang="en"` sur les titres de sermons GTY et ouvrages anglais; `lang="el"` et `lang="he"` sur les translittérations grecques et hébraïques), et auditer les faux positifs ou omissions éventuels de `_classify_italic_lang()` dans `render_leaves.py` ainsi que l'absence d'attribut `lang` sur `<span class="mot-gr">` dans `CoramDeo/`.
  - Vérifier que tout lien externe (`http://` ou `https://`) utilise `https://`, appartient à la liste blanche documentée (`ebcharlesbourg.com`, `ftscriptura.com`, `gty.org`, `myopenbible.com`, `creativecommons.org`) et comporte `rel="noopener"` dès que `target="_blank"` est présent.
  - Confirmer l'absence totale de lien HTML pointant vers un fichier `.md` sur l'ensemble des 1 242 pages web.

---

## 5. Architecture CSS, design system MWG, thèmes et impression (`CSS`)

Cibles : `assets/nav.css` (1 798 l.), `Evangile/assets/evangile.css` (4 098 l.), `CoramDeo/assets/coramdeo.css` (1 464 l.), `<style>` de `Puritains.html` et `PLAN_PDF_CSS`.

- [ ] **`CSS-01` · Cascade, conflits de spécificité, `!important` et code CSS mort**
  - Auditer l'empilement `nav.css` -> `evangile.css` -> `coramdeo.css` (et `<style>` local dans `Puritains.html`).
  - Recenser tous les sélecteurs devenus orphelins dans `nav.css` et `evangile.css` après la migration MWG (p. ex. `body.recherche`, `header.nav`, `nav.barre`, `.grain`, `.vignette`, `.scrollcue`, `.evitement` s'ils n'existent plus dans aucun des 1 242 fichiers HTML) et évaluer le poids CSS inutile chargé sur chaque page.
  - Examiner chaque occurrence de `!important` pour distinguer les surcharges légitimes (`@media print`, `forced-colors`, `.vh`/`.is-hidden`) des correctifs de spécificité évitables.

- [ ] **`CSS-02` · Jetons de couleur et conformité des 5 modes d'affichage**
  - Valider le rendu complet des 6 classes de `<body>` (`ev-home`, `ev-portal`, `ev-leaf`, `cd-treatise`, `cd-intro`, `cd-pericope`) et des composants partagés (`.ss-bar`, `.ss-prefs`, `.ss-modal`, `.ev-subbar`, `.ev-dialog`, `.ss-pager`) dans les 5 régimes :
    1. Thème par défaut *Nuit* (« Black Dark Orange Brûlée »).
    2. Thème *Parchemin* (`html[data-ss-theme="sepia"]`).
    3. Thème *Clair* (`html[data-ss-theme="light"]`).
    4. Contraste renforcé système (`@media (prefers-contrast: more)`).
    5. Couleurs forcées Windows (`@media (forced-colors: active)`).
  - Vérifier la cohérence entre `<meta name="color-scheme" content="dark">` (`dark light` sur `Puritains.html`) et la propriété CSS `color-scheme` sur `:root` et `html[data-ss-theme]` (barres de défilement natives, champs `input[type="search"]`, contrôles `range` et `checkbox`).

- [ ] **`CSS-03` · Typographie, échelle `A-` / `A` / `A+` et garde-fous anti-rivières**
  - Vérifier le respect du plancher typographique (`--ev-label-size: max(0.875rem, 0.72em)`, jamais sous `14 px` pour les étiquettes, badges et métadonnées; attention aux règles résiduelles `.72rem` / `.74rem` dans `nav.css` si non surchargées).
  - Tester les trois tailles `sm` (`A-`), `md` (`A`) et `lg` (`A+`) sur toutes les familles de pages : vérifier la mesure (`60–74 ch`), l'absence de chevauchement d'exposants (`sup`), et le basculement effectif de `text-align: justify; hyphens: auto` vers `text-align: start` sur petits écrans (`<= 30rem`), en `A+` (`<= 36rem`) et dans les conteneurs étroits (`@container ev-card (inline-size < 26rem)`).

- [ ] **`CSS-04` · Responsivité, Reflow WCAG 1.4.10 (`320 px`) et requêtes `@container`**
  - Vérifier l'absence totale de défilement horizontal parasite (`document.documentElement.scrollWidth <= window.innerWidth`) aux largeurs `320 px`, `375 px`, `390 px`, `768 px`, `1024 px`, `1280 px` et `1920 px`, dans les 3 tailles `A-`/`A`/`A+`.
  - Vérifier le repli des tableaux (`.mots`, `.tableau`, `.ev-table`, `.pur-table`) en fiches empilées : alignement exact entre les libellés générés par `td[data-label]::before` (avec JS) et les sélecteurs de secours `:not([data-label]):nth-of-type(...)` (sans JS), y compris en présence d'un `<th scope="row">`.

- [ ] **`CSS-05` · Compatibilité navigateurs (Baseline) et stratégies de repli CSS**
  - Vérifier la dégradation gracieuse sur Chromium, Firefox et Safari (macOS/iOS) pour chaque fonctionnalité CSS récente utilisée : `animation-timeline: scroll(root block)`, `scroll-target-group: auto` / `:target-current`, `@view-transition`, `interpolate-size: allow-keywords`, `@container`, `:has()`, `content-visibility: auto`, `100dvh`, `text-wrap: balance` / `pretty`, et syntaxe alternative `content: "..." / ""` sur `::before`.

- [ ] **`CSS-06` · Feuilles d'impression (`@media print`) sur les 6 familles de pages**
  - Vérifier l'aperçu avant impression / export PDF navigateur sur un échantillon complet (`index.html`, un traité Vision, une introduction `CoramDeo`, une péricope `CoramDeo`, `Puritains.html`, un portail `Evangile`, une feuille `Evangile`) :
    - Fond blanc pur, texte noir/brun contrasté, masquage intégral des barres collantes, filtres, boutons, modales et séparateurs décoratifs.
    - Neutralisation de `content-visibility: auto` et de `container-type: inline-size` (qui bloque la fragmentation multi-pages dans certains moteurs d'impression).
    - Traitement des éléments `<details>` fermés par défaut (`.ev-passage-box` > 5 versets, `.sources`, `.repli`, `.ev-hero-verse`, `.pur-details`) : vérifier si leur contenu doit être imprimé ou demeure tronqué.

---

## 6. JavaScript client, sécurité DOM et résilience (`JS`)

Cibles : `assets/nav.js`, `Evangile/assets/evangile.js`, `CoramDeo/assets/coramdeo.js` et le script inline de `Puritains.html`.

- [ ] **`JS-01` · Dégradation gracieuse sans JavaScript**
  - Désactiver JavaScript et vérifier les 6 familles de pages : visibilité intégrale du contenu (`.reveal` à `opacity: 1`), navigation principale `.ss-bar__links` accessible sur mobile et bureau, fonctionnement du lien `Explorer` (`href="...index.html#recherche"`), ouverture native des `<details>`/`<summary>`, lisibilité des tableaux grâce aux libellés CSS de secours, et fonctionnement de tous les liens vers les PDF et sous-pages.

- [ ] **`JS-02` · Sécurité DOM (XSS, validation `localStorage` et import JSON)**
  - Auditer chaque écriture `innerHTML` dans `assets/nav.js` et `Puritains.html` : confirmer qu'aucune donnée variable n'est concaténée dans `innerHTML`.
  - **Validation des URL issues de `localStorage`** : dans `assets/nav.js` (`STORAGE_LAST = 'ss_last_read'`), `relUrl(last.rel)` affecte `href` sur `.ss-resume__go` et `.ss-modal__resume a`. Vérifier que `last.rel` est validé comme chemin relatif sûr (rejet de tout schéma `javascript:`, `data:`, `vbscript:`, `//` ou `..` sortant de la racine) lorsque `ROOT === ''` sur `index.html`.
  - **Import JSON dans `Puritains.html`** : vérifier la robustesse du lecteur `FileReader` face à un fichier volumineux, malformé, de prototype pollué (`__proto__`, `constructor`) ou contenant des types inattendus dans `modules` et `deliverables`.

- [ ] **`JS-03` · Résolution des chemins (`resolveRoot`, `currentRelFromRoot`) tous environnements**
  - Tester `resolveRoot()`, `relUrl()` et `currentRelFromRoot()` (`assets/nav.js`) sous :
    1. `file:///C:/Github/SolaScriptura/...` (Windows, chemins avec espaces et accents encodés dans `window.location.href`).
    2. `file:///.../SolaScriptura/...` (macOS / Linux).
    3. `http://localhost:8000/...` (racine de domaine).
    4. `https://<hote>/SolaScriptura/...` (sous-répertoire type GitHub Pages).
  - Vérifier que le marque-page « Reprendre la lecture » (`ss_last_read`) enregistre un chemin relatif valide depuis n'importe quelle sous-page et reconstruit un lien fonctionnel sur `index.html` et dans la modale `Ctrl+K`.

- [ ] **`JS-04` · Exactitude du catalogue embarqué `CATALOG` / `NT_BOOKS` (`assets/nav.js`)**
  - Recouper par script les `41` entrées de `CATALOG` dans `assets/nav.js` (`3` sections/docs + `8` Vision/Mission + `3` AT + `27` NT) avec le système de fichiers et la documentation : exactitude de toutes les URL `url`, `cdUrl` et `evUrl`, des compteurs d'onglets (`41`, `8`, `3`, `27`, `3`), du nombre de chapitres (`Evangile`) et du nombre de péricopes (`Coram Deo`) affichés dans `meta`.

- [ ] **`JS-05` · Coordination des barres collantes, scrollspy et sauts d'ancres**
  - Vérifier l'interaction entre `assets/nav.js` (`--ss-bar-h`) et `Evangile/assets/evangile.js` (`--ev-bar-offset`, `--ev-subbar-h`, `--ev-sticky-h`, classe `html.ev-bar-hidden`) :
    - Absence d'oscillation (boucle de redimensionnement / seuil de défilement près du haut ou du bas de page).
    - Non-masquage de la cible lors d'un clic sur la table des matières, le sommaire, une ancre `#sermon-N` ou un chargement initial avec `#hash` dans l'URL.
    - Réapparition immédiate de `.ss-bar` à la prise de focus clavier (`focusin`) ou à l'ouverture de `.ss-prefs` / menu mobile.
  - Tester les deux branches du scrollspy de `evangile.js` : branche native `CSS.supports('scroll-target-group', 'auto')` (`:target-current`) ET branche de repli `IntersectionObserver`.

- [ ] **`JS-06` · Exactitude des moteurs de filtrage et du suivi interactif**
  - Tester les 5 moteurs de filtrage client (`index.html` 70 fiches, portails `ev-portal`, introductions `cd-intro`, filtre interne des `<dialog>`, filtres corpus/auteurs/terminés de `Puritains.html`) :
    - Recherche multi-mots insensible aux accents, à la casse et aux ligatures (`oe`/`œ`, `ae`/`æ`, apostrophes typographiques `’` vs `'`).
    - Masquage des en-têtes de groupes vides et des séparateurs `.divider` / `.ev-divider` orphelins (`syncOrphanDividers`).
    - Réinitialisation automatique du filtre lorsqu'un lien interne (`.mini-btn--pont`, `#livre-NN`, `#sermon-N`) cible un élément actuellement masqué.
    - Exactitude mathématique du simulateur de cadence, des compteurs de barres de progression et de l'export/import JSON dans `Puritains.html`.

---

## 7. Accessibilité numérique · WCAG 2.2 AA/AAA (`A11Y`)

Le public cible inclut une lecture longue et aînée; le système visuel revendique une conformité WCAG AA/AAA.

- [ ] **`A11Y-01` · Contrastes colorimétriques vérifiés par calcul**
  - Calculer les ratios de contraste réels sur l'ensemble des couples texte/fond et bordure/fond dans les thèmes *Nuit*, *Parchemin* et *Clair* :
    - Texte courant et citations : objectif AAA (`>= 7:1`), seuil minimal strict AA (`>= 4.5:1`), y compris pour `--ev-ink-muted` (`#a89c8e` sur `#080706`, `#110f0d`, `#1a1613`, `#251f1a` et ses équivalents sépia/clair).
    - Composants d'interface, contours de boutons/champs et indicateurs d'état (WCAG 1.4.11) : `>= 3:1`.
    - Anneau `:focus-visible` (`3px solid var(--ev-focus)`) : contraste `>= 3:1` contre toute surface adjacente dans les 3 thèmes.

- [ ] **`A11Y-02` · Modales, popovers, piège de focus et navigation clavier (WCAG 2.1.1, 2.1.2, 2.4.3)**
  - **Palette `Ctrl+K` (`div#ss-jump-modal` dans `assets/nav.js`)** : déclarée `role="dialog"` et `aria-modal="true"` sur un `<div>` non natif (contrairement aux `<dialog>` de `evangile.js` ouverts via `showModal()`). Vérifier :
    1. Le confinement du cycle `Tab` / `Shift+Tab` à l'intérieur de la modale tant qu'elle est ouverte (absence de fuite du focus vers l'arrière-plan).
    2. L'annonce aux lecteurs d'écran lors de la navigation par flèches `ArrowUp` / `ArrowDown` depuis `#ss-modal-input` (`role="combobox"` / `aria-controls` / `aria-activedescendant` ou gestion équivalente conforme à WAI-ARIA APG, au lieu d'une simple classe visuelle `.is-active`).
    3. La fermeture par `Escape` et clic extérieur, et la restauration exacte du focus sur l'élément déclencheur.
  - **Popover `Aa` (`div#ss-prefs-pop`)** : vérifier le rôle (`role="dialog"`), l'ordre de tabulation naturel depuis le bouton `.ss-bar__prefs`, la fermeture au départ du focus hors du popover (`focusout`) ou par `Escape`, et la mise à jour de `aria-expanded` / `aria-pressed`.
  - **Tiroirs et dialogues natifs (`<dialog class="ev-dialog">`)** : vérifier l'ouverture `showModal()`, la cible initiale du focus, le bouton de fermeture `aria-label="Fermer"`, le repli Safari de `closedby="any"`, et le déplacement du focus lors d'un clic sur une ancre interne.

- [ ] **`A11Y-03` · Liens d'évitement, régions landmark et noms accessibles**
  - Vérifier sur chaque famille de pages que le premier `Tab` révèle `.ss-skip` (« Aller au contenu ») et que sa cible (`#contenu` sur `index.html` et `Evangile/`, `#hero` sur `CoramDeo/`) existe, reçoit effectivement le focus clavier (`tabindex="-1"` présent en HTML ou injecté avant interaction) et défile au bon endroit.
  - Vérifier que toutes les régions `<nav>`, `<aside>`, `role="region"` et `role="group"` possèdent un `aria-label` ou `aria-labelledby` unique et descriptif lorsqu'il y en a plusieurs sur la même page.
  - Confirmer que `100 %` des liens `<a>`, boutons `<button>`, champs `<input>` et images `<img>` / `<svg>` disposent d'un nom accessible valide (ou `alt=""` / `aria-hidden="true"` pour les éléments purement décoratifs).

- [ ] **`A11Y-04` · Régions dynamiques `aria-live`, cibles tactiles et mouvement réduit**
  - Vérifier l'annonce par lecteur d'écran des compteurs de filtrage (`#recherche-statut`, `[data-ev-filter-status]`, `[data-cd-filter-status]`), du simulateur et du toast (`#pur-toast`, `#pur-subbar-prog`) via `aria-live="polite"`.
  - Vérifier le respect de la taille minimale des cibles interactives (WCAG 2.5.8 AA `>= 24 × 24 px`, objectif projet `--ev-target: 44 × 44 px`), y compris sur mobile `<= 390 px` (bouton `.ss-top` réduit à `2.25rem = 36 px` dans `nav.css`, pastilles `.ss-modal__tab` / `.ss-modal__pill`, liens de notes ou d'index de mots-clés).
  - Vérifier que `prefers-reduced-motion: reduce` désactive toute animation CSS, transition de défilement fluide (`behavior: 'auto'`) et `@view-transition`.

---

## 8. Performance Web, Core Web Vitals et actifs médias (`PERF`)

- [ ] **`PERF-01` · Largest Contentful Paint (LCP) et optimisation des actifs images**
  - Vérifier sur les 1 242 pages que chaque `<img>` et `<source>` déclare ses dimensions intrinsèques exactes `width` et `height` correspondant au fichier binaire réel sur disque.
  - Auditer le poids et le format des 64 fichiers images : évaluer l'impact de `CoramDeo/indexPanorama.jpeg` (`3,10 Mo`, repli `<picture>` derrière `Evangile/assets/panorama-home.webp` à `140 Ko`), ainsi que la duplication binaire de `LogoEBC.avif` (`39 Ko`) et `LogoScriptura.webp` (`24 Ko`) recopiés dans chacun des 30 dossiers `00 - Introduction/` de `CoramDeo/` alors que la barre globale pointe déjà vers `CoramDeo/LogoEBC.avif`.
  - Vérifier l'usage approprié de `fetchpriority="high"` (uniquement sur le média LCP au-dessus de la ligne de flottaison) et de `loading="lazy"` + `decoding="async"` pour les logos de pied de page.

- [ ] **`PERF-02` · Cumulative Layout Shift (CLS) et précision de `content-visibility: auto`**
  - Mesurer le CLS au chargement initial et lors d'une navigation directe vers une ancre profonde (ex. `index.html#livre-27`, `01 - Matthieu/index.html#sermon-28`, feuille longue `#reflexion`).
  - Vérifier que les estimations `contain-intrinsic-block-size` (`auto 32rem`, `auto 520px`, `auto 280px`, `auto 150px`) associées à `content-visibility: auto` ne provoquent pas de décalage de positionnement lors d'un saut d'ancre vers une section située en bas de page avant son premier rendu.

- [ ] **`PERF-03` · Interaction to Next Paint (INP) sur les pages à fort volume DOM**
  - Mesurer la latence de frappe (`input`) des champs de recherche sur les pages les plus lourdes (`index.html` racine à `167 Ko`, `CoramDeo/3 - Pérégrination/42 - Luc/00 - Introduction/index.html` avec `129` péricopes, portails `Matthieu` et `Actes` avec `28` sermons complets) : absence de thrashing layout (lectures `getBoundingClientRect` / `offsetLeft` mêlées aux écritures DOM) et fluidité des gestionnaires `scroll` / `ResizeObserver`.

---

## 9. Intégrité des données, conformité éditoriale et qualité des PDF (`DATA` / `PDF`)

- [ ] **`DATA-01` · Validation stricte des schémas JSON (`347` fichiers)**
  - Valider la syntaxe UTF-8 (sans BOM) et la conformité structurelle complète de tous les JSON :
    - `287` `Recherche-MacArthur-*.json` d'`Evangile/` : présence et types de tous les champs obligatoires (`passage`, `date` ISO `YYYY-MM-DD`, `title`, `key_verse`, `verses`, `source_level`, `coverage`, `passage_context`, `historical_background`, `textual_criticism`, `passage_structure`, `grammar_notes`, `word_studies` avec les 5 versions `S21`, `NEG79`, `Darby`, `LSG`, `NBS`, `commentary_insights`, `text_evidence`, `cross_references`, `theological_themes` à 4 volets, `thinking_prompts`).
    - `27` `specs/*.portal.json` : numérotation continue `1..N` des sermons, correspondance avec `BOOKS_TABLE`, transitions cohérentes (`next_num == snum + 1`, dernier sermon sans transition).
    - `30` `Serie.json` de `CoramDeo/` : `pericope_division` complet (`unit_basis`, `macarthur_source`), `argument_structure` non vide, `difficult_texts` (`>= 3` entrées complètes), absence des sections interdites (`SERIE_INTERDITS`).
    - `gty-index.json` et `couverture.json` : unicité des clés, validité des plages de références et couverture intégrale des `886` chemins relatifs de péricopes dans `couverture.json`.

- [ ] **`DATA-02` · Continuité canonique, compteurs et cohérence inter-documents**
  - Vérifier par script que :
    - Chaque livre d'`Evangile/` contient exactement `4 × N + 7` fichiers non vides (total `1 229` fichiers, `260` chapitres, zéro fichier orphelin ou temporaire).
    - Dans chaque recherche de chapitre `Evangile/<pad>-<Slug>-<n>/Recherche-MacArthur-<Slug>-<n>.json`, le tableau `verses` couvre sans trou ni doublon tous les versets `1..V_max` du chapitre dans la `NEG79`.
    - Dans chacun des `27` livres NT et `3` séries AT de `CoramDeo/3 - Pérégrination/`, l'union ordonnée des plages de versets des péricopes couvre continûment le livre (ou la série déclarée : Genèse 1–11, Psaume 19, Psaume 119) du premier au dernier verset, sans lacune ni chevauchement involontaire, et concorde avec `Serie.json` et la page `00 - Introduction/index.html`.
    - Tous les compteurs chiffrés affichés dans `README.md`, `CoramDeo/README.md`, `Evangile/README.md`, `Evangile/AGENTS.md`, `index.html` et `assets/nav.js` concordent à l'unité près.

- [ ] **`DATA-03` · Règles typographiques, linguistiques et référentielles**
  - Absence totale de tiret cadratin (`\u2014`) dans tout `Evangile/` (`.json`, `.md`, `.html`) et dans la prose de `CoramDeo/` (hors titres anglais cités littéralement depuis `gty.org`).
  - Application complète des ligatures françaises (`œ`, `Œ`) avec respect strict des exceptions lexicales/bibliques (`coexister`, `coercition`, `goel`, `Zoé`, translittérations).
  - Validité de tous les codes et URL de sermons Grace to You (`https://www.gty.org/sermons/<code>`) contre `CoramDeo/tools/gty-index.json` ou les transcriptions vérifiées.
  - Présence de la déclaration `.footer__ia` et de l'état exact de vérification d'attribution (`couverture.json`) sur les 924 pages `CoramDeo/`, `Puritains.html` et `index.html`.

- [ ] **`PDF-01` · Intégrité binaire et fidélité des `1 265` fichiers PDF**
  - Parser l'intégralité des `1 265` fichiers `.pdf` avec un lecteur structurel (p. ex. `PyMuPDF` / `fitz` ou vérification d'en-tête `%PDF-`, table `xref` et `%%EOF`) pour garantir `0` fichier vide, tronqué ou corrompu par une conversion de fins de ligne CRLF.
  - Extraire le texte d'un échantillon représentatif (et de tous les PDF contenant des translittérations à macrons) pour vérifier l'absence de caractères de remplacement `?` indésirables, de boîtes `.notdef`, de balises XML ReportLab brutes non interprétées ou de débordements de cellules de tableaux hors marge.

---

## 10. Hygiène Git, configuration, licences et suite de vérification (`GIT`)

- [ ] **`GIT-01` · Cohérence de `.gitattributes` et intégrité des fins de ligne**
  - Vérifier l'articulation entre `.gitattributes` racine et `CoramDeo/.gitattributes` : traitement `binary` effectif sur tous les formats binaires présents (`.pdf`, `.avif`, `.webp`, `.jpg`, `.jpeg`, `.png`, `.ttf`, `.docx`, `.pptx`), et vérification avec `git ls-files --eol` qu'aucun binaire n'est indexé comme texte ni aucun script texte corrompu par un mélange de fins de ligne.

- [ ] **`GIT-02` · Étanchéité de `.gitignore` et absence d'artefacts ou de sources protégées**
  - Vérifier via `git ls-files` qu'aucun bytecode Python (`__pycache__/`, `*.pyc`), cache d'outil (`.ruff_cache/`, `ruvector.db`), fichier temporaire (`*-temp.json`, `_temp.json`, `* - Copie*`) ni aucune source protégée sous droit d'auteur (`NEG - *.md`, `JMA - *.md`, `NEG - MacArthur.pdf`, `Vallée de la Vision*`, `.docx`/`.pptx` privés) n'est suivi dans l'index Git.
  - Vérifier la propreté de l'espace de travail et la cohérence entre `.gitignore` racine (minimal) et `CoramDeo/.gitignore` (empêcher que des fichiers temporaires créés sous `Evangile/` ou à la racine échappent aux règles définies uniquement sous `CoramDeo/`).

- [ ] **`GIT-03` · Conformité des licences et mentions légales**
  - Vérifier la concordance entre `LICENSE` racine, `CoramDeo/LICENSE`, les trois `README.md` et les pieds de page HTML (double licence CC BY-NC-ND 4.0 pour le contenu et MIT pour le code, avec mention cohérente des exclusions : `Confession de foi-EBC.pdf`, logos EBC et Scriptura, texte biblique NEG79 et ouvrages/sermons de John MacArthur).

- [ ] **`GIT-04` · Vérifiabilité automatisée de bout en bout**
  - S'assurer que toutes les commandes de contrôle existantes passent sans erreur ni avertissement :
    ```powershell
    # 1. Auto-tests et contrôles CoramDeo
    Push-Location CoramDeo
    python tools/pages.py --selftest
    python tools/sources.py --selftest
    python .claude/skills/sermon-research/assets/generate-pdf.py --selftest
    python tools/check.py --strict
    python tools/modernize.py --check
    python tools/nav.py --check
    Pop-Location

    # 2. Idempotence de navigation et vérification des 27 livres d'Evangile
    Push-Location Evangile
    python .agents/skills/etude-livre/scripts/nav_evangile.py --dry-run
    Get-ChildItem -Directory | Where-Object { $_.Name -match '^(\d{2}) - (.+)$' } | ForEach-Object {
      $rank = [int]$Matches[1]
      $cdNum = $rank + 39
      python .agents/skills/etude-livre/scripts/etude_livre.py verify `
        --book "$cdNum" `
        --book-dir $_.Name `
        --output "$env:TEMP\verify-$rank.json"
    }
    Pop-Location
    ```
  - Compléter ces contrôles lors de l'audit par un harnais de validation couvrant les angles morts recensés en `ARCH-05`, `HTML-02`, `HTML-03`, `JS-04`, `A11Y-01`, `A11Y-02` et `PDF-01` (et évaluer l'opportunité d'un script maître à la racine ou d'un workflow GitHub Actions en lecture seule).
