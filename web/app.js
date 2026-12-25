{
  const $ = id => document.getElementById(id), D = DATA, esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const rs = Dihadi.rs, now = new Date(), today = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(n => String(n).padStart(2, '0')).join('-');
  let chosen = localStorage.lang || 'hi', lang = chosen, shown = null, spoken = '';
  const EN_MONTH = 'January February March April May June July August September October November December'.split(' ');
  const date = s => { const [y, m, d] = s.split('-'); return `${+d} ${(lang == 'hi' ? D.hiMonth : EN_MONTH)[m - 1]} ${y}`; };
  const state = s => lang == 'hi' ? D.hiState[s] || s : s == 'Central' ? 'Central government' : s;
  const job = c => { const [, base, grade] = c.match(/^(.*?)( i| ii)?$/); return (lang == 'hi' ? D.hiClass[base] || base : base) + (grade || '').toUpperCase(); };

  const T = {
    hi: {
      name: 'दिहाड़ी', other: 'English', title: 'क्या आपको पूरी मज़दूरी मिल रही है?', mic: 'बोलकर पूछें', say: 'जैसे: “दिल्ली, मज़दूर, 600 रुपये रोज़”',
      hear: 'बोलिए, सुन रहे हैं', again: 'सुनाई नहीं दिया। फिर से बोलें या नीचे चुनें।', noMic: 'माइक चालू नहीं हुआ। नीचे चुनकर देखें।',
      where: 'कहाँ काम करते हैं?', work: 'क्या काम करते हैं?', pay: 'कितने रुपये मिलते हैं?', per: 'रोज़ या महीना', day: 'रोज़', month: 'महीना', see: 'देखें', write: 'या लिखकर पूछें', ph: 'दिल्ली, हेल्पर, 600 रोज़',
      safe: 'नाम या फ़ोन नंबर नहीं देना है। दर सरकारी आदेश के पन्ने से पढ़ी जाती है।', pickState: 'राज्य चुनें', pickJob: 'काम चुनें', have: 'इनके आदेश हैं', lack: 'इनके आदेश अभी नहीं हैं', central: 'केंद्र सरकार का काम', dunno: 'कुछ और, या पता नहीं',
      grades: { unskilled: 'अकुशल काम', 'semi-skilled': 'अर्ध-कुशल काम', skilled: 'कुशल काम', office: 'दफ़्तर का काम' }, edit: 'बदलें', regrade: 'दर्जा बदलें', speak: 'सुनें', send: 'WhatsApp पर भेजें', close: 'बंद करें',
      get: 'आपको मिलते हैं', set: 'आदेश में छपा है', loss: (n, x) => `${n} दिन के काम पर ${x} कम`, proof: 'यही है सरकारी आदेश का पन्ना', whole: 'पूरा पन्ना देखें', example: 'उदाहरण: दिल्ली, मज़दूर, ₹600 रोज़', show: 'दिहाड़ी छपी हुई दर पर निशान लगाकर दिखाती है', tries: 'ऐसे भी पूछ सकते हैं', other_: 'दूसरा राज्य चुनें',
      share: a => `${state(D.orders[a.order].state)} के सरकारी आदेश में ${job(a.row.c)} काम की दर ${rs(a.due)} ${a.kind == 'day' ? 'रोज़' : 'महीना'} छपी है, ${date(a.row.e)} से।${a.status == 'below' ? ` ${rs(a.q.paid)} ${T.hi[a.q.period]} मिलें तो ${rs(a.short)} कम हैं।` : ''}\nआदेश का पन्ना देखें:`,
      below: (a, u) => [rs(a.short) + `<small>${u} कम मिल रहे हैं</small>`, 0], meets: () => ['इस आदेश की दर से कम नहीं', 1],
      rate: (a, u) => [rs(a.due) + `<small>${u}</small>`, 0], doubtful: a => [a.two ? 'एक ही काम की दो अलग दरें' : 'इस पन्ने का एक अंक मेल नहीं खाता', 1],
      line: a => `${state(D.orders[a.order].state)} के आदेश में ${job(a.row.c)} काम की दर ${rs(a.due)} ${a.kind == 'day' ? 'रोज़' : 'महीना'} है, ${date(a.row.e)} से।`,
      doubt: a => !a.two && a.row.right != null ? `पन्ने पर ${rs(printed(a))} छपा है। उसी पन्ने का जोड़ और अगला आदेश, दोनों ${rs(a.row.right)} कहते हैं।` : 'दिहाड़ी यह दर पक्की नहीं बता सकती। पन्ना खुद देखें।',
      nfState: a => [`${state(a.q.state)} का आदेश दिहाड़ी के पास नहीं है`, `इसलिए कोई दर नहीं बताई जाएगी। अभी ये हैं: ${Dihadi.states.map(state).join(', ')}।`],
      nfDate: a => ['इस तारीख की दर नहीं मिली', `${state(a.q.state)} में ${date(a.q.on)} के लिए ${job(a.q.category)} काम की दर किसी पढ़े हुए आदेश में नहीं है।`],
      need: { state: 'आप किस राज्य में काम करते हैं?', category: 'काम कैसा है?' }, choose: 'आपकी जगह या काम कौन सा है?', chooseLine: 'इस आदेश में एक से ज़्यादा दरें हैं।',
      sum: 'पन्ने का हिसाब मिलाया, सही बैठता है', sumNo: 'पन्ने का हिसाब नहीं मिलता', prints: p => `पन्ने पर छपा है ${p}`, before: r => `पिछला आदेश ${r} पर ख़त्म हुआ, यह वहीं से शुरू होता है`, after: r => `अगला आदेश भी ${r} से शुरू होता है`,
      noBefore: r => `पिछला आदेश ${r} पर ख़त्म नहीं हुआ`, noAfter: r => `अगला आदेश ${r} से शुरू नहीं होता`, gap: 'इस पंक्ति का एक अंक पढ़ा नहीं जा सका',
      none: 'इस पन्ने पर कोई जोड़ नहीं छपा, इसलिए अंक की जाँच नहीं हो सकी। छपा हुआ अंक खुद देखें।', unmarked: 'दिहाड़ी इस पन्ने पर खाना नहीं ढूँढ पाई, इसलिए पूरा पन्ना दिखा रही है।',
      jobNote: a => `"${esc(a.q.job)}" को ${job(a.q.category)} काम माना गया है।`, old: 'इससे नया आदेश आ चुका हो सकता है।', maybe: 'केंद्र सरकार के काम की दर अलग होती है। "केंद्र सरकार" लिखकर पूछें।',
      cannot: 'आदेश में सिर्फ़ एक ही तरह की दर छपी है, इसलिए रोज़ और महीने की तुलना नहीं हो सकती।', conv: a => `आदेश महीने में ${a.row.n} दिन गिनता है: ${rs(a.converted)}।`,
      src: o => `आदेश ${esc(o.title)}, ${date(o.signed)}`, link: 'फ़ाइल कहाँ से ली', legal: 'यह सिर्फ़ छपी हुई दर दिखाता है, कानूनी सलाह नहीं।',
    },
    en: {
      name: 'Dihadi', other: 'हिंदी', title: 'Are you getting your full wage?', mic: 'Ask by speaking', say: 'Say: “Delhi, helper, 600 rupees a day”',
      hear: 'Speak now, listening', again: 'Nothing was heard. Speak again, or choose below.', noMic: 'The microphone did not start. Choose below instead.',
      where: 'Where do you work?', work: 'What work do you do?', pay: 'How much are you paid?', per: 'A day or a month', day: 'a day', month: 'a month', see: 'Check', write: 'Or write your question', ph: 'Delhi, helper, 600 a day',
      safe: 'No name or phone number needed. The rate is read from the page of the government order.', pickState: 'Choose a state', pickJob: 'Choose your work', have: 'Orders we have', lack: 'No order yet', central: 'Central government work', dunno: 'Something else, or not sure',
      grades: { unskilled: 'Unskilled work', 'semi-skilled': 'Semi-skilled work', skilled: 'Skilled work', office: 'Office work' }, edit: 'Change', regrade: 'Change', speak: 'Listen', send: 'WhatsApp', close: 'Close',
      get: 'You get', set: 'The order prints', loss: (n, x) => `${x} short over ${n} days of work`, proof: 'The page of the government order', whole: 'See the whole page', example: 'Example: Delhi, labourer, ₹600 a day', show: 'Dihadi marks the printed rate for you', tries: 'Other ways to ask', other_: 'Choose another state',
      share: a => `The ${state(D.orders[a.order].state)} government order prints ${rs(a.due)} ${a.kind == 'day' ? 'a day' : 'a month'} for ${job(a.row.c)} work, from ${date(a.row.e)}.${a.status == 'below' ? ` ${rs(a.q.paid)} ${T.en[a.q.period]} is ${rs(a.short)} short.` : ''}\nSee the page:`,
      below: (a, u) => [rs(a.short) + `<small>${u} short</small>`, 0], meets: () => ['Not below this order’s rate', 1],
      rate: (a, u) => [rs(a.due) + `<small>${u}</small>`, 0], doubtful: a => [a.two ? 'Two different rates for the same work' : 'One figure on this page doesn’t add up', 1],
      line: a => `The ${state(D.orders[a.order].state)} order sets ${rs(a.due)} ${a.kind == 'day' ? 'a day' : 'a month'} for ${job(a.row.c)} work, from ${date(a.row.e)}.`,
      doubt: a => !a.two && a.row.right != null ? `The page prints ${rs(printed(a))}. Its own sum and the next order both say ${rs(a.row.right)}.` : 'Dihadi will not vouch for this rate. Look at the page yourself.',
      nfState: a => [`Dihadi has no order for ${state(a.q.state)}`, `So it won’t give a rate. It has: ${Dihadi.states.map(state).join(', ')}.`],
      nfDate: a => ['No rate found for that date', `No order Dihadi has read covers ${job(a.q.category)} work in ${state(a.q.state)} on ${date(a.q.on)}.`],
      need: { state: 'Which state do you work in?', category: 'What kind of work is it?' }, choose: 'Which is yours?', chooseLine: 'This order has more than one rate.',
      sum: 'The page’s own sums add up', sumNo: 'The page’s own sums do not add up', prints: p => `The page prints ${p}`, before: r => `The last order ended at ${r}, where this one starts`, after: r => `The next order starts from ${r} too`,
      noBefore: r => `The last order did not end at ${r}`, noAfter: r => `The next order does not start from ${r}`, gap: 'A figure in this row could not be read',
      none: 'This page prints no sums, so the figure could not be checked. Look at the printed figure yourself.', unmarked: 'Dihadi could not find the cell on this page, so here is the whole page.',
      jobNote: a => `“${esc(a.q.job)}” was taken as ${job(a.q.category)} work.`, old: 'A newer order may exist.', maybe: 'Central government work has its own rates. Add “central government” to your question.',
      cannot: 'The order prints only one kind of rate, so daily and monthly pay can’t be compared.', conv: a => `This order counts ${a.row.n} days in a month: ${rs(a.converted)}.`,
      src: o => `Order ${esc(o.title)}, ${date(o.signed)}`, link: 'Where the file came from', legal: 'This shows the printed rate. It is not legal advice.',
    },
  };
  const TRY = {
    hi: ['दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं', 'कोलकाता में हेल्पर को 380 रोज़', 'दिल्ली में दसवीं पास, नवंबर 2024, महीने का वेतन', 'बिहार में मज़दूर को 400 रोज़'],
    en: ['Helper in Delhi, ₹600 a day', 'Kolkata helper, 380 a day', 'Delhi matriculate monthly wage in November 2024', 'Bihar labourer, 400 a day'],
  };
  const printed = a => a.row.mp == 'month' ? a.row.m : a.row.d;
  const MARKS = { speak: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5v5h3.5L13 19V5L7.5 9.5zM16.5 9a4 4 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11"/></svg>', send: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 3L10 14M21 3l-7 18-4-7-7-4z"/></svg>' };
  const TICK = '<svg viewBox="0 0 20 20"><path d="M3 11l5 5 9-12"/></svg>', CROSS = '<svg viewBox="0 0 20 20"><path d="M4 4l12 12M16 4L4 16"/></svg>';

  // A little outside the cell, so the line never touches the figure.
  const ring = (b, w, h) => { const cx = b.reduce((s, p) => s + p[0], 0) / 4 * w, cy = b.reduce((s, p) => s + p[1], 0) / 4 * h; return b.map(([x, y]) => [x * w + 7 * Math.sign(x * w - cx), y * h + 7 * Math.sign(y * h - cy)].map(Math.round)).join(' '); };

  const boxOf = a => a.row.b?.[a.status == 'doubtful' && a.row.right != null ? a.row.mp : a.kind];
  // The printed cell alone, large enough to read on a small phone.
  function lens(a) {
    const [w, h] = D.orders[a.order].pages[a.row.p] || [], b = boxOf(a);
    if (!w || !b) return '';
    const x = b.map(p => p[0] * w), y = b.map(p => p[1] * h), l = Math.min(...x) - 12, t = Math.min(...y) - 12;
    return `<svg class="lens" viewBox="${[l, t, Math.max(...x) + 12 - l, Math.max(...y) + 12 - t].map(Math.round).join(' ')}" aria-hidden="true"><image href="pages/${a.order}_p${a.row.p}.webp" width="${w}" height="${h}"/><polygon points="${ring(b, w, h)}"/></svg>`;
  }

  function page(a, whole, high) {
    const o = D.orders[a.order], [w, h] = o.pages[a.row.p] || [];
    if (!w) return '';
    const b = boxOf(a), src = `pages/${a.order}_p${a.row.p}.webp`;
    let view = [0, 0, w, h];
    if (!whole && b) {
      const y = b.map(p => p[1] * h), mid = (Math.min(...y) + Math.max(...y)) / 2, wide = innerWidth >= 900, tall = w * (wide ? (high ? .92 : .5) : .5);
      const x = b.map(p => p[0] * w), left = wide ? 0 : Math.max(0, Math.min(w * .1, Math.min(...x) - 20)), across = wide ? w : Math.min(w - left, Math.max(w * .82, Math.max(...x) - left + 20));
      view = [left, Math.max(0, Math.min(h - tall, mid - tall * .58)), across, tall];
    }
    return `<svg viewBox="${view.map(Math.round).join(' ')}" role="img" aria-label="${esc(o.title)}"><image href="${src}" width="${w}" height="${h}"/>${b ? `<polygon pathLength="1" points="${ring(b, w, h)}"/>` : ''}</svg>`;
  }

  const GRADES = ['unskilled', 'semi-skilled', 'skilled', 'highly skilled'], cap = x => x[0].toUpperCase() + x.slice(1);
  const jobsOf = c => (Dihadi.JOBS.find(j => j[0] == c) || []).slice(1).map(j => j[lang == 'hi' ? 0 : 1]);

  function show(a) {
    shown = a;
    const t = T[lang], u = t[a.q.period], out = $('out'), proof = $('proof');
    document.body.dataset.view = 'answer'; $('askedq').textContent = a.q.text;
    const head = ([big, words], line, extra = '', mid = '') => {
      out.innerHTML = `<p class="big${words ? ' words' : ''}">${big}</p>${mid}${line ? `<p class="line">${line}</p>` : ''}${extra}`;
      spoken = [big.replace('<small>', ' ').replace('</small>', ''), line].filter(Boolean).join(lang == 'hi' ? '। ' : '. ');
    };
    proof.innerHTML = '';
    if (a.status == 'nf') {
      const [x, y] = a.why == 'state' ? t.nfState(a) : t.nfDate(a); head([x, 1], y, `<div class="acts"><button type="button" id="again">${t.other_}</button></div>`);
      return $('again').onclick = () => $('asked').click();
    }
    if (a.status == 'need') {
      const k = a.need[0], list = k == 'state' ? Dihadi.states.map(s => [s == 'Central' ? t.central : state(s), s]) : GRADES.map(c => [cap(job(c)), c, jobsOf(c).slice(0, 3).join(', ')]);
      head([t.need[k], 1], '', `<div class="picks">${list.map(([n, v, eg]) => `<button type="button" data-v="${esc(v)}"><span>${esc(n)}${eg ? `<small>${esc(eg)}</small>` : ''}</span></button>`).join('')}</div>`);
      // The choice is added to the question, so the link, the Back button and the answer all agree.
      for (const b of out.querySelectorAll('.picks button')) b.onclick = () => ask(a.q.text + ', ' + (k == 'state' ? state(b.dataset.v) : job(b.dataset.v)));
    } else if (a.status == 'choose') {
      head([t.choose, 1], t.chooseLine, `<div class="picks">${a.options.map((o, i) => `<button type="button" data-o="${i}"><span>${esc(['zone', 'scope', 'label'].map(k => o[k]).filter(Boolean).join(', '))}</span><b>${rs(o.rate)}</b></button>`).join('')}</div>`);
      for (const b of out.querySelectorAll('.picks button')) b.onclick = () => { show(Dihadi.answer({ ...a.q, ...a.options[b.dataset.o], rate: undefined }, today)); settle(); };
    } else {
      const o = D.orders[a.order], sums = a.row.k.map(c => {
        if (c.gap) return `<li class="no">${CROSS}<span><small>${t.gap}</small></span></li>`;
        if (c.eq) return `<li class="${c.ok ? '' : 'no'}">${c.ok ? TICK : CROSS}<span>${c.eq}${c.printed ? `<small>${t.prints(c.printed)}</small>` : ''}</span></li>`;
        return `<li class="${c.ok ? '' : 'no'}">${c.ok ? TICK : CROSS}<span><small>${t[(c.ok ? '' : 'no') + (c.link == 'before' ? (c.ok ? 'before' : 'Before') : c.ok ? 'after' : 'After')](c.rate)}</small></span></li>`;
      });
      const notes = [a.converted != null && t.conv(a), a.cannotCompare && t.cannot, a.q.maybeCentral && t.maybe, a.q.on == today && (new Date(today) - new Date(a.row.e)) / 864e5 > 200 && t.old, o.pages[a.row.p] && !a.row.b?.[a.kind] && t.unmarked].filter(Boolean);
      const due = a.converted ?? a.due, days = a.row.n || 26, compared = a.status == 'below' || a.status == 'meets';
      const loss = a.status == 'below' && a.q.period == 'day' ? t.loss(days, rs(a.short * days)) : '';
      const bar = compared ? `<div class="bar" aria-hidden="true"${a.short > 0 ? ` style="--short:${(100 * a.short / due).toFixed(1)}%"><i></i>` : '>'}</div><p class="ends"><span>${t.get} <b>${rs(a.q.paid)}</b></span><span>${t.set} <b>${rs(due)}</b></span></p>` : '';
      const link = location.origin + location.pathname + '#' + encodeURIComponent(a.q.text), talks = 'speechSynthesis' in window;
      head(t[a.status](a, u), a.status == 'doubtful' ? t.doubt(a) : t.line(a), `${a.q.job ? `<p class="took">${t.jobNote(a)} <button type="button" id="grade">${t.regrade}</button></p>` : ''}<div class="acts">${talks ? `<button type="button" id="speak">${MARKS.speak}${t.speak}</button>` : ''}${a.status == 'doubtful' ? '' : `<a class="send" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(t.share(a) + ' ' + link)}">${MARKS.send}${t.send}</a>`}</div>`, bar + (loss && `<p class="loss">${loss}</p>`));
      if (loss) spoken += ' ' + loss;
      const known = a.row.k.every(c => c.ok);
      proof.innerHTML = `<h2>${t.proof}</h2><button type="button" class="scan" id="scan">${lens(a)}${page(a)}<span>${t.whole}</span></button><div class="why">${sums.length ? `<h2>${known ? t.sum : t.sumNo}</h2><ul class="sum">${sums.join('')}</ul>` : `<p class="note">${t.none}</p>`}${notes.length ? `<p class="note">${notes.join(' ')}</p>` : ''}<p class="src">${t.src(o)}. <a href="${esc(o.url)}" target="_blank" rel="noopener">${t.link}</a>. ${t.legal}</p></div>`;
      $('scan').onclick = () => { $('full').querySelector('div').innerHTML = page(a, true); $('full').showModal(); const p = $('full').querySelector('polygon'); if (p) p.scrollIntoView({ block: 'center', inline: 'center' }); };
      if ($('grade')) $('grade').onclick = () => { show({ status: 'need', need: ['category'], q: a.q }); settle(); };
      if (talks) $('speak').onclick = aloud;
    }
  }
  const settle = () => { scrollTo(0, 0); $('out').focus({ preventScroll: true }); };

  function aloud() {
    if (!('speechSynthesis' in window)) return;
    const s = new SpeechSynthesisUtterance(spoken.replace(/₹([\d,.]*\d)/g, (_, n) => n.replace(/,/g, '') + (lang == 'hi' ? ' रुपये' : ' rupees')));
    s.lang = lang == 'hi' ? 'hi-IN' : 'en-IN'; s.rate = .92; speechSynthesis.cancel(); speechSynthesis.speak(s);
  }

  function home() {
    const t = T[lang], a = Dihadi.answer(TRY[lang][0], today); shown = null; document.body.dataset.view = 'home';
    $('proof').innerHTML = `<h2>${t.show}</h2><button type="button" class="scan" id="scan">${page(a, false, true)}<span>${t.example}</span></button>`;
    $('scan').onclick = () => ask(TRY[lang][0]);
  }
  // The address holds the question. So Back returns to the first screen, and a link opens on the answer.
  function route(first) {
    let text = ''; try { text = decodeURIComponent(location.hash.slice(1)); } catch {}
    'speechSynthesis' in window && speechSynthesis.cancel();
    const plain = /\b(i am|i'm|a day|per day|a month|per month|monthly|paid|worker in|what is)\b/i.test(text) && !/[\u0900-\u097F]/.test(text);
    if (lang != (plain ? 'en' : chosen)) { lang = plain ? 'en' : chosen; dress(); }
    if (!text) home(); else { $('q').value = text; show(Dihadi.answer(text, today)); }
    if (!first) settle();
  }
  function ask(text, aloudToo) { history.pushState(null, '', '#' + encodeURIComponent(text)); $('q').blur(); route(); if (aloudToo) aloud(); }

  function dress() {
    const t = T[lang], i = lang == 'hi' ? 0 : 1, keep = [$('state').value, $('job').selectedIndex], opt = (v, n) => `<option value="${esc(v)}">${esc(n)}</option>`, group = (n, x) => `<optgroup label="${esc(n)}">${x.join('')}</optgroup>`;
    document.documentElement.lang = lang; $('lang').textContent = t.other; $('lang').lang = lang == 'hi' ? 'en' : 'hi'; $('name').textContent = t.name; $('q').placeholder = t.ph;
    for (const e of document.querySelectorAll('[data-t]')) e.textContent = t[e.dataset.t];
    $('micname').textContent = t.mic; $('michelp').textContent = t.say; $('full').querySelector('button').textContent = t.close;
    const names = s => s.sort((x, y) => state(x).localeCompare(state(y), lang)).map(s => opt(s, state(s)));
    $('state').innerHTML = opt('', t.pickState) + group(t.have, [...names(Dihadi.states.filter(s => s != 'Central')), opt('Central', t.central)]) + group(t.lack, names(Object.keys(D.hiState).filter(s => !Dihadi.states.includes(s))));
    const office = Dihadi.JOBS.filter(j => !t.grades[j[0]]);
    $('job').innerHTML = opt('', t.pickJob) + Dihadi.JOBS.filter(j => t.grades[j[0]]).map(([g, ...js]) => group(t.grades[g], js.map(j => opt(j[i], cap(j[i]))))).join('') + group(t.grades.office, office.map(j => opt(j[1][i], cap(job(j[0]))))) + opt('?', t.dunno);
    $('state').value = keep[0] || localStorage.state || ''; $('job').selectedIndex = Math.max(0, keep[1]);
    $('try').innerHTML = `<h2>${t.tries}</h2>` + TRY[lang].slice(1).map(x => `<button type="button">${x}</button>`).join('');
    $('try').querySelectorAll('button').forEach((b, k) => b.onclick = () => ask(TRY[lang][k + 1]));
  }

  $('pick').onsubmit = e => {
    e.preventDefault();
    const s = $('state').value, j = $('job').value, paid = +$('paid').value.replace(/[०-९]/g, c => '०१२३४५६७८९'.indexOf(c)).replace(/[^\d.]/g, ''), miss = !s ? $('state') : !j ? $('job') : null;
    if (miss) { miss.classList.add('miss'); miss.focus(); try { miss.showPicker(); } catch {} return; }
    localStorage.state = s;
    ask(Dihadi.sentence({ state: s, job: j == '?' ? '' : j, paid: paid || null, period: document.querySelector('[name=per]:checked').value }, lang));
  };
  for (const id of ['state', 'job']) $(id).onchange = e => e.target.classList.remove('miss');
  $('ask').onsubmit = e => { e.preventDefault(); if ($('q').value.trim()) ask($('q').value.trim()); };
  // "Change" goes back to the first screen with everything already filled in.
  $('asked').onclick = () => {
    const q = shown.q, i = lang == 'hi' ? 0 : 1; history.pushState(null, '', location.pathname + location.search); home();
    $('state').value = q.state || ''; $('q').value = q.text; $('paid').value = q.paid ?? '';
    const j = [...$('job').options].findIndex(o => o.value && (o.value == q.job || o.value == Dihadi.JOBS.find(x => x[0] == q.category && x.length == 2)?.[1][i])); $('job').selectedIndex = j > 0 ? j : 0;
    document.querySelector(`[name=per][value=${q.period}]`).checked = true; scrollTo(0, 0);
  };
  $('name').onclick = e => { e.preventDefault(); history.pushState(null, '', location.pathname + location.search); $('q').value = ''; route(); };
  $('lang').onclick = () => { chosen = lang = localStorage.lang = lang == 'hi' ? 'en' : 'hi'; dress(); shown ? show(shown) : home(); };
  $('full').querySelector('button').onclick = () => $('full').close();
  addEventListener('popstate', () => { $('full').open && $('full').close(); route(); });

  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (Speech) {
    $('mic').hidden = false; let on = null;
    $('mic').onclick = () => {
      if (on) return on.stop();
      const r = on = new Speech(), t = T[lang], say = x => $('michelp').textContent = x; let heard = false;
      r.lang = lang == 'hi' ? 'hi-IN' : 'en-IN'; r.interimResults = true; $('mic').classList.add('on'); say(t.hear);
      r.onresult = e => { const x = e.results[0]; say(x[0].transcript); if (x.isFinal) { heard = true; ask(x[0].transcript, true); } };
      r.onerror = e => { heard = true; say(e.error == 'no-speech' || e.error == 'aborted' ? t.again : t.noMic); };
      r.onend = () => { on = null; $('mic').classList.remove('on'); if (!heard) say(t.again); };
      r.start();
    };
  }
  dress(); route(true);
  if ('serviceWorker' in navigator && isSecureContext && self == top) navigator.serviceWorker.register('sw.js').catch(() => {});
}
