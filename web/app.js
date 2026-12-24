{
  const $ = id => document.getElementById(id), D = DATA, esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const rs = Dihadi.rs, now = new Date(), today = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(n => String(n).padStart(2, '0')).join('-');
  let lang = localStorage.lang || 'hi', shown = null;
  const EN_MONTH = 'January February March April May June July August September October November December'.split(' ');
  const date = s => { const [y, m, d] = s.split('-'); return `${+d} ${(lang == 'hi' ? D.hiMonth : EN_MONTH)[m - 1]} ${y}`; };
  const state = s => lang == 'hi' ? D.hiState[s] || s : s == 'Central' ? 'Central government' : s;
  const job = c => { const [, base, grade] = c.match(/^(.*?)( i| ii)?$/); return (lang == 'hi' ? D.hiClass[base] || base : base) + (grade || '').toUpperCase(); };

  const T = {
    hi: {
      ph: 'दिल्ली में मज़दूर हूँ, ₹600 रोज़…', other: 'English', speak: 'सुनें', close: 'बंद करें', day: 'रोज़', month: 'महीना',
      below: (a, u) => [rs(a.short) + `<small>${u} कम मिल रहे हैं</small>`, 0], meets: () => ['इस आदेश की दर से कम नहीं', 1],
      rate: (a, u) => [rs(a.due) + `<small>${u}</small>`, 0], doubtful: a => [a.two ? 'एक ही काम की दो अलग दरें' : 'इस पन्ने का एक अंक मेल नहीं खाता', 1],
      line: a => `${state(D.orders[a.order].state)} के आदेश में ${job(a.row.c)} काम की दर ${rs(a.due)} ${a.kind == 'day' ? 'रोज़' : 'महीना'} है, ${date(a.row.e)} से।`,
      doubt: a => !a.two && a.row.right != null ? `पन्ने पर ${rs(printed(a))} छपा है। उसी पन्ने का जोड़ और अगला आदेश, दोनों ${rs(a.row.right)} कहते हैं।` : 'दिहाड़ी यह दर पक्की नहीं बता सकती। पन्ना खुद देखें।',
      nfState: a => [`${state(a.q.state)} का आदेश दिहाड़ी के पास नहीं है`, `इसलिए कोई दर नहीं बताई जाएगी। अभी ये हैं: ${Dihadi.states.map(state).join(', ')}।`],
      nfDate: a => ['इस तारीख की दर नहीं मिली', `${state(a.q.state)} में ${date(a.q.on)} के लिए ${job(a.q.category)} काम की दर किसी पढ़े हुए आदेश में नहीं है।`],
      need: { state: 'आप किस राज्य में काम करते हैं?', category: 'काम कैसा है?' }, choose: 'आपकी जगह या काम कौन सा है?', chooseLine: 'इस आदेश में एक से ज़्यादा दरें हैं।',
      sum: 'पन्ने का अपना हिसाब', prints: p => `पन्ने पर छपा है ${p}`, before: r => `पिछला आदेश ${r} पर ख़त्म हुआ, यह वहीं से शुरू होता है`, after: r => `अगला आदेश भी ${r} से शुरू होता है`,
      noBefore: r => `पिछला आदेश ${r} पर ख़त्म नहीं हुआ`, noAfter: r => `अगला आदेश ${r} से शुरू नहीं होता`, gap: 'इस पंक्ति का एक अंक पढ़ा नहीं जा सका',
      none: 'इस पन्ने पर कोई जोड़ नहीं छपा, इसलिए अंक की जाँच नहीं हो सकी। छपा हुआ अंक खुद देखें।', unmarked: 'दिहाड़ी इस पन्ने पर खाना नहीं ढूँढ पाई, इसलिए पूरा पन्ना दिखा रही है।',
      jobNote: a => `"${esc(a.q.job)}" को ${job(a.q.category)} काम माना गया है।`, old: 'इससे नया आदेश आ चुका हो सकता है।', central: 'केंद्र सरकार के काम की दर अलग होती है। "केंद्र सरकार" लिखकर पूछें।',
      cannot: 'आदेश में सिर्फ़ एक ही तरह की दर छपी है, इसलिए रोज़ और महीने की तुलना नहीं हो सकती।', conv: a => `आदेश महीने में ${a.row.n} दिन गिनता है: ${rs(a.converted)}।`,
      src: o => `आदेश ${esc(o.title)}, ${date(o.signed)}`, link: 'फ़ाइल कहाँ से ली', legal: 'यह सिर्फ़ छपी हुई दर दिखाता है, कानूनी सलाह नहीं।',
    },
    en: {
      ph: 'Helper in Delhi, ₹600 a day…', other: 'हिंदी', speak: 'Listen', close: 'Close', day: 'a day', month: 'a month',
      below: (a, u) => [rs(a.short) + `<small>${u} short</small>`, 0], meets: () => ['Not below this order’s rate', 1],
      rate: (a, u) => [rs(a.due) + `<small>${u}</small>`, 0], doubtful: a => [a.two ? 'Two different rates for the same work' : 'One figure on this page doesn’t add up', 1],
      line: a => `The ${state(D.orders[a.order].state)} order sets ${rs(a.due)} ${a.kind == 'day' ? 'a day' : 'a month'} for ${job(a.row.c)} work, from ${date(a.row.e)}.`,
      doubt: a => !a.two && a.row.right != null ? `The page prints ${rs(printed(a))}. Its own sum and the next order both say ${rs(a.row.right)}.` : 'Dihadi will not vouch for this rate. Look at the page yourself.',
      nfState: a => [`Dihadi has no order for ${state(a.q.state)}`, `So it won’t give a rate. It has: ${Dihadi.states.map(state).join(', ')}.`],
      nfDate: a => ['No rate found for that date', `No order Dihadi has read covers ${job(a.q.category)} work in ${state(a.q.state)} on ${date(a.q.on)}.`],
      need: { state: 'Which state do you work in?', category: 'What kind of work is it?' }, choose: 'Which is yours?', chooseLine: 'This order has more than one rate.',
      sum: 'The page’s own sums', prints: p => `The page prints ${p}`, before: r => `The last order ended at ${r}, where this one starts`, after: r => `The next order starts from ${r} too`,
      noBefore: r => `The last order did not end at ${r}`, noAfter: r => `The next order does not start from ${r}`, gap: 'A figure in this row could not be read',
      none: 'This page prints no sums, so the figure could not be checked. Look at the printed figure yourself.', unmarked: 'Dihadi could not find the cell on this page, so here is the whole page.',
      jobNote: a => `“${esc(a.q.job)}” was taken as ${job(a.q.category)} work.`, old: 'A newer order may exist.', central: 'Central government work has its own rates. Add “central government” to your question.',
      cannot: 'The order prints only one kind of rate, so daily and monthly pay can’t be compared.', conv: a => `This order counts ${a.row.n} days in a month: ${rs(a.converted)}.`,
      src: o => `Order ${esc(o.title)}, ${date(o.signed)}`, link: 'Where the file came from', legal: 'This shows the printed rate. It is not legal advice.',
    },
  };
  const TRY = {
    hi: ['दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं', 'कोलकाता में हेल्पर को 380 रोज़', 'दिल्ली में दसवीं पास, नवंबर 2024, महीने का वेतन', 'बिहार में मज़दूर को 400 रोज़'],
    en: ['Helper in Delhi, ₹600 a day', 'Kolkata helper, 380 a day', 'Delhi matriculate monthly wage in November 2024', 'Bihar labourer, 400 a day'],
  };
  const printed = a => a.row.mp == 'month' ? a.row.m : a.row.d;
  const TICK = '<svg viewBox="0 0 20 20"><path d="M3 11l5 5 9-12"/></svg>', CROSS = '<svg viewBox="0 0 20 20"><path d="M4 4l12 12M16 4L4 16"/></svg>';

  // A little outside the cell, so the line never touches the figure.
  const ring = (b, w, h) => { const cx = b.reduce((s, p) => s + p[0], 0) / 4 * w, cy = b.reduce((s, p) => s + p[1], 0) / 4 * h; return b.map(([x, y]) => [x * w + 7 * Math.sign(x * w - cx), y * h + 7 * Math.sign(y * h - cy)].map(Math.round)).join(' '); };

  function page(a, whole) {
    const o = D.orders[a.order], [w, h] = o.pages[a.row.p] || [];
    if (!w) return '';
    const kind = a.status == 'doubtful' && a.row.right != null ? a.row.mp : a.kind, b = a.row.b?.[kind], src = `../data/pages/${a.order}_p${a.row.p}.jpg`;
    let view = [0, 0, w, h];
    if (!whole && b) {
      const y = b.map(p => p[1] * h), mid = (Math.min(...y) + Math.max(...y)) / 2, wide = innerWidth >= 900, tall = w * (wide ? .5 : .62);
      const x = b.map(p => p[0] * w), left = wide ? 0 : Math.max(0, Math.min(w * .1, Math.min(...x) - 20)), across = wide ? w : Math.min(w - left, Math.max(w * .82, Math.max(...x) - left + 20));
      view = [left, Math.max(0, Math.min(h - tall, mid - tall * .58)), across, tall];
    }
    return `<svg viewBox="${view.map(Math.round).join(' ')}" role="img" aria-label="${esc(o.title)}"><image href="${src}" width="${w}" height="${h}"/>${b ? `<polygon pathLength="1" points="${ring(b, w, h)}"/>` : ''}</svg>`;
  }

  function show(a, scroll) {
    shown = a;
    const t = T[lang], u = t[a.q.period], out = $('out'), proof = $('proof');
    const head = ([big, words], line, extra = '') => { out.innerHTML = `<p class="big${words ? ' words' : ''}">${big}</p><p class="line">${line}</p>${extra}`; };
    proof.innerHTML = '';
    if (a.status == 'nf') { const [x, y] = a.why == 'state' ? t.nfState(a) : t.nfDate(a); return head([x, 1], y); }
    if (a.status == 'need') {
      const k = a.need[0], list = k == 'state' ? Dihadi.states.map(s => [state(s), s]) : ['unskilled', 'semi-skilled', 'skilled', 'highly skilled'].map(c => [job(c)[0].toUpperCase() + job(c).slice(1), c]);
      head([t.need[k], 1], '', `<div class="pick">${list.map(([n, v]) => `<button type="button" data-k="${k}" data-v="${esc(v)}">${esc(n)}</button>`).join('')}</div>`);
    } else if (a.status == 'choose') {
      head([t.choose, 1], t.chooseLine, `<div class="pick">${a.options.map((o, i) => `<button type="button" data-o="${i}"><span>${esc(['zone', 'scope', 'label'].map(k => o[k]).filter(Boolean).join(', '))}</span><b>${rs(o.rate)}</b></button>`).join('')}</div>`);
    } else {
      const o = D.orders[a.order], sums = a.row.k.map(c => {
        if (c.gap) return `<li class="no">${CROSS}<span><small>${t.gap}</small></span></li>`;
        if (c.eq) return `<li class="${c.ok ? '' : 'no'}">${c.ok ? TICK : CROSS}<span>${c.eq}${c.printed ? `<small>${t.prints(c.printed)}</small>` : ''}</span></li>`;
        return `<li class="${c.ok ? '' : 'no'}">${c.ok ? TICK : CROSS}<span><small>${t[(c.ok ? '' : 'no') + (c.link == 'before' ? (c.ok ? 'before' : 'Before') : c.ok ? 'after' : 'After')](c.rate)}</small></span></li>`;
      });
      const notes = [a.q.job && t.jobNote(a), a.converted != null && t.conv(a), a.cannotCompare && t.cannot, a.q.maybeCentral && t.central, a.q.on == today && (new Date(today) - new Date(a.row.e)) / 864e5 > 200 && t.old, o.pages[a.row.p] && !a.row.b?.[a.kind] && t.unmarked].filter(Boolean);
      head(t[a.status](a, u), a.status == 'doubtful' ? t.doubt(a) : t.line(a), 'speechSynthesis' in window ? `<button type="button" class="speak" id="speak">${t.speak}</button>` : '');
      proof.innerHTML = `<button type="button" class="scan" id="scan">${page(a)}</button><div class="why">${sums.length ? `<ul class="sum" aria-label="${t.sum}">${sums.join('')}</ul>` : `<p class="note">${t.none}</p>`}${notes.length ? `<p class="note">${notes.join(' ')}</p>` : ''}<p class="src">${t.src(o)}. <a href="${esc(o.url)}" target="_blank" rel="noopener">${t.link}</a>. ${t.legal}</p></div>`;
      $('scan').onclick = () => { $('full').querySelector('div').innerHTML = page(a, true); $('full').showModal(); const p = $('full').querySelector('polygon'); if (p) p.scrollIntoView({ block: 'center', inline: 'center' }); };
      if ($('speak')) $('speak').onclick = () => { const s = new SpeechSynthesisUtterance(out.innerText.replace(t.speak, '').replace(/₹([\d,.]+)/g, (_, n) => n.replace(/,/g, '') + (lang == 'hi' ? ' रुपये' : ' rupees'))); s.lang = lang == 'hi' ? 'hi-IN' : 'en-IN'; s.rate = .95; speechSynthesis.cancel(); speechSynthesis.speak(s); };
    }
    for (const b of out.querySelectorAll('.pick button')) b.onclick = () => {
      const q = { ...a.q };
      if (b.dataset.k) q[b.dataset.k] = b.dataset.v; else Object.assign(q, a.options[b.dataset.o], { rate: undefined });
      show(Dihadi.answer(q, today), true);
    };
    if (scroll) scrollTo({ top: 0, behavior: 'smooth' });
  }

  function ask(text) { $('q').value = text; $('q').blur(); show(Dihadi.answer(text, today), true); history.replaceState(null, '', '#' + encodeURIComponent(text)); }
  function dress() {
    const t = T[lang];
    document.documentElement.lang = lang; $('lang').textContent = t.other; $('q').placeholder = t.ph; $('name').textContent = lang == 'hi' ? 'दिहाड़ी' : 'Dihadi'; $('full').querySelector('button').textContent = t.close;
    $('try').innerHTML = TRY[lang].map(x => `<button type="button">${x}</button>`).join('');
    [...$('try').children].forEach((b, i) => b.onclick = () => ask(TRY[lang][i]));
  }
  $('ask').onsubmit = e => { e.preventDefault(); if ($('q').value.trim()) ask($('q').value.trim()); };
  $('lang').onclick = () => { lang = localStorage.lang = lang == 'hi' ? 'en' : 'hi'; dress(); shown && show(shown); };
  $('full').querySelector('button').onclick = () => $('full').close();
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (Speech) {
    $('mic').hidden = false; $('mic').ariaLabel = 'बोलकर पूछें';
    $('mic').onclick = () => { const r = new Speech(); r.lang = lang == 'hi' ? 'hi-IN' : 'en-IN'; $('mic').className = 'on'; r.onresult = e => ask(e.results[0][0].transcript); r.onend = () => $('mic').className = ''; r.start(); };
  }
  dress();
  let first = ''; try { first = decodeURIComponent(location.hash.slice(1)); } catch {}
  ask(first || TRY[lang][0]);
}
