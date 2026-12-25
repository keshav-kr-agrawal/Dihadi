// Pictures of the real page on a phone, one for each language, and one for a state it has no order for.
const { chromium } = require('playwright'), out = process.argv[2];
const Q = { hi: 'दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं', en: 'Helper in Delhi, ₹600 a day', bn: 'দিল্লি, মজুর, রোজ ₹600 পাই', pa: 'ਦਿੱਲੀ ਵਿੱਚ ਮਜ਼ਦੂਰ ਹਾਂ, ₹600 ਰੋਜ਼ ਮਿਲਦੇ ਹਨ', or: 'ଦିଲ୍ଲୀ, ମଜୁରିଆ, ଦିନକୁ ₹600 ମିଳୁଛି', as: 'দিল্লী, মজদুৰ, দিনে ₹600 পাওঁ' };
(async () => {
  const b = await chromium.launch();
  await Promise.all([...Object.entries(Q).map(([l, q]) => ['ans_' + l, l, q]), ['kerala', 'hi', 'केरल में मज़दूर हूँ, ₹600 रोज़ मिलते हैं']].map(async ([name, lang, q]) => {
    const c = await b.newContext({ viewport: { width: 360, height: 760 }, deviceScaleFactor: 3, isMobile: true });
    await c.addInitScript(l => { localStorage.lang = l; }, lang);
    const p = await c.newPage(); await p.goto('http://127.0.0.1:8123/web/#' + encodeURIComponent(q)); await p.waitForTimeout(1500);
    await p.screenshot({ path: `${out}/${name}.png` });
  }));
  await b.close();
})();
