(function(){
  try {
    var ORDER_KEY = 'halyard-layout-order-v1';
    var COLL_KEY  = 'halyard-layout-collapsed-v1';

    function readJSON(k, fallback){
      try { var v = JSON.parse(localStorage.getItem(k)); return v || fallback; }
      catch(e){ return fallback; }
    }
    function containerKey(parent){
      if (!parent) return null;
      if (parent.classList.contains('grid')) return 'grid';
      if (parent.classList.contains('metrics')) return 'metrics';
      return null;
    }

    var collapsed = readJSON(COLL_KEY, []);
    var collapsedSet = {};
    collapsed.forEach(function(id){ collapsedSet[id] = true; });

    var REM_KEY = 'halyard-removed-v1';
    var removedSet = {};
    readJSON(REM_KEY, []).forEach(function(id){ removedSet[id] = true; });
    function persistRemoved(){ localStorage.setItem(REM_KEY, JSON.stringify(Object.keys(removedSet))); }

    function persistOrder(){
      var out = {};
      ['grid','metrics'].forEach(function(ck){
        var parent = document.querySelector('.' + ck);
        if (!parent) return;
        out[ck] = Array.prototype.slice
          .call(parent.querySelectorAll(':scope > [data-panel]'))
          .map(function(el){ return el.getAttribute('data-panel'); });
      });
      localStorage.setItem(ORDER_KEY, JSON.stringify(out));
    }
    function persistCollapsed(){
      localStorage.setItem(COLL_KEY, JSON.stringify(Object.keys(collapsedSet)));
    }

    function restoreOrder(){
      var saved = readJSON(ORDER_KEY, {});
      ['grid','metrics'].forEach(function(ck){
        var parent = document.querySelector('.' + ck);
        if (!parent || !saved[ck]) return;
        var byId = {};
        Array.prototype.slice
          .call(parent.querySelectorAll(':scope > [data-panel]'))
          .forEach(function(el){ byId[el.getAttribute('data-panel')] = el; });
        // Saved ids first (in saved order), then any new/unknown panels
        // keep their default relative position.
        saved[ck].forEach(function(id){
          if (byId[id]) { parent.appendChild(byId[id]); delete byId[id]; }
        });
        Object.keys(byId).forEach(function(id){ parent.appendChild(byId[id]); });
      });
    }

    function setCollapsed(el, on){
      el.classList.toggle('is-collapsed', on);
      var t = el.querySelector(':scope > .panel-head .lay-toggle')
           || el.querySelector(':scope > .lay-controls .lay-toggle');
      if (t) { t.textContent = on ? '▸' : '▾'; t.title = on ? 'Expand' : 'Collapse'; }
    }

    var dragId = null;
    function addControls(el){
      // Idempotent: a panel re-inserted by a partial refresh already has its
      // controls + listeners, so don't double-wire it.
      if (el.querySelector(':scope > .panel-head .lay-controls')
       || el.querySelector(':scope > .lay-controls')) return;
      var id = el.getAttribute('data-panel');
      var host = el.querySelector(':scope > .panel-head');
      var controls = document.createElement('div');
      controls.className = 'lay-controls';
      var handle = document.createElement('button');
      handle.className = 'lay-handle'; handle.type = 'button';
      handle.textContent = '⠿'; handle.title = 'Drag to reorder';
      handle.setAttribute('aria-label', 'Drag to reorder panel');
      var toggle = document.createElement('button');
      toggle.className = 'lay-toggle'; toggle.type = 'button';
      toggle.textContent = '▾'; toggle.title = 'Collapse';
      toggle.setAttribute('aria-label', 'Collapse or expand panel');
      var remove = document.createElement('button');
      remove.className = 'lay-remove'; remove.type = 'button';
      remove.textContent = '✕'; remove.title = 'Hide panel';
      remove.setAttribute('aria-label', 'Hide panel');
      controls.appendChild(handle); controls.appendChild(toggle); controls.appendChild(remove);
      if (host) { host.appendChild(controls); } else { el.appendChild(controls); }

      remove.addEventListener('click', function(ev){
        ev.stopPropagation();
        removedSet[id] = true; el.classList.add('is-removed');
        persistRemoved(); renderPanelsMenu();
      });

      toggle.addEventListener('click', function(ev){
        ev.stopPropagation();
        var on = !el.classList.contains('is-collapsed');
        if (on) { collapsedSet[id] = true; } else { delete collapsedSet[id]; }
        setCollapsed(el, on);
        persistCollapsed();
        if (typeof refreshAllBtn === 'function') refreshAllBtn();
      });

      handle.addEventListener('mousedown', function(){ el.setAttribute('draggable','true'); });
      handle.addEventListener('mouseup', function(){ el.removeAttribute('draggable'); });
      el.addEventListener('dragstart', function(ev){
        dragId = id; el.classList.add('lay-dragging');
        try { ev.dataTransfer.effectAllowed = 'move'; ev.dataTransfer.setData('text/plain', id); }
        catch(e){}
      });
      el.addEventListener('dragend', function(){
        dragId = null; el.removeAttribute('draggable');
        el.classList.remove('lay-dragging');
        document.querySelectorAll('.lay-over').forEach(function(n){
          n.classList.remove('lay-over');
        });
      });
      el.addEventListener('dragover', function(ev){
        if (dragId === null || dragId === id) return;
        var src = document.querySelector('[data-panel="' + dragId + '"]');
        if (!src || src.parentElement !== el.parentElement) return;  // same container only
        ev.preventDefault();
        el.classList.add('lay-over');
      });
      el.addEventListener('dragleave', function(){ el.classList.remove('lay-over'); });
      el.addEventListener('drop', function(ev){
        el.classList.remove('lay-over');
        if (dragId === null || dragId === id) return;
        var src = document.querySelector('[data-panel="' + dragId + '"]');
        if (!src || src.parentElement !== el.parentElement) return;
        ev.preventDefault();
        var parent = el.parentElement;
        var rect = el.getBoundingClientRect();
        var after = (ev.clientY - rect.top) > rect.height / 2;
        parent.insertBefore(src, after ? el.nextSibling : el);
        persistOrder();
      });
    }

    function applyLayout(){
      restoreOrder();
      Array.prototype.slice.call(document.querySelectorAll('[data-panel]'))
        .forEach(function(el){
          if (!containerKey(el.parentElement)) return;
          addControls(el);
          if (collapsedSet[el.getAttribute('data-panel')]) setCollapsed(el, true);
          if (removedSet[el.getAttribute('data-panel')]) el.classList.add('is-removed');
        });
    }
    // Exposed so a partial refresh can re-apply order + collapse + hidden to swapped panels.
    window.HalyardApplyLayout = applyLayout;
    applyLayout();

    // "panels" menu — switch hidden panels back on.
    var panelsBtn = document.getElementById('panels-btn');
    var panelsMenu = document.getElementById('panels-menu');
    function renderPanelsMenu(){
      if (!panelsMenu) return;
      var items = '';
      Array.prototype.slice.call(document.querySelectorAll('[data-panel]'))
        .filter(function(el){ return containerKey(el.parentElement); })
        .forEach(function(el){
          var id = el.getAttribute('data-panel');
          var h = el.querySelector(':scope > .panel-head h2') || el.querySelector('h2');
          var label = h ? h.textContent : id;
          items += '<label><input type="checkbox" data-pid="' + id + '" ' +
                   (removedSet[id] ? '' : 'checked') + '> ' + label + '</label>';
        });
      panelsMenu.innerHTML = items;
    }
    if (panelsBtn && panelsMenu) {
      panelsBtn.addEventListener('click', function(){
        panelsMenu.classList.toggle('open'); renderPanelsMenu();
      });
      panelsMenu.addEventListener('change', function(ev){
        var cb = ev.target; if (!cb.getAttribute('data-pid')) return;
        var id = cb.getAttribute('data-pid');
        var el = document.querySelector('[data-panel="' + id + '"]');
        if (cb.checked) { delete removedSet[id]; if (el) el.classList.remove('is-removed'); }
        else { removedSet[id] = true; if (el) el.classList.add('is-removed'); }
        persistRemoved();
      });
    }

    function layoutBoxes(){
      return Array.prototype.slice.call(document.querySelectorAll('[data-panel]'))
        .filter(function(el){ return containerKey(el.parentElement); });
    }
    var allBtn = document.getElementById('layout-toggle-all');
    function refreshAllBtn(){
      if (!allBtn) return;
      var boxes = layoutBoxes();
      var anyOpen = boxes.some(function(el){ return !el.classList.contains('is-collapsed'); });
      // If anything is open the button collapses everything; else it expands.
      allBtn.textContent = anyOpen ? '▾ collapse all' : '▸ expand all';
    }
    if (allBtn) {
      allBtn.addEventListener('click', function(){
        var boxes = layoutBoxes();
        var on = boxes.some(function(el){ return !el.classList.contains('is-collapsed'); });
        boxes.forEach(function(el){
          var id = el.getAttribute('data-panel');
          if (on) { collapsedSet[id] = true; } else { delete collapsedSet[id]; }
          setCollapsed(el, on);
        });
        persistCollapsed();
        refreshAllBtn();
      });
      refreshAllBtn();
    }

    var resetBtn = document.getElementById('layout-reset');
    if (resetBtn) {
      resetBtn.addEventListener('click', function(){
        localStorage.removeItem(ORDER_KEY);
        localStorage.removeItem(COLL_KEY);
        localStorage.removeItem(REM_KEY);
        location.reload();
      });
    }
  } catch (e) {
    if (window.console) console.warn('Halyard layout script failed:', e);
  }
})();
