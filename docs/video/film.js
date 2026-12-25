// The film is a function of time: seek(ms) draws one moment, so every frame can be captured exactly.
const root = document.getElementById('root'), P = '../../data/pages/', scenes = [];
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const io = x => { x = cl(x); return x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2; }, out = x => 1 - (1 - cl(x)) ** 4;
const at = (t, a, d, f = io) => f((t - a) / d), mix = (a, b, k) => a + (b - a) * k;
function scene(cls, html, draw) { const e = document.createElement('section'); e.className = 's ' + cls; e.innerHTML = html; root.append(e); scenes.push({ e, draw, $: q => e.querySelector(q), $$: q => [...e.querySelectorAll(q)] }); }
// Put page point (x, y) at the middle of the screen (or at sx, sy) with the given zoom.
const cam = (el, x, y, z, sx = 960, sy = 540) => el.style.transform = `translate(${sx - x * z}px,${sy - y * z}px) scale(${z})`;
const line = (el, k) => { el.style.strokeDasharray = 1; el.style.strokeDashoffset = 1 - k; el.style.visibility = k > 0 ? '' : 'hidden'; };
const come = (el, k, dy = 26) => { el.style.opacity = cl(k * 1.6); el.style.transform = `translateY(${(1 - k) * dy}px)`; };
const box = (x, y, w, h) => `<polygon pathLength="1" points="${x},${y} ${x + w},${y} ${x + w},${y + h} ${x},${y + h}"/>`;
const page = (src, w, h, marks = '') => `<div class="cam" style="width:${w}px;height:${h}px"><img src="${src}" width="${w}" height="${h}"><svg viewBox="0 0 ${w} ${h}">${marks}</svg></div>`;

scene('white', page(P + 'delhi_2025-04_p1.jpg', 1419, 2000), (s, t, d) => {
  const k = at(t, 600, d - 600); cam(s.$('.cam'), mix(709, 740, k), mix(420, 960, k), mix(1.05, 1.62, k));
});
root.lastChild.id = 'paper';

const Q = 'दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं', K = 'केरल में मज़दूर हूँ, ₹600 रोज़ मिलते हैं';
const phone = q => `<div class="phone" style="left:150px;top:48px"><iframe src="../../web/index.html#${encodeURIComponent(q)}"></iframe></div>`;
// Type the question into the real page, then let its answer show. Returns what has been typed.
function type(s, q, t, a, b) {
  const doc = s.$('iframe').contentDocument; if (!doc?.getElementById('q')) return '';
  if (!doc.getElementById('still')) { const st = doc.createElement('style'); st.id = 'still'; st.textContent = '*{animation:none!important;caret-color:transparent}.scan polygon{stroke-dashoffset:0!important}.try{visibility:hidden}::-webkit-scrollbar{display:none}'; doc.head.append(st); }
  const g = [...new Intl.Segmenter('hi').segment(q)].map(x => x.segment), typed = g.slice(0, Math.round(g.length * cl((t - a) / (b - 600 - a)))).join(''), done = t > b;
  doc.getElementById('q').value = typed; for (const id of ['out', 'proof']) doc.getElementById(id).style.visibility = done ? '' : 'hidden';
  return typed;
}
scene('sun', `${phone(Q)}<div class="ask t" style="left:760px;top:330px;width:1050px;font-size:112px;line-height:1.2"></div>
  <div class="t" style="left:760px;top:330px;font-size:250px;line-height:.9">₹110</div><div class="t" style="left:766px;top:575px;font-size:88px">a day short</div>
  <div class="view" style="position:absolute;left:740px;top:0;width:1180px;height:1080px;overflow:hidden;background:#fff">${page(P + 'delhi_2025-04_p1.jpg', 1419, 2000, box(1012, 975, 260, 39))}</div>`, (s, t, d, L) => {
  s.$('.ask').textContent = type(s, Q, t, 300, L[1] - 100); s.$('.ask').style.opacity = 1 - at(t, L[1] - 100, 200);
  s.$$('.t:not(.ask)').forEach((e, i) => come(e, at(t, L[1] + 150 + i * 160, 600, out)));
  const k = at(t, L[2] - 300, 800); s.$('.view').style.transform = `translateX(${(1 - k) * 1200}px)`;
  cam(s.$('.cam'), 1040, mix(985, 990, k), mix(1.75, 1.95, at(t, L[2], d - L[2])), 640, 500); line(s.$('polygon'), at(t, L[2] + 700, 700, out));
});
root.lastChild.id = 'phone';

scene('white', page(P + 'delhi_2024-10_p2.jpg', 1415, 2000, '<path pathLength="1" d="M302 690 H962" fill="none" stroke="#d8230f" stroke-width="5"/>'), (s, t, d) => {
  cam(s.$('.cam'), 760, 715, mix(1.75, 1.95, at(t, 0, d)), 960, 500);
});
root.lastChild.id = 'warn';

scene('white', page('../../data/altered/delhi_2021-04_p2_3.jpg', 1415, 2128, box(938, 536, 250, 92)) + `<div style="position:absolute;right:0;top:0;width:640px;height:1080px;background:#fff;padding:250px 0 0 40px">
  <div class="m" style="position:static;font-size:40px;color:var(--soft)">17,537 ÷ 26</div><div class="t" style="position:static;font-size:150px">674.5</div>
  <div class="m no" style="position:static;font-size:40px;margin-top:56px">The page prints</div><div class="t no" style="position:static;font-size:150px">875</div></div>`, (s, t, d, L) => {
  const [a, b] = [s.$('.cam'), s.lastPane ||= s.e.lastElementChild], k = at(t, L[1] + 1200, 900);
  const z = at(t, 1300, 2000); cam(a, mix(mix(708, 900, z), 860, k), mix(430, 590, z), mix(mix(1.25, 1.8, z), 1.5, k), mix(960, 620, k), 520);
  b.style.transform = `translateX(${(1 - k) * 700}px)`; line(s.$('polygon'), at(t, 3300, 700, out));
  [...b.children].forEach((e, i) => { e.style.opacity = at(t, L[1] + 2000 + (i > 1) * 1300, 500, out); });
});
root.lastChild.id = 'digit';

scene('sun', `<div class="t" id="n" style="left:150px;top:210px;font-size:420px;line-height:.9"></div><div class="t" style="left:160px;top:650px;font-size:84px">altered pages caught</div><div id="g" style="position:absolute;right:150px;top:170px;display:grid;grid-template-columns:repeat(8,66px);gap:20px 16px"></div>`, (s, t, d, L) => {
  const g = s.$('#g'); if (!g.childElementCount) for (let i = 0; i < 44; i++) g.append(document.createElement('i'));
  const fixed = at(t, d * .56, 700, out), n = Math.round(42 * at(t, 300, 1500, out));
  [...g.children].forEach((c, i) => { const on = i < 42 ? i < n : fixed > .01, late = i >= 42; c.style.cssText = `width:66px;height:92px;border-radius:5px;border:5px solid ${late && !on ? 'var(--mark)' : 'var(--ink)'};background:${on ? 'var(--ink)' : 'transparent'}`; });
  s.$('#n').textContent = fixed > .01 ? 44 : n;
});
root.lastChild.id = 'count';

scene('white', page(P + 'delhi_2024-10_p2.jpg', 1415, 2000, box(874, 286, 146, 86)) + `<div style="position:absolute;left:0;bottom:0;width:1920px;height:430px;background:#fff;display:flex;gap:120px;padding:44px 150px 0">
  <div><div class="m" style="position:static;color:var(--soft);font-size:38px">This page prints</div><div class="t no" style="position:static;font-size:120px">21,927</div></div>
  <div><div class="m" style="position:static;color:var(--soft);font-size:38px">21,813 + 104</div><div class="t" style="position:static;font-size:120px">21,917</div></div>
  <div><div class="m" style="position:static;color:var(--soft);font-size:38px">The next order starts from</div><div class="t" style="position:static;font-size:120px">21,917</div></div></div>`, (s, t, d) => {
  cam(s.$('.cam'), 730, 300, mix(1.5, 1.72, at(t, 0, d)), 960, 350); line(s.$('polygon'), at(t, 900, 700, out));
  [...s.e.lastElementChild.children].forEach((e, i) => come(e, at(t, [1500, 4300, 6100][i], 600, out)));
});
root.lastChild.id = 'real';

scene('sun', `${phone(K)}<div class="ask t" style="left:760px;top:330px;width:1050px;font-size:112px;line-height:1.2"></div><div class="t" style="left:760px;top:350px;width:1050px;font-size:124px">No order,<br>so no rate</div>`, (s, t) => {
  s.$('.ask').textContent = type(s, K, t, 200, 2900); s.$('.ask').style.opacity = 1 - at(t, 2900, 200); come(s.$('.t:not(.ask)'), at(t, 3150, 600, out));
});
root.lastChild.id = 'none';

scene('white', `${page('copy.jpg', 497, 700)}<div style="position:absolute;right:0;top:0;width:760px;height:1080px;background:#fff;padding:190px 0 0 70px">
  <div class="m" style="position:static;font-size:40px;color:var(--soft)">Figures read, 52 pages at 700 px</div>
  <div class="t" style="position:static;font-size:200px;margin-top:40px;line-height:1">98.1%</div><div class="m" style="position:static;font-size:44px">Patram 1.5</div>
  <div class="t" style="position:static;font-size:120px;margin-top:56px;line-height:1;color:var(--soft)">91.0%</div><div class="m" style="position:static;font-size:44px;color:var(--soft)">Docling</div></div>`, (s, t, d, L) => {
  const k = at(t, L[1] - 300, 900), b = s.e.lastElementChild; cam(s.$('.cam'), 248, mix(230, 300, at(t, 0, d)), mix(2.6, 3, at(t, 0, d)), mix(960, 580, k), 540);
  b.style.transform = `translateX(${(1 - k) * 800}px)`; [...b.children].forEach((e, i) => { e.style.opacity = at(t, L[1] + (i < 3 ? 500 : 5600), 500, out); });
});
root.lastChild.id = 'copy';

scene('sun', `<div class="t" style="left:150px;top:200px;font-size:130px;line-height:1.05">A new layout<br>needs a person</div><div class="t" style="left:150px;top:540px;font-size:260px;line-height:1">13%</div><div class="m" style="left:160px;top:810px;font-size:44px">placed right in a blind test: 26 of 205 figures</div>`, (s, t, d, L) => {
  come(s.$('.t'), at(t, 150, 600, out)); [s.$$('.t')[1], s.$('.m')].forEach((e, i) => come(e, at(t, L[1] + 1500 + i * 250, 600, out)));
});
root.lastChild.id = 'limit';

scene('sun', `<div class="t" style="left:150px;top:300px;font-size:260px;line-height:1">दिहाड़ी</div><div class="m" style="left:160px;top:610px;font-size:56px">python evaluate.py</div><div class="m" style="left:160px;top:706px;font-size:40px;font-weight:400">github.com/keshav-kr-agrawal/Dihadi</div>`, (s, t) => { come(s.$('.t'), at(t, 100, 600, out)); s.$$('.m').forEach((e, i) => come(e, at(t, 600 + i * 200, 600, out))); });
root.lastChild.id = 'end';

let plan = [], total = 0;
const ready = fetch('script.json').then(r => r.json()).then(async lines => {
  for (const l of lines) {
    let p = plan.at(-1);
    if (!p || p.id != l.s) plan.push(p = { id: l.s, from: total, L: [], len: 0, lines: [], sc: scenes.find(x => x.e.id == l.s) });
    p.L.push(p.len); p.lines.push(l); p.len += l.d * 1000; total += l.d * 1000;
  }
  await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode()));
  await new Promise(r => setTimeout(r, 1500));
});
function seek(ms) {
  const p = plan.findLast(x => x.from <= ms) || plan[0], t = ms - p.from;
  for (const x of scenes) x.e.style.visibility = x == p.sc ? 'visible' : 'hidden';
  p.sc.draw(p.sc, t, p.len, p.L);
  const i = p.L.findLastIndex(a => a <= t), c = document.getElementById('cap'); c.style.left = p.sc.$('.phone') ? '1290px' : ''; c.textContent = window.captions === false ? '' : p.lines[i].t;
}
if (location.search != '?still') ready.then(() => { const a = performance.now(); (function go() { seek((performance.now() - a) % total); requestAnimationFrame(go); })(); });
