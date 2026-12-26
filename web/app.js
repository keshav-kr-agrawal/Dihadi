{
  const $ = id => document.getElementById(id), D = DATA, esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const rs = Dihadi.rs, now = new Date(), today = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(n => String(n).padStart(2, '0')).join('-');
  const LANGS = Object.keys(TEXT), FONT = { bn: 'bangla', as: 'bangla', pa: 'gurmukhi', or: 'odia' };
  // The language picked before; if none, the phone's own; else Hindi. A phone set to English says little about its owner.
  let picked = localStorage.lang, usual = picked || (navigator.languages || []).map(l => l.slice(0, 2)).find(l => l != 'en' && LANGS.includes(l)) || 'hi', lang = usual, shown = null, spoken = '';
  const date = s => { const [y, m, d] = s.split('-'); return `${+d} ${D.names[lang].month[m - 1]} ${y}`; };
  const state = s => D.names[lang].state[s] || s;
  const job = c => { const [, base, grade] = c.match(/^(.*?)( i| ii)?$/); return (D.names[lang].grade[base] || base) + (grade || '').toUpperCase(); };
  const T = TEXT;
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
    return `<svg class="lens" viewBox="${[l, t, Math.max(...x) + 12 - l, Math.min(Math.max(...y) + 12 - t, .6 * (Math.max(...x) + 12 - l))].map(Math.round).join(' ')}" aria-hidden="true"><image href="pages/${a.order}_p${a.row.p}.webp" width="${w}" height="${h}"/><polygon points="${ring(b, w, h)}"/></svg>`;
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

  const GRADES = ['unskilled', 'semi-skilled', 'skilled', 'highly skilled'], OFFICE = ['non-matriculate', 'matriculate', 'graduate'], cap = x => x[0].toUpperCase() + x.slice(1);
  const jobsOf = c => D.names[lang].job[c] || [];
  // What the sentences are filled in with.
  const facts = a => ({ place: state(D.orders[a.order].state), work: job(a.row.c), due: rs(a.due), per: T[lang][a.kind], from: date(a.row.e), ...(a.status == 'below' && { paid: rs(a.q.paid), paidPer: T[lang][a.q.period], short: rs(a.short) }) });

  // A place or kind of work as the order names it, in Hindi where the page is not in English.
  const named = (order, o) => ['zone', 'scope', 'label'].map(k => o[k]).filter(Boolean).map(x => D.places.say[D.orders[order].state]?.[x]?.[lang] || D.places.say[D.orders[order].state]?.[x]?.[lang == 'en' ? 'en' : 'hi'] || lang != 'en' && D.orders[order].hi?.[x] || x);
  function show(a, chosen = a.chosen) {
    if (a.town) chosen = chosen || named(a.order, { zone: a.row.z })[0];
    shown = a; a.chosen = chosen;
    const t = T[lang], u = t[a.q.period], out = $('out'), proof = $('proof');
    document.body.dataset.view = 'answer'; $('askedq').textContent = a.q.text;
    const head = ([big, words], line, extra = '', mid = '') => {
      out.innerHTML = `<p class="big${words ? ' words' : big.split('<')[0].length > 7 ? ' long' : ''}">${big}</p>${mid}${line ? `<p class="line">${line}</p>` : ''}${extra}`;
      spoken = [big.replace('<small>', ' ').replace('</small>', ''), line].filter(Boolean).join(lang == 'en' ? '. ' : '। ');
    };
    proof.innerHTML = '';
    if (a.status == 'nf') {
      const [x, y] = a.why == 'trade' ? [t.trade(esc(a.q.tradeWord), state(a.q.state)), t.tradeLine] : a.why == 'nrega' ? [t.nrega, t.nregaLine] : a.why == 'farm' ? [t.farm(state(a.q.state)), t.farmLine] : a.why == 'state' ? [t.nfState(state(a.q.state)), t.nfList(Dihadi.states.map(state).join(', '))] : [t.nfDate, t.nfDateLine(state(a.q.state), date(a.q.on), job(a.q.category))]; head([x, 1], y, `<div class="acts">${a.see ? `<a class="send" target="_blank" rel="noopener" href="../data/orders/${a.see[0]}.pdf#page=${a.see[1]}">${t.whole}</a>` : ''}<button type="button" id="again">${t.other}</button></div>`);
      return $('again').onclick = () => $('asked').click();
    }
    if (a.status == 'need') {
      const k = a.need[0];
      if (k == 'pay') { head([a.why ? t[a.why][0] : t.need.pay, 1], a.why ? t[a.why][1] : t.payLine, `<div class="acts"><button type="button" id="again">${t.fix}</button></div>`); return $('again').onclick = () => { $('asked').click(); $('paid').focus(); }; }
      if (k == 'sphere') {
        head([t.sphere, 1], t.sphereLine, `<div class="picks"><button type="button" data-v="${esc(state('Central'))}"><span>${t.central}</span></button><button type="button" data-v="${esc(t.stateRate)}"><span>${t.sphereNo}<small>${esc(state(a.q.state))}</small></span></button></div>`);
        for (const b of out.querySelectorAll('.picks button')) b.onclick = () => ask(a.q.text + ', ' + b.dataset.v);
        return;
      }
      const list = k == 'state' ? (a.q.among.length ? a.q.among : Dihadi.states).map(s => [s == 'Central' ? t.central : state(s), s]) : GRADES.filter(c => !a.has || a.has.includes(c)).map(c => [cap(job(c)), c, jobsOf(c).slice(0, 3).join(', ')]);
      head([t.need[k], 1], a.why == 'grade' ? t.noGrade(state(a.q.state), job(a.q.category)) : '', `<div class="picks">${list.map(([n, v, eg]) => `<button type="button" data-v="${esc(v)}"><span>${esc(n)}${eg ? `<small>${esc(eg)}</small>` : ''}</span></button>`).join('')}</div>`);
      // The choice is added to the question, so the link, the Back button and the answer all agree.
      for (const b of out.querySelectorAll('.picks button')) b.onclick = () => a.has ? (show(Dihadi.answer({ ...a.q, category: b.dataset.v, job: null }, today), cap(job(b.dataset.v))), settle()) : ask(a.q.text + ', ' + (k == 'state' ? state(b.dataset.v) : job(b.dataset.v)));
    } else if (a.status == 'choose') {
      head([t.choose, 1], t.chooseLine, `<div class="picks">${a.options.map((o, i) => `<button type="button" data-o="${i}"><span>${named(a.order, o).map((x, i) => i ? `<small>${esc(x)}</small>` : esc(x)).join('')}</span><b>${rs(o.rate)}</b></button>`).join('')}</div>`);
      for (const b of out.querySelectorAll('.picks button')) b.onclick = () => { show(Dihadi.answer({ ...a.q, ...a.options[b.dataset.o], rate: undefined }, today), named(a.order, a.options[b.dataset.o]).join('. ')); settle(); };
    } else {
      const o = D.orders[a.order], sums = a.row.k.map(c => {
        if (c.gap) return `<li class="no">${CROSS}<span><small>${t.gap}</small></span></li>`;
        if (c.eq) return `<li class="${c.ok ? '' : 'no'}">${c.ok ? TICK : CROSS}<span>${c.eq}${c.printed ? `<small>${t.prints(c.printed)}</small>` : ''}</span></li>`;
        return `<li class="${c.ok ? '' : 'no'}">${c.ok ? TICK : CROSS}<span><small>${t[(c.ok ? '' : 'no') + (c.link == 'before' ? (c.ok ? 'before' : 'Before') : c.ok ? 'after' : 'After')](c.rate)}</small></span></li>`;
      });
      const notes = [a.converted != null && t.conv(a.row.n, rs(a.converted)), a.cannotCompare && t.cannot, o.pages[a.row.p] && !a.row.b?.[a.kind] && t.unmarked].filter(Boolean);
      const over = a.ended, late = over ? over.next ? t.ended(date(over.until), date(over.from)) : t.endedLast(date(over.until)) : (new Date(a.q.on) - new Date(a.row.e)) / 864e5 > 200 ? t.aged(date(a.row.e)) : '', extra = a.q.hours && a.q.paid ? t.hours(a.q.hours) : '', cut = a.q.less && a.q.paid ? (a.cut ? t.cutRate : t.cut)(rs(a.q.paid)) : '';
      const sure = a.status == 'meets' || a.status == 'ended', told = a.status == 'doubtful' ? [] : [sure && t.onlyIf(rs(a.q.paid)), late, extra, cut, a.q.owed && a.q.paid ? t.owed : ''].filter(Boolean), rates = a.options && a.options.map(x => x.rate);
      const heed = [a.chosen && `<p class="for">${esc(a.chosen)}</p>`, (rates || told.length) && `<div class="heed">${told.map(x => `<p>${x}</p>`).join('')}${over?.next && told.length ? `<a href="../data/orders/${over.next}.pdf#page=${over.page}" target="_blank" rel="noopener">${t.newer}</a>` : ''}${sure ? `<button type="button" id="keep">${t.keep}</button>` : ''}${rates ? `<p>${t.several(rs(rates.at(-1)), rs(rates[0]))}</p><button type="button" id="mine">${t.mine}</button>` : ''}</div>`].filter(Boolean).join('');
      const due = a.converted ?? a.due, days = a.q.days || a.row.n || 26, compared = ['below', 'meets', 'ended'].includes(a.status);
      const loss = a.status == 'below' && a.q.period == 'day' ? t.loss(days, rs(a.converted != null && days == a.row.n ? a.row.m - a.q.paid * days : a.short * days)) : '';
      const bar = compared ? `<div class="bar" aria-hidden="true"${a.short > 0 ? ` style="--short:${(100 * a.short / due).toFixed(1)}%"><i></i>` : '>'}</div><p class="ends"><span>${t.get} <b>${rs(a.q.paid)}</b></span><span>${a.converted != null ? t.setBy : t.set} <b>${rs(due)}</b></span></p>` : '';
      const link = location.origin + location.pathname + '#' + encodeURIComponent(a.q.text), talks = canSpeak();
      const big = { below: () => [rs(a.short) + `<small>${t.short(u)}</small>`], meets: () => [late ? t.old : t.meets, 1], ended: () => [t.old, 1], rate: () => [rs(a.due) + `<small>${u}</small>`], doubtful: () => [a.two ? t.two : t.odd, 1] }[a.status]();
      head(big, a.status != 'doubtful' ? t.line(facts(a)) : !a.two && a.row.right != null ? t.doubt(rs(printed(a)), rs(a.row.right)) : t.unsure, `${heed}${a.q.job ? `<p class="took">${t.jobNote(esc(a.q.job), job(a.q.category))} <button type="button" id="grade">${t.regrade}</button></p>` : ''}<div class="acts">${talks ? `<button type="button" id="speak">${MARKS.speak}${t.speak}</button>` : ''}${a.status == 'doubtful' ? '' : `<a class="send" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(t.share(facts(a)) + ' ' + link)}">${MARKS.send}${t.send}</a>`}</div>`, bar + (loss && `<p class="loss">${loss}</p>`));
      if (loss) spoken += ' ' + loss;
      if (told.length) spoken += ' ' + told.join(' ');
      if ($('keep')) $('keep').onclick = () => { show({ status: 'need', need: ['pay'], why: 'back', q: a.q }); settle(); };
      if ($('mine')) $('mine').onclick = () => { show({ status: 'choose', options: a.options, order: a.order, q: a.q }); settle(); };
      const known = a.row.k.every(c => c.ok);
      proof.innerHTML = `<h2>${t.proof}</h2><button type="button" class="scan" id="scan">${lens(a)}${page(a)}<span>${t.whole}</span></button><div class="why">${sums.length ? `<h2>${known ? t.sum : t.sumNo}</h2><ul class="sum">${sums.join('')}</ul>` : `<p class="note">${t.none}</p>`}${notes.length ? `<p class="note">${notes.join(' ')}</p>` : ''}<p class="src">${t.order} ${esc(o.title)}, ${date(o.signed)}. <a href="${esc(o.url)}" target="_blank" rel="noopener">${t.link}</a>. ${t.legal}</p></div>`;
      $('scan').onclick = () => { $('full').querySelector('div').innerHTML = page(a, true); $('full').showModal(); const p = $('full').querySelector('polygon'); if (p) p.scrollIntoView({ block: 'center', inline: 'center' }); };
      if ($('grade')) $('grade').onclick = () => { show({ status: 'need', need: ['category'], q: a.q }); settle(); };
      if (talks) $('speak').onclick = aloud;
    }
  }
  const settle = () => { scrollTo(0, 0); $('out').focus({ preventScroll: true }); };

  // Not every phone has a voice for every language. A list that is empty only means the phone does not say.
  function canSpeak() {
    if (!('speechSynthesis' in window)) return false;
    const have = speechSynthesis.getVoices(); return !have.length || have.some(v => v.lang.slice(0, 2).toLowerCase() == lang);
  }
  function aloud() {
    if (!canSpeak()) return;
    const s = new SpeechSynthesisUtterance(spoken.replace(/₹([\d,.]*\d)/g, (_, n) => n.replace(/,/g, '') + ' ' + T[lang].rupees));
    s.lang = lang == 'pa' ? 'pa-IN' : T[lang].voice; s.rate = .92;
    s.onerror = e => { if (/language|voice/.test(e.error) && $('speak')) $('speak').hidden = true; };
    speechSynthesis.cancel(); speechSynthesis.speak(s);
  }

  let fixing = {};
  function home() {
    const t = T[lang], a = Dihadi.answer(t.ask[0], today); shown = null; document.body.dataset.view = 'home';
    $('proof').innerHTML = `<h2>${t.show}</h2><button type="button" class="scan" id="scan">${page(a, false, true)}<span>${t.example}</span></button>`;
    $('scan').onclick = () => ask(t.ask[0]);
  }
  // The address holds the question. So Back returns to the first screen, and a link opens on the answer.
  // A question just asked is answered in the language it was asked in; a link opens in the reader's own, once they have picked one.
  function route(first, asked) {
    let text = ''; try { text = decodeURIComponent(location.hash.slice(1)); } catch {}
    'speechSynthesis' in window && speechSynthesis.cancel();
    const of = text && (asked || !picked) && Dihadi.tongue(text), to = of == 'bn' && usual == 'as' ? 'as' : of || usual;
    if (lang != to) { lang = to; dress(); }
    if (!text) home(); else { fixing = {}; $('q').value = text; show(Dihadi.answer(text, today)); }
    if (!first) settle();
  }
  function ask(text, aloudToo) { history.pushState(null, '', '#' + encodeURIComponent(text)); $('q').blur(); route(false, true); if (aloudToo) aloud(); }

  function dress() {
    const t = T[lang], keep = [$('state').value, $('job').selectedIndex], opt = (v, n) => `<option value="${esc(v)}">${esc(n)}</option>`, group = (n, x) => `<optgroup label="${esc(n)}">${x.join('')}</optgroup>`;
    document.documentElement.lang = lang; $('lang').value = lang; $('name').textContent = t.name; document.title = t.name + ': ' + t.title;
    for (const b of $('tongues').children) b.setAttribute('aria-pressed', b.lang == lang);
    // Kept for later visits without a connection.
    if (FONT[lang] && 'caches' in window) caches.open('dihadi').then(async c => { const f = `fonts/anek-${FONT[lang]}.woff2`; await c.match(f) || await c.add(f); }).catch(() => {}); $('q').placeholder = t.ph;
    for (const e of document.querySelectorAll('[data-t]')) e.textContent = t[e.dataset.t];
    $('micname').textContent = t.mic; $('michelp').textContent = t.say; $('full').querySelector('button').textContent = t.close;
    const names = s => s.sort((x, y) => state(x).localeCompare(state(y), lang)).map(s => opt(s, state(s)));
    $('state').innerHTML = opt('', t.pickState) + group(t.have, [...names(Dihadi.states.filter(s => s != 'Central')), opt('Central', t.central)]) + group(t.lack, names(Object.keys(D.names.hi.state).filter(s => s != 'Central' && !Dihadi.states.includes(s))));
    const { job: jobs, grade } = D.names[lang], pick = w => opt(w, cap(w));
    $('job').innerHTML = opt('', t.pickJob) + Object.entries(jobs).map(([g, js]) => group(t.grades[g], js.map(pick))).join('') + group(t.grades.office, OFFICE.map(g => pick(grade[g]))) + opt('?', t.dunno);
    $('state').value = keep[0] || localStorage.state || ''; $('job').selectedIndex = Math.max(0, keep[1]);
    $('try').innerHTML = `<h2>${t.tries}</h2>` + t.ask.slice(1).map(x => `<button type="button">${x}</button>`).join('');
    $('try').querySelectorAll('button').forEach((b, k) => b.onclick = () => ask(t.ask[k + 1]));
  }

  $('pick').onsubmit = e => {
    e.preventDefault();
    const s = $('state').value, j = $('job').value, paid = +Dihadi.plain($('paid').value).replace(/[^\d.]/g, ''), miss = !s ? $('state') : !j ? $('job') : null;
    if (miss) { miss.classList.add('miss'); miss.focus(); try { miss.showPicker(); } catch {} return; }
    localStorage.state = s;
    ask(Dihadi.sentence({ state: s, job: j == '?' ? '' : j, paid: paid || null, period: document.querySelector('[name=per]:checked').value }, lang) + (fixing.state == s && fixing.town ? ', ' + fixing.town : ''));
  };
  for (const id of ['state', 'job']) $(id).onchange = e => e.target.classList.remove('miss');
  $('ask').onsubmit = e => { e.preventDefault(); if ($('q').value.trim()) ask($('q').value.trim()); };
  // "Change" goes back to the first screen with everything already filled in. The form has no place for a town, so it is kept aside.
  $('asked').onclick = () => {
    const q = shown.q, town = Dihadi.townIn(q); fixing = { state: q.state, town: [null, lang].includes(Dihadi.tongue(town)) ? town : '' }; history.pushState(null, '', location.pathname + location.search); home();
    $('state').value = q.state || ''; $('q').value = q.text; $('paid').value = q.paid ?? '';
    const j = [...$('job').options].findIndex(o => o.value && (o.value == q.job || OFFICE.includes(q.category) && o.value == D.names[lang].grade[q.category])); $('job').selectedIndex = Math.max(0, j);
    document.querySelector(`[name=per][value=${q.period}]`).checked = true; scrollTo(0, 0);
  };
  $('name').onclick = e => { e.preventDefault(); history.pushState(null, '', location.pathname + location.search); $('q').value = ''; route(); };
  const speakIn = l => { picked = usual = lang = localStorage.lang = l; dress(); shown ? show(shown) : home(); };
  $('lang').innerHTML = LANGS.map(l => `<option value="${l}" lang="${l}">${T[l].own}</option>`).join(''); $('lang').onchange = e => speakIn(e.target.value);
  $('tongues').innerHTML = LANGS.map(l => `<button type="button" lang="${l}">${T[l].own}</button>`).join('');
  for (const b of $('tongues').children) b.onclick = () => speakIn(b.lang);
  $('full').querySelector('button').onclick = () => $('full').close();
  addEventListener('popstate', () => { $('full').open && $('full').close(); route(); });

  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (Speech) {
    $('mic').hidden = false; let on = null;
    $('mic').onclick = () => {
      if (on) return on.stop();
      const r = on = new Speech(), t = T[lang], say = x => $('michelp').textContent = x; let heard = false;
      r.lang = t.voice; r.interimResults = true; $('mic').classList.add('on'); say(t.hear);
      r.onresult = e => { const x = e.results[0]; say(x[0].transcript); if (x.isFinal) { heard = true; ask(x[0].transcript, true); } };
      r.onerror = e => { heard = true; say(e.error == 'no-speech' || e.error == 'aborted' ? t.again : e.error == 'language-not-supported' ? t.noTongue : t.noMic); };
      r.onend = () => { on = null; $('mic').classList.remove('on'); if (!heard) say(t.again); };
      r.start();
    };
  }
  dress(); route(true);
  if ('serviceWorker' in navigator && isSecureContext && self == top) navigator.serviceWorker.register('sw.js').catch(() => {});
}
