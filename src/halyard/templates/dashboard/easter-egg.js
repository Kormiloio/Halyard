(function(){
  /* ── Light/dark mode toggle ── */
  var btn = document.getElementById('theme-toggle');
  function applyTheme(light) {
    document.body.classList.toggle('light-mode', light);
    if (btn) btn.textContent = light ? '🌙' : '☀️';
  }
  applyTheme(localStorage.getItem('halyard-theme') === 'light');
  if (btn) {
    btn.addEventListener('click', function(){
      var next = !document.body.classList.contains('light-mode');
      applyTheme(next);
      localStorage.setItem('halyard-theme', next ? 'light' : 'dark');
    });
  }

  /* ── Konami code → confetti ── */
  var KONAMI = [38,38,40,40,37,39,37,39,66,65];
  var kpos = 0;
  document.addEventListener('keydown', function(e){
    if (e.keyCode === KONAMI[kpos]) { kpos++; } else { kpos = 0; }
    if (kpos === KONAMI.length) {
      kpos = 0;
      _showToast('⚓ Konami unlocked! Fair winds, Captain.');
      _fireConfetti(180);
    }
  });

  /* ── Morse timer signals (0/1 keys → START=0001010101 / STOP=00011110110) ── */
  var MORSE_START = '0001010101', MORSE_STOP = '00011110110';
  var morseBuf = '', morseTimer = null;
  document.addEventListener('keydown', function(e){
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
    if (e.key !== '0' && e.key !== '1') return;
    morseBuf += e.key;
    clearTimeout(morseTimer);
    morseTimer = setTimeout(function(){
      var code = morseBuf;
      morseBuf = '';
      if (code === MORSE_START) {
        _showToast('📡 ··· ——— ···  START — run: halyard start <slug>');
      } else if (code === MORSE_STOP) {
        _showToast('📡 ··· ——— ···  STOP — run: halyard stop');
      }
    }, 2000);
  });

  /* ── Logo click x5 -> Night Watch mode ── */
  var logo = document.getElementById('brand-mark');
  var clicks = 0, clickTimer = null;
  if (logo) {
    logo.style.cursor = 'pointer';
    logo.addEventListener('click', function(){
      clicks++;
      clearTimeout(clickTimer);
      clickTimer = setTimeout(function(){ clicks = 0; }, 1500);
      if (clicks >= 5) {
        clicks = 0;
        var on = document.body.classList.toggle('night-watch');
        _showToast(on ? '🌙 Night Watch engaged. All hands below.' : '☀️ Returning to day watch.');
      }
    });
  }

  /* ── shared helpers ── */
  function _showToast(msg) {
    var t = document.createElement('div');
    t.className = 'toast';
    t.textContent = msg;
    document.body.appendChild(t);
    requestAnimationFrame(function(){ t.classList.add('show'); });
    setTimeout(function(){
      t.style.transition = 'opacity .5s'; t.style.opacity = '0';
      setTimeout(function(){ t.remove(); }, 500);
    }, 3200);
  }

  function _fireConfetti(count) {
    var canvas = document.createElement('canvas');
    canvas.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;z-index:998';
    document.body.appendChild(canvas);
    var ctx = canvas.getContext('2d');
    canvas.width = innerWidth; canvas.height = innerHeight;
    var colors = ['#45d6d0','#70e18f','#f3bf5b','#b09fe8','#ff6f6f','#c8a8e9'];
    var particles = [];
    for (var i = 0; i < count; i++) {
      particles.push({
        x: Math.random() * canvas.width,
        y: Math.random() * -canvas.height * 0.5,
        w: Math.random() * 8 + 4, h: Math.random() * 5 + 3,
        color: colors[Math.floor(Math.random() * colors.length)],
        speed: Math.random() * 3 + 2,
        angle: Math.random() * Math.PI * 2,
        spin: (Math.random() - 0.5) * 0.15
      });
    }
    var frame = 0;
    function draw() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.globalAlpha = frame < 150 ? 1 : 1 - (frame - 150) / 50;
      for (var j = 0; j < particles.length; j++) {
        var p = particles[j];
        p.y += p.speed; p.angle += p.spin;
        ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.angle);
        ctx.fillStyle = p.color;
        ctx.fillRect(-p.w/2, -p.h/2, p.w, p.h);
        ctx.restore();
      }
      if (++frame < 200) requestAnimationFrame(draw); else canvas.remove();
    }
    draw();
  }
})();
