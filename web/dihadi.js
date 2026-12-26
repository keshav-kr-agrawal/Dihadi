// The question side of Dihadi, in the browser. Same rules and word lists as dihadi/ask.py and dihadi/answer.py;
// web/test.js holds the two to the same answers.
const Dihadi = (D => {
  const IN = '[\\w\\u0900-\\u0963\\u0966-\\u0B7F]', B = `(?<!${IN})`, E = `(?!${IN})`, cache = {}, NATIVE = '०१२३४५६७८९০১২৩৪৫৬৭৮৯੦੧੨੩੪੫੬੭੮੯୦୧୨୩୪୫୬୭୮୯';
  const plain = s => s.normalize('NFC').replace(/[\u200c\u200d]/g, '').replace(/[०-९০-৯੦-੯୦-୯]/g, c => NATIVE.indexOf(c) % 10);
  const find = (w, t) => t.match(cache[w] ||= new RegExp(B + '(?:' + w + ')' + E, 'i'));
  const at = m => m ? m[0] : null;
  const iso = (y, m, d) => { const x = new Date(Date.UTC(y, m - 1, d)); return x.getUTCMonth() == m - 1 ? x.toISOString().slice(0, 10) : null; };

  // "Since 2019" and "joined in 2021" say when the work began, "in 2019" and "last year" say which day is asked about: _when in dihadi/ask.py.
  const YEAR = /(?<!\d)20[12]\d(?!\d)/, any = w => new RegExp(w, 'gi');
  function when(t, today) {
    const c = D.count, past = any(c.over).test(t) && !any(c.still).test(t);
    t = t.replace(any(c.began), ' ');
    const rest = t.replace(any(c.from_), ' ');
    if (!past || /20[12]\d/.test(rest)) t = rest;
    if (past && !YEAR.test(t)) {
      const m = t.match(new RegExp(c.yearsago, 'i')), n = any(c.lastyear).test(t) ? 1 : !m ? 0 : /^\d/.test(m[1]) ? +m[1] : c.numbers[m[1].toLowerCase()];
      if (n && Number.isInteger(n) && n < 15) return `${today.slice(0, 4) - n}${today.slice(4, 8)}${String(Math.min(+today.slice(8), 28)).padStart(2, '0')}`;
    }
    let m = t.match(/\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b/);
    if (m) return iso(+m[3], +m[2], +m[1]) || today;
    const y = t.match(/(?<!\d)(20[12]\d)(?!\d)/);
    if (!y) return new RegExp(c.lastmonth, 'i').test(t) ? new Date(Date.UTC(+today.slice(0, 4), +today.slice(5, 7) - 1, 0)).toISOString().slice(0, 10) : today;
    for (const [n, w] of Object.entries(D.months)) if (find(w, t)) {
      const d = t.match(new RegExp('(?<!\\d)([0-3]?\\d)(?:st|nd|rd|th)?\\s*(?:' + w + ')', 'i'));
      return iso(+y[1], +n, d && +d[1] >= 1 && +d[1] <= 31 ? +d[1] : 28) || iso(+y[1], +n, 28);
    }
    return y[1] + '-12-31';
  }

  // How pay is counted, and amounts in words: _pay in dihadi/ask.py, step by step.
  const C = D.count, [MONTHLY, DAILY] = D.pay, all = w => new RegExp(w, 'gi'), starts = w => new RegExp('^(?:' + w + ')', 'i'), latin = c => /^[a-z]$/i.test(c || '');
  const MONEY = new RegExp('^[\\d,.]*\\s*(\\/-|₹|' + D.pay[2] + ')', 'i'), SIGN = /(₹|rs\.?|रु\.?|रुपए?|inr|ਰੁ\.?|ਰੁਪਏ|টাকা|টকা|ଟଙ୍କା)\s*$/i, HUNDRED = new RegExp('^(?:' + C.hundred + ')$', 'i');
  const WAGES = new RegExp('^(?:' + C.wages + ')$', 'i');
  // Money given back, cut, or shared by several people: such pay is never called enough on the strength of the amount named.
  const flags = t => ({ less: find(C.less[0], t) ? 'back' : find(C.less[1], t) ? 'cut' : new RegExp(C.less[2], 'i').test(t) ? 'back' : null, shared: !!find(C.shared[0], t) && !find(C.shared[1], t), nrega: !!find(C.nrega, t), owed: !!find(C.owed, t) });
  function pay(t) {
    let s = t.replace(all(C.since), ' ').replace(new RegExp(C.day24, 'g'), ' ').replace(/\b\d{1,2}[./-]\d{1,2}[./-]20\d\d\b/g, ' ').replace(all(D.pay[3]), ' '), part = false;
    s = s.replace(all(C.worked), (m, a, b) => +(a || b) < 26 ? ' '.repeat(m.length) : m);
    const n = w => !w ? 0 : /^\d/.test(w) ? +w : C.numbers[w.toLowerCase()];
    s = s.replace(all(C.words), (m, half, first, whole, big, second, hundred, last, p, str) => {
      part ||= !starts(C.after).test(str.slice(p + m.length));
      return +((whole ? C.whole[whole.toLowerCase()] : n(first) + (half ? C.half[half.toLowerCase()] : 0)) * (HUNDRED.test(big) ? 100 : 1000) + n(second) * (hundred ? 100 : 1) + n(last)).toPrecision(10) + '';
    });
    if (C.unsure.some(x => new RegExp(x, 'i').test(s))) return [null, 'day', true];
    const short = new RegExp(C.partday, 'i').test(s) || !new RegExp(C.morehours, 'i').test(s) && [...s.matchAll(all(C.hours))].some(m => +m[1] < 6);
    s = s.replace(all(C.hours), (m, h) => +h >= 6 ? ' '.repeat(m.length) : m);
    const seen = w => [...s.matchAll(all(w))].filter(m => m[0] && !(latin(m[0][0]) && latin(s[m.index - 1]))).map(m => [m.index, m.index + m[0].length]);
    const counted = [...s.matchAll(all(C.days))].map(m => [m.index, m.index + m[0].length, +m[1] == 1 ? 'day' : +m[1] >= 26 && +m[1] <= 31 ? 'month' : 'other']), inside = x => counted.some(u => u[0] <= x && x < u[1]);
    let units = [...counted, ...seen(C.other).map(u => [...u, 'other'])];
    for (const [w, k] of [[DAILY, 'day'], [MONTHLY, 'month']]) units.push(...seen(w).filter(u => !inside(u[0])).map(u => [...u, k]));
    const weak = units.filter(u => starts(C.weak).test(s.slice(u[0]))); units = units.filter(u => !weak.includes(u));
    const has = k => units.some(u => u[2] == k) || weak.some(u => u[2] == k), usual = has('month') && !has('day') ? 'month' : 'day';
    let nums = [...s.matchAll(/(?<!\d)(?<!\d\.)\d[\d,]*(?:\.\d+)?/g)].map(m => [m.index, m.index + m[0].length, +m[0].replace(/,/g, '')]).filter(x => !inside(x[0]));
    const from = m => m.index + m[0].indexOf(m[1]);  // where the amount named in a match begins
    const wage = nums => { const money = nums.filter(([p]) => SIGN.test(s.slice(Math.max(0, p - 8), p)) || MONEY.test(s.slice(p))); return money.length ? money : nums.filter(([, , v]) => v >= 80 && v <= 60000 && !(v >= 2010 && v <= 2035)); };
    let first = null;
    for (const x of C.keep) { const m = s.match(new RegExp(x, 'i')); if (m && (first = nums.find(n => n[0] == from(m) && n[2] >= 80))) break; }
    if (first) nums = [first];
    for (const x of C.drop) for (const m of s.matchAll(all(x))) { const left = nums.filter(n => n[0] != from(m)); if (wage(left).length) nums = left; }
    const kept = first ? nums : nums.filter(([p]) => !new RegExp(C.cut[0], 'i').test(s.slice(p)) && !new RegExp(C.cut[1], 'i').test(s.slice(0, p))); let pick = wage(nums);
    if (kept.length < nums.length && (wage(kept).length || new RegExp(C.cut[2], 'i').test(s)) && !(pick = wage(kept)).length) return [null, usual, true];
    if (pick.length && short) return [null, usual, true];
    if (!pick.length) return [null, usual, !!find(C.hundred + '|' + C.thousand + '|lakh|लाख', s) || units.some(u => u[2] == 'other') && (nums.length > 0 || !!find(D.pay[2], s))];
    const now = pick.length > 1 ? s.search(new RegExp(C.now, 'i')) : -1;
    if (pick.length > 1 && !(now >= 0 && now < pick[pick.length - 1][0])) {
      const mine = pick.filter(n => new RegExp(C.mine[0], 'i').test(s.slice(0, n[0])) || new RegExp(C.mine[1], 'i').test(s.slice(n[0])));
      if (mine.length) pick = mine.slice(-1);
      if (pick.some(n => n[2] != pick[0][2] && n[2] / pick[0][2] > .4 && n[2] / pick[0][2] < 2.5)) return [null, usual, true];
      const timed = pick.filter(n => units.some(u => u[2] != 'other' && (u[0] - n[1] >= 0 && u[0] - n[1] <= 9 || n[0] - u[1] >= 0 && n[0] - u[1] <= 3)));
      if (new Set(timed.map(n => n[2])).size == 1 && !timed.includes(pick[0])) pick = timed;  // "took 20,000 in advance, now 500 a day"
    }
    const [p, q, v] = now >= 0 && pick.find(x => x[0] > now) || pick[0], away = u => u[0] >= q ? u[0] - q : p - u[1], near = units.reduce((m, u) => !m || away(u) < away(m) ? u : m, null);
    if (part || near && near[2] == 'other') return [null, usual, true];
    let kind = near ? near[2] : weak.length ? usual : v >= 4000 ? 'month' : 'day';
    if (kind == 'day' && v >= 4000) { if (near && away(near) <= 12 && !has('month')) return [null, usual, true]; kind = 'month'; }
    if (v <= 150 && !(near && away(near) <= 12)) return [null, usual, true];  // the price of a bag or a shirt, not of a day
    return kind == 'month' && v < 1500 ? [null, 'month', true] : [v, kind, false];
  }

  // The state someone works in, which is not always the one they come from: _place in dihadi/ask.py.
  const [HOME_AFTER, HOME_BEFORE, WORK_AFTER, WORK_BEFORE] = D.where;
  const NOWHERE = Object.values(D.states).map(w => new RegExp(`${B}(?:${w})${E}${C.notplace[1]}|${C.notplace[2]}(?:${w})${E}`, 'gi'));  // "not in Hyderabad, in Warangal"
  function place(t) {
    for (const part of t.split(/\s*[,।]\s*/).reverse()) {
      const w = part.trim(), alone = w && w != 'up' && Object.keys(D.states).find(s => new RegExp('^(?:' + D.states[s] + ')$', 'i').test(w));
      if (alone) return [alone, []];
    }
    if (new RegExp(C.notplace[0], 'i').test(t)) for (const r of NOWHERE) t = t.replace(r, ' ');
    let hits = Object.entries(D.states).map(([s, w]) => [find(w, t), s]).filter(([m]) => m && !(m[0].toLowerCase() == 'up' && !t.includes('UP'))).map(([m, s]) => [m.index, m.index + m[0].length, s]);
    hits.sort((x, y) => x[0] - y[0] || y[1] - x[1]);
    hits = hits.filter((h, i) => !hits.slice(0, i).some(g => g[0] <= h[0] && h[0] < g[1]));
    const after = (w, h) => { const r = new RegExp(w, 'iy'); r.lastIndex = h[1]; return r.test(t); }, before = (w, h) => new RegExp(w, 'i').test(t.slice(0, h[0]));
    let left = hits.filter(h => !after(HOME_AFTER, h) && !before(HOME_BEFORE, h));
    const now = left.length > 1 ? t.search(new RegExp(C.now, 'i')) : -1;
    if (now >= 0 && left.some(h => h[0] > now)) left = left.filter(h => h[0] > now);
    if (left.length > 1) { const work = left.filter(h => after(WORK_AFTER, h) || before(WORK_BEFORE, h)); if (work.length) left = work; }
    return left.length == 1 ? [left[0][2], []] : [null, left.map(h => h[2])];
  }

  // The sentence without the work it denies, "not a helper, a mason": _denied in dihadi/ask.py.
  const DENIED = [...D.jobs, ...D.classes.filter(c => c[0].endsWith('skilled'))].map(([, w]) => new RegExp(`${B}(?:${w})${C.denied[0]}|${C.denied[1]}(?:${w})${E}`, 'gi'));

  const SKILLED = D.jobs.find(([c]) => c == 'skilled')[1], HELPS = new RegExp(`${B}(?:${SKILLED})${C.helps[0]}${E}|${B}${C.helps[1]}(?:${SKILLED})${E}`, 'gi');
  const digits = more => (m, x) => more + C.numbers[x.toLowerCase()];

  // How long the day is, told by the clock: _clock in dihadi/ask.py.
  const clock = t => {
    let m = t.match(new RegExp(C.day24)); if (m) return m[2] - parseInt(m[1], 10);
    const at = [];  // every hour that is told, on a clock of 24, or without its part of the day
    for (m of t.matchAll(all(C.time))) {
      const said = m[1] || m[4], n = +m[2], part = said ? C.parts.findIndex(w => new RegExp('^(?:' + w + ')$', 'i').test(said)) : -1;
      if ((said || m[3]) && n >= 1 && n <= 12) at.push([n, part < 0 ? null : n % 12 + (part == 0 ? 0 : part == 1 || n > 5 && n < 12 ? 12 : 24)]);
    }
    if (at.length < 2) return new RegExp(C.samehour).test(t) ? 12 : 0;
    const [[a, begin], [b, end]] = at;
    if (begin != null && end != null) return (end - begin + 48) % 24;
    const gap = (b - a + 12) % 12;  // one of the two is not said to be morning or night: the likelier length
    return gap > 3 ? gap : gap + 12;
  };
  // The area a named town is in, unless the worker says it is not theirs or is only near: town_of in dihadi/ask.py.
  const townOf = q => {
    for (const [z, names] of Object.entries(D.places.towns[q.state] || {})) {
      const w = `(?:${names})(?:র|ের|ৰ)?`;
      const m = find(w, plain(q.text).replace(all(`${B}(?:${w})${E}(?:${C.notplace[1]}|${C.near[0]})|(?:${C.notplace[2]}|${C.near[1]})(?:${w})${E}`), ' '));
      if (m) return [z, m[0].trim()];
    }
    return ['', ''];
  };

  function understand(text, today) {
    const t = plain(text).replace(all(C.yearwords), digits(2000)).replace(all(C.countwords), digits(0)).replace(all(C.clockwords[0]), (m, p, x) => p + C.numbers[x.toLowerCase()]).replace(all(C.clockwords[1]), (m, x) => C.numbers[x.toLowerCase()]), a = { text, state: null, category: null, job: null, zone: null, scope: null, label: null };
    [a.state, a.among] = place(t);
    if (find(D.central[0], t)) {
      a.state = 'Central'; a.among = [];
      a.zone = find(D.central[2], t) ? 'Area A' : null;
    } else a.maybeCentral = find(D.central[3], t) ? null : at(find(D.central[1], t));
    a.scope = (D.work.find(([, w]) => find(w, t)) || [null])[0];
    for (const [k, w] of D.trades) { const m = find(w, t); if (m) { a.trade = k; a.tradeWord = m[0]; break; } }
    const z = t.match(/\b(zone|area)[ -]?([a-d])\b/i);
    if (z) a.zone = z[1][0].toUpperCase() + z[1].slice(1).toLowerCase() + ' ' + z[2].toUpperCase();
    let named = DENIED.reduce((s, r) => s.replace(r, ' '), t);
    if (new RegExp(C.onpaper[1], 'i').test(named)) for (const [, w] of D.jobs) named = named.replace(all(`${B}(?:${w})${C.onpaper[0]}`), ' ');
    const said = named.replace(HELPS, ' helper '), cls = D.classes.find(([, w]) => find(w, said));
    const school = cls && C.school.includes(cls[0]) ? cls[0] : null;  // a grade of office work: any other job that is named comes first
    if (cls && !school) a.category = cls[0];
    else for (const [c, w] of [...D.jobs].reverse()) {
      const m = [...said.matchAll(new RegExp(`${B}(?:${w})${E}`, 'gi'))].find(m => !WAGES.test(m[0]) || new RegExp(m[0] + ' (?:का काम|कर|kar|kr|ka kaam)', 'i').test(said) || new RegExp(D.count.labour + m[0], 'i').test(said));
      if (m) { a.category = c; a.job = m[0].trim(); break; }
    }
    a.category ||= school;
    a.on = when(t, today);
    [a.paid, a.period, a.unclear] = pay(t);
    Object.assign(a, flags(t));
    a.hours = [...t.matchAll(all(C.hours))].map(m => +m[1]).filter(h => h >= 10 && h <= 20).reduce((m, h) => Math.max(m, h), 0) || null;
    a.hours = Math.max(a.hours || 0, ...[clock(t)].filter(h => h >= 10 && h <= 17)) || null;
    const w = t.match(new RegExp(C.worked, 'i')), n = w && +(w[1] || w[2]);
    a.days = n > 1 && n < 26 ? n : null;
    if (a.days && a.paid && a.period == 'month') { a.paid = null; a.unclear = true; }
    return a;
  }

  const rs = v => '₹' + v.toLocaleString('en-IN', { minimumFractionDigits: Number.isInteger(+v.toFixed(2)) ? 0 : 2, maximumFractionDigits: 2 });
  const round = v => Math.round(v * 100) / 100;
  const newest = {};
  for (const r of D.rows) if (!(newest[r.o] > r.e)) newest[r.o] = r.e;
  const states = [...new Set(D.rows.map(r => D.orders[r.o].state))].sort();

  function answer(q, today) {
    if (typeof q == 'string') q = understand(q, today);
    if (q.nrega) return { status: 'nf', why: 'nrega', q };
    if (q.state && q.state != 'Central' && q.maybeCentral) return { status: 'need', need: ['sphere'], q };
    if (q.state && !states.includes(q.state)) return { status: 'nf', why: 'state', q };
    const out = D.places.outside[q.state];
    if (out && out[q.trade]) return { status: 'nf', why: 'trade', q, see: [out.order, out[q.trade]] };
    const need = [...['state', 'category'].filter(k => !q[k]), ...q.unclear || q.shared && q.paid ? ['pay'] : []];
    if (need.length) return { status: 'need', need, q, why: q.shared && q.paid ? 'shared' : null };
    const also = D.places.classes[q.state]?.[q.category], mine = also ? D.rows.map(r => r.c == also ? { ...r, c: q.category } : r) : D.rows;
    const graded = c => mine.filter(r => D.orders[r.o].state == q.state && r.e <= q.on && (r.d || r.m) && (r.c == c || / (i|ii|a|b)$/.test(r.c) && r.c.replace(/ \w+$/, '') == c));
    let rows = graded(q.category);
    const has = rows.length ? [] : ['unskilled', 'semi-skilled', 'skilled', 'highly skilled'].filter(c => graded(c).length);
    if (has.length) return { status: 'need', need: ['category'], q, why: 'grade', has };  // the order has rates, but none for this grade
    if (!rows.length) return { status: 'nf', why: 'date', q };
    if (q.scope == 'agriculture') { const farm = rows.filter(r => !D.orders[r.o].nofarm); if (farm.length) rows = farm; }
    const last = rows.reduce((m, r) => r.e > m ? r.e : m, '');
    rows = rows.filter(r => r.e == last);
    const own = rows.filter(r => newest[r.o] == r.e);
    if (own.length) rows = own;
    if (q.scope == 'agriculture' && D.orders[rows[0].o].nofarm) return { status: 'nf', why: 'farm', q };
    const town = !q.zone && townOf(q)[0];
    for (const [k, f] of [['scope', 's'], ['zone', 'z'], ['label', 'l']]) if (q[k] || k == 'zone' && town) {
      const keep = rows.filter(r => r[f].toLowerCase().includes((q[k] || town).toLowerCase()));
      if (keep.length) rows = keep;
    }
    const same = {};
    for (const r of rows) (same[JSON.stringify([r.z, r.s, r.l])] ||= new Set()).add(r.m + ' ' + r.d);
    if (Object.values(same).some(v => v.size > 1)) return { status: 'doubtful', two: true, row: rows[0], order: rows[0].o, kind: rows[0].d != null ? 'day' : 'month', due: rows[0].d ?? rows[0].m, q };
    const value = r => q.period == 'month' && r.m ? r.m : r.d || (r.m || 0) / (r.n || 26);
    const values = new Set(rows.map(value));
    const choices = () => {
      let by, split;
      for (by of ['z', 's', 'l', 'zs', 'sl', 'zsl']) {
        split = {};
        for (const r of rows) (split[JSON.stringify([...by].map(k => r[k]))] ||= new Set()).add(value(r));
        if (Object.values(split).every(v => v.size == 1)) break;
      }
      const name = { z: 'zone', s: 'scope', l: 'label' };
      return Object.entries(split).map(([k, v]) => ({ rate: Math.min(...v), ...Object.fromEntries(JSON.parse(k).map((x, i) => [name[by[i]], x])) })).sort((x, y) => y.rate - x.rate);
    };
    if (values.size > 1 && (q.paid == null || new Set(rows.map(r => q.paid >= value(r))).size > 1)) return { status: 'choose', options: choices(), order: rows[0].o, q };
    const row = rows.reduce((m, r) => value(r) < value(m) ? r : m);
    const kind = (q.period == 'month' ? row.m : row.d) != null ? q.period : row.m != null ? 'month' : 'day', due = kind == 'month' ? row.m : row.d;
    const a = { q, row, order: row.o, kind, due, options: values.size > 1 ? choices() : null, town: !!town && row.z.includes(town) };
    const over = D.places.ended[row.o];
    if (over && q.on > over.until) a.ended = over;
    if (row.k.some(c => !c.ok)) return { ...a, status: 'doubtful' };
    if (q.paid != null) {
      if (kind == q.period) a.short = round(due - q.paid);
      else if (row.n) { a.converted = round(q.period == 'day' ? due / row.n : due * row.n); a.short = round(a.converted - q.paid); }
      else a.cannotCompare = true;
    }
    if (a.short <= 0 && q.less == 'back') return { ...a, status: 'need', need: ['pay'], why: 'back' };  // what is left may be below the rate
    if (a.short <= 0 && q.less == 'cut') { a.cut = true; a.short = null; }
    if (a.short <= 0 && q.owed) a.short = null;  // enough on paper is no comfort while wages are owed
    a.status = a.short == null ? 'rate' : a.short > 0 ? 'below' : a.ended ? 'ended' : 'meets';
    return a;
  }
  // The town a question names, when the state's order has a rate of its own for it.
  const townIn = q => townOf(q)[1];
  // Which language a question is written in, as far as its letters tell. Assamese has two letters Bengali does not.
  const tongue = t => /[ৰৱ]/.test(t) ? 'as' : /[\u0980-\u09FF]/.test(t) ? 'bn' : /[\u0A00-\u0A7F]/.test(t) ? 'pa' : /[\u0B00-\u0B7F]/.test(t) ? 'or' : /[\u0900-\u0963]/.test(t) ? 'hi'
    : /\b(i am|i'm|a day|per day|a month|per month|monthly|paid|worker in|what is)\b/i.test(t) ? 'en' : null;

  // What the three taps on the first screen say, as the sentence a worker would. The answer always starts from a sentence.
  // Where a language joins "in" to the name, the name stands alone instead, so that it is never joined wrongly.
  const SAY = {
    hi: (p, j, n, d) => [[p && p + ' में', j && j + ' हूँ'].filter(Boolean).join(' '), n ? `₹${n} ${d ? 'रोज़' : 'महीना'} मिलते हैं` : `${d ? 'रोज़' : 'महीने'} की दर क्या है`],
    en: (p, j, n, d) => [[j && 'I am a ' + j, p && 'in ' + p].filter(Boolean).join(' '), (n ? 'paid ₹' + n : 'what is the rate') + (d ? ' a day' : ' a month')],
    bn: (p, j, n, d) => [p, j, n ? `${d ? 'রোজ' : 'মাসে'} ₹${n} পাই` : `${d ? 'রোজের' : 'মাসের'} দর কত`],
    pa: (p, j, n, d) => [[p && p + ' ਵਿੱਚ', j && j + ' ਹਾਂ'].filter(Boolean).join(' '), n ? `₹${n} ${d ? 'ਰੋਜ਼' : 'ਮਹੀਨਾ'} ਮਿਲਦੇ ਹਨ` : `${d ? 'ਰੋਜ਼' : 'ਮਹੀਨੇ'} ਦਾ ਰੇਟ ਕੀ ਹੈ`],
    or: (p, j, n, d) => [p, j, n ? `${d ? 'ଦିନକୁ' : 'ମାସକୁ'} ₹${n} ମିଳୁଛି` : `${d ? 'ଦିନକୁ' : 'ମାସକୁ'} ଦର କେତେ`],
    as: (p, j, n, d) => [p, j, n ? `${d ? 'দিনে' : 'মাহে'} ₹${n} পাওঁ` : `${d ? 'দিনে' : 'মাহে'} দৰ কিমান`],
  };
  const sentence = ({ state, job, paid, period }, lang) => SAY[lang](state && (lang == 'en' && state == 'Central' ? 'central government work' : D.names[lang].state[state] || state), job, paid, period == 'day').filter(Boolean).join(', ');
  return { plain, understand, answer, rs, states, sentence, tongue, townIn };
})(typeof DATA !== 'undefined' ? DATA : require(process.env.DIHADI_DATA || './data.js'));
if (typeof module !== 'undefined') module.exports = Dihadi;
