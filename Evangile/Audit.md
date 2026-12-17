# Audit technique exhaustif — `Evangile/` (`SolaScriptura`)

**Verdict global : `GO`** (`0` constat Critique, Haute, Moyenne ou Mineure ouvert — **`36/36` constats résolus**, **`24/24` critères `P0` en `VALIDÉ`**, `46/49` critères `VALIDÉ`, `0` `ÉCHEC`, `3` `NON EXÉCUTÉ` pour prérequis hors-hôte `PROTO-02` : `gitleaks` `HYG-12`, `ruff`/`mypy` locaux `PY-08` [avec `ruff check` activé en CI dans `.github/workflows/verify.yml`], `Firefox`/`Safari` `CSS-05`).

- **Régime appliqué** : Production (exhaustivité sans filtre, preuve réelle sur artefact exécuté, zéro contournement).
- **Base de vérification et trace de remédiation (`PROTO-06` / `PROTO-08`)** :
  - **Audit initial** : révision `d58b3d2` (`d58b3d235559176325b703b4ddedca273ac53fa6`) puis révision `699bbee` (`699bbee67d18c3627a975a07112759afdd5ccb67`, branche `main`, `2026-12-17`, `+8` lignes dans `index.html`) — verdict initial `NO-GO` (`5` Haute, `19` Moyenne, `12` Mineure ; `13/24` `P0` en `ÉCHEC`).
  - **Remédiation et contre-vérification indépendante (`d58b3d2` → `699bbee` → remédiation contre-vérifiée `#34`)** : l'ensemble des correctifs `fix-shared` (`#18`, `#24`, `#29`), `fix-evangile` (`#19`, `#31`) et `fix-coramdeo` (`#21`, `#30`) a été validé indépendamment par `verifier-2` (`#34`) : **`17/17` portes `python -B scripts/verify_all.py --all` en `PASS` (`126,2 s`, `exit 0`, zéro effet de bord)**, **`54/54` `pytest` (`test_evangile.py`)**, **`12/12` Chrome 159 CDP (`tests/test_shared_web.mjs`)**, **`314/314` PDF PyMuPDF (`0` `\x00` / `.notdef`)**, **`260/260` chapitres NEG79 complets `1..V_max`** et **clone neuf `PROTO-07` (`4 175` fichiers, `0` CRLF, `0` BOM)**.
  - **Hôte** : Windows `Microsoft Windows NT 10.0.26320.0`, PowerShell `5.1.26100.10270`, CPU `Intel(R) Core(TM) Ultra 9 275HX`, RAM `63,4 Go`, Git `2.56.1.windows.2` (`core.autocrlf=true` hérité de `C:/Program Files/Git/etc/gitconfig`).
  - **Outils disponibles** : Python `3.14.11` (`PyMuPDF`/`fitz 2.2`, `Pillow 13.0.0`, `reportlab 5.1.3`, `beautifulsoup4 4.15.0`, `pytest 9.2.0`, `jsonschema 4.26.0`), Node.js `v26.15.0`, Pandoc `3.15`, Google Chrome `159.0.8154.108` (CDP headless), Microsoft Edge `160.0.4443.21`, générateur local versionné `Evangile/.agents/skills/etude-livre/scripts/render_pdf.py`.
  - **Outils absents (`PROTO-02`)** : `ruff` et `mypy` locaux (`ruff check` est désormais activé dans `.github/workflows/verify.yml` sur les `26/26` scripts Python ; un balayage AST Ruff-équivalent `E4`/`E7`/`E9`/`F` confirme `0` violation), `eslint`, `htmlhint`, `stylelint`, `gitleaks`, `trufflehog`, `playwright`, `selenium`, Firefox, Safari.
- **Note de cadrage (articulation des deux référentiels)** :
  - **Méthode, protocole et structure** issus de `c:\Github\Fibonacci\AuditCriteria.md` : protocole `PROTO-01` à `PROTO-08`, tableau de bord par domaine et priorité (`P0`/`P1`/`P2`), légende (`Auto`/`Outiller`/`Manuel`/`Matériel` et `Critique`/`Haute`/`Moyenne`/`Mineure`), matrice des portes exécutées, matrice critère → statut → preuve, gabarit `AUDIT-<DOMAINE>-<NNN>`, clôture GO/NO-GO et critères transversaux transférables (`HYG-01`, `HYG-04`, `HYG-07`, `HYG-12`).
  - **Critères techniques** issus de `c:\Github\SolaScriptura\AuditCriteria.md` : `ARCH-01`, `ARCH-03..05`, `PY-01..08`, `HTML-01..06`, `CSS-01..06`, `JS-01..06`, `A11Y-01..04`, `PERF-01..03`, `DATA-01..03`, `PDF-01`, `GIT-01..04` appliqués au sous-répertoire `Evangile/` (`27` livres, `260` chapitres, `1 229` fichiers canoniques, `7` scripts Python incluant `evangile_common.py`, `render_pdf.py` et `tests/test_evangile.py`, `27` specs `.portal.json`, `3` actifs dédiés) et à la couche partagée racine consommée par `Evangile/` (`assets/nav.{css,js}`, `index.html`, `README.md`, `.gitattributes`, `.gitignore`, `LICENSE`, `scripts/verify_all.py`, `.github/workflows/verify.yml`, `tests/test_shared_web.mjs`).
  - **Critères hors périmètre** : critères spécifiques à `Fibonacci` (`ENG-*`, `TST-*`, `CKP-*`, `ARC-*`, `DOC-*`, `HYG-02/03/05/06/08/09/10/11/13` — Go/Rust/C++/CUDA/WSL2/Colab/Docker/Atlas) et critères exclusifs à `CoramDeo/` (`ARCH-02` contrat `<main>` nu de `pages.py` sur `886` péricopes, `CoramDeo/tools/`, `CoramDeo/.claude/`, `Puritains.html`, `Serie.json`, `couverture.json`).
- **Ordre de lecture** : tableau de bord → protocole ([§ 0](#0-protocole-daudit)) → légende ([§ 1](#1-légende)) → portes exécutées ([§ 2](#2-matrice-des-portes-exécutées)) → matrice critère → statut → preuve ([§ 3](#3-matrice-critère--statut--preuve)) → registre des constats ([§ 4](#4-registre-exhaustif-des-constats)) → clôture ([§ 5](#5-clôture)).

---

### Tableau de bord

| Domaine | Préfixe | Critères | P0 | P1 | P2 | VALIDÉ | ÉCHEC | NON EXÉCUTÉ | Critique (ouv.) | Haute (ouv.) | Moyenne (ouv.) | Mineure (ouv.) | Résolus / Total |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hygiène transversale (`Fibonacci`) | `HYG` | 4 | 2 | 1 | 1 | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 3 / 3 |
| Architecture et idempotence | `ARCH` | 4 | 3 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 3 / 3 |
| Code Python (`Evangile/.agents/`) | `PY` | 8 | 2 | 5 | 1 | 7 | 0 | 1 | 0 | 0 | 0 | 0 | 8 / 8 |
| HTML sémantique et liens | `HTML` | 6 | 4 | 2 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 2 / 2 |
| CSS, design system et impression | `CSS` | 6 | 1 | 5 | 0 | 5 | 0 | 1 | 0 | 0 | 0 | 0 | 5 / 5 |
| JavaScript et sécurité DOM | `JS` | 6 | 3 | 3 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 3 / 3 |
| Accessibilité WCAG 2.2 | `A11Y` | 4 | 3 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 3 / 3 |
| Performance Web et médias | `PERF` | 3 | 0 | 2 | 1 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 2 / 2 |
| Données, éditorial et PDF | `DATA` / `PDF` | 4 | 3 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 4 / 4 |
| Hygiène Git, licences et vérifiabilité | `GIT` | 4 | 3 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 3 / 3 |
| **Total** | | **49** | **24** | **22** | **3** | **46** | **0** | **3** | **0** | **0** | **0** | **0** | **36 / 36** |

**Synthèse de clôture (`GO`)** : **`24/24` critères `P0` en `VALIDÉ`** (`0` `ÉCHEC`, `0` `NON EXÉCUTÉ`) et **`0` constat ouvert** (`36/36` résolus, dont les `5` constats **Haute** levés et contre-vérifiés) :
1. **`AUDIT-ARCH-003`** (`ARCH-05`, Haute) → **Résolu** : `etude_livre.py verify` durci contre les `8` angles morts `PROTO-04` + détecteur de script mixte ; `16/16` mutations témoins (`M01..M16`) rejetées dans `pytest` (`54/54 PASSED`) et `27/27` livres verts.
2. **`AUDIT-JS-001`** (`JS-02`, Haute) → **Résolu** : `isSafeRelPath()` stricte appliquée dans `getLastRead()`, `saveLastRead()` et `relUrl()` d'`assets/nav.js` ; `7/7` payloads malveillants (`javascript:`, `data:`, `//evil.example`, `..`, `%2e%2e`, `\`) rejetés sous Chrome 159 (`tests/test_shared_web.mjs`).
3. **`AUDIT-A11Y-002`** (`A11Y-02`, Haute) → **Résolu** : `#ss-jump-modal` migré en `<dialog>` natif ouvert par `showModal()` avec confinement clavier `Tab`/`Shift+Tab`, motif WAI-ARIA APG `combobox`/`listbox`/`option`/`aria-activedescendant` et fermeture `#ss-prefs-pop` sur `focusout` (prouvé sous Chrome 159).
4. **`AUDIT-DATA-001`** (`DATA-02`, Haute) → **Résolu** : `38/260` chapitres tronqués complétés en NEG79 intégral `1..V_max` (`885` versets via `NEG1979`, **`260/260` chapitres NT complets**), `.md`/`.html`/`.pdf` régénérés et couverture `1..V_max` verrouillée dans `verify`.
5. **`AUDIT-PDF-001`** (`PDF-01`, `PY-07`, Haute) → **Résolu** : générateur local déterministe `Evangile/.agents/skills/etude-livre/scripts/render_pdf.py` (`rl_config.invariant = 1`, repli Unicode vérifié via `charToGlyph` + substitution contrôlée `𝔓` → `P` italique), `87` paires `.pdf`/`.md` + `27` `Plan-Serie-*.pdf` régénérés ; PyMuPDF prouve **`314/314` PDF (`5 320` pages) à `0` erreur, `0` `\x00`, `0` `.notdef`**.

**Faux positifs éliminés par contre-vérification** :
- `fetch(` dans `assets/nav.js` et `Evangile/assets/evangile.js` : commentaires d'en-tête ligne 3 (`Zero fetch()`), aucun appel réseau.
- `\u2014` dans `Evangile/.agents/skills/etude-livre/SKILL.md` : exemple documentaire énonçant l'interdiction.
- `13` écarts apparents de H1 dans `Plan-Serie-*.pdf` : conversions d'apostrophes droites en apostrophes typographiques `’` par Pandoc.
- `Marc 9` (`49` v., sans v. 44 et 46), `Marc 10` (`53` v.), `Actes 19` (`40` v.) et `Apocalypse 12` (`18` v.) : versification NEG79 authentique, aucune omission (encodée dans `evangile_common.NT_OMITTED_VERSES`).
- `.html` signalé dans un premier scan regex de `nav.css` : sélecteur d'attribut `[href$="index.html"]`, pas une classe morte (`0` classe morte restante après purge).
- `.ss-skip` hors écran après `.focus()` JS : artéfact synthétique; un vrai `Tab` CDP révèle `.ss-skip` à `top: 8.8px`.
- `<dialog class="ev-dialog">` filtre non réinitialisé immédiatement : l'événement `close` est asynchrone; vérifié réinitialisé (`""`, `0` masqué) après `close`.

---

## 0. Protocole d'audit

| ID | Règle | Statut | Trace d'application |
|---|---|---|---|
| **`PROTO-01`** | Preuve réelle sur artefact exécuté | Appliqué | Toutes les validations reposent sur les sorties réelles de `scripts/verify_all.py --all`, `pytest`, `tests/test_shared_web.mjs` (Chrome 159 CDP), PyMuPDF (`314` PDF), Pillow et clone neuf (aucune validation sur simple lecture). |
| **`PROTO-02`** | Vérifié ≠ déduit | Appliqué | `3` critères restent strictement `NON EXÉCUTÉ — prérequis : <outil>` (`HYG-12` `gitleaks`, `PY-08` `ruff, mypy` locaux, `CSS-05` `Firefox, Safari`). |
| **`PROTO-03`** | Exhaustivité sans filtre | Appliqué | Les `36` constats (dont `12` `Mineure`) restent intégralement consignés en [section 4](#4-registre-exhaustif-des-constats) avec leur statut `Résolu` et leurs preuves de remédiation. |
| **`PROTO-04`** | Les gardes doivent pouvoir échouer | Appliqué | `16/16` mutations témoins (`M01..M16`) exécutées sur copie isolée de `18 - Philémon` dans `tests/test_evangile.py` : **`16/16` rejetées par `etude_livre.py verify`** (les `8` anciens angles morts + script mixte). |
| **`PROTO-05`** | `0 CU` / zéro effet de bord distant | Appliqué | Vérification 100 % locale hors réseau externe (`0` requête sortante), `python -B`, `-p no:cacheprovider`, `SIDE_EFFECTS_IDENTICAL=True`. |
| **`PROTO-06`** | Preuves traçables | Appliqué | Base initiale (`d58b3d2` → `699bbee`), remédiation (`#18`, `#19`, `#24`, `#29`, `#31`) et contre-vérification indépendante (`#34`) consignées avec commandes, compteurs et preuves reproductibles. |
| **`PROTO-07`** | Clone neuf | Appliqué | Clone/checkout neuf dans `$env:TEMP\verify-stage2\proto07\` (`core.autocrlf=true`, `core.longpaths=true`) : `4 175` fichiers (`0` `i/crlf`, `0` `w/crlf`, `0` BOM, `0` `\r`) et `verify_all.py --fast --strict-worktree-eol` → `14/14 PASS` (`84,7 s`). |
| **`PROTO-08`** | Dérive de base | Appliqué | Dérive `d58b3d2` → `699bbee` puis état combiné post-remédiation (`#18+#19+#21+#24+#29+#30+#31`) entièrement réexécutés et contre-vérifiés (`#34`). |

---

## 1. Légende

| Colonne | Valeurs |
|---|---|
| **P** (priorité) | **`P0`** bloque le GO · **`P1`** requis pour un audit complet · **`P2`** recommandé |
| **Mode** | **`Auto`** porte ou test existant · **`Outiller`** vérification scriptée (et encodée en porte durable) · **`Manuel`** revue humaine ligne par ligne · **`Matériel`** exige un outil ou environnement absent |

| Sévérité | Définition opérationnelle (`Fibonacci/AuditCriteria.md` adaptée à `SolaScriptura`) |
|---|---|
| **Critique** | Exécution arbitraire de code serveur/CLI, corruption généralisée de données ou perte irréversible lors d'une régénération, fuite de secret ou de source protégée sous droit d'auteur. |
| **Haute** | Contournement d'un invariant de sécurité (XSS DOM), corruption ou troncature persistée de contenu (versets bibliques omis, glyphes `.notdef` dans des PDF), blocage clavier/ARIA sur modale, angles morts majeurs d'un vérificateur qui reste vert sur violations graves. |
| **Moyenne** | Garde incomplet ou défaut d'idempotence (CRLF, `--book`), contraste sous WCAG AA dans un sous-flux, rupture d'impression `@media print` ou de saut d'ancre, erreur runtime/fuite temp Python, défaut de filtrage client, absence de tests ou de CI. |
| **Mineure** | Incohérence documentaire, commentaire inexact, code/paramètre mort, micro-défaut typographique ou d'alignement sans effet bloquant, hygiène de licences/pieds de page. |

---

## 2. Matrice des portes exécutées

Toutes les portes post-remédiation ont été exécutées sur l'état combiné final (`#18+#19+#21+#24+#29+#30+#31`) et contre-vérifiées indépendamment par `verifier-2` (`#34`) avec `python -B` sous Windows PowerShell 5.1.

| # | Porte / Suite | Contexte | Commande exécutée | Signal observé | Verdict |
|---|---|---|---|---|---|
| P1 | Suite maître complète (`verify_all.py --all`) | Arbre combiné final (`#34`) | `python -B scripts/verify_all.py --all` | **`17/17 PASS` en `126,2 s`** (`exit 0`, `SIDE_EFFECTS_IDENTICAL=True`) : `5/5` Racine, `3/3` Evangile, `8/8` CoramDeo, `1/1` Web CDP | **PASS** |
| P2 | Navigation Evangile (dry-run) | Arbre combiné final | `python -B Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py --evangile-dir Evangile --dry-run` | `314 HTML traites (27 portails, 27 sommaires, 260 chapitres), 0 modifies.` (`exit 0`) | **PASS** |
| P3 | Vérification durcie des 27 livres | Arbre combiné final | `etude_livre.py verify --book <40..66> --book-dir <dir> --output ...` (27 livres) | **`27/27` `exit 0`**, `1 229` fichiers canoniques, `0` erreur (incluant orphelins, PDF `.notdef`, feuilles HTML, doublons `id`, casse stricte, JSON, `1..V_max`, ancres MD, script mixte) | **PASS** |
| P4 | Suite `pytest` + `16/16` mutations `PROTO-04` | Arbre combiné final (`#31`, `#34`) | `python -B -m pytest -p no:cacheprovider Evangile/.agents/skills/etude-livre/scripts/tests/test_evangile.py` | **`54/54 PASSED` (`8,01–8,18 s`)** : `16/16` mutations `PROTO-04` rejetées, XSS, `_classify_italic_lang`, round-trip portails, CLI, `Retry-After`, `--book 18` idempotent, SHA-256 PDF | **PASS** |
| P5 | Idempotence double passe isolée | Copie isolée `$env:TEMP\fix-evangile\iso_check` | `extract-portals`, `build-portals`, `render_leaves.py`, `render_leaves.py --book 18` ×2 | **`341` fichiers (`314` HTML + `27` `.portal.json`), `0` diff, `0` CRLF** | **PASS** |
| P6 | Données NEG79, schémas, GTY, liens casse stricte | Contre-vérification `#34` | `render_pdf.valider(..., ascii_slug=True)` + scan `260` chapitres + `gty-index.json` + liens | **`260/260` chapitres NEG79 `1..V_max`**, `287/287` JSON valides, `1 830/1 830` codes GTY dans `gty-index.json`, `0` URL avec slug, `0` script mixte, `0` lien/ancre brisé (`101 473` liens, `38 356` ancres) | **PASS** |
| P7 | Audit structurel et glyphes `314` PDF (`PyMuPDF 2.2`) | Contre-vérification `#34` | Scan PyMuPDF sur `314/314` PDF d'`Evangile/` (`5 320` pages) | **`314/314` structurellement valides, `0` `\x00`, `0` `U+FFFD`, `0` span `.notdef`, `0` `U+1D51`, `0` XML brut** | **PASS** |
| P8 | Balisage `lang` & HTML5 (`315` HTML) | Contre-vérification `#34` | Scan HTML/lang sur `314` pages `Evangile/` + `index.html` | **`0` `<i>...<b>...</b>...</i>` sans `lang`** (`317/317` corrigés), `0` faux positif français `lang="el"`, `color-scheme="dark light"`, `.footer__ia` + `LICENSE` sur `314/314` | **PASS** |
| P9 | Contrastes WCAG 2.2 AA & CSS | `verify_all.py` + `test_shared_web.mjs` | Calcul WCAG (`231` paires) + scan sélecteurs sur `1 242` HTML | **`231/231` paires WCAG 2.2 AA** (`PLAN_PDF_CSS` `th` `#7A5300` = `6,85:1`), **`0` classe morte**, `0` `!important` écran `nav.css` (`1` utilitaire `.is-hidden` dans `evangile.css`) | **PASS** |
| P10 | Suite runtime navigateur Chrome 159 CDP | Arbre combiné final (`#18`, `#29`, `#34`) | `node tests/test_shared_web.mjs` | **`12/12 PASS` (`12,4 s`, `exit 0`)** : `7/7` payloads XSS rejetés, `<dialog>` + `combobox` + `focusout`, `U+2019` `10/10`, `0` `.divider` orphelin, `3/3` ancres profondes `inViewport: true`, `Page.printToPDF` (`48` v. Matthieu 5 + GTY, `0` `container-type`), `prefers-contrast: more` sur 3 thèmes, `0` `<14px`, `0` `<44px`, `0/21` reflow, `0` erreur console | **PASS** |
| P11 | Clone neuf `PROTO-07`, EOL/BOM, AST Ruff, CI YAML | Contre-vérification `#34` | Clone neuf `$env:TEMP\verify-stage2\proto07\` (`core.autocrlf=true`) + scan AST `26/26` `.py` + `PyYAML` | **`4 175` fichiers : `0` `i/crlf`, `0` `w/crlf`, `0` BOM, `0` `\r`** ; `verify_all.py --fast --strict-worktree-eol` `14/14 PASS` (`84,7 s`) ; `0` violation AST `E4`/`E7`/`E9`/`F` sur `26/26` `.py` ; `.github/workflows/verify.yml` valide | **PASS** |

---

## 3. Matrice critère → statut → preuve

| ID | P | Mode | Statut | Constats | Preuve réelle (post-remédiation `#34`) |
|---|---|---|---|---|---|
| **`HYG-01`** | P0 | Auto | **VALIDÉ** | `AUDIT-HYG-001` (Résolu) | `.gitattributes` racine fixe `* text=auto eol=lf` et les extensions texte en `eol=lf` ; `atomic_write_text(..., newline="\n")` dans tous les scripts ; clone neuf `PROTO-07` (`4 175` fichiers, `core.autocrlf=true`) : `0` `i/crlf`, `0` `w/crlf`, `0` BOM, `0` `\r`. |
| **`HYG-04`** | P0 | Auto | **VALIDÉ** | `AUDIT-HYG-002`, `AUDIT-PY-003` (Résolus) | `verify_all.py` (`tokenize`) + contre-vérification `#34` : `0` `# noqa`, `0` `@ts-ignore`, `0` `eslint-disable` sur `26/26` scripts Python et tous les JS ; `except Exception` silencieux et avalage de `RateLimitError` supprimés dans `etude_livre.py`. |
| **`HYG-07`** | P2 | Auto | **VALIDÉ** | `AUDIT-HYG-003` (Résolu) | `verify_all.py` + `test_evangile.py` : `3/3` `SKILL.md` (dont `Evangile/.agents/skills/etude-livre/SKILL.md`) commencent strictement par `---\n` à l'octet `0`, sans BOM ni CR. |
| **`HYG-12`** | P1 | Outiller | **NON EXÉCUTÉ — prérequis : `gitleaks`** | — | `gitleaks` et `trufflehog` absents de l'hôte (`PROTO-02`). Balayage regex et `.gitignore` consolidé (`.env`, sources protégées) vérifiés à `0` secret détecté. |
| **`ARCH-01`** | P0 | Outiller | **VALIDÉ** | — | Parité JSON → MD (`render_pdf.py`, `0` diff sur `239` JSON non modifiés), JSON → HTML (`render_leaves.py` + `nav_evangile.py`), portails (`extract-portals` ↔ `build-portals`, `0` diff sur `27/27`), `Plan-Serie-*.md` → `.pdf` (`27/27`). |
| **`ARCH-03`** | P0 | Auto | **VALIDÉ** | `AUDIT-ARCH-001`, `AUDIT-HYG-001` (Résolus) | `nav_evangile.py --dry-run` (`314` HTML, `0` modifié), double passe isolée (`341` fichiers, `0` diff, `0` CRLF), et `test_render_leaves_single_book_18_is_idempotent_with_nav` prouvant la réinjection idempotente de `SS:BAR`/`SS:CRUMB`/`SS:PAGER` en mode `--book 18`. |
| **`ARCH-04`** | P1 | Auto | **VALIDÉ** | `AUDIT-ARCH-002`, `AUDIT-PY-005` (Résolus) | Générateur local `render_pdf.py --ascii-slug` valide `287/287` JSON (`0` faux écart d'accent) ; `etude_livre.py:render_pdf_from_md` pré-vérifie `shutil.which("pandoc")` avec erreur claire sans traceback (`test_render_pdf_from_md_checks_pandoc_and_leaks_nothing`). |
| **`ARCH-05`** | P0 | Auto | **VALIDÉ** | `AUDIT-ARCH-003` (Résolu) | `etude_livre.py verify` durci passe `27/27` livres (`exit 0`) et rejette **`16/16` mutations témoins `PROTO-04`** (`M01..M16` dans `test_evangile.py`, couvrant les `8` anciens angles morts + script mixte) ; `scripts/verify_all.py` couvre aussi `index.html` et la racine. |
| **`PY-01`** | P1 | Auto | **VALIDÉ** | `AUDIT-PY-001` (Résolu) | `render_leaves.py:h()` et `etude_livre.py:extract_portal_spec()` migrés sur `html.parser` (stdlib) : `0` `<i>...<b>...</b>...</i>` sans `lang` sur les `314` HTML, round-trip `27/27` portails à `0` diff même après réordonnancement d'attributs (`test_portal_round_trip_html_parser`). |
| **`PY-02`** | P0 | Auto | **VALIDÉ** | `AUDIT-PY-002` (Résolu) | `render_portal_html()` échappe tous les champs non-`*_html` (`_esc_plain` / `_esc_portal_inline`) et `render_leaves.py:h()` échappe tout HTML avant de ne restaurer que `<i>`/`<b>` équilibrés sans attributs (`test_render_leaves_h_neutralizes_xss_and_preserves_nested_i_b`, `test_render_portal_html_escapes_all_plain_fields`). |
| **`PY-03`** | P1 | Auto | **VALIDÉ** | `AUDIT-PY-003` (Résolu) | `main()` encapsulé dans `nav_evangile.py`, `render_leaves.py` et `render_pdf.py` (`test_cli_errors_no_raw_traceback` : exit non nul, message clair sur `stderr`, zéro `Traceback`) ; `RateLimitError` toujours propagé dans `cmd_collect`. |
| **`PY-04`** | P1 | Auto | **VALIDÉ** | `AUDIT-PY-004` (Résolu) | `render_pdf_from_md()` exécuté dans `tempfile.TemporaryDirectory()` (zéro fuite dans `$env:TEMP`), branche `crlf` morte et bug `\r\r\n` supprimés dans `nav_evangile.py` (`test_nav_evangile_never_emits_cr`), toutes écritures centralisées via `evangile_common.atomic_write_text`/`atomic_write_bytes` (UTF-8 LF + `os.replace`). |
| **`PY-05`** | P1 | Auto | **VALIDÉ** | `AUDIT-PY-005` (Résolu) | `timeout=120` sur tous les `subprocess.run` de `render_pdf_from_md()`, résolution multiplateforme `find_browser_binary()` (`CHROME_BIN` + `shutil.which` + Windows/macOS/Linux), écriture dans `tmp_pdf` puis remplacement atomique `atomic_write_bytes` (jamais d'`unlink()` avant succès). |
| **`PY-06`** | P1 | Auto | **VALIDÉ** | `AUDIT-PY-006` (Résolu) | `HttpClient` lit et honore `Retry-After` borné sur HTTP 429 (`test_http_client_honors_retry_after_and_raises_ratelimit`) ; `cmd_lexicon` valide `^\d+$`, corrige `"Englishman's Concordance"` et lève une erreur explicite en cas d'échec d'extraction. |
| **`PY-07`** | P0 | Auto | **VALIDÉ** | `AUDIT-PDF-001`, `AUDIT-PY-007` (Résolus) | `Evangile/.agents/skills/etude-livre/scripts/render_pdf.py` active `rl_config.invariant = 1` + rendu mémoire `BytesIO` (déterminisme SHA-256 prouvé dans `test_render_pdf_determinism_unicode_and_ascii_slug`), repli Unicode vérifié par `charToGlyph` (`314/314` PDF à `0` `\x00` / `.notdef`). |
| **`PY-08`** | P2 | Auto + Outiller | **NON EXÉCUTÉ — prérequis : `ruff, mypy`** | `AUDIT-PY-008` (Résolu) | `ruff` et `mypy` absents de l'hôte local (`PROTO-02`). Remédiation complète encodée : `evangile_common.py` factorisé, `insert_fn: Callable[[str, str], str]` typé, `54/54` tests `pytest`, `0` violation AST `E4`/`E7`/`E9`/`F` sur `26/26` `.py` (`#34`), et `ruff check` activé en CI dans `.github/workflows/verify.yml:60`. |
| **`HTML-01`** | P0 | Auto | **VALIDÉ** | — | `0` chargement externe sur `315` HTML et `3` actifs CSS/JS, `0` requête sortante sous Chrome 159 (`tests/test_shared_web.mjs`). |
| **`HTML-02`** | P0 | Auto | **VALIDÉ** | — | `verify_all.py` + `27/27` `etude_livre.py verify` + contre-vérification `#34` : `0` lien relatif brisé (comparaison sensible à la casse) sur `101 473` liens et `46` liens README. |
| **`HTML-03`** | P0 | Auto | **VALIDÉ** | — | `verify_all.py` + `27/27` `verify` + `#34` : `0` `id` vide, `0` `id` dupliqué, `0` ancre brisée sur `38 356` ancres. |
| **`HTML-04`** | P0 | Auto | **VALIDÉ** | `AUDIT-HTML-001` (Résolu) | `0` erreur `data-ss-root` ni marqueur `SS:*` sur `315/315` HTML ; `index.html` aligné (`SS:HEAD` inclut `evangile.css`, `SS:BAR` inclut `.ss-skip`, `SS:SCRIPT` inclut `evangile.js`), vérifié par `scripts/verify_all.py`. |
| **`HTML-05`** | P1 | Outiller | **VALIDÉ** | — | `0` erreur HTML5 (`doctype`, `meta`, `title` unique, unique `<h1>`, `0` saut de niveau, `0` attribut dupliqué, `0` style inline, `0` imbrication invalide) sur `315` HTML. |
| **`HTML-06`** | P1 | Auto | **VALIDÉ** | `AUDIT-HTML-002` (Résolu) | `0` lien `.md`, `0` lien non-HTTPS/hors liste blanche/sans `noopener` ; `_classify_italic_lang()` + `html.parser` corrigés : `0` `<i>...<b>...</b>...</i>` sans `lang` sur les `314` HTML, diacritiques hébreux (`ā/ī/ū/ĕ/ś`, circonflexes sémitiques) balisés `lang="he"`, `0` faux positif français `lang="el"` (`25` cas paramétrés dans `test_evangile.py`). |
| **`CSS-01`** | P1 | Auto | **VALIDÉ** | `AUDIT-CSS-001`, `AUDIT-CSS-002` (Résolus) | `tests/test_shared_web.mjs` (`#18`, `#34`) : `0` classe morte dans `nav.css` et `evangile.css` contre `1 242` HTML, `@layer ss-nav, ss-evangile` ramenant les `!important` écran à `0` (`nav.css`) et `1` utilitaire `.is-hidden` (`evangile.css`), `svg text.renvoi` isolé (`containerType='normal'`), commentaire `evangile.css:6` corrigé. |
| **`CSS-02`** | P1 | Auto | **VALIDÉ** | `AUDIT-CSS-003` (Résolu) | Chrome 159 CDP (`tests/test_shared_web.mjs`) : `@media (prefers-contrast: more)` renforce `dark`, `sepia` ET `light` ; `<meta name="color-scheme" content="dark light">` sur `315/315` HTML et synchronisé dynamiquement par `applyTheme()` dans `assets/nav.js`. |
| **`CSS-03`** | P1 | Auto | **VALIDÉ** | `AUDIT-CSS-004` (Résolu) | Chrome 159 CDP (`tests/test_shared_web.mjs`) : `0` police active `< 14 px` (`.ev-toc__num`, `.ss-bar__kbd`, `.ss-modal__*` alignés sur `>= 14 px` / `var(--ev-label-size)`). |
| **`CSS-04`** | P0 | Auto | **VALIDÉ** | — | Chrome 159 CDP (`tests/test_shared_web.mjs`) : `0/21` débordement horizontal sur `320..1920 px` (`scrollWidth <= innerWidth`). |
| **`CSS-05`** | P1 | Outiller + Manuel | **NON EXÉCUTÉ — prérequis : `Firefox, Safari`** | — | Dégradation vérifiée sur Chromium 159 (natif + repli `IntersectionObserver`, repli `100vh` avant `100dvh` ajouté) ; Firefox et Safari absents de l'hôte Windows (`PROTO-02`). |
| **`CSS-06`** | P1 | Auto | **VALIDÉ** | `AUDIT-CSS-005` (Résolu) | Chrome 159 `Page.printToPDF` + PyMuPDF (`tests/test_shared_web.mjs`) : `0` `container-type: inline-size` actif en print, `beforeprint`/`afterprint` ouvrent `.ev-passage-box`/`.sources`/`.repli`/`.ev-hero-verse` (`34` pages sur `Matthieu 5`, versets `1..48` et tableau GTY `2218` présents), `--ev-on-accent: #ffffff` et `--ev-focus: #14110f` redéfinis, `break-inside: avoid` retiré des grandes cartes. |
| **`JS-01`** | P0 | Outiller | **VALIDÉ** | — | Chrome 159 JS désactivé à `390 px` (`home`, `portal_matthieu`, `leaf_matthieu_5`) : `scrollWidth = 390`, `.ss-bar__links` visible, `main` `opacity: 1`, `<h1>` visible. |
| **`JS-02`** | P0 | Auto | **VALIDÉ** | `AUDIT-JS-001` (Résolu) | Chrome 159 CDP (`tests/test_shared_web.mjs`) : `isSafeRelPath()` dans `assets/nav.js` rejette `7/7` payloads (`javascript:`, `data:`, `//evil.example`, `..`, `%2e%2e`, `\`) avec `0` `href` dangereux et accepte `Evangile/10%20-%20%C3%89ph%C3%A9siens/index.html`. |
| **`JS-03`** | P0 | Outiller | **VALIDÉ** | — | Chrome 159 CDP sur `http://127.0.0.1`, `/SolaScriptura/` et `file:///C:/Github/SolaScriptura/` : `lastRead.rel` exact (`Evangile/10%20-%20%C3%89ph%C3%A9siens/index.html`), `0` erreur console. |
| **`JS-04`** | P1 | Outiller | **VALIDÉ** | — | `41/41` entrées `CATALOG` résolues sensiblement à la casse, compteurs de chapitres et onglets exacts. |
| **`JS-05`** | P1 | Auto | **VALIDÉ** | `AUDIT-PERF-001`, `AUDIT-JS-002` (Résolus) | `3/3` chargements directs `#hash` atterrissent dans le viewport (`#livre-27@146px`, `#sermon-28@255px`, `#reflexion@254px`, `inViewport: true`) ; paramètre mort `targetSelector` retiré de `setupScrollspy()` (`evangile.js`). |
| **`JS-06`** | P1 | Auto | **VALIDÉ** | `AUDIT-JS-003` (Résolu) | Chrome 159 CDP (`tests/test_shared_web.mjs`) : normalisation `[\u2018\u2019\u02BC]` → `'` (`"l’Église"` = `10/10` accueil, `"l’Évangile"` = `10/10` Matthieu) ; `syncOrphanDividers()` laisse `0` `.divider` orphelin/consécutif/sous `.pole-tete` sur `evangile` + `"jude"`. |
| **`A11Y-01`** | P0 | Auto | **VALIDÉ** | `AUDIT-A11Y-001` (Résolu) | `scripts/verify_all.py` + `test_plan_pdf_css_th_wcag_contrast` : `231/231` paires WCAG 2.2 AA conformes (`PLAN_PDF_CSS` `th` `#7A5300` sur `#ffffff` = **`6,85:1`**, `27/27` `Plan-Serie-*.pdf` régénérés), commentaire `evangile.css:27` corrigé, jetons `@media print` complétés. |
| **`A11Y-02`** | P0 | Auto | **VALIDÉ** | `AUDIT-A11Y-002` (Résolu) | Chrome 159 CDP (`tests/test_shared_web.mjs`) : `#ss-jump-modal` migré en `<dialog>` ouvert par `showModal()`, `Tab`/`Shift+Tab` confiné, `combobox`/`listbox`/`option`/`aria-activedescendant` fonctionnels, `Escape` restaure le focus, `#ss-prefs-pop` fermé sur `focusout`. |
| **`A11Y-03`** | P0 | Auto | **VALIDÉ** | — | Chrome 159 CDP : `Tab` révèle `.ss-skip`, `#contenu` (`tabindex="-1"`) reçoit le focus, `0` contrôle sans nom, `0` référence ARIA brisée, `0` landmark ambigu. |
| **`A11Y-04`** | P1 | Auto | **VALIDÉ** | `AUDIT-A11Y-003` (Résolu) | Chrome 159 CDP (`tests/test_shared_web.mjs`) : `0` cible interactive `< 44 px` (`.livre__titre-lien`, `.maitre h3 a`, `.logos a`, `.e-titre a`, `.mouvements__lien`, `.s-titre a` portés à `>= 44 px`) et `.ss-prefs__btn` / `.ss-pager__extra a` couverts dans `prefers-reduced-motion: reduce` (`0s`). |
| **`PERF-01`** | P1 | Auto | **VALIDÉ** | `AUDIT-PERF-002` (Résolu) | `CoramDeo/indexPanorama.jpeg` recompressé en JPEG progressif (`3 103 605` → **`348 971` octets / `340,8 Kio`**), dimensions `3754×1056` strictement préservées (vérifié Pillow dans `tests/test_shared_web.mjs`). |
| **`PERF-02`** | P1 | Auto | **VALIDÉ** | `AUDIT-PERF-001` (Résolu) | `content-visibility: auto` retiré sur `.sermon`, `.epitre`, `body.ev-leaf main > article.section` + `alignInitialHash()` (`evangile.js`) : `3/3` ancres profondes (`#livre-27`, `#sermon-28`, `#reflexion`) avec `inViewport: true` au chargement direct. |
| **`PERF-03`** | P2 | Outiller | **VALIDÉ** | — | Latence événement `input` mesurée sous Chrome 159 à `0,7 ms` sur `index.html` (`70` fiches) et `0,4 ms` sur `01 - Matthieu/index.html` (`28` sermons). |
| **`DATA-01`** | P0 | Auto | **VALIDÉ** | — | `287/287` JSON valides sous `render_pdf.valider(..., ascii_slug=True)`, `27/27` `.portal.json` + `portal_spec.exemple.json` sans BOM ni erreur de schéma. |
| **`DATA-02`** | P0 | Auto | **VALIDÉ** | `AUDIT-DATA-001`, `AUDIT-DATA-002` (Résolus) | `260/260` chapitres NT complets en NEG79 `1..V_max` (`885` versets complétés sur les `38` chapitres, `0` écart), `1 229` fichiers canoniques vérifiés `27/27`, `Evangile/README.md:11` et `SKILL.md` alignés sur le code réel. |
| **`DATA-03`** | P1 | Auto | **VALIDÉ** | `AUDIT-DATA-003`, `AUDIT-GIT-002` (Résolus) | `0` `\u2014`, `0` script mixte (`Κύριος`/`antitassetai` corrigés dans `20 - Jacques/Sommaire`), `1 830/1 830` codes GTY d'`Evangile/` présents dans `CoramDeo/tools/gty-index.json` (`2 652` entrées), `0` URL GTY d'Apocalypse avec slug, `.footer__ia` + lien `LICENSE` présents sur `314/314` HTML. |
| **`PDF-01`** | P0 | Auto | **VALIDÉ** | `AUDIT-PDF-001` (Résolu) | Contre-vérification PyMuPDF `#34` sur **`314/314` PDF d'`Evangile/` (`5 320` pages)** : **`0` erreur structurelle, `0` `\x00`, `0` `U+FFFD`, `0` span `.notdef`, `0` `U+1D51`, `0` XML brut** ; garde PyMuPDF intégré dans `etude_livre.py verify`. |
| **`GIT-01`** | P0 | Auto | **VALIDÉ** | — | `git ls-files --eol` sur arbre et clone neuf `PROTO-07` (`4 175` fichiers) : `0` `i/crlf`, `0` `i/mixed`, `0` `w/crlf`, `0` `w/mixed`. |
| **`GIT-02`** | P0 | Auto | **VALIDÉ** | `AUDIT-GIT-001` (Résolu) | `.gitignore` racine consolidé (`* - Copie*`, `*_temp.json`, `ruvector.db`, `.env`, `NEG - *.md`, `JMA - *.md`, `NEG - MacArthur.pdf`, `*.docx`, `*.pptx`, `.pytest_cache/`, `__pycache__/`, `*.pyc`, `.ruff_cache/`) couvrant simultanément la racine, `Evangile/` et `CoramDeo/`. |
| **`GIT-03`** | P1 | Auto | **VALIDÉ** | `AUDIT-GIT-002` (Résolu) | `LICENSE` et `README.md` incluent `assets/`, `Evangile/assets/`, `CoramDeo/assets/`, `scripts/` et `tests/` sous licence MIT ; `314/314` pages HTML d'`Evangile/` incluent `.footer__ia` et le lien `LICENSE` (`../../LICENSE` / `../../../LICENSE`). |
| **`GIT-04`** | P0 | Auto | **VALIDÉ** | `AUDIT-GIT-003` (Résolu) | Script maître racine `scripts/verify_all.py` (`17/17 PASS` en lecture seule avec `--all`) et workflow CI `.github/workflows/verify.yml` (matrice `ubuntu-latest` + `windows-latest`, `ruff check` sur `26/26` scripts, `0` CRLF, Chrome CDP sous Ubuntu) créés et validés (`#24`, `#29`, `#34`). |

---

## 4. Registre exhaustif des constats

Les `36` constats historiques (`0` Critique, `5` Haute, `19` Moyenne, `12` Mineure) suivent le gabarit normatif de `Fibonacci/AuditCriteria.md` § 11.3 et sont tous passés à **`Résolu`** après contre-vérification indépendante (`#34`).

### 4.1 Hygiène transversale (`HYG`)

```text
ID          AUDIT-HYG-001
Sévérité    Moyenne
Critère     HYG-01, ARCH-03
Lieu        .gitattributes:1-13 ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; nav_evangile.py ; render_leaves.py ; evangile_common.py
Preuve      Audit initial : worktree en CRLF sur clone neuf Windows (core.autocrlf=true) et 0/15 écritures Python en newline="\n". Remédiation vérifiée (#18, #19, #34) : .gitattributes racine fixe * text=auto eol=lf + extensions texte en eol=lf ; atomic_write_text(..., newline="\n") dans tous les scripts ; clone neuf PROTO-07 (4 175 fichiers) : 0 i/crlf, 0 w/crlf, 0 BOM, 0 \r.
Cause       Absence de règle eol=lf dans .gitattributes et appels Path.write_text() sans newline="\n".
Remède      Types/Lint/CI — Appliqué : .gitattributes racine mis à jour, écritures centralisées dans evangile_common.atomic_write_text(), contrôle LF intégré dans verify_all.py et .github/workflows/verify.yml.
Statut      Résolu
```

```text
ID          AUDIT-HYG-002
Sévérité    Mineure
Critère     HYG-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py ; render_pdf.py ; tests/test_evangile.py
Preuve      Audit initial : 2 directives `# noqa: E402`. Remédiation vérifiée (#19, #31, #34) : scripts/ structuré en paquet (__init__.py, imports relatifs/absolus propres, importlib.import_module dans les tests) ; verify_all.py (tokenize) prouve 0 directive de suppression lint sur 26/26 scripts Python et 0 violation AST E402.
Cause       Mutation de sys.path avant import et contournement PEP 8 par `# noqa: E402`.
Remède      Architecture/API — Appliqué : paquet scripts/ propre sans mutation sys.path en production, zéro `# noqa`, vérifié dans test_evangile.py et verify_all.py.
Statut      Résolu
```

```text
ID          AUDIT-HYG-003
Sévérité    Mineure
Critère     HYG-07
Lieu        Evangile/.agents/skills/etude-livre/SKILL.md:1
Preuve      Audit initial : `SKILL.md` débutait par `---\r\n`. Remédiation vérifiée (#19, #34) : `SKILL.md` commence à l'octet 0 par `---\n` (UTF-8 LF sans BOM), vérifié par test_zero_noqa_and_lf_in_scripts_and_skill et verify_all.py (3/3 SKILL.md en LF strict).
Cause       Absence de `*.md text eol=lf` dans `.gitattributes`.
Remède      Types/Lint/CI — Appliqué : `*.md text eol=lf` dans `.gitattributes`, fichier normalisé LF et garde automatisé dans test_evangile.py + verify_all.py.
Statut      Résolu
```

### 4.2 Architecture et idempotence (`ARCH`)

```text
ID          AUDIT-ARCH-001
Sévérité    Moyenne
Critère     ARCH-03
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_leaves.py ; nav_evangile.py
Preuve      Audit initial : `render_leaves.py --book 18` effaçait SS:BAR/SS:CRUMB/SS:PAGER. Remédiation vérifiée (#19, #34) : `nav_evangile.process_evangile(..., book_filter=...)` appelé même en mode mono-livre ; `test_render_leaves_single_book_18_is_idempotent_with_nav` et double passe isolée confirment 0 diff, 0 CRLF et présence intégrale de SS:BAR/SS:CRUMB/SS:PAGER.
Cause       Garde `and not target_ident` désactivant silencieusement `nav_evangile` en mode `--book`.
Remède      Architecture/API — Appliqué : filtrage mono-livre dans `nav_evangile.py` et appel systématique depuis `render_leaves.py`, verrouillé par test `pytest`.
Statut      Résolu
```

```text
ID          AUDIT-ARCH-002
Sévérité    Moyenne
Critère     ARCH-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_pdf.py ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py
Preuve      Audit initial : 35 faux écarts d'accent via generate.py externe et trace brute si pandoc absent. Remédiation vérifiée (#19, #34) : `render_pdf.py --ascii-slug` valide `287/287` JSON à `0` erreur ; `etude_livre.py:render_pdf_from_md` pré-vérifie `shutil.which("pandoc")` avec message clair sur `stderr` (prouvé par `test_render_pdf_from_md_checks_pandoc_and_leaks_nothing`).
Cause       Divergence de slugs ASCII vs accentués dans un script hors dépôt et absence de pré-vérification des binaires externes.
Remède      Architecture/API — Appliqué : générateur local versionné `render_pdf.py` avec `--ascii-slug` et pré-vérification `shutil.which("pandoc")` dans `etude_livre.py`.
Statut      Résolu
```

```text
ID          AUDIT-ARCH-003
Sévérité    Haute
Critère     ARCH-05, PROTO-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py
Preuve      Audit initial : 8/15 mutations PROTO-04 passaient `verify` en exit 0. Remédiation vérifiée (#19, #31, #34) : `cmd_verify` étendu (orphelins `os.walk`, PDF `%PDF-`/`%%EOF`/PyMuPDF `\x00`, liens/ancres sur toutes les feuilles HTML, compteur `Counter` sur `id`, casse stricte `_exists_case_sensitive` via `os.listdir`, parsing JSON systématique, couverture NEG79 `1..V_max`, ancres `#fragment` dans `Plan-Serie-*.md`, script mixte latin/grec). `test_evangile.py` prouve `16/16` mutations (`M01..M16`) rejetées et `27/27` livres verts.
Cause       Vérifications incomplètes (absence de scan orphelins/feuilles/PDF, `set` sur `id`, `Path.exists()` insensible à la casse sous Windows, JSON non parsé sans `--verses`, `#fragment` MD ignoré).
Remède      Tests comportementaux / CI — Appliqué : durcissement complet de `cmd_verify` + `16` tests de mutation `PROTO-04` dans `tests/test_evangile.py` exécutés par `scripts/verify_all.py` et CI.
Statut      Résolu
```

### 4.3 Code Python (`PY`)

```text
ID          AUDIT-PY-001
Sévérité    Moyenne
Critère     PY-01
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_leaves.py ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py
Preuve      Audit initial : 317 `<i>...<b>...</b>...</i>` ignorés par regex dans `render_leaves.py` et parsing regex dans `extract_portal_spec`. Remédiation vérifiée (#19, #34) : `_SafeInlineParser(HTMLParser)` dans `render_leaves.py` (0 `<i>...<b>...</b>...</i>` sans `lang` sur `314` HTML) et `_DomBuilder(HTMLParser)` dans `extract_portal_spec` (`0` diff sur `27/27` portails, résistant au réordonnancement d'attributs dans `test_portal_round_trip_html_parser`).
Cause       Parsing de HTML imbriqué par expressions régulières non récursives.
Remède      Architecture/API — Appliqué : migration sur `html.parser` (stdlib) avec tests de round-trip et d'imbrication `<i>...<b>...</b>...</i>`.
Statut      Résolu
```

```text
ID          AUDIT-PY-002
Sévérité    Moyenne
Critère     PY-02
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py
Preuve      Audit initial : champs portail non échappés et `render_leaves.h()` perméable à `<script>`/`<img onerror>`. Remédiation vérifiée (#19, #34) : `_esc_plain()` / `_esc_portal_inline()` appliqués à tous les champs non-`*_html` dans `render_portal_html()`, et `render_leaves.h()` échappe tout HTML puis ne restaure que `<i>`/`<b>` équilibrés sans attributs (`test_render_leaves_h_neutralizes_xss_and_preserves_nested_i_b`, `test_render_portal_html_escapes_all_plain_fields`).
Cause       Absence d'échappement systématique des champs texte brut et filtrage uniquement sur `&` nus.
Remède      Architecture/API — Appliqué : échappement strict par liste blanche `html.parser` et tests unitaires d'injection XSS.
Statut      Résolu
```

```text
ID          AUDIT-PY-003
Sévérité    Moyenne
Critère     PY-03, HYG-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py ; render_leaves.py ; etude_livre.py
Preuve      Audit initial : tracebacks bruts CLI sur `nav_evangile.py`/`render_leaves.py` et `except Exception` avalant `RateLimitError` dans `etude_livre.py`. Remédiation vérifiée (#19, #34) : `main()` encapsulé sans traceback (`test_cli_errors_no_raw_traceback`), `except RateLimitError: raise` explicite dans `cmd_collect`, `except (OSError, ValueError)` ciblé dans `HttpClient`.
Cause       Absence de gestionnaire d'erreurs CLI de haut niveau et clauses `except Exception` trop larges.
Remède      Architecture/API — Appliqué : erreurs CLI propres sur `stderr` (exit non nul sans traceback) et captures d'exceptions restreintes.
Statut      Résolu
```

```text
ID          AUDIT-PY-004
Sévérité    Moyenne
Critère     PY-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; nav_evangile.py ; evangile_common.py
Preuve      Audit initial : fuite de `plan-*.css`/`plan-*.html` dans `$env:TEMP`, bug `\r\r\n` / branche morte `crlf` dans `nav_evangile.py`, écritures non atomiques sans `newline="\n"`. Remédiation vérifiée (#19, #34) : `render_pdf_from_md` tourne dans `with tempfile.TemporaryDirectory():`, branche `crlf` supprimée (`test_nav_evangile_never_emits_cr`), toutes écritures passent par `evangile_common.atomic_write_text`/`atomic_write_bytes`.
Cause       Fichiers temporaires non nettoyés, double traduction CRLF sous Windows et écritures directes non atomiques.
Remède      Architecture/API — Appliqué : `TemporaryDirectory`, suppression de la branche CRLF et écriture atomique UTF-8 LF généralisée.
Statut      Résolu
```

```text
ID          AUDIT-PY-005
Sévérité    Moyenne
Critère     PY-05, ARCH-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py
Preuve      Audit initial : absence de `timeout`, chemins Chrome Windows codés en dur, `pdf_path.unlink()` avant rendu. Remédiation vérifiée (#19, #34) : `timeout=120` sur les `subprocess.run`, `find_browser_binary()` (`CHROME_BIN` + `shutil.which` + Windows/macOS/Linux), génération dans `tmp_pdf` puis remplacement atomique `atomic_write_bytes`.
Cause       Hypothèse monoplateforme Windows sans garde de délai ni remplacement atomique.
Remède      Architecture/API — Appliqué : résolution multiplateforme du navigateur, `timeout=120` et remplacement atomique après vérification du PDF.
Statut      Résolu
```

```text
ID          AUDIT-PY-006
Sévérité    Moyenne
Critère     PY-06
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; Evangile/.agents/skills/etude-livre/SKILL.md
Preuve      Audit initial : `Retry-After` ignoré sur 429, `num` non validé dans `cmd_lexicon`, espace parasite `" Englishman's Concordance"`, stockage silencieux de `clean_inline(raw)[:2000]`. Remédiation vérifiée (#19, #34) : `_parse_retry_after()` honoré (borné) dans `HttpClient` (`test_http_client_honors_retry_after_and_raises_ratelimit`), validation `^\d+$` dans `cmd_lexicon` (`test_cli_errors_no_raw_traceback`), regex corrigée et levée d'erreur explicite sur échec d'extraction.
Cause       Absence de respect de `Retry-After` et de validation stricte des entrées/extractions HTTP.
Remède      Architecture/API — Appliqué : `Retry-After` borné, validation Strong `^\d+$` et échec explicite en cas de réponse non parsable.
Statut      Résolu
```

```text
ID          AUDIT-PY-007
Sévérité    Mineure
Critère     PY-07
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_pdf.py (remplace dans le dépôt le générateur hors dépôt `~/.gemini/config/.../generate.py`)
Preuve      Audit initial : générateur externe non déterministe sans `rl_config.invariant = 1`. Remédiation vérifiée (#19, #31, #34) : création du générateur local versionné `Evangile/.agents/skills/etude-livre/scripts/render_pdf.py` avec `rl_config.invariant = 1` et rendu en `BytesIO`, sans modifier les fichiers hors dépôt sous `~/.gemini/config/` ; double rendu SHA-256 binaire identique prouvé dans `render_pdf.py --selftest` et `test_render_pdf_determinism_unicode_and_ascii_slug`.
Cause       Dépendance à un générateur externe non versionné n'activant pas l'invariance ReportLab.
Remède      Architecture/API — Appliqué : générateur local versionné `render_pdf.py` déterministe SHA-256 et vérifié par `pytest`.
Statut      Résolu
```

```text
ID          AUDIT-PY-008
Sévérité    Moyenne
Critère     PY-08
Lieu        Evangile/.agents/skills/etude-livre/scripts/evangile_common.py ; nav_evangile.py ; tests/test_evangile.py ; .github/workflows/verify.yml
Preuve      Audit initial : 0 test unitaire, duplication multi-fichiers, `insert_fn` non typé. Remédiation vérifiée (#19, #24, #29, #31, #34) : `evangile_common.py` factorise tables/utilitaires, `insert_fn: Callable[[str, str], str]` typé, `tests/test_evangile.py` (`54/54 PASSED`), `0` violation AST `E4`/`E7`/`E9`/`F` sur `26/26` `.py` (`#34`), et `ruff check` activé en CI dans `.github/workflows/verify.yml:60` (note `PROTO-02` : binaires locaux `ruff`/`mypy` absents de l'hôte).
Cause       Croissance incrémentale de scripts autonomes sans module commun, suite de tests ni CI.
Remède      Tests comportementaux / Types/Lint/CI — Appliqué : factorisation `evangile_common.py`, typage, `54` tests `pytest` et `ruff check` en CI.
Statut      Résolu
```

### 4.4 HTML sémantique et liens (`HTML`)

```text
ID          AUDIT-HTML-001
Sévérité    Mineure
Critère     HTML-04
Lieu        index.html
Preuve      Audit initial : `evangile.css`, `.ss-skip` et `evangile.js` hors marqueurs `SS:*` dans `index.html`. Remédiation vérifiée (#18, #24, #34) : marqueurs `SS:HEAD`, `SS:BAR` et `SS:SCRIPT` alignés dans `index.html` et contrôlés automatiquement par `scripts/verify_all.py` (`SS:* OK`).
Cause       Maintenance manuelle d'`index.html` hors pipeline `nav_evangile.py`.
Remède      Architecture/API — Appliqué : alignement exact des trois blocs `SS:*` dans `index.html` + garde dans `verify_all.py`.
Statut      Résolu
```

```text
ID          AUDIT-HTML-002
Sévérité    Moyenne
Critère     HTML-06, PY-01
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_leaves.py
Preuve      Audit initial : 317 `<i>...<b>...</b>...</i>` sans `lang`, 32 hébreux omis, faux positifs `lang="el"` sur mots français (`Assomption de Moïse`, `avec`, `mais`, `foi`, `amour`, `Pourquoi?`, `Qui?`, `Comment?`, `joie`, `quand`). Remédiation vérifiée (#19, #31, #34) : `_SafeInlineParser` + `_classify_italic_lang()` complétés (`ï`, `ā/ī/ū/ĕ/ś`, circonflexes sémitiques, `_FRENCH_ONLY_WORDS`, `_GREEK_CLAUSE_HINTS_RE`) et `287` feuilles régénérées ; `0` `<i>...<b>...</b>...</i>` sans `lang` sur les `314` HTML, `0` faux positif français `lang="el"`, `25` tests paramétrés dans `test_evangile.py`.
Cause       Heuristique lexicale incomplète et regex `<i>([^<]*)</i>` aveugle aux sous-balises `<b>`.
Remède      Architecture/API + Tests comportementaux — Appliqué : parseur `html.parser`, tables lexicales complétées, feuilles régénérées et tests de régression `pytest`.
Statut      Résolu
```

### 4.5 CSS, design system et impression (`CSS`)

```text
ID          AUDIT-CSS-001
Sévérité    Moyenne
Critère     CSS-01
Lieu        assets/nav.css ; Evangile/assets/evangile.css
Preuve      Audit initial : 34 classes orphelines (18 + 16), 39 `!important` écran, `.renvoi` appliqué au SVG `<text class="renvoi">` d'`index.html`. Remédiation vérifiée (#18, #34) : purge des 34 classes mortes (`0` classe morte contre `1 242` HTML), `@layer ss-nav, ss-evangile` ramenant les `!important` écran à `0` (`nav.css`) et `1` utilitaire `.is-hidden` (`evangile.css`), `.renvoi:not(svg *)` isolé (`svg text.renvoi` `containerType='normal'` vérifié sous Chrome 159).
Cause       Règles pré-migration MWG conservées sans purge et sélecteur `.renvoi` non restreint hors `<svg>`.
Remède      Types/Lint/CI — Appliqué : purge complète, couches `@layer`, restriction `:not(svg *)` et contrôle automatisé dans `tests/test_shared_web.mjs`.
Statut      Résolu
```

```text
ID          AUDIT-CSS-002
Sévérité    Mineure
Critère     CSS-01
Lieu        Evangile/assets/evangile.css:6
Preuve      Audit initial : commentaire affirmant `zero impact sur CoramDeo/`. Remédiation vérifiée (#18, #34) : en-tête corrigé pour documenter l'empilement réel `nav.css -> evangile.css -> coramdeo.css`.
Cause       Commentaire d'en-tête non mis à jour après unification MWG.
Remède      Prose — Appliqué : commentaire mis à jour dans `Evangile/assets/evangile.css`.
Statut      Résolu
```

```text
ID          AUDIT-CSS-003
Sévérité    Moyenne
Critère     CSS-02
Lieu        Evangile/assets/evangile.css ; index.html ; assets/nav.js ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; render_leaves.py ; nav_evangile.py
Preuve      Audit initial : `prefers-contrast: more` excluait `sepia`/`light` et `<meta name="color-scheme" content="dark">` était statique. Remédiation vérifiée (#18, #19, #34) : blocs `@media (prefers-contrast: more)` ajoutés pour `sepia` et `light` (renforcement mesuré sous Chrome 159 dans `tests/test_shared_web.mjs`), `<meta name="color-scheme" content="dark light">` sur `315/315` HTML et synchronisé par `applyTheme()` dans `assets/nav.js`.
Cause       Exclusion de `sepia`/`light` dans la media query et balise `<meta>` statique.
Remède      Architecture/API — Appliqué : surcharges `prefers-contrast: more` sur les 3 thèmes, `content="dark light"` partout et synchronisation JS.
Statut      Résolu
```

```text
ID          AUDIT-CSS-004
Sévérité    Mineure
Critère     CSS-03
Lieu        Evangile/assets/evangile.css ; assets/nav.css
Preuve      Audit initial : `.ev-toc__num` (`12,8 px`), `.ss-bar__kbd` (`10,6 px`) et 10 déclarations `< 0.875rem`. Remédiation vérifiée (#18, #34) : tailles alignées sur `>= 14 px` / `var(--ev-label-size)` ; Chrome 159 CDP (`tests/test_shared_web.mjs`) mesure **`0` police active `< 14 px`**.
Cause       Tailles codées en dur sous le plancher `14 px`.
Remède      Architecture/API — Appliqué : alignement sur `>= 14 px` vérifié par test DOM headless.
Statut      Résolu
```

```text
ID          AUDIT-CSS-005
Sévérité    Moyenne
Critère     CSS-06
Lieu        Evangile/assets/evangile.css ; Evangile/assets/evangile.js
Preuve      Audit initial : `container-type: inline-size` actif en print, `<details>` fermés tronquant `Matthieu 5` et GTY, `break-inside: avoid` sur grandes cartes, jetons print incomplets. Remédiation vérifiée (#18, #34) : `@media print` applique `container-type: normal !important`, redéfinit `--ev-on-accent: #ffffff` et `--ev-focus: #14110f`, retire `break-inside: avoid` des grandes cartes, et `evangile.js` ouvre/restaure `.ev-passage-box`/`.sources`/`.repli`/`.ev-hero-verse` sur `beforeprint`/`afterprint` ; `Page.printToPDF` + PyMuPDF (`tests/test_shared_web.mjs`) prouve `34` pages sur `Matthieu 5`, versets `1..48` + tableau GTY `2218` présents et `0` `container-type: inline-size`.
Cause       Feuille `@media print` et cycle d'ouverture d'impression des `<details>` incomplets.
Remède      Architecture/API — Appliqué : correctifs `@media print` + `beforeprint`/`afterprint` vérifiés par génération PDF réelle Chrome + PyMuPDF.
Statut      Résolu
```

### 4.6 JavaScript et sécurité DOM (`JS`)

```text
ID          AUDIT-JS-001
Sévérité    Haute
Critère     JS-02
Lieu        assets/nav.js
Preuve      Audit initial : `localStorage['ss_last_read'].rel = 'javascript:alert(1)'` injectait un lien XSS dans `index.html`. Remédiation vérifiée (#18, #34) : `isSafeRelPath(p)` stricte (liste blanche `index.html`/`Evangile/`/`CoramDeo/`, décodage percent, rejet schémas/`//`/`\`/`..`/contrôle) appliquée dans `getLastRead()`, `saveLastRead()` et `relUrl()` ; `tests/test_shared_web.mjs` prouve `7/7` payloads rejetés (`0` `href` dangereux) et `Evangile/10%20-%20%C3%89ph%C3%A9siens/index.html` accepté.
Cause       Absence de validation de `ss_last_read.rel` avant construction d'URL `href`.
Remède      Architecture/API + Tests comportementaux — Appliqué : garde `isSafeRelPath()` et test de régression XSS sous Chrome 159 CDP.
Statut      Résolu
```

```text
ID          AUDIT-JS-002
Sévérité    Mineure
Critère     JS-05
Lieu        Evangile/assets/evangile.js
Preuve      Audit initial : paramètre mort `targetSelector` dans `setupScrollspy(linkSelector, targetSelector)`. Remédiation vérifiée (#18, #34) : paramètre inutilisé retiré de la signature et de ses appels.
Cause       Paramètre résiduel issu d'une refactorisation antérieure.
Remède      Architecture/API — Appliqué : signature nettoyée dans `Evangile/assets/evangile.js`.
Statut      Résolu
```

```text
ID          AUDIT-JS-003
Sévérité    Moyenne
Critère     JS-06
Lieu        assets/nav.js ; Evangile/assets/evangile.js
Preuve      Audit initial : `"l’Église"` (`U+2019`) donnait `0` résultat et `syncOrphanDividers()` laissait 3 `.divider` orphelins sur `evangile` + `"jude"`. Remédiation vérifiée (#18, #34) : `.replace(/[\u2018\u2019\u02BC]/g, "'")` ajouté dans `norm()` et `syncOrphanDividers()` réécrit par conteneur ; `tests/test_shared_web.mjs` prouve `l’Église` = `10/10` (accueil), `l’Évangile` = `10/10` (Matthieu) et `0` `.divider` orphelin/consécutif/sous `.pole-tete`.
Cause       Oubli des apostrophes typographiques dans `norm()` et parcours incomplet des frères visibles.
Remède      Architecture/API + Tests comportementaux — Appliqué et verrouillé sous Chrome 159 CDP.
Statut      Résolu
```

### 4.7 Accessibilité WCAG 2.2 (`A11Y`)

```text
ID          AUDIT-A11Y-001
Sévérité    Moyenne
Critère     A11Y-01
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; Evangile/assets/evangile.css
Preuve      Audit initial : `PLAN_PDF_CSS` `th` (`#B8862B`) mesurait `3,24:1`, commentaire `evangile.css:27` surévalué, jetons print incomplets. Remédiation vérifiée (#18, #19, #24, #34) : `PLAN_PDF_CSS` `th` assombri à `#7A5300` (**`6,85:1`** sur `#ffffff`, `27/27` `Plan-Serie-*.pdf` régénérés), commentaire `evangile.css:27` corrigé, `@media print` complété ; `verify_all.py` valide `231/231` paires WCAG 2.2 AA (`0` échec).
Cause       Couleur d'en-tête PDF trop pâle sur papier blanc, commentaire non vérifié par calcul et jetons print partiels.
Remède      Architecture/API + Tests comportementaux — Appliqué et encodé dans `test_evangile.py` + `scripts/verify_all.py`.
Statut      Résolu
```

```text
ID          AUDIT-A11Y-002
Sévérité    Haute
Critère     A11Y-02
Lieu        assets/nav.js ; assets/nav.css ; Evangile/assets/evangile.css
Preuve      Audit initial : fuite de focus `Tab` hors de `div#ss-jump-modal`, absence de sémantique `combobox`, `div#ss-prefs-pop` persistant sur `focusout`. Remédiation vérifiée (#18, #34) : `#ss-jump-modal` migré en `<dialog>` natif (`showModal()`, confinement `Tab`/`Shift+Tab`, `Escape` + restauration focus, stylé sur 3 thèmes), motif WAI-ARIA APG `combobox`/`listbox`/`option`/`aria-activedescendant`, et fermeture `#ss-prefs-pop` sur `focusout` (prouvé sous Chrome 159 dans `tests/test_shared_web.mjs`).
Cause       Modale implémentée sur `<div>` sans confinement clavier ni attributs combobox, et absence d'écouteur `focusout` sur le popover.
Remède      Architecture/API + Tests comportementaux — Appliqué et verrouillé par test clavier Chrome 159 CDP.
Statut      Résolu
```

```text
ID          AUDIT-A11Y-003
Sévérité    Mineure
Critère     A11Y-04
Lieu        Evangile/assets/evangile.css ; assets/nav.css
Preuve      Audit initial : cibles interactives sous `44 px` et omission de `.ss-prefs__btn`/`.ss-pager__extra a` dans `prefers-reduced-motion`. Remédiation vérifiée (#18, #34) : cibles `.livre__titre-lien`, `.maitre h3 a`, `.logos a`, `.e-titre a`, `.mouvements__lien`, `.s-titre a` portées à `>= 44 px` et transitions réduites à `0s` sur les deux sélecteurs ; `tests/test_shared_web.mjs` mesure `0` cible `< 44 px` et `reduced-motion: 0s`.
Cause       Liens inline de titres sans hauteur minimale `44 px` et liste `prefers-reduced-motion` incomplète.
Remède      Architecture/API — Appliqué et vérifié par mesure DOM Chrome 159 CDP.
Statut      Résolu
```

### 4.8 Performance Web et médias (`PERF`)

```text
ID          AUDIT-PERF-001
Sévérité    Moyenne
Critère     PERF-02, JS-05
Lieu        Evangile/assets/evangile.css ; Evangile/assets/evangile.js
Preuve      Audit initial : 3/3 chargements directs sur `#livre-27`, `#sermon-28`, `#reflexion` atterrissaient hors viewport (`5 322–12 308 px`). Remédiation vérifiée (#18, #34) : retrait de `content-visibility: auto` sur `.sermon`, `.epitre`, `body.ev-leaf main > article.section` + `alignInitialHash()` instantané ; `tests/test_shared_web.mjs` mesure `3/3` ancres dans le viewport (`#livre-27@146px`, `#sermon-28@255px`, `#reflexion@254px`).
Cause       `content-visibility: auto` combiné à des hauteurs intrinsèques estimées trop basses et `scroll-behavior: smooth`.
Remède      Architecture/API + Tests comportementaux — Appliqué et verrouillé sous Chrome 159 CDP.
Statut      Résolu
```

```text
ID          AUDIT-PERF-002
Sévérité    Mineure
Critère     PERF-01
Lieu        CoramDeo/indexPanorama.jpeg
Preuve      Audit initial : JPEG de repli à `3,10 Mo` (`3 103 605` octets). Remédiation vérifiée (#18, #34) : recompressé en JPEG progressif à **`348 971` octets (`340,8 Kio`)** en conservant strictement `3754×1056` (prouvé par Pillow dans `tests/test_shared_web.mjs`).
Cause       JPEG source non optimisé en repli du `<picture>`.
Remède      Architecture/API — Appliqué et contrôlé par `tests/test_shared_web.mjs`.
Statut      Résolu
```

### 4.9 Données, éditorial et PDF (`DATA` / `PDF`)

```text
ID          AUDIT-DATA-001
Sévérité    Haute
Critère     DATA-02
Lieu        Evangile/07 - 1 Corinthiens/ (16 ch.) ; Evangile/08 - 2 Corinthiens/ (13 ch.) ; Evangile/09 - Galates/ (6 ch.) ; Evangile/13 - 1 Thessaloniciens/ (ch. 1–3)
Preuve      Audit initial : 38/260 chapitres tronqués à 3–7 entrées de versets. Remédiation vérifiée (#19, #34) : 885 versets NEG79 complets (`1..V_max`) intégrés dans les 38 JSON (0 écart sur `key_verse`, 0 `\u2014`, ligatures `œ` intactes), `.md`/`.html`/`.pdf` régénérés ; **`260/260` chapitres NT complets** et contrôlés systématiquement par `etude_livre.py verify` + `test_proto04_m14_empty_or_truncated_verses_rejected`.
Cause       Production initiale avec versets clés sélectionnés et absence de contrôle `1..V_max` dans `verify`.
Remède      Architecture/API + Types/Lint/CI — Appliqué : 38 chapitres complétés, dérivés régénérés et table NEG79 `260` chapitres verrouillée dans `evangile_common.py` + `cmd_verify`.
Statut      Résolu
```

```text
ID          AUDIT-DATA-002
Sévérité    Mineure
Critère     DATA-02
Lieu        Evangile/README.md:11 ; Evangile/.agents/skills/etude-livre/SKILL.md
Preuve      Audit initial : `Evangile/README.md:11` mentionnait « CSS et JS en ligne » et `SKILL.md` citait d'anciens noms de fichiers de `cmd_collect` ainsi qu'un panneau AT non collecté. Remédiation vérifiée (#19, #34) : `Evangile/README.md` et `SKILL.md` alignés sur `assets/` externes, les noms réels (`sblgntapp_<sbl>.txt`, `interlinear_parsed.json`, `intro_<mob>.txt`, `sermons/summary.json`), le saut AT et `render_pdf.py`, vérifiés par `test_zero_noqa_and_lf_in_scripts_and_skill`.
Cause       Documentation non synchronisée après refactorisations MWG et `cmd_collect`.
Remède      Prose + Tests comportementaux — Appliqué et vérifié dans `test_evangile.py`.
Statut      Résolu
```

```text
ID          AUDIT-DATA-003
Sévérité    Mineure
Critère     DATA-03
Lieu        Evangile/20 - Jacques/Sommaire/Recherche-MacArthur-Jacques-1-5.json ; CoramDeo/tools/gty-index.json ; Evangile/27 - Apocalypse/
Preuve      Audit initial : `Kύριος`/`antitasσεtai` dans Jacques Sommaire, 5 codes GTY absents de `gty-index.json`, 18 codes Apocalypse sous 2 variantes d'URL. Remédiation vérifiée (#19, #21, #34) : `Κύριος`/`antitassetai` corrigés (`0` mot mixte sur `287` JSON, garde actif dans `verify` + `test_proto04_m16`), `5` codes ajoutés dans `CoramDeo/tools/gty-index.json` (`1 830/1 830` codes présents sur `2 652` entrées), `21` occurrences (`18` codes `66-31..66-48`) normalisées vers `https://www.gty.org/sermons/<code>` et dérivés régénérés (`0` URL avec slug).
Cause       Saisie manuelle sans détecteur de script mixte ni synchronisation GTY.
Remède      Types/Lint/CI — Appliqué : données corrigées, `gty-index.json` synchronisé et détecteur script mixte intégré à `etude_livre.py verify`.
Statut      Résolu
```

```text
ID          AUDIT-PDF-001
Sévérité    Haute
Critère     PDF-01, PY-07
Lieu        Evangile/ (71/287 fichiers Recherche-MacArthur-*.pdf) ; Evangile/.agents/skills/etude-livre/scripts/render_pdf.py
Preuve      Audit initial : `71/314` PDF (`235` octets `\x00` dans `208` spans `.notdef`) pour `𝔓`, `⟦`/`⟧`, `א`, `Ψ`, `γ`, `Kύριος`. Remédiation vérifiée (#19, #31, #34) : `render_pdf.py` ajoute le repli Unicode par caractère vérifié sur `charToGlyph` (`Times New Roman` pour grec/hébreu, `Segoe UI Symbol` pour `⟦`/`⟧`) et substitution typographique contrôlée `𝔓` → `P` italique (évitant la troncature `ToUnicode` hors-BMP de ReportLab) ; `87` PDF/MD régénérés ; PyMuPDF contre-vérifie **`314/314` PDF (`5 320` pages) à `0` erreur, `0` `\x00`, `0` `U+FFFD`, `0` span `.notdef`, `0` `U+1D51`** et `etude_livre.py verify` bloque tout futur `\x00`.
Cause       Absence de repli de police Unicode hors `CrimsonPro` dans ReportLab et gestion hors-BMP défaillante de `TTFont`.
Remède      Architecture/API + Types/Lint/CI — Appliqué : `render_pdf.py` local + régénération + garde PyMuPDF intégré dans `etude_livre.py verify`.
Statut      Résolu
```

### 4.10 Hygiène Git, licences et vérifiabilité (`GIT`)

```text
ID          AUDIT-GIT-001
Sévérité    Moyenne
Critère     GIT-02
Lieu        .gitignore
Preuve      Audit initial : `.gitignore` racine limité à 3 motifs, laissant `Evangile/` et la racine non protégés contre les artefacts temporaires, `.env` et sources protégées. Remédiation vérifiée (#18, #34) : `.gitignore` racine consolidé avec tous les motifs transversaux (`* - Copie*`, `*_temp.json`, `ruvector.db`, `.env`, `NEG - *.md`, `JMA - *.md`, `NEG - MacArthur.pdf`, `Vallée de la Vision.pdf`, `*.docx`, `*.pptx`, `.pytest_cache/`, `__pycache__/`, `*.pyc`, `.ruff_cache/`).
Cause       Règles d'exclusion confinées à `CoramDeo/.gitignore`.
Remède      Types/Lint/CI — Appliqué : consolidation des exclusions dans `.gitignore` racine.
Statut      Résolu
```

```text
ID          AUDIT-GIT-002
Sévérité    Mineure
Critère     GIT-03, DATA-03
Lieu        LICENSE ; README.md ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; render_leaves.py ; evangile_common.py
Preuve      Audit initial : `LICENSE` et `README.md` omettaient `assets/` et `Evangile/assets/`, et `0/314` pages HTML d'`Evangile/` portaient `.footer__ia` ou un lien `LICENSE`. Remédiation vérifiée (#18, #19, #24, #34) : `assets/`, `Evangile/assets/`, `CoramDeo/assets/`, `scripts/` et `tests/` ajoutés sous MIT dans `LICENSE` et `README.md` ; `.footer__ia` et lien `LICENSE` (`../../LICENSE` sur `27` portails, `../../../LICENSE` sur `287` feuilles) uniformisés sur les `314/314` HTML d'`Evangile/` et vérifiés sans lien brisé.
Cause       Liste MIT non mise à jour et gabarits de pieds de page `Evangile/` non alignés sur `index.html`.
Remède      Prose + Architecture/API — Appliqué : `LICENSE`/`README.md` mis à jour et pieds de page générés uniformisés sur `314/314` HTML.
Statut      Résolu
```

```text
ID          AUDIT-GIT-003
Sévérité    Moyenne
Critère     GIT-04
Lieu        scripts/verify_all.py ; .github/workflows/verify.yml ; README.md ; LICENSE
Preuve      Audit initial : aucun script maître racine ni workflow CI. Remédiation vérifiée (#24, #29, #34) : création de `scripts/verify_all.py` (lecture seule, `17/17 PASS` avec `--all` en `126,2 s`, `SIDE_EFFECTS_IDENTICAL=True`) et de `.github/workflows/verify.yml` (YAML valide, matrice `ubuntu-latest` + `windows-latest`, contrôle `0` CRLF, `ruff check` sur `26/26` `.py`, suite complète + Chrome CDP Linux).
Cause       Outillage de vérification éclaté par sous-répertoire sans orchestration ni CI.
Remède      Types/Lint/CI — Appliqué : orchestrateur racine `scripts/verify_all.py` et workflow GitHub Actions `.github/workflows/verify.yml`.
Statut      Résolu
```

---

## 5. Clôture

### 5.1 Conditions GO / NO-GO

L'audit est **GO** si et seulement si toutes les conditions ci-dessous sont satisfaites :

- [x] **Critères `P0` et constats critiques/hauts** : **`0/24` critère `P0` en `ÉCHEC`** (`24/24` `VALIDÉ`) et **`0` constat Critique ou Haute ouvert** (`5/5` Haute résolus : `AUDIT-ARCH-003`, `AUDIT-JS-001`, `AUDIT-A11Y-002`, `AUDIT-DATA-001`, `AUDIT-PDF-001` ; `36/36` constats résolus au total).
- [x] **Portes et idempotence sur clone neuf (`PROTO-07`)** : `python -B scripts/verify_all.py --all` **`17/17 PASS`**, `nav_evangile.py --dry-run` (`0` modifié sur `314` HTML), `27/27` `etude_livre.py verify` durcis verts, double passe isolée (`341` fichiers, `0` diff, `0` CRLF) et clone neuf `PROTO-07` (`4 175` fichiers, `0` CRLF, `0` BOM, `14/14 PASS`).
- [x] **Intégrité des données et PDF (`DATA-02`, `PDF-01`)** : **`260/260` chapitres NT complets `1..V_max` NEG79** (`38` chapitres complétés) et **`314/314` PDF (`5 320` pages) à `0` octet `\x00` / `.notdef`**.
- [x] **Sécurité DOM et accessibilité clavier (`JS-02`, `A11Y-02`)** : `isSafeRelPath()` valide (`7/7` payloads rejetés), `#ss-jump-modal` en `<dialog>` + `showModal()` + `combobox`, `#ss-prefs-pop` fermé sur `focusout` (`12/12 PASS` dans `tests/test_shared_web.mjs`).
- [x] **Gardes prouvés capables d'échouer (`PROTO-04`)** : **`16/16` mutations témoins (`M01..M16`) rejetées** par `etude_livre.py verify` dans `tests/test_evangile.py` (`54/54 PASSED`).
- [x] **Sources canoniques, autonomie hors ligne, liens, ancres, HTML5, Reflow, CSS, Impression et Performance** : `46/49` critères `VALIDÉ` par preuves réelles contre-vérifiées (`#34`).
- [ ] **Prérequis hors-hôte consignés (`PROTO-02`, non bloquants localement)** : `gitleaks` (`HYG-12`), binaires locaux `ruff`/`mypy` (`PY-08` — `ruff check` exécuté automatiquement dès le premier run GitHub Actions de `.github/workflows/verify.yml`) et passe visuelle moteurs `Firefox`/`Safari` (`CSS-05`).

**Verdict final : `GO`** (`24/24` `P0` validés, `36/36` constats résolus, `17/17` portes `scripts/verify_all.py --all` vertes ; `3` prérequis hors-hôte honnêtement consignés en `PROTO-02`).

### 5.2 Livrables

1. **Rapport d'audit mis à jour** : `Evangile/Audit.md` (`36/36` constats résolus, verdict `GO`).
2. **Nouveaux modules, tests et orchestration versionnés** :
   - `Evangile/.agents/skills/etude-livre/scripts/evangile_common.py`, `__init__.py`, `render_pdf.py` et `tests/test_evangile.py` (`54` tests, dont `16` mutations `PROTO-04`).
   - `scripts/verify_all.py` (`17` portes en lecture seule), `.github/workflows/verify.yml` (CI Windows + Ubuntu) et `tests/test_shared_web.mjs` (`12` contrôles Chrome CDP + PyMuPDF + Pillow).
3. **Dossiers de preuves hors arbre suivi (`PROTO-06`)** : `$env:TEMP\audit-evangile\` (baseline `d58b3d2`/`699bbee`), `$env:TEMP\fix-evangile\` (remédiation `Evangile/`) et `$env:TEMP\verify-stage2\` (contre-vérification indépendante `#34` incluant clone neuf `PROTO-07`).

### 5.3 Encodage réalisé (pyramide de déterminisme)

| Niveau de pyramide | Constats encodés | Mise en œuvre effective dans le dépôt |
|---|---|---|
| **1. Architecture / API** | `AUDIT-JS-001`, `AUDIT-A11Y-002`, `AUDIT-PDF-001`, `AUDIT-ARCH-001`, `AUDIT-ARCH-002`, `AUDIT-PY-001`, `AUDIT-PY-002`, `AUDIT-PY-004`, `AUDIT-PY-005`, `AUDIT-PY-006`, `AUDIT-CSS-003`, `AUDIT-CSS-005`, `AUDIT-PERF-001`, `AUDIT-JS-003`, `AUDIT-DATA-001` | `#ss-jump-modal` en `<dialog>` + `showModal()` + `combobox` ; `isSafeRelPath()` ; `render_pdf.py` local déterministe avec repli Unicode vérifié par `charToGlyph` ; `38` chapitres NEG79 complétés (`260/260`) ; `evangile_common.atomic_write_text` + `TemporaryDirectory()` ; `html.parser` sur `render_leaves.py` et `etude_livre.py` ; `norm()` normalisant `’` ; `@media print`, `prefers-contrast: more` (3 thèmes) et ancres profondes corrigés. |
| **2. Types / AST / Lint / CI** | `AUDIT-HYG-001`, `AUDIT-HYG-002`, `AUDIT-HYG-003`, `AUDIT-GIT-001`, `AUDIT-GIT-003`, `AUDIT-CSS-001`, `AUDIT-A11Y-001`, `AUDIT-DATA-003`, `AUDIT-PY-007` | `.gitattributes` racine (`eol=lf`), `.gitignore` consolidé, `scripts/verify_all.py` + `.github/workflows/verify.yml` (Ubuntu + Windows, `ruff check` sur `26/26` `.py`, `0` CRLF, WCAG AA `231` paires, `0` suppression lint), `rl_config.invariant = 1`, garde PyMuPDF `.notdef` et script mixte dans `verify`. |
| **3. Tests comportementaux** | `AUDIT-ARCH-003`, `AUDIT-PY-003`, `AUDIT-PY-008`, `AUDIT-HTML-002`, `AUDIT-CSS-004`, `AUDIT-A11Y-003` | `tests/test_evangile.py` (`54/54`, dont `16/16` mutations `PROTO-04`, CLI sans traceback, XSS, `_classify_italic_lang()`, round-trip portails, `--book 18`, déterminisme PDF) et `tests/test_shared_web.mjs` (`12/12` Chrome 159 CDP : XSS, clavier, ancres profondes, impression `<details>`, plancher `14 px`, cibles `44 px`, `0` classe morte). |
| **4. Prose** | `AUDIT-CSS-002`, `AUDIT-DATA-002`, `AUDIT-GIT-002`, `AUDIT-HTML-001`, `AUDIT-JS-002`, `AUDIT-PERF-002` | `Evangile/README.md`, `SKILL.md`, `evangile.css:6,27`, `LICENSE`, `README.md`, `index.html` (`SS:*`) et `314` pieds de page HTML (`.footer__ia` + `LICENSE`) alignés ; `CoramDeo/indexPanorama.jpeg` recompressé à `340,8 Kio` ; `targetSelector` mort retiré. |
