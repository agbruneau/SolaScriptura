/* ==========================================================================
   Sola Scriptura · Coram Deo : Comportements ergonomiques MWG (coramdeo.js)
   Complète Evangile/assets/evangile.js pour body.cd-treatise, .cd-intro, .cd-pericope.
   Préserve 100 % du HTML statique extrait par CoramDeo/tools/pages.py (0 impact hash).
   Zéro dépendance réseau, zéro fetch() : autonome en file://, localhost et GitHub Pages.
   ========================================================================== */
(function () {
  'use strict';

  var body = document.body;
  if (!body) return;

  var isTreatise = body.classList.contains('cd-treatise');
  var isIntro = body.classList.contains('cd-intro');
  var isPericope = body.classList.contains('cd-pericope');
  if (!isTreatise && !isIntro && !isPericope) return;

  function norm(s) {
    if (!s) return '';
    var t = String(s)
      .toLowerCase()
      .replace(/[\u2018\u2019\u02BC]/g, "'")
      .replace(/\u0153/g, 'oe')
      .replace(/\u00e6/g, 'ae');
    if (t.normalize) t = t.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    return t.replace(/\s+/g, ' ').trim();
  }

  /* ------------------------------------------------------------------------
     1. Accessibilité runtime (sans modifier le HTML canonique lu par pages.py)
        - tabindex="-1" sur #hero et <article class="section" id="...">
        - role="region" + tabindex="0" sur les wrappers de tableaux
        - data-label sur les <td> depuis <thead> th pour les fiches mobiles
     ------------------------------------------------------------------------ */
  var hero = document.getElementById('hero');
  if (hero && !hero.hasAttribute('tabindex')) {
    hero.setAttribute('tabindex', '-1');
  }
  [].forEach.call(document.querySelectorAll('main > article.section[id]'), function (sec) {
    if (!sec.hasAttribute('tabindex')) {
      sec.setAttribute('tabindex', '-1');
    }
  });

  [].forEach.call(document.querySelectorAll('.table-wrap, .tableau__scroll'), function (wrap) {
    if (!wrap.hasAttribute('tabindex')) wrap.setAttribute('tabindex', '0');
    if (!wrap.hasAttribute('role')) wrap.setAttribute('role', 'region');
    if (!wrap.hasAttribute('aria-label') && !wrap.hasAttribute('aria-labelledby')) {
      var figCap = wrap.closest('figure') && wrap.closest('figure').querySelector('figcaption');
      var secTitle = wrap.closest('article.section') && wrap.closest('article.section').querySelector('.sec-title');
      var label = (figCap && figCap.textContent) || (secTitle && secTitle.textContent) || 'Tableau de donn\u00e9es';
      wrap.setAttribute('aria-label', label.replace(/\s+/g, ' ').trim());
    }

    var table = wrap.querySelector('table');
    if (!table) return;
    var headers = [].map.call(table.querySelectorAll('thead th'), function (th) {
      return (th.textContent || '').replace(/\s+/g, ' ').trim();
    });
    if (!headers.length) return;

    [].forEach.call(table.querySelectorAll('tbody tr'), function (tr) {
      if (tr.classList.contains('t-sect')) return;
      var hasRowTh = tr.querySelector(':scope > th[scope="row"]') !== null;
      var tds = tr.querySelectorAll(':scope > td');
      for (var i = 0; i < tds.length; i++) {
        if (!tds[i].hasAttribute('data-label')) {
          var hIdx = hasRowTh ? i + 1 : i;
          if (headers[hIdx]) {
            tds[i].setAttribute('data-label', headers[hIdx]);
          }
        }
      }
    });
  });

  /* ------------------------------------------------------------------------
     2. Filtre instantané des péricopes sur les introductions (body.cd-intro)
        Gère aussi bien les séries courtes que Luc (129) ou Matthieu (89),
        masque les .divider orphelins et réinitialise sur clic TOC masqué.
     ------------------------------------------------------------------------ */
  if (isIntro) {
    var searchInput = document.getElementById('cd-pericope-search');
    var clearBtn = document.querySelector('[data-cd-search-clear]');
    var statusEl = document.querySelector('[data-cd-filter-status]');
    var mvtsHost = document.querySelector('.cd-intro-tools__mvts');
    var serieSec = document.getElementById('serie') || document;
    var semaineLists = [].slice.call(serieSec.querySelectorAll('ul.semaines'));
    var introDividers = [].slice.call(document.querySelectorAll('main .divider, main .ev-divider'));
    var allCards = [];
    var groups = [];

    semaineLists.forEach(function (ul, idx) {
      var mvtId = 'mvt-' + (idx + 1);
      var heading = ul.previousElementSibling;
      if (heading && !heading.classList.contains('mouvement-titre')) {
        heading = null;
      }
      var mvtLabel = '';
      if (heading) {
        var clone = heading.cloneNode(true);
        var refSpan = clone.querySelector('.mouvement-ref');
        if (refSpan) refSpan.remove();
        mvtLabel = (clone.textContent || '').replace(/\s+/g, ' ').trim();
      }
      var cards = [].slice.call(ul.querySelectorAll('li.semaine'));
      cards.forEach(function (li) {
        allCards.push({
          el: li,
          mvtId: li.getAttribute('data-mvt') || mvtId,
          text: norm((li.getAttribute('data-search') || '') + ' ' + (li.textContent || ''))
        });
      });
      groups.push({
        id: mvtId,
        label: mvtLabel,
        heading: heading,
        list: ul,
        wrapper: ul.closest('.mouvement')
      });
    });

    /* Si des mouvements existent et que le conteneur de puces est vide, générer les puces */
    var mvtBtns = [].slice.call(document.querySelectorAll('[data-cd-mvt-filter]'));
    if (mvtsHost && !mvtBtns.length && groups.length > 1) {
      var allBtn = document.createElement('button');
      allBtn.type = 'button';
      allBtn.className = 'ev-chip';
      allBtn.setAttribute('data-cd-mvt-filter', 'tous');
      allBtn.setAttribute('aria-pressed', 'true');
      allBtn.textContent = 'Tous (' + allCards.length + ')';
      mvtsHost.appendChild(allBtn);

      groups.forEach(function (g, idx) {
        if (!g.label) return;
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'ev-chip';
        b.setAttribute('data-cd-mvt-filter', g.id);
        b.setAttribute('aria-pressed', 'false');
        b.textContent = (idx + 1) + '. ' + g.label;
        mvtsHost.appendChild(b);
      });
      mvtBtns = [].slice.call(mvtsHost.querySelectorAll('[data-cd-mvt-filter]'));
    }

    var activeMvt = 'tous';

    function isDividerEl(el) {
      return !!(el && (el.classList.contains('divider') || el.classList.contains('ev-divider')));
    }

    function syncOrphanDividers(filtering) {
      if (!introDividers.length) return;
      if (!filtering) {
        introDividers.forEach(function (div) {
          div.classList.remove('is-hidden');
        });
        return;
      }
      var containers = [];
      introDividers.forEach(function (div) {
        var p = div.parentElement;
        if (p && containers.indexOf(p) === -1) containers.push(p);
      });
      containers.forEach(function (parent) {
        var lastKind = 'none';
        var lastVisibleDivider = null;
        var children = parent.children;
        for (var i = 0; i < children.length; i++) {
          var child = children[i];
          if (isDividerEl(child)) {
            if (lastKind === 'content') {
              child.classList.remove('is-hidden');
              lastKind = 'divider';
              lastVisibleDivider = child;
            } else {
              child.classList.add('is-hidden');
            }
          } else if (child.classList.contains('is-hidden')) {
            continue;
          } else {
            lastKind = 'content';
            lastVisibleDivider = null;
          }
        }
        if (lastKind === 'divider' && lastVisibleDivider) {
          lastVisibleDivider.classList.add('is-hidden');
        }
      });
    }

    function applyIntroFilter() {
      if (!allCards.length) return;
      var q = norm(searchInput ? searchInput.value : '');
      var tokens = q ? q.split(' ') : [];
      var visible = 0;

      allCards.forEach(function (it) {
        var okMvt = (activeMvt === 'tous') || (it.mvtId === activeMvt);
        var okText = true;
        for (var i = 0; i < tokens.length; i++) {
          if (it.text.indexOf(tokens[i]) === -1) {
            okText = false;
            break;
          }
        }
        var show = okMvt && okText;
        it.el.classList.toggle('is-hidden', !show);
        if (show) visible++;
      });

      var filtering = (activeMvt !== 'tous') || (tokens.length > 0);
      groups.forEach(function (g) {
        var hasVis = !filtering || (g.list.querySelector('li.semaine:not(.is-hidden)') !== null);
        g.list.classList.toggle('is-hidden', !hasVis);
        if (g.heading) g.heading.classList.toggle('is-hidden', !hasVis);
        if (g.wrapper) g.wrapper.classList.toggle('is-hidden', !hasVis);
      });

      syncOrphanDividers(filtering);

      if (clearBtn) {
        clearBtn.classList.toggle('is-hidden', !filtering);
      }

      if (statusEl) {
        if (!filtering) {
          var sPl = allCards.length > 1 ? 's' : '';
          statusEl.textContent = allCards.length + ' p\u00e9ricope' + sPl + ' affich\u00e9e' + sPl + '.';
        } else if (visible === 0) {
          statusEl.textContent = 'Aucune p\u00e9ricope ne correspond \u00e0 ce filtre. R\u00e9initialisez pour tout afficher.';
        } else {
          var vPl = visible > 1 ? 's' : '';
          statusEl.textContent = visible + ' p\u00e9ricope' + vPl + ' affich\u00e9e' + vPl + ' sur ' + allCards.length + '.';
        }
      }
    }

    function resetIntroFilter() {
      if (searchInput) searchInput.value = '';
      activeMvt = 'tous';
      mvtBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-cd-mvt-filter') === 'tous' ? 'true' : 'false');
      });
      applyIntroFilter();
    }

    if (searchInput) searchInput.addEventListener('input', applyIntroFilter);
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        resetIntroFilter();
        if (searchInput) searchInput.focus();
      });
    }
    mvtBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        activeMvt = btn.getAttribute('data-cd-mvt-filter') || 'tous';
        mvtBtns.forEach(function (b) {
          b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
        });
        applyIntroFilter();
      });
    });

    /* Si on clique un lien TOC vers un mouvement (#mvtK) masqué par le filtre, réinitialiser */
    document.addEventListener('click', function (e) {
      var a = e.target && e.target.closest('a[href^="#"]');
      if (!a) return;
      var id = a.getAttribute('href').slice(1);
      if (!id) return;
      var target = document.getElementById(id);
      if (target && (target.classList.contains('is-hidden') || target.closest('.is-hidden'))) {
        resetIntroFilter();
      }
    });
  }
})();
