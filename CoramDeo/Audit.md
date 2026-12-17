# Audit exhaustif du code · `CoramDeo/` (dépôt `SolaScriptura`)

Audit complet du sous-répertoire `CoramDeo/` et de la couche partagée qu'il consomme (`assets/nav.{css,js}`, `Evangile/assets/evangile.{css,js}`, `Evangile/assets/panorama-home.webp`, `index.html`, `README.md`, `.gitattributes`, `.gitignore`, `LICENSE`), conduit en **régime Production** sur preuves réelles exécutées.

- **Verdict global** : **`NO-GO`** (`1` constat **Critique**, `3` **Haute**, `22` **Moyenne**, `17` **Mineure** ; `10` critères `P0` en `ÉCHEC`).
- **Base auditée (`PROTO-06` / `PROTO-08`)** : base initiale `d58b3d2` (`d58b3d235559176325b703b4ddedca273ac53fa6`), révision de clôture `699bbee` (`699bbee67d18c3627a975a07112759afdd5ccb67`), date `2026-12-17 07:12–07:33 -05:00`. Dérive `git diff --stat d58b3d2 699bbee` : `index.html | 8 ++++++++` (ajout d'un `<details class="ev-details ev-hero-verse">` Tite 2.11-14, revérifié sans impact sur `CoramDeo/`, les liens, les ancres ni les constats ; `0` fichier modifié dans `CoramDeo/`).
- **Hôte et outils** : `AGBLAPTOP` · Windows 11 Professionnel `10.0.26320` · Intel Core Ultra 9 275HX · `git 2.56.1.windows.2` (`core.autocrlf=true`) · `Python 3.14.11` · `Node v26.15.0` · `reportlab 5.1.3` · `pymupdf`/`fitz 2.2` · `Pillow 13.0.0` · `bs4 4.15.0` · `pytest 9.2.0` · Chrome et Edge présents.
- **Prérequis absents (`PROTO-02`)** : `CORAMDEO_SOURCES` (vide), `ruff`, `mypy`, `playwright`, `gitleaks`, `trufflehog`.
- **Périmètre chiffré** : `2 945` fichiers suivis dans `CoramDeo/` (`924` `index.html` publiés + `Puritains.html` + `2` gabarits `.claude/`, `14` `.py`, `953` `.md`, `951` `.pdf`, `32` `.json`, `63` images, `1` `.css`, `1` `.js`, `.gitattributes`, `.gitignore`, `LICENSE`) + `10` fichiers partagés racine/`Evangile/assets/` = `2 955` fichiers.
- **Note de cadrage (articulation des référentiels)** : la méthode, le protocole (`PROTO-01..08`), la légende (`Auto`/`Outiller`/`Manuel`/`Matériel` et sévérités `Critique`/`Haute`/`Moyenne`/`Mineure`), le tableau de bord `P0/P1/P2`, la matrice des portes, le gabarit `AUDIT-<DOMAINE>-<NNN>`, la section Clôture et les critères transversaux transférables (`HYG-01`, `HYG-04`, `HYG-07`, `HYG-12`) proviennent de `c:\Github\Fibonacci\AuditCriteria.md`. Les critères techniques applicables à `CoramDeo/` (`ARCH-01..05`, `PY-01..04`, `PY-07..08`, `HTML-01..06`, `CSS-01..06`, `JS-01..06`, `A11Y-01..04`, `PERF-01..03`, `DATA-01..03`, `PDF-01`, `GIT-01..04`) proviennent de `c:\Github\SolaScriptura\AuditCriteria.md`. **Hors périmètre** : moteurs CUDA/C++/Go/Rust/Colab, Cockpit, Atlas et suite consolidée de `Fibonacci/AuditCriteria.md`, ainsi que les critères propres à `Evangile/` (`PY-05` Pandoc/Chrome, `PY-06` client HTTP de `etude_livre.py`, portails/feuilles/plans `Evangile/`).
- **Preuves temporaires (`PROTO-06`)** : scripts d'audit, clone neuf (`PROTO-07`), copies isolées d'idempotence et mutations témoins (`PROTO-04`) exécutés exclusivement dans `$env:TEMP\audit-coramdeo\` (hors arbre suivi).

---

### Tableau de bord

| Domaine | Préfixe | Critères | P0 | P1 | P2 | VALIDÉ | ÉCHEC | NON EXÉCUTÉ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Hygiène transversale | `HYG` | 4 | 2 | 1 | 1 | 1 | 3 | 0 |
| Architecture, sources et idempotence | `ARCH` | 5 | 3 | 2 | 0 | 2 | 3 | 0 |
| Code Python | `PY` | 6 | 2 | 4 | 0 | 0 | 5 | 1 |
| HTML, contrats DOM et liens | `HTML` | 6 | 3 | 2 | 1 | 3 | 3 | 0 |
| CSS, design system et impression | `CSS` | 6 | 1 | 4 | 1 | 0 | 4 | 2 |
| JavaScript client et sécurité DOM | `JS` | 6 | 1 | 4 | 1 | 2 | 3 | 1 |
| Accessibilité WCAG 2.2 | `A11Y` | 4 | 2 | 2 | 0 | 1 | 3 | 0 |
| Performance Web et médias | `PERF` | 3 | 0 | 2 | 1 | 0 | 1 | 2 |
| Données, éditorial et PDF | `DATA` / `PDF` | 4 | 3 | 1 | 0 | 3 | 1 | 0 |
| Hygiène Git, licences et vérification | `GIT` | 4 | 2 | 2 | 0 | 0 | 4 | 0 |
| **Total** | | **48** | **19** | **24** | **5** | **12** | **30** | **6** |

**Constats ouverts (`43` au total)** : **`1` Critique** · **`3` Haute** · **`22` Moyenne** · **`17` Mineure**. Sur les `19` critères `P0`, `9` sont `VALIDÉ`, `10` sont `ÉCHEC` et `0` sont `NON EXÉCUTÉ`.

---

## 0. Protocole d'audit (`PROTO-01` à `PROTO-08`)

| ID | Règle | Application sur `CoramDeo/` |
|---|---|---|
| **`PROTO-01`** | **Preuve réelle sur artefact exécuté** | Toutes les portes, analyses DOM/JSON/PDF (`PyMuPDF`, `Pillow`, `bs4`), tests ReportLab/CLI, exécutions Node.js VM et calculs WCAG sont prouvés par sorties réelles de commandes. |
| **`PROTO-02`** | **Vérifié ≠ déduit** | Les `6` critères dépendant de `ruff`/`mypy` (`PY-08`) ou d'un navigateur piloté Playwright/multi-moteurs (`CSS-02`, `CSS-05`, `JS-05`, `PERF-02`, `PERF-03`) sont marqués `NON EXÉCUTÉ — prérequis : <outil>`. Les chemins dépendant de `CORAMDEO_SOURCES` non présents sont distingués des tests d'erreur exécutés sans cette variable. |
| **`PROTO-03`** | **Exhaustivité sans filtre** | Tous les `43` constats (Critique à Mineure) sont consignés au [§ 4](#4-catalogue-des-constats) selon le gabarit strict `AUDIT-<DOMAINE>-<NNN>`. |
| **`PROTO-04`** | **Les gardes doivent pouvoir échouer** | `16` mutations témoins exécutées sur le clone neuf isolé ([§ 2.2](#22-preuves-de-mutation-proto-04)) : `8/8` violations attendues rejetées (`M1..M8`) et `8/8` faux négatifs de `check.py` prouvés (`FN1..FN8`). |
| **`PROTO-05`** | **Ressources externes à `0`** | Sans objet Colab (`0 CU` ; aucune requête réseau effectuée pendant l'audit). |
| **`PROTO-06`** | **Preuves traçables** | SHA `d58b3d2` → `699bbee`, hôte `AGBLAPTOP`, versions d'outils et scripts archivés hors dépôt dans `$env:TEMP\audit-coramdeo\`. |
| **`PROTO-07`** | **Clone neuf** | `git clone` frais exécuté dans `$env:TEMP\audit-coramdeo\clone` avec `core.autocrlf=true` ; les `6` portes CoramDeo y passent, mais `1 940` fichiers texte y basculent en CRLF (`AUDIT-HYG-001`). |
| **`PROTO-08`** | **Dérive de base** | `git diff --stat d58b3d2 699bbee` : `index.html` (`+8` lignes, bloc `<details>` Tite 2.11-14 revérifié sans effet sur `CoramDeo/`) ; `git status -sb` propre hors `CoramDeo/Audit.md`. |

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

### 2.1 Matrice des portes existantes et outillées

| # | Porte | Périmètre / cible | Commande exacte (`python -B`, PowerShell 5.1) | Arbre principal | Clone neuf (`PROTO-07`) | Signal observé |
|---|---|---|---|---|---|---|
| **G1** | `pages.py` selftest | Extraction JSON péricope | `python -B tools/pages.py --selftest` (depuis `CoramDeo/`) | `PASS` (`rc=0`) | `PASS` (`rc=0`) | `selftest OK` |
| **G2** | `sources.py` selftest | Parseur références/GTY | `python -B tools/sources.py --selftest` (depuis `CoramDeo/`) | `PASS` (`rc=0`) | `PASS` (`rc=0`) | `selftest OK` |
| **G3** | `generate-pdf.py` selftest | Extraction code sermon | `python -B .claude/skills/sermon-research/assets/generate-pdf.py --selftest` | `PASS` (`rc=0`) | `PASS` (`rc=0`) | `selftest OK : 8 cas` |
| **G4** | `check.py --strict` | Liens, hash, ligatures, GTY, séries | `python -B tools/check.py --strict` (depuis `CoramDeo/`) | `PASS` (`rc=0`) | `PASS` (`rc=0`) | `OK` (`8` faux négatifs `FN1..FN8`) |
| **G5** | `modernize.py --check` | Migration MWG 924 + 2 | `python -B tools/modernize.py --check` (depuis `CoramDeo/`) | `PASS` (`rc=0`) | `PASS` (`rc=0`) | `0/924` publiées ; `0/2` gabarits |
| **G6** | `nav.py --check` | Blocs `SS:*` 924 + 2 | `python -B tools/nav.py --check` (depuis `CoramDeo/`) | `PASS` (`rc=0`) | `PASS` (`rc=0`) | `0/924` publiées ; `0/2` gabarits |
| **O1** | EOL / BOM / Git | `2 955` fichiers + historique `66` commits | `python -B $env:TEMP\audit-coramdeo\eol_check.py` + `audit_git_navcss.py` | `ÉCHEC` | `ÉCHEC` | `0` BOM, `0` secret ; `998` CRLF (worktree) / `1 940` CRLF (clone) |
| **O2** | HTML / DOM / Liens / Images | `927` HTML CoramDeo + `index.html` racine | `python -B $env:TEMP\audit-coramdeo\audit_arch_html.py` + `audit_perf_arch.py` | `ÉCHEC` | n/a | `0` lien/ancre/casse cassé ; `934` `LogoEBC` `80×250`, `4` `h2→h4`, `4 416` `.mot-gr` sans `lang` |
| **O3** | Données JSON / Continuité / PDF | `32` JSON, `886` péricopes, `951` PDF (`8 410` p.) | `python -B $env:TEMP\audit-coramdeo\audit_data_1.py` + `audit_pdf.py` + `audit_data_2.py` | `ÉCHEC` | n/a | `951/951` PDF valides, `0` trou versets ; `30/30` `Serie.pdf` `N\no`, `411` `—` hors péricopes, `PrecisDicipulat.pdf` dérivé |
| **O4** | Python XML / CLI / Déterminisme | `14` `.py` CoramDeo + `.claude/` | `python -B $env:TEMP\audit-coramdeo\audit_py.py` + `audit_py_deep.py` | `ÉCHEC` | n/a | Crash/perte ReportLab `&`/`<`, `3/3` CLI PDF non déterministes, `IndexError` CLI |
| **O5** | CSS / Contraste WCAG / JS VM | `nav`/`evangile`/`coramdeo` + `Puritains.html` | `python -B $env:TEMP\audit-coramdeo\audit_css_a11y.py` + `node $env:TEMP\audit-coramdeo\audit_js_node.cjs` | `ÉCHEC` | n/a | `0` échec contraste AA ; XSS `javascript:` prouvé, `11` intros `.divider` orphelins, `@container` cassé |
| **O6** | Idempotence double-run | Copie isolée `59 - Jacques` | `python -B $env:TEMP\audit-coramdeo\audit_idem_lang.py` | `PASS` (run1=run2) | n/a | Point fixe exact run1→run2 sur `--footers`, `series.py`, `regen.py`, `--intros` |

### 2.2 Preuves de mutation (`PROTO-04`)

Exécutées sur `$env:TEMP\audit-coramdeo\clone` via `python -B $env:TEMP\audit-coramdeo\audit_proto04.py`, avec `git checkout -- .` entre chaque cas :

| Cas | Type | Mutation injectée | Porte testée | Code retour | Résultat |
|---|---|---|---|---:|---|
| **M1** | Détection attendue | Lien cassé `n_existe_pas.pdf` dans `1 - Vision/1 - Bibliologie/index.html` | `check.py --strict` | `1` | Rejeté (`ERREUR liens`) |
| **M2** | Détection attendue | Modification prose dans `Jacques 1.1-12/index.html` sans régénérer | `check.py --strict` | `1` | Rejeté (`ERREUR md-perime`, `pdf-perime`) |
| **M3** | Détection attendue | Mot `coeur` sans ligature dans `1 - Vision/1 - Bibliologie/index.html` | `check.py --strict` | `1` | Rejeté (`ERREUR ligatures`) |
| **M4** | Détection attendue | Tiret cadratin `—` dans `<main>` de `Jacques 1.1-12/index.html` | `check.py --strict` | `1` | Rejeté (`ERREUR tiret-cadratin`) |
| **M5** | Détection attendue | Code GTY invalide `99-9999` dans `Jacques 1.1-12/index.html` | `check.py --strict` | `1` | Rejeté (`ERREUR code-hors-index`) |
| **M6** | Détection attendue | Section interdite `## Arc narratif` dans `59 - Jacques/.../Serie.md` | `check.py --strict` | `1` | Rejeté (`ERREUR serie-sections-interdites`) |
| **M7** | Détection attendue | Bloc `<style>` inline dans `Jacques 1.1-12/index.html` | `modernize.py --check` | `1` | Rejeté (`1/924 pages publiées à migrer`) |
| **M8** | Détection attendue | Altération `data-ss-root="../../../"` dans `Jacques 1.1-12/index.html` | `nav.py --check` | `1` | Rejeté (`1/924 pages publiées à mettre à jour`) |
| **FN1** | **Faux négatif** | `<a href="index.html" aria-label=""></a>` (`aria-label` vide) | `check.py --strict` | **`0`** | **NON DÉTECTÉ (`OK`)** — `AUDIT-ARCH-005` |
| **FN2** | **Faux négatif** | `<a href="#ancre-totalement-inexistante">saut</a>` | `check.py --strict` | **`0`** | **NON DÉTECTÉ (`OK`)** — `AUDIT-ARCH-005` |
| **FN3** | **Faux négatif** | Erreur de casse `../../logoebc.avif` (vs `LogoEBC.avif`) sous Windows | `check.py --strict` | **`0`** | **NON DÉTECTÉ (`OK`)** — `AUDIT-ARCH-005` |
| **FN4** | **Faux négatif** | Lien cassé `lien-casse-404.pdf` + `coeur` dans `Puritains.html` | `check.py --strict` | **`0`** | **NON DÉTECTÉ (`OK`)** — `AUDIT-ARCH-005` |
| **FN5** | **Faux négatif** | Modification de `59 - Jacques/00 - Introduction/Recherche.md` sans régénérer `.pdf` | `check.py --strict` | **`0`** | **NON DÉTECTÉ (`OK`)** — `AUDIT-ARCH-005` |
| **FN6** | **Faux négatif** | Remplacement d'un `.pdf` par `b'CORRUPTED-NOT-A-PDF /Keywords (<hash>)'` | `check.py --strict` | **`0`** | **NON DÉTECTÉ (`OK`)** — `AUDIT-ARCH-005` |
| **FN7** | **Faux négatif** | Option CLI invalide `--strictt` | `check.py --strictt` | **`0`** | **NON DÉTECTÉ (`OK`)** — `AUDIT-ARCH-005` |
| **FN8** | **Faux négatif** | `<main id="mut">` sur `Jacques 1.1-12/index.html` (rupture `ARCH-02`) | `check.py --strict` vs `nav.py --check` | **`0` / `1`** | **`check.py` reste `OK`** (`nav.py` lève `ValueError`) — `AUDIT-ARCH-005` |

---

## 3. Matrice complète critère → statut → preuve

| ID | P | Mode | Statut | Preuve exécutée et constats liés |
|---|---|---|---|---|
| **`HYG-01`** | P0 | Outiller | **ÉCHEC** | `eol_check.py` : `0` BOM, `0` `i/crlf`, `0` `i/mixed` sur `2 955` fichiers, mais `998` CRLF dans le worktree et **`1 940` CRLF sur clone neuf Windows** (`core.autocrlf=true`, absence de `eol=lf`). Voir `AUDIT-HYG-001`. |
| **`HYG-04`** | P0 | Outiller | **ÉCHEC** | `audit_py.py` + `audit_py_deep.py` : `9` suppressions `# noqa: E402` dans `CoramDeo/tools/` et `1` `except Exception: continue` silencieux dans `pdf_utils.py:88`. Voir `AUDIT-HYG-002`, `AUDIT-PY-004`. |
| **`HYG-07`** | P2 | Outiller | **ÉCHEC** | `audit_py_deep.py` : frontmatter valide et sans BOM sur les `2` `SKILL.md`, mais en CRLF, instructions HTML pré-MWG obsolètes (`<style>`/`<script>` inline, `4 - Sermon/`), `5` ligatures manquantes et `14` `—`. Voir `AUDIT-HYG-003`. |
| **`HYG-12`** | P1 | Outiller | **VALIDÉ** | `audit_css_git.py` + `audit_git_navcss.py` : `0` secret détecté par balayage regex sur les `2 955` fichiers et sur les `66` commits (`git log --all -G`) ; `0` source protégée dans l'historique. Note : `gitleaks`/`trufflehog` absents (contrôle d'entropie non exécuté). |
| **`ARCH-01`** | P0 | Auto + Outiller | **ÉCHEC** | `886/886` péricopes, `30/30` `Serie.json` et `30/30` `00 - Introduction/Recherche.md→.pdf` concordants (`audit_data_1.py`). **Écarts** : `PrecisDicipulat.pdf` (4 p., `>`) et `PlanEvangélisation.pdf` dérivés de `md-to-pdf.py`, `Puritains` (`TOTAL_PAGES=7160` vs `7 180`), et `sermon-series/assets/template-presentation.html` copié de `sermon-research`. Voir `AUDIT-ARCH-001`, `AUDIT-ARCH-002`, `AUDIT-ARCH-003`. |
| **`ARCH-02`** | P0 | Auto + Outiller | **VALIDÉ** | `audit_arch_html.py` : `927/927` HTML ont `<main>` strictement nu (`0` attribut). G4, G5, G6 verts (`0` `source_hash` altéré). |
| **`ARCH-03`** | P0 | Auto + Outiller | **VALIDÉ** | G5/G6 = `0` diff sur worktree et clone neuf ; `audit_idem_lang.py` sur copie isolée de `59 - Jacques` : double exécution à point fixe exact (run1 = run2) sur `--footers`, `series.py`, `regen.py` et `--intros`. (Churn CRLF→LF de `Serie.json` au 1er passage traité en `AUDIT-HYG-001` / `AUDIT-PY-005`.) |
| **`ARCH-04`** | P1 | Outiller + Manuel | **ÉCHEC** | `CORAMDEO_SOURCES` absent : `extract_at.py:15` échoue dès l'importation module avec `pymupdf.FileNotFoundError` brut, idem `extract_nt.py:336`, `sources.py:176`, `attributions.py:44` (`audit_py.py`). Tests sur sources réelles `NON EXÉCUTÉ — prérequis : CORAMDEO_SOURCES`. Voir `AUDIT-ARCH-004`. |
| **`ARCH-05`** | P1 | Outiller | **ÉCHEC** | `audit_proto04.py` : `8/8` faux négatifs (`FN1..FN8`) passent `check.py --strict` avec `rc=0`. Concordance `Serie.json` ↔ disques validée (`30/30`) par notre harnais externe, absente de `check.py`. Voir `AUDIT-ARCH-005`. |
| **`PY-01`** | P1 | Manuel + Outiller | **ÉCHEC** | Regex dépendantes de l'indentation fixe (`pages.py:53,63,65`, `regen.py:63-64`, `sources.py:228-229`, `nav.py:424`), `IndexError` sans garde (`pages.py:103,115,131`), et tuple de `5` espaces ASCII identiques `' '` dans `extract_nt.py:61`. Voir `AUDIT-PY-001`, `AUDIT-PY-002`. |
| **`PY-02`** | P0 | Outiller | **ÉCHEC** | `audit_py_deep.py` : sur les `2` `generate-pdf.py`, `<b>non ferme.` provoque un crash ReportLab (`rc=1`), `<mot>` est silencieusement supprimé (`rc=0`), et `R&D` devient `R&D;` (`rc=0`). Échappement incomplet dans `sources.py:214` et `nav.py:74`. Voir `AUDIT-PY-003`. |
| **`PY-03`** | P1 | Outiller | **ÉCHEC** | `audit_py.py` : `sources.py` et `md-to-pdf.py` sans argument lèvent `IndexError` brut ; `attributions.py`, `check.py --help` et `series.py --help` sortent `rc=0` silencieusement ; `pdf_utils.py:88-89` avale `Exception`. Voir `AUDIT-PY-004`. |
| **`PY-04`** | P1 | Outiller | **ÉCHEC** | `audit_py.py` : `generate-pdf.py` (×2) écrit les `.md` en CRLF sous Windows (`gen_md_has_crlf=True`), idem `extract_nt.py`/`extract_at.py` ; mélange `newline=""` vs `newline="\n"` ; `open()` sans `with` dans `md-to-pdf.py:233` ; aucune écriture atomique. Voir `AUDIT-PY-005`. |
| **`PY-07`** | P0 | Outiller | **ÉCHEC** | `audit_py.py` : non-déterminisme binaire prouvé sur `3/3` CLI ReportLab (`sermon-research`, `sermon-series`, `md-to-pdf.py` : SHA-256 distincts entre 2 runs faute de `rl_config.invariant = 1`) ; conversion silencieuse `?` dans `md-to-pdf.py:100`. Voir `AUDIT-PY-006`. |
| **`PY-08`** | P1 | Auto + Outiller | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : ruff, mypy`. Constats statiques déjà prouvés : duplication de `BOOKS`/`NT_BOOKS` et helpers `.md`, assertions dupliquées dans `sources.py:242-246`, `--selftest` partiels (`AUDIT-PY-007`). |
| **`HTML-01`** | P0 | Outiller | **VALIDÉ** | `audit_arch_html.py` : `0` chargement réseau externe (`<link>`, `<script>`, `<img>`, `<source>`, `@import`, `url(http)`, `fetch`, `XHR`, `sendBeacon`, `WebSocket`) sur les `927` HTML et `6` fichiers CSS/JS consommés. |
| **`HTML-02`** | P0 | Outiller | **VALIDÉ** | `audit_arch_html.py` + `audit_data_2.py` + `audit_py_deep.py` : `0` lien brisé, `0` erreur de casse (vérification sensible à la casse sur Windows), `0` segment non percent-encodé sur les `927` HTML, `151` liens CoramDeo de `index.html` racine et les `2` README. |
| **`HTML-03`** | P0 | Outiller | **VALIDÉ** | `audit_arch_html.py` : `0` `id` vide, `0` `id` dupliqué, `0` ancre `#fragment` intra-page ou inter-page brisée sur les `927` HTML et `index.html` racine. |
| **`HTML-04`** | P1 | Outiller | **ÉCHEC** | `924` publiées + `2` gabarits conformes (`data-ss-root`, `9` blocs `SS:*`, `30/30` `CD:INTRO_TOOLS`), mais `Puritains.html` est hors pipeline (`0` marqueur `SS:*`, CSS/JS inline). Voir `AUDIT-HTML-001`. |
| **`HTML-05`** | P1 | Outiller | **ÉCHEC** | `doctype`, `meta`, `h1` unique et `0` `style=` conformes sur `927/927`, mais `4` sauts hiérarchiques illégaux `h2 → h4` dans `2 - Mission/` (`1 - Trinité:120`, `2 - Autrui:124`, `3 - Travail:121`, `4 - Héritage:118`). Voir `AUDIT-HTML-002`. |
| **`HTML-06`** | P2 | Outiller | **ÉCHEC** | `4 724` liens externes `100 %` HTTPS sur liste blanche avec `rel="noopener"`, `0` lien `.md`. Mais `4 416/4 416` `.mot-gr` sans `lang`, `2 855/2 855` liens GTY sans `lang="en"`, `924/924` `.footer__sdg` publiées (+ `2/2` gabarits `.claude/`) sans `lang="la"`, et titres anglais sans `lang="en"` dans `2 - Mission/`. Voir `AUDIT-HTML-003`. |
| **`CSS-01`** | P1 | Outiller + Manuel | **ÉCHEC** | `audit_css_a11y.py` + `check_5pts.py` : `8` classes historiques à `0` occurrence sur `1 242` HTML suivis du dépôt toujours présentes dans `nav.css`/`evangile.css`, `!important` évitables (`coramdeo.css:97,880`), commentaire obsolète `evangile.css:6`, et bug `@container` (`coramdeo.css:1056-1142`). Voir `AUDIT-CSS-001`, `AUDIT-CSS-002`. |
| **`CSS-02`** | P1 | Outiller + Manuel | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : playwright` (rendu visuel des 5 modes `dark`/`sepia`/`light`/`prefers-contrast`/`forced-colors` sur `cd-*`). Écart `<meta name="color-scheme">` relevé en `AUDIT-CSS-003`. |
| **`CSS-03`** | P1 | Outiller | **ÉCHEC** | `audit_css_git.py` : `8` règles actives sous le plancher `14 px` (`0.875rem`) dans `nav.css` (`.ss-modal__foot` `0.78rem`, `.ss-modal__pill` `0.82rem`, `.ss-modal__tab` `0.84rem`), `evangile.css` (`.ev-toc__num` `0.8rem`) et `Puritains.html` (`0.84rem`–`0.85rem`). Voir `AUDIT-CSS-004`. |
| **`CSS-04`** | P0 | Outiller | **ÉCHEC** | Rupture structurelle `@container (inline-size < 40rem)` sur `.table-wrap` (`coramdeo.css:1056-1142`) qui injecte `td::before` sans passer la table en blocs ni masquer `<thead>` quand le viewport est `>= 48rem` (`AUDIT-CSS-001`). Vérification dynamique `scrollWidth <= innerWidth` (`320–1920 px`) `NON EXÉCUTÉ — prérequis : playwright`. |
| **`CSS-05`** | P2 | Manuel + Outiller | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : moteurs Chromium, Firefox, WebKit pilotés`. Relevé statique : `100dvh` sans repli `100vh` (`coramdeo.css:30`, `evangile.css:1776`), consigné en `AUDIT-CSS-005`. |
| **`CSS-06`** | P1 | Outiller + Manuel | **ÉCHEC** | `@media print` ne neutralise pas `container-type: inline-size` sur `.ev-layout > main`, `.tableau__scroll`, `.table-wrap` (`coramdeo.css:47,596,870,1419-1464`, `evangile.css:3984-4098`), pose `break-inside: avoid` sur des conteneurs de tableaux entiers, et tronque `<details class="pur-details">` fermé. Voir `AUDIT-CSS-006`. |
| **`JS-01`** | P1 | Manuel + Outiller | **ÉCHEC** | `.tableau` des `8` traités Vision/Mission sans libellé CSS de secours `:not([data-label])` (`coramdeo.css:675`), `#hero` sans `tabindex="-1"` statique (`927/927`), et simulateur statique `Puritains.html:1592` (`~60`) décalé du JS (`~61`). Voir `AUDIT-JS-001`. |
| **`JS-02`** | P0 | Outiller | **ÉCHEC** | `audit_js_node.cjs` : **XSS DOM prouvé** via `localStorage['ss_last_read']` → `relUrl('javascript:alert(document.domain)')` injecte `href="javascript:..."` (`assets/nav.js:70-77,264,558`), et redirection ouverte `//evil.example/phish`. Import JSON `Puritains.html:2388-2412` sans liste blanche ni limite de taille. Voir `AUDIT-JS-002`, `AUDIT-JS-003`. |
| **`JS-03`** | P1 | Outiller | **VALIDÉ** | `audit_js_node.cjs` : `resolveRoot()`, `currentRelFromRoot()` et `relUrl()` exécutés sur `assets/nav.js` dans les `4` environnements (`file://` Win, `file://` POSIX, `localhost`, sous-chemin GitHub Pages + URL répertoire) : tous produisent le chemin relatif exact. |
| **`JS-04`** | P1 | Outiller | **VALIDÉ** | `audit_data_2.py` : `41/41` entrées de `CATALOG` / `NT_BOOKS` dans `assets/nav.js` (`3` sections, `8` Vision/Mission, `3` AT, `27` NT) vérifiées contre le disque : `0` URL cassée, `0` écart de compteur de péricopes. |
| **`JS-05`** | P2 | Outiller | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : playwright` (coordination sticky, absence d'oscillation, deux branches scrollspy). Code mort de `70` lignes dans `assets/nav.js:293-362` consigné en `AUDIT-JS-004`. |
| **`JS-06`** | P1 | Outiller | **ÉCHEC** | `audit_intros_js.py` + `audit_js_node.cjs` : sur `11` intros `#mvtK`, `coramdeo.js` laisse des `.divider` orphelins et ne réinitialise pas le filtre sur clic TOC masqué ; `norm()` ignore `’` (`U+2019`) ; `Puritains.html` a `TOTAL_PAGES=7160` vs `7 180` et aucun état vide sur filtre. Voir `AUDIT-JS-005`, `AUDIT-JS-006`, `AUDIT-ARCH-002`. |
| **`A11Y-01`** | P0 | Outiller | **VALIDÉ** | `audit_css_a11y.py` : calcul luminance relative WCAG 2.x sur les `4` thèmes (`dark`, `sepia`, `light`, `prefers-contrast: more`) → `0` échec AA texte (`min 5.33:1`, corps `15.42–17.46:1`), `0` échec 1.4.11 (`--ev-border-ui` `3.33–4.59:1`, `--ev-focus` `6.38–11.33:1`). Commentaire `evangile.css:27` inexact consigné en `AUDIT-A11Y-001`. |
| **`A11Y-02`** | P0 | Manuel + Outiller | **ÉCHEC** | `assets/nav.js:460-545` : `div#ss-jump-modal` (`Ctrl+K`) sans piège de focus ni `inert`, sans `role="combobox"`/`aria-activedescendant` lors de `ArrowUp`/`ArrowDown` ; `div#ss-prefs-pop` (`L165-216`) sans fermeture `focusout`. Voir `AUDIT-A11Y-002`. |
| **`A11Y-03`** | P1 | Outiller | **ÉCHEC** | `0` lien/bouton/image/SVG/landmark sans nom accessible sur `927/927` HTML (`audit_arch_html.py`), mais `927/927` omettent `tabindex="-1"` statique sur `#hero` (cible de `.ss-skip`). Voir `AUDIT-A11Y-003`. |
| **`A11Y-04`** | P1 | Outiller + Manuel | **ÉCHEC** | `audit_css_details.py` : `Puritains.html` n'a `0` bloc `@media (prefers-reduced-motion: reduce)` pour `3` transitions (`L298,682,821`), aucune région `aria-live` sur ses `2` filtres (`L1437,1660`), et `.pur-pill-link` à `2.35rem` (`37,6 px` < `44 px`). Voir `AUDIT-A11Y-004`. |
| **`PERF-01`** | P1 | Outiller | **ÉCHEC** | `audit_perf_arch.py` : **`934` balises `<img>` `LogoEBC.avif` déclarent `width="80" height="250"`** contre `336×506` réel (ratio erroné `0,32` vs `0,664`) ; `60` logos dupliqués (`1,89 Mo`) dans les `30` `00 - Introduction/` ; `indexPanorama.jpeg` à `3,10 Mo`. Voir `AUDIT-PERF-001`, `AUDIT-PERF-002`. |
| **`PERF-02`** | P1 | Outiller | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : playwright` (mesure CLS réelle au chargement et sur ancres profondes). Facteur de CLS statique relevé en `AUDIT-PERF-001`. |
| **`PERF-03`** | P2 | Outiller | **NON EXÉCUTÉ** | `NON EXÉCUTÉ — prérequis : playwright` (mesure INP réelle sur `42 - Luc` 129 péricopes et `index.html` 167 Ko). |
| **`DATA-01`** | P0 | Outiller | **VALIDÉ** | `audit_data_1.py` : `32/32` JSON UTF-8 sans BOM valides ; `couverture.json` = `886/886` péricopes (dates ISO valides) ; `gty-index.json` = `2 647` codes uniques (`0` plage invalide) ; `30/30` `Serie.json` complets (`doctrinal_map` facultatif selon D4). |
| **`DATA-02`** | P0 | Outiller | **VALIDÉ** | `audit_data_1.py` + `audit_data_2.py` : `0` lacune ni chevauchement sur les `886` péricopes des `30` livres (1er au dernier verset canonique NEG79) ; compteurs inter-documents (`README.md`, `CoramDeo/README.md`, `index.html`, `nav.js`) concordants à l'unité près. Micro-écarts internes consignés en `AUDIT-DATA-001`. |
| **`DATA-03`** | P1 | Auto + Outiller | **ÉCHEC** | `0` ligature manquante et `0` code GTY invalide sur le corpus publié, `924/924` `.footer__ia` présents. Mais **`411` tirets cadratins (`—`)** dans `9` fichiers hors péricopes (`1 - Vision/` `146`, `2 - Mission/` `197`, `PlanEvangélisation.md` `68`) + `22` dans `.claude/`, et `2` trackers `?srsltid=` dans `PrecisDicipulat.md`. Voir `AUDIT-DATA-002`, `AUDIT-DATA-003`. |
| **`PDF-01`** | P0 | Outiller | **VALIDÉ** | `audit_pdf.py` : **`951/951` PDF (`8 410` pages)** parsés par PyMuPDF sans erreur (`0` vide, `0` `%PDF-`/`xref`/`%%EOF` manquant, `0` `U+FFFD`, `0` balise XML brute, `311/311` PDF à macrons munis de `TimesNewRomanPSMT`). Défaut typographique d'en-tête `N\no` sur `30/30` `Serie.pdf` consigné en `AUDIT-PDF-001`. |
| **`GIT-01`** | P0 | Outiller | **ÉCHEC** | Binaires protégés par `.gitattributes` (`attr/-text` actif sur les `3` PDF sans octet nul en tête), mais absence de `* text=auto eol=lf` → `1 940` CRLF sur clone neuf Windows. Voir `AUDIT-HYG-001`. |
| **`GIT-02`** | P0 | Outiller | **ÉCHEC** | `0` bytecode, cache, fichier temporaire ni source protégée suivi dans `git ls-files` (`4 220` fichiers), mais `.gitignore` racine (`6` lignes) omet les protections de `CoramDeo/.gitignore` (`31` lignes). Voir `AUDIT-GIT-001`. |
| **`GIT-03`** | P1 | Manuel + Outiller | **ÉCHEC** | `CoramDeo/LICENSE` cite `index.html` supprimé et omet les exclusions MacArthur ; `LICENSE` racine et `CoramDeo/LICENSE` omettent les `.css`/`.js` de la clause MIT ; `0/924` pages `CoramDeo/` n'affichent de mention de licence en pied de page. Voir `AUDIT-GIT-002`. |
| **`GIT-04`** | P1 | Auto + Outiller | **ÉCHEC** | `6/6` portes CoramDeo vertes sur worktree et clone neuf, mais aucune CI distante (`.github/`), aucun script maître couvrant les `8` angles morts `PROTO-04`, et commandes incomplètes dans `CoramDeo/README.md:322`. Voir `AUDIT-GIT-003`. |

---

## 4. Catalogue des constats

Les `43` constats sont regroupés par domaine, classés avec numérotation continue et présentés selon le gabarit strict de `Fibonacci/AuditCriteria.md` (§ 11.3).

### 4.1 Hygiène transversale (`HYG`)

#### `AUDIT-HYG-001`
```text
ID          AUDIT-HYG-001
Sévérité    Moyenne
Critère     HYG-01, GIT-01
Lieu        .gitattributes:1-13, CoramDeo/.gitattributes:1-4
Preuve      python -B $env:TEMP\audit-coramdeo\eol_check.py -> Worktree principal (2 955 fichiers) : 998 fichiers texte w/crlf (952 .md, 32 .json, 12 .py, .gitattributes, .gitignore) + 942 fichiers texte w/lf (= 1 940 textes) + 3 PDF i/lf w/lf attr/-text (PlanEvangélisation.pdf, PrecisDicipulat.pdf, Puritains.pdf) + 1 012 binaires i/-text ; Clone neuf : 1 940/1 940 fichiers texte en w/crlf sous core.autocrlf=true (index : 0 i/crlf, 0 BOM).
Cause       Aucun des deux fichiers .gitattributes n'épingle « * text=auto eol=lf » ; Git convertit les fins de ligne au checkout Windows alors que modernize.py/nav.py/series.py réécrivent en LF, créant un arbre hétérogène et du bruit diff.
Remède      Configuration — Ajouter « * text=auto eol=lf » dans .gitattributes racine (et conserver les règles binary), puis vérifier sur clone neuf (PROTO-07).
Statut      Ouvert
```

#### `AUDIT-HYG-002`
```text
ID          AUDIT-HYG-002
Sévérité    Moyenne
Critère     HYG-04
Lieu        CoramDeo/tools/{attributions.py:15-16, check.py:19, modernize.py:23, nav.py:30, regen.py:25, series.py:21-22, sources.py:23}
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py.py -> Lint suppressions (# noqa / type: ignore): 9 occurrences de « # noqa: E402 » après sys.path.insert(0, ...).
Cause       Les scripts manipulent sys.path avant d'importer pages/sources et suppriment l'avertissement E402 par commentaire plutôt que de structurer tools/ en paquet exécutable ou de charger proprement sans contournement.
Remède      Architecture / Lint — Transformer tools/ en paquet importable (python -m tools.check) ou centraliser l'amorçage sans # noqa, puis interdire # noqa nu via test/CI.
Statut      Ouvert
```

#### `AUDIT-HYG-003`
```text
ID          AUDIT-HYG-003
Sévérité    Mineure
Critère     HYG-07
Lieu        CoramDeo/.claude/skills/sermon-research/SKILL.md:132-138, CoramDeo/.claude/skills/sermon-series/SKILL.md:3,89,102,107,119,134,154
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py_deep.py -> crlf=True sur les 2 SKILL.md ; sermon-series/SKILL.md: 5 mots sans ligature (« oeuvre », « coeur », « oeuvres ») et 9 tirets cadratins « — » (malgré L157 « Aucun tiret cadratin ») ; les deux citent un dossier inexistant « 4 - Sermon/ » et des blocs <style>/<script> inline et .grain/.vignette supprimés par modernize.py.
Cause       Les SKILL.md n'ont pas été mis à jour après la migration MWG ni soumis aux règles de check.py (ligatures, tirets cadratins, LF).
Remède      Test / Prose — Aligner les deux SKILL.md sur la coquille MWG, corriger ligatures/cadratins/LF et étendre check.py aux SKILL.md.
Statut      Ouvert
```

### 4.2 Architecture, sources et idempotence (`ARCH`)

#### `AUDIT-ARCH-001`
```text
ID          AUDIT-ARCH-001
Sévérité    Moyenne
Critère     ARCH-01
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/PrecisDicipulat.pdf, PlanEvangélisation.pdf
Preuve      python -B $env:TEMP\audit-coramdeo\audit_pdf.py + audit_py_deep.py -> PrecisDicipulat.pdf: tracked=4p vs regen=3p, diff texte « > repentance » (ancien PDF) vs « -> repentance » (md-to-pdf.py actuel) ; PlanEvangélisation.pdf: 50 555 car. vs 51 011 car. (pied de page titre absent du PDF versionné).
Cause       md-to-pdf.py a évolué (marges, WINANSI_MAP, _draw_footer) sans que PrecisDicipulat.pdf ni PlanEvangélisation.pdf ne soient régénérés, et aucun contrôle d'empreinte ne couvre 00 - Avant-propos/.
Remède      Test / Outillage — Régénérer les PDF d'Avant-propos avec MD2PDF_BYLINE explicite, ajouter un source_hash dans /Keywords de md-to-pdf.py et le contrôler dans check.py.
Statut      Ouvert
```

#### `AUDIT-ARCH-002`
```text
ID          AUDIT-ARCH-002
Sévérité    Moyenne
Critère     ARCH-01, JS-06
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/Puritains.html:1592,2123, Puritains.md:80
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py_deep.py -> somme des 18 modules = 7 180 p. (dans .html et .md) contre TOTAL_PAGES = 7160 en JS (L2123, décalage 56 vs 57 mois à h=7) ; Puritains.md:80 écrit « ~330 à 400 pages par module » alors que la plage réelle est 360 à 420 p. (10 modules à 420 p.) ; Puritains.html:1592 affiche « ~60 p. / sem. » en statique alors que JS calcule « ~61 p. / sem. » (Math.round(11 * 5.5)).
Cause       Chiffres dérivés saisis à la main en trois endroits sans source unique ni vérification automatique.
Remède      Architecture / Test — Calculer TOTAL_PAGES depuis les données des 18 modules (ou les vérifier par test automatisé) et aligner Puritains.md:80 et Puritains.html:1592.
Statut      Ouvert
```

#### `AUDIT-ARCH-003`
```text
ID          AUDIT-ARCH-003
Sévérité    Mineure
Critère     ARCH-01
Lieu        CoramDeo/.claude/skills/sermon-series/assets/template-presentation.html:1-461
Preuve      python -B -c "...a==b..." -> Identical: True (37 728 car.) avec sermon-research/assets/template-presentation.html (péricope Jacques 1.1-12 avec #contexte..#reflexion), en contradiction avec sermon-series/SKILL.md:102 qui attend #introduction, #argument, #unites, #doctrine, #textes-exigeants, #mise-en-oeuvre.
Cause       Le gabarit de sermon-research a été dupliqué sans être adapté au schéma HTML d'un plan de série, et nav.py:717 / modernize.py:356 le traitent comme une péricope.
Remède      Architecture — Fournir un vrai gabarit HTML de série (aligné sur les 6 sections de sermon-series) ou supprimer le doublon et documenter le gabarit unique.
Statut      Ouvert
```

#### `AUDIT-ARCH-004`
```text
ID          AUDIT-ARCH-004
Sévérité    Moyenne
Critère     ARCH-04
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/{extract_at.py:15, extract_nt.py:336}, CoramDeo/tools/{sources.py:176, attributions.py:44}
Preuve      python -B "CoramDeo/3 - Pérégrination/00 - Avant-propos/extract_at.py" -> rc=1, trace brute « pymupdf.FileNotFoundError: no such file: 'C:\Users\agbru\CoramDeo-sources\00 - Avant-propos\NEG - MacArthur.pdf' » dès l'importation du module (L15). Même trace brute dans extract_nt.py:336.
Cause       Ouverture du PDF/fichier source hors dépôt sans garde préalable d'existence ni message guidé nommant CORAMDEO_SOURCES ; extract_at.py ouvre même le PDF au niveau module.
Remède      Architecture — Déplacer fitz.open() dans main() de extract_at.py et centraliser une fonction require_sources_path() qui échoue proprement (code 2 + message clair sur stderr).
Statut      Ouvert
```

#### `AUDIT-ARCH-005`
```text
ID          AUDIT-ARCH-005
Sévérité    Haute
Critère     ARCH-05, PROTO-04
Lieu        CoramDeo/tools/check.py:44-61,88,124,137-139,150,214-233
Preuve      python -B $env:TEMP\audit-coramdeo\audit_proto04.py -> 8/8 mutations hostiles (FN1..FN8) retournent rc=0 (« OK ») sous check.py --strict : (FN1) <a aria-label=""></a>, (FN2) href="#ancre-totalement-inexistante", (FN3) logoebc.avif (casse fausse sous Windows), (FN4) lien cassé + « coeur » dans Puritains.html, (FN5) 00 - Introduction/Recherche.md modifié sans régénérer Recherche.pdf, (FN6) PDF remplacé par b'CORRUPTED-NOT-A-PDF /Keywords (<hash>)', (FN7) drapeau inconnu --strictt, (FN8) <main id="mut">.
Cause       check.py repose sur des recherches regex partielles (tronque #, ignore la casse Windows, teste 'aria-label=' par sous-chaîne, filtre uniquement **/index.html, lit les PDF en recherche de sous-chaîne brute et ne valide ni ses arguments CLI ni la concordance Serie.json/disque ni index.html racine).
Remède      Test / Garde — Durcir check.py (parsing HTML réel, résolution sensible à la casse, vérification #fragment, inclusion Puritains.html, hash des 30 Recherche.md->.pdf, en-tête/EOF PDF, <main> strictement nu, argparse strict, concordance Serie.json/disque) et ajouter une suite pytest de régression négative (PROTO-04).
Statut      Ouvert
```

### 4.3 Code Python (`PY`)

#### `AUDIT-PY-001`
```text
ID          AUDIT-PY-001
Sévérité    Moyenne
Critère     PY-01
Lieu        CoramDeo/tools/{pages.py:53,63,65,103,115,131, regen.py:63-64, sources.py:228-229, nav.py:424}
Preuve      Revue statique vérifiée : pages.py:53 exige « \n  </article> », pages.py:63 exige « \n    </div> », pages.py:65 « <div class="table-wrap">.*?</div> » casse si un <div> est imbriqué ; pages.py:103,115,131 indexent cells[0..1]/tds[0..2]/ps[0..1] sans garde ; regen.py:63-64 et sources.py:228-229 exigent exactement 2 ou 4 espaces d'indentation.
Cause       Extraction et réécriture HTML fondées sur des regex dépendantes du formatage exact plutôt que sur un parseur HTML (html.parser / BeautifulSoup).
Remède      Architecture / Test — Migrer pages.py sur html.parser (stdlib) et ajouter des tests unitaires d'extraction sur HTML minifié/réindenté et balises imbriquées.
Statut      Ouvert
```

#### `AUDIT-PY-002`
```text
ID          AUDIT-PY-002
Sévérité    Moyenne
Critère     PY-01
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/extract_nt.py:61
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py.py -> extract_nt.py:61 repr: "    for ch in (' ', ' ', ' ', ' ', ' ', '\u2009'):" (cinq occurrences identiques de l'espace ASCII U+0020).
Cause       Les séquences d'espaces Unicode (\u00a0, \u2002, \u2003, etc.) ont été écrasées en espaces ASCII littéraux ; la fonction clean() ne normalise donc plus ces espaces lors de l'extraction PDF.
Remède      Code / Test — Remplacer par des échappements explicites ('\u00a0', '\u2002', '\u2003', '\u2004', '\u2005', '\u2009', '\u202f') et couvrir clean() par un test unitaire.
Statut      Ouvert
```

#### `AUDIT-PY-003`
```text
ID          AUDIT-PY-003
Sévérité    Haute
Critère     PY-02
Lieu        CoramDeo/.claude/skills/{sermon-research,sermon-series}/assets/generate-pdf.py, CoramDeo/.claude/shared/pdf_utils.py:176,189,209-214, CoramDeo/tools/{sources.py:214, nav.py:74}
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py_deep.py -> sur les 2 generate-pdf.py : (1) « Texte avec <b>non ferme. » -> rc=1 (« Parse error: saw </para> instead of expected </b> ») ; (2) « Comparaison <mot> en contexte. » -> rc=0, texte extrait « Comparaison en contexte. » (<mot> silencieusement perdu) ; (3) « Recherche R&D biblique. » -> rc=0, texte extrait « Recherche R&D; biblique. » (corruption silencieuse). De plus sources.py:214 n'échappe ni « > » ni « " » (ni url/passage/lead), et nav.py:74 appelle html.escape(..., quote=False).
Cause       Les chaînes issues du JSON sont transmises brutes à reportlab.platypus.Paragraph() qui les analyse comme du balisage XML interne sans xml.sax.saxutils.escape().
Remède      Architecture / Test — Créer un helper escape_rl() dans pdf_utils.py appliqué à toute donnée brute avant Paragraph() (et échapper les attributs href/title avec quote=True dans sources.py/nav.py), puis ajouter un test de non-régression avec &, <, >, " dans --selftest.
Statut      Ouvert
```

#### `AUDIT-PY-004`
```text
ID          AUDIT-PY-004
Sévérité    Moyenne
Critère     PY-03, HYG-04
Lieu        CoramDeo/tools/{sources.py:268-270, attributions.py:81-82, check.py:214-233, series.py:130-152}, CoramDeo/3 - Pérégrination/00 - Avant-propos/md-to-pdf.py:323, CoramDeo/.claude/shared/pdf_utils.py:88-89
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py.py -> sources.py [no-args] rc=1 IndexError ; md-to-pdf.py [no-args] rc=1 IndexError ; attributions.py [no-args] rc=0 (vide) ; check.py --help rc=0 (« OK ») ; series.py:133 traite toute option inconnue comme un dossier et sort rc=0 (« 0 plans ») ; pdf_utils.py:88 « except Exception: continue » avale silencieusement tout échec TTFont.
Cause       Analyse manuelle ad hoc de sys.argv au lieu d'argparse, et capture d'exception trop large sans journalisation sur stderr.
Remède      Architecture / Test — Migrer les CLI sur argparse (code 2 sur mauvais usage, --help propre) et journaliser les erreurs TTFont sur sys.stderr dans pdf_utils.py.
Statut      Ouvert
```

#### `AUDIT-PY-005`
```text
ID          AUDIT-PY-005
Sévérité    Moyenne
Critère     PY-04
Lieu        CoramDeo/.claude/skills/{sermon-research/assets/generate-pdf.py:470, sermon-series/assets/generate-pdf.py:239}, CoramDeo/3 - Pérégrination/00 - Avant-propos/{md-to-pdf.py:233, extract_nt.py:336,356,358, extract_at.py:15,101,103}, CoramDeo/tools/{regen.py:82, check.py:208, modernize.py:40, nav.py:486, series.py:108, sources.py:272,291}
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py.py -> gen_md_has_crlf=True pour sermon-research/generate-pdf.py et sermon-series/generate-pdf.py sous Windows ; regen.py:82 et check.py:208 passent newline='' vs newline='\n' ailleurs ; md-to-pdf.py:233 ouvre sans bloc with ; aucun script d'écriture en lot n'utilise de fichier temporaire + os.replace().
Cause       Absence d'un utilitaire d'écriture atomique UTF-8/LF partagé entre les scripts de CoramDeo/.
Remède      Architecture — Ajouter atomic_write_text(path, text) (UTF-8, newline='\n', tmp + os.replace) et utiliser « with » sur tous les open()/fitz.open().
Statut      Ouvert
```

#### `AUDIT-PY-006`
```text
ID          AUDIT-PY-006
Sévérité    Moyenne
Critère     PY-07
Lieu        CoramDeo/.claude/skills/{sermon-research,sermon-series}/assets/generate-pdf.py, CoramDeo/3 - Pérégrination/00 - Avant-propos/md-to-pdf.py:100,235
Preuve      python -B $env:TEMP\audit-coramdeo\audit_py.py -> 2 exécutions CLI à 1,2 s d'intervalle : sermon-research (1f822f90ec6c423e != a47cdc56f5825576), sermon-series (2fca56bf60670976 != 522e61e162c94299), md-to-pdf.py (2af5304ca7ba2759 != 6b3553ab6dd255f1) -> deterministic=False sur 3/3. De plus md-to-pdf.py:100 remplace silencieusement par « ? » tout caractère hors CP1252/WINANSI_MAP.
Cause       rl_config.invariant = 1 n'est activé que dans tools/regen.py:35 et tools/series.py:145, pas dans pdf_utils.py ni dans les points d'entrée CLI eux-mêmes ; md-to-pdf.py repose sur Times-Roman Type1 WinAnsi au lieu d'une police TTF Unicode.
Remède      Architecture / Test — Activer rl_config.invariant = 1 dans pdf_utils.py et md-to-pdf.py, utiliser _register_unicode_serif() (ou journaliser toute substitution ?) dans md-to-pdf.py, et ajouter un test de parité SHA-256 entre deux générations.
Statut      Ouvert
```

#### `AUDIT-PY-007`
```text
ID          AUDIT-PY-007
Sévérité    Mineure
Critère     PY-08
Lieu        CoramDeo/tools/sources.py:242-246, CoramDeo/tools/pages.py:211-227, CoramDeo/.claude/shared/pdf_utils.py:4, CoramDeo/.claude/skills/{sermon-research,sermon-series}/assets/generate-pdf.py
Preuve      Lecture vérifiée + exécution G1–G3 : 2 assertions strictement dupliquées dans sources.py:242-244 et 245-246 ; tables de livres dupliquées (sources.BOOKS, extract_nt.BOOKS, nav.py:AT_LABELS, assets/nav.js:NT_BOOKS) ; _md_escape_cell/_md_cell dupliqués ; pages.py --selftest ne couvre qu'une seule péricope (Jacques 1.1-12) et omet parse_md(), livres à 1 chapitre et numéros à 3 chiffres ; sermon-series/generate-pdf.py n'a aucun --selftest ; coquille docstring « ponytail: » dans pdf_utils.py:4.
Cause       Croissance incrémentale des scripts sans table canonique partagée ni suite de tests unitaires centralisée.
Remède      Test / Refactoring — Consolider la table canonique dans un module JSON/Python partagé, supprimer le doublon sources.py:245-246 et étendre les tests unitaires aux cas limites de PY-08.
Statut      Ouvert
```

### 4.4 HTML sémantique, contrats DOM et liens (`HTML`)

#### `AUDIT-HTML-001`
```text
ID          AUDIT-HTML-001
Sévérité    Moyenne
Critère     HTML-04
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/Puritains.html:1-2439
Preuve      python -B $env:TEMP\audit-coramdeo\audit_arch_html.py -> PURITAINS_SS_MARKERS=0 (aucun marqueur SS:*), 1 bloc <style> inline (L14-1217, 1 203 lignes), 1 bloc <script> inline (L2118-2437, 320 lignes) ; page absente des listes de nav.py, modernize.py et check.py.
Cause       Page applicative autonome créée hors des pipelines nav.py/modernize.py/check.py, ce qui expose son chrome global (barre, fil d'Ariane, liens) à une dérive silencieuse lors d'évolutions du site.
Remède      Architecture — Ajouter les marqueurs SS:* (ou un mode dédié dans nav.py) et inclure Puritains.html dans check.py, idéalement en externalisant ses CSS/JS dans Puritains/puritains.{css,js}.
Statut      Ouvert
```

#### `AUDIT-HTML-002`
```text
ID          AUDIT-HTML-002
Sévérité    Moyenne
Critère     HTML-05
Lieu        CoramDeo/2 - Mission/{1 - Trinité/index.html:120, 2 - Autrui/index.html:124, 3 - Travail/index.html:121, 4 - Héritage/index.html:118}
Preuve      python -B $env:TEMP\audit-coramdeo\audit_perf_arch.py -> 4 sauts hiérarchiques h2->h4 (« <h4>Ce qui suit et sous quelle lentille</h4> » immédiatement après « <h2 class="sec-title">...</h2> » sans <h3> intermédiaire).
Cause       Le titre d'encadré .encadre a été balisé <h4> pour son rendu visuel plutôt qu'en respectant la hiérarchie documentaire (<h3> dans #introduction).
Remède      Code / Garde — Remplacer ces 4 <h4> par <h3> (en stylant .encadre > :is(h3, h4) dans coramdeo.css) et ajouter un contrôle d'absence de saut h1..h6 dans check.py.
Statut      Ouvert
```

#### `AUDIT-HTML-003`
```text
ID          AUDIT-HTML-003
Sévérité    Mineure
Critère     HTML-06
Lieu        CoramDeo/3 - Pérégrination/ (886 péricopes), CoramDeo/ (924 pages publiées + 2 gabarits .claude/), CoramDeo/2 - Mission/*/index.html (ex. 1 - Trinité/index.html:121,384)
Preuve      python -B $env:TEMP\audit-coramdeo\audit_arch_html.py + audit_idem_lang.py + check_5pts.py -> 4 416/4 416 <span class="mot-gr"> sans attribut lang ; 2 855/2 855 liens de sermons anglais gty.org sans lang="en" ; 924/924 pages publiées (+ 2/2 gabarits .claude/) avec <p class="footer__sdg">Soli Deo Gloria</p> sans lang="la" (contrairement à Puritains.html:2074) ; <i>The Redeemed Man</i> (8 occurrences, 2 par page dans 2 - Mission/, ex. 1 - Trinité:121,384) et <i>Lordship salvation</i> (1 - Trinité:121) sans lang="en".
Cause       Les gabarits historiques, les traités 2 - Mission/ et sources.py:216 n'émettent pas d'attribut lang sur les translittérations grecques/hébraïques, les titres et locutions anglais ni le slogan latin du pied de page.
Remède      Outillage — Poser lang="la" sur .footer__sdg via nav.py/modernize.py, lang="en" sur les liens GTY dans sources.py:216 et sur les titres/locutions anglais de 2 - Mission/, et lang="el"/"he" sur .mot-gr (AT vs NT) par script de migration.
Statut      Ouvert
```

### 4.5 CSS, design system MWG, thèmes et impression (`CSS`)

#### `AUDIT-CSS-001`
```text
ID          AUDIT-CSS-001
Sévérité    Moyenne
Critère     CSS-01, CSS-04
Lieu        CoramDeo/assets/coramdeo.css:1056-1142, assets/nav.css:921-948
Preuve      Inspection vérifiée des deux blocs : coramdeo.css:1056-1142 (@container (inline-size < 40rem)) active content: attr(data-label) et les libellés ::before sur #mots-cles/#commentateurs .mots td, mais NE contient ni « display: block » sur table/tbody/tr/th/td ni le masquage de thead (définis uniquement dans @media (max-width: 47.99rem) de nav.css:921-948). Quand le viewport >= 48rem et .table-wrap < 40rem (ex. layout 2 colonnes ou zoom A+), les cellules affichent des libellés ::before en doublon sous un thead toujours visible.
Cause       Duplication partielle de la logique mobile de nav.css dans un bloc @container de coramdeo.css sans rapatrier les règles de mise en page en cartes.
Remède      CSS / Test — Unifier le basculement complet de .mots (thead masqué + display: block + ::before) dans un seul bloc @container (inline-size < 40rem) de coramdeo.css et le vérifier en Playwright.
Statut      Ouvert
```

#### `AUDIT-CSS-002`
```text
ID          AUDIT-CSS-002
Sévérité    Mineure
Critère     CSS-01
Lieu        assets/nav.css, Evangile/assets/evangile.css:6,298-309, CoramDeo/assets/coramdeo.css:95-98,880
Preuve      python -B $env:TEMP\audit-coramdeo\audit_css_a11y.py + check_5pts.py -> 8 classes historiques à 0 occurrence sur les 1 242 HTML suivis du dépôt (body.recherche, header.nav, nav.barre, .grain, .vignette, .scrollcue, .evitement, .reveal) restent stylées dans nav.css et evangile.css ; !important hors @media print : 2 dans coramdeo.css (L97, L880), 20 dans nav.css, 26 dans evangile.css ; .hero__frame subsiste dans 924 HTML ; evangile.css:6 affirme à tort « zero impact sur CoramDeo/ (924 pages) ».
Cause       Sédimentation post-migration MWG sans purge des règles et balises historiques ni utilisation de @layer.
Remède      CSS / Outillage — Purger les 8 sélecteurs morts, retirer .hero__frame via modernize.py, supprimer min-inline-size: 0 !important (L880) en réglant la cascade, et corriger le commentaire evangile.css:6.
Statut      Ouvert
```

#### `AUDIT-CSS-003`
```text
ID          AUDIT-CSS-003
Sévérité    Mineure
Critère     CSS-02, HTML-05
Lieu        CoramDeo/tools/modernize.py:58, CoramDeo/ (924 pages + 2 gabarits), Puritains.html:6
Preuve      python -B $env:TEMP\audit-coramdeo\audit_arch_html.py -> distribution <meta name="color-scheme"> : {'dark': 926, 'dark light': 1} (Puritains.html).
Cause       modernize.py:58 injecte content="dark" alors que les pages prennent en charge 3 thèmes (dark, sepia, light) avec bascule color-scheme: light en CSS.
Remède      Outillage — Aligner modernize.py:58 sur <meta name="color-scheme" content="dark light"> (ou synchroniser le meta au changement de thème dans nav.js).
Statut      Ouvert
```

#### `AUDIT-CSS-004`
```text
ID          AUDIT-CSS-004
Sévérité    Mineure
Critère     CSS-03
Lieu        assets/nav.css:1330,1423,1456, Evangile/assets/evangile.css:1844, Puritains.html:801,857,888,977
Preuve      python -B $env:TEMP\audit-coramdeo\audit_css_git.py -> tailles actives sous le plancher 0.875rem (14 px) non surchargées : nav.css (.ss-modal__foot 0.78rem, .ss-modal__pill 0.82rem, .ss-modal__tab 0.84rem), evangile.css (.ev-toc__num 0.8rem), Puritains.html (.pur-phase__meta 0.84rem, .pur-mod__meta 0.84rem, .pur-subbar-badge 0.84rem, .pur-pill-link 0.85rem).
Cause       evangile.css surcharge min-block-size sur .ss-modal__tab/.ss-modal__pill mais pas font-size ; Puritains.html utilise 0.84rem/0.85rem au lieu de var(--ev-label-size).
Remède      CSS — Remplacer ces valeurs par var(--ev-label-size) (>= 0.875rem) dans evangile.css et Puritains.html, et vérifier par lint CSS.
Statut      Ouvert
```

#### `AUDIT-CSS-005`
```text
ID          AUDIT-CSS-005
Sévérité    Mineure
Critère     CSS-05
Lieu        CoramDeo/assets/coramdeo.css:30, Evangile/assets/evangile.css:1776
Preuve      python -B $env:TEMP\audit-coramdeo\audit_css_details.py -> coramdeo.css:30 « max-block-size: calc(100dvh - var(--ev-sticky-h) - 2rem); » sans déclaration de repli 100vh préalable (idem evangile.css:1776).
Cause       Unité viewport dynamique récente utilisée sans repli statique 100vh pour les navigateurs antérieurs à Baseline 2023.
Remède      CSS — Ajouter la ligne de repli « max-block-size: calc(100vh - var(--ev-sticky-h) - 2rem); » juste avant la déclaration 100dvh.
Statut      Ouvert
```

#### `AUDIT-CSS-006`
```text
ID          AUDIT-CSS-006
Sévérité    Moyenne
Critère     CSS-06
Lieu        CoramDeo/assets/coramdeo.css:47,596,870,1419-1464, Evangile/assets/evangile.css:3984-4098, Puritains.html:1151-1156,1509
Preuve      Lecture vérifiée des blocs @media print : (1) container-type: inline-size sur .ev-layout > main (coramdeo.css:47), .tableau__scroll (L596) et .table-wrap (L870) n'est jamais réinitialisé à normal dans @media print (Puritains.html:1151-1156 oublie aussi .ev-layout > main) ; (2) coramdeo.css:1455-1458 pose break-inside: avoid sur .tableau__scroll et .table-wrap entiers (et evangile.css:4080 sur figure, englobant <figure class="tableau">), risquant des blancs ou troncatures sur tableaux multipages ; (3) <details class="pur-details"> (Puritains.html:1509) fermé par défaut reste tronqué à l'impression.
Cause       La feuille @media print ne neutralise pas les conteneurs de requêtes ni ne distingue les petites cartes des grands tableaux multi-pages.
Remède      CSS / JS — Ajouter « container-type: normal !important; » sur .ev-layout > main, .tableau__scroll, .table-wrap en @media print, retirer break-inside: avoid des wrappers de tableaux (le garder sur tr uniquement), et ouvrir les <details> utiles sur beforeprint (ou en CSS details::details-content).
Statut      Ouvert
```

### 4.6 JavaScript client et sécurité DOM (`JS`)

#### `AUDIT-JS-001`
```text
ID          AUDIT-JS-001
Sévérité    Moyenne
Critère     JS-01
Lieu        CoramDeo/assets/coramdeo.css:649-685, CoramDeo/assets/coramdeo.js:31-34, Puritains.html:1592
Preuve      Inspection vérifiée : (1) dans coramdeo.css:675, le mode cartes empilées de body.cd-treatise .tableau dépend exclusivement de td[data-label]::before (injecté par coramdeo.js:66) sans aucun sélecteur de secours :not([data-label]) contrairement à .mots ; (2) #hero n'a pas tabindex="-1" en HTML statique sur 927/927 pages ; (3) Puritains.html:1592 affiche « ~60 p. / sem. » sans JS alors que updateSimulator(11) affiche « ~61 p. / sem. ».
Cause       Dépendance implicite à l'exécution JS pour les libellés mobiles des tableaux de traités et le focus du lien d'évitement.
Remède      HTML / CSS — Poser data-label dans le HTML statique (ou des règles de secours) sur les 8 traités, ajouter tabindex="-1" statique sur #hero via modernize.py/nav.py, et corriger Puritains.html:1592.
Statut      Ouvert
```

#### `AUDIT-JS-002`
```text
ID          AUDIT-JS-002
Sévérité    Critique
Critère     JS-02
Lieu        assets/nav.js:70-77,232-240,264,558
Preuve      node $env:TEMP\audit-coramdeo\audit_js_node.cjs -> avec localStorage['ss_last_read'] = '{"rel":"javascript:alert(document.domain)","title":"Exploit"}' sur index.html (ROOT===''), relUrl(last.rel) injecte littéralement { href: 'javascript:alert(document.domain)' } sur .ss-resume__go (L264) et .ss-modal__resume a (L558) ; avec '//evil.example/phish', injecte { href: '//evil.example/phish' }.
Cause       getLastRead() et relUrl() acceptent toute chaîne non vide issue de localStorage sans liste blanche de chemin relatif sûr ni rejet des schémas (javascript:, data:, vbscript:), des URL protocol-relative (//) ou des traversées (..).
Remède      Architecture / Test — Valider last.rel par liste blanche stricte (ex. /^(?:index\.html|(?:CoramDeo|Evangile)\/[^\s\\]*\.html?)(?:#[\w-]+)?$/ sans '..' ni ':') dans getLastRead() et rejeter tout schéma/double slash dans relUrl() ; couvrir par test unitaire Node.js.
Statut      Ouvert
```

#### `AUDIT-JS-003`
```text
ID          AUDIT-JS-003
Sévérité    Moyenne
Critère     JS-02
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/Puritains.html:2143-2148,2388-2412
Preuve      node $env:TEMP\audit-coramdeo\audit_js_node.cjs -> puritainsImport('{"modules":["a","b"],"deliverables":[]}') retourne isArray(modules)=true ; puritainsImport('{"modules":{"__proto__":{"polluted":true},"evil_key":"big_string","mod-1-1":1},"deliverables":{"constructor":true}}') conserve __proto__, constructor et evil_key dans state et localStorage ; aucune borne file.size avant FileReader.readAsText(file) et aucun gestionnaire reader.onerror.
Cause       Vérification naïve typeof x === 'object' (vrai pour Array) sans clonage sur liste blanche des 18 IDs mod-1-1..mod-6-3 et 6 IDs liv-1..liv-6 ni coercition booléenne stricte.
Remède      Code / Test — Plafonner file.size (ex. <= 64 Kio), gérer reader.onerror, et reconstruire modules/deliverables via Object.create(null) en ne copiant que les IDs présents dans modBoxes/delivBoxes avec Boolean(...).
Statut      Ouvert
```

#### `AUDIT-JS-004`
```text
ID          AUDIT-JS-004
Sévérité    Mineure
Critère     JS-05
Lieu        assets/nav.js:293-362
Preuve      python -B $env:TEMP\audit-coramdeo\audit_css_a11y.py + check_5pts.py -> 0 occurrence de .reveal, header.nav et body.recherche sur les 1 242 HTML suivis du dépôt, mais 70 lignes de nav.js (sections 7 et 8) exécutent encore querySelectorAll('.reveal:not(.in)') et querySelector('header.nav .nav__links') sur chaque chargement de page.
Cause       Reliquat de compatibilité antérieur à la migration complète MWG de CoramDeo/ et Evangile/.
Remède      Refactoring — Supprimer les blocs morts nav.js:293-362 après confirmation sur 100 % du dépôt.
Statut      Ouvert
```

#### `AUDIT-JS-005`
```text
ID          AUDIT-JS-005
Sévérité    Moyenne
Critère     JS-06
Lieu        CoramDeo/assets/coramdeo.js:143-170, Puritains.html:2282-2298
Preuve      python -B $env:TEMP\audit-coramdeo\audit_intros_js.py -> sur 11 introductions #mvtK (Genèse, Ps 19, Ps 119, Matthieu, Marc, Jean, Romains, 1–2 Co, Hébreux, Apocalypse), les <div class="divider"> entre <article class="section mouvement"> ne sont jamais masqués par applyIntroFilter() (empilement de 5 à 7 séparateurs orphelins) et aucun écouteur ne réinitialise le filtre lors d'un clic sur un lien TOC #mvtK masqué ; dans Puritains.html:2282-2298, masquer tous les modules (filtre auteur + « Masquer les modules terminés ») cache toutes les .pur-year sans afficher de message d'état vide.
Cause       coramdeo.js n'implémente pas l'équivalent de syncOrphanDividers() ni le reset sur clic d'ancre présents dans evangile.js:420-427,493-509 ; Puritains.html omet un nœud d'état vide.
Remède      Code / Test — Porter syncOrphanDividers() et le reset sur ancre masquée dans coramdeo.js, et ajouter un bloc d'état vide dans Puritains.html.
Statut      Ouvert
```

#### `AUDIT-JS-006`
```text
ID          AUDIT-JS-006
Sévérité    Mineure
Critère     JS-06
Lieu        CoramDeo/assets/coramdeo.js:18-23,177, assets/nav.js:438-443, Evangile/assets/evangile.js:21-26
Preuve      node $env:TEMP\audit-coramdeo\audit_js_node.cjs -> norm("l\u2019épreuve") === norm("l'epreuve") retourne false (« l’epreuve » vs « l'epreuve ») ; coramdeo.js:177 affiche « péricopes affichées » au pluriel fixe même si allCards.length === 1.
Cause       norm() normalise œ/æ et les diacritiques NFD mais oublie les apostrophes typographiques (U+2019 / U+2018) vers l'apostrophe ASCII.
Remède      Code — Ajouter .replace(/[\u2018\u2019]/g, "'") dans norm() des 3 scripts et accorder le singulier dans coramdeo.js:177.
Statut      Ouvert
```

### 4.7 Accessibilité WCAG 2.2 (`A11Y`)

#### `AUDIT-A11Y-001`
```text
ID          AUDIT-A11Y-001
Sévérité    Mineure
Critère     A11Y-01
Lieu        Evangile/assets/evangile.css:27,31,132,165
Preuve      python -B $env:TEMP\audit-coramdeo\audit_css_a11y.py -> evangile.css:27 commente « Encres (AAA >= 10:1 sur toutes les surfaces) », mais --ev-ink-muted atteint 7.49:1 sur --ev-bg, 6.69:1 sur --ev-bg-2 et 6.06:1 sur --ev-bg-3 en dark (5.33:1 en sepia, 5.50:1 en light) — conforme WCAG AA (>= 4.5:1) mais sous AAA (7:1).
Cause       Commentaire sur-prometteur ne distinguant pas les encres principales (>= 15:1 AAA) des encres secondaires/mutées (AA 5.33–6.69:1 sur surfaces élevées).
Remède      Prose / CSS — Corriger le commentaire evangile.css:27 pour indiquer le niveau réel (AA/AAA) ou éclaircir légèrement --ev-ink-muted si l'objectif AAA est exigé sur --ev-bg-3.
Statut      Ouvert
```

#### `AUDIT-A11Y-002`
```text
ID          AUDIT-A11Y-002
Sévérité    Haute
Critère     A11Y-02
Lieu        assets/nav.js:165-216,460-545
Preuve      Lecture ligne par ligne de assets/nav.js : (1) div#ss-jump-modal (L475-481) porte role="dialog" aria-modal="true" sans piège clavier Tab/Shift+Tab ni inert sur l'arrière-plan ; (2) #ss-modal-input (L487,529-544) et setActiveItem() (L460-471) n'utilisent ni role="combobox", ni aria-controls, ni aria-activedescendant, ni role="option" : ArrowUp/ArrowDown modifient seulement .is-active visuellement ; (3) div#ss-prefs-pop (L165-216) n'a aucun gestionnaire focusout pour se fermer quand le focus clavier quitte le popover.
Cause       Modale implémentée en <div> maison plutôt qu'en <dialog> natif showModal() (contrairement aux tiroirs de evangile.js) et liste de résultats sans patron WAI-ARIA APG combobox.
Remède      Architecture / Test — Migrer #ss-jump-modal vers un <dialog> natif (showModal() assure piège focus + inert + Escape), implémenter aria-activedescendant / listbox sur la recherche, et fermer #ss-prefs-pop sur focusout hors conteneur.
Statut      Ouvert
```

#### `AUDIT-A11Y-003`
```text
ID          AUDIT-A11Y-003
Sévérité    Mineure
Critère     A11Y-03
Lieu        CoramDeo/ (924 pages publiées + Puritains.html + 2 gabarits)
Preuve      python -B $env:TEMP\audit-coramdeo\audit_arch_html.py -> #hero without static tabindex=-1: 927/927. Le lien d'évitement <a class="ss-skip" href="#hero"> dépend de coramdeo.js:32-34 pour poser tabindex="-1" au runtime.
Cause       Contrainte de ne pas modifier le HTML statique historique hors balises SS:*, compensée uniquement en JS.
Remède      Outillage — Ajouter tabindex="-1" sur <section class="hero" id="hero"> (hors extraction pages.py, zéro impact sur source_hash) via modernize.py et dans Puritains.html:1297.
Statut      Ouvert
```

#### `AUDIT-A11Y-004`
```text
ID          AUDIT-A11Y-004
Sévérité    Moyenne
Critère     A11Y-04
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/Puritains/Puritains.html:298,682,821,881,1437,1660
Preuve      python -B $env:TEMP\audit-coramdeo\audit_css_details.py -> 0 bloc @media (prefers-reduced-motion: reduce) dans Puritains.html malgré 3 transitions CSS actives (.pur-chip L298, .pur-meter__fill L682, .pur-mod L821) ; aucune région aria-live pour annoncer le résultat des filtres corpus (L1437) et modules (L1660) ; .pur-pill-link (L881) a min-block-size: 2.35rem (37,6 px, OK WCAG 2.5.8 mais sous l'objectif --ev-target: 44 px).
Cause       Styles et filtres de Puritains.html écrits en bloc autonome sans réutiliser les garde-fous reduced-motion ni les régions de statut de coramdeo.js/evangile.css.
Remède      CSS / HTML / JS — Ajouter @media (prefers-reduced-motion: reduce) { .pur-chip, .pur-meter__fill, .pur-mod { transition: none; } }, ajouter deux <p aria-live="polite"> de statut de filtre, et porter .pur-pill-link à min-block-size: var(--ev-target).
Statut      Ouvert
```

### 4.8 Performance Web et médias (`PERF`)

#### `AUDIT-PERF-001`
```text
ID          AUDIT-PERF-001
Sévérité    Moyenne
Critère     PERF-01
Lieu        CoramDeo/ (924 pages publiées + 2 gabarits : balises <img ... src="...LogoEBC.avif">)
Preuve      python -B $env:TEMP\audit-coramdeo\audit_perf_arch.py -> 934 occurrences de <img ... src="...LogoEBC.avif" width="80" height="250"> (ratio 0,32) alors que LogoEBC.avif mesure réellement 336×506 px (ratio 0,664, vérifié via Pillow) ; seules les balises injectées par nav.py (929 occurrences) portent width="336" height="506".
Cause       Anciennes dimensions héritées des pages générées avant le passage au logo 336×506, non réécrites par modernize.py ni vérifiées par check.py.
Remède      Outillage / Garde — Corriger width="336" height="506" sur les 934 balises via modernize.py (hors <main> ou sur .hero__logo/.footer__logo, 0 impact source_hash) et vérifier width/height réels par Pillow dans check.py.
Statut      Ouvert
```

#### `AUDIT-PERF-002`
```text
ID          AUDIT-PERF-002
Sévérité    Mineure
Critère     PERF-01
Lieu        CoramDeo/3 - Pérégrination/*/00 - Introduction/{LogoEBC.avif, LogoScriptura.webp}, CoramDeo/indexPanorama.jpeg
Preuve      python -B $env:TEMP\audit-coramdeo\audit_perf_arch.py -> 31 copies SHA-256 identiques de LogoEBC.avif (39 192 o, df5980736b2e) et 31 de LogoScriptura.webp (23 850 o, 9672ebbf47d4) = 1 891 260 o (1,89 Mo) dupliqués dans les 30 dossiers 00 - Introduction/ alors que .ss-bar pointe déjà vers CoramDeo/LogoEBC.avif ; CoramDeo/indexPanorama.jpeg pèse 3 103 605 o (3,10 Mo, 3754×1056) en repli derrière Evangile/assets/panorama-home.webp (140 Ko).
Cause       Héritage de l'époque où chaque livre était autonome ; repli JPEG non recompressé.
Remède      Architecture — Faire pointer les 30 intros et 886 péricopes vers ../../../LogoEBC.avif et ../../../LogoScriptura.webp (déduplication cache navigateur + -1,89 Mo dans Git) et recompresser indexPanorama.jpeg (~250–400 Ko à qualité 82).
Statut      Ouvert
```

### 4.9 Données, éditorial et PDF (`DATA` / `PDF`)

#### `AUDIT-DATA-001`
```text
ID          AUDIT-DATA-001
Sévérité    Mineure
Critère     DATA-02
Lieu        CoramDeo/tools/regen.py:9, CoramDeo/README.md:328-361, CoramDeo/3 - Pérégrination/{44 - Actes, 50 - Philippiens, 51 - Colossiens, 52 - 1 Thessaloniciens, 60 - 1 Pierre}/00 - Introduction/Serie.json
Preuve      Lecture vérifiée + audit_data_1.py : regen.py:9 cite « 925 pages » (réel : 924 depuis le retrait de CoramDeo/index.html) ; CoramDeo/README.md:328-361 omet assets/coramdeo.{css,js} et indexPanorama.jpeg de l'arbre de structure ; 6 unités de Serie.json écrivent la plage avec « à » (ex. « Actes 21.37 à 22.21 ») contre « - » dans le hero__kicker HTML (« Actes 21.37-22.21 »).
Cause       Mise à jour partielle des docstrings et du README après la fédération dans index.html racine.
Remède      Prose / Outillage — Corriger regen.py:9 (« 924 pages »), compléter l'arbre de CoramDeo/README.md, et harmoniser optionnellement les 6 séparateurs « à »/« - ».
Statut      Ouvert
```

#### `AUDIT-DATA-002`
```text
ID          AUDIT-DATA-002
Sévérité    Moyenne
Critère     DATA-03
Lieu        CoramDeo/1 - Vision/*/index.html (4), CoramDeo/2 - Mission/*/index.html (4), CoramDeo/3 - Pérégrination/00 - Avant-propos/PlanEvangélisation.md, CoramDeo/.claude/skills/*/{SKILL.md,assets/references/commentary-sources.md}
Preuve      python -B $env:TEMP\audit-coramdeo\audit_data_2.py + audit_py_deep.py -> 411 tirets cadratins « — » (U+2014) dans 9 fichiers publiés hors péricopes : Vision (47+42+32+25=146), Mission (72+50+35+40=197), PlanEvangélisation.md (68), plus 22 dans .claude/ (sermon-research/SKILL.md: 5, sermon-series/SKILL.md: 9, commentary-sources.md: 8).
Cause       check.py:124-126 limite la règle tiret-cadratin aux seules 886 péricopes ; les traités Vision/Mission, les documents d'Avant-propos et .claude/ échappent au contrôle.
Remède      Garde / Prose — Remplacer les tirets cadratins dans la prose française par deux-points/virgules/parenthèses (puis régénérer PlanEvangélisation.pdf) et étendre la règle tiret-cadratin de check.py à tout CoramDeo/.
Statut      Ouvert
```

#### `AUDIT-DATA-003`
```text
ID          AUDIT-DATA-003
Sévérité    Mineure
Critère     DATA-03
Lieu        CoramDeo/3 - Pérégrination/00 - Avant-propos/PrecisDicipulat.md:85,87 (et PrecisDicipulat.pdf)
Preuve      python -B $env:TEMP\audit-coramdeo\audit_git_navcss.py -> 2 URLs embarquent des paramètres de pistage Google Search (?srsltid=AfmBOoqn... sur blfstore.com et ?srsltid=AfmBOorW... sur heritagebooks.org).
Cause       URLs copiées depuis les résultats Google sans suppression des paramètres de suivi.
Remède      Prose — Retirer ?srsltid=... des deux liens dans PrecisDicipulat.md et régénérer PrecisDicipulat.pdf.
Statut      Ouvert
```

#### `AUDIT-PDF-001`
```text
ID          AUDIT-PDF-001
Sévérité    Mineure
Critère     PDF-01
Lieu        CoramDeo/.claude/skills/sermon-series/assets/generate-pdf.py:87 (et 30/30 Serie.pdf)
Preuve      python -B $env:TEMP\audit-coramdeo\audit_git_navcss.py -> Real Serie.pdf with 'No' wrapped to 'N\no': 30/30. La colonne 0 (0.05 * CONTENT_WIDTH = 24,1 pt, moins 14 pt de padding gauche/droite = 10,1 pt utiles) est trop étroite pour « No » en Helvetica-Bold 8,5 pt.
Cause       Fraction de colonne 0.05 sous-dimensionnée par rapport au padding de cellule (6 pt + 8 pt).
Remède      Code / Test — Porter la colonne 0 à 0.065 (ou réduire son padding horizontal à 3 pt) dans sermon-series/assets/generate-pdf.py:87, régénérer les 30 Serie.pdf et vérifier l'absence de « N\no » par test PyMuPDF.
Statut      Ouvert
```

### 4.10 Hygiène Git, licences et vérification (`GIT`)

#### `AUDIT-GIT-001`
```text
ID          AUDIT-GIT-001
Sévérité    Mineure
Critère     GIT-02
Lieu        .gitignore:1-6, CoramDeo/.gitignore:1-31
Preuve      Lecture croisée : .gitignore racine (6 lignes) ne couvre que __pycache__/, *.pyc et .ruff_cache/, tandis que CoramDeo/.gitignore (31 lignes) protège contre ruvector.db, « * - Copie* », *_temp.json et les sources protégées. Tout fichier temporaire ou copie Windows créé à la racine ou dans Evangile/ n'est pas ignoré.
Cause       Fusion du dépôt CoramDeo/ dans SolaScriptura sans remonter les règles génériques d'ignorance à la racine.
Remède      Configuration — Remonter les règles transversales (* - Copie*, ruvector.db, *_temp.json, .env) dans .gitignore racine.
Statut      Ouvert
```

#### `AUDIT-GIT-002`
```text
ID          AUDIT-GIT-002
Sévérité    Moyenne
Critère     GIT-03
Lieu        LICENSE:27, CoramDeo/LICENSE:3,10-15, CoramDeo/README.md:376-379, CoramDeo/ (924 pages publiées)
Preuve      Lecture croisée + audit_idem_lang.py : (1) CoramDeo/LICENSE:3 cite « index.html » (supprimé dans CoramDeo/) ; (2) CoramDeo/LICENSE:10-12 et CoramDeo/README.md:377-379 omettent les citations/traductions de John MacArthur des exclusions (présentes dans LICENSE:18-20 racine) ; (3) LICENSE:27 racine et CoramDeo/LICENSE:15 omettent les actifs CSS/JS (assets/nav.{css,js}, CoramDeo/assets/coramdeo.{css,js}, Evangile/assets/evangile.{css,js}) de la section « 2. Code » (MIT), les plaçant par défaut sous CC BY-NC-ND 4.0 ; (4) 0/924 pages publiées de CoramDeo/ n'affichent de mention ou lien de licence dans leur <footer> (présent sur Puritains.html:2068 et index.html racine).
Cause       Licences et pieds de page non synchronisés après la fédération SolaScriptura et l'extraction des feuilles CSS/JS externes.
Remède      Prose / Outillage — Aligner CoramDeo/LICENSE et CoramDeo/README.md sur LICENSE racine, inclure explicitement « *.css, *.js, assets/ » sous licence MIT dans les deux LICENSE, et injecter la ligne de licence dans les 924 pieds de page via regen.py/nav.py.
Statut      Ouvert
```

#### `AUDIT-GIT-003`
```text
ID          AUDIT-GIT-003
Sévérité    Moyenne
Critère     GIT-04
Lieu        CoramDeo/README.md:321-322, racine du dépôt (absence de .github/)
Preuve      Aucune CI distante (.github/ absent) ; aucun script maître unifié exécutant les 6 portes CoramDeo + les contrôles d'angles morts (ARCH-05, HTML-02 casse, HTML-03 ancres, JS-04, A11Y-01, PDF-01) ; CoramDeo/README.md:321-322 ne mentionne que check.py et pages.py --selftest (omet sources.py --selftest, generate-pdf.py --selftest, modernize.py --check, nav.py --check).
Cause       Toute la garantie repose sur une discipline manuelle incomplètement documentée.
Remède      CI / Outillage — Ajouter un workflow GitHub Actions en lecture seule (Ubuntu + Windows) lançant un script maître vérifiant G1–G6 + harnais d'angles morts, et mettre à jour CoramDeo/README.md.
Statut      Ouvert
```

---

## 5. Clôture

### 5.1 Conditions GO / NO-GO

Verdict : **`NO-GO`** — les critères bloquants suivants ne sont pas satisfaits :

- [ ] **Zéro constat Critique ou Haute ouvert** : **`1` Critique** (`AUDIT-JS-002` XSS DOM dans `assets/nav.js`) et **`3` Haute** (`AUDIT-PY-003` échappement XML ReportLab, `AUDIT-A11Y-002` piège focus/ARIA sur `div#ss-jump-modal`, `AUDIT-ARCH-005` `8` faux négatifs `PROTO-04` dans `check.py`).
- [ ] **Tous les critères `P0` validés (ou `NON EXÉCUTÉ` avec prérequis nommé)** : **`10/19` critères `P0` en `ÉCHEC`** (`HYG-01`, `HYG-04`, `ARCH-01`, `PY-02`, `PY-07`, `CSS-04`, `JS-02`, `A11Y-02`, `GIT-01`, `GIT-02`).
- [x] **Portes existantes G1 à G6 vertes sur arbre de travail et sur clone neuf (`PROTO-07`)** : `6/6` vertes (`rc=0`).
- [x] **Intégrité structurelle des `951` PDF, `32` JSON, continuité des `886` péricopes et `100 %` des liens/ancres/casse** : `0` erreur.
- [ ] **Chaque garde prouvé capable d'échouer sur les violations de son périmètre (`PROTO-04`)** : `8/8` positifs rejetés, mais `8/8` faux négatifs prouvés sur `check.py`.
- [ ] **Critères `NON EXÉCUTÉ` (`6`) à solder dès installation des outils** : installer `ruff`, `mypy` (`PY-08`) et `playwright` (`CSS-02`, `CSS-05`, `JS-05`, `PERF-02`, `PERF-03`, plus volet reflow `320–1920 px` de `CSS-04`).

### 5.2 Livrables produits

1. **Rapport d'audit** : `CoramDeo/Audit.md` (présent document : synthèse GO/NO-GO, tableau de bord, protocole, matrice des portes + mutations `PROTO-04`, matrice des `48` critères, catalogue des `43` constats).
2. **Harnais de preuves hors arbre suivi** (`$env:TEMP\audit-coramdeo\`) : `eol_check.py`, `audit_arch_html.py`, `audit_perf_arch.py`, `audit_data_1.py`, `audit_data_2.py`, `audit_pdf.py`, `audit_py.py`, `audit_py_deep.py`, `audit_css_a11y.py`, `audit_css_git.py`, `audit_css_details.py`, `audit_intros_js.py`, `audit_git_navcss.py`, `audit_js_node.cjs`, `audit_idem_lang.py`, `audit_proto04.py`, `inventory.py`, et clone neuf `$env:TEMP\audit-coramdeo\clone`.

### 5.3 Propositions d'encodage (pyramide de confiance)

Priorité de remédiation par niveau décroissant de déterminisme :

| Lot | Constats ciblés (`43/43`) | Niveau de pyramide | Garde / correctif mécanique proposé |
|---|---|---|---|
| **1 — Sécurité & Corruption (`4`)** | `AUDIT-JS-002`, `AUDIT-JS-003`, `AUDIT-PY-003`, `AUDIT-ARCH-004` | Architecture → Test | Liste blanche de chemins relatifs dans `assets/nav.js:getLastRead()/relUrl()` + validation stricte JSON `Puritains.html` ; helper `escape_rl()` dans `pdf_utils.py` ; garde `require_sources_path()` (`extract_at.py` hors top-level) + tests Node.js et `--selftest` d'injection `&`/`<`/`>`/`javascript:`. |
| **2 — Accessibilité bloquante (`5`)** | `AUDIT-A11Y-002`, `AUDIT-A11Y-004`, `AUDIT-HTML-002`, `AUDIT-A11Y-003`, `AUDIT-A11Y-001` | Architecture → Garde → Prose | Convertir `#ss-jump-modal` en `<dialog>` natif (`showModal()` + combobox ARIA), fermer `#ss-prefs-pop` sur `focusout`, corriger les `4` `h2→h4` de `2 - Mission/`, ajouter `reduced-motion` + `aria-live` dans `Puritains.html`, `tabindex="-1"` statique sur `#hero`, et corriger le commentaire `evangile.css:27`. |
| **3 — Durcissement `check.py`, Python & CI (`11`)** | `AUDIT-ARCH-005`, `AUDIT-GIT-003`, `AUDIT-HYG-001`, `AUDIT-HYG-002`, `AUDIT-PY-001`, `AUDIT-PY-002`, `AUDIT-PY-004`, `AUDIT-PY-005`, `AUDIT-PY-006`, `AUDIT-PY-007`, `AUDIT-HTML-001` | Config / CI → Architecture → Garde → Test | Épingler `* text=auto eol=lf` dans `.gitattributes` ; structurer `tools/` en paquet sans `# noqa` ; migrer `pages.py` sur `html.parser`, corriger `extract_nt.py:61`, consolider `BOOKS` et `--selftest` ; activer `rl_config.invariant = 1`, `newline='\n'`, écriture atomique et `argparse` ; intégrer `Puritains.html` (marqueurs `SS:*` + `check.py`) ; étendre `check.py` (casse Windows, `#fragment`, `Recherche.md→.pdf`, en-tête PDF, `<main>` nu, `h1..h6`, `width`/`height` Pillow, `—` global) avec tests de mutation `pytest` et workflow GitHub Actions Ubuntu + Windows. |
| **4 — CSS, JS & Médias (`12`)** | `AUDIT-CSS-001`, `AUDIT-CSS-002`, `AUDIT-CSS-003`, `AUDIT-CSS-004`, `AUDIT-CSS-005`, `AUDIT-CSS-006`, `AUDIT-JS-001`, `AUDIT-JS-004`, `AUDIT-JS-005`, `AUDIT-JS-006`, `AUDIT-PERF-001`, `AUDIT-PERF-002` | CSS / JS / Outillage | Unifier le basculement `.mots` dans `@container`, purger les `8` sélecteurs morts et `nav.js:293-362`, aligner `<meta name="color-scheme">` et le plancher `14 px`, ajouter repli `100vh` et `container-type: normal` en `@media print` ; libellés sans JS sur `.tableau`, `syncOrphanDividers()` et normalisation `’` dans `coramdeo.js`/`nav.js`/`evangile.js` ; corriger les `934` `LogoEBC.avif` (`336×506`), dédupliquer les `60` logos (`1,89 Mo`) et recompresser `indexPanorama.jpeg`. |
| **5 — Dérivés, Éditorial & Licences (`11`)** | `AUDIT-ARCH-001`, `AUDIT-ARCH-002`, `AUDIT-ARCH-003`, `AUDIT-HTML-003`, `AUDIT-DATA-001`, `AUDIT-DATA-002`, `AUDIT-DATA-003`, `AUDIT-PDF-001`, `AUDIT-GIT-001`, `AUDIT-GIT-002`, `AUDIT-HYG-003` | Outillage → Prose | Régénérer `PrecisDicipulat.pdf`/`PlanEvangélisation.pdf` et `30` `Serie.pdf` (colonne `No` `0.065`), créer le gabarit `sermon-series`, poser `lang` sur `.mot-gr`/GTY/`.footer__sdg`/`2 - Mission/`, purger les `411` `—` hors péricopes et `?srsltid=`, aligner `TOTAL_PAGES=7180`, remonter les exclusions `.gitignore` à la racine, synchroniser les `2` `LICENSE` (inclure `.css`/`.js` sous MIT) et les `2` `SKILL.md`. |
