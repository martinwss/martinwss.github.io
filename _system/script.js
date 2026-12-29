{
  // Word-Cloud: Wörter von innen nach außen auf einer Spirale platzieren.
  // Ohne JavaScript stehen sie als zentrierter Textblock da.
  const cloud = document.querySelector('.cloud');
  if (cloud) {
    const words = [...cloud.children];
    let width = 0;
    const place = () => {
      if (cloud.clientWidth === width) return;
      width = cloud.clientWidth;
      cloud.classList.add('placed');
      const flat = width > 480 ? 0.62 : 0.95, boxes = [];
      for (const el of words) {
        const w = el.offsetWidth + 6, h = el.offsetHeight + 2;
        for (let t = 0; t < 4000; t++) {
          const a = t * 0.13, r = t * 0.16;
          const x = Math.cos(a) * r, y = Math.sin(a) * r * flat;
          if (Math.abs(x) + w / 2 > width / 2) continue;
          if (boxes.some(b => Math.abs(b.x - x) < (b.w + w) / 2 && Math.abs(b.y - y) < (b.h + h) / 2)) continue;
          boxes.push({ el, x, y, w, h });
          break;
        }
      }
      const top = Math.min(...boxes.map(b => b.y - b.h / 2)), bottom = Math.max(...boxes.map(b => b.y + b.h / 2));
      for (const b of boxes) { b.el.style.left = `${width / 2 + b.x}px`; b.el.style.top = `${b.y - top}px`; }
      cloud.style.height = `${bottom - top}px`;
    };
    document.fonts.ready.then(() => { width = 0; place(); });
    const watch = new ResizeObserver(place);
    watch.observe(cloud);
  }

  // BibTeX kopieren
  for (const b of document.querySelectorAll('[data-bib]')) {
    b.addEventListener('click', async () => {
      const label = b.textContent;
      try { await navigator.clipboard.writeText(b.dataset.bib); b.textContent = 'Copied'; }
      catch { b.textContent = 'Copying is blocked here'; }
      setTimeout(() => { b.textContent = label; }, 1800);
    });
  }

  // Suche und Themenfilter auf der Publikationsseite
  const q = document.getElementById('q');
  if (q) {
    const first = document.getElementById('first'), count = document.getElementById('count');
    const chips = [...document.querySelectorAll('[data-theme-id]')];
    let theme = '';
    const items = [...document.querySelectorAll('.pub')].map(el => ({
      el, themes: el.dataset.themes.split(' '),
      text: (el.querySelector('h3').textContent + ' ' + [...el.querySelectorAll('p:not(.tools)')].map(p => p.textContent).join(' ') + ' ' + el.dataset.names).toLowerCase()
    }));
    const show = () => {
      const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
      let n = 0;
      for (const { el, text, themes } of items) {
        const ok = words.every(w => text.includes(w)) && (!first.checked || el.dataset.first === '1') && (!theme || themes.includes(theme));
        el.hidden = !ok; n += ok;
      }
      for (const y of document.querySelectorAll('.year')) y.hidden = !y.querySelector('.pub:not([hidden])');
      for (const c of chips) c.setAttribute('aria-pressed', c.dataset.themeId === theme);
      count.textContent = n ? `${n} publication${n === 1 ? '' : 's'}` : 'No publications match. Try fewer filters.';
    };
    // Klick in der Word-Cloud führt zu publications.html#thema
    const fromHash = () => {
      const id = decodeURIComponent(location.hash.slice(1));
      if (chips.some(c => c.dataset.themeId === id)) { theme = id; show(); }
    };
    for (const c of chips) c.addEventListener('click', () => {
      theme = theme === c.dataset.themeId ? '' : c.dataset.themeId;
      history.replaceState(null, '', theme ? `#${theme}` : location.pathname);
      show();
    });
    q.addEventListener('input', show);
    first.addEventListener('change', show);
    q.form.addEventListener('submit', e => e.preventDefault());
    addEventListener('hashchange', fromHash);
    fromHash();
  }
}
