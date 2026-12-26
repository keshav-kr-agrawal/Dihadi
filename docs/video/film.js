// One table, one camera, one take. Everything is a function of time: seek(s) draws the moment at s seconds.
// One unit on the table is 100 pixels of a scanned page, so a page is about 14 by 20.
import * as T from 'three';
const INK = '#1a1512', MARK = '#d8230f', SOFT = '#6a5f55', SUN = '#ffc812';
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k;
const io = x => { x = cl(x); return x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2; }, out = x => 1 - (1 - cl(x)) ** 3, lin = x => cl(x);
const land = x => { x = cl(x); return 1 - (1 - x) ** 2.4; };
const rnd = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }, r1 = i => rnd(i) * 2 - 1;
const film = await (await fetch('script.json')).json(), J = f => fetch(f).then(r => r.json());
const say = {}; for (const l of film.lines) say[l.s] ||= l;
const on = s => say[s].at, end = s => say[s].at + say[s].d;
const word = (s, w, n = 0) => { const i = say[s].t.split(' ').map((x, i) => x.replace(/[.,?!:’“”]+$/, '') == w ? i : -1).filter(i => i >= 0)[n]; if (i == null) throw Error(`no word "${w}" in "${s}"`); return say[s].at + say[s].w[i]; };

const gl = new T.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true });
gl.setSize(1920, 1080, false); gl.outputColorSpace = T.LinearSRGBColorSpace; T.ColorManagement.enabled = false;
const world = new T.Scene(), eye = new T.PerspectiveCamera(28, 16 / 9, 1, 2000), HALF = Math.tan(14 * Math.PI / 180) * 16 / 9;
world.background = new T.Color(SUN);
await Promise.all([600, 700, 800].map(w => document.fonts.load(`${w} 40px Anek`, 'aअ₹')));

const mips = t => { t.anisotropy = 8; t.colorSpace = T.NoColorSpace; return t; };
const load = src => new Promise((r, no) => new T.TextureLoader().load(src, t => r(mips(t)), 0, () => no(Error(src))));
const drawn = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); return mips(new T.CanvasTexture(c)); };
const flat = (map, o = {}) => new T.MeshBasicMaterial({ map, side: T.DoubleSide, ...o });
let order = 0;

// The table: a little grain, so that a move of the camera can be felt.
{ const g = drawn(1024, 1024, (x, w) => { x.fillStyle = SUN; x.fillRect(0, 0, w, w); for (let i = 0; i < 2600; i++) { x.fillStyle = `rgba(${rnd(i) > .5 ? '120,70,0' : '255,240,170'},${.05 + rnd(i + .3) * .13})`; const a = rnd(i + .1) * w, b = rnd(i + .2) * w, r = .6 + rnd(i + .4) * 2.4; x.beginPath(); x.ellipse(a, b, r * (1 + rnd(i + .5) * 5), r * .6, rnd(i + .6) * .5 - .25, 0, 7); x.fill(); } });
  g.wrapS = g.wrapT = T.RepeatWrapping; g.repeat.set(75, 40); const m = new T.Mesh(new T.PlaneGeometry(3000, 1600), flat(g)); m.position.set(600, 0, -.2); m.renderOrder = -9; world.add(m); }
const soft = drawn(256, 256, (x, w) => { x.filter = 'blur(20px)'; x.fillStyle = '#3a1c00'; x.fillRect(52, 52, w - 104, w - 104); });

// Something flat that lies on the table, with its shadow. Things made later lie on top.
class Sheet {
  constructor(map, w, h, { shade = .5, bend = 0, mat = {} } = {}) {
    Object.assign(this, { w, h, shade, bend }); this.order = order += 2;
    this.at = new T.Group(); this.face = new T.Mesh(new T.PlaneGeometry(w, h, bend ? 14 : 1, bend ? 14 : 1), flat(map, { transparent: true, depthTest: false, ...mat })); this.face.renderOrder = this.order + 1;
    this.sh = new T.Mesh(new T.PlaneGeometry(1, 1), flat(soft, { transparent: true, depthTest: false })); this.sh.renderOrder = this.order;
    this.at.add(this.face); world.add(this.sh, this.at); this.hide();
  }
  hide() { this.at.visible = this.sh.visible = false; return this; }
  // x, y on the table; z above it; r its turn; k how visible; s its size; rx, ry its tilt
  put(x, y, { z = 0, r = 0, k = 1, s = 1, rx = 0, ry = 0, top = 0 } = {}) {
    if (k <= 0) return this.hide();
    this.at.visible = true; this.sh.visible = this.shade > 0; this.at.position.set(x, y, z); this.at.rotation.set(rx, ry, r); this.at.scale.setScalar(s); this.face.material.opacity = k;
    const tone = 1 - Math.min(.3, Math.abs(rx) * .22 + Math.abs(ry) * .22); this.face.material.color.setRGB(tone, tone, tone);
    const m = Math.min(this.w, this.h) * s, b = m * .035 + z * .22; this.sh.position.set(x + b * .5 + z * .18, y - b * .7 - z * .25, 0); this.sh.rotation.z = r;
    this.sh.scale.set((this.w * s * Math.abs(Math.cos(ry)) + b * 1.6) * 1.55, (this.h * s * Math.abs(Math.cos(rx)) + b * 1.6) * 1.55, 1); this.sh.material.opacity = k * this.shade * cl(1.15 - z / 60, .15, 1);
    this.sh.renderOrder = this.order + top; this.face.renderOrder = this.order + 1 + top;
    return this;
  }
  // Fall onto the table from height z between a and a + d seconds.
  drop(t, a, d, x, y, { z = 14, r = 0, from = [0, 0], turn = .25, top = 0, s = 1 } = {}) {
    const k = land((t - a) / d); if (t < a) return this.hide();
    return this.put(x + from[0] * (1 - k), y + from[1] * (1 - k), { z: z * (1 - k), r: r + turn * (1 - k), k: cl((t - a) / .1), rx: .5 * (1 - k), ry: -.35 * (1 - k), top, s });
  }
}
// A place on a page (its own pixels) as a place on the table.
const spot = (pg, x, y) => { const c = Math.cos(pg.r), s = Math.sin(pg.r), a = x / 100 - pg.w / 2, b = pg.h / 2 - y / 100; return [pg.x + a * c - b * s, pg.y + a * s + b * c]; };

// A line drawn by a marker pen through points on a page.
class Pen {
  constructor(pg, pts, w = .07, colour = MARK, o = {}) {
    const P = []; for (let i = 1; i < pts.length; i++) for (let k = 0; k < 24; k++) P.push([mix(pts[i - 1][0], pts[i][0], k / 24), mix(pts[i - 1][1], pts[i][1], k / 24)]); P.push(pts.at(-1));
    const Q = P.map(p => spot(pg, ...p)), v = [], ix = [];
    Q.forEach((q, i) => { const a = Q[Math.max(0, i - 1)], b = Q[Math.min(Q.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = w * (.82 + .3 * rnd(i * .37 | 0)); v.push(q[0] - (b[1] - a[1]) / l * u, q[1] + (b[0] - a[0]) / l * u, .01, q[0] + (b[1] - a[1]) / l * u, q[1] - (b[0] - a[0]) / l * u, .01); if (i) ix.push(2 * i - 2, 2 * i - 1, 2 * i, 2 * i, 2 * i - 1, 2 * i + 1); });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(v, 3)); g.setIndex(ix); this.n = ix.length; this.g = g;
    this.m = new T.Mesh(g, new T.MeshBasicMaterial({ color: colour, side: T.DoubleSide, depthTest: false, transparent: true, ...o })); this.m.renderOrder = order += 2; world.add(this.m);
  }
  draw(k) { this.m.visible = k > 0; this.g.setDrawRange(0, Math.round(this.n / 6 * cl(k)) * 6); }
}
const ring = (x, y, w, h, o = 5) => [[x - o, y + 3], [x + w + o, y - 3], [x + w + o - 3, y + h + o], [x - o + 2, y + h + o - 3], [x - o - 3, y - o]];

// A paper slip with words on it.
const slip = (rows, w, h, { bg = '#fff', px = 110, edge = 0 } = {}) => new Sheet(drawn(w * px, h * px, (x, W, H) => {
  x.fillStyle = bg; x.fillRect(0, 0, W, H); if (edge) { x.strokeStyle = edge; x.lineWidth = 8; x.strokeRect(4, 4, W - 8, H - 8); }
  for (const [s, size, y, c = INK, wt = 800, al = 'center'] of rows) { x.font = `${wt} ${size * px}px Anek`; x.fillStyle = c; x.textAlign = al; x.fillText(s, al == 'center' ? W / 2 : .35 * px, y * px); }
}), w, h);
// Words printed straight on the table.
const print = (rows, w, h, px = 90) => { const s = new Sheet(drawn(w * px, h * px, (x, W) => { for (const [t, size, y, c = INK, wt = 800, al = 'left'] of rows) { x.font = `${wt} ${size * px}px Anek`; x.fillStyle = c; x.textAlign = al; x.fillText(t, al == 'left' ? 0 : W / 2, y * px); } }), w, h, { shade: 0 }); return s; };

const names = await J('build/pages.json'), thumbs = await Promise.all(names.map(n => load('build/pg/' + n)));
const altered = (await J('build/altered.json')), altT = await Promise.all(altered.map(n => load('build/alt/' + n)));
const [d25, d24, d21, six, poor, ...scr] = await Promise.all(['d25.jpg', 'd24.jpg', 'd21.jpg', 'six.png', '../copy.jpg', ...['hi', 'bn', 'pa', 'en', 'or', 'as'].map(l => `sh/ans_${l}.png`), 'sh/kerala.png'].map(f => load('build/' + f)));

// ---------------------------------------------------------------- what lies on the table, station by station
const note = (v, a, b) => new Sheet(drawn(1400, 640, (x, w, h) => { x.fillStyle = a; x.fillRect(0, 0, w, h); x.strokeStyle = b; x.lineWidth = 7; x.strokeRect(34, 34, w - 68, h - 68); x.lineWidth = 3; for (let i = 0; i < 26; i++) { x.beginPath(); x.ellipse(w * .84, h / 2, 25 + i * 5, 165 - i * 5, i * .12, 0, 7); x.stroke(); } x.fillStyle = b; x.font = '800 340px Anek'; x.fillText('₹' + v, 90, 440); }), 15.2, 6.95);
const n500 = note(500, '#c9cbbd', '#4c5546'), n100 = note(100, '#c3b6dd', '#50407c');
// The 209 pages. The Delhi page that holds the answer lies in the middle.
const COLS = 19, ROWS = 11, GX = 17.5, GY = 22.5, seat = []; for (let i = 0; i < COLS * ROWS; i++) seat.push([(i % COLS - 9) * GX, (5 - (i / COLS | 0)) * GY]);
const mid = 5 * COLS + 9, hero = names.indexOf('delhi_2025-04-1.jpg'), rest = names.map((_, i) => i).filter(i => i != hero).sort((a, b) => rnd(a + .5) - rnd(b + .5)); rest.splice(mid, 0, hero);
const wall = rest.map((n, i) => { const im = thumbs[n].image, big = n == hero, [x, y] = seat[i], h = big ? 20 : Math.min(20.5, 14.2 * im.height / im.width), w = big ? 14.19 : h * im.width / im.height; return { s: new Sheet(big ? d25 : thumbs[n], w, h), x: big ? 0 : x + r1(i) * .9, y: big ? 0 : y + r1(i + .7) * .9, r: big ? .012 : r1(i + .2) * .06, w, h, big, far: Math.hypot(x, y * 1.4), i }; });
wall.sort((a, b) => a.big - b.big).forEach((p, i) => { p.s.order = 10 + i * 2; }); const heroP = wall.at(-1);
order = 10 + wall.length * 2 + 4;
const penCell = new Pen(heroP, ring(1012, 975, 260, 39), .055);

// A phone lying on the table.
function phone(tex, H = 15.2) {
  const W = H * 360 / 760, b = .3, R = 1.15, shape = (w, h, r) => { const s = new T.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2); s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5); return s; };
  const p = new Sheet(tex, W, H, { shade: .75 }); p.face.geometry = new T.ShapeGeometry(shape(W, H, R - b), 12); const u = p.face.geometry.attributes.uv, v = p.face.geometry.attributes.position; for (let i = 0; i < u.count; i++) u.setXY(i, v.getX(i) / W + .5, v.getY(i) / H + .5);
  order += 4; p.body = [[-.5, '#000'], [-.25, '#2c2520'], [0, INK]].map(([z, c], i) => { const m = new T.Mesh(new T.ShapeGeometry(shape(W + 2 * b, H + 2 * b, R), 12), new T.MeshBasicMaterial({ color: c, depthTest: false, transparent: true })); m.position.z = z; p.at.add(m); return m; });
  const put = p.put.bind(p); p.put = (x, y, o = {}) => { put(x, y, o); if (o.k > 0 || o.k == null) { p.sh.renderOrder = p.order - 3 + (o.top || 0); p.body.forEach((m, i) => { m.renderOrder = p.order - 2 + i + (o.top || 0); m.material.opacity = o.k ?? 1; }); } return p; };
  return p;
}
order += 4; const ph = phone(scr[0]);

// A month of work: 26 days, each ₹110 short.
const MX = 330, day = [...Array(26).keys()].map(i => ({ s: slip([['₹600', .8, 1.15], ['', 1, 1]], 3.6, 2.7), g: slip([['−₹110', .74, .82, '#fff']], 3.6, 1.15, { bg: MARK }), x: MX - 12.3 + (i % 7) * 4.1, y: 8.4 - (i / 7 | 0) * 4.9 }));
const sums = drawn(1500, 620, () => { }), sum = new Sheet(sums, 15, 6.2, { shade: 0 }); let shown = -1;
const total = n => { if (n == shown) return; shown = n; const c = sums.image, x = c.getContext('2d'); x.clearRect(0, 0, 1500, 620); x.fillStyle = MARK; x.font = '800 430px Anek'; x.fillText('₹' + n.toLocaleString('en-IN'), 0, 340); x.fillStyle = INK; x.font = '700 104px Anek'; x.fillText(n == 110 ? 'short, every day' : n < 2860 ? `short in ${n / 110} days` : 'short in one month', 10, 510); sums.needsUpdate = true; };

const paper = (map, x, y, r = 0, w = 14.15, h = 20) => Object.assign({ x, y, r, w, h }, { s: new Sheet(map, w, h) });
// Delhi's warning, and later the row that does not add up, on the same page.
const P24 = paper(d24, 392, 0, -.02), penWarn = new Pen(P24, [[281, 691], [620, 688], [957, 686]], .032), penReal = new Pen(P24, ring(874, 286, 146, 86), .05);
const N25 = paper(d25, 408.6, 8.2, .02, 14.19, 20), penNext = new Pen(N25, ring(424, 1407, 170, 92), .06);
const s1 = slip([['21,813 + 104 =', .92, 1.35]], 7.2, 2), s2 = slip([['21,917', 1.5, 1.6, INK]], 5.6, 2.2);
// The altered page. A scrap with the true 6 covers the 8 until it is peeled away.
const P21 = paper(d21, 436, 0, .015, 14.15, 21.28), scrap = new Sheet(six, .22, .3, { shade: .0 });
const pen875 = new Pen(P21, ring(938, 536, 250, 92), .05), penMonth = new Pen(P21, ring(772, 545, 158, 82), .05, '#1a1512');
const q1 = slip([['17,537', 1.5, 1.65], ['a month', .55, 2.35, SOFT, 600]], 5.2, 2.7), q2 = slip([['÷ 26', 1.5, 1.65], ['days', .55, 2.35, SOFT, 600]], 3.7, 2.7), q3 = slip([['674.5', 1.55, 1.75, '#fff']], 4.6, 2.5, { bg: INK }), q4 = slip([['875', 1.9, 1.85, MARK]], 4.4, 2.5), cut = new Pen({ x: 0, y: 0, r: 0, w: 0, h: 0 }, [[0, 0], [430, -40]], .13);
const read = slip([['Patram 1.5 reads', .62, .95, SOFT, 600, 'left'], ['875', 2, 2.75, INK, 800, 'left']], 5.6, 3.25);
// 44 altered pages, stamped when caught.
const CX = 436, CY = -34, st = drawn(512, 256, (x, w, h) => { x.strokeStyle = x.fillStyle = MARK; x.lineWidth = 16; x.beginPath(); x.roundRect(14, 14, w - 28, h - 28, 26); x.stroke(); x.font = '800 128px Anek'; x.textAlign = 'center'; x.fillText('CAUGHT', w / 2, 178, w - 70); });
const pile = altT.map((m, i) => ({ s: new Sheet(m, 4.1, 4.1 * 2128 / 1415), x: CX - 13.8 + (i % 11) * 4.9, y: CY + 11.4 - (i / 11 | 0) * 7.1, r: r1(i + .4) * .05 }));
pile.forEach((p, i) => p.stamp = new Sheet(st, 3.7, 1.85, { shade: 0 }));
const tally = drawn(700, 520, () => { }), tal = new Sheet(tally, 14, 10.4, { shade: 0 }); let tn = -1;
const count = n => { if (n == tn) return; tn = n; const x = tally.image.getContext('2d'); x.clearRect(0, 0, 700, 520); x.fillStyle = INK; x.font = '800 420px Anek'; x.fillText(n, 0, 330); x.font = '700 82px Anek'; x.fillText('of 44 caught', 8, 440); tally.needsUpdate = true; };
// The poor copy, and what two readers make of copies like it: a hundred squares each.
const KX = 470, copy = { s: new Sheet(poor, 14.2, 20) };
const squares = (n, c, w = 9.4) => drawn(940, 940, (x) => { for (let i = 0; i < 100; i++) { const a = (i % 10) * 94 + 7, b = (i / 10 | 0) * 94 + 7; if (i < n) { x.fillStyle = c; x.fillRect(a, b, 80, 80); } else { x.strokeStyle = 'rgba(26,21,18,.4)'; x.lineWidth = 5; x.strokeRect(a + 3, b + 3, 74, 74); } } });
// First the figures that were read fill the squares, then only those put in the right place stay.
const steps = (a, b, c) => Array.from({ length: 15 }, (_, i) => squares(Math.round(a + (b - a) * i / 14), c)), g98 = steps(0, 98, INK), g72 = steps(98, 72, INK), g91 = steps(0, 91, SOFT), g26 = steps(91, 25, SOFT);
const a72 = new Sheet(g98[0], 9.4, 9.4, { shade: 0 }), a26 = new Sheet(g91[0], 9.4, 9.4, { shade: 0 }), rate = (n, who, c) => print([[n, 3.6, 2.8, c], [who, 1.15, 4.35, c, 700]], 10, 5), t98 = rate('98%', 'Patram 1.5', INK), t91 = rate('91%', 'Docling', SOFT), rnote = print([['figures read, 52 known pages at 700 px', .92, 1, INK, 600]], 24, 1.4);
const t72 = print([['72%', 3.6, 2.8], ['Patram 1.5', 1.15, 4.35, INK, 700]], 10, 5), t26 = print([['25%', 3.6, 2.8, SOFT], ['Docling', 1.15, 4.35, SOFT, 700]], 10, 5), tnote = print([['figures put in the right place, 52 known pages at 700 px', .92, 1, INK, 600]], 24, 1.4);
order += 6; const ph2 = phone(scr[6]);
// The weak spot: 607 wages from the five blind tests, 162 of them wrong. Then only the 290 stay that Docling gives as well, 12 of them wrong.
const LX = 590, mixed = [...Array(607).keys()].sort((a, b) => rnd(a + .27) - rnd(b + .27)), wages = mixed.map((n, i) => { const bad = n < 162; return { bad, stays: bad ? n < 12 : n - 162 < 278, out: rnd(i + .9) }; });
const left = Array.from({ length: 13 }, (_, f) => drawn(1640, 440, x => wages.forEach((w, i) => { const c = i / 13 | 0, r = i % 13, gone = !w.stays && w.out < f / 12; if (gone) { x.strokeStyle = 'rgba(26,21,18,.28)'; x.lineWidth = 2; x.strokeRect(c * 34.8 + 5, r * 33.6 + 5, 23, 22); } else { x.fillStyle = w.bad ? MARK : INK; x.fillRect(c * 34.8 + 3, r * 33.6 + 3, 27, 26); } })));
const odd = await Promise.all((await J('build/odd.json')).map(n => load('build/' + n))), oddS = odd.map(m => { const h = 15, w = h * m.image.width / m.image.height; return new Sheet(m, w, h); });
const dotS = new Sheet(left[0], 24.6, 6.6, { shade: 0 }), t14 = print([['1 in 4', 5.2, 4, MARK], ['wrong amounts: 162 of 607, in five blind tests', 1, 5.6, INK, 600]], 24, 6.2), t04 = print([['4 in 100', 5.2, 4], ['wrong amounts when Docling must agree: 12 of 290', 1, 5.6, INK, 600]], 24, 6.2);
const H2 = paper(d25, LX + 33, -12, .012, 14.19, 20), penAgain = new Pen(H2, ring(1012, 975, 260, 39));
order += 6; const fan = [0, 1, 2, 3, 4, 5].map(i => { order += 5; return phone(scr[[1, 2, 0, 3, 4, 5][i]], 13.4); });
const EX = 722, big = print([['दिहाड़ी', 6.6, 7.4, INK, 800, 'center']], 26, 11), url = print([['keshav-kr-agrawal.github.io/Dihadi', 1.25, 1.2, INK, 700, 'center']], 26, 1.8), url2 = print([['Every result replays with one command: python evaluate.py', .82, .85, INK, 600, 'center']], 28, 1.4);

// ---------------------------------------------------------------- the camera: time, x, y, width seen, tilt, turn, how it gets there
const cams = [], c = (t, x, y, w, tilt = 0, turn = 0, ease = io) => cams.push({ t, x, y, w, tilt, turn, ease });
c(0, 0, -.6, 25, .3, -.05); c(on('wall') + .1, 0, -.6, 22.5, .3, -.02, lin);
c(on('wall') + 2.0, 0, 0, 385, .5, .03, x => io(x)); c(word('wall', '209') + 1.5, 0, 6, 350, .5, -.02, lin);
c(on('cell') + 1.75, 3.4, -.1, 12.5, .28, -.03); c(end('cell') + .1, 3.6, .1, 10.8, .22, -.015, lin);
c(on('phone') + .5, -2.6, -.4, 30.5, .18, .02); c(end('phone') + .1, -2.7, -.4, 29, .18, .01, lin);
c(on('month') + .6, MX + 8, -.1, 50, .2, 0); c(end('month'), MX + 8, -.1, 47.5, .18, 0, lin);
c(on('warn') + .55, 392, 1, 27, .42, .04); c(word('warn', 'Delhi’s') + .55, 391.2, 2.6, 9.6, .3, -.03); c(end('warn') + .05, 391.5, 2.6, 9.2, .3, -.02, lin);
c(on('digit') + .5, 437.4, 3, 20, .4, .05); c(word('digit', 'turned') + .35, 439.6, 4.75, 4.6, .24, -.02); c(word('digit', '875') + .35, 439.6, 4.72, 4.1, .24, -.01, lin);
c(word('digit', 'Patram') + .45, 442.4, 3.7, 16.6, .2, .015); c(end('digit') + .05, 442.5, 3.7, 16, .2, .01, lin);
c(on('sum') + .7, 441.0, 3.3, 14.2, .2, 0); c(word('sum', 'The'), 441, 3.2, 14, .18, 0, lin); c(word('sum', 'pay') + .3, 441.7, 1.7, 17.6, .14, 0); c(end('sum') + .05, 441.8, 1.6, 16.8, .12, 0, lin);
c(on('count') + .65, CX + 20.5, CY - .6, 80, .2, 0); c(end('count') + .05, CX + 20.5, CY - .6, 76, .18, 0, lin);
c(on('real') + .7, 393, 6.6, 15, .36, -.04); c(word('real', '21,927') + .1, 393.4, 6.3, 11.5, .3, -.02); c(word('real', 'Its'), 393.4, 6.2, 11.2, .3, -.02, lin); c(word('real', 'Its') + .7, 393.6, 4.7, 14.6, .2, 0); c(word('real', 'So') - .1, 393.6, 4.6, 14.2, .2, 0, lin); c(word('real', 'So') + .6, 401, 4, 20, .16, .01); c(end('real') + .15, 401.2, 4, 19, .16, .01, lin);
c(on('copy') + .6, KX, 1.5, 21, .34, .05); c(word('copy', 'Even') - .1, KX, .5, 15.5, .3, .02, lin); c(word('copy', 'Even') + .8, KX + 14.8, -1, 51, .14, 0); c(end('copy') + .05, KX + 15, -1, 49, .14, 0, lin);
c(on('none') + .6, 540, -.9, 33, .22, -.05); c(end('none') + .05, 540, -.9, 29.5, .2, -.03, lin);
c(on('limit') + .6, LX, 1, 40, .3, .03); c(word('limit', 'one') - .35, LX, 0, 38, .24, .01, lin); c(word('limit', 'one') + .3, LX + .6, -14.4, 38, .1, 0); c(word('limit', 'place') - .1, LX + .6, -14.4, 36.5, .1, 0, lin); c(word('limit', 'place') + .75, LX + 36.3, -12.1, 15, .3, -.04); c(end('limit') + .05, LX + 36.5, -12, 12, .25, -.02, lin);
c(on('six') + .65, 664, -.6, 47, .24, .02); c(on('end') - .5, 664, -.6, 43.5, .2, 0, lin);
c(on('end') + .2, EX, -1, 38, .08, 0); c(film.total, EX, -1, 35, .04, 0, lin);
function camera(t) {
  const i = Math.max(1, cams.findIndex(k => k.t > t)), b = cams[t >= cams.at(-1).t ? cams.length - 1 : i], a = cams[t >= cams.at(-1).t ? cams.length - 1 : i - 1], k = a == b ? 1 : b.ease((t - a.t) / (b.t - a.t));
  const far = Math.hypot(b.x - a.x, b.y - a.y), m = q => mix(a[q], b[q], k), hop = far > 28 ? Math.min(46, far * .4) * Math.sin(Math.PI * k) : 0;
  const w = Math.exp(mix(Math.log(a.w), Math.log(b.w), k)) + hop, d = w / 2 / HALF, tilt = m('tilt');
  // While the zoom changes a lot, let the middle follow the zoom, not the clock.
  const z = Math.abs(Math.log(b.w / a.w)) > 1 ? (w - a.w) / (b.w - a.w) : k, x = mix(a.x, b.x, far > 28 ? k : z), y = mix(a.y, b.y, far > 28 ? k : z), g = m('turn');
  eye.up.set(Math.sin(g), Math.cos(g), 0); eye.position.set(x - Math.sin(g) * d * Math.sin(tilt), y - Math.cos(g) * d * Math.sin(tilt), d * Math.cos(tilt)); eye.lookAt(x, y, 0);
}

// ---------------------------------------------------------------- what happens
const flick = (sheet, sets, k) => { const m = sets[Math.round(cl(k) * (sets.length - 1))]; if (sheet.face.material.map != m) { sheet.face.material.map = m; } };
function draw(t) {
  // Two notes are put down. The pages come over them.
  n500.drop(t, .12, .3, -2.4, 1.8, { r: .09, from: [-9, -12] }); n100.drop(t, .45, .3, 2.6, -3.6, { r: -.07, from: [10, -12] });
  const w0 = on('wall') + .1; if (t > on('month') + .7) { n500.hide(); n100.hide(); }
  for (const p of wall) {
    const a = w0 + p.far / 260 * 1.7 + rnd(p.i) * .22, gone = t > on('month') + .6;
    if (gone) { p.s.hide(); continue; }
    p.s.drop(t, p.big ? w0 : a, p.big ? .45 : .6, p.x, p.y, { z: 46, r: p.r, from: [r1(p.i + .9) * 24, -34], turn: r1(p.i + .3) * 1.3 });
  }
  penCell.draw(t > on('month') + .6 ? 0 : io((t - on('cell') - 1.95) / .5));
  { const a = on('phone') - .1, k = land((t - a) / .5); t < a || t > on('month') + .6 ? (ph.hide()) : ph.put(mix(-20, -9.2, k), mix(-6, .2, k), { z: 1.2 + 6 * (1 - k), r: mix(.5, .05, k) }); }

  // Twenty-six days.
  const d0 = on('month') + .25, m1 = word('month', 'In') - .1, live = t > d0 - .5 && t < on('warn') + .5; let n = 0;
  day.forEach((d, i) => { if (!live) { d.s.hide(); d.g.hide(); return; } d.s.drop(t, d0 + i * .028, .3, d.x, d.y, { z: 8, r: r1(i) * .03 }); const a = i ? m1 + (i - 1) * .085 : word('month', '₹110') + .55; if (t > a + .16) n++; d.g.drop(t, a, .2, d.x + .1, d.y - .95, { z: 7, r: r1(i + .5) * .06, turn: .5 }); });
  if (live && n) { total(110 * n); sum.put(MX + 22.6, -.6, { k: n > 1 ? 1 : cl((t - word('month', '₹110') - .6) / .15), s: 1 + .05 * Math.sin(Math.PI * cl((t - m1 - 2.2) / .35)) }); } else sum.hide();

  // The warning on Delhi's own page.
  const inW = t > on('warn') - .6 && t < on('digit') + .4, inR = t > on('real') - .5 && t < on('copy') + .4;
  inW ? P24.s.drop(t, on('warn') - .3, .45, P24.x, P24.y, { r: P24.r, z: 20, from: [6, -20] }) : inR ? P24.s.put(P24.x, P24.y, { r: P24.r }) : P24.s.hide();
  penWarn.draw(inW ? lin((t - word('warn', 'warn') + .1) / .75) : inR ? 1 : 0);

  // One digit is changed.
  const inD = t > on('digit') - .5 && t < on('count') + .5; inD ? P21.s.drop(t, on('digit') - .25, .4, P21.x, P21.y, { r: P21.r, z: 18, from: [4, -18] }) : P21.s.hide();
  const [ex, ey] = spot(P21, 1055, 563.2), peel = word('digit', 'into') - .1, pk = (t - peel) / .55;
  if (inD && t > on('digit') + .16 && pk < 1) { scrap.shade = pk > 0 ? .5 : 0; scrap.put(ex + out(pk) * .5 * cl(pk * 9), ey + 1.1 * cl(pk) ** 2, { r: P21.r + cl(pk) * .9, z: .7 * cl(pk), k: 1 - cl((pk - .7) / .3), rx: -.9 * cl(pk) }); } else scrap.hide();
  pen875.draw(inD ? io((t - word('digit', '875') - .05) / .4) : 0);
  const rk = word('digit', 'reads'); inD && t < on('sum') + 1 ? read.drop(t, rk - .15, .3, 446.6, 3.4, { r: .035, z: 5 }) : read.hide(); if (inD && t > on('sum') + .1) read.put(446.6 + 14 * io((t - on('sum') - .1) / .5), 3.4, { r: .035, k: t < on('sum') + .7 ? 1 : 0 });
  // The page's own sum.
  const S = w => word('sum', w), inS = inD && t > on('sum');
  penMonth.draw(inS ? io((t - S('month’s')) / .45) : 0); if (inS) { q1.drop(t, S('pay') - .1, .3, 436.6, -.4, { r: -.02, z: 5, from: [2, 5] }); q2.drop(t, S('26') - .25, .28, 441.4, -.4, { r: .02, z: 5 }); q3.drop(t, S('674') - .12, .26, 446, -.4, { r: -.03, z: 6 }); q4.drop(t, S('Not') - .1, .28, 446, 3.6, { r: .03, z: 6 }); } else [q1, q2, q3, q4].forEach(x => x.hide());
  cut.m.position.set(443.9, 3.35, 0); cut.draw(inS ? io((t - S('875') - .1) / .25) : 0);

  // Forty-four altered pages.
  const inC = t > on('count') - .5 && t < on('real') + .5, W = (a, b) => word('count', a, b || 0), c0 = W('first') - .1, c1 = W('42') + .25, c2 = word('count', '44', 1) - .15; let hit = 0;
  pile.forEach((p, i) => {
    if (!inC) { p.s.hide(); p.stamp.hide(); return; } p.s.drop(t, on('count') - .1 + i * .02, .32, p.x, p.y, { r: p.r, z: 12, from: [-8, 0] });
    const last = i == 17 || i == 38, j = i - (i > 17) - (i > 38), a = last ? c2 + (i > 20) * .16 : c0 + j / 42 * (c1 - c0); if (t > a) hit++;
    const k = cl((t - a) / .12); t > a ? p.stamp.put(p.x + .1, p.y - .3, { r: .22 + r1(i) * .12, s: mix(1.9, 1, out(k)), k: .95 * k }) : p.stamp.hide();
  });
  inC && t > c0 ? (count(hit), tal.put(CX + 49.4, CY - .2, { s: 1.3 + .06 * Math.sin(Math.PI * cl((t - c2) / .4)) })) : tal.hide();

  // A real page that does not add up.
  const R = (w, k) => word('real', w, k || 0); penReal.draw(inR ? io((t - R('21,927') + .1) / .5) : 0);
  if (inR) { s1.drop(t, R('Its') + .15, .3, 389.6, 2.8, { r: .02, z: 5 }); s2.drop(t, R('21,917') - .1, .28, 396.6, 2.7, { r: -.025, z: 6 }); N25.s.drop(t, R('So') + .05, .45, N25.x, N25.y, { r: N25.r, z: 16, from: [16, 0] }); } else [s1, s2, N25.s].forEach(x => x.hide());
  penNext.draw(inR ? io((t - R('So') - .5) / .35) : 0);

  // A forwarded photo.
  const inK = t > on('copy') - .5 && t < on('none') + .45, K = w => word('copy', w); inK ? copy.s.drop(t, on('copy') - .3, .45, KX, 0, { r: .03, z: 18, from: [0, -20] }) : copy.s.hide();
  if (inK && t > K('Even')) {
    const pop = (s, x, w, till) => s.put(x, -6.4, { k: t < till ? cl((t - K(w) + .05) / .15) : 0, s: mix(1.25, 1, out((t - K(w) + .05) / .25)) });
    pop(t98, KX + 15.6, '98%', K('72%') - .05); pop(t91, KX + 30.6, '91%', K('25%') - .05); rnote.put(KX + 22.6, 8.1, { k: t < K('puts') ? cl((t - K('figures') + .1) / .2) : 0 });
    a72.put(KX + 15.3, 1.5); t < K('puts') ? flick(a72, g98, (t - K('reads')) / (K('98%') + .2 - K('reads'))) : flick(a72, g72, (t - K('puts')) / (K('72%') + .3 - K('puts'))); t72.put(KX + 15.6, -6.4, { k: cl((t - K('72%') + .05) / .15), s: mix(1.25, 1, out((t - K('72%') + .05) / .25)) }); tnote.put(KX + 22.6, 8.1, { k: cl((t - K('puts')) / .2) });
    a26.put(KX + 30.3, 1.5, { k: cl((t - K('Docling') + .5) / .2) }); t < K('Docling’s') - .1 ? flick(a26, g91, (t - K('Docling')) / .7) : flick(a26, g26, (t - K('Docling’s') + .1) / .8); t26.put(KX + 30.6, -6.4, { k: cl((t - K('25%') + .05) / .15), s: mix(1.25, 1, out((t - K('25%') + .05) / .25)) });
  } else [a72, a26, t72, t26, tnote, t98, t91, rnote].forEach(x => x.hide());

  // No order, no rate.
  t > on('none') - .5 && t < on('limit') + .5 ? ph2.put(540, 0, { z: .8, r: mix(.16, .04, land((t - on('none') + .1) / .7)) }) : ph2.hide();

  // The weak spot.
  const inL = t > on('limit') - .5 && t < on('six') + .5, L = (w, k) => word('limit', w, k || 0);
  oddS.forEach((s, i) => inL ? s.drop(t, on('limit') - .1 + i * .3, .4, LX + (i ? 9.3 : -9.3), 1.6, { r: i ? -.04 : .03, z: 14, from: [i ? 14 : -14, 0] }) : s.hide());
  const shows = (p, a, b) => p.put(LX + 2.4, -18.4, { k: t < b ? cl((t - a + .05) / .12) : 0, s: mix(1.2, 1, out((t - a + .05) / .25)) });
  if (inL) { dotS.put(LX + 1.8, -11, { k: cl((t - L('one') + .3) / .2) }); flick(dotS, left, (t - L('Docling')) / 1.5); shows(t14, L('four'), L('Docling') + .1); shows(t04, L('4') - .1, 1e9); H2.s.put(H2.x, H2.y, { r: H2.r }); } else [dotS, t14, t04, H2.s].forEach(x => x.hide());
  penAgain.draw(inL ? io((t - L('cell') + .1) / .45) : 0);

  // Six languages.
  const extra = film.lines.filter(l => l.s == 'six'), talk = extra.findLast(l => l.at <= t), who = { bn: 0, pa: 1, or: 4, as: 5 }[talk?.v];
  fan.forEach((p, i) => { if (t < on('six') - .5 || t > on('end') + .3) return p.hide(); const a = on('six') - .15 + i * .09, k = land((t - a) / .5), up = i == who ? Math.sin(Math.PI * cl((t - talk.at) / 1.05)) : 0; t < a ? p.hide() : p.put(664 + (i - 2.5) * 7.3, mix(-30, r1(i + 5) * .5, k) + up * 1.3, { z: .6 + 5 * (1 - k) + up * 3.4, r: mix(.6, (2.5 - i) * .012, k) }); });
  const e = on('end'); t > e - .4 ? (big.put(EX, 2.5, { k: cl((t - e + .02) / .08), s: mix(1.35, 1, out((t - e) / .2)) }), url.put(EX, -5.2, { k: cl((t - word('end', 'and')) / .25) }), url2.put(EX, -7.4, { k: cl((t - end('end') + .1) / .3) })) : [big, url, url2].forEach(x => x.hide());
}

// Captions: a phrase at a time, each word coming on as it is said.
const caps = film.lines.flatMap(l => { const w = l.t.split(' '), P = []; let p = []; w.forEach((x, i) => { p.push(i); const left = w.length - i - 1; if (/[.?!:]”?$/.test(x) || (/,$/.test(x) && p.length > 2 && left > 2) || (p.length > 5 && left > 2 && /^(in|on|and|that|it|with)$/.test(w[i + 1]))) { P.push(p); p = []; } }); if (p.length) P.push(p); return P.map((q, i) => ({ from: l.at + (i ? l.w[q[0]] : 0), to: i < P.length - 1 ? l.at + l.w[P[i + 1][0]] : l.at + l.d + .15, words: q.map(j => [w[j], l.at + l.w[j]]), whole: l.v != 'n' })); });
let last = ''; const bar = document.getElementById('cap');
function caption(t) { const p = caps.findLast(x => x.from <= t && t < x.to), h = !p || window.captions === false ? '' : p.words.map(([w, a]) => p.whole || a <= t + .04 ? w : `<i>${w}</i>`).join(' '); if (h != last) bar.innerHTML = last = h; }
window.film = film; window.seek = s => { camera(s); draw(s); caption(s); gl.render(world, eye); };
seek(0); for (const m of [d25, d24, d21, poor, ...scr, ...thumbs, ...altT, ...odd]) gl.initTexture(m);
window.ready = true;
if (location.search != '?still') { const a = performance.now(); (function run() { seek((performance.now() - a) / 1000 % film.total); requestAnimationFrame(run); })(); }
