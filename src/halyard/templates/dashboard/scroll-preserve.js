(function(){
  try {
    if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
    var KEY = 'halyard-scroll-v1';
    var restore = function(){
      var y = parseInt(sessionStorage.getItem(KEY) || '', 10);
      if (!isNaN(y)) window.scrollTo(0, y);
    };
    if (document.readyState !== 'loading') restore();
    else document.addEventListener('DOMContentLoaded', restore);
    window.addEventListener('load', restore);
    var save = function(){
      try { sessionStorage.setItem(KEY, String(window.scrollY)); } catch(e){}
    };
    window.addEventListener('scroll', save, { passive: true });
    window.addEventListener('beforeunload', save);
    document.addEventListener('visibilitychange', function(){
      if (document.visibilityState === 'hidden') save();
    });
  } catch(e){}
})();
