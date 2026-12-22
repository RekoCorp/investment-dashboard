// Application installée : toujours la page du dernier relevé quand le réseau répond ; la dernière page vue sinon (hors ligne).
// Aucune donnée personnelle : seulement la page publique et ses fichiers.
const CACHE = 'tdb-v1';
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  e.respondWith(fetch(r, {cache: 'no-cache'}).then(rep => {
    if (rep.ok) { const copie = rep.clone(); caches.open(CACHE).then(c => c.put(r, copie)); }
    return rep;
  }).catch(() => caches.match(r, {ignoreSearch: true}).then(m => m || caches.match('./'))));
});
