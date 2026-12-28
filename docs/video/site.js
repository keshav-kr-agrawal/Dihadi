// The live site, used like a person would, one picture per film frame.
require('fs').mkdirSync(__dirname + '/build/in/site', { recursive: true });
const { chromium } = require('playwright'), O = __dirname + '/build/in/site/', U = 'https://keshav-kr-agrawal.github.io/Dihadi/web/';
(async () => { const b = await chromium.launch(), c = await b.newContext({ viewport: { width: 390, height: 800 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await c.addInitScript(() => { localStorage.lang = 'en'; }); const p = await c.newPage(); await p.goto(U); await p.waitForTimeout(1500);
  let n = 0; const marks = {}, snap = async (k = 1) => { const x = await p.screenshot({ type: 'jpeg', quality: 90 }); for (let i = 0; i < k; i++) require('fs').writeFileSync(O + String(n++).padStart(4, '0') + '.jpg', x); };
  
  await snap(12); const box = await p.$('#q'); await box.scrollIntoViewIfNeeded(); await box.click(); await snap(4);
  marks.type = n; for (const ch of 'Helper in Delhi, 600 a day') { await p.keyboard.type(ch); await snap(2); } marks.typed = n; await snap(8);
  await p.keyboard.press('Enter'); marks.answer = n; for (let i = 0; i < 24; i++) await snap(1); await p.waitForTimeout(600); await snap(20);
  const top = await p.evaluate(() => { const h = [...document.querySelectorAll('h2,h3')].find(x => /page of the government/i.test(x.textContent)); return h.getBoundingClientRect().top + scrollY - 16; }), from = await p.evaluate(() => scrollY);
  marks.scroll = n; for (let i = 1; i <= 24; i++) { const k = i / 24, e = k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2; await p.evaluate(y => window.scrollTo({ top: y, behavior: 'instant' }), from + (top - from) * e); await snap(1); } marks.end = n; await snap(1);
  require('fs').writeFileSync(O + 'marks.json', JSON.stringify({ n, ...marks })); console.log(JSON.stringify({ n, ...marks })); await b.close(); })();
