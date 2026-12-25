/* Para que la página abra sin señal. Primero pide la versión nueva; si la red
   no contesta en tres segundos, usa la guardada. */
var CAJA = 'cenit-2';
var TODO = ['./', 'estilos.css', 'idiomas.js', 'motor.js', 'lugares.js', 'mapa.js', 'escena.js', 'app.js', 'manifest.webmanifest', 'icono.svg', 'icono-192.png',
  'fuentes/rubik-800.woff2', 'fuentes/atkinson-hyperlegible-next-latin-400-normal.woff2', 'fuentes/atkinson-hyperlegible-next-latin-700-normal.woff2'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CAJA).then(function (c) { return c.addAll(TODO); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (k) {
    return Promise.all(k.filter(function (n) { return n.indexOf('cenit-') === 0 && n !== CAJA; }).map(function (n) { return caches.delete(n); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  var guardada = function () { return caches.match(e.request, { ignoreSearch: true }); };
  e.respondWith(new Promise(function (listo, falla) {
    var reloj = setTimeout(function () { guardada().then(function (r) { if (r) listo(r); }); }, 3000);
    fetch(e.request).then(function (r) {
      clearTimeout(reloj);
      if (r.ok) { var copia = r.clone(); caches.open(CAJA).then(function (c) { c.put(e.request, copia); }); }
      listo(r);
    }, function (error) { clearTimeout(reloj); guardada().then(function (r) { if (r) listo(r); else falla(error); }); });
  }));
});
