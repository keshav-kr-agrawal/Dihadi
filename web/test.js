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
process.exit(bad ? 1 : 0);
