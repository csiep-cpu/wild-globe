// Service worker: makes Wild Globe installable and fast/offline-friendly.
// App files: network-first (so updates show up), falling back to cache.
// Drawings, photos, fonts, map library & map tiles: cache-first (they rarely change).
const VERSION = "wg-v9";
const SHELL = ["./", "index.html", "animals.js", "animals2.js", "animals3.js", "images.js", "drawings.js", "videos.js", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== "wg-assets").map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const isShell = url.origin === location.origin && !url.pathname.includes("/drawings/") && !url.pathname.includes("/icons/");
  if (isShell) {
    e.respondWith(fetch(req).then(res => { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); return res; })
      .catch(() => caches.match(req).then(r => r || caches.match("index.html"))));
  } else {
    e.respondWith(caches.open("wg-assets").then(c => c.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok || res.type === "opaque") c.put(req, res.clone());
      return res;
    }))));
  }
});
