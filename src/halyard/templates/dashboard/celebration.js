(function(){
  var q = new URLSearchParams(location.search);
  if (q.get('stopped') !== '1') return;

  // Remove ?stopped=1 so auto-refresh doesn't retrigger the celebration
  history.replaceState(null, '', location.pathname);

  var toast = document.createElement('div');
  toast.className = 'toast';
  toast.textContent = '🔔 Eight bells — watch complete!';
  document.body.appendChild(toast);
  requestAnimationFrame(function(){ toast.classList.add('show'); });
  setTimeout(function(){
    toast.style.transition = 'opacity .5s';
    toast.style.opacity = '0';
    setTimeout(function(){ toast.remove(); }, 500);
  }, 3200);

  var canvas = document.createElement('canvas');
  canvas.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;z-index:998';
  document.body.appendChild(canvas);
  var ctx = canvas.getContext('2d');
  canvas.width = innerWidth; canvas.height = innerHeight;
  var colors = ['#45d6d0','#70e18f','#f3bf5b','#b09fe8','#ff6f6f'];
  var particles = [];
  for (var i = 0; i < 90; i++) {
    particles.push({
      x: Math.random() * canvas.width,
      y: Math.random() * -canvas.height * 0.5,
      w: Math.random() * 8 + 4,
      h: Math.random() * 5 + 3,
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
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(p.angle);
      ctx.fillStyle = p.color;
      ctx.fillRect(-p.w/2, -p.h/2, p.w, p.h);
      ctx.restore();
    }
    if (++frame < 200) requestAnimationFrame(draw);
    else canvas.remove();
  }
  draw();
})();
