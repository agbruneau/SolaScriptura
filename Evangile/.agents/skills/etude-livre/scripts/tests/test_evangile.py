"""Suite de tests unitaires et de mutations PROTO-04 pour les scripts d'Evangile/."""

from __future__ import annotations

import email.message
import hashlib
import importlib
import io
import json
import re
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path
from unittest import mock

import pymupdf
import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
SKILL_DIR = SCRIPTS_DIR.parent
EVANGILE_DIR = Path(__file__).resolve().parents[5]
REPO_ROOT = EVANGILE_DIR.parent

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

etude_livre = importlib.import_module("etude_livre")
evangile_common = importlib.import_module("evangile_common")
nav_evangile = importlib.import_module("nav_evangile")
render_leaves = importlib.import_module("render_leaves")
render_pdf = importlib.import_module("render_pdf")


def _run_py(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def _setup_isolated_philemon_tree(tmp_path: Path) -> Path:
    """Crée un mini-dépôt isolé contenant 18 - Philémon et ses cibles relatives exactes."""
    root = tmp_path / "repo"
    ev = root / "Evangile"
    phm_src = EVANGILE_DIR / "18 - Philémon"
    phm_dst = ev / "18 - Philémon"
    shutil.copytree(phm_src, phm_dst)

    # Cibles relatives référencées par 18 - Philémon (portail + feuilles)
    (root / "LICENSE").write_text("MIT\n", encoding="utf-8", newline="\n")
    (root / "index.html").write_text(
        '<!doctype html><html lang="fr"><body id="haut">'
        '<div id="vision"></div><div id="mission"></div><div id="peregrination"></div>'
        '<div id="coramdeo-nt"></div><div id="evangile"></div><div id="bloc-paul"></div>'
        '<div id="recherche"></div></body></html>\n',
        encoding="utf-8",
        newline="\n",
    )
    for rel in (
        "assets/nav.css",
        "assets/nav.js",
        "Evangile/assets/evangile.css",
        "Evangile/assets/evangile.js",
        "CoramDeo/LogoEBC.avif",
        "CoramDeo/3 - Pérégrination/57 - Philémon/00 - Introduction/index.html",
        "Evangile/17 - Tite/index.html",
        "Evangile/19 - Hébreux/index.html",
    ):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("<html></html>\n", encoding="utf-8", newline="\n")
    return phm_dst


def _run_verify(book_dir: Path, tmp_path: Path, verses_json: Path | None = None) -> tuple[int, dict]:
    out_report = tmp_path / f"report_{id(book_dir)}_{len(list(tmp_path.glob('report_*.json')))}.json"
    cmd = [
        str(SCRIPTS_DIR / "etude_livre.py"),
        "verify",
        "--book",
        "Philémon",
        "--book-dir",
        str(book_dir),
        "--output",
        str(out_report),
    ]
    if verses_json is not None:
        cmd.extend(["--verses", str(verses_json)])
    res = _run_py(*cmd)
    report = json.loads(out_report.read_text(encoding="utf-8"))
    return res.returncode, report


# --- 1. Suite de 15+ mutations PROTO-04 sur etude_livre.py verify ---


def test_proto04_baseline_passes(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    code, rep = _run_verify(phm, tmp_path)
    assert code == 0, rep["errors"]
    assert rep["passed"] is True
    assert rep["errors_count"] == 0


def test_proto04_m01_missing_file(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    (phm / "01-Philemon-1" / "Recherche-MacArthur-Philemon-1.md").unlink()
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("manquant" in e.lower() for e in rep["errors"])


def test_proto04_m02_empty_file(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    (phm / "01-Philemon-1" / "Recherche-MacArthur-Philemon-1.md").write_bytes(b"")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("vide" in e.lower() for e in rep["errors"])


def test_proto04_m03_em_dash_json(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    jp = phm / "01-Philemon-1" / "Recherche-MacArthur-Philemon-1.json"
    d = json.loads(jp.read_text(encoding="utf-8"))
    d["title"] = d["title"] + " \u2014 test"
    evangile_common.atomic_write_text(jp, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("cadratin" in e.lower() for e in rep["errors"])


def test_proto04_m04_em_dash_html(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    hp = phm / "index.html"
    evangile_common.atomic_write_text(hp, hp.read_text(encoding="utf-8") + "<!-- \u2014 -->\n")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("cadratin" in e.lower() for e in rep["errors"])


def test_proto04_m05_broken_internal_anchor_portal(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    hp = phm / "index.html"
    txt = hp.read_text(encoding="utf-8").replace('href="#sermons"', 'href="#ancre-inexistante"', 1)
    evangile_common.atomic_write_text(hp, txt)
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("ancre-inexistante" in e for e in rep["errors"])


def test_proto04_m06_broken_relative_link_portal(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    hp = phm / "index.html"
    txt = hp.read_text(encoding="utf-8").replace(
        "Plan-Serie-Philemon-1.pdf", "Plan-Serie-Inexistant.pdf", 1
    )
    evangile_common.atomic_write_text(hp, txt)
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("Plan-Serie-Inexistant.pdf" in e for e in rep["errors"])


def test_proto04_m07_neg79_mismatch_with_verses(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    jp = phm / "01-Philemon-1" / "Recherche-MacArthur-Philemon-1.json"
    d = json.loads(jp.read_text(encoding="utf-8"))
    verses_data = {
        f"1.{i}": {"NEG79_BG": v["text"]} for i, v in enumerate(d["verses"], 1)
    }
    vpath = tmp_path / "verses_data.json"
    evangile_common.atomic_write_text(vpath, json.dumps(verses_data, ensure_ascii=False))
    d["verses"][0]["text"] = "Texte altéré hors NEG79."
    evangile_common.atomic_write_text(jp, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    code, rep = _run_verify(phm, tmp_path, verses_json=vpath)
    assert code != 0 and any("non conforme" in e.lower() for e in rep["errors"])


def test_proto04_m08_orphan_file_detected(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    (phm / "fichier-orphelin.txt").write_text("parasite\n", encoding="utf-8", newline="\n")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("orphelin" in e.lower() for e in rep["errors"])


def test_proto04_m09_corrupt_pdf_detected(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    (phm / "Plan-Serie-Philemon-1.pdf").write_bytes(b"NOT A REAL PDF")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("pdf" in e.lower() for e in rep["errors"])


def test_proto04_m10_broken_link_in_leaf_html_detected(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    leaf = phm / "Sommaire" / "Recherche-MacArthur-Philemon-1.html"
    txt = leaf.read_text(encoding="utf-8").replace(
        'href="../index.html"', 'href="../inexistant.html"', 1
    )
    evangile_common.atomic_write_text(leaf, txt)
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("inexistant.html" in e for e in rep["errors"])


def test_proto04_m11_duplicate_id_detected(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    hp = phm / "index.html"
    txt = hp.read_text(encoding="utf-8").replace(
        "</main>", '<div id="sermon-1"></div></main>', 1
    )
    evangile_common.atomic_write_text(hp, txt)
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("dupliqué" in e.lower() and "sermon-1" in e for e in rep["errors"])


def test_proto04_m12_wrong_case_link_detected_on_windows(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    hp = phm / "index.html"
    txt = hp.read_text(encoding="utf-8").replace(
        "01-Philemon-1/Recherche-MacArthur-Philemon-1.html",
        "01-Philemon-1/recherche-macarthur-philemon-1.html",
        1,
    )
    evangile_common.atomic_write_text(hp, txt)
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("recherche-macarthur-philemon-1.html" in e for e in rep["errors"])


def test_proto04_m13_invalid_json_without_verses_flag(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    jp = phm / "01-Philemon-1" / "Recherche-MacArthur-Philemon-1.json"
    jp.write_text("{json casse", encoding="utf-8", newline="\n")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("json invalide" in e.lower() for e in rep["errors"])


def test_proto04_m14_empty_or_truncated_verses_rejected(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    jp = phm / "01-Philemon-1" / "Recherche-MacArthur-Philemon-1.json"
    d = json.loads(jp.read_text(encoding="utf-8"))
    d["verses"] = []
    evangile_common.atomic_write_text(jp, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("verses" in e.lower() for e in rep["errors"])

    # Vérifier aussi le rejet d'un chapitre tronqué (3 versets au lieu de 25)
    d["verses"] = [{"text": "v", "ref": f"Philémon 1.{i}"} for i in range(1, 4)]
    evangile_common.atomic_write_text(jp, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    code2, rep2 = _run_verify(phm, tmp_path)
    assert code2 != 0 and any("incomplète" in e.lower() for e in rep2["errors"])


def test_proto04_m15_broken_fragment_in_plan_md_detected(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    md = phm / "Plan-Serie-Philemon-1.md"
    txt = md.read_text(encoding="utf-8") + "\n[Lien brisé](index.html#fragment-inexistant)\n"
    evangile_common.atomic_write_text(md, txt)
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("fragment-inexistant" in e for e in rep["errors"])


def test_proto04_m16_mixed_latin_greek_script_detected(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    jp = phm / "Sommaire" / "Recherche-MacArthur-Philemon-1.json"
    d = json.loads(jp.read_text(encoding="utf-8"))
    d["coverage"] = d["coverage"] + " Kύριος antitasσεtai"
    evangile_common.atomic_write_text(jp, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    code, rep = _run_verify(phm, tmp_path)
    assert code != 0 and any("script mixte" in e.lower() for e in rep["errors"])


# --- 2. Échappement HTML / XSS (AUDIT-PY-002) ---


def test_render_leaves_h_neutralizes_xss_and_preserves_nested_i_b() -> None:
    assert render_leaves.h("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert (
        render_leaves.h("<img src=x onerror=alert(1)>")
        == "&lt;img src=x onerror=alert(1)&gt;"
    )
    assert (
        render_leaves.h('<i onclick="alert(1)">x</i>')
        == '&lt;i onclick="alert(1)"&gt;x&lt;/i&gt;'
    )
    assert render_leaves.h("<i>non ferme") == "&lt;i&gt;non ferme"
    assert render_leaves.h("R&D") == "R&amp;D"
    nested = render_leaves.h("<i>Ou <b>gar</b> epaischynomai</i>")
    assert nested == '<i lang="el">Ou <b>gar</b> epaischynomai</i>'
    nested_long = render_leaves.h("<i>pros ton <b>Patera</b>, ex hou pasa <b>patria</b></i>")
    assert nested_long == '<i lang="el">pros ton <b>Patera</b>, ex hou pasa <b>patria</b></i>'


def test_render_portal_html_escapes_all_plain_fields() -> None:
    spec_path = SKILL_DIR / "specs" / "18-Philemon.portal.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    xss = '<script>alert(1)</script><img src=x onerror=alert(1)>'
    spec["date_fr"] = xss
    spec["header_verse"]["text"] = xss
    spec["header_verse"]["ref"] = xss
    spec["movements_heading"] = xss
    spec["plan_card"]["heading"] = xss
    spec["sermons_section"]["heading"] = xss
    spec["conclusion"]["heading"] = xss
    s0 = spec["blocks"][0]["sermons"][0]
    s0["phrase"] = xss
    s0["key_verse"]["text"] = xss
    s0["key_verse"]["ref"] = xss
    s0["rappel_short"] = xss
    s0["gty_sermons"] = [{"code": xss, "title": xss, "ref": xss}]

    rendered = etude_livre.render_portal_html(spec)
    assert "<script>alert(1)</script>" not in rendered
    assert "<img src=x onerror=alert(1)>" not in rendered
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered


# --- 3. Classification _classify_italic_lang (AUDIT-HTML-002) ---


@pytest.mark.parametrize(
    "text",
    [
        "Assomption de Moïse",
        "avec",
        "mais",
        "foi",
        "amour",
        "Pourquoi?",
        "Qui?",
        "Comment?",
        "joie",
        "quand",
        "LXX",
        "SBLGNT",
    ],
)
def test_classify_italic_lang_french_and_abbrevs_not_greek(text: str) -> None:
    assert render_leaves._classify_italic_lang(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "'ĕlōhîm",
        "dābār",
        "tāmîm",
        "śākār",
        "shĕ'ōl",
        "Gê Hinnôm",
        "Yahweh Tsebâ'ôth",
        "ashrê",
        "berît chadashah",
        "Adonaï",
        "mûl",
        "he'emîn",
    ],
)
def test_classify_italic_lang_hebrew_diacritics(text: str) -> None:
    assert render_leaves._classify_italic_lang(text) == "he"


def test_classify_italic_lang_greek_latin_english() -> None:
    assert render_leaves._classify_italic_lang("dikaiosynē") == "el"
    assert render_leaves._classify_italic_lang("Ou gar epaischynomai") == "el"
    assert render_leaves._classify_italic_lang("sola scriptura") == "la"
    assert render_leaves._classify_italic_lang("patria potestas") == "la"
    assert render_leaves._classify_italic_lang("The MacArthur Study Bible") == "en"


# --- 4. Round-trip portails html.parser (AUDIT-PY-001) ---


@pytest.mark.parametrize("spec_name", ["18-Philemon.portal.json", "17-Tite.portal.json"])
def test_portal_round_trip_html_parser(spec_name: str) -> None:
    spec_path = SKILL_DIR / "specs" / spec_name
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    book = evangile_common.resolve_book(spec["book"])
    html_out = etude_livre.render_portal_html(spec)
    assert '<meta name="color-scheme" content="dark light">' in html_out
    assert "footer__ia" in html_out
    assert "../../LICENSE" in html_out
    # Réordonner les attributs sur un <article class="carte" ...> pour prouver la résilience DOM
    html_reordered = html_out.replace(
        '<article class="carte" aria-labelledby="carte-recherche">',
        '<article aria-labelledby="carte-recherche" class="carte">',
    )
    extracted = etude_livre.extract_portal_spec(html_reordered, book)
    assert extracted == spec


# --- 5. CLI sans traceback, HttpClient Retry-After, Pandoc, PLAN_PDF_CSS ---


def test_cli_errors_no_raw_traceback(tmp_path: Path) -> None:
    r1 = _run_py(str(SCRIPTS_DIR / "nav_evangile.py"), "--evangile-dir", str(tmp_path / "absent"))
    assert r1.returncode != 0
    assert "Traceback" not in r1.stderr and "Erreur" in r1.stderr

    r2 = _run_py(str(SCRIPTS_DIR / "render_leaves.py"), "--book", "LivreInexistant")
    assert r2.returncode != 0
    assert "Traceback" not in r2.stderr and "Erreur" in r2.stderr

    r3 = _run_py(
        str(SCRIPTS_DIR / "etude_livre.py"),
        "lexicon",
        "--lang",
        "greek",
        "--strong",
        "123;rm",
        "--output",
        str(tmp_path / "lex.json"),
    )
    assert r3.returncode != 0
    assert "Traceback" not in r3.stderr and "invalide" in r3.stderr.lower()


def test_http_client_honors_retry_after_and_raises_ratelimit() -> None:
    hdrs = email.message.Message()
    hdrs["Retry-After"] = "1"
    err_429 = urllib.error.HTTPError(
        "https://example.test/page", 429, "Too Many Requests", hdrs, io.BytesIO(b"rate limited")
    )

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self) -> bytes:
            return b"OK_AFTER_RETRY"

    client = etude_livre.HttpClient(rate_limit_rps=100.0, max_retries=2, max_retry_after=5.0)
    with mock.patch("urllib.request.urlopen", side_effect=[err_429, _FakeResp()]), mock.patch(
        "time.sleep"
    ) as sleep_mock:
        body = client.get("https://example.test/page")
    assert body == "OK_AFTER_RETRY"
    assert any(call.args[0] >= 1.0 for call in sleep_mock.call_args_list)

    # Si Retry-After dépasse la borne, RateLimitError est levée immédiatement
    hdrs_long = email.message.Message()
    hdrs_long["Retry-After"] = "300"
    err_429_long = urllib.error.HTTPError(
        "https://example.test/page", 429, "Too Many Requests", hdrs_long, io.BytesIO(b"slow down")
    )
    with mock.patch("urllib.request.urlopen", side_effect=err_429_long):
        with pytest.raises(etude_livre.RateLimitError):
            client.get("https://example.test/page")


def test_render_pdf_from_md_checks_pandoc_and_leaks_nothing(tmp_path: Path) -> None:
    md_file = tmp_path / "Plan-Serie-Test-1.md"
    md_file.write_text("# Test\n", encoding="utf-8", newline="\n")
    with mock.patch("shutil.which", return_value=None):
        with pytest.raises(RuntimeError, match="pandoc"):
            etude_livre.render_pdf_from_md(md_file, "Test")


def test_plan_pdf_css_th_wcag_contrast() -> None:
    m = re.search(r"th\s*\{[^}]*color:\s*(#[0-9A-Fa-f]{6})", etude_livre.PLAN_PDF_CSS)
    assert m is not None
    hex_c = m.group(1).lstrip("#")
    rgb = [int(hex_c[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    ratio = (1.0 + 0.05) / (lum + 0.05)
    assert ratio >= 6.7, f"Contraste th insuffisant : {ratio:.2f}:1"


# --- 6. LF pur, pas de \r\r\n, et idempotence render_leaves.py --book 18 ---


def test_nav_evangile_never_emits_cr() -> None:
    spec = json.loads((SKILL_DIR / "specs" / "18-Philemon.portal.json").read_text(encoding="utf-8"))
    crlf_portal = etude_livre.render_portal_html(spec).replace("\n", "\r\n")
    book = evangile_common.resolve_nt_book("18")
    out = nav_evangile.inject_portal(crlf_portal, book)
    assert "\r" not in out


def test_render_leaves_single_book_18_is_idempotent_with_nav(tmp_path: Path) -> None:
    phm = _setup_isolated_philemon_tree(tmp_path)
    ev = phm.parent

    r1 = _run_py(str(SCRIPTS_DIR / "render_leaves.py"), "--evangile-dir", str(ev), "--book", "18")
    assert r1.returncode == 0, r1.stderr

    som_path = phm / "Sommaire" / "Recherche-MacArthur-Philemon-1.html"
    ch1_path = phm / "01-Philemon-1" / "Recherche-MacArthur-Philemon-1.html"
    pass1 = {p: p.read_bytes() for p in (som_path, ch1_path)}

    for p, raw in pass1.items():
        assert b"\r" not in raw, f"CRLF détecté dans {p.name}"
        txt = raw.decode("utf-8")
        assert "<!-- SS:BAR:START -->" in txt
        assert "<!-- SS:CRUMB:START -->" in txt
        assert "<!-- SS:PAGER:START -->" in txt
        assert '<meta name="color-scheme" content="dark light">' in txt
        assert "footer__ia" in txt
        assert "../../../LICENSE" in txt

    r2 = _run_py(str(SCRIPTS_DIR / "render_leaves.py"), "--evangile-dir", str(ev), "--book", "18")
    assert r2.returncode == 0, r2.stderr
    for p, prev in pass1.items():
        assert p.read_bytes() == prev


# --- 7. Déterminisme PDF SHA-256, zéro .notdef, --ascii-slug ---


def test_render_pdf_determinism_unicode_and_ascii_slug() -> None:
    jq_path = EVANGILE_DIR / "20 - Jacques" / "Sommaire" / "Recherche-MacArthur-Jacques-1-5.json"
    c1_path = EVANGILE_DIR / "07 - 1 Corinthiens" / "01-1-Corinthiens-1" / "Recherche-MacArthur-1-Corinthiens-1.json"
    for jp in (jq_path, c1_path):
        data = json.loads(jp.read_text(encoding="utf-8"))
        assert render_pdf.valider(data, base=jp.stem, ascii_slug=True) == []
        b1 = render_pdf.generate_pdf_bytes(data)
        b2 = render_pdf.generate_pdf_bytes(data)
        assert hashlib.sha256(b1).hexdigest() == hashlib.sha256(b2).hexdigest()
        doc = pymupdf.open(stream=b1, filetype="pdf")
        try:
            full_txt = "".join(page.get_text("text") for page in doc)
        finally:
            doc.close()
        assert "\x00" not in full_txt
        assert "\u1d51" not in full_txt

    # Vérifier --ascii-slug sur un livre accentué (Éphésiens)
    eph_path = EVANGILE_DIR / "10 - Éphésiens" / "01-Ephesiens-1" / "Recherche-MacArthur-Ephesiens-1.json"
    eph_data = json.loads(eph_path.read_text(encoding="utf-8"))
    assert render_pdf.valider(eph_data, base=eph_path.stem, ascii_slug=True) == []


# --- 8. Hygiène scripts & documentation ---


def test_zero_noqa_and_lf_in_scripts_and_skill() -> None:
    for py_file in SCRIPTS_DIR.glob("*.py"):
        raw = py_file.read_bytes()
        assert b"\r" not in raw, f"CR détecté dans {py_file.name}"
        assert not raw.startswith(b"\xef\xbb\xbf"), f"BOM détecté dans {py_file.name}"
        assert "noqa" not in raw.decode("utf-8"), f"Directive noqa interdite dans {py_file.name}"

    skill_raw = (SKILL_DIR / "SKILL.md").read_bytes()
    assert skill_raw.startswith(b"---\n")
    assert b"\r" not in skill_raw
    skill_txt = skill_raw.decode("utf-8")
    for real_name in ("sblgntapp_<sbl>.txt", "interlinear_parsed.json", "intro_<mob>.txt", "sermons/summary.json"):
        assert real_name in skill_txt
