/* ==========================================================================
   Sola Scriptura · Evangile : Comportements ergonomiques MWG (evangile.js)
   Zero dependance reseau, zero fetch() : autonome en file://, localhost
   et GitHub Pages. Coexiste avec assets/nav.js sans conflit.
   ========================================================================== */
(function () {
  'use strict';

  var docEl = document.documentElement;
  var body = document.body;
  if (!body) return;

  var isHome = body.classList.contains('ev-home');
  var isPortal = body.classList.contains('ev-portal');
  var isLeaf = body.classList.contains('ev-leaf');
  var isCd = body.classList.contains('cd-treatise') ||
    body.classList.contains('cd-intro') ||
    body.classList.contains('cd-pericope');
  if (!isHome && !isPortal && !isLeaf && !isCd) return;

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

  function supportsCSS(prop, val) {
    try {
      return !!(window.CSS && window.CSS.supports && window.CSS.supports(prop, val));
    } catch (e) {
      return false;
    }
  }

  /* ------------------------------------------------------------------------
     1. Barre de progression : fallback compositor-only scaleX()
        Active uniquement si animation-timeline: scroll() n'est pas supporte.
     ------------------------------------------------------------------------ */
  var progressEl = document.querySelector('.ev-progress');
  var hasScrollTimeline = supportsCSS('animation-timeline', 'scroll()');
  var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function updateProgressFallback() {
    if (!progressEl) return;
    var max = docEl.scrollHeight - window.innerHeight;
    var ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
    progressEl.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';
  }

  if (progressEl && (!hasScrollTimeline || prefersReduced)) {
    var progTick = false;
    var onProgScroll = function () {
      if (progTick) return;
      progTick = true;
      window.requestAnimationFrame(function () {
        updateProgressFallback();
        progTick = false;
      });
    };
    window.addEventListener('scroll', onProgScroll, { passive: true });
    window.addEventListener('resize', onProgScroll, { passive: true });
    updateProgressFallback();
  }

  /* ------------------------------------------------------------------------
     2. Coordination de la barre globale (.ss-bar) & sous-barre (.ev-subbar)
        Une seule barre collante en lecture active + scroll-padding-top exact.
     ------------------------------------------------------------------------ */
  var ssBar = document.querySelector('.ss-bar');
  var subBar = document.querySelector('.ev-subbar');
  var barHidden = false;
  var barH = 0;
  var subH = 0;

  function syncStickyMetrics() {
    barH = ssBar ? Math.ceil(ssBar.getBoundingClientRect().height) : 0;
    subH = subBar ? Math.ceil(subBar.getBoundingClientRect().height) : 0;
    var visibleBar = (ssBar && !barHidden) ? barH : 0;
    docEl.style.setProperty('--ev-bar-offset', visibleBar + 'px');
    docEl.style.setProperty('--ev-subbar-h', subH + 'px');
    docEl.style.setProperty('--ev-sticky-h', (visibleBar + subH) + 'px');
  }

  function setBarHidden(hidden) {
    if (barHidden === hidden) return;
    barHidden = hidden;
    docEl.classList.toggle('ev-bar-hidden', hidden);
    syncStickyMetrics();
  }

  syncStickyMetrics();
  if ('ResizeObserver' in window) {
    var ro = new ResizeObserver(syncStickyMetrics);
    if (ssBar) ro.observe(ssBar);
    if (subBar) ro.observe(subBar);
  } else {
    window.addEventListener('resize', syncStickyMetrics, { passive: true });
  }

  if (ssBar && (isPortal || isLeaf || isCd)) {
    var lastY = window.scrollY || 0;
    var scrollTick = false;
    window.addEventListener('scroll', function () {
      if (scrollTick) return;
      scrollTick = true;
      window.requestAnimationFrame(function () {
        var maxScroll = Math.max(0, docEl.scrollHeight - window.innerHeight);
        var y = Math.max(0, Math.min(window.scrollY || 0, maxScroll));
        var delta = y - lastY;
        var prefsOpen = !!document.querySelector('.ss-prefs:not([hidden])');
        var barFocused = ssBar.matches(':focus-within') || ssBar.classList.contains('is-open') || prefsOpen;

        if (barFocused || y <= Math.max(barH + 16, 64)) {
          setBarHidden(false);
        } else if (delta > 10 && y > barH + 56) {
          setBarHidden(true);
        } else if (delta < -14) {
          setBarHidden(false);
        }
        lastY = y;
        scrollTick = false;
      });
    }, { passive: true });

    ssBar.addEventListener('focusin', function () {
      setBarHidden(false);
    });
  }

  /* ------------------------------------------------------------------------
     3. Atterrissage exact des ancres profondes (#hash) au chargement direct
        Garantit que la cible est visible apres calcul des hauteurs sticky.
     ------------------------------------------------------------------------ */
  function alignInitialHash() {
    var rawHash = window.location.hash;
    if (!rawHash || rawHash.length < 2) return;
    var id = rawHash.slice(1);
    try {
      id = decodeURIComponent(id);
    } catch (e) { /* noop */ }
    var target = document.getElementById(id);
    if (!target) return;
    syncStickyMetrics();
    var rect = target.getBoundingClientRect();
    var sticky = barH + subH;
    var vh = window.innerHeight || docEl.clientHeight || 0;
    if (rect.top < sticky - 2 || rect.top >= vh - 24) {
      var prevBehavior = docEl.style.scrollBehavior;
      docEl.style.scrollBehavior = 'auto';
      target.scrollIntoView({ behavior: 'instant', block: 'start' });
      docEl.style.scrollBehavior = prevBehavior;
    }
  }

  if (window.location.hash && window.location.hash.length > 1) {
    alignInitialHash();
    window.requestAnimationFrame(alignInitialHash);
    window.addEventListener('load', alignInitialHash, { once: true });
  }

  /* ------------------------------------------------------------------------
     4. Ouverture temporaire des <details> de contenu a l'impression
        Couvre beforeprint/afterprint et l'emulation media print.
     ------------------------------------------------------------------------ */
  var PRINT_DETAILS_SEL = 'details.ev-passage-box, details.sources, details.repli, details.ev-hero-verse, details.pur-details';

  function openDetailsForPrint() {
    [].forEach.call(document.querySelectorAll(PRINT_DETAILS_SEL), function (d) {
      if (!d.open) {
        d.setAttribute('data-ev-print-opened', 'true');
        d.open = true;
      }
    });
  }

  function restoreDetailsAfterPrint() {
    [].forEach.call(document.querySelectorAll('details[data-ev-print-opened="true"]'), function (d) {
      d.open = false;
      d.removeAttribute('data-ev-print-opened');
    });
  }

  window.addEventListener('beforeprint', openDetailsForPrint);
  window.addEventListener('afterprint', restoreDetailsAfterPrint);
  if (window.matchMedia) {
    var printMql = window.matchMedia('print');
    var onPrintMedia = function (ev) {
      if (ev.matches) openDetailsForPrint();
      else restoreDetailsAfterPrint();
    };
    if (typeof printMql.addEventListener === 'function') {
      printMql.addEventListener('change', onPrintMedia);
    }
    if (printMql.matches) openDetailsForPrint();
  }

  /* ------------------------------------------------------------------------
     5. Scrollspy moderne (scroll-target-group + aria-current) & fallback IO
     ------------------------------------------------------------------------ */
  function setupScrollspy(linkSelector) {
    var links = [].slice.call(document.querySelectorAll(linkSelector));
    if (!links.length) return;

    var linkById = {};
    var targets = [];
    links.forEach(function (a) {
      var href = a.getAttribute('href') || '';
      if (href.charAt(0) !== '#') return;
      var id = href.slice(1);
      var el = id ? document.getElementById(id) : null;
      if (el) {
        linkById[id] = a;
        targets.push(el);
      }
    });
    if (!targets.length) return;

    var nativeTargetGroup = supportsCSS('scroll-target-group', 'auto');

    function markActive(activeLink) {
      links.forEach(function (l) {
        var active = l === activeLink;
        l.classList.toggle('is-active', active);
        if (active) l.setAttribute('aria-current', 'location');
        else l.removeAttribute('aria-current');
      });
    }

    if (nativeTargetGroup) {
      var syncAria = function () {
        var cur = null;
        for (var i = 0; i < links.length; i++) {
          try {
            if (links[i].matches(':target-current')) {
              cur = links[i];
              break;
            }
          } catch (e) { /* noop */ }
        }
        if (cur) {
          links.forEach(function (l) {
            if (l === cur) l.setAttribute('aria-current', 'location');
            else l.removeAttribute('aria-current');
          });
        }
      };
      var ariaTimer = 0;
      var scheduleAria = function () {
        if (ariaTimer) window.clearTimeout(ariaTimer);
        ariaTimer = window.setTimeout(syncAria, 120);
      };
      document.addEventListener('scrollend', syncAria, { passive: true });
      window.addEventListener('scroll', scheduleAria, { passive: true });
      window.addEventListener('hashchange', scheduleAria);
      syncAria();
      return;
    }

    if ('IntersectionObserver' in window) {
      var visibleSet = [];
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          var idx = visibleSet.indexOf(en.target);
          if (en.isIntersecting && idx < 0) visibleSet.push(en.target);
          else if (!en.isIntersecting && idx >= 0) visibleSet.splice(idx, 1);
        });
        for (var i = 0; i < targets.length; i++) {
          if (visibleSet.indexOf(targets[i]) >= 0) {
            markActive(linkById[targets[i].id]);
            return;
          }
        }
      }, { rootMargin: '-22% 0px -65% 0px', threshold: 0 });
      targets.forEach(function (t) { io.observe(t); });
    }
  }

  if (isLeaf || isCd) {
    setupScrollspy('.ev-toc__list a[href^="#"]');
    setupScrollspy('.ev-subbar__links a[href^="#"]');
    setupScrollspy('.sommaire a[href^="#"]');
  } else if (isPortal) {
    setupScrollspy('.ev-subbar__links a[href^="#"]');
  } else if (isHome) {
    setupScrollspy('.ss-bar__links a[href^="#"]');
  }

  /* ------------------------------------------------------------------------
     6. Dialogues natifs (<dialog class="ev-dialog" closedby="any">)
        Ouverture declarative + fallback Safari light-dismiss + filtre interne.
     ------------------------------------------------------------------------ */
  var supportsClosedBy = ('HTMLDialogElement' in window) && ('closedBy' in HTMLDialogElement.prototype);

  function openDialogById(id) {
    var dlg = id ? document.getElementById(id) : null;
    if (!dlg || typeof dlg.showModal !== 'function') return;
    if (!dlg.open) dlg.showModal();
  }

  document.addEventListener('click', function (e) {
    var openTrigger = e.target && e.target.closest('[data-ev-open-dialog]');
    if (openTrigger) {
      var targetId = openTrigger.getAttribute('data-ev-open-dialog');
      var dlg = targetId ? document.getElementById(targetId) : null;
      if (dlg && !dlg.open) {
        e.preventDefault();
        openDialogById(targetId);
      }
      return;
    }

    var closeTrigger = e.target && e.target.closest('[data-ev-close-dialog]');
    if (closeTrigger) {
      var parentDlg = closeTrigger.closest('dialog');
      if (parentDlg && parentDlg.open) parentDlg.close();
      return;
    }

    /* Ferme le tiroir/dialogue si on clique un lien ancre interne */
    var anchor = e.target && e.target.closest('dialog.ev-dialog a[href^="#"]');
    if (anchor) {
      var hostDlg = anchor.closest('dialog');
      if (hostDlg && hostDlg.open) hostDlg.close();
    }
  });

  /* Fallback light-dismiss (Safari) + filtre interne dans les dialogues */
  [].forEach.call(document.querySelectorAll('dialog.ev-dialog'), function (dlg) {
    if (!supportsClosedBy && dlg.getAttribute('closedby') === 'any') {
      var pressedOutside = false;
      var isOutside = function (ev) {
        var r = dlg.getBoundingClientRect();
        return ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom;
      };
      dlg.addEventListener('pointerdown', function (ev) {
        pressedOutside = isOutside(ev);
      });
      dlg.addEventListener('pointerup', function (ev) {
        if (pressedOutside && isOutside(ev) && dlg.open) {
          dlg.close();
        }
        pressedOutside = false;
      });
    }

    var filterInput = dlg.querySelector('[data-ev-dialog-filter]');
    var items = [].slice.call(dlg.querySelectorAll('[data-ev-dialog-item]'));
    if (filterInput && items.length) {
      var indexed = items.map(function (el) {
        return { el: el, text: norm((el.getAttribute('data-search') || '') + ' ' + (el.textContent || '')) };
      });
      filterInput.addEventListener('input', function () {
        var q = norm(filterInput.value);
        var tokens = q ? q.split(' ') : [];
        indexed.forEach(function (it) {
          var ok = true;
          for (var i = 0; i < tokens.length; i++) {
            if (it.text.indexOf(tokens[i]) === -1) {
              ok = false;
              break;
            }
          }
          it.el.classList.toggle('is-hidden', !ok);
        });
      });
      dlg.addEventListener('close', function () {
        if (filterInput.value) {
          filterInput.value = '';
          indexed.forEach(function (it) { it.el.classList.remove('is-hidden'); });
        }
      });
    }
  });

  /* ------------------------------------------------------------------------
     7. Lecteur biblique continu repliable (.ev-passage-box)
     ------------------------------------------------------------------------ */
  [].forEach.call(document.querySelectorAll('.ev-passage-box'), function (box) {
    var btns = [].slice.call(box.querySelectorAll('[data-ev-passage-view]'));
    if (!btns.length) return;
    btns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var mode = btn.getAttribute('data-ev-passage-view') || 'flow';
        box.setAttribute('data-view', mode);
        btns.forEach(function (b) {
          b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
        });
      });
    });
  });

  /* ------------------------------------------------------------------------
     8. Outils de filtrage & tout deplier/replier sur portails (body.ev-portal)
     ------------------------------------------------------------------------ */
  if (isPortal) {
    var pInput = document.getElementById('ev-sermon-search');
    var pClear = document.querySelector('[data-ev-search-clear]');
    var pStatus = document.querySelector('[data-ev-filter-status]');
    var pBlocBtns = [].slice.call(document.querySelectorAll('[data-ev-bloc-filter]'));
    var pSermons = [].slice.call(document.querySelectorAll('li.sermon'));
    var pBlocs = [].slice.call(document.querySelectorAll('section.bloc'));
    var pToggleAll = document.querySelector('[data-ev-toggle-all]');
    var activeBloc = 'tous';

    var pIndex = pSermons.map(function (el) {
      var blocSec = el.closest('section.bloc');
      return {
        el: el,
        blocId: el.getAttribute('data-bloc') || (blocSec ? blocSec.id : ''),
        text: norm((el.getAttribute('data-search') || '') + ' ' + (el.textContent || ''))
      };
    });

    function applyPortalFilter() {
      var q = norm(pInput ? pInput.value : '');
      var tokens = q ? q.split(' ') : [];
      var visible = 0;

      pIndex.forEach(function (it) {
        var okBloc = (activeBloc === 'tous') || (it.blocId === activeBloc);
        var okText = true;
        for (var i = 0; i < tokens.length; i++) {
          if (it.text.indexOf(tokens[i]) === -1) {
            okText = false;
            break;
          }
        }
        var show = okBloc && okText;
        it.el.classList.toggle('is-hidden', !show);
        if (show) visible++;
      });

      var filtering = (activeBloc !== 'tous') || (tokens.length > 0);
      pBlocs.forEach(function (b) {
        if (!filtering) {
          b.classList.remove('is-hidden');
        } else {
          var hasVis = b.querySelector('li.sermon:not(.is-hidden)') !== null;
          b.classList.toggle('is-hidden', !hasVis);
        }
      });

      if (pClear) {
        pClear.classList.toggle('is-hidden', !filtering);
      }

      if (pStatus) {
        if (!filtering) {
          pStatus.textContent = pSermons.length + ' sermons affich\u00e9s.';
        } else if (visible === 0) {
          pStatus.textContent = 'Aucun sermon ne correspond \u00e0 ce filtre. R\u00e9initialisez pour tout afficher.';
        } else {
          pStatus.textContent = visible + ' sermon' + (visible > 1 ? 's' : '') + ' affich\u00e9' + (visible > 1 ? 's' : '') + ' sur ' + pSermons.length + '.';
        }
      }
      if (!hasScrollTimeline) updateProgressFallback();
    }

    function resetPortalFilter() {
      if (pInput) pInput.value = '';
      activeBloc = 'tous';
      pBlocBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-ev-bloc-filter') === 'tous' ? 'true' : 'false');
      });
      applyPortalFilter();
    }

    if (pInput) pInput.addEventListener('input', applyPortalFilter);
    if (pClear) {
      pClear.addEventListener('click', function () {
        resetPortalFilter();
        if (pInput) pInput.focus();
      });
    }
    pBlocBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        activeBloc = btn.getAttribute('data-ev-bloc-filter') || 'tous';
        pBlocBtns.forEach(function (b) {
          b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
        });
        applyPortalFilter();
      });
    });

    /* Si on clique un lien interne vers un sermon masque par le filtre, reinitialiser */
    document.addEventListener('click', function (e) {
      var a = e.target && e.target.closest('a[href^="#sermon-"]');
      if (!a) return;
      var target = document.getElementById(a.getAttribute('href').slice(1));
      if (target && target.classList.contains('is-hidden')) {
        resetPortalFilter();
      }
    });

    /* Tout deplier / tout replier les <details class="repli"> */
    if (pToggleAll) {
      var getAllRepli = function () {
        return [].slice.call(document.querySelectorAll('#sermons details.repli'));
      };
      var syncToggleBtn = function () {
        var list = getAllRepli();
        if (!list.length) return;
        var allOpen = list.every(function (d) { return d.open; });
        pToggleAll.setAttribute('aria-expanded', allOpen ? 'true' : 'false');
        var lbl = pToggleAll.querySelector('[data-ev-toggle-label]');
        if (lbl) lbl.textContent = allOpen ? 'Tout replier' : 'Tout d\u00e9plier';
        else pToggleAll.textContent = allOpen ? 'Tout replier' : 'Tout d\u00e9plier';
      };
      pToggleAll.addEventListener('click', function () {
        var list = getAllRepli();
        var expand = pToggleAll.getAttribute('aria-expanded') !== 'true';
        list.forEach(function (d) { d.open = expand; });
        syncToggleBtn();
      });
      document.addEventListener('toggle', function (e) {
        if (e.target && e.target.matches && e.target.matches('#sermons details.repli')) {
          syncToggleBtn();
        }
      }, true);
      syncToggleBtn();
    }
  }

  /* ------------------------------------------------------------------------
     9. Filtrage ameliore sur le portail racine (body.ev-home : index.html)
        Corrige : synchronisation .acces (27 pastilles), .divider orphelins,
        et reinitialisation automatique sur clic pont .mini-btn--pont.
     ------------------------------------------------------------------------ */
  if (isHome && !docEl.hasAttribute('data-ev-home-bound')) {
    docEl.setAttribute('data-ev-home-bound', 'true');

    var hInput = document.getElementById('filtre-texte');
    var hClear = document.getElementById('filtre-effacer');
    var hStatus = document.getElementById('recherche-statut');
    var hPoleBtns = [].slice.call(document.querySelectorAll('[data-pole-filtre]'));
    var hItems = [].slice.call(document.querySelectorAll('[data-filtrable]'));
    var hGroups = [].slice.call(document.querySelectorAll('[data-groupe-filtrable]'));
    var hAccesList = document.querySelector('#livres .acces');
    var hAccesItems = hAccesList ? [].slice.call(hAccesList.querySelectorAll('li')) : [];
    var hDividers = [].slice.call(document.querySelectorAll('main .divider, main .ev-divider'));

    var hIndex = hItems.map(function (el) {
      return {
        el: el,
        pole: el.getAttribute('data-pole') || '',
        text: norm((el.getAttribute('data-search') || '') + ' ' + (el.textContent || ''))
      };
    });

    var hActivePole = 'tous';
    var hPoleLabels = {
      'tous': 'tous les p\u00f4les',
      'vision-mission': 'Vision et Mission',
      'fondations-at': 'Fondations et Ancien Testament',
      'coramdeo-nt': 'Nouveau Testament · Coram Deo',
      'evangile': 'Nouveau Testament · \u00c9vangile'
    };

    function isDividerEl(el) {
      return !!(el && (el.classList.contains('divider') || el.classList.contains('ev-divider')));
    }

    function syncOrphanDividers(filtering) {
      if (!filtering) {
        hDividers.forEach(function (div) {
          div.classList.remove('is-hidden');
        });
        return;
      }
      var containers = [];
      hDividers.forEach(function (div) {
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
          } else if (child.classList.contains('pole-tete')) {
            if (lastKind === 'none') lastKind = 'header';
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

    function applyHomeFilter() {
      var q = norm(hInput ? hInput.value : '');
      var tokens = q ? q.split(' ') : [];
      var visible = 0;

      hIndex.forEach(function (it) {
        var matchPole = (hActivePole === 'tous') || (it.pole === hActivePole);
        var matchText = true;
        for (var i = 0; i < tokens.length; i++) {
          if (it.text.indexOf(tokens[i]) === -1) {
            matchText = false;
            break;
          }
        }
        var show = matchPole && matchText;
        it.el.classList.toggle('is-hidden', !show);
        if (show) visible++;
      });

      var filtering = (hActivePole !== 'tous') || (tokens.length > 0);

      hGroups.forEach(function (grp) {
        if (!filtering) {
          grp.classList.remove('is-hidden');
        } else {
          var hasVis = grp.querySelector('[data-filtrable]:not(.is-hidden)') !== null;
          grp.classList.toggle('is-hidden', !hasVis);
        }
      });

      [].forEach.call(document.querySelectorAll('#peregrination, #coramdeo-nt, #coram-deo, #evangile'), function (box) {
        if (!filtering) {
          box.classList.remove('is-hidden');
        } else {
          var hasVis = box.querySelector('[data-filtrable]:not(.is-hidden)') !== null;
          box.classList.toggle('is-hidden', !hasVis);
        }
      });

      var apercuSec = document.getElementById('apercu');
      if (apercuSec) apercuSec.classList.toggle('is-hidden', filtering);

      /* Synchronisation des 27 pastilles .acces avec les fiches #livre-NN visibles */
      if (hAccesList && hAccesItems.length) {
        var visAcces = 0;
        hAccesItems.forEach(function (li) {
          if (!filtering) {
            li.classList.remove('is-hidden');
            visAcces++;
            return;
          }
          var a = li.querySelector('a[href^="#"]');
          var tgt = a ? document.getElementById(a.getAttribute('href').slice(1)) : null;
          var show = !!(tgt && !tgt.classList.contains('is-hidden'));
          li.classList.toggle('is-hidden', !show);
          if (show) visAcces++;
        });
        hAccesList.classList.toggle('is-hidden', filtering && visAcces === 0);
      }

      syncOrphanDividers(filtering);

      if (hClear) {
        hClear.classList.toggle('is-hidden', !filtering);
      }

      if (hStatus) {
        if (!filtering) {
          hStatus.textContent = hItems.length + ' fiches affich\u00e9es : 4 trait\u00e9s Vision, 4 parcours Mission, 5 documents d\'Avant-propos, 3 s\u00e9ries AT, 27 livres NT (Coram Deo) et 27 \u00e9tudes NT (\u00c9vangile).';
        } else if (visible === 0) {
          hStatus.textContent = 'Aucune fiche ne correspond \u00e0 cette recherche dans ' + (hPoleLabels[hActivePole] || 'ce p\u00f4le') + '. Utilisez Effacer pour tout r\u00e9afficher.';
        } else {
          var plur = visible > 1 ? ' fiches correspondantes' : ' fiche correspondante';
          var suf = q ? ' pour \u00ab ' + (hInput ? hInput.value.trim() : '') + ' \u00bb' : '';
          hStatus.textContent = visible + plur + ' sur ' + hItems.length + ' (' + (hPoleLabels[hActivePole] || 'tout') + suf + ').';
        }
      }

      if (!hasScrollTimeline) updateProgressFallback();
    }

    function resetHomeFilter() {
      if (hInput) hInput.value = '';
      hActivePole = 'tous';
      hPoleBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-pole-filtre') === 'tous' ? 'true' : 'false');
      });
      applyHomeFilter();
    }

    if (hInput) hInput.addEventListener('input', applyHomeFilter);
    if (hClear) {
      hClear.addEventListener('click', function () {
        resetHomeFilter();
        if (hInput) hInput.focus();
      });
    }
    hPoleBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        hActivePole = btn.getAttribute('data-pole-filtre') || 'tous';
        hPoleBtns.forEach(function (b) {
          b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
        });
        applyHomeFilter();
      });
    });

    /* Clic sur un lien pont (.mini-btn--pont) vers une fiche actuellement masquee */
    document.addEventListener('click', function (e) {
      var link = e.target && e.target.closest('a.mini-btn--pont[href^="#"], a[href^="#livre-"]');
      if (!link) return;
      var id = link.getAttribute('href').slice(1);
      var target = id ? document.getElementById(id) : null;
      if (target && (target.classList.contains('is-hidden') || target.closest('.is-hidden'))) {
        e.preventDefault();
        resetHomeFilter();
        window.requestAnimationFrame(function () {
          target.scrollIntoView({ behavior: prefersReduced ? 'auto' : 'smooth', block: 'start' });
          if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
          target.focus({ preventScroll: true });
          if (window.history && window.history.pushState) {
            window.history.pushState(null, '', '#' + id);
          }
        });
      }
    });
  }
})();
