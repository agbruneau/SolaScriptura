# Audit technique exhaustif — `Evangile/` (`SolaScriptura`)

**Verdict global : `NO-GO`** (`5` constats **Haute** ouverts et `13/24` critères **`P0`** en `ÉCHEC`, dont `HYG-01`, `ARCH-03`, `ARCH-05`, `JS-02`, `A11Y-02`, `DATA-02`, `PDF-01`).

- **Régime appliqué** : Production (exhaustivité sans filtre, preuve réelle sur artefact exécuté, zéro contournement).
- **Base de vérification (`PROTO-06` / `PROTO-08`)** :
  - **Révision Git auditée** : `699bbee` (`699bbee67d18c3627a975a07112759afdd5ccb67`, branche `main`, `2026-12-17`).
  - **Dérive de base (`PROTO-08`)** : l'audit a démarré sur `d58b3d2` (`d58b3d235559176325b703b4ddedca273ac53fa6`). Le commit `699bbee` n'a modifié que `index.html` (`+8` lignes : ajout de `<details class="ev-details ev-hero-verse">` pour *Tite 2.11-14*). Toutes les vérifications touchées (`audit_html.py`, `audit_git.py`, Chrome 159 CDP, clone neuf `nav_evangile.py --dry-run` et `etude_livre.py verify` sur les 27 livres) ont été réexécutées sur `699bbee`.
  - **Hôte** : Windows `Microsoft Windows NT 10.0.26320.0`, PowerShell `5.1.26100.10270`, CPU `Intel(R) Core(TM) Ultra 9 275HX`, RAM `63,4 Go`, Git `2.56.1.windows.2` (`core.autocrlf=true` hérité de `C:/Program Files/Git/etc/gitconfig`).
  - **Outils disponibles** : Python `3.14.11` (`PyMuPDF`/`fitz 2.2`, `Pillow 13.0.0`, `reportlab 5.1.3`, `beautifulsoup4 4.15.0`, `pytest 9.2.0`, `jsonschema 4.26.0`), Node.js `v26.15.0`, Pandoc `3.15`, Google Chrome `159.0.8154.108` (CDP headless), Microsoft Edge `160.0.4443.21`, générateur externe `C:\Users\agbru\.gemini\config\skills\sermon-research\assets\generate.py`.
  - **Outils absents (`PROTO-02`)** : `ruff`, `mypy`, `eslint`, `htmlhint`, `stylelint`, `gitleaks`, `trufflehog`, `playwright`, `selenium`, Firefox, Safari.
- **Note de cadrage (articulation des deux référentiels)** :
  - **Méthode, protocole et structure** issus de `c:\Github\Fibonacci\AuditCriteria.md` : protocole `PROTO-01` à `PROTO-08`, tableau de bord par domaine et priorité (`P0`/`P1`/`P2`), légende (`Auto`/`Outiller`/`Manuel`/`Matériel` et `Critique`/`Haute`/`Moyenne`/`Mineure`), matrice des portes exécutées, matrice critère → statut → preuve, gabarit `AUDIT-<DOMAINE>-<NNN>`, clôture GO/NO-GO et critères transversaux transférables (`HYG-01`, `HYG-04`, `HYG-07`, `HYG-12`).
  - **Critères techniques** issus de `c:\Github\SolaScriptura\AuditCriteria.md` : `ARCH-01`, `ARCH-03..05`, `PY-01..08`, `HTML-01..06`, `CSS-01..06`, `JS-01..06`, `A11Y-01..04`, `PERF-01..03`, `DATA-01..03`, `PDF-01`, `GIT-01..04` appliqués au sous-répertoire `Evangile/` (`1 267` fichiers suivis, dont `1 229` fichiers canoniques sur `27` livres et `260` chapitres, `3` scripts Python, `27` specs `.portal.json`, `3` actifs dédiés) et à la couche partagée racine consommée par `Evangile/` (`7` fichiers : `assets/nav.css`, `assets/nav.js`, `index.html`, `README.md`, `.gitattributes`, `.gitignore`, `LICENSE`; soit `1 274` fichiers suivis dans le périmètre).
  - **Critères hors périmètre** : critères spécifiques à `Fibonacci` (`ENG-*`, `TST-*`, `CKP-*`, `ARC-*`, `DOC-*`, `HYG-02/03/05/06/08/09/10/11/13` — Go/Rust/C++/CUDA/WSL2/Colab/Docker/Atlas) et critères exclusifs à `CoramDeo/` (`ARCH-02` contrat `<main>` nu de `pages.py` sur `886` péricopes, `CoramDeo/tools/`, `CoramDeo/.claude/`, `Puritains.html`, `Serie.json`, `couverture.json`).
- **Ordre de lecture** : tableau de bord → protocole ([§ 0](#0-protocole-daudit)) → légende ([§ 1](#1-légende)) → portes exécutées ([§ 2](#2-matrice-des-portes-exécutées)) → matrice critère → statut → preuve ([§ 3](#3-matrice-critère--statut--preuve)) → registre des constats ([§ 4](#4-registre-exhaustif-des-constats)) → clôture ([§ 5](#5-clôture)).

---

### Tableau de bord

| Domaine | Préfixe | Critères | P0 | P1 | P2 | VALIDÉ | ÉCHEC | NON EXÉCUTÉ | Critique | Haute | Moyenne | Mineure | Constats |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hygiène transversale (`Fibonacci`) | `HYG` | 4 | 2 | 1 | 1 | 0 | 3 | 1 | 0 | 0 | 1 | 2 | 3 |
| Architecture et idempotence | `ARCH` | 4 | 3 | 1 | 0 | 1 | 3 | 0 | 0 | 1 | 2 | 0 | 3 |
| Code Python (`Evangile/.agents/`) | `PY` | 8 | 2 | 5 | 1 | 0 | 7 | 1 | 0 | 0 | 7 | 1 | 8 |
| HTML sémantique et liens | `HTML` | 6 | 4 | 2 | 0 | 5 | 1 | 0 | 0 | 0 | 1 | 1 | 2 |
| CSS, design system et impression | `CSS` | 6 | 1 | 5 | 0 | 1 | 4 | 1 | 0 | 0 | 3 | 2 | 5 |
| JavaScript et sécurité DOM | `JS` | 6 | 3 | 3 | 0 | 3 | 3 | 0 | 0 | 1 | 1 | 1 | 3 |
| Accessibilité WCAG 2.2 | `A11Y` | 4 | 3 | 1 | 0 | 1 | 3 | 0 | 0 | 1 | 1 | 1 | 3 |
| Performance Web et médias | `PERF` | 3 | 0 | 2 | 1 | 2 | 1 | 0 | 0 | 0 | 1 | 1 | 2 |
| Données, éditorial et PDF | `DATA` / `PDF` | 4 | 3 | 1 | 0 | 1 | 3 | 0 | 0 | 2 | 0 | 2 | 4 |
| Hygiène Git, licences et vérifiabilité | `GIT` | 4 | 3 | 1 | 0 | 1 | 3 | 0 | 0 | 0 | 2 | 1 | 3 |
| **Total** | | **49** | **24** | **22** | **3** | **15** | **31** | **3** | **0** | **5** | **19** | **12** | **36** |

**Synthèse des blocages (`NO-GO`)** : `13/24` critères **`P0`** en `ÉCHEC` (`11` `VALIDÉ`, `0` `NON EXÉCUTÉ`) et **`5` constats Haute** :
1. **`AUDIT-ARCH-003`** (`ARCH-05`) : `8` violations réelles passent `etude_livre.py verify` en `exit 0` (prouvé par mutation `PROTO-04`).
2. **`AUDIT-JS-001`** (`JS-02`) : injection `href="javascript:alert(1)"` via `localStorage['ss_last_read'].rel` non validé dans `assets/nav.js` (prouvé sous Chrome 159).
3. **`AUDIT-A11Y-002`** (`A11Y-02`) : fuite du focus clavier hors de `div#ss-jump-modal`, absence de sémantique `combobox` WAI-ARIA et `div#ss-prefs-pop` persistant après `focusout` (prouvé sous Chrome 159).
4. **`AUDIT-DATA-001`** (`DATA-02`) : `38/260` chapitres (`14,6 %`) tronqués à `3–7` entrées de versets au lieu du texte intégral NEG79 `1..V_max`.
5. **`AUDIT-PDF-001`** (`PDF-01`, `PY-07`) : `71/314` PDF ReportLab (`235` octets `\x00` dans `208` spans sur `11` livres) contiennent des glyphes `.notdef` absents de `CrimsonPro`.

**Faux positifs éliminés par contre-vérification** :
- `fetch(` dans `assets/nav.js` et `Evangile/assets/evangile.js` : commentaires d'en-tête ligne 3 (`Zero fetch()`), aucun appel réseau.
- `\u2014` dans `Evangile/.agents/skills/etude-livre/SKILL.md:130` : exemple documentaire énonçant l'interdiction.
- `13` écarts apparents de H1 dans `Plan-Serie-*.pdf` : conversions d'apostrophes droites en apostrophes typographiques `’` par Pandoc.
- `Marc 9` (`49` v., sans v. 44 et 46), `Marc 10` (`53` v.), `Actes 19` (`40` v.) et `Apocalypse 12` (`18` v.) : versification NEG79 authentique, aucune omission.
- `.html` signalé dans un premier scan regex de `nav.css` : sélecteur d'attribut `[href$="index.html"]`, pas une classe morte (`18` classes mortes réelles).
- `.ss-skip` hors écran après `.focus()` JS : artéfact synthétique; un vrai `Tab` CDP révèle `.ss-skip` à `top: 8.8px`.
- `<dialog class="ev-dialog">` filtre non réinitialisé immédiatement : l'événement `close` est asynchrone; vérifié réinitialisé (`""`, `0` masqué) après `close`.

---

## 0. Protocole d'audit

| ID | Règle | Statut | Trace d'application |
|---|---|---|---|
| **`PROTO-01`** | Preuve réelle sur artefact exécuté | Appliqué | Tous les critères `VALIDÉ` et `ÉCHEC` reposent sur sorties de commandes, scripts d'analyse DOM/PDF/CSS/Python et exécutions réelles Chrome 159 CDP (aucune validation sur simple lecture). |
| **`PROTO-02`** | Vérifié ≠ déduit | Appliqué | `3` critères marqués strictement `NON EXÉCUTÉ — prérequis : <outil>` (`HYG-12` `gitleaks`, `PY-08` `ruff, mypy`, `CSS-05` `Firefox, Safari`). |
| **`PROTO-03`** | Exhaustivité sans filtre | Appliqué | Tous les `36` constats consignés sans filtre, dont `12` `Mineure`, au gabarit exact de la [section 4](#4-registre-exhaustif-des-constats). |
| **`PROTO-04`** | Les gardes doivent pouvoir échouer | Appliqué | `15` mutations réelles exécutées sur copie isolée de `18 - Philémon` (`7` rejetées par `etude_livre.py verify`, `8` manquées → `AUDIT-ARCH-003`). |
| **`PROTO-05`** | `0 CU` / zéro effet de bord distant | Appliqué | Audit 100 % local, hors réseau externe (`0` requête sortante), `python -B`, zéro modification du dépôt hors `Evangile/Audit.md`. |
| **`PROTO-06`** | Preuves traçables | Appliqué | SHA (`699bbee`), hôte et versions consignés en en-tête; tous les scripts et rapports JSON archivés hors suivi dans `$env:TEMP\audit-evangile\`. |
| **`PROTO-07`** | Clone neuf | Appliqué | Clone local neuf dans `$env:TEMP\audit-evangile\clone` (`699bbee`, `core.autocrlf=true`) testé pour `git ls-files --eol`, `nav_evangile.py --dry-run`, `27/27` `etude_livre.py verify` et double passe d'idempotence. |
| **`PROTO-08`** | Dérive de base | Appliqué | `git diff --stat d58b3d2 699bbee` (`index.html`, `+8` lignes) détecté et toutes les suites impactées réexécutées sur `699bbee`. |

---

## 1. Légende

| Colonne | Valeurs |
|---|---|
| **P** (priorité) | **`P0`** bloque le GO · **`P1`** requis pour un audit complet · **`P2`** recommandé |
| **Mode** | **`Auto`** porte ou test existant · **`Outiller`** aucun garde automatique : vérification scriptée par l'auditeur (et proposition d'encodage) · **`Manuel`** revue humaine ligne par ligne · **`Matériel`** exige un outil ou environnement absent |

| Sévérité | Définition opérationnelle (`Fibonacci/AuditCriteria.md` adaptée à `SolaScriptura`) |
|---|---|
| **Critique** | Exécution arbitraire de code serveur/CLI, corruption généralisée de données ou perte irréversible lors d'une régénération, fuite de secret ou de source protégée sous droit d'auteur. |
| **Haute** | Contournement d'un invariant de sécurité (XSS DOM), corruption ou troncature persistée de contenu (versets bibliques omis, glyphes `.notdef` dans des PDF), blocage clavier/ARIA sur modale, angles morts majeurs d'un vérificateur qui reste vert sur violations graves. |
| **Moyenne** | Garde incomplet ou défaut d'idempotence (CRLF, `--book`), contraste sous WCAG AA dans un sous-flux, rupture d'impression `@media print` ou de saut d'ancre, erreur runtime/fuite temp Python, défaut de filtrage client, absence de tests ou de CI. |
| **Mineure** | Incohérence documentaire, commentaire inexact, code/paramètre mort, micro-défaut typographique ou d'alignement sans effet bloquant, hygiène de licences/pieds de page. |

---

## 2. Matrice des portes exécutées

Toutes les commandes Python ont été lancées avec `python -B` sous Windows PowerShell 5.1 sur la révision `699bbee` (sauf mention explicite d'une passe initiale sur `d58b3d2` suivie de sa réexécution sur `699bbee`).

| # | Porte / Suite | Contexte | Commande exécutée | Signal observé | Verdict |
|---|---|---|---|---|---|
| P1 | Navigation Evangile (dry-run) | Arbre de travail (`699bbee`) | `python -B Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py --evangile-dir Evangile --dry-run` | `314 HTML traites (27 portails, 27 sommaires, 260 chapitres), 0 modifies.` (`exit 0`) | **PASS** |
| P2 | Navigation Evangile (dry-run) | Clone neuf (`699bbee`) | `python -B clone/Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py --evangile-dir clone/Evangile --dry-run` | `314 HTML traites (27 portails, 27 sommaires, 260 chapitres), 0 modifies.` (`exit 0`) | **PASS** |
| P3 | Vérification des 27 livres | Arbre (`d58b3d2`) et Clone neuf (`699bbee`) | Boucle PowerShell `etude_livre.py verify --book <40..66> --book-dir <dir> --output ...` | `27/27` `exit 0`, `1 229` fichiers attendus, `0` erreur rapportée | **PASS** (garde incomplet : voir P5) |
| P4 | Idempotence batch (`extract-portals`, `build-portals`, `nav_evangile`, `render_leaves` ×2) | Clone neuf (`699bbee`) | Double passe complète dans `$env:TEMP\audit-evangile\clone` + `git diff` + inspection octets `\r\n` | `git diff` = `0` ligne, passe 1 == passe 2, **mais** tous les fichiers écrits sont en CRLF sur disque (`portal/leaf/spec crlf: True`) | **ÉCHEC** (LF violé) |
| P5 | Mutations témoins `PROTO-04` (`15` cas) | Copie isolée `18 - Philémon` + clone `699bbee` | `$env:TEMP\audit-evangile\audit_python_mutations.py` + `_check_lines.py` (ID dupliqué pur) | `7/15` violations rejetées; **`8/15` violations passent en `exit 0`** | **ÉCHEC** |
| P6 | Audit données, schémas, parité MD/HTML/Portails | Arbre (`699bbee`) | `$env:TEMP\audit-evangile\audit_data_arch.py` + `check_md_and_details.py` | `0/287` diff HTML/MD, `0/27` diff portail, `0` erreur schéma; **`38/260` chapitres tronqués** | **ÉCHEC** |
| P7 | Audit structurel et glyphes `314` PDF (`PyMuPDF 2.2`) | Arbre (`699bbee`) | `$env:TEMP\audit-evangile\audit_pdf.py` + `pdf_notdef_and_docs.py` | `314/314` structurellement valides (`5 291` pages, `59,9 Mo`); **`71/314` PDF avec `235` octets `\x00` (`208` spans `.notdef`)** | **ÉCHEC** |
| P8 | Audit HTML/liens/ancres/lang (`315` HTML) | Arbre (`699bbee`) | `$env:TEMP\audit-evangile\audit_html.py` | `0` lien brisé (casse stricte), `0` id/ancre brisé, `0` erreur HTML5; faux positifs/négatifs `_classify_italic_lang` | **ÉCHEC** (`HTML-06`) |
| P9 | Audit CSS, contrastes WCAG et `!important` | Arbre (`699bbee`) | `$env:TEMP\audit-evangile\audit_css_a11y.py` | Écran `100 %` AA; `PLAN_PDF_CSS` `th` `3,24:1`, `34` classes mortes (`18` + `16`), `39` `!important` écran | **ÉCHEC** |
| P10 | Audit runtime navigateur Chrome 159 CDP | Arbre (`699bbee`) | `node $env:TEMP\audit-evangile\audit_browser_cdp.mjs` + `audit_browser_targeted.mjs` | `0/126` reflow, `0` erreur console, `CLS 0,0013`, `INP 0,4–0,7 ms`; **XSS `javascript:`**, **fuite focus modale**, **3/3 ancres profondes ratées**, **print `<details>` tronqués**, **apostrophe `’` `0` résultat** | **ÉCHEC** |
| P11 | Audit Git, EOL, hygiène, licences, secrets | Arbre + Clone neuf (`699bbee`) | `$env:TEMP\audit-evangile\audit_git.py` | `959` `i/lf` + `315` `i/-text` propres; `959/959` texte en CRLF sur clone neuf, `.gitignore` minimal, `gitleaks` absent | **ÉCHEC** / partiel |

---

## 3. Matrice critère → statut → preuve

| ID | P | Mode | Statut | Constats | Preuve réelle (`699bbee`) |
|---|---|---|---|---|---|
| **`HYG-01`** | P0 | Outiller | **ÉCHEC** | `AUDIT-HYG-001` | `git ls-files --eol` : index sain (`959` `i/lf`, `315` `i/-text`, `0` BOM), mais `.gitattributes` omet `eol=lf` → `921` CRLF dans le worktree et `959/959` fichiers texte en CRLF sur clone neuf Windows (`core.autocrlf=true`). |
| **`HYG-04`** | P0 | Outiller | **ÉCHEC** | `AUDIT-HYG-002`, `AUDIT-PY-003` | Scan AST/regex sur les 3 scripts Python et 2 JS : `2` `# noqa: E402` (`etude_livre.py:39`, `render_leaves.py:27`) et `2` captures `except Exception` silencieuses (`etude_livre.py:179,278`); `0` `@ts-ignore`/`eslint-disable`. |
| **`HYG-07`** | P2 | Outiller | **ÉCHEC** | `AUDIT-HYG-003` | `report_git.json` : pas de `.agents/skills.json` racine, `0` BOM, `name:`/`description:` présents, mais `Evangile/.agents/skills/etude-livre/SKILL.md` commence par `---\r\n` (CRLF). |
| **`HYG-12`** | P1 | Outiller | **NON EXÉCUTÉ — prérequis : `gitleaks`** | — | `gitleaks` et `trufflehog` absents de l'hôte (`PROTO-02`). Balayage regex complémentaire sur `1 274` fichiers suivis et `git log -p` des scripts/actifs/racine : `0` secret détecté. |
| **`ARCH-01`** | P0 | Outiller | **VALIDÉ** | — | `report_data_arch.json` + `check_md_and_details.py` : `0/287` diff HTML (`render_leaves.py` + `nav_evangile.py`), `0/287` diff MD (`generate.py:generate_markdown`), `0/27` diff portail (`extract-portals` + `build-portals` + `nav`), `0/27` dérive de contenu `Plan-Serie-*.md` → `.pdf`. |
| **`ARCH-03`** | P0 | Auto + Outiller | **ÉCHEC** | `AUDIT-ARCH-001`, `AUDIT-HYG-001` | `nav_evangile.py --dry-run` (`0` modifié sur `314` HTML) et double passe clone `git diff` = `0` ligne, mais tous les fichiers écrits sur disque sont en CRLF (`0/15` appels Python avec `newline="\n"`), et `render_leaves.py --book 18` efface `SS:BAR`/`SS:CRUMB`/`SS:PAGER` (`render_leaves.py:1102`). |
| **`ARCH-04`** | P1 | Outiller + Manuel | **ÉCHEC** | `AUDIT-ARCH-002`, `AUDIT-PY-005` | `generate.py:valider()` externe produit `35` faux écarts de nom sans accent sur `5` livres (`Éphésiens` 7, `1 Timothée` 7, `2 Timothée` 5, `Philémon` 2, `Hébreux` 14); `etude_livre.py:487` ne gère pas l'absence de `pandoc` sans trace brute. |
| **`ARCH-05`** | P0 | Outiller | **ÉCHEC** | `AUDIT-ARCH-003` | `PROTO-04` (`15` mutations sur `18 - Philémon`) : `etude_livre.py verify` rejette `7` défauts mais renvoie `exit 0` sur `8` violations réelles (orphelin, PDF corrompu, lien feuille brisé, `id` dupliqué pur, mauvaise casse, JSON invalide, `"verses": []` vide même avec `--verses`, ancre MD brisée). |
| **`PY-01`** | P1 | Outiller + Manuel | **ÉCHEC** | `AUDIT-PY-001` | `render_leaves.py:229` (`re.sub(r"<i>([^<]*)</i>", ...)`) échoue sur `317` occurrences réelles `<i>...<b>...</b>...</i>` sans `lang` (`60` fichiers); parsing regex fragile dans `extract_portal_spec` (`etude_livre.py:1068-1384`) et `nav_evangile.py`. |
| **`PY-02`** | P0 | Outiller + Manuel | **ÉCHEC** | `AUDIT-PY-002` | `report_python_mutations.json` : `render_portal_html` injecte sans `html.escape()` `date_fr`, `header_verse`, `movements_heading`, `plan_card.heading`, `sermons_section.heading`, `conclusion.heading`, `gty_sermons`, `phrase`, `key_verse`, `rappel_short`; `render_leaves.py:h()` (`:217-229`) laisse passer `<script>` et `<img onerror>`. |
| **`PY-03`** | P1 | Outiller + Manuel | **ÉCHEC** | `AUDIT-PY-003` | Tests CLI réels : `nav_evangile.py` (`--evangile-dir` invalide) et `render_leaves.py` (`--book` invalide) sortent en `Traceback` brut (`etude_livre.py` sort proprement); `etude_livre.py:278` avale `except Exception` (dont `RateLimitError` 429) et `:179` fait `except Exception: pass`. |
| **`PY-04`** | P1 | Outiller | **ÉCHEC** | `AUDIT-PY-004` | Prouvé à l'exécution : `render_pdf_from_md` (`etude_livre.py:483-529`) fuit `plan-<stem>.css` et `plan-<stem>.html` dans `$env:TEMP`; `nav_evangile.py:395,498,509,620,627` produit `\r\r\n` sous Windows sur entrée CRLF; `0/15` écritures avec `newline="\n"` ou `os.replace`. |
| **`PY-05`** | P1 | Manuel + Outiller | **ÉCHEC** | `AUDIT-PY-005` | `etude_livre.py:487,516` : aucun `timeout` sur `subprocess.run`, `2` chemins Chrome/Edge Windows codés en dur (`:506-509`), et `pdf_path.unlink()` (`:515`) exécuté avant succès de Chrome. |
| **`PY-06`** | P1 | Manuel | **ÉCHEC** | `AUDIT-PY-006` | `etude_livre.py:181-185` : `HttpClient` ignore `Retry-After` sur `HTTP 429` (contredit `SKILL.md:122`); `cmd_lexicon` (`:445,449,459`) n'encode/valide pas `num`, contient `" Englishman's Concordance"` et écrit `clean_inline(raw)[:2000]` sur échec regex. |
| **`PY-07`** | P0 | Outiller | **ÉCHEC** | `AUDIT-PDF-001`, `AUDIT-PY-007` | `71/287` PDF de recherche ReportLab contiennent `235` octets `\x00` (`208` spans `.notdef` dans `CrimsonPro`); `generate.py` et `config/shared/pdf_utils.py` externes n'activent pas `rl_config.invariant = 1`. |
| **`PY-08`** | P2 | Outiller + Manuel | **NON EXÉCUTÉ — prérequis : `ruff, mypy`** | `AUDIT-PY-008` | `ruff` et `mypy` absents (`PROTO-02`). Contrôles exécutés hors linters : `0` test unitaire / `--selftest` sur `3 624` lignes, duplication multi-fichiers des tables/utilitaires, `insert_fn` non typé (`nav_evangile.py:314`). |
| **`HTML-01`** | P0 | Outiller | **VALIDÉ** | — | `report_html.json` + `report_browser_cdp.json` : `0` chargement externe sur `315` HTML, `3` CSS/JS, `0` requête sortante sous Chrome 159 en `file://`, `http://127.0.0.1` et `/SolaScriptura/`. |
| **`HTML-02`** | P0 | Outiller | **VALIDÉ** | — | `report_html.json` + `report_data_arch.json` : `0` lien relatif brisé (comparaison sensible à la casse) et `0` segment non percent-encodé sur `315` HTML et `31` Markdown. |
| **`HTML-03`** | P0 | Outiller | **VALIDÉ** | — | `report_html.json` : `0` `id` vide, `0` `id` dupliqué, `0` ancre interne ou inter-pages brisée sur les `315` HTML. |
| **`HTML-04`** | P0 | Outiller | **VALIDÉ** | `AUDIT-HTML-001` | `report_html.json` : `0` erreur `data-ss-root` ni marqueur `SS:*` sur `315/315` HTML. Asymétrie mineure hors pipeline relevée sur `index.html:14,17,1529`. |
| **`HTML-05`** | P1 | Outiller | **VALIDÉ** | — | `report_html.json` : `0` erreur HTML5 (`doctype`, `meta`, `title` unique, unique `<h1>`, `0` saut de niveau, `0` attribut dupliqué, `0` style inline, `0` imbrication invalide) sur `315` HTML. |
| **`HTML-06`** | P1 | Outiller | **ÉCHEC** | `AUDIT-HTML-002` | `0` lien `.md`, `0` lien non-HTTPS/hors liste blanche/sans `noopener`; mais `_classify_italic_lang()` (`render_leaves.py:60,93-102,172-229`) omet `317` `<i>...<b>...</b>...</i>` (`60` fichiers), omet `32` hébreux (`ā/ī/ū/ĕ/ś`, `â/ê/û`) et balise en `lang="el"` des termes français (`Assomption de Moïse` 4×, `avec`/`mais`/`foi`/`amour`/`Pourquoi?` 3×). |
| **`CSS-01`** | P1 | Outiller + Manuel | **ÉCHEC** | `AUDIT-CSS-001`, `AUDIT-CSS-002` | `report_css_a11y.json` : `18` classes mortes dans `nav.css`, `16` dans `evangile.css`, `39` `!important` écran (`16` + `23`), `container-type: inline-size` (`evangile.css:420-421`) appliqué au `<text class="renvoi">` du SVG d'`index.html`, commentaire erroné `evangile.css:6`. |
| **`CSS-02`** | P1 | Outiller | **ÉCHEC** | `AUDIT-CSS-003` | Chrome 159 CDP : `@media (prefers-contrast: more)` (`evangile.css:184-199`) exclut `sepia` (`#f5efe2` inchangé) et `light` (`#faf8f5` inchangé); `<meta name="color-scheme" content="dark">` statique sur `315` HTML. |
| **`CSS-03`** | P1 | Outiller | **ÉCHEC** | `AUDIT-CSS-004` | Anti-rivières validés (`start` à `390 px`, `justify` à `1280 px`), mais Chrome 159 mesure `.ev-toc__num` à `12,8 px` (`evangile.css:1844`) et `.ss-bar__kbd` à `10,6 px` (`nav.css:251`), sous le plancher `14 px` (`--ev-label-size`). |
| **`CSS-04`** | P0 | Outiller | **VALIDÉ** | — | Chrome 159 CDP : `0/126` débordement horizontal (`6` pages × `7` largeurs `320..1920 px` × `3` tailles `sm`/`md`/`lg`); repli carte `.ev-table` vérifié à `390 px` (`scrollWidth = 390`). |
| **`CSS-05`** | P1 | Outiller + Manuel | **NON EXÉCUTÉ — prérequis : `Firefox, Safari`** | — | Dégradation vérifiée sur Chromium 159 uniquement (natif + repli `IntersectionObserver` forcé); Firefox et Safari absents de l'hôte Windows (`PROTO-02`). |
| **`CSS-06`** | P1 | Outiller | **ÉCHEC** | `AUDIT-CSS-005` | Chrome 159 émulation `print` + `Page.printToPDF` (`32` pages) + PyMuPDF : `container-type: inline-size` jamais réinitialisé (`7` classes feuille, `.carte`, `3` classes accueil), `<details>` fermés tronquant les `48` versets de `Matthieu 5` et le tableau GTY, `break-inside: avoid` sur grandes cartes, `--ev-on-accent`/`--ev-focus` non redéfinis. |
| **`JS-01`** | P0 | Outiller | **VALIDÉ** | — | Chrome 159 JS désactivé à `390 px` (`home`, `portal_matthieu`, `leaf_matthieu_5`) : `scrollWidth = 390`, `.ss-bar__links` `display: flex`, `main` `opacity: 1`, `<h1>` visible. |
| **`JS-02`** | P0 | Outiller | **ÉCHEC** | `AUDIT-JS-001` | Chrome 159 CDP : `localStorage['ss_last_read'] = {"rel":"javascript:alert(1)","title":"Test Injection"}` injecte `href="javascript:alert(1)"` dans `.ss-resume__go` et `.ss-modal__resume a` sur `index.html` (`assets/nav.js:70-77,264,558`). |
| **`JS-03`** | P0 | Outiller | **VALIDÉ** | — | Chrome 159 CDP sur `http://127.0.0.1`, `/SolaScriptura/` et `file:///C:/Github/SolaScriptura/` avec `10 - Éphésiens` : `lastRead.rel` exact (`Evangile/10%20-%20%C3%89ph%C3%A9siens/index.html`) sur les `3` environnements, `0` erreur console. |
| **`JS-04`** | P1 | Outiller | **VALIDÉ** | — | `report_data_arch.json` + lecture `assets/nav.js:365-496` : `41/41` entrées `CATALOG` (`3` sections + `8` Vision/Mission + `3` AT + `27` NT) résolues sensiblement à la casse, compteurs de chapitres et onglets exacts. |
| **`JS-05`** | P1 | Outiller | **ÉCHEC** | `AUDIT-PERF-001`, `AUDIT-JS-002` | Auto-masquage, réapparition `focusin`, `:target-current` et repli `IntersectionObserver` validés, mais `3/3` chargements directs `#hash` atterrissent hors viewport (`5 322–12 308 px`); paramètre mort `targetSelector` (`evangile.js:134`). |
| **`JS-06`** | P1 | Outiller | **ÉCHEC** | `AUDIT-JS-003` | Chrome 159 CDP : `"l’Église"` (`U+2019`) donne `0` résultat contre `10` pour `"l'Église"` (`0` vs `10` pour `"l’Évangile"` sur `Matthieu`); `syncOrphanDividers()` laisse `2` `.divider` consécutifs (`idx 0`, `idx 4`) et `1` sous `.pole-tete` (`idx 5`) sur `evangile` + `"jude"`. |
| **`A11Y-01`** | P0 | Outiller | **ÉCHEC** | `AUDIT-A11Y-001` | Calcul WCAG (`report_css_a11y.json`) : thèmes écran `100 %` conformes AA (`min --ev-ink` `13,99`/`11,07`/`12,85`, `--ev-ink-muted` `6,06`/`5,33`/`5,50`, `--ev-accent` `5,75`/`4,59`/`4,89`, `--ev-focus` `11,33`/`6,38`/`7,17`), mais `PLAN_PDF_CSS` `th` (`#B8862B` sur `#fff`) = **`3,24:1 < 4,5:1`** (`etude_livre.py:477`), commentaire `evangile.css:27` surévalué, et jetons print incohérents. |
| **`A11Y-02`** | P0 | Outiller | **ÉCHEC** | `AUDIT-A11Y-002` | Chrome 159 CDP : sur `div#ss-jump-modal` (`assets/nav.js:475-544`), `Tab` sur le dernier lien fuit vers `<body class="ev-portal">`, `bgInert: false`, `inputRole`/`ariaControls`/`ariaActiveDescendant: null`, `activeItemHasId: false`; `div#ss-prefs-pop` (`:165-215`) reste ouvert sur `focusout`. `<dialog class="ev-dialog">` natif conforme. |
| **`A11Y-03`** | P0 | Outiller | **VALIDÉ** | — | Chrome 159 CDP (`report_browser_targeted.json`) : vrai `Tab` révèle `.ss-skip` à `top: 8.8px`, `#contenu` (`tabindex="-1"`) reçoit le focus; `0` contrôle sans nom, `0` référence ARIA brisée, `0` landmark ambigu. |
| **`A11Y-04`** | P1 | Outiller | **ÉCHEC** | `AUDIT-A11Y-003` | `aria-live="polite"` actif et `0` cible `< 24 px` (WCAG 2.5.8 AA OK), mais cibles sous `44 px` (`.livre__titre-lien` `27 px`, `.maitre h3 a` `32–41 px`, `.logos a` `40 px`, `.mouvements__lien` `32–38 px`, `.s-titre a` `35 px`) et `nav.css:1693-1709` omet `.ss-prefs__btn` (`:338`) et `.ss-pager__extra a` (`:716`). |
| **`PERF-01`** | P1 | Outiller | **VALIDÉ** | `AUDIT-PERF-002` | Dimensions `width`/`height` exactes sur `100 %` des `<img>`/`<source>`, `fetchpriority="high"` et `loading="lazy"` conformes. Constat mineur sur le repli JPEG de `3,10 Mo`. |
| **`PERF-02`** | P1 | Outiller | **ÉCHEC** | `AUDIT-PERF-001` | CLS initial `0,0013`, mais `3/3` chargements directs sur ancre profonde échouent sous Chrome 159 (`#livre-27` `targetTop=5 322 px`, `#sermon-28` `12 308 px`, `#reflexion` `7 520 px`, `inViewport: false`) à cause de `content-visibility: auto`. |
| **`PERF-03`** | P2 | Outiller | **VALIDÉ** | — | Chrome 159 CDP : latence événement `input` mesurée à `0,7 ms` sur `index.html` (`70` fiches) et `0,4 ms` sur `01 - Matthieu/index.html` (`28` sermons). |
| **`DATA-01`** | P0 | Outiller | **VALIDÉ** | — | `report_data_arch.json` : `287` recherches JSON + `27` `.portal.json` + `portal_spec.exemple.json` sans BOM ni erreur de schéma; `portal_spec.exemple.json` == `17-Tite.portal.json` octet pour octet. |
| **`DATA-02`** | P0 | Outiller | **ÉCHEC** | `AUDIT-DATA-001`, `AUDIT-DATA-002` | Inventaire exact (`1 229` fichiers canoniques = `4×N+7`, `260` chapitres) et compteurs cohérents, mais **`38/260` chapitres** (`1 Cor` 16, `2 Cor` 13, `Gal` 6, `1 Thess` 1–3) n'ont que `3–7` entrées de versets, et dérives documentaires dans `Evangile/README.md:11` et `SKILL.md:77-80,96`. |
| **`DATA-03`** | P1 | Outiller | **ÉCHEC** | `AUDIT-DATA-003`, `AUDIT-GIT-002` | `0` `\u2014` dans les `1 229` fichiers, `0` ligature `œ` manquante, `1 848` URL GTY valides; mais coquilles mixtes grec/latin dans `20 - Jacques/Sommaire` (`Kύριος`, `antitasσεtai`), `5` codes GTY absents de `gty-index.json`, `18` codes Apocalypse sous 2 formes d'URL, et `0/314` HTML Evangile avec `.footer__ia`. |
| **`PDF-01`** | P0 | Outiller | **ÉCHEC** | `AUDIT-PDF-001` | `PyMuPDF 2.2` sur `314/314` PDF (`5 291` pages, `59,9 Mo`) : `0` corruption structurelle/débordement/XML brut/`?`, mais **`71/314` PDF ReportLab** (`235` octets `\x00` dans `208` spans sur `11` livres) renferment des `.notdef` dans `CrimsonPro`. |
| **`GIT-01`** | P0 | Outiller | **VALIDÉ** | — | `git ls-files --eol` (`report_git.json`) : `959` `i/lf` et `315` `i/-text` (`0` binaire indexé en texte, `0` `i/crlf`/`i/mixed`). Le volet `eol=lf` clone neuf est traité en `HYG-01`. |
| **`GIT-02`** | P0 | Outiller | **ÉCHEC** | `AUDIT-GIT-001` | `0` artefact interdit suivi dans l'index (`__pycache__` ignoré), mais `.gitignore` racine n'a que `3` motifs et `Evangile/` n'a aucun `.gitignore` (non protégé contre `* - Copie*`, `*_temp.json`, `ruvector.db`, `.env`, sources protégées). |
| **`GIT-03`** | P1 | Manuel + Outiller | **ÉCHEC** | `AUDIT-GIT-002` | `LICENSE:27` et `README.md:95` omettent `assets/` et `Evangile/assets/` de la licence MIT; `0/314` pages HTML d'`Evangile/` incluent un lien `LICENSE` ou la mention `.footer__ia`. |
| **`GIT-04`** | P0 | Auto + Outiller | **ÉCHEC** | `AUDIT-GIT-003` | Portes existantes vertes (`nav_evangile --dry-run` et `27/27` `etude_livre verify` sur worktree et clone neuf `699bbee`), mais aucun script maître racine ni workflow CI distant couvrant les `27` livres et les angles morts `ARCH-05`. |

---

## 4. Registre exhaustif des constats

Les `36` constats (`0` Critique, `5` Haute, `19` Moyenne, `12` Mineure) suivent le gabarit normatif de `Fibonacci/AuditCriteria.md` § 11.3.

### 4.1 Hygiène transversale (`HYG`)

```text
ID          AUDIT-HYG-001
Sévérité    Moyenne
Critère     HYG-01, ARCH-03
Lieu        .gitattributes:1-13 ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:255-1565 ; Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py:627 ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:995
Preuve      git ls-files --eol sur le clone neuf ($env:TEMP\audit-evangile\clone, 699bbee, core.autocrlf=true) : index 959 i/lf + 315 i/-text, mais worktree 959 w/crlf (921 w/crlf dans l'arbre principal). Après double passe extract-portals / build-portals / render_leaves.py sur clone : portal crlf=True, leaf crlf=True, spec crlf=True (0/15 write_text passent newline="\n").
Cause       .gitattributes racine ne déclare que 9 règles binary et aucune règle * text=auto eol=lf (ou par extension .py/.html/.json/.md/.css/.js), et les 3 scripts Python appellent Path.write_text(..., encoding="utf-8") sans newline="\n" (utilisant os.linesep=\r\n sous Windows).
Remède      Types/Lint/CI — Ajouter *.py/*.html/*.css/*.js/*.json/*.md text eol=lf dans .gitattributes racine, passer newline="\n" sur toutes les écritures Python et ajouter un contrôle CI clone neuf rejetant tout \r dans les fichiers texte.
Statut      Ouvert
```

```text
ID          AUDIT-HYG-002
Sévérité    Mineure
Critère     HYG-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:39 ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:27
Preuve      Scan AST/regex (report_python_mutations.json) : deux directives `# noqa: E402` sur `import nav_evangile  # noqa: E402` suivant `sys.path.insert(0, str(Path(__file__).resolve().parent))`.
Cause       Les scripts d'Evangile ne sont pas structurés en paquet importable et contournent l'ordre d'import PEP 8 via une mutation de sys.path puis une suppression de lint.
Remède      Architecture/API — Structurer `scripts/` en module interne propre (ou lancer via `python -m` / import relatif avec garde `__package__`) et supprimer les deux `# noqa: E402`.
Statut      Ouvert
```

```text
ID          AUDIT-HYG-003
Sévérité    Mineure
Critère     HYG-07
Lieu        Evangile/.agents/skills/etude-livre/SKILL.md:1
Preuve      audit_git.py (report_git.json -> hyg07_skill) : `starts_with_lf_frontmatter: false`, `starts_with_crlf_frontmatter: true`, `has_crlf: true`, `has_bom: false`.
Cause       Conséquence directe de l'absence de `*.md text eol=lf` dans `.gitattributes` sous `core.autocrlf=true` (AUDIT-HYG-001).
Remède      Types/Lint/CI — Épingler `*.md text eol=lf` dans `.gitattributes` et vérifier dans la suite de contrôle que tout `SKILL.md` débute par `---\n` à l'octet 0 sans BOM ni CR.
Statut      Ouvert
```

### 4.2 Architecture et idempotence (`ARCH`)

```text
ID          AUDIT-ARCH-001
Sévérité    Moyenne
Critère     ARCH-03
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:1102
Preuve      Exécution réelle sur copie isolée de 18 - Philémon (_prove_book18.py) : `python -B render_leaves.py --evangile-dir <tmp> --book 18` retourne exit 0 (`2 feuilles rendues ... 2 écrites`), mais les marqueurs passent de `{'SS:BAR:START': True, 'SS:CRUMB:START': True, 'SS:PAGER:START': True}` avant appel à tous `False` après appel.
Cause       La garde `if with_nav and not dry_run and not target_ident:` à la ligne 1102 désactive silencieusement `nav_evangile.process_evangile()` dès que `--book` est fourni, alors que le rendu initial écrit des feuilles sans barre globale, fil d'Ariane ni pagination.
Remède      Architecture/API — Permettre à `nav_evangile` de traiter un livre ciblé (ou injecter directement les blocs `SS:*` lors du rendu d'une feuille) afin que `--book <X>` soit strictement idempotent, et couvrir par test de non-régression.
Statut      Ouvert
```

```text
ID          AUDIT-ARCH-002
Sévérité    Moyenne
Critère     ARCH-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:487 ; C:\Users\agbru\.gemini\config\skills\sermon-research\assets\generate.py
Preuve      1) audit_data_arch.py : `generate.py:valider()` sur les 287 JSON signale `35` erreurs de nom de fichier attendues avec accents (`Éphésiens` 7, `1 Timothée` 7, `2 Timothée` 5, `Philémon` 2, `Hébreux` 14) et `0` erreur de contenu. 2) Revue de `etude_livre.py:487` : `subprocess.run(["pandoc", ...], check=True)` sans `shutil.which("pandoc")` ni capture de `FileNotFoundError` produit une trace Python brute si `pandoc` est absent.
Cause       Divergence de convention de slugs entre le dépôt (sans accents sur disque) et le script externe non versionné `generate.py` (accents conservés), et absence de pré-vérification des binaires externes avant exécution.
Remède      Architecture/API — Documenter/supporter un paramètre `--ascii-slug` dans `generate.py` (ou un adaptateur dédié dans `etude_livre.py`), vérifier `shutil.which("pandoc")` en amont avec message explicite sur `stderr` et code de sortie non nul.
Statut      Ouvert
```

```text
ID          AUDIT-ARCH-003
Sévérité    Haute
Critère     ARCH-05, PROTO-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:1475-1565
Preuve      15 mutations réelles exécutées sur copie isolée de `18 - Philémon` et sur clone `699bbee` (`audit_python_mutations.py` + `_check_lines.py`). `etude_livre.py verify` rejette `7` mutations (`01`–`07`), mais renvoie **`exit 0` (`errors_count: 0, passed: true`)** sur **`8` violations réelles** : `08` fichier orphelin ajouté, `09` PDF remplacé par `NOT A REAL PDF`, `10` lien brisé dans une feuille HTML, `11` `id="sermon-1"` dupliqué pur dans `index.html`, `12` lien en mauvaise casse sous Windows, `13` JSON syntaxiquement invalide (sans `--verses`), `14` `"verses": []` vide même avec `--verses`, `15` ancre `#...` brisée dans `Plan-Serie-*.md`. Par ailleurs, `index.html` et `README.md` racine n'ont aucun vérificateur dédié.
Cause       `cmd_verify` n'inspecte que la liste attendue (pas les extras), ne vérifie que `st_size > 0` sur les PDF, ne scanne pas les feuilles HTML, stocke les `id` dans un `set` (masquant les doublons), s'appuie sur `Path.exists()` insensible à la casse sous Windows, ne parse les JSON que sous `--verses` sans vérifier la couverture `1..V_max`, et jette le `#fragment` des liens Markdown (ligne 1550).
Remède      Tests comportementaux / CI — Étendre `etude_livre.py verify` pour couvrir les 8 angles morts (comparaison sensible à la casse via `os.listdir`, unicité des `id`, parsing JSON + continuité `1..V_max`, en-tête `%PDF-`/`%%EOF`/`.notdef`, feuilles HTML, ancres Markdown, détection d'orphelins) et ajouter une suite de tests de mutation `PROTO-04` prouvant que chaque garde échoue sur sa violation témoin.
Statut      Ouvert
```

### 4.3 Code Python (`PY`)

```text
ID          AUDIT-PY-001
Sévérité    Moyenne
Critère     PY-01
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:229 ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:1068-1384 ; Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py:314-620
Preuve      1) `render_leaves.py:229` utilise `re.sub(r"<i>([^<]*)</i>", _tag_i, text)` : le scan des `315` HTML prouve `317` occurrences réelles de `<i>...<b>...</b>...</i>` sans attribut `lang` (réparties sur `60` fichiers) ignorées par la regex. 2) `extract_portal_spec` (`etude_livre.py:1068-1384`) extrait toute la structure des 27 portails par regex sur balises imbriquées (`<div`, `<section`, `<p>`), vulnérable à tout réordonnancement d'attributs ou balise interne.
Cause       Parsing de HTML structuré via des expressions régulières non récursives au lieu d'un analyseur DOM (`html.parser` / BeautifulSoup).
Remède      Architecture/API — Remplacer `r"<i>([^<]*)</i>"` par un parseur léger tolérant `<b>` imbriqué (ou `html.parser`) dans `render_leaves.py`, et migrer `extract_portal_spec` vers `html.parser` (stdlib) avec tests de round-trip.
Statut      Ouvert
```

```text
ID          AUDIT-PY-002
Sévérité    Moyenne
Critère     PY-02
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:654-970 ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:217-229
Preuve      Tests exécutés (`report_python_mutations.json -> escaping_and_io`) : 1) `render_portal_html()` injecte sans `html.escape()` les champs texte brut `date_fr`, `header_verse`, `movements_heading`, `plan_card.heading`, `sermons_section.heading`, `conclusion.heading`, `gty_sermons` (`code`, `title`, `ref`), `phrase`, `key_verse`, `rappel_short` (`portal_unescaped_*: true`). 2) `render_leaves.py:h('<script>alert(1)</script>')` renvoie `'<script>alert(1)</script>'` et `h('<img src=x onerror=alert(1)>')` renvoie `'<img src=x onerror=alert(1)>'` intacts.
Cause       `render_portal_html` suppose des entrées déjà sûres sans distinguer champs `*_html` et texte brut; `h()` n'échappe que les `&` nus (`re.sub(r"&(?!#?\w+;)", "&amp;", ...)`) au lieu d'échapper tout HTML puis de ne réautoriser qu'une liste blanche stricte (`<i>`, `<b>`).
Remède      Architecture/API — Appliquer `html.escape()` sur tous les champs non-`*_html` dans `render_portal_html`, et dans `render_leaves.py:h()` échapper d'abord `<`, `>`, `&` avant de ne restaurer que les balises équilibrées de la liste blanche (`<i>`, `<b>`), avec tests unitaires d'injection.
Statut      Ouvert
```

```text
ID          AUDIT-PY-003
Sévérité    Moyenne
Critère     PY-03, HYG-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py:781 ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:1152 ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:179,278
Preuve      Tests CLI réels (`report_python_mutations.json -> cli_edge_cases`) : `nav_evangile.py --evangile-dir <inexistant>` et `render_leaves.py --book Inexistant` émettent un `Traceback` Python brut (`has_traceback: true`, `returncode: 1`). Revue + AST : `etude_livre.py:179` contient `except Exception: pass` dans `HttpClient`, et `etude_livre.py:278` intercepte `except Exception:` (qui avale aussi `RateLimitError` HTTP 429) avec un simple `continue` en mode `collect`.
Cause       Absence de gestionnaire d'erreurs CLI de haut niveau dans `nav_evangile.py` et `render_leaves.py`, et captures `except Exception` trop larges dans `etude_livre.py` masquant les erreurs de débit et d'E/S.
Remède      Architecture/API — Encapsuler `main()` dans `nav_evangile.py` et `render_leaves.py` (message clair sur `stderr`, code `1` sans traceback), restreindre les `except` aux exceptions ciblées (`OSError`, `urllib.error.URLError`) et laisser `RateLimitError` interrompre ou journaliser explicitement `cmd_collect`.
Statut      Ouvert
```

```text
ID          AUDIT-PY-004
Sévérité    Moyenne
Critère     PY-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:483-529 ; Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py:395,498,509,620,627
Preuve      Prouvé à l'exécution (`report_python_mutations.json -> escaping_and_io`) : 1) Un appel réel à `render_pdf_from_md()` réussit mais laisse `plan-<stem>.css` et `plan-<stem>.html` dans `$env:TEMP` (`render_pdf_leaks_css_tmp: true`, `render_pdf_leaks_html_tmp: true`). 2) `nav_evangile.py` : sur entrée CRLF transmise à `inject_portal_html()`/`inject_leaf_html()`, le retour converti en `\r\n` puis passé à `Path.write_text()` (sans `newline=""`) produit des doubles CR `\r\r\n` (`nav_write_crlf_double_cr_bug: true`); en mode lot, `read_text()` normalise déjà `\r\n` en `\n`, rendant `crlf = "\r\n" in html_text` (lignes 395 et 509) toujours faux (code mort). 3) `0/15` écritures dans les 3 scripts utilisent `newline="\n"` ou écriture atomique (`tmp` + `os.replace`).
Cause       Noms de fichiers temporaires fixes sans `tempfile.TemporaryDirectory()`, double traduction des fins de ligne sous Windows (`replace("\n", "\r\n")` + traduction `os.linesep` de `write_text`), et écriture directe non atomique.
Remède      Architecture/API — Exécuter `render_pdf_from_md` dans `with tempfile.TemporaryDirectory():`, supprimer la branche CRLF morte de `nav_evangile.py` et centraliser une fonction `atomic_write_text(path, text)` écrivant en UTF-8 `newline="\n"` via fichier temporaire adjacent + `os.replace`.
Statut      Ouvert
```

```text
ID          AUDIT-PY-005
Sévérité    Moyenne
Critère     PY-05, ARCH-04
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:487,506-509,515-516
Preuve      Inspection de `render_pdf_from_md` (`etude_livre.py:483-529`) et AST `subprocess_calls` (`report_python_mutations.json`) : les deux appels `subprocess.run` (lignes 487 et 516) omettent `timeout`; `chrome_candidates` (lignes 506-509) ne liste que 2 chemins absolus `C:\Program Files...` Windows; ligne 515 appelle `pdf_path.unlink()` avant le lancement de Chrome/Edge.
Cause       Hypothèse monoplateforme Windows sans délai maximal et suppression destructive avant vérification du rendu de remplacement.
Remède      Architecture/API — Ajouter `timeout=120` aux appels `subprocess.run`, résoudre le navigateur par variable d'environnement (`CHROME_BIN`) + `shutil.which` (`chrome`, `chromium`, `google-chrome`, `msedge`) + chemins macOS/Linux/Windows, et générer le PDF dans un fichier temporaire avant `os.replace(tmp_pdf, pdf_path)`.
Statut      Ouvert
```

```text
ID          AUDIT-PY-006
Sévérité    Moyenne
Critère     PY-06
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:181-185,445,449,459 ; Evangile/.agents/skills/etude-livre/SKILL.md:122
Preuve      Lecture croisée de `etude_livre.py` et `SKILL.md:122` : 1) Sur `exc.code == 429` (ligne 181), `HttpClient` lève immédiatement `RateLimitError` sans lire l'en-tête `Retry-After` (alors que `SKILL.md:122` affirme le respect des délais sur 429). 2) `cmd_lexicon` (ligne 445) interpole `num` brut dans `https://biblehub.com/{lang}/{num}.htm` sans validation ni `urllib.parse.quote`. 3) Ligne 449 contient un espace parasite `" Englishman's Concordance"`. 4) Ligne 459 écrit silencieusement `clean_inline(raw)[:2000]` (bruit HTML entier) dans le JSON si la regex Thayer/BDB échoue.
Cause       Absence de validation stricte des entrées et du contenu HTTP 200 attendu lors du scraping.
Remède      Architecture/API — Lire et honorer `Retry-After` (borné) dans `HttpClient`, valider `num` par `^\d+$`, corriger la regex ligne 449 et lever une erreur explicite (ou marquer `status: "parse_failed"`) au lieu d'enregistrer `clean_inline(raw)[:2000]`.
Statut      Ouvert
```

```text
ID          AUDIT-PY-007
Sévérité    Mineure
Critère     PY-07
Lieu        C:\Users\agbru\.gemini\config\skills\sermon-research\assets\generate.py ; C:\Users\agbru\.gemini\config\shared\pdf_utils.py
Preuve      Inspection des deux fichiers externes invoqués pour les 287 PDF de recherche d'`Evangile/` : aucune occurrence de `rl_config.invariant = 1` (chaque régénération embarque un horodatage `/CreationDate`/`/ModDate` et un `/ID` PDF variable).
Cause       L'option d'invariance ReportLab n'est activée que dans certains scripts de `CoramDeo/`, pas dans le skill externe `sermon-research`.
Remède      Architecture/API — Définir `from reportlab import rl_config; rl_config.invariant = 1` dans `generate.py` et `shared/pdf_utils.py`, et vérifier par double génération SHA-256 identique.
Statut      Ouvert
```

```text
ID          AUDIT-PY-008
Sévérité    Moyenne
Critère     PY-08
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py ; Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py:314 ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py ; assets/nav.js:389-417
Preuve      1) `0` fichier de test unitaire et `0` option `--selftest` sur les `3 624` lignes Python (`1 691` + `781` + `1 152`). 2) Tables canoniques et utilitaires dupliqués sur plusieurs fichiers : `BOOKS_TABLE`/`NT_BOOKS` (`etude_livre.py`, `nav_evangile.py`, `assets/nav.js`), `PLURIEL_DE`/`preposition_de`, `_write_text_retry`, `sermon_code`, `RESEARCH_SECTIONS`/`NAV_SECTIONS`. 3) `nav_evangile.py:314` laisse le paramètre `insert_fn` sans annotation de type (`Callable[[str, str], str]`). Note : `ruff` et `mypy` ne sont pas installés sur l'hôte (`NON EXÉCUTÉ`).
Cause       Croissance incrémentale de trois scripts autonomes sans module commun ni harnais de tests unitaires automatisé.
Remède      Tests comportementaux / Types/Lint/CI — Factoriser un module partagé `evangile_common.py` (table des 27 livres, `preposition_de`, `atomic_write_text`), typer `insert_fn`, ajouter des tests `pytest` (couvrant livres à 1 chapitre, `extract_portal_spec`/`render_portal_html`, échappement et mutations) et activer `ruff` + `mypy` en CI.
Statut      Ouvert
```

### 4.4 HTML sémantique et liens (`HTML`)

```text
ID          AUDIT-HTML-001
Sévérité    Mineure
Critère     HTML-04
Lieu        index.html:14,17,1529
Preuve      Inspection de `index.html` (`699bbee`) : `<link rel="stylesheet" href="Evangile/assets/evangile.css">` (ligne 14), `<a class="ss-skip" href="#contenu">` (ligne 17) et `<script src="Evangile/assets/evangile.js" defer></script>` (ligne 1529) se trouvent hors des marqueurs `<!-- SS:HEAD -->`, `<!-- SS:BAR -->` et `<!-- SS:SCRIPT -->`, contrairement aux 314 pages générées d'`Evangile/`.
Cause       `index.html` est maintenu manuellement hors du pipeline `nav_evangile.py`.
Remède      Architecture/API — Aligner le placement des blocs `SS:HEAD`/`SS:BAR`/`SS:SCRIPT` dans `index.html` (ou l'inclure dans un vérificateur de contrat de marqueurs à la racine).
Statut      Ouvert
```

```text
ID          AUDIT-HTML-002
Sévérité    Moyenne
Critère     HTML-06, PY-01
Lieu        Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:60,93-102,172-229
Preuve      Scan complet des 315 HTML (`report_html.json -> html06_italic_lang_summary` + `_verify_8pts.py`) : 1) `317` occurrences de `<i>...<b>...</b>...</i>` sans attribut `lang` (sur `60` fichiers) échappent totalement au balisage `lang` (regex ligne 229). 2) `32` translittérations hébraïques avec macrons/diacritiques (`ā`, `ī`, `ū`, `ĕ`, `ś`, ou `â`/`ê`/`û` captés par `_FRENCH_ACCENTS_RE`) ne reçoivent pas `lang="he"`. 3) Faux positifs `lang="el"` sur des mots/locutions françaises : `Assomption de Moïse` (`4×`, `ï` absent de `_FRENCH_ACCENTS_RE`), `avec` (`3×`), `mais` (`3×`), `foi` (`3×`), `amour` (`3×`), `Pourquoi?` (`3×`), `Qui?` (`3×`), `Comment?` (`3×`), `joie` (`2×`), `quand` (`2×`).
Cause       Heuristique lexicale incomplète (`ï` absent de `_FRENCH_ACCENTS_RE`, `ā/ī/ū/ĕ/ś` absents de `_SEMITIC_CHARS_RE`, liste fermée `_FRENCH_WORDS_RE` ignorée pour les mots uniques courts sans espace, et regex `<i>([^<]*)</i>` aveugle aux sous-balises).
Remède      Architecture/API + Tests comportementaux — Compléter `_SEMITIC_CHARS_RE` et `_FRENCH_ACCENTS_RE`, n'appliquer le repli `lang="el"` sur mots uniques ASCII que lorsque `greek_context=True` ou sur vocabulaire grec avéré, gérer `<b>` imbriqué, et ajouter un jeu de tests de régression sur ces cas réels.
Statut      Ouvert
```

### 4.5 CSS, design system et impression (`CSS`)

```text
ID          AUDIT-CSS-001
Sévérité    Moyenne
Critère     CSS-01
Lieu        assets/nav.css:50-806 ; Evangile/assets/evangile.css:420-421
Preuve      1) `report_css_a11y.json -> dead_selectors` (vérifié contre les 1 242 HTML du dépôt) : `18` classes orphelines dans `assets/nav.css` (`barre`, `barre__in`, `barre__puces`, `critique`, `grain`, `grille__marge--collante`, `mot__champ`, `nav`, `nav__brand`, `nav__links`, `nav__logo`, `nav__progress`, `progress`, `reveal`, `scrollcue`, `show`, `verset`, `vignette`) et `16` dans `Evangile/assets/evangile.css` (`acces__link`, `barre`, `critique`, `ev-badge`, `ev-kicker`, `evitement`, `grain`, `mot__champ`, `nav`, `ornement`, `rappel__link`, `reveal`, `scrollcue`, `sommaire__link`, `verset`, `vignette`). 2) `39` occurrences de `!important` en contexte écran (`16` dans `nav.css`, `23` dans `evangile.css`). 3) Sous Chrome 159 (`report_browser_cdp.json`), `evangile.css:420-421` (`body:is(...) :is(..., .renvoi, ...) { container-type: inline-size; }`) s'applique involontairement à l'élément SVG `<text class="renvoi">` du diagramme Trinité dans `index.html`.
Cause       Règles pré-migration MWG conservées sans purge et sélecteur de classe générique `.renvoi` non restreint aux boîtes HTML (hors `<svg>`).
Remède      Types/Lint/CI — Purger les 34 classes orphelines, restreindre `.renvoi` à `:not(svg *)` (ou `article.renvoi, div.renvoi, aside.renvoi`), organiser la cascade avec `@layer` pour éliminer les `!important` écran non utilitaires, et ajouter un contrôle automatique de sélecteurs morts.
Statut      Ouvert
```

```text
ID          AUDIT-CSS-002
Sévérité    Mineure
Critère     CSS-01
Lieu        Evangile/assets/evangile.css:6 ; CoramDeo/1 - Vision/1 - Bibliologie/index.html:13
Preuve      `evangile.css:6` affirme `Charge APRES assets/nav.css : zero impact sur CoramDeo/ (924 pages).`, alors que les pages `CoramDeo/` chargent explicitement `Evangile/assets/evangile.css` (ex. `CoramDeo/1 - Vision/1 - Bibliologie/index.html:13`) et que `evangile.css:4007` cible explicitement `.cd-treatise`, `.cd-intro` et `.cd-pericope`.
Cause       Commentaire d'en-tête non mis à jour lors de l'unification MWG des deux pôles.
Remède      Prose — Corriger le commentaire d'en-tête de `Evangile/assets/evangile.css:6` pour documenter l'empilement réel `nav.css -> evangile.css -> coramdeo.css`.
Statut      Ouvert
```

```text
ID          AUDIT-CSS-003
Sévérité    Moyenne
Critère     CSS-02
Lieu        Evangile/assets/evangile.css:184-199 ; index.html:9 ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:871 ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:927
Preuve      Chrome 159 CDP (`report_browser_cdp.json -> a11y03_skip_and_contrast_modes`) : avec `prefers-contrast: more` émulé, le thème sombre passe bien à `#000000`/`#ffffff`, mais `sepia` reste à `#f5efe2`/`#1f1710` et `light` reste à `#faf8f5`/`#161310` (aucun renforcement). En outre, `<meta name="color-scheme" content="dark">` reste statique sur les `315` HTML alors que `sepia` et `light` basculent CSS `color-scheme: light`.
Cause       La règle `evangile.css:185` exclut délibérément `:not([data-ss-theme="sepia"]):not([data-ss-theme="light"])` sans définir de blocs homologues pour `sepia` et `light`, et les gabarits déclarent `content="dark"` au lieu de `dark light` (et `nav.js` ne met pas à jour la balise `<meta>`).
Remède      Architecture/API — Ajouter des surcharges `@media (prefers-contrast: more)` pour `sepia` et `light` dans `evangile.css`, et passer `<meta name="color-scheme" content="dark light">` (ou synchroniser dynamiquement dans `applyTheme()` de `assets/nav.js`).
Statut      Ouvert
```

```text
ID          AUDIT-CSS-004
Sévérité    Mineure
Critère     CSS-03
Lieu        Evangile/assets/evangile.css:1844 ; assets/nav.css:213,251,312,480,517,528,572,682,713,761
Preuve      Mesure Chrome 159 CDP (`report_browser_cdp.json -> css03_font_floor_under_14px`) : `.ev-toc__num` rend à `12,8 px` (`0.8rem`, `evangile.css:1844`) et `.ss-bar__kbd` rend à `10,6 px` (`0.72em`, `nav.css:251`), sous le plancher projet `14 px` (`--ev-label-size: max(0.875rem, 0.72em)`). `report_css_a11y.json` relève aussi `10` déclarations `.74rem` à `.86rem` résiduelles dans `assets/nav.css`.
Cause       Tailles codées en dur en `rem`/`em` non alignées sur le jeton `--ev-label-size`.
Remède      Architecture/API — Remplacer ces tailles par `var(--ev-label-size)` (`>= 14 px`) dans `evangile.css` et `nav.css` et vérifier le plancher `>= 14 px` par test DOM automatisé.
Statut      Ouvert
```

```text
ID          AUDIT-CSS-005
Sévérité    Moyenne
Critère     CSS-06
Lieu        Evangile/assets/evangile.css:421,1428,1860,3984-4098
Preuve      Émulation `Emulation.setEmulatedMedia('print')` + `Page.printToPDF` Chrome 159 sur `05-Matthieu-5/Recherche-MacArthur-Matthieu-5.html` (`32` pages, `print_test_leaf.pdf` analysé par PyMuPDF) et `report_browser_cdp.json`/`report_browser_targeted.json` : 1) `container-type: inline-size` reste actif à l'impression sur `7` classes de feuille (`ev-main`, `variante`, `encadre`, `mot`, `table-wrap`, `renvoi`, `theme`), `.carte` sur portails et `3` classes sur `index.html`. 2) Les `<details>` fermés restent repliés (`ev-passage-box` `47 px` vs `<summary>` `45 px`; `sources` `43 px` vs `41 px`) : les `48` versets de `Matthieu 5` (`has_verse_text: False`) et le tableau des sermons GTY (`has_table_caption_or_2218_title: False`) disparaissent totalement du PDF imprimé. 3) `evangile.css:4080-4081` pose `break-inside: avoid` sur de très grandes cartes (`.sermon`, `.epitre`, `.carte`, `.mot`, `.theme`), créant de grands blancs de saut de page. 4) `@media print` (`:3985-4004`) ne redéfinit ni `--ev-on-accent` (reste `#080706` sur `#8c3208` = `2,47:1`) ni `--ev-focus` (`#ffd085` sur `#ffffff` = `1,44:1`).
Cause       Feuille `@media print` incomplète : omission de `container-type: normal !important`, absence d'ouverture `beforeprint`/`afterprint` des `<details>` d'étude, `break-inside: avoid` trop large, et redéfinition partielle des jetons de couleur.
Remède      Architecture/API — Dans `@media print`, ajouter `container-type: normal !important`, redéfinir `--ev-on-accent: #ffffff` et `--ev-focus: #14110f`, retirer `break-inside: avoid` des grandes cartes multi-paragraphes, et ouvrir temporairement les `<details>` de contenu (`.ev-passage-box`, `.sources`, `.repli`, `.ev-hero-verse`) via `beforeprint`/`afterprint` dans `evangile.js`.
Statut      Ouvert
```

### 4.6 JavaScript et sécurité DOM (`JS`)

```text
ID          AUDIT-JS-001
Sévérité    Haute
Critère     JS-02
Lieu        assets/nav.js:70-77,232-240,264,558
Preuve      Exécution Chrome 159 CDP (`report_browser_cdp.json -> js02_localstorage_xss`) : après injection de `localStorage.setItem('ss_last_read', JSON.stringify({rel:'javascript:alert(1)', title:'Test Injection'}))` sur `index.html` (`ROOT === ''`), le DOM génère `<a class="ss-resume__go" href="javascript:alert(1)">` (`resumeVisible: true`, `resumeHref: "javascript:alert(1)"`) et le même lien dans `.ss-modal__resume a` (`modalResumeHref: "javascript:alert(1)"`).
Cause       `getLastRead()` (lignes 232-240) ne valide pas `obj.rel` et `relUrl(path)` (lignes 70-77) concatène `ROOT + path` directement; sur `index.html`, `ROOT === ''`, donc tout schéma dangereux (`javascript:`, `data:`, `vbscript:`, `//`) écrit dans `localStorage` (notamment depuis un autre dépôt hébergé sous la même origine GitHub Pages `<user>.github.io`) est injecté tel quel dans `href`.
Remède      Architecture/API + Tests comportementaux — Valider strictement `rel` dans une fonction `isSafeRelPath(p)` avant stockage et avant affectation `href` (rejeter tout schéma `[a-z][a-z0-9+.-]*:`, `//`, `\` et `..` sortant de la racine; n'accepter que des chemins relatifs commençant par `index.html`, `Evangile/` ou `CoramDeo/`), et couvrir par test automatisé de régression.
Statut      Ouvert
```

```text
ID          AUDIT-JS-002
Sévérité    Mineure
Critère     JS-05
Lieu        Evangile/assets/evangile.js:134
Preuve      Revue de `setupScrollspy(linkSelector, targetSelector)` (`evangile.js:134-185`) : le deuxième paramètre `targetSelector` n'est jamais référencé dans le corps de la fonction (les cibles sont déduites des attributs `href` des liens).
Cause       Paramètre résiduel issu d'une refactorisation antérieure.
Remède      Architecture/API — Retirer le paramètre inutilisé `targetSelector` de la signature et de ses appels.
Statut      Ouvert
```

```text
ID          AUDIT-JS-003
Sévérité    Moyenne
Critère     JS-06
Lieu        assets/nav.js:438-443 ; Evangile/assets/evangile.js:21-26,493-509
Preuve      Exécution Chrome 159 CDP (`report_browser_cdp.json -> js05_06_perf` et `report_browser_targeted.json -> orphan_dividers_detail`) : 1) Recherche `"l’Église"` (apostrophe typographique `U+2019`) sur `index.html` → `0` fiche contre `10` pour `"l'Église"` (`apostropheMismatch: true`); recherche `"l’Évangile"` sur `01 - Matthieu/index.html` → `0` sermon contre `10` pour `"l'Évangile"`. 2) Sur `index.html` filtré à `evangile` + `"jude"` (`2` cartes visibles : `livre-19`, `livre-26`), `syncOrphanDividers()` laisse visibles `3` `.divider` (`idx 0` et `idx 4` dos à dos dans `#contenu`, plus `idx 5` directement sous `.pole-tete` dans `#evangile`).
Cause       `norm()` normalise les accents et ligatures `œ`/`æ` mais oublie `[\u2018\u2019\u02BC]` → `'`; `syncOrphanDividers()` ne parcourt pas le flux visuel effectif des frères visibles ni la position immédiatement après un en-tête de pôle.
Remède      Architecture/API + Tests comportementaux — Ajouter `.replace(/[\u2018\u2019\u02BC]/g, "'")` dans `norm()` (`nav.js` et `evangile.js`), masquer tout `.divider` sans contenu visible qui le précède dans le même conteneur ou précédé immédiatement d'un autre `.divider` visible, et tester sous Chrome headless.
Statut      Ouvert
```

### 4.7 Accessibilité WCAG 2.2 (`A11Y`)

```text
ID          AUDIT-A11Y-001
Sévérité    Moyenne
Critère     A11Y-01
Lieu        Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:477 ; Evangile/assets/evangile.css:27,3985-4004
Preuve      Calcul WCAG 2.2 (`report_css_a11y.json -> contrast`) : 1) Tous les thèmes écran (`dark`, `sepia`, `light`, `high-contrast-dark`) passent WCAG AA à `100 %`, mais dans `PLAN_PDF_CSS` (`etude_livre.py:477`), `th { color: #B8862B; }` sur fond blanc `#ffffff` atteint **`3,24:1`** (`< 4,5:1`, échec AA). 2) Le commentaire `evangile.css:27` revendique `AAA >= 10:1 sur toutes les surfaces`, alors que `--ev-ink-muted` mesure `6,06:1` (`dark`), `5,33:1` (`sepia`) et `5,50:1` (`light`) sur `--ev-bg-3` (conformes AA, sous AAA `7:1`). 3) Dans `@media print`, `--ev-on-accent` et `--ev-focus` non surchargés donnent `2,47:1` et `1,44:1`.
Cause       Couleur d'en-tête de tableau `PLAN_PDF_CSS` trop pâle pour le papier blanc, commentaire CSS optimiste non vérifié par calcul, et jetons print incomplets.
Remède      Architecture/API + Tests comportementaux — Assombrir `th` dans `PLAN_PDF_CSS` (ex. `#7A5300`, `>= 6,7:1` sur blanc), corriger le commentaire `evangile.css:27` (distinguer `--ev-ink` AAA de `--ev-ink-muted` AA), compléter `@media print`, et encoder le calcul WCAG dans la suite de vérification.
Statut      Ouvert
```

```text
ID          AUDIT-A11Y-002
Sévérité    Haute
Critère     A11Y-02
Lieu        assets/nav.js:165-215,475-544
Preuve      Exécution clavier réelle Chrome 159 CDP (`report_browser_cdp.json -> a11y02_modals_popovers_dialogs`) : 1) `div#ss-jump-modal` (`role="dialog"`, `aria-modal="true"`) contient `116` focusables sans piège `Tab`/`Shift+Tab` ni `inert` sur l'arrière-plan (`hasKeydownTabTrap: false`, `bgInert: false`) : appuyer sur `Tab` depuis le dernier lien fait fuir le focus hors de la modale vers `<body class="ev-portal">` (`escapedModalOnTab: true`). 2) `#ss-modal-input` ne déclare ni `role="combobox"`, ni `aria-controls`, ni `aria-activedescendant` (`null`), et les items `.ss-modal__item` n'ont pas d'`id` (`activeItemHasId: false`) : la navigation `ArrowUp`/`ArrowDown` n'est pas annoncée aux lecteurs d'écran. 3) `div#ss-prefs-pop` reste ouvert lorsque le focus clavier quitte le popover (`stillOpenAfterFocusOut: true`).
Cause       Implémentation de la palette `Ctrl+K` sur un `<div>` manuel (contrairement aux `<dialog class="ev-dialog">` natifs ouverts via `showModal()`) sans confinement du focus ni modèle WAI-ARIA APG combobox, et absence d'écouteur `focusout` sur `prefsPop`.
Remède      Architecture/API + Tests comportementaux — Migrer `#ss-jump-modal` vers un `<dialog>` natif ouvert via `showModal()` (ou ajouter un piège `Tab`/`Shift+Tab` + `inert` sur les frères), implémenter le motif combobox WAI-ARIA (`role="combobox"`, `aria-controls`, `aria-activedescendant`, `role="listbox"`/`option` avec `id` uniques), fermer `#ss-prefs-pop` sur `focusout` hors conteneur, et verrouiller par test clavier headless.
Statut      Ouvert
```

```text
ID          AUDIT-A11Y-003
Sévérité    Mineure
Critère     A11Y-04
Lieu        Evangile/assets/evangile.css ; assets/nav.css:338,716,1693-1709
Preuve      1) Mesure Chrome 159 CDP (`report_browser_cdp.json -> a11y04_touch_targets_under_44px`) : `0` cible `< 24 px` (WCAG 2.5.8 AA respecté), mais plusieurs liens interactifs restent sous l'objectif projet `--ev-target: 44 px` : sur `index.html` (`69` cibles à `390 px`, `67` à `1280 px`), `.livre__titre-lien` (`27 px` de haut), `.maitre h3 a` (`32–41 px`), `.logos a` (`40 px` de large à `390 px`); sur les portails, `.mouvements__lien` (`32–38 px`) et `.s-titre a` (`35 px`). 2) `report_css_a11y.json -> reduced_motion` : `nav.css:1693-1709` omet `.ss-prefs__btn` (ligne 338) et `.ss-pager__extra a` (ligne 716) du bloc `@media (prefers-reduced-motion: reduce)`.
Cause       Liens inline de titres sans `min-block-size: 44px` ni padding vertical suffisant, et liste explicite de sélecteurs dans `@media (prefers-reduced-motion: reduce)` de `nav.css` incomplète.
Remède      Architecture/API — Ajouter un rembourrage vertical (ou zone étendue) sur les liens d'action/titres visés pour atteindre `44 px` sur pointeur grossier (`@media (pointer: coarse)`), et inclure `.ss-prefs__btn` et `.ss-pager__extra a` dans le bloc `prefers-reduced-motion: reduce` de `assets/nav.css:1693`.
Statut      Ouvert
```

### 4.8 Performance Web et médias (`PERF`)

```text
ID          AUDIT-PERF-001
Sévérité    Moyenne
Critère     PERF-02, JS-05
Lieu        Evangile/assets/evangile.css:1922,2987,3803
Preuve      Chargements directs sur URL avec fragment sous Chrome 159 CDP (`report_browser_targeted.json -> deep_anchor_direct_load`) : 1) `index.html#livre-27` → `scrollY=20 892`, `targetTop=5 322 px`, `inViewport: false`. 2) `Evangile/01 - Matthieu/index.html#sermon-28` → `scrollY=18 907`, `targetTop=12 308 px`, `inViewport: false`. 3) `Evangile/01 - Matthieu/05-Matthieu-5/Recherche-MacArthur-Matthieu-5.html#reflexion` → `scrollY=6 927`, `targetTop=7 520 px`, `inViewport: false`. (`3/3` échecs).
Cause       `content-visibility: auto` utilise des hauteurs intrinsèques estimées (`contain-intrinsic-block-size`) fortement sous-évaluées par rapport aux sections/sermons longs : lorsque le navigateur défile vers `#hash` au chargement, les sections traversées s'étendent lors du rendu et repoussent la cible de `5 300` à `12 300 px` hors écran.
Remède      Architecture/API + Tests comportementaux — Retirer `content-visibility: auto` des sections cibles de fragments profonds (ou recalibrer `contain-intrinsic-block-size` + effectuer un recentrage unique `scrollIntoView()` après rendu si `location.hash` est présent dans `evangile.js`), et vérifier `inViewport === true` sur les 3 cibles en test headless.
Statut      Ouvert
```

```text
ID          AUDIT-PERF-002
Sévérité    Mineure
Critère     PERF-01
Lieu        index.html:67-70 ; CoramDeo/indexPanorama.jpeg ; Evangile/assets/panorama-home.webp
Preuve      Inspection des actifs binaires (`stat().st_size`) : `Evangile/assets/panorama-home.webp` pèse `140 Ko` (`139 952` octets) tandis que son image de repli `<img src="CoramDeo/indexPanorama.jpeg">` pèse `3,10 Mo` (`3 103 605` octets, soit `22,2×` plus lourde). Toutes les dimensions `width`/`height` et attributs `fetchpriority`/`loading` sont conformes.
Cause       JPEG source non recompressé en repli du `<picture>`.
Remède      Architecture/API — Recompresser `CoramDeo/indexPanorama.jpeg` (JPEG progressif qualité ~80, cible `<= 350 Ko`) en conservant exactement ses dimensions intrinsèques `width`/`height`.
Statut      Ouvert
```

### 4.9 Données, éditorial et PDF (`DATA` / `PDF`)

```text
ID          AUDIT-DATA-001
Sévérité    Haute
Critère     DATA-02
Lieu        Evangile/07 - 1 Corinthiens/ (16 chapitres) ; Evangile/08 - 2 Corinthiens/ (13 chapitres) ; Evangile/09 - Galates/ (6 chapitres) ; Evangile/13 - 1 Thessaloniciens/ (ch. 1 à 3)
Preuve      `audit_data_arch.py` + `_check_38.py` sur les `260` chapitres canoniques : **`38/260` chapitres (`14,6 %`)** ne contiennent dans `verses` que `3` à `7` entrées de versets sélectionnés ou regroupés au lieu de tous les versets `1..V_max` NEG79 (ex. `1 Corinthiens 1` : `4` entrées `1.2, 1.10, 1.23-24, 1.30-31` sur `31` versets; `2 Corinthiens 3` : `5` groupes sur `18`, v. 12–13 absents; `Galates 6` : `3` groupes sur `18`; `1 Thessaloniciens 1` : `4` versets sur `10`). Dans `render_leaves.py`, ce déficit (`<= 5` entrées) rétrograde aussi `.ev-passage-box` en liste « Versets clés ».
Cause       Ces 38 chapitres ont été produits avec un sous-ensemble de versets clés avant l'application stricte de la règle de texte intégral (`SKILL.md:15,104,129`), et `etude_livre.py verify` ne contrôle pas la continuité `1..V_max` (AUDIT-ARCH-003).
Remède      Architecture/API + Types/Lint/CI — Compléter le tableau `verses` (`1..V_max` NEG79) des 38 chapitres concernés, régénérer leurs `.html`/`.md`/`.pdf`, et bloquer toute omission future dans `etude_livre.py verify` (contrôle `1..V_max` contre la table NEG79 canonique).
Statut      Ouvert
```

```text
ID          AUDIT-DATA-002
Sévérité    Mineure
Critère     DATA-02
Lieu        Evangile/README.md:11 ; Evangile/.agents/skills/etude-livre/SKILL.md:77-80,96 ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:255-314
Preuve      Lecture croisée du code et de la documentation : 1) `Evangile/README.md:11` indique encore `CSS et JS en ligne`, alors que les 314 pages chargent `assets/nav.css`, `Evangile/assets/evangile.css`, `assets/nav.js` et `Evangile/assets/evangile.js`. 2) `SKILL.md:77-80,96` nomme `apparatus_ch<n>.html`, `interlinear_ch<n>.json`, `intro_macarthur.txt`, `gty_sermons.json` + `sermon_<code>.txt`, alors que `etude_livre.py:255-388` écrit `sblgntapp_<sbl>.txt`, `interlinear_parsed.json`, `intro_<mob>.txt`, `sermons/summary.json` + `sermons/<code>.txt`. 3) `SKILL.md:77` annonce la collecte d'un panneau textuel AT que `etude_livre.py:259` (`if book["sbl"]:`) saute pour l'AT.
Cause       Documentation non synchronisée après refactorisations de la feuille de style MWG et de `cmd_collect`.
Remède      Prose + Tests comportementaux — Mettre à jour `Evangile/README.md:11` et `SKILL.md:77-80,96` pour refléter l'architecture actuelle et ajouter un test vérifiant les noms de fichiers produits par `cmd_collect`.
Statut      Ouvert
```

```text
ID          AUDIT-DATA-003
Sévérité    Mineure
Critère     DATA-03
Lieu        Evangile/20 - Jacques/Sommaire/Recherche-MacArthur-Jacques-1-5.json ; CoramDeo/tools/gty-index.json ; Evangile/27 - Apocalypse/
Preuve      `report_data_arch.json` + `report_pdf_notdef.json` : 1) Deux coquilles mêlant alphabet latin et grec dans `20 - Jacques/Sommaire/Recherche-MacArthur-Jacques-1-5.json` : `Kύριος` (`K` latin + `ύριος` grec) et `antitasσεtai` (`σε` grecs dans une translittération latine), déclenchant aussi des `.notdef` PDF. 2) `5` codes GTY valides utilisés dans `Evangile/` (`2247`, `42-255`, `44-1`, `44-2`, `45-16`) sont absents de `CoramDeo/tools/gty-index.json`. 3) `18` codes GTY d'Apocalypse (`66-31..`) apparaissent sous deux variantes d'URL (avec et sans slug).
Cause       Saisie manuelle sans détecteur de script mixte et absence de synchronisation entre les URL GTY d'`Evangile/` et l'index de référence `gty-index.json`.
Remède      Types/Lint/CI — Corriger `Κύριος`/`antitassetai` dans le JSON de `Jacques`, normaliser les URL GTY, synchroniser `gty-index.json`, et ajouter un détecteur de mots à script mixte latin/grec dans `verify`.
Statut      Ouvert
```

```text
ID          AUDIT-PDF-001
Sévérité    Haute
Critère     PDF-01, PY-07
Lieu        Evangile/ (71/287 fichiers Recherche-MacArthur-*.pdf sur 11 livres) ; C:\Users\agbru\.gemini\config\shared\pdf_utils.py
Preuve      Extraction complète par `PyMuPDF 2.2` des `314` PDF d'`Evangile/` (`report_pdf.json` + `report_pdf_notdef.json` + `_verify_8pts.py`) : `314/314` PDF sont structurellement valides (`0` erreur MuPDF, `0` débordement, `0` XML brut, `0` `?`), mais **`71/314` PDF** (tous des PDF de recherche ReportLab; `0` dans `Plan-Serie-*.pdf`) renferment **`235` octets nuls `\x00` (`208` spans `.notdef`)** répartis sur `11` livres (`1 Corinthiens` 16, `2 Corinthiens` 14, `Romains` 10, `Éphésiens` 6, `Jacques` 6, `Luc` 5, `Philippiens` 5, `Colossiens` 5, `Marc` 2, `Matthieu` 1, `Hébreux` 1). Caractères fautifs identifiés : `𝔓` (`U+1D513`, sigle de papyrus dans `57` JSON → `\x0046`), `⸂`/`⸃` (demi-crochets SBLGNT dans `8` PDF → `\x00WH\x00`), hébreu `א` et grec `Ψ` (`6` PDF de `20 - Jacques`), `γ` (`03 - Luc/12-Luc-12`) et `Kύριος`/`antitasσεtai` (`20 - Jacques/Sommaire`).
Cause       La police `CrimsonPro` enregistrée par ReportLab dans le générateur externe ne possède pas les glyphes pour la fraktur mathématique (`𝔓`), la ponctuation critique (`⸂`/`⸃`), l'hébreu (`א`) ni le grec polytonique/unicode (`Ψ`, `γ`, `ύριος`), et aucun repli de police par caractère (`<font name="...">`) ni substitution typographique n'est appliqué avant `Paragraph()`.
Remède      Architecture/API + Types/Lint/CI — Ajouter dans `pdf_utils.py` un mappage de police de repli (ou police serif Unicode couvrant grec/hébreu/critique textuelle, ex. `GentiumPlus`/`DejaVuSerif`, ou substitution contrôlée `𝔓` → `P` en petites capitales/italic, `⸂`/`⸃` → `⌈`/`⌉`), régénérer les 71 PDF affectés, et intégrer un garde PyMuPDF rejetant tout `\x00` / `.notdef` dans `verify`.
Statut      Ouvert
```

### 4.10 Hygiène Git, licences et vérifiabilité (`GIT`)

```text
ID          AUDIT-GIT-001
Sévérité    Moyenne
Critère     GIT-02
Lieu        .gitignore:1-6 ; Evangile/ (absent)
Preuve      `report_git.json` + lecture de `.gitignore` racine : aucun fichier interdit n'est suivi aujourd'hui, mais `.gitignore` racine ne couvre que `__pycache__/`, `*.pyc` et `.ruff_cache/`, et `Evangile/` n'a aucun `.gitignore`. Les motifs de protection de `CoramDeo/.gitignore` (`* - Copie*`, `*_temp.json`, `ruvector.db`, `.env`, sources protégées `NEG - *.md`, `JMA - *.md`, `NEG - MacArthur.pdf`, `*.docx`, `*.pptx`) sont inactifs à la racine et sous `Evangile/`.
Cause       Règles d'exclusion concentrées dans `CoramDeo/.gitignore` au lieu d'être remontées à la racine du dépôt.
Remède      Types/Lint/CI — Remonter les motifs transversaux d'artefacts temporaires, secrets (`.env`) et sources protégées dans `.gitignore` racine afin qu'ils couvrent simultanément la racine, `Evangile/` et `CoramDeo/`.
Statut      Ouvert
```

```text
ID          AUDIT-GIT-002
Sévérité    Mineure
Critère     GIT-03, DATA-03
Lieu        LICENSE:27 ; README.md:95 ; Evangile/.agents/skills/etude-livre/scripts/etude_livre.py:1008-1014 ; Evangile/.agents/skills/etude-livre/scripts/render_leaves.py:976-978
Preuve      `report_git.json -> git03_licenses_footers` + lecture directe : 1) `LICENSE:27` et `README.md:95` listent sous MIT `*.py`, `CoramDeo/tools/`, `CoramDeo/.claude/` et `Evangile/.agents/`, mais omettent `assets/` (`nav.css`, `nav.js`) et `Evangile/assets/` (`evangile.css`, `evangile.js`). 2) `0/27` portails et `0/287` feuilles d'`Evangile/` comportent un lien `LICENSE` ou la mention `.footer__ia` (alors que `index.html` inclut les deux).
Cause       Liste MIT non étendue après extraction des feuilles CSS/JS externes et gabarits de pieds de page `Evangile/` non alignés sur le contrat éditorial d'`index.html`.
Remède      Prose + Architecture/API — Ajouter `assets/` et `Evangile/assets/` (et `CoramDeo/assets/`) à la clause MIT de `LICENSE` et `README.md`, et décider (ou aligner dans `render_portal_html` / `render_leaves.py`) l'inclusion du lien `LICENSE` et de la mention `.footer__ia` sur les 314 pieds de page d'`Evangile/`.
Statut      Ouvert
```

```text
ID          AUDIT-GIT-003
Sévérité    Moyenne
Critère     GIT-04
Lieu        c:\Github\SolaScriptura\ (racine : aucun script maître ni `.github/workflows/`)
Preuve      Inspection de la racine du dépôt (`699bbee`) : il n'existe ni script maître de vérification (`scripts/check.ps1` ou `verify_all.py`), ni dossier `.github/workflows/`. L'exécution complète des contrôles d'`Evangile/` exige aujourd'hui des boucles PowerShell manuelles et laisse découverts les angles morts `ARCH-05`, `HTML-02`, `HTML-03`, `JS-04`, `A11Y-01`, `A11Y-02` et `PDF-01`.
Cause       Outillage de vérification éclaté par sous-répertoire sans orchestration racine ni intégration continue.
Remède      Types/Lint/CI — Ajouter un script maître racine en lecture seule exécutant `nav_evangile.py --dry-run`, les 27 `etude_livre.py verify` durcis et les contrôles HTML/PDF/CSS/JS/A11Y, puis le brancher dans un workflow GitHub Actions sur `push`/`pull_request` (Windows + Linux pour garantir la sensibilité à la casse et les fins de ligne LF).
Statut      Ouvert
```

---

## 5. Clôture

### 5.1 Conditions GO / NO-GO

L'audit est **GO** si et seulement si toutes les conditions ci-dessous sont satisfaites :

- [ ] **Critères `P0` et constats critiques/hauts** : `0` critère `P0` en `ÉCHEC` (actuellement **`13/24` en `ÉCHEC`**) et `0` constat **Critique** ou **Haute** ouvert (actuellement **`5` Haute ouverts** : `AUDIT-ARCH-003`, `AUDIT-JS-001`, `AUDIT-A11Y-002`, `AUDIT-DATA-001`, `AUDIT-PDF-001`).
- [ ] **Portes et idempotence sur clone neuf (`PROTO-07`)** : `nav_evangile.py --dry-run` (`0` modifié), `27/27` `etude_livre.py verify` verts, **et** double passe `extract-portals` / `build-portals` / `render_leaves.py` (y compris `--book <X>`) produisant `0` diff et **`0` CRLF** sur clone neuf Windows (`HYG-01`, `ARCH-03`).
- [ ] **Intégrité des données et PDF (`DATA-02`, `PDF-01`)** : les `38` chapitres tronqués complétés en `1..V_max` NEG79 et les `71` PDF affectés régénérés à **`0` octet `\x00` / `.notdef`**.
- [ ] **Sécurité DOM et accessibilité clavier (`JS-02`, `A11Y-02`)** : validation stricte de `ss_last_read.rel` dans `assets/nav.js` et confinement clavier + sémantique `combobox` sur `#ss-jump-modal` + `focusout` sur `#ss-prefs-pop`.
- [ ] **Gardes prouvés capables d'échouer (`PROTO-04`)** : les `8` mutations non détectées d'`AUDIT-ARCH-003` toutes rejetées par `etude_livre.py verify`.
- [x] **Sources canoniques, autonomie hors ligne, liens, ancres, HTML5 et Reflow (`ARCH-01`, `HTML-01..05`, `CSS-04`, `JS-01`, `JS-03`, `JS-04`, `A11Y-03`, `PERF-01`, `PERF-03`, `DATA-01`, `GIT-01`)** : `15/49` critères validés par preuves réelles sur `699bbee`.
- [ ] **Prérequis manquants (`PROTO-02`)** : exécuter `gitleaks` (`HYG-12`), `ruff` + `mypy` (`PY-08`) et la passe visuelle Firefox/Safari (`CSS-05`) avant clôture définitive.

**Verdict final : `NO-GO`** (bloqué par `5` constats Haute et `13` critères `P0` en échec).

### 5.2 Livrables

1. **Rapport d'audit** : `Evangile/Audit.md` (unique fichier créé dans `Evangile/`; arbre propre hors les rapports `Audit.md` de l'essaim).
2. **Dossier de preuves hors arbre suivi (`PROTO-06`)** : `$env:TEMP\audit-evangile\` contenant :
   - `clone/` : clone Git neuf sur `699bbee` (`core.autocrlf=true`).
   - `verify-worktree/verify-01..27.json` et `verify-clone-699/verify-01..27.json` : sorties JSON des 27 vérifications sur arbre de travail et clone neuf.
   - `report_data_arch.json`, `report_html.json`, `report_pdf.json`, `report_pdf_notdef.json`, `report_css_a11y.json`, `report_python_mutations.json`, `report_git.json` : preuves structurées par domaine.
   - `report_browser_cdp.json`, `report_browser_targeted.json`, `print_test_leaf.pdf` : captures et mesures runtime Chrome 159 CDP.
   - Scripts reproductibles d'audit (`audit_*.py`, `audit_browser_*.mjs`) exécutés en lecture seule (`python -B`).

### 5.3 Propositions d'encodage (pyramide de déterminisme)

Du niveau le plus déterministe au moins déterministe :

| Niveau de pyramide | Constats couverts | Encodage concret proposé |
|---|---|---|
| **1. Architecture / API** | `AUDIT-JS-001`, `AUDIT-A11Y-002`, `AUDIT-PDF-001`, `AUDIT-ARCH-001`, `AUDIT-ARCH-002`, `AUDIT-PY-001`, `AUDIT-PY-002`, `AUDIT-PY-004`, `AUDIT-PY-005`, `AUDIT-PY-006`, `AUDIT-CSS-003`, `AUDIT-CSS-005`, `AUDIT-PERF-001`, `AUDIT-JS-003`, `AUDIT-DATA-001` | Migrer `#ss-jump-modal` vers `<dialog>` + `showModal()` + motif `combobox`; valider `isSafeRelPath()` dans `assets/nav.js`; ajouter police Unicode de repli dans `pdf_utils.py` et régénérer les 71 PDF; compléter les 38 chapitres NEG79; supporter les slugs ASCII / pré-vérifier `pandoc`; centraliser `atomic_write_text(..., newline="\n")` et `TemporaryDirectory()`; remplacer les regex HTML par `html.parser`; normaliser `’` dans `norm()`; corriger `@media print`, `prefers-contrast: more` et `content-visibility: auto` sur ancres profondes. |
| **2. Types / AST / Lint / CI** | `AUDIT-HYG-001`, `AUDIT-HYG-002`, `AUDIT-HYG-003`, `AUDIT-GIT-001`, `AUDIT-GIT-003`, `AUDIT-CSS-001`, `AUDIT-A11Y-001`, `AUDIT-DATA-003`, `AUDIT-PY-007` | Épingler `eol=lf` par extension dans `.gitattributes` racine; consolider `.gitignore` racine; ajouter un script maître + workflow GitHub Actions (Linux + Windows) exécutant `ruff`, `mypy`, `gitleaks`, contrôle EOL/BOM, détecteur `.notdef` PyMuPDF, calculateur de contraste WCAG, vérificateur de sélecteurs CSS morts et de script mixte grec/latin; activer `rl_config.invariant = 1`. |
| **3. Tests comportementaux** | `AUDIT-ARCH-003`, `AUDIT-PY-003`, `AUDIT-PY-008`, `AUDIT-HTML-002`, `AUDIT-CSS-004`, `AUDIT-A11Y-003` | Durcir `etude_livre.py verify` contre les 8 angles morts et ajouter une suite `pytest` incluant les 15 mutations `PROTO-04`, des tests CLI/échappement/round-trip `extract-portals` ↔ `build-portals`, des tests `_classify_italic_lang()`, et une passe Chromium headless vérifiant XSS `localStorage`, piège `Tab`, ancres profondes, impression `<details>`, plancher `14 px` et cibles tactiles. |
| **4. Prose** | `AUDIT-CSS-002`, `AUDIT-DATA-002`, `AUDIT-GIT-002`, `AUDIT-HTML-001`, `AUDIT-JS-002`, `AUDIT-PERF-002` | Aligner `Evangile/README.md:11`, `SKILL.md:77-80,96`, `evangile.css:6,27`, `LICENSE:27`, `README.md:95` et les pieds de page HTML; compresser `CoramDeo/indexPanorama.jpeg`; retirer le paramètre mort `targetSelector` (`evangile.js:134`). |
