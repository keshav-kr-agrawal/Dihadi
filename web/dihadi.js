// The question side of Dihadi, in the browser. Same rules and word lists as dihadi/ask.py and dihadi/answer.py;
// web/test.js holds the two to the same answers.
const Dihadi = (D => {
  const IN = '[\\w\\u0900-\\u0963\\u0966-\\u0B7F]', B = `(?<!${IN})`, E = `(?!${IN})`, cache = {}, NATIVE = '०१२३४५६७८९০১২৩৪৫৬৭৮৯੦੧੨੩੪੫੬੭੮੯୦୧୨୩୪୫୬୭୮୯';
  const plain = s => s.normalize('NFC').replace(/[\u200c\u200d]/g, '').replace(/[०-९০-৯੦-੯୦-୯]/g, c => NATIVE.indexOf(c) % 10);
  const find = (w, t) => t.match(cache[w] ||= new RegExp(B + '(?:' + w + ')' + E, 'i'));
  const at = m => m ? m[0] : null;
  const iso = (y, m, d) => { const x = new Date(Date.UTC(y, m - 1, d)); return x.getUTCMonth() == m - 1 ? x.toISOString().slice(0, 10) : null; };

  function when(t, today) {
    let m = t.match(/\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b/);
    if (m) return iso(+m[3], +m[2], +m[1]) || today;
    const y = t.match(/(?<!\d)(20[12]\d)(?!\d)/);
    if (!y) return today;
    for (const [n, w] of Object.entries(D.months)) if (find(w, t)) {
      const d = t.match(new RegExp('(?<!\\d)([0-3]?\\d)(?:st|nd|rd|th)?\\s*(?:' + w + ')', 'i'));
      return iso(+y[1], +n, d && +d[1] >= 1 && +d[1] <= 31 ? +d[1] : 28) || iso(+y[1], +n, 28);
    }
    return y[1] + '-12-31';
  }

  const [MONTHLY, DAILY] = D.pay.map(w => new RegExp(w, 'i')), MONEY = new RegExp('^[\\d,.]*\\s*(\\/-|₹|' + D.pay[2] + ')', 'i');
  function pay(t) {
    const s = t.replace(/\b\d{1,2}[./-]\d{1,2}[./-]20\d\d\b/g, ' ').replace(new RegExp(D.pay[3], 'gi'), ' '), rest = MONTHLY.test(s) && !DAILY.test(s) ? 'month' : 'day';
    const nums = [...s.matchAll(/(?<![\d.])\d[\d,]*(?:\.\d+)?/g)].map(m => [m.index, +m[0].replace(/,/g, '')]);
    const money = nums.filter(([p]) => /(₹|rs\.?|रु\.?|रुपए?|inr|ਰੁ\.?|ਰੁਪਏ|টাকা|টকা|ଟଙ୍କା)\s*$/i.test(s.slice(Math.max(0, p - 8), p)) || MONEY.test(s.slice(p)));
    const pick = money.length ? money : nums.filter(([, v]) => v >= 80 && v <= 60000 && !(v >= 2010 && v <= 2035));
    if (!pick.length) return [null, rest];
    const [p, v] = pick[0], near = s.slice(Math.max(0, p - 25), p + 40);
    return [v, v >= 4000 ? 'month' : DAILY.test(near) ? 'day' : MONTHLY.test(near) ? 'month' : rest];
  }

  function understand(text, today) {
    const t = plain(text), a = { text, state: null, category: null, job: null, zone: null, scope: null, label: null };
    const hits = Object.entries(D.states).map(([s, w]) => [find(w, t), s]).filter(([m]) => m && !(m[0].toLowerCase() == 'up' && !t.includes('UP')));
    hits.sort((x, y) => x[0].index - y[0].index || y[0][0].length - x[0][0].length);
    if (hits.length) a.state = hits[0][1];
    if (find(D.central[0], t)) {
      a.state = 'Central';
      a.zone = find(D.central[2], t) ? 'Area A' : null;
      a.scope = (D.work.find(([, w]) => find(w, t)) || [null])[0];
    } else a.maybeCentral = at(find(D.central[1], t));
    const z = t.match(/\b(zone|area)[ -]?([a-d])\b/i);
    if (z) a.zone = z[1][0].toUpperCase() + z[1].slice(1).toLowerCase() + ' ' + z[2].toUpperCase();
    const cls = D.classes.find(([, w]) => find(w, t));
    if (cls) a.category = cls[0];
    else for (const [c, w] of [...D.jobs].reverse()) {
      const m = find(w, t);
      if (m && (!['मज़दूरी', 'मजदूरी'].map(x => x.normalize('NFC')).includes(m[0]) || new RegExp(m[0] + ' (?:का काम|कर)').test(t))) { a.category = c; a.job = m[0]; break; }
    }
    a.on = when(t, today);
    [a.paid, a.period] = pay(t);
    return a;
  }

  const rs = v => '₹' + v.toLocaleString('en-IN', { minimumFractionDigits: Number.isInteger(+v.toFixed(2)) ? 0 : 2, maximumFractionDigits: 2 });
  const round = v => Math.round(v * 100) / 100;
  const newest = {};
  for (const r of D.rows) if (!(newest[r.o] > r.e)) newest[r.o] = r.e;
  const states = [...new Set(D.rows.map(r => D.orders[r.o].state))].sort();

  function answer(q, today) {
    if (typeof q == 'string') q = understand(q, today);
    if (q.state && !states.includes(q.state)) return { status: 'nf', why: 'state', q };
    const need = ['state', 'category'].filter(k => !q[k]);
    if (need.length) return { status: 'need', need, q };
    let rows = D.rows.filter(r => D.orders[r.o].state == q.state && r.e <= q.on && (r.c == q.category || / (i|ii|a|b)$/.test(r.c) && r.c.replace(/ \w+$/, '') == q.category));
    if (!rows.length) return { status: 'nf', why: 'date', q };
    const last = rows.reduce((m, r) => r.e > m ? r.e : m, '');
    rows = rows.filter(r => r.e == last);
    const own = rows.filter(r => newest[r.o] == r.e);
    if (own.length) rows = own;
    for (const [k, f] of [['scope', 's'], ['zone', 'z'], ['label', 'l']]) if (q[k]) {
      const keep = rows.filter(r => r[f].toLowerCase().includes(q[k].toLowerCase()));
      if (keep.length) rows = keep;
    }
    const same = {};
    for (const r of rows) (same[JSON.stringify([r.z, r.s, r.l])] ||= new Set()).add(r.m + ' ' + r.d);
    if (Object.values(same).some(v => v.size > 1)) return { status: 'doubtful', two: true, row: rows[0], order: rows[0].o, kind: rows[0].d != null ? 'day' : 'month', due: rows[0].d ?? rows[0].m, q };
    const value = r => q.period == 'month' && r.m ? r.m : r.d || (r.m || 0) / (r.n || 26);
    const values = new Set(rows.map(value));
    if (values.size > 1 && (q.paid == null || new Set(rows.map(r => q.paid >= value(r))).size > 1)) {
      let by, split;
      for (by of ['z', 's', 'l', 'zs', 'sl', 'zsl']) {
        split = {};
        for (const r of rows) (split[JSON.stringify([...by].map(k => r[k]))] ||= new Set()).add(value(r));
        if (Object.values(split).every(v => v.size == 1)) break;
      }
      const name = { z: 'zone', s: 'scope', l: 'label' };
      const options = Object.entries(split).map(([k, v]) => ({ rate: Math.min(...v), ...Object.fromEntries(JSON.parse(k).map((x, i) => [name[by[i]], x])) })).sort((x, y) => y.rate - x.rate);
      return { status: 'choose', options, order: rows[0].o, q };
    }
    const row = rows.reduce((m, r) => value(r) < value(m) ? r : m);
    const kind = (q.period == 'month' ? row.m : row.d) != null ? q.period : row.m != null ? 'month' : 'day', due = kind == 'month' ? row.m : row.d;
    const a = { q, row, order: row.o, kind, due, several: values.size > 1 };
    if (row.k.some(c => !c.ok)) return { ...a, status: 'doubtful' };
    if (q.paid != null) {
      if (kind == q.period) a.short = round(due - q.paid);
      else if (row.n) { a.converted = round(q.period == 'day' ? due / row.n : due * row.n); a.short = round(a.converted - q.paid); }
      else a.cannotCompare = true;
    }
    a.status = a.short == null ? 'rate' : a.short > 0 ? 'below' : 'meets';
    return a;
  }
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
  return { plain, understand, answer, rs, states, sentence, tongue };
})(typeof DATA !== 'undefined' ? DATA : require(process.env.DIHADI_DATA || './data.js'));
if (typeof module !== 'undefined') module.exports = Dihadi;
