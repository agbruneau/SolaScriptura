#!/usr/bin/env node
/* ==========================================================================
   Sola Scriptura : Suite de verification automatisee de la couche Web partagee
   Execution : node tests/test_shared_web.mjs
   Zero dependance npm : Node.js >= 22 (WebSocket/fetch natifs) + Chrome CDP + Python PyMuPDF/Pillow.
   ========================================================================== */

import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');
const TEMP_DIR = path.join(os.tmpdir(), 'fix-shared');
fs.mkdirSync(TEMP_DIR, { recursive: true });

const results = [];
let failures = 0;

async function runCheck(name, fn) {
  try {
    const detail = await fn();
    results.push({ name, ok: true, detail: detail || 'OK' });
    console.log(`[PASS] ${name}${detail ? ' — ' + detail : ''}`);
  } catch (err) {
    failures++;
    results.push({ name, ok: false, detail: err.message });
    console.error(`[FAIL] ${name} — ${err.message}`);
  }
}

/* --------------------------------------------------------------------------
   Serveur HTTP local statique (mime types exacts, decodage UTF-8)
   -------------------------------------------------------------------------- */
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.pdf': 'application/pdf',
};

function startStaticServer() {
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      try {
        const u = new URL(req.url, 'http://127.0.0.1');
        if (u.pathname === '/favicon.ico') {
          res.writeHead(204);
          res.end();
          return;
        }
        let relPath = decodeURIComponent(u.pathname).replace(/^\/+/, '');
        if (!relPath || relPath.endsWith('/')) relPath += 'index.html';
        const full = path.resolve(REPO_ROOT, relPath);
        if (!full.startsWith(REPO_ROOT) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {
          res.writeHead(404);
          res.end('Not found');
          return;
        }
        const ext = path.extname(full).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
        fs.createReadStream(full).pipe(res);
      } catch (e) {
        res.writeHead(500);
        res.end(String(e));
      }
    });
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, baseUrl: `http://127.0.0.1:${addr.port}` });
    });
  });
}

/* --------------------------------------------------------------------------
   Client Chrome DevTools Protocol (CDP) minimal sans dependance externe
   -------------------------------------------------------------------------- */
function findChrome() {
  const candidates = [
    process.env.CHROME_BIN,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    path.join(process.env.LOCALAPPDATA || '', 'Google\\Chrome\\Application\\chrome.exe'),
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  throw new Error('Chrome introuvable (definir CHROME_BIN).');
}

async function launchChrome() {
  const chromePath = findChrome();
  const profileDir = fs.mkdtempSync(path.join(TEMP_DIR, 'cdp-profile-'));
  const port = 9222 + Math.floor(Math.random() * 1000);
  const chromeArgs = [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-extensions',
    '--disable-background-networking',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profileDir}`,
  ];
  if (process.platform === 'linux') {
    chromeArgs.push('--no-sandbox', '--disable-dev-shm-usage');
  }
  chromeArgs.push('about:blank');
  const proc = spawn(chromePath, chromeArgs, { stdio: 'ignore' });

  let versionInfo = null;
  const deadline = Date.now() + 15000;
  while (Date.now() < deadline) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (r.ok) {
        versionInfo = await r.json();
        break;
      }
    } catch {
      /* demarrage en cours */
    }
    await new Promise((r) => setTimeout(r, 120));
  }
  if (!versionInfo) {
    proc.kill();
    throw new Error('Echec de connexion au port CDP de Chrome.');
  }
  return { proc, port, profileDir, version: versionInfo.Browser };
}

class CDPClient {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
  }

  async connect() {
    this.ws = new WebSocket(this.wsUrl);
    await new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', reject, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(String(ev.data));
      if (msg.id) {
        const p = this.pending.get(msg.id);
        if (p) {
          this.pending.delete(msg.id);
          if (msg.error) p.reject(new Error(`CDP ${msg.error.code}: ${msg.error.message}`));
          else p.resolve(msg.result);
        }
      } else if (msg.method) {
        const handlers = this.listeners.get(msg.method) || [];
        for (const h of handlers) h(msg.params);
      }
    });
  }

  on(method, fn) {
    if (!this.listeners.has(method)) this.listeners.set(method, []);
    this.listeners.get(method).push(fn);
  }

  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  async eval(expression) {
    const res = await this.send('Runtime.evaluate', {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    if (res.exceptionDetails) {
      throw new Error(`JS exception: ${res.exceptionDetails.text} ${JSON.stringify(res.exceptionDetails.exception || {})}`);
    }
    return res.result ? res.result.value : undefined;
  }

  async navigate(url) {
    const loaded = new Promise((resolve) => {
      const handler = () => {
        const arr = this.listeners.get('Page.loadEventFired') || [];
        const idx = arr.indexOf(handler);
        if (idx >= 0) arr.splice(idx, 1);
        resolve();
      };
      this.on('Page.loadEventFired', handler);
    });
    await this.send('Page.navigate', { url });
    await loaded;
    await new Promise((r) => setTimeout(r, 150));
  }

  async setViewport(width, height = 900) {
    await this.send('Emulation.setDeviceMetricsOverride', {
      width,
      height,
      deviceScaleFactor: 1,
      mobile: width <= 480,
    });
    await new Promise((r) => setTimeout(r, 60));
  }

  async pressKey(key, code, windowsVirtualKeyCode, modifiers = 0) {
    await this.send('Input.dispatchKeyEvent', {
      type: 'rawKeyDown',
      key,
      code,
      windowsVirtualKeyCode,
      nativeVirtualKeyCode: windowsVirtualKeyCode,
      modifiers,
    });
    await this.send('Input.dispatchKeyEvent', {
      type: 'keyUp',
      key,
      code,
      windowsVirtualKeyCode,
      nativeVirtualKeyCode: windowsVirtualKeyCode,
      modifiers,
    });
    await new Promise((r) => setTimeout(r, 40));
  }

  close() {
    if (this.ws) this.ws.close();
  }
}

async function openTab(port) {
  const r = await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' });
  const tab = await r.json();
  const cdp = new CDPClient(tab.webSocketDebuggerUrl);
  await cdp.connect();
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Network.enable');
  return { cdp, tabId: tab.id };
}

/* --------------------------------------------------------------------------
   Helpers d'analyse statique CSS / HTML
   -------------------------------------------------------------------------- */
function walkHtmlFiles(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === '.git' || entry.name === 'node_modules') continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walkHtmlFiles(full, out);
    else if (/\.html?$/i.test(entry.name)) out.push(full);
  }
  return out;
}

function extractCssClasses(cssText) {
  let txt = cssText.replace(/\/\*[\s\S]*?\*\//g, '');
  txt = txt.replace(/"[^"]*"|'[^']*'/g, '');
  txt = txt.replace(/url\([^)]*\)/g, '');
  txt = txt.replace(/\[[^\]]*\]/g, '');
  const out = [];
  const stack = [];
  let buf = '';
  for (let i = 0; i < txt.length; i++) {
    const ch = txt[i];
    if (ch === '{') {
      const header = buf.trim();
      buf = '';
      if (header.startsWith('@') && !header.startsWith('@font-face') && !header.startsWith('@page')) {
        stack.push('at');
      } else {
        out.push(header);
        stack.push('rule');
      }
    } else if (ch === '}') {
      buf = '';
      stack.pop();
    } else if (ch === ';') {
      buf = '';
    } else if (!stack.length || stack[stack.length - 1] === 'at') {
      buf += ch;
    }
  }
  const selectors = out.join('\n');
  const classes = new Set();
  for (const m of selectors.matchAll(/\.([a-zA-Z_-][a-zA-Z0-9_-]*)/g)) {
    classes.add(m[1]);
  }
  return classes;
}

/* --------------------------------------------------------------------------
   Suite principale
   -------------------------------------------------------------------------- */
async function main() {
  /* === PARTIE 1 : Controles statiques & hygiene === */
  await runCheck('Hygiene EOL LF sans BOM sur tous les fichiers modifies', () => {
    const ownedText = [
      '.gitattributes',
      '.gitignore',
      'LICENSE',
      'README.md',
      'index.html',
      'assets/nav.css',
      'assets/nav.js',
      'Evangile/assets/evangile.css',
      'Evangile/assets/evangile.js',
      'tests/test_shared_web.mjs',
    ];
    for (const rel of ownedText) {
      const raw = fs.readFileSync(path.join(REPO_ROOT, rel));
      assert.equal(raw[0] === 0xef && raw[1] === 0xbb && raw[2] === 0xbf, false, `BOM detecte dans ${rel}`);
      assert.equal(raw.includes(0x0d), false, `CR/CRLF detecte dans ${rel}`);
    }
    return `${ownedText.length}/${ownedText.length} fichiers LF UTF-8 sans BOM`;
  });

  await runCheck('Configuration .gitattributes, .gitignore, LICENSE, README.md, index.html', () => {
    const ga = fs.readFileSync(path.join(REPO_ROOT, '.gitattributes'), 'utf8');
    assert.match(ga, /^\* text=auto eol=lf$/m);
    for (const ext of ['*.pdf', '*.png', '*.webp', '*.avif', '*.jpg', '*.jpeg', '*.woff2', '*.ico', '*.ttf']) {
      assert.ok(ga.includes(`${ext} binary`), `.gitattributes omet ${ext} binary`);
    }
    const gi = fs.readFileSync(path.join(REPO_ROOT, '.gitignore'), 'utf8');
    for (const pat of ['* - Copie*', '*_temp.json', 'ruvector.db', '.env', 'NEG - *.md', 'JMA - *.md', 'NEG - MacArthur.pdf', '*.docx', '*.pptx', '.pytest_cache/', '__pycache__/', '*.pyc', '.ruff_cache/']) {
      assert.ok(gi.includes(pat), `.gitignore omet ${pat}`);
    }
    for (const doc of ['LICENSE', 'README.md']) {
      const txt = fs.readFileSync(path.join(REPO_ROOT, doc), 'utf8');
      for (const tok of ['assets/', 'Evangile/assets/', 'CoramDeo/assets/', '*.css', '*.js']) {
        assert.ok(txt.includes(tok), `${doc} omet ${tok}`);
      }
    }
    const idx = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
    assert.ok(idx.includes('<meta name="color-scheme" content="dark light">'));
    const headBlock = idx.match(/<!-- SS:HEAD:START -->([\s\S]*?)<!-- SS:HEAD:END -->/);
    assert.ok(headBlock && headBlock[1].includes('Evangile/assets/evangile.css'), 'evangile.css hors SS:HEAD');
    const barBlock = idx.match(/<!-- SS:BAR:START -->([\s\S]*?)<!-- SS:BAR:END -->/);
    assert.ok(barBlock && barBlock[1].includes('class="ss-skip"'), '.ss-skip hors SS:BAR');
    const scriptBlock = idx.match(/<!-- SS:SCRIPT:START -->([\s\S]*?)<!-- SS:SCRIPT:END -->/);
    assert.ok(scriptBlock && scriptBlock[1].includes('Evangile/assets/evangile.js'), 'evangile.js hors SS:SCRIPT');
    return 'regles Git, MIT et marqueurs SS:* conformes';
  });

  await runCheck('CoramDeo/indexPanorama.jpeg : 3754x1056 progressif <= 350 Ko', () => {
    const pyOut = execFileSync('python', [
      '-B',
      '-c',
      'import json; from pathlib import Path; from PIL import Image; p=Path(r"' +
        path.join(REPO_ROOT, 'CoramDeo', 'indexPanorama.jpeg').replace(/\\/g, '\\\\') +
        '"); im=Image.open(p); print(json.dumps({"size":p.stat().st_size,"w":im.size[0],"h":im.size[1],"fmt":im.format,"prog":bool(im.info.get("progressive"))}))',
    ], { encoding: 'utf8' });
    const info = JSON.parse(pyOut.trim());
    assert.equal(info.w, 3754);
    assert.equal(info.h, 1056);
    assert.equal(info.fmt, 'JPEG');
    assert.equal(info.prog, true);
    assert.ok(info.size <= 350000, `Taille ${info.size} > 350000 octets`);
    return `${info.w}x${info.h}, ${info.size} octets (${(info.size / 1024).toFixed(1)} Kio), progressif`;
  });

  await runCheck('CSS/JS : 0 classe morte, 0 bloc mobile .mots dans nav.css, repli 100vh, 0 code mort nav.js', () => {
    const htmlFiles = walkHtmlFiles(REPO_ROOT);
    const htmlClasses = new Set();
    for (const p of htmlFiles) {
      const txt = fs.readFileSync(p, 'utf8');
      for (const m of txt.matchAll(/class\s*=\s*["']([^"']+)["']/gi)) {
        for (const c of m[1].split(/\s+/)) if (c) htmlClasses.add(c);
      }
    }
    const jsDynamic = new Set([
      'ss-js', 'is-open', 'is-visible', 'is-active', 'ev-bar-hidden', 'is-hidden', 'ev-chip',
      'ss-bar__prefs', 'ss-prefs', 'ss-prefs__group', 'ss-prefs__label', 'ss-prefs__row',
      'ss-prefs__btn', 'ss-prefs__swatch', 'ss-prefs__swatch--dark', 'ss-prefs__swatch--sepia', 'ss-prefs__swatch--light',
      'ss-resume__info', 'ss-resume__kicker', 'ss-resume__title', 'ss-resume__actions', 'ss-resume__go', 'ss-resume__clear',
      'ss-crumb__rtime',
      'ss-modal', 'ss-modal__panel', 'ss-modal__head', 'ss-vh', 'ss-modal__input', 'ss-modal__close',
      'ss-modal__tabs', 'ss-modal__tab', 'ss-modal__resume', 'ss-modal__list', 'ss-modal__item',
      'ss-modal__main', 'ss-modal__name', 'ss-modal__meta', 'ss-modal__links', 'ss-modal__pill',
      'ss-modal__pill--primary', 'ss-modal__empty', 'ss-modal__foot', 'ss-top',
    ]);
    for (const rel of ['assets/nav.css', 'Evangile/assets/evangile.css']) {
      const css = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
      const classes = extractCssClasses(css);
      const dead = [...classes].filter((c) => !htmlClasses.has(c) && !jsDynamic.has(c));
      assert.deepEqual(dead, [], `Classes mortes dans ${rel}: ${dead.join(', ')}`);
    }
    const navCss = fs.readFileSync(path.join(REPO_ROOT, 'assets/nav.css'), 'utf8');
    assert.equal(navCss.includes('#mots-cles .mots tbody'), false, 'Bloc mobile .mots encore present dans nav.css');
    const navScreen = navCss.slice(0, navCss.indexOf('@media print')).replace(/\/\*[\s\S]*?\*\//g, '');
    assert.equal(navScreen.includes('!important'), false, 'nav.css contient un !important ecran');

    const evCss = fs.readFileSync(path.join(REPO_ROOT, 'Evangile/assets/evangile.css'), 'utf8');
    assert.ok(
      evCss.includes('max-block-size: calc(100vh - var(--ev-sticky-h) - 2rem);\n    max-block-size: calc(100dvh - var(--ev-sticky-h) - 2rem);'),
      'Repli 100vh absent avant 100dvh dans evangile.css'
    );
    const navJs = fs.readFileSync(path.join(REPO_ROOT, 'assets/nav.js'), 'utf8');
    assert.equal(navJs.includes('.reveal'), false, 'Code mort .reveal encore present dans nav.js');
    assert.equal(navJs.includes('header.nav'), false, 'Code mort header.nav encore present dans nav.js');
    assert.equal(navJs.includes("classList.contains('recherche')"), false, 'Code mort body.recherche dans nav.js');
    const evJs = fs.readFileSync(path.join(REPO_ROOT, 'Evangile/assets/evangile.js'), 'utf8');
    assert.ok(evJs.includes('function setupScrollspy(linkSelector)'), 'targetSelector encore present');
    return `${htmlFiles.length} HTML scannes, 0 classe morte, 0 !important ecran dans nav.css`;
  });

  /* === PARTIE 2 : Preuves runtime Chrome 159 CDP === */
  const { server, baseUrl } = await startStaticServer();
  const chrome = await launchChrome();
  console.log(`Chrome CDP connecte : ${chrome.version} (${baseUrl})`);

  const consoleErrors = [];
  const pageErrors = [];
  const failedRequests = [];

  try {
    const { cdp } = await openTab(chrome.port);
    cdp.on('Runtime.consoleAPICalled', (p) => {
      if (p.type === 'error') consoleErrors.push(p.args.map((a) => a.value || a.description).join(' '));
    });
    cdp.on('Runtime.exceptionThrown', (p) => {
      pageErrors.push(p.exceptionDetails.text || 'exception');
    });
    cdp.on('Network.responseReceived', (p) => {
      if (p.response.status >= 400 && p.response.url.startsWith(baseUrl)) {
        failedRequests.push(`${p.response.status} ${p.response.url}`);
      }
    });

    await cdp.setViewport(1280, 900);

    /* 1. XSS & Open Redirect localStorage['ss_last_read'] */
    await runCheck('Securite DOM : XSS javascript:/data: et //evil.example rejetes', async () => {
      await cdp.navigate(`${baseUrl}/index.html`);
      const payloads = [
        'javascript:alert(1)',
        'JaVaScRiPt:alert(document.domain)',
        'data:text/html,<script>alert(1)</script>',
        '//evil.example/phish',
        '../etc/passwd',
        'Evangile/%2e%2e/evil.html',
        'Evangile/foo\\bar.html',
      ];
      for (const bad of payloads) {
        await cdp.eval(`localStorage.setItem('ss_last_read', JSON.stringify(${JSON.stringify({ rel: bad, title: 'Payload' })}))`);
        await cdp.navigate(`${baseUrl}/index.html`);
        const res = await cdp.eval(`(() => {
          const slot = document.getElementById('ss-resume-slot');
          const go = slot ? slot.querySelector('.ss-resume__go') : null;
          document.querySelector('[data-ss-jump]').click();
          const modRes = document.querySelector('#ss-jump-modal .ss-modal__resume');
          const modLink = modRes ? modRes.querySelector('a') : null;
          const dlg = document.getElementById('ss-jump-modal');
          if (dlg && dlg.open) dlg.close();
          const dangerous = [...document.querySelectorAll('a[href]')].filter(a => {
            const h = (a.getAttribute('href') || '').trim();
            return /^(?:javascript|data|vbscript):/i.test(h) || h.startsWith('//');
          }).map(a => a.getAttribute('href'));
          return {
            slotHidden: slot ? slot.hidden : true,
            goHref: go ? go.getAttribute('href') : null,
            modHidden: modRes ? modRes.hidden : true,
            modHref: modLink ? modLink.getAttribute('href') : null,
            dangerous,
            storedAfter: localStorage.getItem('ss_last_read'),
          };
        })()`);
        assert.equal(res.slotHidden, true, `Payload accepte dans .ss-resume : ${bad}`);
        assert.equal(res.modHidden, true, `Payload accepte dans .ss-modal__resume : ${bad}`);
        assert.deepEqual(res.dangerous, [], `Lien dangereux present pour ${bad}`);
        assert.equal(res.storedAfter, null, `Entree toxique non purgee pour ${bad}`);
      }
      /* Verifier qu'un chemin percent-encode reel (10 - Ephesiens) passe */
      await cdp.navigate(`${baseUrl}/Evangile/10%20-%20%C3%89ph%C3%A9siens/index.html`);
      await cdp.navigate(`${baseUrl}/index.html`);
      const valid = await cdp.eval(`(() => {
        const slot = document.getElementById('ss-resume-slot');
        const go = slot ? slot.querySelector('.ss-resume__go') : null;
        return { hidden: slot.hidden, href: go ? go.getAttribute('href') : null };
      })()`);
      assert.equal(valid.hidden, false);
      assert.equal(valid.href, 'Evangile/10%20-%20%C3%89ph%C3%A9siens/index.html');
      await cdp.eval(`localStorage.removeItem('ss_last_read')`);
      return `${payloads.length}/7 payloads rejetes, chemin percent-encode valide accepte`;
    });

    /* 2. Modale <dialog> + focus trap + WAI-ARIA combobox + #ss-prefs-pop focusout */
    await runCheck('Accessibilite clavier : <dialog> showModal, Tab trap, combobox ARIA, prefs focusout', async () => {
      await cdp.navigate(`${baseUrl}/index.html`);
      const openInfo = await cdp.eval(`(() => {
        const btn = document.querySelector('[data-ss-jump]');
        btn.focus();
        btn.click();
        const dlg = document.getElementById('ss-jump-modal');
        const inp = document.getElementById('ss-modal-input');
        const list = document.getElementById('ss-modal-list');
        const firstOpt = list ? list.querySelector('.ss-modal__item') : null;
        return {
          tag: dlg ? dlg.tagName : null,
          open: dlg ? dlg.open : false,
          isModal: dlg ? dlg.matches(':modal') : false,
          role: inp ? inp.getAttribute('role') : null,
          expanded: inp ? inp.getAttribute('aria-expanded') : null,
          auto: inp ? inp.getAttribute('aria-autocomplete') : null,
          controls: inp ? inp.getAttribute('aria-controls') : null,
          listRole: list ? list.getAttribute('role') : null,
          optRole: firstOpt ? firstOpt.getAttribute('role') : null,
          optId: firstOpt ? firstOpt.id : null,
          optSel: firstOpt ? firstOpt.getAttribute('aria-selected') : null,
          activeIsInput: document.activeElement === inp,
        };
      })()`);
      assert.equal(openInfo.tag, 'DIALOG');
      assert.equal(openInfo.open, true);
      assert.equal(openInfo.isModal, true);
      assert.equal(openInfo.role, 'combobox');
      assert.equal(openInfo.expanded, 'true');
      assert.equal(openInfo.auto, 'list');
      assert.equal(openInfo.controls, 'ss-modal-list');
      assert.equal(openInfo.listRole, 'listbox');
      assert.equal(openInfo.optRole, 'option');
      assert.ok(openInfo.optId && openInfo.optId.startsWith('ss-modal-opt-'));
      assert.equal(openInfo.optSel, 'false');
      assert.equal(openInfo.activeIsInput, true);

      /* ArrowDown / ArrowUp */
      await cdp.pressKey('ArrowDown', 'ArrowDown', 40);
      const afterDown1 = await cdp.eval(`(() => {
        const inp = document.getElementById('ss-modal-input');
        const ad = inp.getAttribute('aria-activedescendant');
        const el = ad ? document.getElementById(ad) : null;
        return { ad, sel: el ? el.getAttribute('aria-selected') : null, active: el ? el.classList.contains('is-active') : false };
      })()`);
      assert.equal(afterDown1.ad, 'ss-modal-opt-0');
      assert.equal(afterDown1.sel, 'true');
      assert.equal(afterDown1.active, true);

      await cdp.pressKey('ArrowDown', 'ArrowDown', 40);
      const afterDown2 = await cdp.eval(`document.getElementById('ss-modal-input').getAttribute('aria-activedescendant')`);
      assert.equal(afterDown2, 'ss-modal-opt-1');

      await cdp.pressKey('ArrowUp', 'ArrowUp', 38);
      const afterUp = await cdp.eval(`document.getElementById('ss-modal-input').getAttribute('aria-activedescendant')`);
      assert.equal(afterUp, 'ss-modal-opt-0');

      /* Filtrage apostrophe typographique dans la modale */
      const modalApos = await cdp.eval(`(() => {
        const inp = document.getElementById('ss-modal-input');
        inp.value = "d\\u2019\\u00e9tudes";
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        const cCurly = document.querySelectorAll('#ss-modal-list .ss-modal__item').length;
        const adCurly = inp.getAttribute('aria-activedescendant');
        inp.value = "d'\\u00e9tudes";
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        const cStraight = document.querySelectorAll('#ss-modal-list .ss-modal__item').length;
        inp.value = '';
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        return { cCurly, cStraight, adCurly };
      })()`);
      assert.ok(modalApos.cCurly > 0 && modalApos.cCurly === modalApos.cStraight);
      assert.equal(modalApos.adCurly, 'ss-modal-opt-0');

      /* Confinement Tab sur le dernier element focusable et Shift+Tab sur le premier */
      await cdp.eval(`(() => {
        const dlg = document.getElementById('ss-jump-modal');
        const focusables = [...dlg.querySelectorAll('a[href], button:not([disabled]), input:not([disabled])')].filter(el => el.offsetParent !== null);
        focusables[focusables.length - 1].focus();
      })()`);
      await cdp.pressKey('Tab', 'Tab', 9, 0);
      const tabStayed = await cdp.eval(`(() => {
        const dlg = document.getElementById('ss-jump-modal');
        return { inside: dlg.contains(document.activeElement), activeId: document.activeElement.id };
      })()`);
      assert.equal(tabStayed.inside, true, 'Focus Tab echappe de #ss-jump-modal');
      assert.equal(tabStayed.activeId, 'ss-modal-input');

      await cdp.pressKey('Tab', 'Tab', 9, 8); /* Shift+Tab */
      const shiftTabStayed = await cdp.eval(`document.getElementById('ss-jump-modal').contains(document.activeElement)`);
      assert.equal(shiftTabStayed, true, 'Focus Shift+Tab echappe de #ss-jump-modal');

      /* Escape ferme la modale et restaure le focus */
      await cdp.pressKey('Escape', 'Escape', 27);
      const afterEsc = await cdp.eval(`(() => {
        const dlg = document.getElementById('ss-jump-modal');
        const trigger = document.querySelector('[data-ss-jump]');
        return { open: dlg.open, restored: document.activeElement === trigger };
      })()`);
      assert.equal(afterEsc.open, false);
      assert.equal(afterEsc.restored, true);

      /* Popover #ss-prefs-pop fermeture sur focusout */
      const prefsRes = await cdp.eval(`(() => {
        const btn = document.querySelector('.ss-bar__prefs');
        const pop = document.getElementById('ss-prefs-pop');
        btn.click();
        const opened = !pop.hidden && pop.contains(document.activeElement);
        document.querySelector('[data-ss-jump]').focus();
        const closedOnFocusOut = pop.hidden && btn.getAttribute('aria-expanded') === 'false';
        return { opened, closedOnFocusOut };
      })()`);
      assert.equal(prefsRes.opened, true);
      assert.equal(prefsRes.closedOnFocusOut, true, '#ss-prefs-pop reste ouvert apres focusout');
      return '<dialog> showModal + Tab/Shift+Tab + combobox ARIA + prefs focusout valides';
    });

    /* 3. Normalisation apostrophes + syncOrphanDividers */
    await runCheck('Filtrage client : apostrophe U+2019 et 0 .divider orphelin', async () => {
      await cdp.navigate(`${baseUrl}/index.html`);
      const homeFilter = await cdp.eval(`(() => {
        const inp = document.getElementById('filtre-texte');
        function countVis() {
          return document.querySelectorAll('[data-filtrable]:not(.is-hidden)').length;
        }
        inp.value = "l\\u2019\\u00c9glise";
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        const curly = countVis();
        inp.value = "l'\\u00c9glise";
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        const straight = countVis();

        /* Test evangile + "jude" */
        document.querySelector('[data-pole-filtre="evangile"]').click();
        inp.value = 'jude';
        inp.dispatchEvent(new Event('input', { bubbles: true }));

        function auditDividers() {
          const issues = [];
          const parents = new Set([...document.querySelectorAll('main .divider, main .ev-divider')].map(d => d.parentElement));
          for (const parent of parents) {
            if (parent.classList.contains('is-hidden')) continue;
            const vis = [...parent.children].filter(el => !el.classList.contains('is-hidden'));
            for (let i = 0; i < vis.length; i++) {
              const el = vis[i];
              const isDiv = el.classList.contains('divider') || el.classList.contains('ev-divider');
              if (!isDiv) continue;
              if (i === 0) issues.push('leading');
              if (i === vis.length - 1) issues.push('trailing');
              if (i > 0 && (vis[i - 1].classList.contains('divider') || vis[i - 1].classList.contains('ev-divider'))) issues.push('consecutive');
              if (i > 0 && vis[i - 1].classList.contains('pole-tete')) issues.push('under-pole-tete');
            }
          }
          return issues;
        }
        const judeCount = countVis();
        const judeIssues = auditDividers();

        /* Test 0 resultat */
        inp.value = 'zzzzaucunresultat';
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        const emptyVisDivs = document.querySelectorAll('main .divider:not(.is-hidden), main .ev-divider:not(.is-hidden)').length;

        /* Test pole coramdeo-nt */
        inp.value = '';
        document.querySelector('[data-pole-filtre="coramdeo-nt"]').click();
        const cdNtIssues = auditDividers();

        document.getElementById('filtre-effacer').click();
        return { curly, straight, judeCount, judeIssues, emptyVisDivs, cdNtIssues };
      })()`);
      assert.ok(homeFilter.curly > 0 && homeFilter.curly === homeFilter.straight, `Ecart apostrophe accueil: ${homeFilter.curly} vs ${homeFilter.straight}`);
      assert.ok(homeFilter.judeCount > 0);
      assert.deepEqual(homeFilter.judeIssues, [], `Dividers defectueux (evangile+jude): ${homeFilter.judeIssues}`);
      assert.equal(homeFilter.emptyVisDivs, 0, 'Divider visible sur 0 resultat');
      assert.deepEqual(homeFilter.cdNtIssues, [], `Dividers defectueux (coramdeo-nt): ${homeFilter.cdNtIssues}`);

      /* Test apostrophe sur portail Matthieu */
      await cdp.navigate(`${baseUrl}/Evangile/01%20-%20Matthieu/index.html`);
      const portalApos = await cdp.eval(`(() => {
        const inp = document.getElementById('ev-sermon-search');
        inp.value = "l\\u2019\\u00c9vangile";
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        const curly = document.querySelectorAll('li.sermon:not(.is-hidden)').length;
        inp.value = "l'\\u00c9vangile";
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        const straight = document.querySelectorAll('li.sermon:not(.is-hidden)').length;
        return { curly, straight };
      })()`);
      assert.ok(portalApos.curly > 0 && portalApos.curly === portalApos.straight);
      return `accueil=${homeFilter.curly}/${homeFilter.straight}, Matthieu=${portalApos.curly}/${portalApos.straight}, 0 divider orphelin`;
    });

    /* 4. Ancres profondes au chargement direct (3/3 inViewport: true) */
    await runCheck('Ancres profondes directes : #livre-27, #sermon-28, #reflexion dans viewport', async () => {
      const targets = [
        { url: `${baseUrl}/index.html#livre-27`, id: 'livre-27' },
        { url: `${baseUrl}/Evangile/01%20-%20Matthieu/index.html#sermon-28`, id: 'sermon-28' },
        { url: `${baseUrl}/Evangile/01%20-%20Matthieu/05-Matthieu-5/Recherche-MacArthur-Matthieu-5.html#reflexion`, id: 'reflexion' },
      ];
      const summary = [];
      for (const t of targets) {
        await cdp.navigate('about:blank');
        await cdp.navigate(t.url);
        await new Promise((r) => setTimeout(r, 200));
        const pos = await cdp.eval(`(() => {
          const el = document.getElementById(${JSON.stringify(t.id)});
          const r = el.getBoundingClientRect();
          const inViewport = r.top >= 0 && r.top < window.innerHeight;
          return { top: Math.round(r.top), vh: window.innerHeight, scrollY: Math.round(window.scrollY), inViewport };
        })()`);
        assert.equal(pos.inViewport, true, `#${t.id} hors viewport (top=${pos.top}, vh=${pos.vh})`);
        summary.push(`#${t.id}@${pos.top}px`);
      }
      return summary.join(', ');
    });

    /* 5. SVG <text class="renvoi"> & prefers-contrast: more & meta color-scheme */
    await runCheck('SVG .renvoi isole, meta color-scheme synchronise, prefers-contrast: more sur 3 themes', async () => {
      await cdp.navigate(`${baseUrl}/index.html`);
      const svgCt = await cdp.eval(`getComputedStyle(document.querySelector('svg text.renvoi')).containerType`);
      assert.equal(svgCt, 'normal', `SVG text.renvoi a container-type=${svgCt}`);

      const readThemeState = async () => cdp.eval(`(() => {
        const cs = getComputedStyle(document.body);
        const rootCs = getComputedStyle(document.documentElement);
        const meta = document.querySelector('meta[name="color-scheme"]');
        return {
          bg: cs.backgroundColor,
          ink: cs.color,
          meta: meta ? meta.getAttribute('content') : null,
          scheme: rootCs.colorScheme,
        };
      })()`);

      const normal = {};
      const more = {};
      for (const theme of ['dark', 'sepia', 'light']) {
        await cdp.eval(`document.querySelector('.ss-bar__prefs').click(); document.querySelector('[data-ss-set-theme="${theme}"]').click(); document.querySelector('.ss-bar__prefs').click();`);
        await cdp.send('Emulation.setEmulatedMedia', { media: 'screen', features: [{ name: 'prefers-contrast', value: 'no-preference' }] });
        normal[theme] = await readThemeState();
        const expectedMeta = theme === 'dark' ? 'dark' : 'light';
        assert.equal(normal[theme].meta, expectedMeta, `meta color-scheme non synchronise pour ${theme}`);

        await cdp.send('Emulation.setEmulatedMedia', { media: 'screen', features: [{ name: 'prefers-contrast', value: 'more' }] });
        more[theme] = await readThemeState();
        assert.notEqual(
          `${more[theme].bg}|${more[theme].ink}`,
          `${normal[theme].bg}|${normal[theme].ink}`,
          `prefers-contrast: more sans effet sur theme ${theme}`
        );
      }
      /* Reinitialiser en mode dark normal */
      await cdp.eval(`document.querySelector('.ss-bar__prefs').click(); document.querySelector('[data-ss-set-theme="dark"]').click(); document.querySelector('.ss-bar__prefs').click();`);
      await cdp.send('Emulation.setEmulatedMedia', { media: '', features: [] });
      return `dark (${normal.dark.bg}->${more.dark.bg}), sepia (${normal.sepia.bg}->${more.sepia.bg}), light (${normal.light.bg}->${more.light.bg})`;
    });

    /* 6. @media print + Page.printToPDF + PyMuPDF (48 versets + tableau GTY + 0 container-type) */
    await runCheck('@media print + Page.printToPDF : 48 versets Matthieu 5, tableau GTY, 0 container-type', async () => {
      const leafUrl = `${baseUrl}/Evangile/01%20-%20Matthieu/05-Matthieu-5/Recherche-MacArthur-Matthieu-5.html`;
      await cdp.navigate(leafUrl);

      const beforePrintClosed = await cdp.eval(`(() => {
        const p = document.querySelector('details.ev-passage-box');
        const s = document.querySelector('details.sources');
        return { passageOpen: p.open, sourcesOpen: s.open };
      })()`);
      assert.equal(beforePrintClosed.passageOpen, false);
      assert.equal(beforePrintClosed.sourcesOpen, false);

      await cdp.send('Emulation.setEmulatedMedia', { media: 'print', features: [] });
      await new Promise((r) => setTimeout(r, 120));
      const inPrint = await cdp.eval(`(() => {
        const badContainers = [...document.querySelectorAll('*')].filter(el => getComputedStyle(el).containerType === 'inline-size').map(el => el.className || el.tagName);
        const rootCs = getComputedStyle(document.documentElement);
        const p = document.querySelector('details.ev-passage-box');
        const s = document.querySelector('details.sources');
        return {
          badContainers,
          onAccent: rootCs.getPropertyValue('--ev-on-accent').trim(),
          focus: rootCs.getPropertyValue('--ev-focus').trim(),
          passageOpen: p.open,
          sourcesOpen: s.open,
        };
      })()`);
      assert.deepEqual(inPrint.badContainers, [], `container-type inline-size actif en print : ${inPrint.badContainers}`);
      assert.equal(inPrint.onAccent.toLowerCase(), '#ffffff');
      assert.equal(inPrint.focus.toLowerCase(), '#14110f');
      assert.equal(inPrint.passageOpen, true, 'ev-passage-box reste ferme en print');
      assert.equal(inPrint.sourcesOpen, true, 'sources reste ferme en print');

      /* Restaurer screen et verifier que les details sont refermes */
      await cdp.send('Emulation.setEmulatedMedia', { media: 'screen', features: [] });
      await new Promise((r) => setTimeout(r, 80));
      const restored = await cdp.eval(`(() => ({
        passageOpen: document.querySelector('details.ev-passage-box').open,
        sourcesOpen: document.querySelector('details.sources').open,
      }))()`);
      assert.equal(restored.passageOpen, false, 'ev-passage-box non restaure apres print');
      assert.equal(restored.sourcesOpen, false, 'sources non restaure apres print');

      /* Generation reelle Page.printToPDF (declenche beforeprint/afterprint natifs) */
      await cdp.send('Emulation.setEmulatedMedia', { media: '', features: [] });
      const pdfRes = await cdp.send('Page.printToPDF', { printBackground: false });
      const pdfPath = path.join(TEMP_DIR, 'print_matthieu_5.pdf');
      fs.writeFileSync(pdfPath, Buffer.from(pdfRes.data, 'base64'));

      const pyCheck = execFileSync('python', [
        '-B',
        '-c',
        'import json, pymupdf; doc=pymupdf.open(r"' +
          pdfPath.replace(/\\/g, '\\\\') +
          '"); txt="\\n".join(p.get_text("text") for p in doc); print(json.dumps({"pages":len(doc),"v1":"Voyant la foule" in txt,"v48":"Soyez donc parfaits" in txt,"gty2218":"2218" in txt,"gtyTable":"Grace to You" in txt or "Sermons" in txt}))',
      ], { encoding: 'utf8' });
      const pdfInfo = JSON.parse(pyCheck.trim());
      assert.equal(pdfInfo.v1, true, 'Verset 1 absent du PDF imprime');
      assert.equal(pdfInfo.v48, true, 'Verset 48 absent du PDF imprime');
      assert.equal(pdfInfo.gty2218, true, 'Code GTY 2218 absent du PDF imprime');
      assert.equal(pdfInfo.gtyTable, true, 'Tableau GTY absent du PDF imprime');

      /* Verifier aussi 0 container-type inline-size en print sur CoramDeo */
      await cdp.navigate(`${baseUrl}/CoramDeo/3%20-%20P%C3%A9r%C3%A9grination/59%20-%20Jacques/01%20-%20La%20joie%20au%20creuset%20de%20l%27%C3%A9preuve%20(Jacques%201.1-12)/index.html`);
      await cdp.send('Emulation.setEmulatedMedia', { media: 'print', features: [] });
      const cdContainers = await cdp.eval(`[...document.querySelectorAll('*')].filter(el => getComputedStyle(el).containerType === 'inline-size').length`);
      await cdp.send('Emulation.setEmulatedMedia', { media: '', features: [] });
      assert.equal(cdContainers, 0, 'container-type inline-size actif en print sur CoramDeo');
      return `${pdfInfo.pages} pages PDF, v.1..48 + tableau GTY presents, 0 container-type print`;
    });

    /* 7. Plancher >= 14 px, cibles >= 44 px, reduced-motion, reflow 320..1920 px */
    await runCheck('Typographie >= 14 px, cibles >= 44 px, reduced-motion et reflow 320..1920 px', async () => {
      const pagesToTest = [
        { name: 'index', url: `${baseUrl}/index.html` },
        { name: 'portal', url: `${baseUrl}/Evangile/01%20-%20Matthieu/index.html` },
        { name: 'leaf', url: `${baseUrl}/Evangile/01%20-%20Matthieu/05-Matthieu-5/Recherche-MacArthur-Matthieu-5.html` },
      ];
      const widths = [320, 390, 768, 1024, 1280, 1440, 1920];
      let overflowCount = 0;

      for (const pg of pagesToTest) {
        await cdp.navigate(pg.url);
        for (const w of widths) {
          await cdp.setViewport(w, 900);
          const ov = await cdp.eval(`document.documentElement.scrollWidth > window.innerWidth`);
          if (ov) overflowCount++;
          assert.equal(ov, false, `Debordement horizontal sur ${pg.name} a ${w}px`);
        }

        /* Verification plancher >= 14px a 1280px (y compris modale et popover ouverts) */
        await cdp.setViewport(1280, 900);
        const smallFonts = await cdp.eval(`(() => {
          document.querySelector('.ss-bar__prefs').click();
          const small = [];
          const checkVisible = (root) => {
            for (const el of root.querySelectorAll('*')) {
              if (el.closest('svg') || el.tagName === 'SUP' || el.tagName === 'SCRIPT' || el.tagName === 'STYLE') continue;
              if (el.classList.contains('vh') || el.classList.contains('ss-vh')) continue;
              const r = el.getBoundingClientRect();
              if (r.width === 0 || r.height === 0) continue;
              const hasDirectText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
              if (!hasDirectText) continue;
              const fs = parseFloat(getComputedStyle(el).fontSize);
              if (fs < 13.95) small.push({ sel: el.tagName + '.' + [...el.classList].join('.'), fs: Number(fs.toFixed(2)) });
            }
          };
          checkVisible(document.body);
          document.querySelector('.ss-bar__prefs').click();
          document.querySelector('[data-ss-jump]').click();
          checkVisible(document.getElementById('ss-jump-modal'));
          document.getElementById('ss-jump-modal').close();
          return small;
        })()`);
        assert.deepEqual(smallFonts, [], `Polices actives < 14px sur ${pg.name}: ${JSON.stringify(smallFonts.slice(0, 5))}`);
      }

      /* Cibles tactiles >= 44px sur les selecteurs audites (390px et 1280px) */
      for (const w of [390, 1280]) {
        await cdp.setViewport(w, 900);
        await cdp.navigate(`${baseUrl}/index.html`);
        const homeUnder44 = await cdp.eval(`(() => {
          const sels = ['.livre__titre-lien', '.maitre h3 a', '.logos a', '.e-titre a'];
          const bad = [];
          for (const sel of sels) {
            for (const el of document.querySelectorAll(sel)) {
              const r = el.getBoundingClientRect();
              if (r.width < 43.5 || r.height < 43.5) bad.push({ sel, w: Math.round(r.width), h: Math.round(r.height) });
            }
          }
          return bad;
        })()`);
        assert.deepEqual(homeUnder44, [], `Cibles < 44px sur index a ${w}px: ${JSON.stringify(homeUnder44.slice(0, 5))}`);

        await cdp.navigate(`${baseUrl}/Evangile/01%20-%20Matthieu/index.html`);
        const portalUnder44 = await cdp.eval(`(() => {
          const sels = ['.mouvements__lien', '.s-titre a'];
          const bad = [];
          for (const sel of sels) {
            for (const el of document.querySelectorAll(sel)) {
              const r = el.getBoundingClientRect();
              if (r.width < 43.5 || r.height < 43.5) bad.push({ sel, w: Math.round(r.width), h: Math.round(r.height) });
            }
          }
          return bad;
        })()`);
        assert.deepEqual(portalUnder44, [], `Cibles < 44px sur Matthieu a ${w}px: ${JSON.stringify(portalUnder44.slice(0, 5))}`);
      }

      /* prefers-reduced-motion: reduce sur .ss-prefs__btn et .ss-pager__extra a */
      await cdp.setViewport(1280, 900);
      await cdp.navigate(`${baseUrl}/Evangile/01%20-%20Matthieu/index.html`);
      await cdp.send('Emulation.setEmulatedMedia', { media: 'screen', features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
      const rmInfo = await cdp.eval(`(() => {
        document.querySelector('.ss-bar__prefs').click();
        const prefDur = getComputedStyle(document.querySelector('.ss-prefs__btn')).transitionDuration;
        document.querySelector('.ss-bar__prefs').click();
        const extraA = document.querySelector('.ss-pager__extra a');
        const extraDur = extraA ? getComputedStyle(extraA).transitionDuration : '0s';
        return { prefDur, extraDur };
      })()`);
      await cdp.send('Emulation.setEmulatedMedia', { media: '', features: [] });
      assert.equal(rmInfo.prefDur, '0s', `.ss-prefs__btn garde une transition: ${rmInfo.prefDur}`);
      assert.equal(rmInfo.extraDur, '0s', `.ss-pager__extra a garde une transition: ${rmInfo.extraDur}`);

      return `0/${pagesToTest.length * widths.length} debordement, 0 police < 14px, 0 cible < 44px, reduced-motion OK`;
    });

    /* 8. Zero erreur console / page / requete locale */
    await runCheck('Console et reseau local : 0 erreur sur toutes les navigations', () => {
      assert.deepEqual(consoleErrors, [], `Erreurs console: ${consoleErrors.join('; ')}`);
      assert.deepEqual(pageErrors, [], `Exceptions page: ${pageErrors.join('; ')}`);
      assert.deepEqual(failedRequests, [], `Requetes locales echouees: ${failedRequests.join('; ')}`);
      return '0 erreur console, 0 exception, 0 HTTP >= 400';
    });

    cdp.close();
  } finally {
    chrome.proc.kill();
    server.close();
    try {
      fs.rmSync(chrome.profileDir, { recursive: true, force: true });
    } catch {
      /* nettoyage differe Windows */
    }
  }

  console.log(`\nResume : ${results.length - failures}/${results.length} controles reussis.`);
  if (failures > 0) process.exit(1);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
