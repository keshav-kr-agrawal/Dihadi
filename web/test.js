// node web/test.js: the browser gives the hand-written answer to every question in data/questions/questions.txt
const fs = require('fs'), path = require('path'), D = require('./dihadi.js');
const lines = fs.readFileSync(path.join(__dirname, '../data/questions/questions.txt'), 'utf8').split('\n').filter(l => l && l[0] != '#');
let bad = 0;
for (const l of lines) {
  const i = l.lastIndexOf(' | '), q = l.slice(0, i), want = l.slice(i + 3).trim(), a = D.answer(q, '2026-12-24');
  const got = { nf: 'nf', need: 'need ' + (a.need || []).join(','), choose: 'choose ' + a.order }[a.status] || `${a.status} ${a.order} ${a.due}` + (a.status == 'below' ? ' ' + a.short : '');
  if (got != want) { bad++; console.log(q, '| expected', want, '| got', got); }
}
console.log(`${lines.length - bad} of ${lines.length} right in the browser code`);
// One order that gives two rates for the same work: neither is vouched for.
const d = require(process.env.DIHADI_DATA || './data.js'), r = d.rows.find(x => d.orders[x.o].state == 'Delhi' && x.c == 'skilled' && x.e == d.rows.filter(y => d.orders[y.o].state == 'Delhi').reduce((m, y) => y.e > m ? y.e : m, ''));
d.rows.push({ ...r, d: r.d + 50 });
const two = D.answer('Delhi skilled 600 a day', '2026-12-24');
if (!two.two || two.status != 'doubtful') { bad++; console.log('two rates for one kind of work were not refused:', two.status); }
process.exit(bad ? 1 : 0);
