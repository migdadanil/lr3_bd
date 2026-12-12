/* Decorative snowfall and optional calendar interaction.
   Never used for server-side validation or access control. */
(() => {
  const snow = document.getElementById('snowfall');
  const switcher = document.getElementById('toggleSnow');
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let enabled = !prefersReducedMotion;
  let raf = 0;
  let flakes = [];
  let width = 0;
  let height = 0;
  const ctx = snow ? snow.getContext('2d') : null;

  function fit() {
    if (!snow || !ctx) return;
    const density = Math.min(window.devicePixelRatio || 1, 2);
    width = window.innerWidth;
    height = window.innerHeight;
    snow.width = Math.round(width * density);
    snow.height = Math.round(height * density);
    ctx.setTransform(density, 0, 0, density, 0, 0);
    const count = Math.min(75, Math.max(18, Math.round(width / 28)));
    flakes = Array.from({length: count}, () => newFlake(true));
  }
  function newFlake(initial = false) {
    return {
      x: Math.random() * width,
      y: initial ? Math.random() * height : -15,
      r: 0.9 + Math.random() * 2.2,
      speed: 0.28 + Math.random() * 0.85,
      drift: (Math.random() - 0.5) * 0.36,
      phase: Math.random() * 6.28,
      alpha: 0.23 + Math.random() * 0.50,
    };
  }
  function frame() {
    ctx.clearRect(0, 0, width, height);
    if (!enabled || document.hidden) { raf = 0; return; }
    const t = performance.now() / 950;
    for (let i = 0; i < flakes.length; i++) {
      const f = flakes[i];
      f.y += f.speed;
      f.x += f.drift + Math.sin(t + f.phase) * 0.18;
      if (f.y > height + 10 || f.x < -12 || f.x > width + 12) flakes[i] = newFlake();
      ctx.beginPath();
      ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(255,255,255,${f.alpha})`;
      ctx.fill();
      // Light shadow makes flakes visible over white surfaces without dark dots.
      ctx.strokeStyle = `rgba(112,131,177,${f.alpha * 0.20})`;
      ctx.lineWidth = .4;
      ctx.stroke();
    }
    raf = requestAnimationFrame(frame);
  }
  function updateSnowToggle() {
    if (!switcher) return;
    switcher.setAttribute('aria-pressed', enabled ? 'true' : 'false');
    const last = switcher.querySelector('span:last-child');
    if (last) last.textContent = `Снег: ${enabled ? 'включён' : 'выключен'}`;
  }
  if (ctx) {
    fit(); updateSnowToggle();
    if (enabled) raf = requestAnimationFrame(frame);
    window.addEventListener('resize', fit, {passive:true});
    document.addEventListener('visibilitychange', () => {
      if (!raf && enabled && !document.hidden) raf = requestAnimationFrame(frame);
    });
    if (switcher) switcher.addEventListener('click', () => {
      enabled = !enabled;
      updateSnowToggle();
      if (!enabled) { cancelAnimationFrame(raf); raf = 0; ctx.clearRect(0, 0, width, height); }
      else if (!raf) raf = requestAnimationFrame(frame);
    });
  }

  for (const btn of document.querySelectorAll('[data-confirm]')) {
    btn.addEventListener('click', (event) => {
      if (!window.confirm(btn.dataset.confirm)) event.preventDefault();
    });
  }
  const board = document.querySelector('.calendar-board');
  if (board) {
    board.querySelectorAll('.day-track').forEach(track => {
      track.addEventListener('click', (event) => {
        if (event.target.closest('.calendar-event')) return;
        const bounds = track.getBoundingClientRect();
        const step = Math.max(0, Math.min(47, Math.floor((event.clientY - bounds.top) / 13)));
        const hour = 8 + Math.floor(step / 4);
        const minute = (step % 4) * 15;
        const params = new URLSearchParams({date:track.dataset.date,hour:String(hour),minute:String(minute)});
        if (board.dataset.equipment) params.set('equipment', board.dataset.equipment);
        window.location.assign(`${board.dataset.createUrl}?${params}`);
      });
    });
  }
})();
