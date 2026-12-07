// The overlay's easter egg: two sprites drawn as etched outlines, in the style chosen on
// overlay_easter_egg_design.html (engraved, strength 0.4, outline only, a faint body). Shared by the
// overlay's strip and the between-fights card (real_run_card.html), so both show the same pair at the
// same size. The sprites are overlay_egg/left.png and right.png next to the app (not in the repository),
// served as /overlay/egg-left.png and /overlay/egg-right.png; while they are missing nothing is drawn.
'use strict';
window.RunEgg = (() => {
  const EGG = { strength: 0.4, body: true, fit: 76, maxScale: 2, mirror: [false, false] };

  function sprite(img) {
    const w = img.naturalWidth, h = img.naturalHeight;
    const c = Object.assign(document.createElement('canvas'), { width: w, height: h });
    const g = c.getContext('2d');
    g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, w, h).data;
    const px = i => [d[4 * i], d[4 * i + 1], d[4 * i + 2], d[4 * i + 3]];
    const same = (p, q) => p[0] === q[0] && p[1] === q[1] && p[2] === q[2];
    // A one-colour background (the four corners opaque and equal) counts as transparent.
    const cs = [0, w - 1, (h - 1) * w, h * w - 1].map(px);
    const key = cs.every(p => p[3] === 255 && same(p, cs[0])) ? cs[0] : null;
    const on = new Uint8Array(w * h);
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const p = px(y * w + x);
      if (p[3] < 128 || (key && same(p, key))) continue;
      on[y * w + x] = 1;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    return x1 < 0 ? null : { w, h, on, x0, y0, x1, y1 };
  }

  function etch(sp, scale, mirror) {
    const { w, h, on, x0, y0, x1, y1 } = sp, pad = 2, k = EGG.strength;
    const cv = Object.assign(document.createElement('canvas'), { width: (x1 - x0 + 1) * scale + 2 * pad, height: (y1 - y0 + 1) * scale + 2 * pad });
    const g = cv.getContext('2d');
    const O = (x, y) => x >= 0 && y >= 0 && x < w && y < h && on[y * w + x] === 1;
    const edge = (x, y) => O(x, y) && !(O(x - 1, y) && O(x + 1, y) && O(x, y - 1) && O(x, y + 1));
    // Each layer first clears what is under it, so the groove keeps one tone where it covers the lip.
    const paint = (test, dy, color) => {
      for (const [op, fill] of [['destination-out', '#000'], ['source-over', color]]) {
        g.globalCompositeOperation = op;
        g.fillStyle = fill;
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++)
          if (test(x, y)) g.fillRect(pad + (mirror ? x1 - x : x - x0) * scale, pad + (y - y0) * scale + dy, scale, scale);
      }
    };
    if (EGG.body) paint(O, 0, `rgba(255,255,255,${(0.035 * k).toFixed(3)})`);
    paint(edge, 1, `rgba(255,255,255,${(0.13 * k).toFixed(3)})`);   // the lit lip one pixel below
    paint(edge, 0, `rgba(0,0,0,${(0.6 * k).toFixed(3)})`);           // the groove
    return cv;
  }

  // The pair as one element (class "egg"), handed to `ready`; tried again every 15 s while a sprite is missing.
  async function load(ready) {
    const fetchImage = src => new Promise(done => { const img = new Image(); img.onload = () => done(img); img.onerror = () => done(null); img.src = src; });
    const imgs = await Promise.all(['/overlay/egg-left.png', '/overlay/egg-right.png'].map(fetchImage));
    const sprites = imgs.map(img => img && sprite(img));
    if (sprites.some(s => !s)) { setTimeout(() => load(ready), 15000); return; }
    const tallest = Math.max(...sprites.map(s => s.y1 - s.y0 + 1));
    const scale = Math.max(1, Math.min(EGG.maxScale, Math.floor(EGG.fit / tallest)));
    const pair = document.createElement('div');
    pair.className = 'egg';
    pair.style.gap = `${4 * scale + 4}px`;
    sprites.forEach((s, i) => pair.appendChild(etch(s, scale, EGG.mirror[i])));
    ready(pair);
  }

  return { load };
})();
