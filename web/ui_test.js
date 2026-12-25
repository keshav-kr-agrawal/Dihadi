// The phone page, used the way a person would. Serve the repository first: python -m http.server 8123, then node web/ui_test.js
const { chromium } = require('playwright'), assert = require('assert'), U = process.argv[2] || 'http://127.0.0.1:8123/web/';
const Mic = ({ text, error }) => { window.SpeechRecognition = window.webkitSpeechRecognition = class { start() { setTimeout(() => { if (error) this.onerror({ error }); else this.onresult({ results: [Object.assign([{ transcript: text }], { isFinal: true })] }); this.onend(); }, 50); } stop() {} }; window.said = []; speechSynthesis.speak = s => said.push(s.text); };
const tests = {
  async 'three taps give the answer, Back returns, and Change keeps what was filled in'(p) {
    await p.goto(U); await p.selectOption('#state', 'Delhi'); await p.selectOption('#job', 'राजमिस्त्री'); await p.fill('#paid', '८००'); await p.click('.see');
    assert.match(await p.innerText('#out'), /₹62[\s\S]*कम मिल रहे हैं[\s\S]*26 दिन के काम पर ₹1,612 कम/);
    await p.goBack(); assert(await p.isVisible('#pick')); await p.goForward(); await p.click('#asked');
    assert.deepEqual([await p.inputValue('#state'), await p.inputValue('#job'), await p.inputValue('#paid')], ['Delhi', 'राजमिस्त्री', '800']);
  },
  async 'a missing choice is pointed at, not guessed'(p) { await p.goto(U); await p.fill('#paid', '500'); await p.click('.see'); assert.equal(await p.evaluate(() => document.activeElement.id), 'state'); assert(await p.isVisible('#pick')); },
  async 'the assumed grade can be changed, and the link then holds the change'(p) {
    await p.goto(U + '#' + encodeURIComponent('दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं')); await p.click('#grade'); await p.click('.picks button >> nth=2');
    assert.match(await p.innerText('#out'), /₹262/); const send = decodeURIComponent(decodeURIComponent(await p.getAttribute('.send', 'href')));
    assert.match(send, /कुशल काम की दर ₹862 रोज़ छपी है[\s\S]*₹262 कम[\s\S]*#दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं, कुशल$/);
    await p.reload(); assert.match(await p.innerText('#out'), /₹262/);
  },
  async 'a spoken question is answered aloud'(p) { await p.addInitScript(Mic, { text: 'दिल्ली मज़दूर 600 रुपये रोज़' }); await p.goto(U); await p.click('#mic'); await p.waitForSelector('.bar'); const s = await p.evaluate(() => said); assert.equal(s.length, 1); assert.match(s[0], /^110 रुपये रोज़ कम मिल रहे हैं/); },
  async 'a blocked microphone says what to do instead'(p) { await p.addInitScript(Mic, { error: 'not-allowed' }); await p.goto(U); await p.click('#mic'); await p.waitForTimeout(200); assert.match(await p.innerText('#michelp'), /नीचे चुनकर देखें/); },
  async 'no order, no rate'(p) { await p.goto(U); await p.selectOption('#state', 'Kerala'); await p.selectOption('#job', 'मज़दूर'); await p.fill('#paid', '600'); await p.click('.see'); const t = await p.innerText('#out'); assert.match(t, /केरल का आदेश दिहाड़ी के पास नहीं है/); assert(!t.includes('₹')); assert(!await p.isVisible('.send')); },
  async 'an English question is answered in English, and Hindi comes back'(p) { await p.goto(U + '#' + encodeURIComponent('I am a helper in Delhi, paid 600 a day')); assert.match(await p.innerText('#out'), /a day short/); await p.click('#name'); assert.match(await p.innerText('h1'), /मज़दूरी/); },
  async 'pay by the week is asked about, and the form keeps the rest'(p) {
    await p.goto(U + '#' + encodeURIComponent('नोएडा में हेल्पर हूँ, हफ़्ते के 2400 मिलते हैं')); const t = await p.innerText('#out'); assert(!/₹/.test(t), t); await p.click('#again');
    assert.deepEqual([await p.inputValue('#state'), await p.inputValue('#paid')], ['Uttar Pradesh', '']); await p.fill('#paid', '400'); await p.click('.see'); assert.match(await p.innerText('#out'), /₹23.88[\s\S]*31 मार्च 2026 को ख़त्म हो गया/);
  },
  async 'two places: the one worked in is used, or asked for'(p) {
    const at = async q => { await p.goto(U + '#' + encodeURIComponent(q)); await p.reload(); return p.innerText('#out'); };
    assert.match(await at('main bihar se hu, delhi me helper hu, 600 roz'), /₹110/); await at('Bihar Delhi helper 600 roz'); assert.equal(await p.locator('.picks button').count(), 2); await p.click('.picks button >> nth=1'); assert.match(await p.innerText('#out'), /₹110/);
  },
  async 'when a kind of work has several rates, the lowest is named as such and the right one can be chosen'(p) {
    await p.goto(U + '#' + encodeURIComponent('झारखंड में हेल्पर, 400 रोज़')); assert.match(await p.innerText('#out'), /₹34[\s\S]*₹434 से ₹502/); await p.click('#mine'); await p.click('.picks button >> nth=0');
    assert.match(await p.innerText('#out'), /₹102[\s\S]*रांची, धनबाद/); await p.goto(U + '#' + encodeURIComponent('भोपाल में खेत में मज़दूर 300 रोज़')); await p.reload(); assert(!/₹/.test(await p.innerText('#out')));
  },
  async 'an order that has ended never says the pay is enough, and links the newer one'(p) {
    await p.goto(U + '#' + encodeURIComponent('helper in Noida, 450 a day')); const t = await p.innerText('#out'); assert.match(t, /old order[\s\S]*ended on 31 March 2026/); assert(!t.includes('Not below this'));
    const r = await p.request.head(new URL(await p.getAttribute('.heed a', 'href'), U).href); assert.equal(r.status(), 200);
  },
  async 'railway work: central or state is asked, and both answers work'(p) {
    for (const [n, want] of [[0, /./], [1, /बिहार के आदेश/]]) { await p.goto(U + '#' + encodeURIComponent('पटना रेलवे स्टेशन पर सफाई, 400 रोज़')); await p.reload(); assert.match(await p.innerText('#out'), /केंद्र सरकार का काम है/); await p.click(`.picks button >> nth=${n}`); const t = await p.innerText('#out'); assert.match(t, want); assert(!/काम है\?/.test(t), t); }
  },
  async 'every language: found by its own name, understood, answered, and read back the same way'(p) {
    await p.goto(U); const T = await p.evaluate(() => Object.fromEntries(Object.entries(TEXT).map(([l, t]) => [l, [t.own, t.short(t.day), t.loss(26, '₹2,860')]])));
    assert.equal(Object.keys(T).length, 6);
    for (const [l, [own, short, loss]] of Object.entries(T)) {
      await p.goto(U); await p.click(`#tongues >> text="${own}"`); assert.equal(await p.evaluate(() => document.documentElement.lang), l);
      await p.selectOption('#state', 'Delhi'); await p.selectOption('#job', { index: 1 }); await p.fill('#paid', '600'); await p.click('.see');
      const t = await p.innerText('#out'); for (const x of ['₹110', short, loss, '₹710']) assert(t.includes(x), l + ' lacks ' + x);
      await p.click('#asked'); assert.deepEqual([await p.inputValue('#state'), await p.evaluate(() => job.selectedIndex), await p.inputValue('#paid')], ['Delhi', 1, '600'], l);
    }
  },
  async 'a link opens in the reader’s language, a question is answered in its own'(p) {
    const link = U + '#' + encodeURIComponent('দিল্লি, মজুর, রোজ ₹600 পাই'), lang = () => p.evaluate(() => document.documentElement.lang);
    await p.goto(link); assert.equal(await lang(), 'bn'); await p.selectOption('#lang', 'or'); assert.match(await p.innerText('#out'), /₹110[\s\S]*କମ୍ ମିଳୁଛି/);
    await p.reload(); assert.equal(await lang(), 'or'); await p.goto(U); await p.fill('#q', 'ਦਿੱਲੀ ਵਿੱਚ ਮਜ਼ਦੂਰ, ੬੦੦ ਰੁਪਏ ਰੋਜ਼'); await p.click('#go'); assert.equal(await lang(), 'pa'); assert.match(await p.innerText('#out'), /₹110/);
  },
  async 'a phone set to Bengali starts in Bengali'(p) { await p.addInitScript(() => Object.defineProperty(navigator, 'languages', { get: () => ['bn-IN', 'en-IN'] })); await p.goto(U); assert.match(await p.innerText('h1'), /মজুরি/); },
  async 'a phone without a voice or an ear for the language says so'(p) {
    await p.addInitScript(Mic, { error: 'language-not-supported' }); await p.addInitScript(() => { localStorage.lang = 'or'; speechSynthesis.getVoices = () => [{ lang: 'hi-IN' }]; });
    await p.goto(U); await p.click('#mic'); await p.waitForTimeout(200); assert.match(await p.innerText('#michelp'), /ଶୁଣିପାରେ ନାହିଁ/);
    await p.click('#try button >> nth=0'); assert(await p.isVisible('.send') || await p.isVisible('.picks')); assert(!await p.isVisible('#speak'));
  },
  async 'works without a connection once opened'(p, c) {
    await p.goto(U); await p.evaluate(() => navigator.serviceWorker.ready); await p.waitForTimeout(400); await c.setOffline(true); await p.reload();
    await p.selectOption('#state', 'Delhi'); await p.selectOption('#job', 'मज़दूर'); await p.fill('#paid', '600'); await p.click('.see'); assert.match(await p.innerText('#out'), /₹110/);
  },
  async 'everything to press is large enough, and nothing runs off a 320 px screen'(p) {
    await p.setViewportSize({ width: 320, height: 568 });
    for (const lang of ['hi', 'en', 'bn', 'pa', 'or', 'as']) for (const q of ['', 'दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं', 'दिल्ली में ₹600 रोज़', 'रांची में हेल्पर, 480 रोज़', 'रांची में हेल्पर, 400 रोज़', 'पटना में हेल्पर, हफ़्ते के 2400', 'दिल्ली में दसवीं पास, नवंबर 2024, महीने का वेतन', 'केंद्र सरकार में मज़दूर ₹400 रोज़', 'दादरा-नगर हवेली और दमन-दीव में हेल्पर हूँ, ₹400 रोज़ मिलते हैं']) {
      await p.goto(U); await p.evaluate(([l, h]) => { localStorage.lang = l; history.replaceState(null, '', h); }, [lang, q ? '#' + encodeURIComponent(q) : '#']); await p.reload();
      const bad = await p.evaluate(() => [document.documentElement.scrollWidth > innerWidth && 'page too wide', ...[...document.querySelectorAll('button,select,a.send,.lang,.name,fieldset label')].filter(e => e.getClientRects().length && e.getBoundingClientRect().height < 44).map(e => (e.id || e.className || e.tagName) + ' ' + Math.round(e.getBoundingClientRect().height)), ...[...document.querySelectorAll('main *,header *')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 2 && r.right > innerWidth + 1; }).map(e => 'off the edge: ' + e.outerHTML.slice(0, 60))].filter(Boolean));
      assert.deepEqual(bad, [], lang + ' ' + q);
    }
  },
};
(async () => {
  const b = await chromium.launch(); let bad = 0;
  await Promise.all(Object.entries(tests).map(async ([name, f]) => {
    const c = await b.newContext({ viewport: { width: 360, height: 640 }, isMobile: true, hasTouch: true }), p = await c.newPage(), wrong = [];
    p.setDefaultTimeout(8000); p.on('pageerror', e => wrong.push(e.message)); c.on('request', r => { const u = new URL(r.url()); if (/^http/.test(u.protocol) && u.origin != new URL(U).origin) wrong.push('asks another site: ' + u.host); });
    try { await f(p, c); assert.deepEqual(wrong, []); console.log('ok   ' + name); } catch (e) { bad++; console.log('FAIL ' + name + '\n     ' + e.message.split('\n').slice(0, 12).join('\n     ')); }
    await c.close();
  }));
  await b.close(); process.exit(bad ? 1 : 0);
})();
