#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Orchestrateur de vérification en lecture seule pour tout le dépôt SolaScriptura.

Exécute les portes qualité racine, Evangile/, CoramDeo/ et (en option) la suite
Web Chrome CDP sans écrire aucun fichier dans le dépôt.

Usage :
    python -B scripts/verify_all.py                # Hygiène + Evangile + CoramDeo + pytest
    python -B scripts/verify_all.py --all          # Tout (inclut node tests/test_shared_web.mjs)
    python -B scripts/verify_all.py --fast         # Saute les suites pytest
    python -B scripts/verify_all.py --web          # Ajoute node tests/test_shared_web.mjs
    python -B scripts/verify_all.py --strict-worktree-eol  # Exige 0 CRLF sur tout le worktree
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tokenize
import urllib.parse


REPO_ROOT = Path(__file__).resolve().parent.parent
TEXT_EXTENSIONS = {
    ".py", ".html", ".htm", ".css", ".js", ".mjs", ".json", ".md", ".yml", ".yaml", ".txt",
}
TEXT_FILENAMES = {".gitattributes", ".gitignore", "LICENSE"}
LINT_SUPPRESS_RE = re.compile(
    r"^#\s*(?:" + "no" + "qa" + r"(?:\s*:|\s*$)|type:\s*ignore\b|pylint:\s*disable\b)",
    re.I,
)


class _GateFailure(Exception):
    """Erreur structurée levée par une porte interne."""


class _IndexHtmlParser(HTMLParser):
    """Analyseur HTML minimal collectant ids, ancres et liens locaux d'une page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.empty_ids: int = 0
        self.refs: list[tuple[str, str]] = []
        self.color_scheme: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if "id" in attr_map:
            val = attr_map["id"].strip()
            if not val:
                self.empty_ids += 1
            else:
                self.ids.append(val)
        if tag.lower() == "meta" and attr_map.get("name", "").lower() == "color-scheme":
            self.color_scheme = attr_map.get("content", "").strip()
        for key in ("href", "src"):
            if key in attr_map and attr_map[key].strip():
                self.refs.append((key, attr_map[key].strip()))
        if "srcset" in attr_map and attr_map["srcset"].strip():
            for candidate in attr_map["srcset"].split(","):
                url = candidate.strip().split()[0] if candidate.strip() else ""
                if url:
                    self.refs.append(("srcset", url))


def _exists_case_sensitive(path: Path, dir_cache: dict[Path, set[str]]) -> bool:
    """Vérifie qu'un chemin existe avec la casse exacte (y compris sous Windows)."""
    norm = path.resolve()
    if not norm.exists():
        return False
    parts: list[tuple[Path, str]] = []
    cur = norm
    while True:
        parent = cur.parent
        name = cur.name
        if not name or parent == cur:
            break
        parts.append((parent, name))
        cur = parent
    for parent, name in reversed(parts):
        entries = dir_cache.get(parent)
        if entries is None:
            try:
                entries = set(os.listdir(parent))
            except OSError:
                entries = set()
            dir_cache[parent] = entries
        if name not in entries:
            return False
    return True


def _is_text_file(p: Path) -> bool:
    return p.suffix.lower() in TEXT_EXTENSIONS or p.name in TEXT_FILENAMES


def _git_bytes(args: list[str]) -> bytes:
    return subprocess.check_output(["git", *args], cwd=REPO_ROOT)


def _check_hygiene_eol_bom(strict_worktree_eol: bool) -> str:
    """Vérifie 0 BOM sur tous les fichiers texte, 0 CRLF dans l'index et sur les fichiers actifs."""
    tracked_raw = _git_bytes(["ls-files", "-z"])
    tracked = [item.decode("utf-8") for item in tracked_raw.split(b"\x00") if item]

    status_raw = _git_bytes(["status", "--porcelain", "-z", "-uall"])
    modified_or_new: set[str] = set()
    deleted: set[str] = set()
    entries = status_raw.split(b"\x00")
    i = 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if not entry:
            continue
        code = entry[:2].decode("ascii", errors="replace")
        rel = entry[3:].decode("utf-8")
        if code.startswith("R") or code.startswith("C"):
            i += 1  # saute l'ancien nom en cas de renommage
        if "D" in code:
            deleted.add(rel)
        else:
            modified_or_new.add(rel)

    all_candidates = sorted((set(tracked) | modified_or_new) - deleted)
    bom_hits: list[str] = []
    lf_required_crlf: list[str] = []
    checked_bom = 0
    checked_lf = 0

    strict_lf_exts = {".py", ".css", ".js", ".mjs", ".yml", ".yaml"}
    strict_lf_names = {".gitattributes", ".gitignore", "LICENSE", "README.md", "index.html", "SKILL.md"}

    for rel in all_candidates:
        p = REPO_ROOT / rel
        if not p.is_file() or not _is_text_file(p):
            continue
        raw = p.read_bytes()
        checked_bom += 1
        if raw.startswith(b"\xef\xbb\xbf"):
            bom_hits.append(rel)
        must_be_lf = (
            rel in modified_or_new
            or p.suffix.lower() in strict_lf_exts
            or p.name in strict_lf_names
        )
        if must_be_lf:
            checked_lf += 1
            if b"\r" in raw:
                lf_required_crlf.append(rel)

    # Index Git et (si demande) worktree complet via git ls-files --eol
    eol_out = _git_bytes(["ls-files", "--eol"]).decode("utf-8", errors="replace")
    index_crlf: list[str] = []
    worktree_crlf: list[str] = []
    for line in eol_out.splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2:
            continue
        meta, rel = parts
        if "i/crlf" in meta or "i/mixed" in meta:
            index_crlf.append(rel)
        if "w/crlf" in meta or "w/mixed" in meta:
            worktree_crlf.append(rel)

    errors: list[str] = []
    if bom_hits:
        errors.append(f"{len(bom_hits)} BOM UTF-8 (ex. {bom_hits[0]})")
    if index_crlf:
        errors.append(f"{len(index_crlf)} i/crlf dans l'index Git (ex. {index_crlf[0]})")
    if lf_required_crlf:
        errors.append(f"{len(lf_required_crlf)} CRLF sur fichiers actifs/code (ex. {lf_required_crlf[0]})")
    if strict_worktree_eol and worktree_crlf:
        errors.append(f"{len(worktree_crlf)} w/crlf dans le worktree (ex. {worktree_crlf[0]})")
    if errors:
        raise _GateFailure("; ".join(errors))

    wt_note = "0 w/crlf" if not worktree_crlf else f"{len(worktree_crlf)} w/crlf historiques non modifiés"
    return f"{checked_bom} textes (0 BOM), 0 i/crlf, {checked_lf} actifs/code en LF ({wt_note})"


def _check_gitattributes_and_skills() -> str:
    """Vérifie .gitattributes racine et le frontmatter LF de tous les SKILL.md."""
    ga_path = REPO_ROOT / ".gitattributes"
    if not ga_path.is_file():
        raise _GateFailure(".gitattributes racine absent")
    ga = ga_path.read_text(encoding="utf-8")
    if not re.search(r"^\* text=auto eol=lf$", ga, re.M):
        raise _GateFailure(".gitattributes racine ne contient pas '* text=auto eol=lf'")
    required_bins = ("*.pdf", "*.png", "*.webp", "*.avif", "*.jpg", "*.jpeg", "*.woff2", "*.ico", "*.ttf")
    missing_bins = [ext for ext in required_bins if f"{ext} binary" not in ga]
    if missing_bins:
        raise _GateFailure(f".gitattributes omet binary pour : {', '.join(missing_bins)}")

    skills = sorted(p for p in REPO_ROOT.rglob("SKILL.md") if ".git" not in p.parts)
    if not skills:
        raise _GateFailure("Aucun SKILL.md trouvé")
    skill_errors: list[str] = []
    for sk in skills:
        raw = sk.read_bytes()
        rel = sk.relative_to(REPO_ROOT).as_posix()
        if raw.startswith(b"\xef\xbb\xbf"):
            skill_errors.append(f"{rel}: BOM présent")
        if not raw.startswith(b"---\n"):
            skill_errors.append(f"{rel}: ne débute pas par '---\\n'")
        if b"\r" in raw:
            skill_errors.append(f"{rel}: contient CR/CRLF")
        txt = raw.decode("utf-8")
        if not re.search(r"^name:\s*\S+", txt, re.M) or not re.search(r"^description:\s*\S+", txt, re.M):
            skill_errors.append(f"{rel}: frontmatter name/description incomplet")
    if skill_errors:
        raise _GateFailure("; ".join(skill_errors))
    return f".gitattributes conforme, {len(skills)}/{len(skills)} SKILL.md en LF strict"


def _check_zero_lint_suppressions() -> str:
    """Vérifie l'absence de directive de suppression lint dans tous les fichiers .py du dépôt."""
    py_files = sorted(
        p for p in REPO_ROOT.rglob("*.py")
        if ".git" not in p.parts and "__pycache__" not in p.parts
    )
    hits: list[str] = []
    for py in py_files:
        src = py.read_text(encoding="utf-8")
        try:
            tokens = tokenize.generate_tokens(io.StringIO(src).readline)
            for tok in tokens:
                if tok.type == tokenize.COMMENT and LINT_SUPPRESS_RE.match(tok.string):
                    rel = py.relative_to(REPO_ROOT).as_posix()
                    hits.append(f"{rel}:{tok.start[0]} ({tok.string.strip()})")
        except tokenize.TokenError as exc:
            rel = py.relative_to(REPO_ROOT).as_posix()
            hits.append(f"{rel}: TokenError {exc}")
    if hits:
        raise _GateFailure(f"{len(hits)} suppression(s) lint : {', '.join(hits[:5])}")
    return f"{len(py_files)} scripts Python vérifiés, 0 directive de suppression lint"


def _check_root_index_html() -> str:
    """Valide marqueurs SS:*, color-scheme, liens (casse stricte) et ancres de index.html racine."""
    idx_path = REPO_ROOT / "index.html"
    txt = idx_path.read_text(encoding="utf-8")

    errors: list[str] = []
    head_m = re.search(r"<!-- SS:HEAD:START -->([\s\S]*?)<!-- SS:HEAD:END -->", txt)
    if not head_m or "assets/nav.css" not in head_m.group(1) or "Evangile/assets/evangile.css" not in head_m.group(1):
        errors.append("SS:HEAD incomplet")
    bar_m = re.search(r"<!-- SS:BAR:START -->([\s\S]*?)<!-- SS:BAR:END -->", txt)
    if not bar_m or 'class="ss-skip"' not in bar_m.group(1) or 'class="ss-bar"' not in bar_m.group(1):
        errors.append("SS:BAR incomplet")
    scr_m = re.search(r"<!-- SS:SCRIPT:START -->([\s\S]*?)<!-- SS:SCRIPT:END -->", txt)
    if not scr_m or "assets/nav.js" not in scr_m.group(1) or "Evangile/assets/evangile.js" not in scr_m.group(1):
        errors.append("SS:SCRIPT incomplet")

    parser = _IndexHtmlParser()
    parser.feed(txt)

    if parser.color_scheme != "dark light":
        errors.append(f'meta color-scheme="{parser.color_scheme}" (attendu "dark light")')
    if parser.empty_ids:
        errors.append(f"{parser.empty_ids} id vide(s)")
    seen_ids: set[str] = set()
    dup_ids: list[str] = []
    for ident in parser.ids:
        if ident in seen_ids:
            dup_ids.append(ident)
        seen_ids.add(ident)
    if dup_ids:
        errors.append(f"id dupliqué(s) : {', '.join(dup_ids[:5])}")

    dir_cache: dict[Path, set[str]] = {}
    target_id_cache: dict[Path, set[str]] = {idx_path.resolve(): seen_ids}
    local_links = 0
    anchors_checked = 0

    for attr, raw_url in parser.refs:
        if re.match(r"^(?:https?:|mailto:|tel:|data:)", raw_url, re.I):
            continue
        if raw_url.startswith("#"):
            frag = raw_url[1:]
            anchors_checked += 1
            if frag not in seen_ids:
                errors.append(f"ancre intra-page introuvable : #{frag}")
            continue
        path_part, _, frag = raw_url.partition("#")
        decoded = urllib.parse.unquote(path_part)
        target = (REPO_ROOT / decoded).resolve()
        local_links += 1
        if not target.is_relative_to(REPO_ROOT) or not _exists_case_sensitive(target, dir_cache):
            errors.append(f"lien local brisé ou mauvaise casse ({attr}) : {raw_url}")
            continue
        if frag and target.suffix.lower() in {".html", ".htm"}:
            anchors_checked += 1
            t_ids = target_id_cache.get(target)
            if t_ids is None:
                tp = _IndexHtmlParser()
                tp.feed(target.read_text(encoding="utf-8"))
                t_ids = set(tp.ids)
                target_id_cache[target] = t_ids
            if frag not in t_ids:
                errors.append(f"ancre inter-page introuvable : {raw_url}")

    if errors:
        raise _GateFailure("; ".join(errors[:6]))
    return f"SS:* OK, {len(seen_ids)} ids uniques, {local_links} liens locaux (casse stricte), {anchors_checked} ancres"


def _rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = sorted((_rel_luminance(c1), _rel_luminance(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _parse_ev_vars(block: str) -> dict[str, str]:
    return dict(re.findall(r"(--ev-[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{3,6})\b", block))


def _check_wcag_contrast() -> str:
    """Vérifie le contraste WCAG 2.2 AA (>= 4,5:1) sur PLAN_PDF_CSS et les thèmes evangile.css."""
    failures: list[str] = []
    checks = 0

    # 1. PLAN_PDF_CSS dans Evangile/.agents/skills/etude-livre/scripts/etude_livre.py
    etude_py = (REPO_ROOT / "Evangile/.agents/skills/etude-livre/scripts/etude_livre.py").read_text(encoding="utf-8")
    m_plan = re.search(r'PLAN_PDF_CSS\s*=\s*"""([\s\S]*?)"""', etude_py)
    if not m_plan:
        raise _GateFailure("PLAN_PDF_CSS introuvable dans etude_livre.py")
    plan_css = m_plan.group(1)
    for sel, color in re.findall(r"([a-zA-Z0-9_.,\s>-]+)\{[^}]*?(?<![-\w])color\s*:\s*(#[0-9a-fA-F]{3,6})\b", plan_css):
        r = _contrast_ratio(color, "#ffffff")
        checks += 1
        if r < 4.5:
            failures.append(f"PLAN_PDF_CSS {sel.strip()} ({color} sur #ffffff) = {r:.2f}:1 < 4.5")

    # 2. Thèmes écran, contraste élevé et impression dans Evangile/assets/evangile.css
    ev_css = (REPO_ROOT / "Evangile/assets/evangile.css").read_text(encoding="utf-8")
    m_root = re.search(r":root\s*\{([^}]+)\}", ev_css)
    m_sep = re.search(r'html\[data-ss-theme="sepia"\]\s*\{([^}]+)\}', ev_css)
    m_lig = re.search(r'html\[data-ss-theme="light"\]\s*\{([^}]+)\}', ev_css)
    m_hc = re.search(r"@media \(prefers-contrast: more\)\s*\{([\s\S]*?)\n\}", ev_css)
    m_prn = re.search(r"@media print\s*\{[\s\S]*?:root[^{]*\{([^}]+)\}", ev_css)
    if m_root is None or m_sep is None or m_lig is None or m_hc is None or m_prn is None:
        raise _GateFailure("Blocs de thèmes incomplets dans Evangile/assets/evangile.css")

    base = _parse_ev_vars(m_root.group(1))
    sepia = {**base, **_parse_ev_vars(m_sep.group(1))}
    light = {**base, **_parse_ev_vars(m_lig.group(1))}
    prn = {**base, **_parse_ev_vars(m_prn.group(1))}

    hc_body = m_hc.group(1)
    m_hc_dark = re.search(r":root:not\([^)]+\)[^{]*\{([^}]+)\}", hc_body)
    m_hc_sep = re.search(r'html\[data-ss-theme="sepia"\]\s*\{([^}]+)\}', hc_body)
    m_hc_lig = re.search(r'html\[data-ss-theme="light"\]\s*\{([^}]+)\}', hc_body)
    if m_hc_dark is None or m_hc_sep is None or m_hc_lig is None:
        raise _GateFailure("prefers-contrast: more ne couvre pas les 3 thèmes (dark/sepia/light)")

    themes = {
        "dark": base,
        "sepia": sepia,
        "light": light,
        "hc-dark": {**base, **_parse_ev_vars(m_hc_dark.group(1))},
        "hc-sepia": {**sepia, **_parse_ev_vars(m_hc_sep.group(1))},
        "hc-light": {**light, **_parse_ev_vars(m_hc_lig.group(1))},
        "print": prn,
    }
    fg_tokens = ("--ev-ink", "--ev-ink-strong", "--ev-ink-soft", "--ev-ink-muted", "--ev-accent", "--ev-accent-bright", "--ev-amber")
    bg_tokens = ("--ev-bg", "--ev-bg-1", "--ev-bg-2", "--ev-bg-3")

    for tname, v in themes.items():
        for fg in fg_tokens:
            for bg in bg_tokens:
                r = _contrast_ratio(v[fg], v[bg])
                checks += 1
                if r < 4.5:
                    failures.append(f"{tname} {fg}/{bg} = {r:.2f}:1 < 4.5")
        for fg, bg, thresh in (
            ("--ev-on-accent", "--ev-accent", 4.5),
            ("--ev-on-deep", "--ev-accent-deep", 4.5),
            ("--ev-focus", "--ev-bg", 4.5),
            ("--ev-border-ui", "--ev-bg", 3.0),
        ):
            r = _contrast_ratio(v[fg], v[bg])
            checks += 1
            if r < thresh:
                failures.append(f"{tname} {fg}/{bg} = {r:.2f}:1 < {thresh}")

    if failures:
        raise _GateFailure("; ".join(failures[:6]))
    return f"{checks} paires WCAG 2.2 AA vérifiées (PLAN_PDF_CSS + 7 profils de thèmes), 0 échec"


def _run_subprocess(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=300,
    )


def _check_evangile_nav() -> str:
    script = REPO_ROOT / "Evangile/.agents/skills/etude-livre/scripts/nav_evangile.py"
    cp = _run_subprocess([sys.executable, "-B", str(script), "--evangile-dir", "Evangile", "--dry-run"], REPO_ROOT)
    out = (cp.stdout + "\n" + cp.stderr).strip()
    if cp.returncode != 0:
        raise _GateFailure(f"exit {cp.returncode}: {out.splitlines()[-1] if out else ''}")
    if "0 modifies" not in out:
        raise _GateFailure(f"nav_evangile dry-run signale des modifications : {out}")
    return out.splitlines()[-1]


def _check_evangile_27_books() -> str:
    ev_dir = REPO_ROOT / "Evangile"
    script = ev_dir / ".agents/skills/etude-livre/scripts/etude_livre.py"
    book_dirs = sorted(p for p in ev_dir.iterdir() if p.is_dir() and re.match(r"^\d{2} - ", p.name))
    if len(book_dirs) != 27:
        raise _GateFailure(f"{len(book_dirs)} dossiers de livres trouvés sous Evangile/ (attendu 27)")

    failed: list[str] = []
    with tempfile.TemporaryDirectory(prefix="ss-verify-ev-") as tmp:
        for bdir in book_dirs:
            rank = int(bdir.name[:2])
            book_num = str(39 + rank)  # 01 -> 40 (Matthieu) .. 27 -> 66 (Apocalypse)
            out_json = Path(tmp) / f"verify-{rank:02d}.json"
            cp = _run_subprocess(
                [sys.executable, "-B", str(script), "verify", "--book", book_num, "--book-dir", str(bdir), "--output", str(out_json)],
                REPO_ROOT,
            )
            if cp.returncode != 0:
                failed.append(f"{bdir.name} (exit {cp.returncode})")
                continue
            if out_json.is_file():
                data = json.loads(out_json.read_text(encoding="utf-8"))
                if not data.get("passed", False) or data.get("errors_count", 0) != 0:
                    failed.append(f"{bdir.name} (errors={data.get('errors_count')})")
    if failed:
        raise _GateFailure(f"{len(failed)}/27 livres en échec : {', '.join(failed[:5])}")
    return "27/27 livres validés (exit 0, 0 erreur)"


def _make_cmd_gate(cmd: list[str], cwd: Path) -> Callable[[], str]:
    def _runner() -> str:
        cp = _run_subprocess(cmd, cwd)
        lines = [ln.strip() for ln in (cp.stdout + "\n" + cp.stderr).splitlines() if ln.strip()]
        tail = lines[-1] if lines else "(sortie vide)"
        if cp.returncode != 0:
            snippet = " | ".join(lines[-3:]) if lines else f"exit {cp.returncode}"
            raise _GateFailure(f"exit {cp.returncode}: {snippet}")
        return tail
    return _runner


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="verify_all.py",
        description="Vérification complète en lecture seule du dépôt SolaScriptura.",
    )
    parser.add_argument("--all", action="store_true", help="Exécute toutes les portes (Python + pytest + suite Web Chrome CDP).")
    parser.add_argument("--web", action="store_true", help="Ajoute l'exécution de node tests/test_shared_web.mjs.")
    parser.add_argument("--fast", action="store_true", help="Saute les suites pytest pour une vérification rapide.")
    parser.add_argument("--strict-worktree-eol", action="store_true", help="Exige 0 w/crlf sur l'ensemble du worktree Git (mode CI / clone neuf).")
    parser.add_argument("--fail-fast", action="store_true", help="Interrompt l'exécution dès le premier échec.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8")

    args = parse_args(sys.argv[1:] if argv is None else argv)
    run_pytest = not args.fast
    run_web = args.all or args.web

    py = [sys.executable, "-B"]
    cd_root = REPO_ROOT / "CoramDeo"

    gates: list[tuple[str, Callable[[], str]]] = [
        ("Racine · Hygiène BOM / fins de ligne LF", lambda: _check_hygiene_eol_bom(args.strict_worktree_eol)),
        ("Racine · .gitattributes et SKILL.md (LF)", _check_gitattributes_and_skills),
        ("Racine · Zéro directive de suppression lint (.py)", _check_zero_lint_suppressions),
        ("Racine · index.html (SS:*, color-scheme, liens, ancres)", _check_root_index_html),
        ("Racine · Contrastes WCAG 2.2 AA (PLAN_PDF_CSS + thèmes)", _check_wcag_contrast),
        ("Evangile · nav_evangile.py --dry-run", _check_evangile_nav),
        ("Evangile · etude_livre.py verify (27/27 livres)", _check_evangile_27_books),
    ]
    if run_pytest:
        gates.append((
            "Evangile · pytest test_evangile.py",
            _make_cmd_gate(
                [*py, "-m", "pytest", "-p", "no:cacheprovider", "-q", "Evangile/.agents/skills/etude-livre/scripts/tests/test_evangile.py"],
                REPO_ROOT,
            ),
        ))

    gates.extend([
        ("CoramDeo · G1 pages.py --selftest", _make_cmd_gate([*py, "tools/pages.py", "--selftest"], cd_root)),
        ("CoramDeo · G2 sources.py --selftest", _make_cmd_gate([*py, "tools/sources.py", "--selftest"], cd_root)),
        ("CoramDeo · G3a sermon-research generate-pdf --selftest", _make_cmd_gate([*py, ".claude/skills/sermon-research/assets/generate-pdf.py", "--selftest"], cd_root)),
        ("CoramDeo · G3b sermon-series generate-pdf --selftest", _make_cmd_gate([*py, ".claude/skills/sermon-series/assets/generate-pdf.py", "--selftest"], cd_root)),
        ("CoramDeo · G4 check.py --strict", _make_cmd_gate([*py, "tools/check.py", "--strict"], cd_root)),
        ("CoramDeo · G5 modernize.py --check", _make_cmd_gate([*py, "tools/modernize.py", "--check"], cd_root)),
        ("CoramDeo · G6 nav.py --check", _make_cmd_gate([*py, "tools/nav.py", "--check"], cd_root)),
    ])
    if run_pytest:
        gates.append((
            "CoramDeo · pytest test_coramdeo.py",
            _make_cmd_gate(
                [*py, "-m", "pytest", "-p", "no:cacheprovider", "-q", "tools/tests/test_coramdeo.py"],
                cd_root,
            ),
        ))
    if run_web:
        gates.append((
            "Web · node tests/test_shared_web.mjs (Chrome CDP)",
            _make_cmd_gate(["node", "tests/test_shared_web.mjs"], REPO_ROOT),
        ))

    t0 = time.monotonic()
    passed = 0
    failed_list: list[tuple[str, str]] = []

    for name, fn in gates:
        gt0 = time.monotonic()
        try:
            detail = fn()
            dt = time.monotonic() - gt0
            passed += 1
            print(f"[PASS] ({dt:4.1f}s) {name} — {detail}")
        except (_GateFailure, subprocess.SubprocessError, OSError, ValueError, KeyError) as exc:
            dt = time.monotonic() - gt0
            msg = str(exc)
            failed_list.append((name, msg))
            print(f"[FAIL] ({dt:4.1f}s) {name} — {msg}", file=sys.stderr)
            if args.fail_fast:
                break

    total_dt = time.monotonic() - t0
    total_run = passed + len(failed_list)
    print(f"\nRésumé SolaScriptura : {passed}/{total_run} portes réussies en {total_dt:.1f}s.")
    if failed_list:
        print("Portes en échec :", file=sys.stderr)
        for fname, fmsg in failed_list:
            print(f"  - {fname} : {fmsg}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
