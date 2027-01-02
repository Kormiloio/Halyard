(function(){
  var KEY='halyard-tab-v1';
  var TAB_OF={
    voyage:'voyage','captains-quarters':'voyage',friends:'voyage',wake:'voyage',
    moat:'money',projects:'money',budget:'money',costs:'money',
    sessions:'sessions',adrift:'sessions',collisions:'sessions',tools:'sessions',
    timeclock:'sessions',surface:'sessions',
    usage:'health',health:'health',models:'health',leverage:'health'
  };
  function active(){ return localStorage.getItem(KEY) || 'overview'; }
  function tabOf(p){ return p.getAttribute('data-tab') || TAB_OF[p.getAttribute('data-panel')] || 'all'; }
  function apply(){
    var a=active();
    document.querySelectorAll('.tabbar .tab').forEach(function(t){
      t.classList.toggle('active', t.getAttribute('data-tab')===a);
    });
    document.querySelectorAll('#grid > [data-panel]').forEach(function(p){
      p.classList.toggle('tab-hidden', a!=='all' && tabOf(p)!==a);
    });
  }
  window.HalyardApplyTabs=apply;
  document.addEventListener('click',function(e){
    var b=e.target.closest('.tabbar .tab'); if(!b)return;
    e.preventDefault();
    localStorage.setItem(KEY, b.getAttribute('data-tab'));
    apply();
  });
  try { apply(); } catch(e) {}
})();
