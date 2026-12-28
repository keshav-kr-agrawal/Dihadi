// The part of the film about the pipeline, and the three real runs: the model, the command and the site. seek(s) draws the moment at s seconds.
//   patram_run.jsonl        Patram's own output for this page, with the second each word came (patram_run.py, no GPU)
//   build/in/term.txt       python -m dihadi "Helper in Delhi, 600 a day"
//   build/in/site/*.jpg     the live site, typed into and scrolled by site.js
const $ = s => document.querySelector(s), cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), out = x => 1 - (1 - cl(x)) ** 3;
const text = f => fetch(f).then(r => r.text()), film = await (await fetch('inside.json')).json(), say = {}; for (const l of film.lines) say[l.s] = l;
const on = s => say[s].at, end = s => say[s].at + say[s].d;
const word = (s, w, n = 0) => { const i = say[s].t.split(' ').map((x, i) => x.replace(/[.,?!:’“”]+$/, '') == w ? i : -1).filter(i => i >= 0)[n]; if (i == null) throw Error(`no word "${w}" in "${s}"`); return say[s].at + say[s].w[i]; };
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

// The pipeline
const N = [
  ['Scanned order', 'A photo or PDF of the government page', 'data/orders/', `<img src="../../data/pages/delhi_2024-10_p1.jpg" style="position:absolute;left:-92px;top:-352px;width:560px">`, 'arch', 'INPUT'],
  ['Patram 1.5', 'Reads every line and table', 'dihadi/patram.py', `<pre style="font-size:18.5px;line-height:1.7;color:#f7efe2">&lt;tr&gt;\n &lt;td&gt;Un-skilled&lt;/td&gt;\n &lt;td&gt;<mark>695/-</mark>&lt;/td&gt;\n&lt;/tr&gt;</pre>`, 'read', 'MODEL READS'],
  ['Whose wage?', 'Gives each figure its worker, area and date', 'dihadi/rates.py', `<div class="chip"><small>worker</small>unskilled</div><div class="chip"><small>area</small>Delhi</div><div class="chip"><small>from</small>1 Oct 2024</div>`, 'place', 'CODE DECIDES'],
  ['Does it add up?', 'The page’s sums, and the orders before and after', 'dihadi/checks.py', `<div class="chip"><small>old</small>17,988</div><div class="chip"><small>+</small>78</div><div class="chip" style="background:#1a1512;color:#fff"><small style="color:#fff">=</small>18,066</div>`, 'sums', 'CODE DECIDES'],
  ['Second reader', 'Docling must find the same wage', 'dihadi/agree.py', `<div class="chip"><small>Patram</small>₹695</div><div style="text-align:center;font-size:32px;font-weight:800">same?</div><div class="chip"><small>Docling</small>₹695</div>`, 'gate', 'ANOTHER MODEL AGREES'],
  ['Answer', 'The rate, with its cell marked', 'dihadi/answer.py', `<img src="build/in/phone.png" style="position:absolute;left:0;top:-34px;width:272px">`, 'ans', 'WORKER SEES'],
], X = i => 44 + i * 312, svg = $('#arch svg'), cards = [], arrows = [];
N.forEach(([h, p, f, pic, , who], i) => {
  const w = document.createElement('div'); w.className = 'who'; w.style.left = X(i) + 'px'; w.textContent = i == 3 ? '' : who; if (i == 4) w.style.fontSize = '22px';
  const c = document.createElement('div'); c.className = 'card'; c.style.left = X(i) + 'px'; c.innerHTML = `<div class="pic"${i == 1 ? ' style="background:#1a1512"' : ''}>${pic}</div><h2>${h}</h2><p>${p}</p><code>${f}</code>`;
  $('#arch').append(w, c); cards.push([c, w]);
  if (i) { const a = document.createElementNS('http://www.w3.org/2000/svg', 'path'), x = X(i) - 36; a.setAttribute('d', `M${x} 464h28m-13-13l13 13l-13 13`); a.setAttribute('pathLength', 1); a.style.strokeDasharray = 1; svg.append(a); arrows.push(a); }
});
const down = document.createElementNS('http://www.w3.org/2000/svg', 'path'); down.setAttribute('d', `M${X(4) + 136} 720v66m-13-13l13 13l13-13`); down.setAttribute('stroke', '#d8230f'); svg.append(down);
const back = document.createElement('div'); back.id = 'back'; back.innerHTML = 'Not the same?<br>Handed back to a person'; $('#arch').append(back);

// Patram at work: what had been written by each second
const T = (await text('patram_run.jsonl')).trim().split('\n').map(l => JSON.parse(l)), hit = T.findIndex(x => x[1].includes('21,927')); if (hit < 0) throw Error('21,927 is not in the run');
const t0 = on('live') + 1.9, t1 = word('live', '21,927') - .15, first = T[0][0] - .1, speed = (T[hit][0] - first) / (t1 - t0);
$('#ring').setAttribute('d', 'M430 158 l70 -3 l3 42 l-74 3 l-1 -46'); $('#ring').setAttribute('pathLength', 1); $('#ring').style.strokeDasharray = 1;
const lines = (await text('build/in/term.txt')).trimEnd().split('\n').filter(x => x.trim()), cmd = 'python -m dihadi "Helper in Delhi, 600 a day"';
const M = await (await fetch('build/in/site/marks.json')).json(), shots = await Promise.all([...Array(M.n).keys()].map(async i => { const m = new Image(); m.src = `build/in/site/${String(i).padStart(4, '0')}.jpg`; await m.decode(); return m; })), glass = $('#phone');

let was = '';
function draw(t) {
  const s = t < on('live') - .15 ? 'arch' : t < on('term') - .15 ? 'live' : t < on('site') - .15 ? 'term' : 'site';
  if (s != was) { for (const x of document.querySelectorAll('.scene')) x.style.display = x.id == s ? '' : 'none'; was = s; }
  if (s == 'arch') {
    const at = N.map(n => n[4] == 'arch' ? on('arch') + 1.6 : on(n[4]) + .05), now = at.findLastIndex(a => t >= a);
    cards.forEach(([c, w], i) => { const k = out((t - at[i]) / .4), up = i == now && t < end('ans') ? 1 : 0; c.style.opacity = w.style.opacity = cl((t - at[i]) / .12); c.style.transform = `translateY(${(1 - k) * 60 - up * 10}px) rotate(${(1 - k) * 3}deg)`; c.style.outline = up && i ? '7px solid #d8230f' : 'none'; if (i) arrows[i - 1].style.strokeDashoffset = 1 - out((t - at[i] + .1) / .3); if (i) arrows[i - 1].style.opacity = t > at[i] - .1 ? 1 : 0; });
    const b = word('gate', 'handed') - .5; down.style.opacity = cl((t - b) / .15); back.style.opacity = cl((t - b) / .15); back.style.transform = `translateY(${(1 - out((t - b) / .3)) * 30}px)`;
  } else if (s == 'live') {
    const real = first + Math.max(0, t - t0) * speed, x = T.findLast(x => x[0] <= real), done = t >= t1;
    $('#out').innerHTML = (x ? esc(x[1]) : '').replace('21,927', '<mark>21,927</mark>') + '<span style="color:#ffc812">▌</span>';
    const sec = Math.round(Math.min(real, T.at(-1)[0])); $('#clock').textContent = `${Math.floor(sec / 60)} min ${String(sec % 60).padStart(2, '0')} s · film sped up ${Math.round(speed)}×`;
    $('#ring').style.strokeDashoffset = 1 - out((t - t1) / .45); $('#ring').style.opacity = done ? 1 : 0;
  } else if (s == 'term') {
    const a = on('term'), k = cl((t - a) / 1), n = Math.floor((t - a - 1.15) / .11);
    $('#tt').innerHTML = `<span style="color:#ffc812">$ </span>${esc(cmd.slice(0, Math.round(k * cmd.length)))}\n\n` + lines.slice(0, Math.max(0, n)).map(l => esc(l).replace(/^ {2}ok/, '  <mark>ok</mark>').replace('₹110 a day less', '<mark>₹110 a day less</mark>')).join('\n');
  } else {
    const keys = [[on('site') - .2, 0], [word('site', 'Type') - .1, M.type], [word('site', 'pay') + .35, M.typed], [word('site', 'There’s') - .3, M.answer], [word('site', 'There’s') + .9, M.scroll - 1], [word('site', 'there’s') - .35, M.scroll], [word('site', 'there’s') + .55, M.n - 1], [1e9, M.n - 1]];
    const j = Math.max(1, keys.findIndex(k => k[0] > t)), [a, f] = keys[j - 1], [b, g] = keys[j], i = Math.round(f + (g - f) * cl((t - a) / (b - a))); if (glass.firstChild != shots[i]) glass.replaceChildren(shots[i]);
  }
}
// Captions, as in film.js
const caps = film.lines.flatMap(l => { const w = l.t.split(' '), P = []; let p = []; w.forEach((x, i) => { p.push(i); const left = w.length - i - 1; if (/[.?!:]”?$/.test(x) && p.length > 1 || (/,$/.test(x) && p.length > 2 && left > 2) || (p.length > 5 && left > 2 && /^(in|on|and|that|it|with)$/.test(w[i + 1]))) { P.push(p); p = []; } }); if (p.length) P.push(p);
  return P.map((p, i) => ({ from: l.at + l.w[p[0]] - .05, to: P[i + 1] ? l.at + l.w[P[i + 1][0]] - .05 : l.at + l.d + .25, words: p.map(i => [w[i], l.at + l.w[i]]) })); });
let last = ''; function caption(t) { const p = caps.findLast(x => x.from <= t && t < x.to), h = !p ? '' : p.words.map(([w, a]) => a <= t + .04 ? w : `<i>${w}</i>`).join(' '); if (h != last) $('#cap').innerHTML = last = h; }
await Promise.all([...document.images].map(m => m.decode().catch(() => 0))); await Promise.all([600, 700, 800].map(w => document.fonts.load(`${w} 40px Anek`, 'aअ₹')));
window.film = film; window.seek = t => { draw(t); caption(t); }; seek(0); window.ready = true;
if (location.search != '?still') { const a = performance.now(); (function run() { seek((performance.now() - a) / 1000 % film.total); requestAnimationFrame(run); })(); }
