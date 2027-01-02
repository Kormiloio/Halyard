(function(){
  try {
    var pill = document.getElementById('health-pill');
    var pop = document.getElementById('health-popup');
    if (!pill || !pop) return;
    function open(){ pop.hidden = false; pop.classList.add('open'); }
    function close(){ pop.hidden = true; pop.classList.remove('open'); }
    pill.addEventListener('click', function(){
      if (pop.hidden) { open(); } else { close(); }
    });
    pop.addEventListener('click', function(ev){
      if (ev.target && ev.target.hasAttribute('data-health-close')) close();
    });
    document.addEventListener('keydown', function(ev){
      if (ev.key === 'Escape' && !pop.hidden) close();
    });
  } catch (e) {
    if (window.console) console.warn('Halyard health popup failed:', e);
  }
})();
