const SHELL_CACHE = "ava-shell-v2";
const MODEL_CACHE = "ava-models-v2";
const SHELL = ["./", "./manifest.webmanifest", "./icon.svg"];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(SHELL_CACHE).then(cache => cache.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const keep = new Set([SHELL_CACHE, MODEL_CACHE]);
    const keys = await caches.keys();
    await Promise.all(keys.filter(key => key.startsWith("ava-") && !keep.has(key)).map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || new URL(request.url).origin !== self.location.origin) return;

  const url = new URL(request.url);
  const isModel = url.pathname.includes("/models/");
  event.respondWith((async () => {
    const cache = await caches.open(isModel ? MODEL_CACHE : SHELL_CACHE);
    const cached = await cache.match(request);
    try {
      const response = await fetch(request);
      if (response.ok && response.type === "basic") {
        try { await cache.put(request, response.clone()); } catch (error) { console.warn("Cache write failed", error); }
      }
      return response;
    } catch {
      return cached || Response.error();
    }
  })());
});
