# Audit exhaustif du code · `CoramDeo/` (dépôt `SolaScriptura`)

Audit complet du sous-répertoire `CoramDeo/` et de la couche partagée qu'il consomme (`assets/nav.{css,js}`, `Evangile/assets/evangile.{css,js}`, `Evangile/assets/panorama-home.webp`, `index.html`, `README.md`, `.gitattributes`, `.gitignore`, `LICENSE`, `scripts/verify_all.py`, `.github/workflows/verify.yml`, `tests/test_shared_web.mjs`), conduit en **régime Production** sur preuves réelles exécutées.

- **Verdict global** : **`GO`** (`0` constat **Critique**, `0` **Haute**, `0` **Moyenne**, `0` **Mineure** ouvert ; **`43/43` constats `Résolu`** ; **`0/19` critère `P0` en `ÉCHEC`** ; **`46` `VALIDÉ`** + **`2` `NON EXÉCUTÉ`** pour prérequis hors-hôte `PROTO-02` : `PY-08` `ruff`/`mypy` locaux et `CSS-05` moteurs `Firefox`/`WebKit`).
- **Traçabilité (`PROTO-06` / `PROTO-08`)** :
  1. **Audit initial (`NO-GO`)** : base initiale `d58b3d2` (`d58b3d235559176325b703b4ddedca273ac53fa6`), révision de clôture `699bbee` (`699bbee67d18c3627a975a07112759afdd5ccb67`), date `2026-12-17 07:12–07:33 -05:00` (`1` Critique, `3` Haute, `22` Moyenne, `17` Mineure ; `10/19` `P0` en `ÉCHEC`). Dérive `d58b3d2 → 699bbee` : `index.html | 8 ++++++++` (`<details class="ev-details ev-hero-verse">` Tite 2.11-14, sans impact sur `CoramDeo/`).
  2. **Remédiation complète et contre-vérification indépendante (`GO`)** : `2026-12-17 08:03–08:57 -05:00`, après `699bbee` — remédiation de la couche partagée/CI (`#18`, `#24`, `#29`), d'`Evangile/` (`#19`, `#31`) et de `CoramDeo/` (`#21`, `#30`), suivie d'une contre-vérification contradictoire indépendante en lecture seule (`#34` : `17/17 PASS` sur `scripts/verify_all.py --all`, `951/951` PDF, `41/41 pytest`, `12/12 test_shared_web.mjs`, `8/8` Chrome `159` CDP `CoramDeo/`, `PROTO-07` clone neuf `0` CRLF / `0` BOM).
- **Hôte et outils** : `AGBLAPTOP` · Windows 11 Professionnel `10.0.26320` · Intel Core Ultra 9 275HX · `git 2.56.1.windows.2` (`core.autocrlf=true`) · `Python 3.14.11` · `Node v26.15.0` · `Chrome 159.0.8154.108` (CDP headless) · `reportlab 5.1.3` · `pymupdf`/`fitz 2.2` · `Pillow 13.0.0` · `bs4 4.15.0` · `pytest 9.2.0` · `PyYAML`.
- **Prérequis absents sur l'hôte (`PROTO-02`, vérifié ≠ déduit)** :
  - `ruff` et `mypy` absents localement (`PY-08` demeure `NON EXÉCUTÉ` localement ; `ruff check` est toutefois activé sur les `26/26` scripts Python dans `.github/workflows/verify.yml` dès le premier run CI et validé à `0` violation AST équivalente `E4`/`E7`/`E9`/`F` sur l'hôte ; `mypy` n'est pas invoqué par le workflow).
  - Moteurs `Firefox` et `WebKit` pilotés absents (`CSS-05` demeure `NON EXÉCUTÉ` ; volet Chromium `159` et repli statique `100vh` avant `100dvh` validés).
  - `CORAMDEO_SOURCES` absent (`ARCH-04` : gardes sans `CORAMDEO_SOURCES` validés à `rc=2` sans traceback sur les 4 scripts concernés ; extraction sur sources privées non redistribuables non exécutée).
  - `gitleaks` / `trufflehog` absents (`HYG-12` validé par balayage regex sur l'arbre et l'historique ; contrôle d'entropie non exécuté).
- **Périmètre chiffré post-remédiation** : `2 891` fichiers dans `CoramDeo/` hors présent rapport (`2 892` avec `Audit.md`, contre `2 945` avant déduplication de `60` logos et ajout de `6` fichiers : `Puritains/puritains.{css,js}`, `tools/__init__.py`, `tools/common.py`, `tools/tests/{__init__.py,test_coramdeo.py}`) — soit `925` pages publiées (`924` `index.html` + `Puritains.html`) + `2` gabarits `.claude/` (`927` HTML), `18` `.py`, `953` `.md`, `951` `.pdf` (`8 411` pages), `32` `.json`, `3` images (`LogoEBC.avif`, `LogoScriptura.webp`, `indexPanorama.jpeg`), `2` `.css`, `2` `.js`, `.gitattributes`, `.gitignore`, `LICENSE` — plus `13` fichiers partagés racine / CI / Web (`assets/nav.{css,js}`, `Evangile/assets/evangile.{css,js}`, `Evangile/assets/panorama-home.webp`, `index.html`, `README.md`, `.gitattributes`, `.gitignore`, `LICENSE`, `scripts/verify_all.py`, `.github/workflows/verify.yml`, `tests/test_shared_web.mjs`).
- **Note de cadrage (articulation des référentiels)** : la méthode, le protocole (`PROTO-01..08`), la légende (`Auto`/`Outiller`/`Manuel`/`Matériel` et sévérités `Critique`/`Haute`/`Moyenne`/`Mineure`), le tableau de bord `P0/P1/P2`, la matrice des portes, le gabarit `AUDIT-<DOMAINE>-<NNN>`, la section Clôture et les critères transversaux transférables (`HYG-01`, `HYG-04`, `HYG-07`, `HYG-12`) proviennent de `c:\Github\Fibonacci\AuditCriteria.md`. Les critères techniques applicables à `CoramDeo/` (`ARCH-01..05`, `PY-01..04`, `PY-07..08`, `HTML-01..06`, `CSS-01..06`, `JS-01..06`, `A11Y-01..04`, `PERF-01..03`, `DATA-01..03`, `PDF-01`, `GIT-01..04`) proviennent de `c:\Github\SolaScriptura\AuditCriteria.md`. **Hors périmètre** : moteurs CUDA/C++/Go/Rust/Colab, Cockpit, Atlas et suite consolidée de `Fibonacci/AuditCriteria.md`, ainsi que les critères propres à `Evangile/` (`PY-05`, `PY-06`, portails/feuilles/plans `Evangile/`).
- **Preuves temporaires (`PROTO-06`)** : harnais d'audit initial (`$env:TEMP\audit-coramdeo\`), vérifications de remédiation (`$env:TEMP\fix-coramdeo\`) et contre-vérification indépendante (`$env:TEMP\verify-stage2\`, incluant le clone neuf `PROTO-07`) exécutés exclusivement hors arbre suivi (`0` artefact temporaire dans le dépôt).

---

### Tableau de bord

| Domaine | Préfixe | Critères | P0 | P1 | P2 | VALIDÉ | ÉCHEC | NON EXÉCUTÉ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Hygiène transversale | `HYG` | 4 | 2 | 1 | 1 | 4 | 0 | 0 |
| Architecture, sources et idempotence | `ARCH` | 5 | 3 | 2 | 0 | 5 | 0 | 0 |
| Code Python | `PY` | 6 | 2 | 4 | 0 | 5 | 0 | 1 |
| HTML, contrats DOM et liens | `HTML` | 6 | 3 | 2 | 1 | 6 | 0 | 0 |
| CSS, design system et impression | `CSS` | 6 | 1 | 4 | 1 | 5 | 0 | 1 |
| JavaScript client et sécurité DOM | `JS` | 6 | 1 | 4 | 1 | 6 | 0 | 0 |
| Accessibilité WCAG 2.2 | `A11Y` | 4 | 2 | 2 | 0 | 4 | 0 | 0 |
| Performance Web et médias | `PERF` | 3 | 0 | 2 | 1 | 3 | 0 | 0 |
| Données, éditorial et PDF | `DATA` / `PDF` | 4 | 3 | 1 | 0 | 4 | 0 | 0 |
| Hygiène Git, licences et vérification | `GIT` | 4 | 2 | 2 | 0 | 4 | 0 | 0 |
| **Total** | | **48** | **19** | **24** | **5** | **46** | **0** | **2** |

**Constats (`43/43` `Résolu`, `0` ouvert)** : **`0` Critique** · **`0` Haute** · **`0` Moyenne** · **`0` Mineure** (initialement `1` Critique, `3` Haute, `22` Moyenne, `17` Mineure). Sur les `19` critères `P0`, **`19` sont `VALIDÉ`**, **`0` sont `ÉCHEC`** et **`0` sont `NON EXÉCUTÉ`**. Les `2` critères `NON EXÉCUTÉ` concernent des prérequis hors-hôte (`PY-08` `P1` et `CSS-05` `P2`).

---

## 0. Protocole d'audit (`PROTO-01` à `PROTO-08`)

| ID | Règle | Application sur `CoramDeo/` (audit initial + contre-vérification `#34`) |
|---|---|---|
| **`PROTO-01`** | **Preuve réelle sur artefact exécuté** | Toutes les portes (`G1..G6`, `scripts/verify_all.py --all`, `pytest`, `test_shared_web.mjs`), analyses DOM/JSON/PDF (`PyMuPDF`, `Pillow`), tests ReportLab/CLI, mesures Chrome `159.0.8154.108` CDP (`8/8 PASS` `CoramDeo/` + `12/12 PASS` partagé) et calculs WCAG (`231` paires) sont prouvés par sorties réelles de commandes. |
| **`PROTO-02`** | **Vérifié ≠ déduit** | Les `5` critères Web précédemment `NON EXÉCUTÉ` faute de Playwright (`CSS-02`, `CSS-04` dynamique, `JS-05`, `PERF-02`, `PERF-03`) ont été prouvés par Chrome `159` CDP (`#34`). Demeurent `NON EXÉCUTÉ — prérequis : <outil>` les seuls `2` critères hors-hôte (`PY-08` `ruff`/`mypy` locaux ; `CSS-05` moteurs `Firefox`/`WebKit`). Sont également consignés explicitement : `CORAMDEO_SOURCES` absent pour l'extraction sur sources privées (`ARCH-04`, gardes d'erreur validés `rc=2`) et `gitleaks`/`trufflehog` absents (`HYG-12`). |
| **`PROTO-03`** | **Exhaustivité sans filtre** | Tous les `43` constats (Critique à Mineure) sont conservés au [§ 4](#4-catalogue-des-constats) avec leur diagnostic initial, leur preuve de résolution vérifiée et le statut `Résolu`. |
| **`PROTO-04`** | **Les gardes doivent pouvoir échouer** | `16/16` mutations témoins (`M1..M8` + anciens faux négatifs `FN1..FN8`) encodées de façon permanente dans `CoramDeo/tools/tests/test_coramdeo.py` et **toutes rejetées (`16/16`)** ([§ 2.2](#22-preuves-de-mutation-proto-04)). |
| **`PROTO-05`** | **Ressources externes à `0`** | Sans objet Colab (`0 CU` ; aucune requête réseau effectuée pendant l'audit ni la contre-vérification). |
| **`PROTO-06`** | **Preuves traçables** | Trace `d58b3d2` → `699bbee` → remédiation contre-vérifiée (`#18`, `#21`, `#24`, `#29`, `#30`, `#34`), hôte `AGBLAPTOP`, harnais temporaires isolés dans `$env:TEMP\{audit-coramdeo,fix-coramdeo,verify-stage2}\`. |
| **`PROTO-07`** | **Clone neuf** | Contre-vérification (`#34`) dans `$env:TEMP\verify-stage2\proto07\` avec `core.autocrlf=true` et `core.longpaths=true` : `4 175` fichiers (`git ls-files --eol` → `0` `i/crlf`, `0` `i/mixed`, `0` `w/crlf`, `0` `w/mixed`), `2 906` fichiers texte (`0` BOM, `0` `\r`), `python -B scripts/verify_all.py --fast --strict-worktree-eol` → **`14/14 PASS` en `84,7 s` (`rc=0`)**. |
| **`PROTO-08`** | **Dérive de base** | Base initiale `d58b3d2` → `699bbee` (`index.html` `+8` lignes) → remédiation contrôlée par périmètres strictement disjoints (`fix-shared`, `fix-evangile`, `fix-coramdeo`), contre-vérifiée en lecture seule (`#34`, `SIDE_EFFECTS_IDENTICAL=True`, `0` cache/temporaire). |

---

## 1. Légende

| Colonne | Valeurs |
|---|---|
| **P** (priorité) | **`P0`** bloque le GO · **`P1`** requis pour un audit complet · **`P2`** recommandé |
| **Mode** | **`Auto`** porte ou test existant · **`Outiller`** vérification scriptée par l'auditeur · **`Manuel`** revue humaine ligne par ligne · **`Matériel`** exige matériel/environnement spécialisé |

| Sévérité | Définition opérationnelle adaptée à `CoramDeo/` |
|---|---|
| **Critique** | Injection DOM / XSS exploitable, corruption de données ou de PDF publiés, perte silencieuse de contenu lors d'une régénération, fuite de source protégée ou secret dans Git. |
| **Haute** | Crash ou perte de texte prouvée sur cas courant d'un générateur, blocage d'accessibilité clavier/lecteur d'écran sur composant global, faux négatifs majeurs de l'unique porte qualité, porte rouge sur clone neuf. |
| **Moyenne** | Garde incomplet, non-déterminisme binaire CLI, cas limite non traité sans corruption massive, rupture de repli responsive/impression, dérive mineure source/dérivé, divergence de licence ou règle éditoriale non couverte. |
| **Mineure** | Code mort, duplication, micro-écart documentaire, omission d'attribut `lang` ou de repli CSS secondaire, hygiène sans impact fonctionnel immédiat. |

---

## 2. Synthèse des portes et preuves exécutées

### 2.1 Matrice des portes (post-remédiation, contre-vérifiée `#34`)

| # | Porte | Périmètre / cible | Commande exacte (`python -B`, PowerShell 5.1) | Arbre principal | Clone neuf (`PROTO-07`) | Signal observé (`#21`, `#24`, `#30`, `#34`) |
|---|---|---|---|---|---|---|
| **M0** | Suite maître racine | `17/17` portes (Racine + `Evangile/` + `CoramDeo/` + Web) | `python -B scripts/verify_all.py --all` (racine) | **`PASS`** (`rc=0`) | **`PASS`** (`14/14` `--fast --strict-worktree-eol`) | **`17/17 PASS` en `126,2 s`** (`SIDE_EFFECTS_IDENTICAL=True`) ; `14/14 PASS` en `84,7 s` sur clone neuf |
| **G1** | `pages.py` selftest | Parseur `html.parser`, `parse_md()`, 1-ch., 3-chiffres | `python -B tools/pages.py --selftest` (`CoramDeo/`) | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `selftest OK` ; **`886/886` `source_hash` identiques** à la baseline (`diffs=0`) |
| **G2** | `sources.py` selftest | Parseur références/GTY + `html.escape(..., quote=True)` | `python -B tools/sources.py --selftest` (`CoramDeo/`) | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `selftest OK` |
| **G3a** | `sermon-research` selftest | Extraction sermon + XML `&`/`<`/`>` + SHA-256 | `python -B .claude/skills/sermon-research/assets/generate-pdf.py --selftest` | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `selftest OK : 8 cas + échappement XML + déterminisme` |
| **G3b** | `sermon-series` selftest | Rendu série + XML + SHA-256 + `0` `N\no` | `python -B .claude/skills/sermon-series/assets/generate-pdf.py --selftest` | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `selftest OK` |
| **G4** | `check.py --strict` | Durci (`FN1..FN8`, `Serie.json`, `h1..h6`, Pillow, `—`, `# noqa`) | `python -B tools/check.py --strict` (`CoramDeo/`) | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `OK` (inclut `Puritains.html`, `30` `Recherche.pdf`, `3` Avant-propos PDF) |
| **G5** | `modernize.py --check` | Migration MWG `925` publiées + `2` gabarits | `python -B tools/modernize.py --check` (`CoramDeo/`) | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `0/925 pages publiées à migrer ; 0/2 gabarits à migrer` |
| **G6** | `nav.py --check` | Blocs `SS:*` `925` publiées + `2` gabarits | `python -B tools/nav.py --check` (`CoramDeo/`) | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `0/925 pages publiées à mettre à jour ; 0/2 gabarits à mettre à jour` |
| **T1** | Suite `pytest` `CoramDeo/` | `16/16` mutations `PROTO-04`, XML, SHA-256, CLI, `pages.py` | `python -B -m pytest -p no:cacheprovider tools/tests/test_coramdeo.py` | **`PASS`** (`rc=0`) | n/a | **`41 passed in 40,71 s`** (`0` `__pycache__`/`.pytest_cache`) |
| **T2** | Suite Web partagée CDP | Sécurité DOM, `<dialog>`, ARIA, ancres, print, reflow | `node tests/test_shared_web.mjs` (Chrome `159` CDP) | **`PASS`** (`rc=0`) | n/a | **`12/12 PASS`** (`12,4 s`, `0` erreur console/HTTP) |
| **V1** | Chrome `159` CDP `CoramDeo/` | Reflow `320..1920`, `5` modes, `@container .mots`, `Puritains`, `JS-05`, `PERF-02/03` | Harnais indépendant `$env:TEMP\verify-stage2\` (`#34`) | **`PASS`** (`rc=0`) | n/a | **`8/8 PASS`** (`0/35` débordement, `CLS <= 0,0011`, Luc `1,2–1,3 ms`, `thead=none` à `vw=1024px`) |
| **V2** | PDF (`PyMuPDF`) & GTY | `951` PDF `CoramDeo/` (`8 411` p.) + `1 830` GTY `Evangile/` | Contre-vérification indépendante (`#34`) | **`PASS`** (`rc=0`) | n/a | **`951/951` PDF valides (`0` erreur, `0/30` `N\no`)**, `1 830/1 830` GTY présents (`2 652` entrées) |
| **V3** | Liens, ancres, EOL, AST | `1 240` HTML + `3` README, `26` `.py`, `4 175` fichiers clone | Contre-vérification indépendante (`#34`) | **`PASS`** (`rc=0`) | **`PASS`** (`rc=0`) | `101 473` liens / `38 356` ancres : **`0` brisé**, `0` BOM, `0` CRLF sur `4 175` fichiers clone, `0` violation AST `E4`/`E7`/`E9`/`F` sur `26/26` `.py`, `0` `# noqa` |

### 2.2 Preuves de mutation (`PROTO-04`)

Initialement exécutées sur `$env:TEMP\audit-coramdeo\clone` (où `FN1..FN8` passaient avec `rc=0`), les **`16/16` mutations hostiles** sont désormais encodées de façon permanente dans `CoramDeo/tools/tests/test_coramdeo.py` (isolation `tmp_path`, `41/41 PASSED` en `#21`, `#30`, `#34`) et **toutes rejetées** :

| Cas | Type | Mutation injectée | Porte testée | Avant | Après | Résultat post-remédiation |
|---|---|---|---|---:|---:|---|
| **M1** | Détection attendue | Lien cassé `n_existe_pas.pdf` | `check.py --strict` | `1` | **`1`** | Rejeté (`ERREUR liens`) |
| **M2** | Détection attendue | Modification prose péricope sans régénérer | `check.py --strict` | `1` | **`1`** | Rejeté (`ERREUR md-perime`, `pdf-perime`) |
| **M3** | Détection attendue | Mot `coeur` sans ligature | `check.py --strict` | `1` | **`1`** | Rejeté (`ERREUR ligatures`) |
| **M4** | Détection attendue | Tiret cadratin `—` dans `<main>` | `check.py --strict` | `1` | **`1`** | Rejeté (`ERREUR tiret-cadratin`) |
| **M5** | Détection attendue | Code GTY invalide `99-9999` | `check.py --strict` | `1` | **`1`** | Rejeté (`ERREUR code-hors-index`) |
| **M6** | Détection attendue | Section interdite `## Arc narratif` dans `Serie.md` | `check.py --strict` | `1` | **`1`** | Rejeté (`ERREUR serie-sections-interdites`) |
| **M7** | Détection attendue | Bloc `<style>` inline dans une péricope | `modernize.py --check` | `1` | **`1`** | Rejeté (`pages publiées à migrer`) |
| **M8** | Détection attendue | Altération `data-ss-root` | `nav.py --check` | `1` | **`1`** | Rejeté (`pages publiées à mettre à jour`) |
| **FN1** | Ex-faux négatif | `<a href="index.html" aria-label=""></a>` (`aria-label` vide) | `check.py --strict` | `0` | **`1`** | **Rejeté (`ERREUR liens-accessibles`)** — `AUDIT-ARCH-005` résolu |
| **FN2** | Ex-faux négatif | `<a href="#ancre-totalement-inexistante">saut</a>` | `check.py --strict` | `0` | **`1`** | **Rejeté (`ERREUR ancres`)** — `AUDIT-ARCH-005` résolu |
| **FN3** | Ex-faux négatif | Erreur de casse `../../logoebc.avif` sous Windows | `check.py --strict` | `0` | **`1`** | **Rejeté (`ERREUR liens` via `os.listdir`)** — `AUDIT-ARCH-005` résolu |
| **FN4** | Ex-faux négatif | Lien cassé + `coeur` dans `Puritains.html` | `check.py --strict` | `0` | **`1`** | **Rejeté (`Puritains.html` intégré)** — `AUDIT-ARCH-005` résolu |
| **FN5** | Ex-faux négatif | `00 - Introduction/Recherche.md` ou Avant-propos `.md` modifié sans régénérer `.pdf` | `check.py --strict` | `0` | **`1`** | **Rejeté (`ERREUR intro-pdf-perime` / `avant-propos-pdf-perime`)** — `AUDIT-ARCH-005` résolu |
| **FN6** | Ex-faux négatif | `.pdf` remplacé par `b'CORRUPTED-NOT-A-PDF /Keywords (<hash>)'` | `check.py --strict` | `0` | **`1`** | **Rejeté (`ERREUR pdf-invalide` : `%PDF-`/`%%EOF`/PyMuPDF)** — `AUDIT-ARCH-005` résolu |
| **FN7** | Ex-faux négatif | Option CLI invalide `--strictt` | `check.py --strictt` | `0` | **`2`** | **Rejeté (`argparse`, exit `2`)** — `AUDIT-ARCH-005` résolu |
| **FN8** | Ex-faux négatif | `<main id="mut">` (rupture `ARCH-02`) | `check.py --strict` | `0` | **`1`** | **Rejeté (`ERREUR main-attributs`)** — `AUDIT-ARCH-005` résolu |

Des invariants supplémentaires sont également prouvés rejetés par `test_extra_invariants_heading_skip_img_dims_noqa_serie` : saut `h2→h4`, dimensions `<img>` erronées (Pillow), `# noqa` dans `tools/`, et divergence `Serie.json` ↔ péricopes sur disque.

---

## 3. Matrice complète critère → statut → preuve

| ID | P | Mode | Statut | Preuve exécutée post-remédiation (`#18`, `#21`, `#24`, `#29`, `#30`, `#34`) |
|---|---|---|---|---|
| **`HYG-01`** | P0 | Outiller | **VALIDÉ** | `* text=auto eol=lf` + règles `binary` dans `.gitattributes` racine et `CoramDeo/.gitattributes`. Clone neuf `PROTO-07` (`#34`, `core.autocrlf=true`) : `4 175` fichiers `0` `i/crlf`, `0` `w/crlf`, `2 906` textes `0` BOM / `0` `\r` ; `1 662/1 662` fichiers modifiés/créés en LF sans BOM. (`AUDIT-HYG-001` résolu.) |
| **`HYG-04`** | P0 | Outiller | **VALIDÉ** | `scripts/verify_all.py` (`#24`, `#34`) : `26/26` scripts Python vérifiés par `tokenize` → `0` `# noqa`, `0` `type: ignore`, `0` `@ts-ignore`, `0` `eslint-disable` ; `pdf_utils.py` journalise les erreurs `TTFont` sur `stderr` ; `check.py --strict` interdit `# noqa` dans `CoramDeo/tools/`. (`AUDIT-HYG-002`, `AUDIT-PY-004` résolus.) |
| **`HYG-07`** | P2 | Outiller | **VALIDÉ** | `scripts/verify_all.py` + `check.py --strict` (`#21`, `#34`) : `3/3` `SKILL.md` en LF sans BOM débutant par `---\n`, alignés MWG (retrait `4 - Sermon/` et `<style>`/`<script>` inline), `0` ligature manquante, `0` tiret cadratin. (`AUDIT-HYG-003` résolu.) |
| **`HYG-12`** | P1 | Outiller | **VALIDÉ** | `0` secret détecté par balayage regex sur l'arbre et les commits, `0` source protégée dans l'historique. Note `PROTO-02` : `gitleaks`/`trufflehog` absents sur l'hôte (contrôle d'entropie non exécuté). |
| **`ARCH-01`** | P0 | Auto + Outiller | **VALIDÉ** | `886/886` péricopes (`diffs=0`), `30/30` `Serie.json`↔disque, `30/30` `00 - Introduction/Recherche.md→.pdf`, `3/3` Avant-propos PDF régénérés avec `source_hash` dans `/Keywords` et `--byline` (`PrecisDicipulat`, `PlanEvangélisation`, `Puritains`), `Puritains` `TOTAL_PAGES=7180` dynamique, vrai gabarit `sermon-series/assets/template-presentation.html` (6 sections). (`AUDIT-ARCH-001`, `AUDIT-ARCH-002`, `AUDIT-ARCH-003` résolus.) |
| **`ARCH-02`** | P0 | Auto + Outiller | **VALIDÉ** | `927/927` HTML ont `<main>` strictement nu (`0` attribut), désormais gardé aussi par `check.py --strict` (`FN8`). G4, G5, G6 verts ; `886/886` `source_hash` identiques à la baseline (`diffs=0`). |
| **`ARCH-03`** | P0 | Auto + Outiller | **VALIDÉ** | G5/G6 = `0/925` publiées, `0/2` gabarits (`rc=0`) sur arbre principal et clone neuf ; `verify_all.py --all` `SIDE_EFFECTS_IDENTICAL=True` ; double exécution à point fixe exact en LF sans churn CRLF. |
| **`ARCH-04`** | P1 | Outiller + Manuel | **VALIDÉ** | `extract_at.py` déplace `pymupdf.open()` dans `main()` ; `require_sources_path()` centralisé dans `common.py` et utilisé par `extract_at.py`, `extract_nt.py`, `sources.py`, `attributions.py` : testé sans `CORAMDEO_SOURCES` par `test_missing_coramdeo_sources_exits_2_without_traceback` (`rc=2`, message clair nommant `CORAMDEO_SOURCES`, zéro traceback). Note `PROTO-02` : l'extraction effective sur les sources privées reste `NON EXÉCUTÉ — prérequis : CORAMDEO_SOURCES`. (`AUDIT-ARCH-004` résolu.) |
| **`ARCH-05`** | P1 | Outiller | **VALIDÉ** | `check.py --strict` durci + `CoramDeo/tools/tests/test_coramdeo.py` : **`16/16` mutations `PROTO-04` (`M1..M8` + `FN1..FN8`) toutes rejetées**, plus concordance `Serie.json`↔disque, `h1..h6`, Pillow `width`/`height`, tirets cadratins globaux, ligatures `SKILL.md` et `0` `# noqa`. (`AUDIT-ARCH-005` résolu.) |
| **`PY-01`** | P1 | Manuel + Outiller | **VALIDÉ** | `pages.py` migré sur `html.parser` (stdlib) avec gardes d'indexage (`886/886` `source_hash` identiques, testé sur HTML minifié/imbriqué par `test_pages_html_parser_minified_nested_and_guards`) ; `sources.py:inject()` équilibré ; `extract_nt.py:61` corrigé en `('\u00a0', '\u2002', '\u2003', '\u2004', '\u2005', '\u2009', '\u202f')` couvert par `test_extract_nt_clean_unicode_spaces`. (`AUDIT-PY-001`, `AUDIT-PY-002` résolus.) |
| **`PY-02`** | P0 | Outiller | **VALIDÉ** | `escape_rl()` ajouté dans `pdf_utils.py` et appliqué avant tout `Paragraph()` dans les `2` `generate-pdf.py` (prouvé par `G3a`, `G3b` et `pytest` : `<b>non ferme.`, `<mot>`, `R&D`, `"quote"` rendus intacts sans crash ni perte via PyMuPDF) ; `sources.py` et `nav.py` échappent les attributs avec `html.escape(..., quote=True)`. (`AUDIT-PY-003` résolu.) |
| **`PY-03`** | P1 | Outiller | **VALIDÉ** | `argparse` adopté sur `pages.py`, `sources.py`, `attributions.py`, `check.py`, `series.py`, `regen.py`, `modernize.py`, `nav.py`, `md-to-pdf.py`, `extract_at.py`, `extract_nt.py` (`10` cas CLI testés par `test_cli_argparse_rejects_bad_usage_with_code_2`, `rc=2`, `--help` propre, zéro `IndexError`) ; erreurs `TTFont` journalisées sur `stderr` dans `pdf_utils.py`. (`AUDIT-PY-004` résolu.) |
| **`PY-04`** | P1 | Outiller | **VALIDÉ** | `atomic_write_text` / `atomic_write_json` (UTF-8, `newline="\n"`, tmp adjacent + `os.replace`) déployés dans `common.py`, `pdf_utils.py` et tous les scripts d'écriture (`0` CRLF sur les `.md` générés sous Windows) ; blocs `with` sur tous les `open()` / `pymupdf.open()`. (`AUDIT-PY-005` résolu.) |
| **`PY-07`** | P0 | Outiller | **VALIDÉ** | `rl_config.invariant = 1` activé dans `pdf_utils.py` et `md-to-pdf.py` : déterminisme SHA-256 binaire prouvé sur 2 exécutions CLI consécutives des `3/3` générateurs ReportLab (`pytest` + `G3a`/`G3b`) ; `md-to-pdf.py` utilise une police serif TTF Unicode avec vérification cmap et journalisation explicite sur `stderr` (zéro `?` silencieux). (`AUDIT-PY-006` résolu.) |
| **`PY-08`** | P1 | Auto + Outiller | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : ruff, mypy locaux`. Note : `AUDIT-PY-007` entièrement résolu (`common.py` factorise `BOOKS`/`md_escape_cell`, doublon `sources.py:242-246` et coquille `"ponytail:"` supprimés, `--selftest` étendus sur `pages.py` et `sermon-series/generate-pdf.py`, `5× E741` nettoyés en `#30`) ; scan AST équivalent `E4`/`E7`/`E9`/`F` = `0` violation sur `26/26` `.py` (`#34`) ; `ruff check` activé en CI (`.github/workflows/verify.yml:60`). |
| **`HTML-01`** | P0 | Outiller | **VALIDÉ** | `0` chargement réseau externe sur les `927` HTML et fichiers CSS/JS ; confirmé `0` requête externe / `0` erreur HTTP en Chrome `159` CDP (`#34`). |
| **`HTML-02`** | P0 | Outiller | **VALIDÉ** | Contre-vérification indépendante (`#34`) sur `1 240` HTML publiés + `3` README (`101 473` liens locaux + `46` liens README, casse stricte Windows via `os.listdir`) : **`0` lien brisé, `0` erreur de casse** après déduplication des `60` logos. |
| **`HTML-03`** | P0 | Outiller | **VALIDÉ** | Contre-vérification indépendante (`#34`) sur `1 240` HTML publiés (`38 356` ancres) : **`0` `id` vide, `0` `id` dupliqué, `0` ancre `#fragment` brisée** ; désormais gardé par `check.py --strict` (`FN2`). |
| **`HTML-04`** | P1 | Outiller | **VALIDÉ** | `Puritains.html` externalisé (`Puritains/puritains.{css,js}`), muni des marqueurs `SS:*` et intégré dans `modernize.py --check` (`0/925`), `nav.py --check` (`0/925`) et `check.py --strict` (`FN4`). (`AUDIT-HTML-001` résolu.) |
| **`HTML-05`** | P1 | Outiller | **VALIDÉ** | `4` sauts `h2 → h4` corrigés en `h3` dans `2 - Mission/{1..4}/index.html`, stylés par `.encadre > :is(h3, h4)` ; contrôle `hierarchie-titres` actif dans `check.py --strict` (`0` saut sur `927/927` HTML). (`AUDIT-HTML-002` résolu.) |
| **`HTML-06`** | P2 | Outiller | **VALIDÉ** | `lang="la"` posé sur `.footer__sdg` (`925` publiées + `2` gabarits), `lang="en"` sur `2 855` liens GTY et sur `<i>The Redeemed Man</i>` / `<i>Lordship salvation</i>` (`2 - Mission/`), `lang="he"`/`"el"` sur `4 416` `.mot-gr` (AT vs NT), le tout sans altérer un seul `source_hash` (`886/886` identiques). (`AUDIT-HTML-003` résolu.) |
| **`CSS-01`** | P1 | Outiller + Manuel | **VALIDÉ** | Bloc mobile `.mots` dupliqué retiré de `assets/nav.css` (`#18`) et unifié de façon autonome dans `@container (inline-size < 40rem)` de `coramdeo.css` (`#21`) ; `0` classe morte sur `1 242` HTML, `@layer ss-nav, ss-evangile`, `0` `!important` écran dans `nav.css` et `coramdeo.css`, `.hero__frame` supprimé des `925` pages, commentaire `evangile.css:6` corrigé. (`AUDIT-CSS-001`, `AUDIT-CSS-002` résolus.) |
| **`CSS-02`** | P1 | Outiller + Manuel | **VALIDÉ** | Chrome `159` CDP (`#34`) sur les `5` modes (`dark`, `sepia`, `light`, `prefers-contrast: more`, `forced-colors: active`) sur `cd-*` : rendu sans rupture, `h1`/`.ss-bar` visibles, `<meta name="color-scheme" content="dark light">` présent sur `927/927` HTML et synchronisé dynamiquement par `nav.js`. (`AUDIT-CSS-003` résolu.) |
| **`CSS-03`** | P1 | Outiller | **VALIDÉ** | Plancher `>= 14 px` (`>= var(--ev-label-size)`) appliqué dans `nav.css`, `evangile.css` et `puritains.css` ; prouvé en Chrome `159` CDP (`#18`, `#21`, `#34`) : `0` police calculée `< 14 px`. (`AUDIT-CSS-004` résolu.) |
| **`CSS-04`** | P0 | Outiller | **VALIDÉ** | Chrome `159` CDP (`#34`) : (1) `@container (inline-size < 40rem)` sur `.mots` avec viewport `1024 px` (`>= 48rem`) et conteneur `500 px` → `table=block`, `thead=none`, `td::before="Sens littéral"` (zéro doublon), et retour `table=table` / `td::before=none` à `751 px` ; (2) reflow `320..1920 px` (`5` pages `CoramDeo/` × `7` largeurs) → **`0/35` débordement horizontal**. (`AUDIT-CSS-001` résolu.) |
| **`CSS-05`** | P2 | Manuel + Outiller | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : moteurs Firefox et WebKit pilotés`. Volet Chromium `159` validé ; repli statique `max-block-size: calc(100vh - var(--ev-sticky-h) - 2rem);` ajouté avant `100dvh` dans `coramdeo.css` et `evangile.css`. (`AUDIT-CSS-005` résolu.) |
| **`CSS-06`** | P1 | Outiller + Manuel | **VALIDÉ** | `@media print` neutralise `container-type: normal !important` sur tous les conteneurs (`coramdeo.css`, `evangile.css`, `puritains.css`) et retire `break-inside: avoid` des wrappers de tableaux (gardé sur `tr`) ; `beforeprint`/`afterprint` ouvrent et restaurent `.pur-details` et les `<details>` utiles. Prouvé en Chrome `159` CDP (`#18`, `#21`, `#34`) : **`0` `container-type: inline-size` actif en impression**, `details.pur-details` ouverts/restaurés. (`AUDIT-CSS-006` résolu.) |
| **`JS-01`** | P1 | Manuel + Outiller | **VALIDÉ** | `data-label` statiques ajoutés sur `.tableau` des traités (`2 - Mission/1 - Trinité` : `30` `td[data-label]` sans JS), `tabindex="-1"` statique sur `#hero` (`927/927` HTML), et simulateur statique `Puritains.html` aligné sur `~61 p. / sem.`. (`AUDIT-JS-001` résolu.) |
| **`JS-02`** | P0 | Outiller | **VALIDÉ** | `isSafeRelPath()` (liste blanche stricte + rejet schémas/`//`/`\`/`..`/percent-encodés) appliqué dans `assets/nav.js` (`7/7` payloads malveillants rejetés en `#18`, `12/12` `test_shared_web.mjs`) ; import JSON `Puritains` durci (`<= 64 Kio`, `reader.onerror`, `Object.create(null)` sur liste blanche, rejet `__proto__`/`constructor`/`Array` prouvé en `#21` et `#34`). (`AUDIT-JS-002`, `AUDIT-JS-003` résolus.) |
| **`JS-03`** | P1 | Outiller | **VALIDÉ** | `resolveRoot()`, `currentRelFromRoot()` et `relUrl()` validés sur `4/4` environnements (`file://` Win/POSIX, `localhost`, sous-chemin GitHub Pages) avec garde `isSafeRelPath()`. |
| **`JS-04`** | P1 | Outiller | **VALIDÉ** | `41/41` entrées de `CATALOG` / `NT_BOOKS` dans `assets/nav.js` concordantes avec le disque (`0` URL cassée, `0` écart de compteur). |
| **`JS-05`** | P2 | Outiller | **VALIDÉ** | `70` lignes mortes supprimées dans `assets/nav.js` (`#18`) ; Chrome `159` CDP (`#34`) confirme `.ss-bar` à hauteur constante `55 px`, scrollspy actif sans oscillation et révélation sur `focusin`. (`AUDIT-JS-004` résolu.) |
| **`JS-06`** | P1 | Outiller | **VALIDÉ** | `coramdeo.js` intègre `syncOrphanDividers()` (`0` `.divider` orphelin sur `#mvtK`), reset sur clic TOC masqué (`tocResetWorked: true`), normalisation apostrophes `[\u2018\u2019\u02BC]` (parité non triviale `Matthieu` `d’Abraham` `1=1`, `l’homme` `5=5`, `Luc` `l’incrédulité` `1=1`) et accord singulier (`"1 péricope affichée sur 129."`) ; `Puritains` calcule `TOTAL_PAGES=7180` dynamiquement et affiche un état vide avec bouton de réinitialisation (`#21`, `#34`). (`AUDIT-JS-005`, `AUDIT-JS-006`, `AUDIT-ARCH-002` résolus.) |
| **`A11Y-01`** | P0 | Outiller | **VALIDÉ** | `scripts/verify_all.py` (`#24`, `#34`) : **`231/231` paires WCAG 2.2 AA vérifiées (`0` échec)** sur `PLAN_PDF_CSS` + `7` profils de thèmes (`dark`, `sepia`, `light` + `prefers-contrast: more` étendu à `sepia` et `light`) ; commentaire `evangile.css:27` corrigé (`--ev-ink` AAA vs `--ev-ink-muted` AA). (`AUDIT-A11Y-001` résolu.) |
| **`A11Y-02`** | P0 | Manuel + Outiller | **VALIDÉ** | `#ss-jump-modal` migré en `<dialog>` natif (`showModal()` + confinement `Tab`/`Shift+Tab` + `Escape`/backdrop + restauration focus + patron WAI-ARIA APG `combobox`/`listbox`/`option`/`aria-activedescendant`) et `#ss-prefs-pop` fermé sur `focusout` ; prouvé en Chrome `159` CDP par `test_shared_web.mjs` (`12/12 PASS`, `#18`, `#34`). (`AUDIT-A11Y-002` résolu.) |
| **`A11Y-03`** | P1 | Outiller | **VALIDÉ** | `0` lien/bouton/image/SVG/landmark sans nom accessible (`check.py --strict` rejette désormais `aria-label=""`, `FN1`) et `tabindex="-1"` statique présent sur `#hero` (`927/927` HTML). (`AUDIT-A11Y-003` résolu.) |
| **`A11Y-04`** | P1 | Outiller + Manuel | **VALIDÉ** | `Puritains` dispose de `@media (prefers-reduced-motion: reduce)` (`transitionDuration = 0s` prouvé en Chrome `159`), de régions `aria-live="polite"` sur ses filtres (`6` régions actives) et de `.pur-pill-link` à `44,0 px` (`min-block-size: var(--ev-target)`). (`AUDIT-A11Y-004` résolu.) |
| **`PERF-01`** | P1 | Outiller | **VALIDÉ** | `934` `LogoEBC.avif` corrigés en `width="336" height="506"` (vérifié par Pillow dans `check.py --strict`) ; `60` logos dupliqués supprimés (`-1,89 Mo`, pointage vers `../../../Logo{EBC.avif,Scriptura.webp}`) ; `CoramDeo/indexPanorama.jpeg` recompressé en JPEG progressif (`3,10 Mo` → `340,8 Kio` / `348 971` octets, `3754×1056` préservé, `#18`). (`AUDIT-PERF-001`, `AUDIT-PERF-002` résolus.) |
| **`PERF-02`** | P1 | Outiller | **VALIDÉ** | Chrome `159` CDP (`#34`) : **`CLS <= 0,0011`** mesuré sur `4` pages représentatives `CoramDeo/` ; retrait de `content-visibility: auto` et `alignInitialHash()` instantané → ancres profondes directes dans le viewport (`jacques#reflexion@254px`, `bibliologie#obligations@255px`, `luc#serie@255px`). |
| **`PERF-03`** | P2 | Outiller | **VALIDÉ** | Chrome `159` CDP (`#34`) : temps de réponse du filtre sur `42 - Luc` (`129` péricopes) mesuré à **`maxMs = 1,2–1,3 ms`** (`<< 200 ms`), `0` erreur console/HTTP. |
| **`DATA-01`** | P0 | Outiller | **VALIDÉ** | `32/32` JSON UTF-8 sans BOM valides ; `couverture.json` = `886/886` ; `gty-index.json` enrichi des `5` codes `Evangile/` (`2247`, `42-255`, `44-1`, `44-2`, `45-16` → `2 652` codes uniques, `1 830/1 830` codes `Evangile/` couverts, `#34`) ; `30/30` `Serie.json` concordants. |
| **`DATA-02`** | P0 | Outiller | **VALIDÉ** | `0` lacune ni chevauchement sur `886` péricopes (`30` livres) ; `regen.py:9` corrigé (`924 pages`), `CoramDeo/README.md` complété, et `6` séparateurs `" à "`/`"-"` harmonisés dans `Serie.json`. (`AUDIT-DATA-001` résolu.) |
| **`DATA-03`** | P1 | Auto + Outiller | **VALIDÉ** | `411` tirets cadratins (`1 - Vision/`, `2 - Mission/`, `PlanEvangélisation.md`) et `22` dans `.claude/` remplacés par une ponctuation française naturelle ; règle `tiret-cadratin` étendue à tout `CoramDeo/` dans `check.py --strict` ; paramètres `?srsltid=` retirés de `PrecisDicipulat.md:85,87` (et `.pdf` régénéré). (`AUDIT-DATA-002`, `AUDIT-DATA-003` résolus.) |
| **`PDF-01`** | P0 | Outiller | **VALIDÉ** | Contre-vérification PyMuPDF (`#34`) : **`951/951` PDF (`8 411` pages)** valides (`0` erreur, `0` `\x00`/`U+FFFD`) ; colonne `No` portée à `0.065` dans `sermon-series/assets/generate-pdf.py`, **`30/30` `Serie.pdf` régénérés (`0/30` `"N\no"`)**. (`AUDIT-PDF-001` résolu.) |
| **`GIT-01`** | P0 | Outiller | **VALIDÉ** | `.gitattributes` racine et `CoramDeo/.gitattributes` alignés sur `* text=auto eol=lf` + règles `binary` ; clone neuf `PROTO-07` (`#34`) → `0` CRLF sur `4 175` fichiers. (`AUDIT-HYG-001` résolu.) |
| **`GIT-02`** | P0 | Outiller | **VALIDÉ** | `.gitignore` racine consolidé (`#18`) et `CoramDeo/.gitignore` complété (`.pytest_cache/`, LF) ; `0` cache, bytecode, fichier temporaire ni source protégée dans le dépôt. (`AUDIT-GIT-001` résolu.) |
| **`GIT-03`** | P1 | Manuel + Outiller | **VALIDÉ** | `LICENSE` racine, `CoramDeo/LICENSE` et `CoramDeo/README.md` synchronisés (`index.html` retiré de `CoramDeo/LICENSE`, exclusions MacArthur ajoutées, `*.css`/`*.js`/`*.mjs`/`assets/`/`scripts/`/`tests/` explicitement sous MIT) ; ligne `SS:LICENSE` injectée dans le `<footer>` des `925` pages publiées + `2` gabarits. (`AUDIT-GIT-002` résolu.) |
| **`GIT-04`** | P1 | Auto + Outiller | **VALIDÉ** | Orchestrateur en lecture seule `scripts/verify_all.py` (`17/17 PASS` en `126,2 s`), workflow CI `.github/workflows/verify.yml` (Ubuntu + Windows, `ruff check` sur `26/26` `.py`, `--strict-worktree-eol`, Chrome CDP sur Ubuntu), et `CoramDeo/README.md` complété avec toutes les commandes de vérification. (`AUDIT-GIT-003` résolu.) |

---

## 4. Catalogue des constats

Les `43` constats de l'audit initial sont conservés avec numérotation continue et passés à **`Statut      Résolu`** avec la référence exacte de leur correction et preuve de vérification (`#18`, `#21`, `#24`, `#29`, `#30`, `#34`).

### 4.1 Hygiène transversale (`HYG`)

#### `AUDIT-HYG-001`
```text
ID          AUDIT-HYG-001
Sévérité    Moyenne
Critère     HYG-01, GIT-01
Lieu        .gitattributes:1-13, CoramDeo/.gitattributes:1-4
Preuve      Audit initial : Worktree principal 998 fichiers texte w/crlf ; Clone neuf 1 940/1 940 fichiers texte en w/crlf sous core.autocrlf=true.
Cause       Aucun des deux fichiers .gitattributes n'épinglait « * text=auto eol=lf ».
Remède      Configuration — Ajouter « * text=auto eol=lf » dans .gitattributes racine et CoramDeo/.gitattributes (en conservant les règles binary), puis vérifier sur clone neuf (PROTO-07).
Résolution  .gitattributes racine (#18) et CoramDeo/.gitattributes (#21) épinglés à « * text=auto eol=lf » + règles binary ; 0 CRLF / 0 BOM sur tous les fichiers modifiés/créés ; clone neuf PROTO-07 (#34, core.autocrlf=true) : 4 175 fichiers, 0 i/crlf, 0 w/crlf, 2 906 textes 0 \r / 0 BOM.
Statut      Résolu
```

#### `AUDIT-HYG-002`
```text
ID          AUDIT-HYG-002
Sévérité    Moyenne
Critère     HYG-04
Lieu        CoramDeo/tools/{attributions.py, check.py, modernize.py, nav.py, regen.py, series.py, sources.py}
Preuve      Audit initial : 9 occurrences de « # noqa: E402 » après sys.path.insert(0, ...).
Cause       Manipulation manuelle de sys.path avant les imports compensée par # noqa: E402.
Remède      Architecture / Lint — Structurer tools/ en paquet propre sans # noqa et interdire # noqa par test/CI.
Résolution  Ajout de CoramDeo/tools/__init__.py et common.py (#21), imports paquet/script propres sans # noqa (python tools/<x>.py et python -m tools.<x> testés par pytest) ; 0 directive de suppression lint sur 26/26 .py (verify_all.py #34) et garde check.py --strict actif.
Statut      Résolu
```

#### `AUDIT-HYG-003`
```text
ID          AUDIT-HYG-003
Sévérité    Mineure
Critère     HYG-07
Lieu        CoramDeo/.claude/skills/sermon-research/SKILL.md, CoramDeo/.claude/skills/sermon-series/SKILL.md
Preuve      Audit initial : CRLF sur les 2 SKILL.md, 5 ligatures manquantes, 14 tirets cadratins « — », références obsolètes à « 4 - Sermon/ » et <style>/<script> inline.
Cause       SKILL.md non mis à jour après la migration MWG ni couverts par check.py.
Remède      Test / Prose — Aligner les 2 SKILL.md sur la coquille MWG, corriger ligatures/cadratins/LF et étendre check.py aux SKILL.md.
Résolution  Les 2 SKILL.md (et commentary-sources.md) alignés sur MWG, normalisés en LF sans BOM, 0 ligature manquante, 0 « — », « 4 - Sermon/ » retiré (#21) ; vérifiés par check.py --strict et scripts/verify_all.py (#34).
Statut      Résolu
```

### 4.2 Architecture, sources et idempotence (`ARCH`)

#### `AUDIT-ARCH-001`
```text
ID          AUDIT-ARCH-001
Sévérité    Moyenne
Critère     ARCH-01
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/{PrecisDicipulat.pdf, PlanEvangélisation.pdf, Puritains/Puritains.pdf, md-to-pdf.py}
Preuve      Audit initial : PrecisDicipulat.pdf (4 p. vs 3 p., « > ») et PlanEvangélisation.pdf dérivés de md-to-pdf.py, sans source_hash.
Cause       Absence de source_hash dans /Keywords de md-to-pdf.py et de contrôle dans check.py.
Remède      Test / Outillage — Ajouter source_hash dans /Keywords de md-to-pdf.py, régénérer les PDF avec MD2PDF_BYLINE/--byline explicite et les vérifier dans check.py.
Résolution  md-to-pdf.py inscrit source_hash dans /Keywords et accepte --byline ; PrecisDicipulat.pdf (1c5bd1a23925e8b0), PlanEvangélisation.pdf (c5d4d9e482b3416f) et Puritains.pdf (dee7b770255bef21) régénérés (#21) ; concordance 3/3 validée par check.py --strict (FN5) et PyMuPDF (#34).
Statut      Résolu
```

#### `AUDIT-ARCH-002`
```text
ID          AUDIT-ARCH-002
Sévérité    Moyenne
Critère     ARCH-01, JS-06
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/{Puritains.html, puritains.js, Puritains.md:80}
Preuve      Audit initial : somme réelle 18 modules = 7 180 p. contre TOTAL_PAGES = 7160 en JS ; Puritains.md:80 « ~330 à 400 » vs 360 à 420 p. ; statique « ~60 p. / sem. » vs « ~61 p. / sem. ».
Cause       Chiffres dérivés saisis à la main sans source unique.
Remède      Architecture / Test — Calculer TOTAL_PAGES depuis les 18 modules et aligner Puritains.md:80 et Puritains.html.
Résolution  puritains.js calcule TOTAL_PAGES dynamiquement depuis les attributs data-pages des 18 modules (7 180, h=7 -> 57 mois) ; Puritains.html aligné sur « ~61 p. / sem. » et Puritains.md:80 sur « 360 à 420 pages par module, 7 180 pages au total » ; vérifié en Chrome 159 CDP (#21, #34).
Statut      Résolu
```

#### `AUDIT-ARCH-003`
```text
ID          AUDIT-ARCH-003
Sévérité    Mineure
Critère     ARCH-01
Lieu        CoramDeo/.claude/skills/sermon-series/assets/template-presentation.html
Preuve      Audit initial : copie identique (37 728 car.) du gabarit péricope sermon-research en contradiction avec les 6 sections de sermon-series/SKILL.md.
Cause       Gabarit dupliqué sans adaptation au schéma HTML d'un plan de série.
Remède      Architecture — Fournir un vrai gabarit HTML de série aligné sur ses 6 sections.
Résolution  Vrai gabarit HTML de série créé (#introduction, #argument, #unites, #doctrine, #textes-exigeants, #mise-en-oeuvre) et intégré à modernize.py --check / nav.py --check (0/2 gabarits à migrer/mettre à jour, #21, #34).
Statut      Résolu
```

#### `AUDIT-ARCH-004`
```text
ID          AUDIT-ARCH-004
Sévérité    Moyenne
Critère     ARCH-04
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/{extract_at.py, extract_nt.py}, CoramDeo/tools/{common.py, sources.py, attributions.py}
Preuve      Audit initial : extract_at.py:15 levait pymupdf.FileNotFoundError brut dès l'importation module ; même traceback brut dans extract_nt.py, sources.py, attributions.py.
Cause       Ouverture du PDF/source hors dépôt sans garde préalable et au niveau module dans extract_at.py.
Remède      Architecture — Déplacer fitz.open() dans main() de extract_at.py et centraliser require_sources_path() (exit 2 + message stderr nommant CORAMDEO_SOURCES).
Résolution  pymupdf.open() déplacé dans main() de extract_at.py ; require_sources_path() centralisé dans common.py et appelé par les 4 scripts (#21) ; test_missing_coramdeo_sources_exits_2_without_traceback valide import sans erreur et rc=2 sans traceback (pytest 41/41, #34).
Statut      Résolu
```

#### `AUDIT-ARCH-005`
```text
ID          AUDIT-ARCH-005
Sévérité    Haute
Critère     ARCH-05, PROTO-04
Lieu        CoramDeo/tools/check.py, CoramDeo/tools/tests/test_coramdeo.py
Preuve      Audit initial : 8/8 mutations hostiles (FN1..FN8) retournaient rc=0 (« OK ») sous check.py --strict.
Cause       Recherches regex partielles, absence de résolution sensible à la casse, d'ancres #fragment, d'inclusion Puritains.html, de validation PDF réelle, de garde <main> nu et d'argparse.
Remède      Test / Garde — Durcir check.py et ajouter une suite pytest de régression négative (PROTO-04).
Résolution  check.py durci (parsing HTML réel, aria-label vide, #fragment, casse stricte os.listdir, Puritains.html, 30 Recherche.pdf + 3 Avant-propos PDF, %PDF-/%%EOF/PyMuPDF, <main> nu, argparse exit 2, Serie.json↔disque, h1..h6, Pillow width/height, — global, SKILL.md, 0 # noqa) ; 16/16 mutations PROTO-04 (M1..M8 + FN1..FN8) rejetées dans test_coramdeo.py (41/41 PASSED, #21, #34).
Statut      Résolu
```

### 4.3 Code Python (`PY`)

#### `AUDIT-PY-001`
```text
ID          AUDIT-PY-001
Sévérité    Moyenne
Critère     PY-01
Lieu        CoramDeo/tools/{pages.py, regen.py, sources.py, nav.py}
Preuve      Audit initial : regex dépendantes d'une indentation fixe, <div class="table-wrap">.*?</div> fragile sur <div> imbriqué, indexages sans garde dans pages.py.
Cause       Extraction HTML fondée sur des regex fragiles au lieu d'un parseur DOM.
Remède      Architecture / Test — Migrer pages.py sur html.parser (stdlib) avec gardes et tests unitaires sur HTML minifié/imbriqué.
Résolution  pages.py migré vers html.parser (_DOMBuilder/_Node/parse_html) avec gardes d'indexage et sources.py:inject() équilibré (#21) ; 886/886 source_hash identiques avant/après migration (diffs=0) ; test_pages_html_parser_minified_nested_and_guards vert (pytest 41/41, #34).
Statut      Résolu
```

#### `AUDIT-PY-002`
```text
ID          AUDIT-PY-002
Sévérité    Moyenne
Critère     PY-01
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/extract_nt.py:61
Preuve      Audit initial : tuple de cinq espaces ASCII U+0020 identiques au lieu des espaces Unicode.
Cause       Écrasement des échappements d'espaces Unicode en espaces ASCII littéraux.
Remède      Code / Test — Remplacer par ('\u00a0', '\u2002', '\u2003', '\u2004', '\u2005', '\u2009', '\u202f') et tester clean().
Résolution  Tuple remplacé par les échappements Unicode explicites dans extract_nt.py:61 (#21) et couvert par test_extract_nt_clean_unicode_spaces (pytest 41/41, #34).
Statut      Résolu
```

#### `AUDIT-PY-003`
```text
ID          AUDIT-PY-003
Sévérité    Haute
Critère     PY-02
Lieu        CoramDeo/.claude/shared/pdf_utils.py, CoramDeo/.claude/skills/{sermon-research,sermon-series}/assets/generate-pdf.py, CoramDeo/tools/{sources.py, nav.py}
Preuve      Audit initial : crash ReportLab sur « <b>non ferme. », perte silencieuse de « <mot> », corruption « R&D; » ; échappement attributs incomplet dans sources.py/nav.py.
Cause       Chaînes brutes transmises à reportlab.platypus.Paragraph() sans échappement XML ; quote=False dans nav.py/sources.py.
Remède      Architecture / Test — Créer escape_rl() dans pdf_utils.py avant tout Paragraph(), échapper les attributs avec quote=True et tester &, <, >, ".
Résolution  escape_rl() ajouté dans pdf_utils.py et appliqué à toutes les entrées avant Paragraph() dans les 2 generate-pdf.py ; html.escape(..., quote=True) appliqué dans sources.py et nav.py (#21) ; prouvé par G3a, G3b et pytest (extraction PyMuPDF exacte sans crash ni perte, #34).
Statut      Résolu
```

#### `AUDIT-PY-004`
```text
ID          AUDIT-PY-004
Sévérité    Moyenne
Critère     PY-03, HYG-04
Lieu        CoramDeo/tools/{sources.py, attributions.py, check.py, series.py}, CoramDeo/3 - Pérégrination/00 - Avant-propos/md-to-pdf.py, CoramDeo/.claude/shared/pdf_utils.py
Preuve      Audit initial : IndexError sans argument sur sources.py/md-to-pdf.py, rc=0 silencieux sur --help/options inconnues, « except Exception: continue » dans pdf_utils.py.
Cause       Analyse ad hoc de sys.argv et capture silencieuse d'exceptions TTFont.
Remède      Architecture / Test — Migrer les CLI sur argparse (code 2 sur mauvais usage) et journaliser les erreurs TTFont sur sys.stderr.
Résolution  CLI migrés sur argparse (10 cas d'erreur prouvés rc=2 par test_cli_argparse_rejects_bad_usage_with_code_2 et --help rc=0 sur les 8 modules tools.*) ; erreurs TTFont journalisées sur sys.stderr dans pdf_utils.py (#21, #34).
Statut      Résolu
```

#### `AUDIT-PY-005`
```text
ID          AUDIT-PY-005
Sévérité    Moyenne
Critère     PY-04
Lieu        CoramDeo/tools/common.py, CoramDeo/.claude/shared/pdf_utils.py, CoramDeo/.claude/skills/*/assets/generate-pdf.py, CoramDeo/3 - Pérégrination/00 - Avant-propos/{md-to-pdf.py, extract_nt.py, extract_at.py}, CoramDeo/tools/*
Preuve      Audit initial : .md écrits en CRLF sous Windows par les 2 generate-pdf.py, open() sans with dans md-to-pdf.py, aucune écriture atomique.
Cause       Absence d'un utilitaire d'écriture atomique UTF-8/LF partagé.
Remède      Architecture — Ajouter atomic_write_text() (UTF-8, newline='\n', tmp + os.replace) et utiliser with sur tous les open()/fitz.open().
Résolution  atomic_write_text() et atomic_write_json() déployés dans common.py/pdf_utils.py et tous les scripts de CoramDeo/, blocs with systématiques (#21) ; 0 CRLF vérifié sur les .md générés et tous les fichiers modifiés (#34).
Statut      Résolu
```

#### `AUDIT-PY-006`
```text
ID          AUDIT-PY-006
Sévérité    Moyenne
Critère     PY-07
Lieu        CoramDeo/.claude/shared/pdf_utils.py, CoramDeo/.claude/skills/{sermon-research,sermon-series}/assets/generate-pdf.py, CoramDeo/3 - Pérégrination/00 - Avant-propos/md-to-pdf.py
Preuve      Audit initial : non-déterminisme SHA-256 sur 3/3 CLI ReportLab et substitution silencieuse « ? » dans md-to-pdf.py.
Cause       rl_config.invariant = 1 absent des points d'entrée CLI et police Type1 WinAnsi dans md-to-pdf.py.
Remède      Architecture / Test — Activer rl_config.invariant = 1 dans pdf_utils.py et md-to-pdf.py, enregistrer une police serif TTF Unicode et prouver la parité SHA-256.
Résolution  rl_config.invariant = 1 activé dans pdf_utils.py et md-to-pdf.py ; police serif TTF Unicode + vérification cmap avec journalisation explicite sur stderr dans md-to-pdf.py (#21) ; parité SHA-256 prouvée sur 3/3 CLIs dans pytest (test_coramdeo.py, #34).
Statut      Résolu
```

#### `AUDIT-PY-007`
```text
ID          AUDIT-PY-007
Sévérité    Mineure
Critère     PY-08
Lieu        CoramDeo/tools/{common.py, sources.py, pages.py}, CoramDeo/.claude/shared/pdf_utils.py, CoramDeo/.claude/skills/sermon-series/assets/generate-pdf.py, CoramDeo/3 - Pérégrination/00 - Avant-propos/{extract_nt.py, md-to-pdf.py}
Preuve      Audit initial : assertions dupliquées sources.py:242-246, tables BOOKS/_md_escape_cell dupliquées, --selftest incomplets, coquille « ponytail: » dans pdf_utils.py:4.
Cause       Croissance incrémentale sans module commun ni suite unitaire centralisée.
Remède      Test / Refactoring — Consolider dans common.py, corriger coquille/doublon et étendre les tests unitaires.
Résolution  common.py consolide BOOKS/NT_BOOKS/AT_LABELS et md_escape_cell ; doublon sources.py:242-246 et coquille « ponytail: » corrigés ; pages.py --selftest étendu (parse_md(), Philémon, Luc 3 chiffres) et --selftest ajouté à sermon-series/generate-pdf.py (#21) ; 5× E741 nettoyés dans extract_nt.py et md-to-pdf.py (#30) -> 0 violation AST E4/E7/E9/F sur 18/18 .py de CoramDeo/ (#34).
Statut      Résolu
```

### 4.4 HTML sémantique, contrats DOM et liens (`HTML`)

#### `AUDIT-HTML-001`
```text
ID          AUDIT-HTML-001
Sévérité    Moyenne
Critère     HTML-04
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/{Puritains.html, puritains.css, puritains.js}
Preuve      Audit initial : Puritains.html hors pipeline (0 marqueur SS:*, 1 203 lignes <style> et 320 lignes <script> inline).
Cause       Page applicative autonome maintenue hors nav.py/modernize.py/check.py.
Remède      Architecture — Externaliser puritains.{css,js}, ajouter les marqueurs SS:* et intégrer Puritains.html à nav.py, modernize.py et check.py.
Résolution  CSS/JS externalisés dans Puritains/puritains.{css,js}, marqueurs SS:* ajoutés et page intégrée à modernize.py --check (0/925), nav.py --check (0/925) et check.py --strict (FN4 prouvé par pytest, #21, #34).
Statut      Résolu
```

#### `AUDIT-HTML-002`
```text
ID          AUDIT-HTML-002
Sévérité    Moyenne
Critère     HTML-05
Lieu        CoramDeo/2 - Mission/{1 - Trinité, 2 - Autrui, 3 - Travail, 4 - Héritage}/index.html, CoramDeo/assets/coramdeo.css
Preuve      Audit initial : 4 sauts hiérarchiques h2->h4 dans .encadre.
Cause       Balisage visuel <h4> au lieu de <h3> dans #introduction.
Remède      Code / Garde — Remplacer les 4 <h4> par <h3>, styler .encadre > :is(h3, h4) et vérifier l'absence de saut h1..h6 dans check.py.
Résolution  Les 4 <h4> remplacés par <h3>, .encadre > :is(h3, h4) ajouté dans coramdeo.css, contrôle hierarchie-titres ajouté à check.py --strict et testé par pytest (#21, #34).
Statut      Résolu
```

#### `AUDIT-HTML-003`
```text
ID          AUDIT-HTML-003
Sévérité    Mineure
Critère     HTML-06
Lieu        CoramDeo/ (925 pages publiées + 2 gabarits .claude/), CoramDeo/tools/{modernize.py, nav.py, sources.py}
Preuve      Audit initial : 4 416 .mot-gr sans lang, 2 855 liens GTY sans lang="en", 926 .footer__sdg sans lang="la", titres anglais sans lang="en" dans 2 - Mission/.
Cause       Gabarits et scripts de génération n'émettaient pas les attributs lang sur les fragments allophones.
Remède      Outillage — Poser lang="la", lang="en" et lang="el"/"he" par outillage sans altérer source_hash.
Résolution  modernize.py, nav.py et sources.py appliquent lang="la" (.footer__sdg), lang="en" (2 855 liens GTY + The Redeemed Man / Lordship salvation) et lang="he"/"el" (4 416 .mot-gr) sur 925 publiées + 2 gabarits avec 886/886 source_hash inchangés (#21, #34).
Statut      Résolu
```

### 4.5 CSS, design system MWG, thèmes et impression (`CSS`)

#### `AUDIT-CSS-001`
```text
ID          AUDIT-CSS-001
Sévérité    Moyenne
Critère     CSS-01, CSS-04
Lieu        CoramDeo/assets/coramdeo.css, assets/nav.css
Preuve      Audit initial : @container (inline-size < 40rem) de coramdeo.css injectait td::before sans masquer thead ni passer table/td en display: block lorsque viewport >= 48rem.
Cause       Règles mobile .mots scindées entre nav.css (@media) et coramdeo.css (@container).
Remède      CSS / Test — Retirer la duplication de nav.css et rendre @container (inline-size < 40rem) autonome dans coramdeo.css, puis prouver en navigateur.
Résolution  Bloc mobile .mots retiré de assets/nav.css (#18) et basculement complet (thead masqué + display: block + ::before) unifié dans @container (inline-size < 40rem) de coramdeo.css (#21) ; prouvé en Chrome 159 CDP à vw=1024px/conteneur=500px : table=block, thead=none, td::before="Sens littéral" (#34).
Statut      Résolu
```

#### `AUDIT-CSS-002`
```text
ID          AUDIT-CSS-002
Sévérité    Mineure
Critère     CSS-01
Lieu        assets/nav.css, Evangile/assets/evangile.css, CoramDeo/assets/coramdeo.css, CoramDeo/tools/modernize.py
Preuve      Audit initial : 8 classes historiques mortes dans nav.css/evangile.css, !important évitables (coramdeo.css:97,880), .hero__frame dans 924 HTML, commentaire evangile.css:6 inexact.
Cause       Sédimentation post-migration MWG sans purge ni @layer.
Remède      CSS / Outillage — Purger les 8 sélecteurs morts, retirer .hero__frame, régler la cascade sans !important et corriger evangile.css:6.
Résolution  8 sélecteurs morts purgés (0 classe morte sur 1 242 HTML), @layer ss-nav, ss-evangile mis en place (0 !important écran dans nav.css et coramdeo.css), commentaire evangile.css:6 corrigé (#18), .hero__frame retiré des 925 pages via modernize.py (#21) ; vérifié par test_shared_web.mjs (#34).
Statut      Résolu
```

#### `AUDIT-CSS-003`
```text
ID          AUDIT-CSS-003
Sévérité    Mineure
Critère     CSS-02, HTML-05
Lieu        CoramDeo/tools/modernize.py, assets/nav.js, CoramDeo/ (925 pages + 2 gabarits)
Preuve      Audit initial : 926 HTML déclaraient <meta name="color-scheme" content="dark"> au lieu de "dark light".
Cause       modernize.py injectait content="dark" pour un site à 3 thèmes.
Remède      Outillage — Aligner modernize.py sur content="dark light" et synchroniser dans nav.js.
Résolution  <meta name="color-scheme" content="dark light"> posé sur 927/927 HTML via modernize.py (#21) et synchronisé au changement de thème dans assets/nav.js:applyTheme() (#18) ; validé en Chrome 159 CDP (#34).
Statut      Résolu
```

#### `AUDIT-CSS-004`
```text
ID          AUDIT-CSS-004
Sévérité    Mineure
Critère     CSS-03
Lieu        assets/nav.css, Evangile/assets/evangile.css, CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/puritains.css
Preuve      Audit initial : 8 règles actives sous 0.875rem (14 px) dans nav.css, evangile.css et Puritains.html.
Cause       Tailles inférieures à var(--ev-label-size) non surchargées.
Remède      CSS — Porter toutes ces règles à >= var(--ev-label-size) (>= 14 px).
Résolution  Plancher >= 14 px appliqué dans nav.css, evangile.css (#18) et puritains.css (#21) ; 0 police calculée < 14 px vérifiée en Chrome 159 CDP (#18, #21, #34).
Statut      Résolu
```

#### `AUDIT-CSS-005`
```text
ID          AUDIT-CSS-005
Sévérité    Mineure
Critère     CSS-05
Lieu        CoramDeo/assets/coramdeo.css, Evangile/assets/evangile.css
Preuve      Audit initial : max-block-size: calc(100dvh - ...) sans repli 100vh préalable.
Cause       Unité viewport dynamique sans repli statique.
Remède      CSS — Ajouter la ligne de repli 100vh juste avant 100dvh.
Résolution  Repli « max-block-size: calc(100vh - var(--ev-sticky-h) - 2rem); » ajouté avant 100dvh dans coramdeo.css (#21) et evangile.css (#18).
Statut      Résolu
```

#### `AUDIT-CSS-006`
```text
ID          AUDIT-CSS-006
Sévérité    Moyenne
Critère     CSS-06
Lieu        CoramDeo/assets/coramdeo.css, Evangile/assets/{evangile.css, evangile.js}, CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/{puritains.css, puritains.js}
Preuve      Audit initial : container-type: inline-size non réinitialisé en @media print, break-inside: avoid sur grands wrappers de tableaux, <details class="pur-details"> fermé tronqué à l'impression.
Cause       Feuilles @media print incomplètes et absence de gestion beforeprint/afterprint.
Remède      CSS / JS — Poser container-type: normal !important en @media print, limiter break-inside: avoid aux <tr> et ouvrir les <details> utiles sur beforeprint.
Résolution  container-type: normal !important appliqué en @media print sur tous les conteneurs, break-inside: avoid retiré des grands wrappers (#18, #21), beforeprint/afterprint ajoutés dans evangile.js et puritains.js ; Chrome 159 CDP prouve 0 container-type: inline-size en impression et ouverture/restauration de .pur-details (#18, #21, #34).
Statut      Résolu
```

### 4.6 JavaScript client et sécurité DOM (`JS`)

#### `AUDIT-JS-001`
```text
ID          AUDIT-JS-001
Sévérité    Moyenne
Critère     JS-01
Lieu        CoramDeo/2 - Mission/*/index.html, CoramDeo/tools/modernize.py, CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/Puritains.html
Preuve      Audit initial : .tableau sans data-label statique, 927/927 #hero sans tabindex="-1" statique, Puritains.html statique « ~60 p. / sem. » vs JS « ~61 p. / sem. ».
Cause       Dépendance implicite à JS pour les libellés mobiles et le focus d'évitement.
Remède      HTML / CSS — Poser data-label statiques, ajouter tabindex="-1" sur #hero et aligner Puritains.html.
Résolution  data-label statiques ajoutés sur les .tableau (30 cellules vérifiées sur 2 - Mission/1 - Trinité), tabindex="-1" statique posé sur #hero des 927 HTML via modernize.py, et « ~61 p. / sem. » aligné dans Puritains.html (#21, #34).
Statut      Résolu
```

#### `AUDIT-JS-002`
```text
ID          AUDIT-JS-002
Sévérité    Critique
Critère     JS-02
Lieu        assets/nav.js
Preuve      Audit initial : XSS DOM prouvé via localStorage['ss_last_read'] (« javascript:alert(...) ») et redirection ouverte « //evil.example/phish » dans getLastRead()/relUrl().
Cause       Absence de liste blanche stricte de chemin relatif sûr.
Remède      Architecture / Test — Valider par liste blanche stricte dans getLastRead()/saveLastRead()/relUrl() et tester en Node.js/Chrome.
Résolution  isSafeRelPath() stricte (liste blanche + décodage percent + rejet schémas/double slash/traversées/contrôle) ajoutée dans assets/nav.js (#18) ; 7/7 payloads malveillants rejetés et chemin valide accepté dans tests/test_shared_web.mjs (12/12 PASS, #18, #34).
Statut      Résolu
```

#### `AUDIT-JS-003`
```text
ID          AUDIT-JS-003
Sévérité    Moyenne
Critère     JS-02
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/puritains.js
Preuve      Audit initial : import JSON Puritains acceptait Array, __proto__, constructor, clés arbitraires et fichiers sans borne de taille ni reader.onerror.
Cause       Validation naïve typeof x === 'object' sans reconstruction sur liste blanche.
Remède      Code / Test — Plafonner file.size <= 64 Kio, gérer reader.onerror et reconstruire via Object.create(null) sur liste blanche stricte avec Boolean(...).
Résolution  puritains.js impose MAX_IMPORT_BYTES = 65536, reader.onerror et sanitizeState() sur Object.create(null) avec liste blanche modBoxes/delivBoxes et coercition booléenne (#21) ; payloads __proto__/constructor/Array/>64 Kio rejetés/purgés en Chrome 159 CDP (#21, #34).
Statut      Résolu
```

#### `AUDIT-JS-004`
```text
ID          AUDIT-JS-004
Sévérité    Mineure
Critère     JS-05
Lieu        assets/nav.js
Preuve      Audit initial : 70 lignes mortes (.reveal, header.nav, body.recherche) exécutées à chaque chargement malgré 0 occurrence sur 1 242 HTML.
Cause       Reliquat pré-MWG non purgé.
Remède      Refactoring — Supprimer les 70 lignes mortes de assets/nav.js.
Résolution  Les 70 lignes mortes supprimées dans assets/nav.js (#18) ; vérifié sans régression par test_shared_web.mjs (12/12 PASS) et JS-05 Chrome 159 CDP (#34).
Statut      Résolu
```

#### `AUDIT-JS-005`
```text
ID          AUDIT-JS-005
Sévérité    Moyenne
Critère     JS-06
Lieu        CoramDeo/assets/coramdeo.js, CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/{Puritains.html, puritains.js}
Preuve      Audit initial : sur 11 introductions #mvtK, .divider orphelins non masqués et aucun reset sur clic TOC masqué ; aucun état vide dans Puritains.html.
Cause       coramdeo.js ne portait pas syncOrphanDividers() ni le reset TOC ; Puritains.html omettait un bloc d'état vide.
Remède      Code / Test — Porter syncOrphanDividers() + reset TOC dans coramdeo.js et ajouter un état vide dans Puritains.
Résolution  syncOrphanDividers() et resetIntroFilter() sur clic TOC masqué portés dans coramdeo.js ; état vide #pur-mod-empty + bouton reset ajoutés dans Puritains (#21) ; validés en Chrome 159 CDP (0 .divider orphelin, tocResetWorked=true, état vide visible/réinitialisé, #21, #34).
Statut      Résolu
```

#### `AUDIT-JS-006`
```text
ID          AUDIT-JS-006
Sévérité    Mineure
Critère     JS-06
Lieu        CoramDeo/assets/coramdeo.js, assets/nav.js, Evangile/assets/evangile.js
Preuve      Audit initial : norm() distinguait ’ (U+2019) de ' ; coramdeo.js affichait « péricopes affichées » au pluriel même pour 1 élément.
Cause       Apostrophes typographiques non normalisées dans norm() et pluriel figé.
Remède      Code — Normaliser [\u2018\u2019\u02BC] -> ' dans les 3 scripts et accorder le singulier dans coramdeo.js.
Résolution  .replace(/[\u2018\u2019\u02BC]/g, "'") ajouté dans les 3 scripts (#18, #21) et singulier accordé dans coramdeo.js ; vérifié en Chrome 159 CDP (Matthieu l’homme 5=5, d’Abraham 1=1, Luc l’incrédulité 1=1, « 1 péricope affichée sur 129. », #21, #34).
Statut      Résolu
```

### 4.7 Accessibilité WCAG 2.2 (`A11Y`)

#### `AUDIT-A11Y-001`
```text
ID          AUDIT-A11Y-001
Sévérité    Mineure
Critère     A11Y-01
Lieu        Evangile/assets/evangile.css:27
Preuve      Audit initial : commentaire « Encres (AAA >= 10:1 sur toutes les surfaces) » alors que --ev-ink-muted est AA (5,33–7,49:1).
Cause       Commentaire sur-prometteur confondant encre principale (AAA) et encre secondaire (AA).
Remède      Prose / CSS — Corriger le commentaire evangile.css:27 pour refléter les niveaux réels.
Résolution  Commentaire evangile.css:27 corrigé (--ev-ink AAA vs --ev-ink-muted AA) et contraste prefers-contrast: more étendu à sepia/light (#18) ; 231/231 paires WCAG 2.2 AA vérifiées par scripts/verify_all.py (#24, #34).
Statut      Résolu
```

#### `AUDIT-A11Y-002`
```text
ID          AUDIT-A11Y-002
Sévérité    Haute
Critère     A11Y-02
Lieu        assets/nav.js, assets/nav.css
Preuve      Audit initial : div#ss-jump-modal sans piège de focus ni inert, liste sans combobox/aria-activedescendant, div#ss-prefs-pop sans fermeture focusout.
Cause       Modale en <div> maison au lieu de <dialog> natif et recherche sans patron WAI-ARIA APG combobox.
Remède      Architecture / Test — Migrer vers <dialog> showModal() + combobox/listbox/option/aria-activedescendant et fermer #ss-prefs-pop sur focusout.
Résolution  #ss-jump-modal migré en <dialog> natif (showModal(), piège Tab/Shift+Tab, Escape/backdrop, restauration focus, combobox/listbox/option/aria-activedescendant) et #ss-prefs-pop fermé sur focusout (#18) ; validé en Chrome 159 CDP par test_shared_web.mjs (12/12 PASS, #18, #34).
Statut      Résolu
```

#### `AUDIT-A11Y-003`
```text
ID          AUDIT-A11Y-003
Sévérité    Mineure
Critère     A11Y-03
Lieu        CoramDeo/ (925 pages publiées + 2 gabarits .claude/), CoramDeo/tools/modernize.py
Preuve      Audit initial : 927/927 HTML omettaient tabindex="-1" statique sur #hero.
Cause       Focus #hero confié uniquement à coramdeo.js au runtime.
Remède      Outillage — Ajouter tabindex="-1" statique sur #hero sans impact sur source_hash.
Résolution  tabindex="-1" statique ajouté sur <section class="hero" id="hero"> des 927 HTML (modernize.py + Puritains.html), 0 impact sur les 886 source_hash (#21, #34).
Statut      Résolu
```

#### `AUDIT-A11Y-004`
```text
ID          AUDIT-A11Y-004
Sévérité    Moyenne
Critère     A11Y-04
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/{Puritains.html, puritains.css, puritains.js}
Preuve      Audit initial : 0 bloc prefers-reduced-motion dans Puritains.html, 0 aria-live sur les 2 filtres, .pur-pill-link à 37,6 px (< 44 px).
Cause       Styles et filtres autonomes sans les garde-fous d'accessibilité du design system.
Remède      CSS / HTML / JS — Ajouter prefers-reduced-motion: reduce, deux régions aria-live="polite" et porter .pur-pill-link à >= 44 px.
Résolution  @media (prefers-reduced-motion: reduce) ajouté (0s prouvé en Chrome 159), régions aria-live="polite" (#pur-corpus-status, #pur-mod-status) branchées et .pur-pill-link portée à min-block-size: var(--ev-target) (44,0 px vérifié en Chrome 159 CDP, #21, #34).
Statut      Résolu
```

### 4.8 Performance Web et médias (`PERF`)

#### `AUDIT-PERF-001`
```text
ID          AUDIT-PERF-001
Sévérité    Moyenne
Critère     PERF-01
Lieu        CoramDeo/ (924 pages publiées + 2 gabarits), CoramDeo/tools/{modernize.py, check.py}
Preuve      Audit initial : 934 <img ... LogoEBC.avif> déclaraient width="80" height="250" contre 336×506 réel.
Cause       Dimensions héritées non réécrites ni vérifiées.
Remède      Outillage / Garde — Corriger en width="336" height="506" via modernize.py et vérifier via Pillow dans check.py.
Résolution  Les 934 balises corrigées en width="336" height="506" via modernize.py (#21) et garde Pillow images-dimensions actif dans check.py --strict (testé par pytest, CLS <= 0,0011 en Chrome 159, #34).
Statut      Résolu
```

#### `AUDIT-PERF-002`
```text
ID          AUDIT-PERF-002
Sévérité    Mineure
Critère     PERF-01
Lieu        CoramDeo/3 - Pérégrination/*/00 - Introduction/{LogoEBC.avif, LogoScriptura.webp}, CoramDeo/indexPanorama.jpeg
Preuve      Audit initial : 60 copies identiques de logos (1,89 Mo) dans les 30 dossiers 00 - Introduction/ ; indexPanorama.jpeg à 3,10 Mo.
Cause       Duplication historique par livre et repli JPEG non recompressé.
Remède      Architecture — Dédupliquer les 60 logos vers ../../../Logo{EBC.avif,Scriptura.webp} et recompresser indexPanorama.jpeg.
Résolution  Intros et péricopes pointent vers ../../../LogoEBC.avif et ../../../LogoScriptura.webp, 60 copies redondantes supprimées (-1,89 Mo, 0 lien brisé, #21) ; indexPanorama.jpeg recompressé en JPEG progressif (3,10 Mo -> 340,8 Kio / 348 971 octets, 3754×1056 préservé, #18, #34).
Statut      Résolu
```

### 4.9 Données, éditorial et PDF (`DATA` / `PDF`)

#### `AUDIT-DATA-001`
```text
ID          AUDIT-DATA-001
Sévérité    Mineure
Critère     DATA-02
Lieu        CoramDeo/tools/regen.py:9, CoramDeo/README.md, CoramDeo/3 - Pérégrination/{44 - Actes, 50 - Philippiens, 51 - Colossiens, 52 - 1 Thessaloniciens, 60 - 1 Pierre}/00 - Introduction/Serie.json
Preuve      Audit initial : regen.py:9 citait « 925 pages », CoramDeo/README.md omettait assets/coramdeo.{css,js} et indexPanorama.jpeg, 6 unités Serie.json écrivaient « à » au lieu de « - ».
Cause       Mise à jour partielle après fédération dans index.html racine.
Remède      Prose / Outillage — Corriger regen.py:9, compléter CoramDeo/README.md et harmoniser les 6 séparateurs.
Résolution  regen.py:9 corrigé (« 924 pages »), CoramDeo/README.md complété (structure + commandes de vérification) et 6 séparateurs « à » harmonisés en « - » dans les 5 Serie.json sans rupture de concordance (30/30 livres validés par check.py --strict, #21, #34).
Statut      Résolu
```

#### `AUDIT-DATA-002`
```text
ID          AUDIT-DATA-002
Sévérité    Moyenne
Critère     DATA-03
Lieu        CoramDeo/1 - Vision/*/index.html (4), CoramDeo/2 - Mission/*/index.html (4), CoramDeo/3 - Pérégrination/00 - Avant-propos/PlanEvangélisation.{md,pdf}, CoramDeo/.claude/skills/*, CoramDeo/tools/check.py
Preuve      Audit initial : 411 tirets cadratins « — » dans 9 fichiers hors péricopes + 22 dans .claude/.
Cause       Règle tiret-cadratin de check.py limitée aux seules 886 péricopes.
Remède      Garde / Prose — Remplacer les tirets cadratins par une ponctuation française naturelle, régénérer PlanEvangélisation.pdf et étendre check.py à tout CoramDeo/.
Résolution  411 + 22 tirets cadratins remplacés par une ponctuation française naturelle, PlanEvangélisation.pdf régénéré, et règle tiret-cadratin étendue à tout CoramDeo/ (pages publiées, Avant-propos, SKILL.md) dans check.py --strict (#21, #34).
Statut      Résolu
```

#### `AUDIT-DATA-003`
```text
ID          AUDIT-DATA-003
Sévérité    Mineure
Critère     DATA-03
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/PrecisDicipulat.{md,pdf}
Preuve      Audit initial : 2 paramètres de pistage ?srsltid=... sur blfstore.com et heritagebooks.org.
Cause       URLs copiées depuis Google Search sans nettoyage.
Remède      Prose — Retirer ?srsltid=... et régénérer PrecisDicipulat.pdf.
Résolution  Paramètres ?srsltid=... retirés de PrecisDicipulat.md:85,87 et PrecisDicipulat.pdf régénéré en LF/déterministe (#21, #34).
Statut      Résolu
```

#### `AUDIT-PDF-001`
```text
ID          AUDIT-PDF-001
Sévérité    Mineure
Critère     PDF-01
Lieu        CoramDeo/.claude/skills/sermon-series/assets/generate-pdf.py:87 (et 30/30 Serie.pdf)
Preuve      Audit initial : 30/30 Serie.pdf coupaient l'en-tête « No » en « N\no » (colonne 0 à 0.05).
Cause       Fraction de colonne 0.05 trop étroite par rapport au padding horizontal.
Remède      Code / Test — Porter la colonne 0 à 0.065, régénérer les 30 Serie.pdf et vérifier 0/30 « N\no » via PyMuPDF.
Résolution  Colonne 0 portée à 0.065 dans sermon-series/assets/generate-pdf.py, 30/30 Serie.pdf régénérés via series.py (#21) ; contre-vérification PyMuPDF (#34) confirme 0/30 « N\no » sur 951/951 PDF valides.
Statut      Résolu
```

### 4.10 Hygiène Git, licences et vérification (`GIT`)

#### `AUDIT-GIT-001`
```text
ID          AUDIT-GIT-001
Sévérité    Mineure
Critère     GIT-02
Lieu        .gitignore, CoramDeo/.gitignore
Preuve      Audit initial : .gitignore racine (6 lignes) omettait les règles transversales de CoramDeo/.gitignore.
Cause       Fusion de CoramDeo/ sans remontée des règles génériques à la racine.
Remède      Configuration — Consolider les exclusions transversales dans .gitignore racine.
Résolution  .gitignore racine consolidé (* - Copie*, *_temp.json, ruvector.db, .env, sources protégées, .pytest_cache/, __pycache__/, *.pyc, .ruff_cache/, #18) et CoramDeo/.gitignore mis à jour (.pytest_cache/, LF, #21).
Statut      Résolu
```

#### `AUDIT-GIT-002`
```text
ID          AUDIT-GIT-002
Sévérité    Moyenne
Critère     GIT-03
Lieu        LICENSE, CoramDeo/LICENSE, CoramDeo/README.md, CoramDeo/ (925 pages publiées + 2 gabarits)
Preuve      Audit initial : CoramDeo/LICENSE citait index.html supprimé et omettait MacArthur ; *.css/*.js absents de la section MIT des 2 LICENSE ; 0/924 pages publiées n'avaient de mention de licence en <footer>.
Cause       Licences et pieds de page non synchronisés après la fédération SolaScriptura.
Remède      Prose / Outillage — Aligner LICENSE / CoramDeo/LICENSE / README.md, ajouter *.css/*.js/assets/ sous MIT et injecter la mention de licence en <footer>.
Résolution  LICENSE racine (#18, #24), CoramDeo/LICENSE et CoramDeo/README.md (#21) alignés (index.html retiré, exclusions MacArthur ajoutées, *.css/*.js/*.mjs/assets/scripts/tests sous MIT) ; bloc SS:LICENSE injecté dans les 925 pages publiées + 2 gabarits via nav.py (#21, #34).
Statut      Résolu
```

#### `AUDIT-GIT-003`
```text
ID          AUDIT-GIT-003
Sévérité    Moyenne
Critère     GIT-04
Lieu        scripts/verify_all.py, .github/workflows/verify.yml, README.md, CoramDeo/README.md
Preuve      Audit initial : aucune CI distante (.github/), aucun script maître unifié et commandes incomplètes dans CoramDeo/README.md.
Cause       Vérification manuelle partiellement documentée sans orchestration ni CI.
Remède      CI / Outillage — Créer un script maître en lecture seule et un workflow GitHub Actions (Ubuntu + Windows), et compléter README.md / CoramDeo/README.md.
Résolution  scripts/verify_all.py (17/17 PASS, lecture seule, argparse strict) et .github/workflows/verify.yml (Ubuntu + Windows, ruff check 26/26 .py, --strict-worktree-eol, Chrome CDP Linux --no-sandbox/--disable-dev-shm-usage) créés et validés (#24, #29, #34) ; README.md et CoramDeo/README.md mis à jour (#21, #24).
Statut      Résolu
```

---

## 5. Clôture

### 5.1 Conditions GO / NO-GO

Verdict : **`GO`** — toutes les conditions bloquantes sont satisfaites et contre-vérifiées (`#34`) :

- [x] **Zéro constat Critique ou Haute ouvert** : **`0` Critique**, **`0` Haute**, **`0` Moyenne**, **`0` Mineure** (`43/43` `Résolu`).
- [x] **Tous les critères `P0` validés** : **`19/19` critères `P0` `VALIDÉ`**, **`0/19` `ÉCHEC`**, **`0/19` `NON EXÉCUTÉ`**.
- [x] **Suite maître et portes `G1..G6` vertes sur arbre principal et sur clone neuf (`PROTO-07`)** : `scripts/verify_all.py --all` **`17/17 PASS`** (`126,2 s`, `SIDE_EFFECTS_IDENTICAL=True`), clone neuf `PROTO-07` (`4 175` fichiers, `0` CRLF, `0` BOM) `14/14 PASS` (`84,7 s`).
- [x] **Intégrité structurelle des `951` PDF (`8 411` pages, `0/30` `N\no`), `32` JSON, `1 830/1 830` GTY `Evangile/` dans `gty-index.json`, `886/886` `source_hash` identiques et `100 %` des liens/ancres/casse** : `0` erreur (`#34`).
- [x] **Chaque garde prouvé capable d'échouer sur les violations de son périmètre (`PROTO-04`)** : **`16/16` mutations (`M1..M8` + `FN1..FN8`) toutes rejetées** dans `CoramDeo/tools/tests/test_coramdeo.py` (`41/41 PASSED`).
- [x] **Critères Web dynamiques (`CSS-02`, `CSS-04`, `JS-05`, `PERF-02`, `PERF-03`) prouvés sur navigateur réel** : Chrome `159.0.8154.108` CDP (`12/12 PASS` partagé + `8/8 PASS` `CoramDeo/`).
- [ ] **Prérequis hors-hôte consignés honnêtement (`PROTO-02`, non bloquants `P0`)** : `PY-08` (`P1`, `ruff`/`mypy` locaux absents — `ruff check` activé sur `26/26` `.py` dans `.github/workflows/verify.yml` dès le premier run CI ; scan AST équivalent `0` défaut), `CSS-05` (`P2`, moteurs `Firefox`/`WebKit` pilotés absents — Chromium `159` et repli `100vh` validés), `ARCH-04` extraction sur dossier privé `CORAMDEO_SOURCES` (gardes `rc=2` validés), `HYG-12` contrôle d'entropie `gitleaks`/`trufflehog`.

### 5.2 Livrables produits

1. **Rapport d'audit mis à jour (`GO`)** : `CoramDeo/Audit.md` (trace `d58b3d2` → `699bbee` → remédiation contre-vérifiée `#34`, tableau de bord `46/0/2`, matrice des portes et mutations `16/16`, matrice des `48` critères, catalogue des `43/43` constats `Résolu`).
2. **Gardes, suites automatisées et CI versionnés dans le dépôt** :
   - `CoramDeo/tools/tests/test_coramdeo.py` (`41` tests `pytest`, dont `16/16` `PROTO-04`, injection XML ReportLab, déterminisme SHA-256 `3/3`, CLI `argparse`, `CORAMDEO_SOURCES`, `extract_nt.clean()`, `pages.py` `html.parser`) ;
   - `scripts/verify_all.py` (orchestrateur racine en lecture seule, `17` portes) et `.github/workflows/verify.yml` (CI Ubuntu + Windows) ;
   - `tests/test_shared_web.mjs` (`12` contrôles Node.js + Chrome CDP).
3. **Harnais de preuves hors arbre suivi** : `$env:TEMP\audit-coramdeo\` (audit initial), `$env:TEMP\fix-coramdeo\` (parité `886/886` et CDP `CoramDeo/`) et `$env:TEMP\verify-stage2\` (contre-vérification indépendante `#34` + clone neuf `PROTO-07`).

### 5.3 État d'encodage par lot (pyramide de confiance — `43/43` résolus)

| Lot | Constats ciblés (`43/43`) | Niveau de pyramide | Statut & garde mécanique en place |
|---|---|---|---|
| **1 — Sécurité & Corruption (`4`)** | `AUDIT-JS-002`, `AUDIT-JS-003`, `AUDIT-PY-003`, `AUDIT-ARCH-004` | Architecture → Test | **Résolu** — `isSafeRelPath()` (`nav.js`), `sanitizeState()` (`puritains.js`), `escape_rl()` (`pdf_utils.py`), `require_sources_path()` (`common.py`) prouvés par `pytest` et Chrome CDP. |
| **2 — Accessibilité bloquante (`5`)** | `AUDIT-A11Y-002`, `AUDIT-A11Y-004`, `AUDIT-HTML-002`, `AUDIT-A11Y-003`, `AUDIT-A11Y-001` | Architecture → Garde → Prose | **Résolu** — `<dialog>` natif + combobox ARIA + `focusout` (`nav.js`), `4` `h3`, `tabindex="-1"` statique `#hero`, `reduced-motion` + `aria-live` + `44 px` (`Puritains`), `231/231` paires WCAG 2.2 AA (`verify_all.py`). |
| **3 — Durcissement `check.py`, Python & CI (`11`)** | `AUDIT-ARCH-005`, `AUDIT-GIT-003`, `AUDIT-HYG-001`, `AUDIT-HYG-002`, `AUDIT-PY-001`, `AUDIT-PY-002`, `AUDIT-PY-004`, `AUDIT-PY-005`, `AUDIT-PY-006`, `AUDIT-PY-007`, `AUDIT-HTML-001` | Config / CI → Architecture → Garde → Test | **Résolu** — `.gitattributes` LF (`PROTO-07` `0` CRLF), paquet `tools/` (`0` `# noqa`), `pages.py` `html.parser`, `rl_config.invariant = 1`, `atomic_write_text`, `argparse`, `Puritains` intégré, `check.py` durci (`16/16` `PROTO-04`), `scripts/verify_all.py` (`17/17 PASS`) et `.github/workflows/verify.yml`. |
| **4 — CSS, JS & Médias (`12`)** | `AUDIT-CSS-001`, `AUDIT-CSS-002`, `AUDIT-CSS-003`, `AUDIT-CSS-004`, `AUDIT-CSS-005`, `AUDIT-CSS-006`, `AUDIT-JS-001`, `AUDIT-JS-004`, `AUDIT-JS-005`, `AUDIT-JS-006`, `AUDIT-PERF-001`, `AUDIT-PERF-002` | CSS / JS / Outillage | **Résolu** — `@container .mots` autonome, `0` classe morte, `color-scheme`, `>= 14 px`, `100vh`, `@media print` `container-type: normal`, `data-label` statiques, `syncOrphanDividers()` + `U+2019`, `934` `LogoEBC` `336×506`, `-60` logos (`-1,89 Mo`), `indexPanorama.jpeg` `340,8 Kio`. |
| **5 — Dérivés, Éditorial & Licences (`11`)** | `AUDIT-ARCH-001`, `AUDIT-ARCH-002`, `AUDIT-ARCH-003`, `AUDIT-HTML-003`, `AUDIT-DATA-001`, `AUDIT-DATA-002`, `AUDIT-DATA-003`, `AUDIT-PDF-001`, `AUDIT-GIT-001`, `AUDIT-GIT-002`, `AUDIT-HYG-003` | Outillage → Prose | **Résolu** — Avant-propos PDF (`source_hash`) et `30/30` `Serie.pdf` (`0/30` `N\no`) régénérés, gabarit `sermon-series`, `lang` sur `.mot-gr`/GTY/`.footer__sdg`/`2 - Mission/`, `0` `—` / `?srsltid=`, `TOTAL_PAGES=7180`, `.gitignore`/`LICENSE`/`README.md`/`SKILL.md` synchronisés. |
