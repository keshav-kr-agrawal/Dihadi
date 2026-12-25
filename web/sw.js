// Once opened, the page works without a connection. A newer copy is always taken when there is one.
const NAME = 'dihadi', SHELL = ['./', 'style.css', 'data.js', 'dihadi.js', 'text.js', 'app.js', 'manifest.json', 'icon.png', 'fonts/anek-devanagari.woff2', 'fonts/anek-latin.woff2', 'fonts/name-bangla.woff2', 'fonts/name-gurmukhi.woff2', 'fonts/name-odia.woff2'];
addEventListener('install', e => e.waitUntil(caches.open(NAME).then(c => c.addAll(SHELL)).then(() => skipWaiting())));
addEventListener('activate', e => e.waitUntil(clients.claim()));
addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method != 'GET' || u.origin != location.origin) return;
  const fresh = () => fetch(e.request).then(r => { if (r.ok) { const copy = r.clone(); caches.open(NAME).then(c => c.put(e.request, copy)); } return r; });
  // Page pictures and fonts never change, so a saved one is used straight away.
  e.respondWith(/\.(webp|woff2)$/.test(u.pathname) ? caches.match(e.request).then(r => r || fresh()) : fresh().catch(() => caches.match(e.request, { ignoreSearch: true })));
});
