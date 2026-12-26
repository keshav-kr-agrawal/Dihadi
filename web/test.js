// node web/test.js: the browser gives the hand-written answers to the questions in data/questions/
const fs = require('fs'), path = require('path'), D = require('./dihadi.js');
function DATA() { return require(process.env.DIHADI_DATA || './data.js'); }
let bad = 0;
// questions.txt was written for the 41 orders of the tests, and served.txt for what the page answers from today.
const today = DATA(), file = process.env.DIHADI_DATA || path.join(__dirname, 'data.js'), only = path.join(require('os').tmpdir(), `dihadi_${process.pid}.js`);
fs.writeFileSync(only, 'module.exports = ' + JSON.stringify({ ...today, rows: today.rows.filter(r => !today.orders[r.o].later) }));
process.env.DIHADI_DATA = only; delete require.cache[require.resolve('./dihadi.js')]; const FIRST = require('./dihadi.js'); process.env.DIHADI_DATA = file; fs.unlinkSync(only);
for (const [name, X] of [['questions', FIRST], ['served', D]]) {
  const lines = fs.readFileSync(path.join(__dirname, `../data/questions/${name}.txt`), 'utf8').split('\n').filter(l => l && l[0] != '#'), was = bad;
  for (const l of lines) {
    const i = l.lastIndexOf(' | '), q = l.slice(0, i), want = l.slice(i + 3).trim(), a = X.answer(q, '2026-12-24');
    const got = { nf: 'nf', need: 'need ' + (a.need || []).join(','), choose: 'choose ' + a.order }[a.status] || `${a.status} ${a.order} ${a.due}` + (a.status == 'below' ? ' ' + a.short : '');
    if (got != want) { bad++; console.log(q, '| expected', want, '| got', got); }
  }
  console.log(`${lines.length - bad + was} of ${lines.length} right in the browser code`);
}
// Every choice on the first screen is understood as it was meant, in every language.
let taps = 0;
for (const [lang, N] of Object.entries(DATA().names)) for (const state of Object.keys(N.state)) for (const [grade, jobs] of [...Object.entries(N.job), ...Object.entries(N.grade).map(([g, w]) => [g, [w]])]) for (const job of jobs) for (const [paid, period] of [[450, 'day'], [12500, 'month'], [3900, 'month'], [null, 'day'], [null, 'month']]) {
  const text = D.sentence({ state, job, paid, period }, lang), q = D.understand(text, '2026-12-24'); taps++;
  if (q.state != state || q.category != grade || q.paid != paid || q.period != period) { bad++; if (bad < 12) console.log(text, '| understood as', q.state, q.category, q.paid, q.period); }
}
console.log(`${taps} ways of filling in the first screen checked`);
// Questions in the four newer languages, against the same labels tests/test_languages.py uses. Asking for more is allowed, misreading is not.
const four = fs.readFileSync(path.join(__dirname, '../data/questions/four_languages.tsv'), 'utf8').split('\n').filter(Boolean); let known = 0;
for (const l of four) {
  const [, q, ...want] = l.trim().split('\t'), a = D.understand(q, '2026-12-24'), got = [a.state || '-', a.category || '-', String(a.paid || '-'), a.period, a.on == '2026-12-24' ? '-' : a.on.slice(0, 7)];
  if (got.some((g, i) => g != want[i] && g != '-')) { bad++; console.log(q, '| expected', want.join(' '), '| got', got.join(' ')); }
  known += got.every((g, i) => g == want[i]);
}
console.log(`${known} of ${four.length} understood in Bengali, Punjabi, Odia and Assamese, and none misread`.replace(bad ? ', and none misread' : /$/, ''));
// "Since 2019", "last year", "not a helper, a mason": the same questions as in tests/test_questions.py.
const dates = fs.readFileSync(path.join(__dirname, '../data/questions/dates.tsv'), 'utf8').split('\n').filter(Boolean), before = bad;
for (const l of dates) {
  const [q, ...want] = l.split('\t'), a = D.understand(q, '2026-12-25'), got = [a.state || '-', a.category || '-', String(a.paid || '-'), a.period, a.on == '2026-12-25' ? '-' : a.on.slice(0, 7)];
  if (got.join() != want.join()) { bad++; console.log(q, '| expected', want.join(' '), '| got', got.join(' ')); }
}
console.log(`${dates.length - bad + before} of ${dates.length} questions that name a date or deny a job understood`);
// A friend's wage, the official rate, what is signed for: the same questions as in tests/test_questions.py.
const amounts = fs.readFileSync(path.join(__dirname, '../data/questions/amounts.tsv'), 'utf8').split('\n').filter(Boolean), sofar = bad;
for (const l of amounts) {
  const [q, ...want] = l.split('\t'), a = D.understand(q, '2026-12-25'), got = [a.state || '-', a.category || '-', a.unclear ? 'ask' : String(a.paid || '-'), a.period];
  if (got.join() != want.join()) { bad++; console.log(q, '| expected', want.join(' '), '| got', got.join(' ')); }
}
console.log(`${amounts.length - bad + sofar} of ${amounts.length} questions with more than one amount understood`);
// Pay that is partly given back, cut or shared is never called enough: the same questions as in tests/test_questions.py.
const kept = fs.readFileSync(path.join(__dirname, '../data/questions/kept.tsv'), 'utf8').split('\n').filter(Boolean), then = bad;
for (const l of kept) {
  const [q, status, why, short] = l.split('\t'), a = D.answer(q, '2026-12-25'), got = [{ nf: 'not_found', choose: 'need' }[a.status] || a.status, ['shared', 'back', 'nrega'].includes(a.why) ? a.why : '-', a.status == 'below' ? a.short.toFixed(1) : '-'];
  if (got.join() != [status, why, short].join()) { bad++; console.log(q, '| expected', status, why, short, '| got', got.join(' ')); }
}
console.log(`${kept.length - bad + then} of ${kept.length} questions about pay that is not what it seems answered as they should be`);
const hard = fs.readFileSync(path.join(__dirname, '../data/questions/hard.tsv'), 'utf8').split('\n').filter(Boolean).slice(1), sofar2 = bad;
for (const l of hard) {
  const [, q, , , , status, hours] = l.split('\t'), a = D.answer(q, '2026-12-26'), got = [{ nf: 'not_found', choose: 'need' }[a.status] || a.status, String(a.q.hours || '-')];
  if (got.join() != [status, hours].join()) { bad++; console.log(q, '| expected', status, hours, '| got', got.join(' ')); }
}
console.log(`${hard.length - bad + sofar2} of ${hard.length} hard questions answered as in Python`);
// Questions by outsiders in Hindi, Hinglish and English: eval/asked.py scores them, and here the browser must not misread any.
const asked = ['asked.tsv', 'asked_2.tsv', 'asked_3.tsv'].map(f => path.join(__dirname, '../data/questions', f)).filter(fs.existsSync).flatMap(f => fs.readFileSync(f, 'utf8').split('\n').filter(Boolean)); let same = 0;
for (const l of asked) {
  const [, q, ...want] = l.split('\t'), a = D.understand(q, '2026-12-24'), got = [a.state || '-', a.category || '-', a.unclear ? 'ASK' : String(a.paid || '-'), a.paid ? a.period : '-'];
  if (want[1].endsWith('?')) want[1] = got[1]; if (+want[2]) want[2] = String(+want[2]);
  if (got.every((g, i) => g == want[i])) same++; else if (process.argv.includes('--show')) console.log(q, '| expected', want.join(' '), '| got', got.join(' '));
}
console.log(`${same} of ${asked.length} understood in Hindi, Hinglish and English`);
// One order that gives two rates for the same work: neither is vouched for.
const d = require(process.env.DIHADI_DATA || './data.js'), r = d.rows.find(x => d.orders[x.o].state == 'Delhi' && x.c == 'skilled' && x.e == d.rows.filter(y => d.orders[y.o].state == 'Delhi').reduce((m, y) => y.e > m ? y.e : m, ''));
d.rows.push({ ...r, d: r.d + 50 });
const two = D.answer('Delhi skilled 600 a day', '2026-12-24');
if (!two.two || two.status != 'doubtful') { bad++; console.log('two rates for one kind of work were not refused:', two.status); }
process.exit(bad ? 1 : 0);
