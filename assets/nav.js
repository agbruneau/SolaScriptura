/* ==========================================================================
   Sola Scriptura : Amelioration progressive de navigation & confort (assets/nav.js)
   Zero fetch(), zero dependance reseau : fonctionne en file://, localhost
   et GitHub Pages.
   ========================================================================== */
(function () {
  'use strict';

  var docEl = document.documentElement;
  docEl.classList.add('ss-js');

  /* ---- 1. Preferences persistantes (Theme Nuit/Parchemin/Clair + Taille A-/A/A+) ---- */
  var STORAGE_THEME = 'ss_theme';
  var STORAGE_SIZE = 'ss_size';
  var STORAGE_LAST = 'ss_last_read';

  function safeGet(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }
  function safeSet(key, val) {
    try { window.localStorage.setItem(key, val); } catch (e) { /* quota ou mode prive */ }
  }
  function safeRemove(key) {
    try { window.localStorage.removeItem(key); } catch (e) { /* noop */ }
  }

  var currentTheme = safeGet(STORAGE_THEME) || 'dark';
  if (currentTheme !== 'dark' && currentTheme !== 'sepia' && currentTheme !== 'light') {
    currentTheme = 'dark';
  }
  var currentSize = safeGet(STORAGE_SIZE) || 'md';
  if (currentSize !== 'sm' && currentSize !== 'md' && currentSize !== 'lg') {
    currentSize = 'md';
  }

  function applyTheme(t) {
    currentTheme = t;
    if (t === 'dark') docEl.removeAttribute('data-ss-theme');
    else docEl.setAttribute('data-ss-theme', t);
    safeSet(STORAGE_THEME, t);
  }
  function applySize(sz) {
    currentSize = sz;
    if (sz === 'md') docEl.removeAttribute('data-ss-size');
    else docEl.setAttribute('data-ss-size', sz);
    safeSet(STORAGE_SIZE, sz);
  }
  applyTheme(currentTheme);
  applySize(currentSize);

  /* ---- 2. Resolution du prefixe relatif vers la racine du depot ---- */
  function resolveRoot() {
    var attr = docEl.getAttribute('data-ss-root');
    if (attr !== null) return attr;
    var cur = document.currentScript;
    if (cur && cur.getAttribute('data-root') !== null) {
      return cur.getAttribute('data-root');
    }
    var scripts = document.querySelectorAll('script[src*="assets/nav.js"]');
    if (scripts.length) {
      var src = scripts[scripts.length - 1].getAttribute('src') || '';
      var idx = src.indexOf('assets/nav.js');
      if (idx >= 0) return src.slice(0, idx);
    }
    return '';
  }

  var ROOT = resolveRoot();

  function relUrl(path) {
    if (!path) return ROOT === '' ? '#haut' : ROOT + 'index.html';
    if (ROOT === '' && path === 'index.html') return '#haut';
    if (ROOT === '' && path.indexOf('index.html#') === 0) {
      return path.slice('index.html'.length);
    }
    return ROOT + path;
  }

  /* ---- 3. Mesure dynamique stable de la hauteur de .ss-bar ---- */
  var bar = document.querySelector('.ss-bar');
  var lastBarH = 0;
  function syncBarHeight() {
    if (!bar) return;
    var h = Math.ceil(bar.getBoundingClientRect().height);
    if (h > 0 && h !== lastBarH) {
      lastBarH = h;
      docEl.style.setProperty('--ss-bar-h', h + 'px');
    }
  }
  syncBarHeight();
  if (bar && 'ResizeObserver' in window) {
    new ResizeObserver(syncBarHeight).observe(bar);
  } else {
    window.addEventListener('resize', syncBarHeight, { passive: true });
  }

  /* ---- 4. Menu mobile accessible ---- */
  var toggle = bar ? bar.querySelector('.ss-bar__toggle') : null;
  var menu = bar ? bar.querySelector('.ss-bar__links') : null;

  function setMenuOpen(open) {
    if (!bar || !toggle) return;
    bar.classList.toggle('is-open', open);
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    toggle.setAttribute('aria-label', open ? 'Fermer le menu' : 'Ouvrir le menu');
    syncBarHeight();
  }

  if (toggle && menu) {
    toggle.addEventListener('click', function () {
      closePrefs();
      setMenuOpen(!bar.classList.contains('is-open'));
    });
    menu.addEventListener('click', function (e) {
      if (e.target && e.target.closest('a')) {
        setMenuOpen(false);
      }
    });
    document.addEventListener('click', function (e) {
      if (bar.classList.contains('is-open') && !bar.contains(e.target)) {
        setMenuOpen(false);
      }
    });
  }

  /* ---- 5. Popover de confort de lecture (Aa : themes & tailles) ---- */
  var actionsEl = bar ? bar.querySelector('.ss-bar__actions') : null;
  var prefsBtn = null;
  var prefsPop = null;

  function syncPrefsUI() {
    if (!prefsPop) return;
    [].forEach.call(prefsPop.querySelectorAll('[data-ss-set-theme]'), function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-ss-set-theme') === currentTheme ? 'true' : 'false');
    });
    [].forEach.call(prefsPop.querySelectorAll('[data-ss-set-size]'), function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-ss-set-size') === currentSize ? 'true' : 'false');
    });
  }

  function closePrefs() {
    if (!prefsPop || prefsPop.hidden) return;
    prefsPop.hidden = true;
    if (prefsBtn) prefsBtn.setAttribute('aria-expanded', 'false');
  }

  function openPrefs() {
    if (!prefsPop) return;
    setMenuOpen(false);
    syncPrefsUI();
    prefsPop.hidden = false;
    if (prefsBtn) prefsBtn.setAttribute('aria-expanded', 'true');
  }

  if (actionsEl) {
    prefsBtn = document.createElement('button');
    prefsBtn.type = 'button';
    prefsBtn.className = 'ss-bar__prefs';
    prefsBtn.setAttribute('aria-haspopup', 'dialog');
    prefsBtn.setAttribute('aria-expanded', 'false');
    prefsBtn.setAttribute('aria-controls', 'ss-prefs-pop');
    prefsBtn.setAttribute('aria-label', 'Options de lecture : th\u00e8me et taille du texte');
    prefsBtn.textContent = 'Aa';

    prefsPop = document.createElement('div');
    prefsPop.className = 'ss-prefs';
    prefsPop.id = 'ss-prefs-pop';
    prefsPop.setAttribute('role', 'dialog');
    prefsPop.setAttribute('aria-label', 'Confort de lecture');
    prefsPop.hidden = true;
    prefsPop.innerHTML =
      '<div class="ss-prefs__group">' +
        '<span class="ss-prefs__label">Apparence</span>' +
        '<div class="ss-prefs__row" role="group" aria-label="Choisir le th\u00e8me">' +
          '<button class="ss-prefs__btn" type="button" data-ss-set-theme="dark" aria-pressed="true"><span class="ss-prefs__swatch ss-prefs__swatch--dark" aria-hidden="true"></span>Nuit</button>' +
          '<button class="ss-prefs__btn" type="button" data-ss-set-theme="sepia" aria-pressed="false"><span class="ss-prefs__swatch ss-prefs__swatch--sepia" aria-hidden="true"></span>Parchemin</button>' +
          '<button class="ss-prefs__btn" type="button" data-ss-set-theme="light" aria-pressed="false"><span class="ss-prefs__swatch ss-prefs__swatch--light" aria-hidden="true"></span>Clair</button>' +
        '</div>' +
      '</div>' +
      '<div class="ss-prefs__group">' +
        '<span class="ss-prefs__label">Taille du texte</span>' +
        '<div class="ss-prefs__row" role="group" aria-label="Choisir la taille du texte">' +
          '<button class="ss-prefs__btn" type="button" data-ss-set-size="sm" aria-pressed="false">A-</button>' +
          '<button class="ss-prefs__btn" type="button" data-ss-set-size="md" aria-pressed="true">A</button>' +
          '<button class="ss-prefs__btn" type="button" data-ss-set-size="lg" aria-pressed="false">A+</button>' +
        '</div>' +
      '</div>';

    actionsEl.insertBefore(prefsBtn, actionsEl.firstChild);
    actionsEl.appendChild(prefsPop);
    syncPrefsUI();

    prefsBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      if (prefsPop.hidden) openPrefs();
      else closePrefs();
    });
    prefsPop.addEventListener('click', function (e) {
      var tb = e.target && e.target.closest('[data-ss-set-theme]');
      if (tb) {
        applyTheme(tb.getAttribute('data-ss-set-theme'));
        syncPrefsUI();
        return;
      }
      var sb = e.target && e.target.closest('[data-ss-set-size]');
      if (sb) {
        applySize(sb.getAttribute('data-ss-set-size'));
        syncPrefsUI();
      }
    });
    document.addEventListener('click', function (e) {
      if (!prefsPop.hidden && !prefsPop.contains(e.target) && e.target !== prefsBtn) {
        closePrefs();
      }
    });
  }

  /* ---- 6. Reprise de lecture (localStorage) & temps de lecture estime ---- */
  function currentRelFromRoot() {
    if (ROOT === '') return '';
    try {
      var base = new URL(ROOT + 'index.html', window.location.href);
      var rootDir = base.href.slice(0, base.href.lastIndexOf('/') + 1);
      var here = window.location.href.split('#')[0].split('?')[0];
      if (here.indexOf(rootDir) === 0) {
        return here.slice(rootDir.length);
      }
    } catch (e) { /* noop */ }
    return '';
  }

  function getLastRead() {
    var raw = safeGet(STORAGE_LAST);
    if (!raw) return null;
    try {
      var obj = JSON.parse(raw);
      if (obj && obj.rel && obj.title) return obj;
    } catch (e) { /* noop */ }
    return null;
  }

  if (ROOT !== '') {
    var relPath = currentRelFromRoot();
    var h1 = document.querySelector('h1');
    var pageTitle = (h1 && h1.textContent ? h1.textContent : document.title).replace(/\s+/g, ' ').trim();
    if (relPath && pageTitle) {
      safeSet(STORAGE_LAST, JSON.stringify({ rel: relPath, title: pageTitle }));
    }
  } else {
    var last = getLastRead();
    var resumeHost = document.getElementById('ss-resume-slot');
    if (last && resumeHost) {
      resumeHost.hidden = false;
      resumeHost.innerHTML =
        '<div class="ss-resume__info">' +
          '<span class="ss-resume__kicker">Reprendre la lecture</span>' +
          '<span class="ss-resume__title"></span>' +
        '</div>' +
        '<div class="ss-resume__actions">' +
          '<a class="ss-resume__go" href="">Continuer \u2192</a>' +
          '<button class="ss-resume__clear" type="button" aria-label="Effacer le marque-page">\u00d7</button>' +
        '</div>';
      resumeHost.querySelector('.ss-resume__title').textContent = last.title;
      resumeHost.querySelector('.ss-resume__go').setAttribute('href', relUrl(last.rel));
      resumeHost.querySelector('.ss-resume__clear').addEventListener('click', function () {
        safeRemove(STORAGE_LAST);
        resumeHost.hidden = true;
      });
    }
  }

  /* Temps de lecture discret dans .ss-crumb sur les pages d'etude longues */
  var crumbList = document.querySelector('.ss-crumb__list');
  var studyArticles = document.querySelectorAll('main > article.section');
  if (crumbList && studyArticles.length >= 2) {
    var totalWords = 0;
    for (var sIdx = 0; sIdx < studyArticles.length; sIdx++) {
      var txt = (studyArticles[sIdx].textContent || '').trim();
      if (txt) totalWords += txt.split(/\s+/).length;
    }
    var mins = Math.max(1, Math.round(totalWords / 220));
    if (mins >= 3) {
      var lastCrumb = crumbList.lastElementChild;
      if (lastCrumb) {
        var rtime = document.createElement('span');
        rtime.className = 'ss-crumb__rtime';
        rtime.textContent = '· ~' + mins + ' min';
        lastCrumb.appendChild(rtime);
      }
    }
  }

  /* ---- 7. Securite .reveal (evite qu'une longue section reste invisible sur mobile) ---- */
  var reveals = [].slice.call(document.querySelectorAll('.reveal:not(.in)'));
  if (reveals.length) {
    if ('IntersectionObserver' in window) {
      var safeRevObs = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('in');
            safeRevObs.unobserve(entry.target);
          }
        });
      }, { rootMargin: '120px 0px 120px 0px', threshold: 0 });
      reveals.forEach(function (el) { safeRevObs.observe(el); });
    } else {
      reveals.forEach(function (el) { el.classList.add('in'); });
    }
  }

  /* ---- 8. Scrollspy et masque de defilement sur header.nav .nav__links ---- */
  var localNavLinks = document.querySelector('header.nav .nav__links');
  if (localNavLinks) {
    function syncNavFade() {
      var maxScroll = localNavLinks.scrollWidth - localNavLinks.clientWidth;
      if (maxScroll <= 4) {
        localNavLinks.removeAttribute('data-ss-scroll');
        return;
      }
      var left = localNavLinks.scrollLeft > 4;
      var right = localNavLinks.scrollLeft < maxScroll - 4;
      if (left && right) localNavLinks.setAttribute('data-ss-scroll', 'gd');
      else if (right) localNavLinks.setAttribute('data-ss-scroll', 'd');
      else if (left) localNavLinks.setAttribute('data-ss-scroll', 'g');
      else localNavLinks.removeAttribute('data-ss-scroll');
    }
    localNavLinks.addEventListener('scroll', syncNavFade, { passive: true });
    window.addEventListener('resize', syncNavFade, { passive: true });
    syncNavFade();

    /* Scrollspy actif sur les 924 pages CoramDeo (non gere en JS inline) */
    if (!document.body.classList.contains('recherche') && 'IntersectionObserver' in window) {
      var spyMap = {};
      var spyTargets = [];
      [].forEach.call(localNavLinks.querySelectorAll('a[href^="#"]'), function (a) {
        var id = a.getAttribute('href').slice(1);
        var tgt = id ? document.getElementById(id) : null;
        if (tgt) {
          spyMap[id] = a;
          spyTargets.push(tgt);
        }
      });
      if (spyTargets.length) {
        var spyObs = new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            var activeLink = spyMap[entry.target.id];
            if (!activeLink) return;
            Object.keys(spyMap).forEach(function (k) {
              spyMap[k].classList.remove('actif');
              spyMap[k].removeAttribute('aria-current');
            });
            activeLink.classList.add('actif');
            activeLink.setAttribute('aria-current', 'location');
            localNavLinks.scrollLeft = activeLink.offsetLeft - (localNavLinks.clientWidth - activeLink.offsetWidth) / 2;
            syncNavFade();
          });
        }, { rootMargin: '-32% 0px -60% 0px', threshold: 0 });
        spyTargets.forEach(function (t) { spyObs.observe(t); });
      }
    }
  }

  /* ---- 9. Catalogue embarque pour la palette d'acces rapide ---- */
  var CATALOG = [
    /* Sections racine */
    { g: 'sections', name: 'Accueil · Portail Sola Scriptura', meta: 'Racine · Vue d\'ensemble et recherche', url: 'index.html', q: 'accueil portail racine recherche' },
    { g: 'sections', name: 'Avant-propos confessionnel et pastoral', meta: 'Coram Deo · Confession, discipulat, \u00e9vang\u00e9lisation, \u00e9tudes puritaines', url: 'index.html#avant-propos', q: 'avant-propos confession foi discipulat evangelisation puritains academique pdf' },
    { g: 'sections', name: 'Programme acad\u00e9mique d\'\u00e9tudes puritaines \u00b7 Coram Deo', meta: 'Avant-propos \u00b7 2e/3e cycle \u00b7 8 puritains, 3 ans, 6 phases, 18 modules & PDF', url: 'CoramDeo/3%20-%20P%C3%A9r%C3%A9grination/00%20-%20Avant-propos/Puritains/Puritains.html', q: 'puritains programme academique etudes syllabus 2e 3e cycle mdiv mth phd thd owen goodwin charnock watson manton bunyan flavel baxter logos triennal' },

    /* Vision (4) */
    { g: 'vm', name: 'Bibliologie', meta: 'Vision 01 · 6 sections · 2 Timoth\u00e9e 3.16', url: 'CoramDeo/1%20-%20Vision/1%20-%20Bibliologie/index.html', q: 'vision bibliologie parole ecriture inspiration inerrance' },
    { g: 'vm', name: 'Christologie', meta: 'Vision 02 · Dieu le Fils · Apocalypse 19.10', url: 'CoramDeo/1%20-%20Vision/2%20-%20Christologie/index.html', q: 'vision christologie jesus christ fils preincarne incarne glorifie' },
    { g: 'vm', name: 'Pneumatologie', meta: 'Vision 03 · 8 sections · Jean 16.13', url: 'CoramDeo/1%20-%20Vision/3%20-%20Pneumatologie/index.html', q: 'vision pneumatologie saint-esprit esprit dons sanctification' },
    { g: 'vm', name: 'Eccl\u00e9siologie', meta: 'Vision 04 · 9 sections · \u00c9ph\u00e9siens 5.25', url: 'CoramDeo/1%20-%20Vision/4%20-%20Eccl%C3%A9siologie/index.html', q: 'vision ecclesiologie eglise assemblee membres autorite' },

    /* Mission (4) */
    { g: 'vm', name: 'Trinit\u00e9', meta: 'Mission 01 · Chapitres 1 \u00e0 4 · Jean 17.3', url: 'CoramDeo/2%20-%20Mission/1%20-%20Trinit%C3%A9/index.html', q: 'mission trinite repentance foi connaitre dieu croissance' },
    { g: 'vm', name: 'Autrui', meta: 'Mission 02 · Chapitres 5 \u00e0 12 · \u00c9ph\u00e9siens 5.2', url: 'CoramDeo/2%20-%20Mission/2%20-%20Autrui/index.html', q: 'mission autrui famille mariage epouse enfants parents amities temoignage' },
    { g: 'vm', name: 'Travail', meta: 'Mission 03 · Chapitres 13 \u00e0 18 · Colossiens 3.23', url: 'CoramDeo/2%20-%20Mission/3%20-%20Travail/index.html', q: 'mission travail vocation service eglise ressources loisirs citoyennete' },
    { g: 'vm', name: 'H\u00e9ritage', meta: 'Mission 04 · Chapitres 19 \u00e0 22 · 2 Timoth\u00e9e 4.7', url: 'CoramDeo/2%20-%20Mission/4%20-%20H%C3%A9ritage/index.html', q: 'mission heritage sante perseverance retraite mort' },

    /* Ancien Testament (3) */
    { g: 'at', name: 'Gen\u00e8se 1 \u00e0 11', meta: 'Ancien Testament · 12 p\u00e9ricopes · Coram Deo', url: 'CoramDeo/3%20-%20P%C3%A9r%C3%A9grination/01%20-%20Gen%C3%A8se/00%20-%20Introduction/index.html', q: 'at ancien testament genese creation babel abraham' },
    { g: 'at', name: 'Psaume 19', meta: 'Ancien Testament · 4 p\u00e9ricopes · Coram Deo', url: 'CoramDeo/3%20-%20P%C3%A9r%C3%A9grination/19%20-%20Psaume%2019/00%20-%20Introduction/index.html', q: 'at ancien testament psaume 19 creation loi parole' },
    { g: 'at', name: 'Psaume 119', meta: 'Ancien Testament · 22 p\u00e9ricopes · Coram Deo', url: 'CoramDeo/3%20-%20P%C3%A9r%C3%A9grination/19%20-%20Psaume%20119/00%20-%20Introduction/index.html', q: 'at ancien testament psaume 119 lampe pieds parole' }
  ];

  var NT_BOOKS = [
    ['01', '40', 'Matthieu', '28 ch.', '89 p\u00e9r.', 'evangiles matthieu roi messie'],
    ['02', '41', 'Marc', '16 ch.', '82 p\u00e9r.', 'evangiles marc serviteur souffrant'],
    ['03', '42', 'Luc', '24 ch.', '129 p\u00e9r.', 'evangiles luc fils homme sauver perdus'],
    ['04', '43', 'Jean', '21 ch.', '53 p\u00e9r.', 'evangiles jean verbe vie'],
    ['05', '44', 'Actes', '28 ch.', '77 p\u00e9r.', 'actes apotres esprit eglise mission'],
    ['06', '45', 'Romains', '16 ch.', '47 p\u00e9r.', 'paul romains justice foi evangile'],
    ['07', '46', '1 Corinthiens', '16 ch.', '55 p\u00e9r.', 'paul 1 corinthiens eglise croix resurrection'],
    ['08', '47', '2 Corinthiens', '13 ch.', '42 p\u00e9r.', 'paul 2 corinthiens nouvelle alliance faiblesse grace'],
    ['09', '48', 'Galates', '6 ch.', '23 p\u00e9r.', 'paul galates grace liberte foi'],
    ['10', '49', '\u00c9ph\u00e9siens', '6 ch.', '24 p\u00e9r.', 'paul ephesiens eglise richesses christ'],
    ['11', '50', 'Philippiens', '4 ch.', '15 p\u00e9r.', 'paul philippiens joie humilite'],
    ['12', '51', 'Colossiens', '4 ch.', '14 p\u00e9r.', 'paul colossiens preeminence suffisance christ'],
    ['13', '52', '1 Thessaloniciens', '5 ch.', '11 p\u00e9r.', 'paul 1 thessaloniciens retour christ saintete'],
    ['14', '53', '2 Thessaloniciens', '3 ch.', '7 p\u00e9r.', 'paul 2 thessaloniciens jour seigneur'],
    ['15', '54', '1 Timoth\u00e9e', '6 ch.', '18 p\u00e9r.', 'paul pastorales 1 timothee maison dieu anciens'],
    ['16', '55', '2 Timoth\u00e9e', '4 ch.', '13 p\u00e9r.', 'paul pastorales 2 timothee depot parole'],
    ['17', '56', 'Tite', '3 ch.', '8 p\u00e9r.', 'paul pastorales tite saine doctrine bonnes oeuvres'],
    ['18', '57', 'Phil\u00e9mon', '1 ch.', '4 p\u00e9r.', 'paul philemon reconciliation onesime'],
    ['19', '58', 'H\u00e9breux', '13 ch.', '39 p\u00e9r.', 'generales hebreux christ supreme sacerdoce'],
    ['20', '59', 'Jacques', '5 ch.', '12 p\u00e9r.', 'generales jacques foi oeuvres epreuve'],
    ['21', '60', '1 Pierre', '5 ch.', '17 p\u00e9r.', 'generales 1 pierre esperance souffrance'],
    ['22', '61', '2 Pierre', '3 ch.', '10 p\u00e9r.', 'generales 2 pierre connaitre faux docteurs'],
    ['23', '62', '1 Jean', '5 ch.', '16 p\u00e9r.', 'generales 1 jean certitude amour lumiere'],
    ['24', '63', '2 Jean', '1 ch.', '4 p\u00e9r.', 'generales 2 jean verite amour'],
    ['25', '64', '3 Jean', '1 ch.', '4 p\u00e9r.', 'generales 3 jean verite hospitalite'],
    ['26', '65', 'Jude', '1 ch.', '7 p\u00e9r.', 'generales jude combattre foi'],
    ['27', '66', 'Apocalypse', '22 ch.', '28 p\u00e9r.', 'apocalypse revelation jean roi retour']
  ];

  function encodeSegment(s) {
    return encodeURIComponent(s).replace(/%2F/g, '/');
  }

  for (var i = 0; i < NT_BOOKS.length; i++) {
    var b = NT_BOOKS[i];
    var cdDir = encodeSegment(b[1] + ' - ' + b[2]);
    var evDir = encodeSegment(b[0] + ' - ' + b[2]);
    CATALOG.push({
      g: 'nt',
      name: b[2],
      label: b[0] + ' · ' + b[2],
      meta: 'Nouveau Testament · ' + b[4] + ' (Coram Deo) · ' + b[3] + ' (\u00c9vangile)',
      cdUrl: 'CoramDeo/3%20-%20P%C3%A9r%C3%A9grination/' + cdDir + '/00%20-%20Introduction/index.html',
      evUrl: 'Evangile/' + evDir + '/index.html',
      q: 'nt nouveau testament ' + b[0] + ' ' + b[1] + ' ' + b[2] + ' ' + b[5]
    });
  }

  function norm(s) {
    if (!s) return '';
    var t = s.toLowerCase().replace(/\u0153/g, 'oe').replace(/\u00e6/g, 'ae');
    if (t.normalize) t = t.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    return t.replace(/\s+/g, ' ').trim();
  }

  for (var j = 0; j < CATALOG.length; j++) {
    var entry = CATALOG[j];
    entry._norm = norm((entry.label || entry.name) + ' ' + entry.meta + ' ' + (entry.q || ''));
  }

  /* ---- 10. Construction paresseuse de la palette modale (clavier haut/bas) ---- */
  var modal = null;
  var modalInput = null;
  var modalList = null;
  var modalResume = null;
  var modalTabs = [];
  var activeGroup = 'tous';
  var activeIndex = -1;
  var lastFocus = null;

  function setActiveItem(idx) {
    if (!modalList) return;
    var items = modalList.querySelectorAll('.ss-modal__item');
    if (!items.length) { activeIndex = -1; return; }
    if (idx < 0) idx = items.length - 1;
    if (idx >= items.length) idx = 0;
    activeIndex = idx;
    for (var k = 0; k < items.length; k++) {
      items[k].classList.toggle('is-active', k === activeIndex);
    }
    items[activeIndex].scrollIntoView({ block: 'nearest' });
  }

  function buildModal() {
    if (modal) return;
    modal = document.createElement('div');
    modal.className = 'ss-modal';
    modal.id = 'ss-jump-modal';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', 'ss-modal-title');
    modal.hidden = true;

    modal.innerHTML =
      '<div class="ss-modal__panel">' +
        '<div class="ss-modal__head">' +
          '<label class="ss-vh" id="ss-modal-title" for="ss-modal-input">Acc\u00e8s rapide aux trait\u00e9s, parcours et livres</label>' +
          '<input class="ss-modal__input" id="ss-modal-input" type="search" autocomplete="off" placeholder="Aller \u00e0 un livre, trait\u00e9 ou parcours (ex. Romains, Psaume 119, Christologie)...">' +
          '<button class="ss-modal__close" type="button" aria-label="Fermer la fen\u00eatre">\u00d7</button>' +
        '</div>' +
        '<div class="ss-modal__tabs" role="group" aria-label="Filtrer par cat\u00e9gorie">' +
          '<button class="ss-modal__tab" type="button" data-ss-tab="tous" aria-pressed="true">Tout (41)</button>' +
          '<button class="ss-modal__tab" type="button" data-ss-tab="vm" aria-pressed="false">Vision &amp; Mission (8)</button>' +
          '<button class="ss-modal__tab" type="button" data-ss-tab="at" aria-pressed="false">AT (3)</button>' +
          '<button class="ss-modal__tab" type="button" data-ss-tab="nt" aria-pressed="false">Nouveau Testament (27)</button>' +
          '<button class="ss-modal__tab" type="button" data-ss-tab="sections" aria-pressed="false">Accueil &amp; Docs (3)</button>' +
        '</div>' +
        '<div class="ss-modal__resume" hidden></div>' +
        '<ul class="ss-modal__list" role="list"></ul>' +
        '<div class="ss-modal__foot">' +
          '<span>\u2191\u2193 choisir · Entr\u00e9e ouvrir · \u00c9chap fermer</span>' +
          '<span>Alt+\u2190 / Alt+\u2192 page pr\u00e9c\u00e9dente / suivante</span>' +
        '</div>' +
      '</div>';

    document.body.appendChild(modal);
    modalInput = modal.querySelector('#ss-modal-input');
    modalList = modal.querySelector('.ss-modal__list');
    modalResume = modal.querySelector('.ss-modal__resume');
    modalTabs = [].slice.call(modal.querySelectorAll('[data-ss-tab]'));

    modal.addEventListener('click', function (e) {
      if (e.target === modal) closeModal();
      if (e.target && e.target.closest('.ss-modal__close')) closeModal();
      if (e.target && e.target.closest('a')) closeModal();
    });

    modalInput.addEventListener('input', renderList);
    modalTabs.forEach(function (btn) {
      btn.addEventListener('click', function () {
        activeGroup = btn.getAttribute('data-ss-tab') || 'tous';
        modalTabs.forEach(function (t) {
          t.setAttribute('aria-pressed', t === btn ? 'true' : 'false');
        });
        renderList();
        modalInput.focus();
      });
    });

    modalInput.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setActiveItem(activeIndex + 1);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setActiveItem(activeIndex - 1);
      } else if (e.key === 'Enter') {
        var targetItem = activeIndex >= 0 ? modalList.querySelectorAll('.ss-modal__item')[activeIndex] : modalList.querySelector('.ss-modal__item');
        var firstLink = targetItem ? targetItem.querySelector('a') : null;
        if (firstLink) {
          e.preventDefault();
          firstLink.click();
        }
      }
    });
  }

  function renderModalResume() {
    if (!modalResume) return;
    var last = getLastRead();
    var here = currentRelFromRoot();
    if (!last || last.rel === here) {
      modalResume.hidden = true;
      return;
    }
    modalResume.hidden = false;
    modalResume.innerHTML = '<span>Derni\u00e8re lecture :</span> <a href=""></a>';
    var a = modalResume.querySelector('a');
    a.setAttribute('href', relUrl(last.rel));
    a.textContent = last.title + ' \u2192';
  }

  function renderList() {
    if (!modalList) return;
    var q = norm(modalInput ? modalInput.value : '');
    var tokens = q ? q.split(' ') : [];
    var frag = document.createDocumentFragment();
    var count = 0;

    for (var i = 0; i < CATALOG.length; i++) {
      var it = CATALOG[i];
      if (activeGroup !== 'tous' && it.g !== activeGroup) continue;
      var ok = true;
      for (var t = 0; t < tokens.length; t++) {
        if (it._norm.indexOf(tokens[t]) === -1) { ok = false; break; }
      }
      if (!ok) continue;
      count++;

      var li = document.createElement('li');
      li.className = 'ss-modal__item';

      var main = document.createElement('div');
      main.className = 'ss-modal__main';

      var titleLink = document.createElement('a');
      titleLink.className = 'ss-modal__name';
      titleLink.textContent = it.label || it.name;
      titleLink.href = relUrl(it.url || it.evUrl);

      var meta = document.createElement('span');
      meta.className = 'ss-modal__meta';
      meta.textContent = it.meta;

      main.appendChild(titleLink);
      main.appendChild(meta);
      li.appendChild(main);

      var links = document.createElement('div');
      links.className = 'ss-modal__links';
      if (it.g === 'nt') {
        var aCd = document.createElement('a');
        aCd.className = 'ss-modal__pill';
        aCd.href = relUrl(it.cdUrl);
        aCd.textContent = 'P\u00e9ricopes · Coram Deo';
        var aEv = document.createElement('a');
        aEv.className = 'ss-modal__pill ss-modal__pill--primary';
        aEv.href = relUrl(it.evUrl);
        aEv.textContent = 'Chapitres · \u00c9vangile';
        links.appendChild(aCd);
        links.appendChild(aEv);
      } else {
        var aGo = document.createElement('a');
        aGo.className = 'ss-modal__pill ss-modal__pill--primary';
        aGo.href = relUrl(it.url);
        aGo.textContent = 'Ouvrir \u2192';
        links.appendChild(aGo);
      }
      li.appendChild(links);
      frag.appendChild(li);
    }

    modalList.innerHTML = '';
    activeIndex = -1;
    if (count === 0) {
      var empty = document.createElement('li');
      empty.className = 'ss-modal__empty';
      empty.textContent = 'Aucun r\u00e9sultat pour cette recherche.';
      modalList.appendChild(empty);
    } else {
      modalList.appendChild(frag);
      if (tokens.length > 0) setActiveItem(0);
    }
  }

  function openModal() {
    buildModal();
    closePrefs();
    setMenuOpen(false);
    lastFocus = document.activeElement;
    modal.hidden = false;
    renderModalResume();
    renderList();
    if (modalInput) {
      modalInput.focus();
      modalInput.select();
    }
  }

  function closeModal() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    if (lastFocus && typeof lastFocus.focus === 'function') {
      lastFocus.focus();
    }
  }

  [].forEach.call(document.querySelectorAll('[data-ss-jump]'), function (el) {
    el.addEventListener('click', function (e) {
      e.preventDefault();
      openModal();
    });
  });

  /* ---- 11. Raccourcis clavier (Ctrl+K, Echap, Alt+Fleches sur .ss-pager) ---- */
  function isEditable(el) {
    if (!el) return false;
    var tag = (el.tagName || '').toLowerCase();
    return tag === 'input' || tag === 'textarea' || tag === 'select' || el.isContentEditable;
  }

  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if (modal && !modal.hidden) closeModal();
      else openModal();
      return;
    }
    if (e.key === 'Escape') {
      if (modal && !modal.hidden) {
        e.preventDefault();
        closeModal();
      } else if (prefsPop && !prefsPop.hidden) {
        e.preventDefault();
        closePrefs();
        if (prefsBtn) prefsBtn.focus();
      } else if (bar && bar.classList.contains('is-open')) {
        e.preventDefault();
        setMenuOpen(false);
        if (toggle) toggle.focus();
      }
      return;
    }
    if (e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey && !isEditable(e.target)) {
      if (e.key === 'ArrowLeft') {
        var prev = document.querySelector('.ss-pager__link--prev');
        if (prev && prev.href) { e.preventDefault(); window.location.href = prev.href; }
      } else if (e.key === 'ArrowRight') {
        var next = document.querySelector('.ss-pager__link--next');
        if (next && next.href) { e.preventDefault(); window.location.href = next.href; }
      }
    }
  });

  /* ---- 12. Bouton discret Retour en haut ---- */
  var topBtn = document.createElement('button');
  topBtn.type = 'button';
  topBtn.className = 'ss-top';
  topBtn.setAttribute('aria-label', 'Retour en haut de la page');
  topBtn.innerHTML = '<span aria-hidden="true">\u2191</span>';
  topBtn.addEventListener('click', function () {
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' });
  });
  document.body.appendChild(topBtn);

  var topTick = false;
  function updateTopBtn() {
    var y = window.pageYOffset || docEl.scrollTop || 0;
    topBtn.classList.toggle('is-visible', y > 480);
    topTick = false;
  }
  window.addEventListener('scroll', function () {
    if (!topTick) {
      topTick = true;
      window.requestAnimationFrame(updateTopBtn);
    }
  }, { passive: true });
  updateTopBtn();
})();
