// node web/test.js: the browser gives the hand-written answer to every question in data/questions/questions.txt
const fs = require('fs'), path = require('path'), D = require('./dihadi.js');
function DATA() { return require(process.env.DIHADI_DATA || './data.js'); }
const lines = fs.readFileSync(path.join(__dirname, '../data/questions/questions.txt'), 'utf8').split('\n').filter(l => l && l[0] != '#');
let bad = 0;
for (const l of lines) {
  const i = l.lastIndexOf(' | '), q = l.slice(0, i), want = l.slice(i + 3).trim(), a = D.answer(q, '2026-12-24');
  const got = { nf: 'nf', need: 'need ' + (a.need || []).join(','), choose: 'choose ' + a.order }[a.status] || `${a.status} ${a.order} ${a.due}` + (a.status == 'below' ? ' ' + a.short : '');
  if (got != want) { bad++; console.log(q, '| expected', want, '| got', got); }
}
console.log(`${lines.length - bad} of ${lines.length} right in the browser code`);
// Every choice on the first screen is understood as it was meant, in both languages.
let taps = 0;
for (const lang of ['hi', 'en']) for (const state of Object.keys(DATA().hiState)) for (const [grade, ...jobs] of D.JOBS) for (const j of jobs) for (const [paid, period] of [[450, 'day'], [12500, 'month'], [3900, 'month'], [null, 'day'], [null, 'month']]) {
  const text = D.sentence({ state, job: j[lang == 'hi' ? 0 : 1], paid, period }, lang), q = D.understand(text, '2026-12-24'); taps++;
  if (q.state != state || q.category != grade || q.paid != paid || q.period != period) { bad++; if (bad < 8) console.log(text, '| understood as', q.state, q.category, q.paid, q.period); }
}
console.log(`${taps} ways of filling in the first screen checked`);
// One order that gives two rates for the same work: neither is vouched for.
const d = require(process.env.DIHADI_DATA || './data.js'), r = d.rows.find(x => d.orders[x.o].state == 'Delhi' && x.c == 'skilled' && x.e == d.rows.filter(y => d.orders[y.o].state == 'Delhi').reduce((m, y) => y.e > m ? y.e : m, ''));
d.rows.push({ ...r, d: r.d + 50 });
const two = D.answer('Delhi skilled 600 a day', '2026-12-24');
if (!two.two || two.status != 'doubtful') { bad++; console.log('two rates for one kind of work were not refused:', two.status); }
process.exit(bad ? 1 : 0);
