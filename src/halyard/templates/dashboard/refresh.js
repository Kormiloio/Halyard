(function(){
  try {
    var REGIONS = ['metrics', 'grid'];
    var pending = false;
    function reinit() {
      if (window.HalyardBootTables) window.HalyardBootTables();
      if (window.HalyardApplyLayout) window.HalyardApplyLayout();
      if (window.HalyardApplyTabs) window.HalyardApplyTabs();
    }
    function refresh() {
      if (pending) return;
      pending = true;
      fetch(window.location.href, {
        cache: 'no-store',
        credentials: 'same-origin',
        headers: {'X-Halyard-Fragment': '1'}
      }).then(function(resp) {
        if (!resp.ok) throw new Error('dashboard refresh failed');
        return resp.text();
      }).then(function(html) {
        var doc = new DOMParser().parseFromString(html, 'text/html');
        var swapped = false;
        REGIONS.forEach(function(id) {
          var cur = document.getElementById(id);
          var next = doc.getElementById(id);
          if (cur && next) { cur.innerHTML = next.innerHTML; swapped = true; }
        });
        if (swapped) reinit();
      }).catch(function(err) {
        if (window.console) console.debug('Halyard refresh skipped:', err);
      }).finally(function() {
        pending = false;
      });
    }
    // Periodic refresh replaces the old full-page <meta refresh>.
    setInterval(refresh, 10000);
    // Instant refresh on Hub events.
    try {
      var wanted = {
        session_ingested: 1, collision_detected: 1,
        timer_started: 1, timer_stopped: 1, timer_updated: 1
      };
      var source = new EventSource(__HUB_EVENTS_URL__);
      source.onmessage = function(event) {
        var msg = JSON.parse(event.data);
        if (wanted[msg.type]) refresh();
      };
      source.onerror = function() { source.close(); };
    } catch (e) {}
  } catch (e) {}
})();
