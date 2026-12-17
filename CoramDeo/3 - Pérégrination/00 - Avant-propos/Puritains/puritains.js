/* ==========================================================================
   Programme d'études puritaines Coram Deo (puritains.js)
   Suivi local (localStorage), filtres accessibles, simulateur dynamique
   (TOTAL_PAGES calculé sur les 18 modules = 7 180 p.), import JSON sécurisé
   (liste blanche stricte + plafond 64 Kio) et ouverture des <details> en print.
   ========================================================================== */
(function () {
  'use strict';

  var STORAGE_KEY = 'ss_puritains_progress_v1';
  var MAX_IMPORT_BYTES = 65536;
  var toastTimer = null;

  var modBoxes = [].slice.call(document.querySelectorAll('input[data-mod]'));
  var delivBoxes = [].slice.call(document.querySelectorAll('input[data-deliv]'));
  var modCards = [].slice.call(document.querySelectorAll('.pur-mod'));

  var ALLOWED_MOD_IDS = modBoxes
    .map(function (cb) { return cb.getAttribute('data-mod'); })
    .filter(Boolean);
  var ALLOWED_DELIV_IDS = delivBoxes
    .map(function (cb) { return cb.getAttribute('data-deliv'); })
    .filter(Boolean);

  function computeTotalPages() {
    var sum = 0;
    modCards.forEach(function (card) {
      var attr = parseInt(card.getAttribute('data-pages') || '', 10);
      if (attr > 0) {
        sum += attr;
        return;
      }
      var meta = card.querySelector('.pur-mod__meta');
      var m = meta && (meta.textContent || '').match(/~(\d+)\s*p\./);
      if (m) sum += parseInt(m[1], 10);
    });
    return sum || 7180;
  }

  var TOTAL_PAGES = computeTotalPages();

  function isPlainObject(val) {
    return !!(val && typeof val === 'object' && !Array.isArray(val));
  }

  function sanitizeMap(rawMap, allowedIds) {
    var out = Object.create(null);
    if (!isPlainObject(rawMap)) return out;
    for (var i = 0; i < allowedIds.length; i++) {
      var id = allowedIds[i];
      if (Object.prototype.hasOwnProperty.call(rawMap, id) && Boolean(rawMap[id])) {
        out[id] = true;
      }
    }
    return out;
  }

  function sanitizeState(raw) {
    var src = isPlainObject(raw) ? raw : {};
    var ps = parseInt(src.ps119, 10);
    var wh = parseInt(src.weeklyHours, 10);
    return {
      modules: sanitizeMap(src.modules, ALLOWED_MOD_IDS),
      deliverables: sanitizeMap(src.deliverables, ALLOWED_DELIV_IDS),
      ps119: Math.max(0, Math.min(190, isNaN(ps) ? 0 : ps)),
      weeklyHours: Math.max(6, Math.min(18, isNaN(wh) ? 11 : wh))
    };
  }

  function emptyState() {
    return sanitizeState(null);
  }

  function showToast(msg) {
    var el = document.getElementById('pur-toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.remove('pur-hidden');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      el.classList.add('pur-hidden');
    }, 3600);
  }

  function loadState() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return emptyState();
      var parsed = JSON.parse(raw);
      return sanitizeState(parsed);
    } catch (e) {
      return emptyState();
    }
  }

  function saveState(st) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(st));
    } catch (e) {
      /* stockage privé ou quota plein */
    }
  }

  var state = loadState();
  var psInput = document.getElementById('ps119-count');
  var psPct = document.getElementById('ps119-pct');
  var subProg = document.getElementById('pur-subbar-prog');

  function setBar(barId, txtId, done, total, showPct) {
    var bar = document.getElementById(barId);
    var txt = document.getElementById(txtId);
    var pct = total ? Math.round((done / total) * 100) : 0;
    if (bar) {
      bar.setAttribute('aria-valuenow', String(done));
      var fill = bar.querySelector('.pur-meter__fill');
      if (fill) fill.style.width = pct + '%';
    }
    if (txt) {
      txt.textContent = showPct ? (done + ' / ' + total + ' (' + pct + ' %)') : (done + ' / ' + total);
    }
  }

  function syncProgressUI() {
    var totalDone = 0;
    var byYear = { '1': 0, '2': 0, '3': 0 };

    modBoxes.forEach(function (cb) {
      var id = cb.getAttribute('data-mod');
      var checked = !!state.modules[id];
      cb.checked = checked;
      var card = cb.closest('.pur-mod');
      if (card) {
        card.classList.toggle('is-done', checked);
        var yr = card.getAttribute('data-year');
        if (checked && byYear[yr] !== undefined) byYear[yr]++;
      }
      if (checked) totalDone++;
    });

    delivBoxes.forEach(function (cb) {
      var id = cb.getAttribute('data-deliv');
      var checked = !!state.deliverables[id];
      cb.checked = checked;
      var card = cb.closest('.pur-deliv');
      if (card) card.classList.toggle('is-done', checked);
    });

    setBar('prog-all-bar', 'prog-all-txt', totalDone, modBoxes.length, true);
    setBar('prog-y1-bar', 'prog-y1-txt', byYear['1'], 6, false);
    setBar('prog-y2-bar', 'prog-y2-txt', byYear['2'], 6, false);
    setBar('prog-y3-bar', 'prog-y3-txt', byYear['3'], 6, false);

    if (subProg) {
      subProg.textContent = totalDone + ' / ' + modBoxes.length + ' modules';
    }
    if (psInput) {
      psInput.value = String(state.ps119);
    }
    if (psPct) {
      psPct.textContent = Math.round((state.ps119 / 190) * 100) + ' %';
    }

    applyModuleFilters();
  }

  modBoxes.forEach(function (cb) {
    cb.addEventListener('change', function () {
      var id = cb.getAttribute('data-mod');
      if (ALLOWED_MOD_IDS.indexOf(id) !== -1) {
        if (cb.checked) state.modules[id] = true;
        else delete state.modules[id];
        saveState(state);
        syncProgressUI();
      }
    });
  });

  delivBoxes.forEach(function (cb) {
    cb.addEventListener('change', function () {
      var id = cb.getAttribute('data-deliv');
      if (ALLOWED_DELIV_IDS.indexOf(id) !== -1) {
        if (cb.checked) state.deliverables[id] = true;
        else delete state.deliverables[id];
        saveState(state);
        syncProgressUI();
      }
    });
  });

  function updatePs119(val) {
    var n = Math.max(0, Math.min(190, parseInt(val, 10) || 0));
    state.ps119 = n;
    saveState(state);
    syncProgressUI();
  }

  if (psInput) {
    psInput.addEventListener('change', function () { updatePs119(psInput.value); });
  }
  var psDec = document.getElementById('ps119-dec');
  var psInc = document.getElementById('ps119-inc');
  if (psDec) psDec.addEventListener('click', function () { updatePs119(state.ps119 - 1); });
  if (psInc) psInc.addEventListener('click', function () { updatePs119(state.ps119 + 1); });

  /* Filtres tableau Corpus */
  var corpusBtns = [].slice.call(document.querySelectorAll('[data-corpus-filter]'));
  var corpusRows = [].slice.call(document.querySelectorAll('#tbl-corpus tbody tr'));
  var corpusStatus = document.getElementById('pur-corpus-status');
  corpusBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var pole = btn.getAttribute('data-corpus-filter');
      corpusBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
      });
      var shown = 0;
      corpusRows.forEach(function (tr) {
        var poles = (tr.getAttribute('data-poles') || '').split(' ');
        var show = pole === 'tous' || poles.indexOf(pole) >= 0;
        tr.classList.toggle('pur-row-hidden', !show);
        if (show) shown++;
      });
      if (corpusStatus) {
        var pl = shown > 1 ? 's' : '';
        corpusStatus.textContent = pole === 'tous'
          ? (corpusRows.length + ' auteurs affich\u00e9s.')
          : (shown + ' auteur' + pl + ' affich\u00e9' + pl + ' sur ' + corpusRows.length + '.');
      }
    });
  });

  /* Filtres 18 Modules */
  var activeAuthor = 'tous';
  var hideDoneCb = document.getElementById('pur-hide-done');
  var authorBtns = [].slice.call(document.querySelectorAll('[data-mod-author]'));
  var phases = [].slice.call(document.querySelectorAll('.pur-phase'));
  var years = [].slice.call(document.querySelectorAll('.pur-year'));
  var modStatus = document.getElementById('pur-mod-status');
  var modEmpty = document.getElementById('pur-mod-empty');
  var modResetBtn = document.getElementById('pur-mod-reset-filter');

  function applyModuleFilters() {
    var hideDone = !!(hideDoneCb && hideDoneCb.checked);
    var visible = 0;
    modCards.forEach(function (card) {
      var authors = (card.getAttribute('data-authors') || '').split(' ');
      var matchAuthor = activeAuthor === 'tous' || authors.indexOf(activeAuthor) >= 0;
      var matchDone = !hideDone || !card.classList.contains('is-done');
      var show = matchAuthor && matchDone;
      card.classList.toggle('pur-hidden', !show);
      if (show) visible++;
    });
    phases.forEach(function (ph) {
      var anyVis = ph.querySelector('.pur-mod:not(.pur-hidden)') !== null;
      ph.classList.toggle('pur-hidden', !anyVis);
    });
    years.forEach(function (yr) {
      var anyVis = yr.querySelector('.pur-phase:not(.pur-hidden)') !== null;
      yr.classList.toggle('pur-hidden', !anyVis);
    });
    if (modEmpty) {
      modEmpty.classList.toggle('pur-hidden', visible > 0);
    }
    if (modStatus) {
      var filtering = (activeAuthor !== 'tous') || hideDone;
      if (!filtering) {
        modStatus.textContent = modCards.length + ' modules affich\u00e9s.';
      } else if (visible === 0) {
        modStatus.textContent = 'Aucun module ne correspond aux filtres actifs.';
      } else {
        var pl = visible > 1 ? 's' : '';
        modStatus.textContent = visible + ' module' + pl + ' affich\u00e9' + pl + ' sur ' + modCards.length + '.';
      }
    }
  }

  function resetModuleFilters() {
    activeAuthor = 'tous';
    if (hideDoneCb) hideDoneCb.checked = false;
    authorBtns.forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-mod-author') === 'tous' ? 'true' : 'false');
    });
    applyModuleFilters();
  }

  authorBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      activeAuthor = btn.getAttribute('data-mod-author') || 'tous';
      authorBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
      });
      applyModuleFilters();
    });
  });
  if (hideDoneCb) {
    hideDoneCb.addEventListener('change', applyModuleFilters);
  }
  if (modResetBtn) {
    modResetBtn.addEventListener('click', resetModuleFilters);
  }

  /* Simulateur de cadence */
  var rangeEl = document.getElementById('pur-hours-range');
  var rangeOut = document.getElementById('pur-hours-out');
  var simDaily = document.getElementById('sim-daily');
  var simPages = document.getElementById('sim-pages');
  var simDur = document.getElementById('sim-duration');
  var simMode = document.getElementById('sim-mode');

  function updateSimulator(hours) {
    var h = Math.max(6, Math.min(18, parseInt(hours, 10) || 11));
    state.weeklyHours = h;
    if (rangeEl) rangeEl.value = String(h);
    if (rangeOut) rangeOut.textContent = h + ' h / sem.';

    var minsPerDay = Math.round((h * 60) / 5);
    var dh = Math.floor(minsPerDay / 60);
    var dm = minsPerDay % 60;
    if (simDaily) {
      simDaily.textContent = dh + ' h ' + (dm < 10 ? '0' : '') + dm + ' / matin';
    }

    var pagesPerWeek = Math.round(h * 5.5);
    if (simPages) {
      simPages.textContent = '~' + pagesPerWeek + ' p. / sem.';
    }

    var activeWeeks = TOTAL_PAGES / Math.max(20, pagesPerWeek);
    var totalMonths = Math.round((activeWeeks * 1.33) / 4.33);
    var yrs = (totalMonths / 12).toFixed(1).replace('.', ',');
    if (simDur) {
      simDur.textContent = totalMonths + ' mois (' + yrs + ' ans)';
    }

    if (simMode) {
      if (h <= 8) simMode.textContent = 'Croisi\u00e8re contemplative';
      else if (h <= 13) simMode.textContent = 'Parcours \u00e9quilibr\u00e9';
      else simMode.textContent = 'Rythme intensif';
    }
  }

  if (rangeEl) {
    rangeEl.addEventListener('input', function () {
      updateSimulator(rangeEl.value);
      saveState(state);
    });
  }

  /* Export / Import JSON sécurisé & Réinitialisation */
  var exportBtn = document.getElementById('pur-export-json');
  if (exportBtn) {
    exportBtn.addEventListener('click', function () {
      var payload = {
        programme: 'Programme d\'\u00e9tudes puritaines Coram Deo',
        exporte_le: new Date().toISOString(),
        suivi: state
      };
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json;charset=utf-8' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = 'suivi-etudes-puritaines-coram-deo.json';
      document.body.appendChild(a);
      a.click();
      setTimeout(function () {
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      }, 200);
      showToast('Sauvegarde JSON t\u00e9l\u00e9charg\u00e9e.');
    });
  }

  function importJsonText(text) {
    var data = JSON.parse(String(text || ''));
    if (!isPlainObject(data)) {
      throw new Error('racine non-objet');
    }
    var src = isPlainObject(data.suivi) ? data.suivi : data;
    if (!isPlainObject(src)) {
      throw new Error('suivi invalide');
    }
    state = sanitizeState(src);
    saveState(state);
    updateSimulator(state.weeklyHours);
    syncProgressUI();
    return state;
  }

  var importBtn = document.getElementById('pur-import-btn');
  var importFile = document.getElementById('pur-import-file');
  if (importBtn && importFile) {
    importBtn.addEventListener('click', function () { importFile.click(); });
    importFile.addEventListener('change', function () {
      var file = importFile.files && importFile.files[0];
      if (!file) return;
      if (typeof file.size === 'number' && file.size > MAX_IMPORT_BYTES) {
        showToast('Fichier trop volumineux (limite : 64 Kio).');
        importFile.value = '';
        return;
      }
      var reader = new FileReader();
      reader.onerror = function () {
        showToast('Erreur de lecture du fichier JSON.');
        importFile.value = '';
      };
      reader.onload = function () {
        try {
          importJsonText(reader.result);
          showToast('Suivi import\u00e9 avec succ\u00e8s.');
        } catch (err) {
          showToast('Fichier JSON invalide : impossible d\'importer le suivi.');
        }
        importFile.value = '';
      };
      reader.readAsText(file);
    });
  }

  var confirmReset = document.getElementById('pur-confirm-reset');
  if (confirmReset) {
    confirmReset.addEventListener('click', function () {
      state = emptyState();
      saveState(state);
      updateSimulator(state.weeklyHours);
      syncProgressUI();
      var dlg = document.getElementById('pur-reset-dialog');
      if (dlg && dlg.open) dlg.close();
      showToast('Suivi local r\u00e9initialis\u00e9.');
    });
  }

  /* Impression vectorielle : ouvrir les <details class="pur-details"> fermés pendant l'impression */
  var printBtn = document.getElementById('pur-print-btn');
  if (printBtn) {
    printBtn.addEventListener('click', function () { window.print(); });
  }

  var printOpenedDetails = [];
  window.addEventListener('beforeprint', function () {
    printOpenedDetails = [];
    [].forEach.call(document.querySelectorAll('details.pur-details'), function (d) {
      if (!d.open) {
        d.open = true;
        printOpenedDetails.push(d);
      }
    });
  });
  window.addEventListener('afterprint', function () {
    printOpenedDetails.forEach(function (d) { d.open = false; });
    printOpenedDetails = [];
  });

  /* Exposition contrôlée en lecture/test pour validation automatisée */
  window.__PURITAINS__ = {
    TOTAL_PAGES: TOTAL_PAGES,
    MAX_IMPORT_BYTES: MAX_IMPORT_BYTES,
    sanitizeState: sanitizeState,
    importJsonText: importJsonText
  };

  updateSimulator(state.weeklyHours);
  syncProgressUI();
})();
