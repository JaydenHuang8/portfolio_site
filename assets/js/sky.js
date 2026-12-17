// Painted sky: crossfades afternoon -> golden hour -> sunset -> night as you scroll.
// Light mode runs the whole day; dark mode starts at sunset and ends at night.
(() => {
  const root = document.documentElement;
  const layers = Array.from(document.querySelectorAll('.sky img'));
  const toggle = document.querySelector('.theme-toggle');

  function progress() {
    const max = document.documentElement.scrollHeight - window.innerHeight;
    return max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
  }

  function paint() {
    const p = progress();
    const last = layers.length - 1;
    const stage = Math.min(last, root.dataset.theme === 'dark' ? 2 + p : p * last);
    const i = Math.floor(stage);
    const f = stage - i;
    layers.forEach((img, k) => {
      img.style.opacity = k === i ? 1 : k === i + 1 ? f : 0;
    });
  }

  let queued = false;
  function onScroll() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; paint(); });
  }

  function setTheme(theme, save) {
    root.dataset.theme = theme;
    if (toggle) toggle.setAttribute('aria-label', theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
    if (save) { try { localStorage.setItem('theme', theme); } catch (e) { /* storage unavailable */ } }
    paint();
  }

  if (toggle) {
    toggle.addEventListener('click', () => setTheme(root.dataset.theme === 'dark' ? 'light' : 'dark', true));
  }
  const mq = window.matchMedia('(prefers-color-scheme: dark)');
  mq.addEventListener('change', (e) => {
    let saved = null;
    try { saved = localStorage.getItem('theme'); } catch (err) { /* ignore */ }
    if (!saved) setTheme(e.matches ? 'dark' : 'light', false);
  });

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  setTheme(root.dataset.theme || 'light', false);

  // Copy-email button: works even when the visitor has no mail app set up.
  document.querySelectorAll('.copy-email').forEach((btn) => {
    const label = btn.textContent;
    btn.addEventListener('click', async () => {
      const email = btn.dataset.email;
      let ok = false;
      try {
        await navigator.clipboard.writeText(email);
        ok = true;
      } catch (e) {
        const t = document.createElement('textarea');
        t.value = email;
        t.setAttribute('readonly', '');
        t.style.position = 'absolute';
        t.style.left = '-9999px';
        document.body.appendChild(t);
        t.select();
        try { ok = document.execCommand('copy'); } catch (e2) { ok = false; }
        t.remove();
      }
      btn.textContent = ok ? 'Copied!' : email;
      clearTimeout(btn._reset);
      btn._reset = setTimeout(() => { btn.textContent = label; }, 2000);
    });
  });

  const year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();
})();
