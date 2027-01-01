// Cross-origin isolation for a static host (GitHub Pages can't set headers): every response this page and its workers
// get comes back with COOP / COEP, so SharedArrayBuffer and WebAssembly threads work (index.html registers it).
const SHELL = "ava-pwa-shell-v3";
const RUNTIME = "ava-pwa-runtime-v3";
const pages = ["./", "./index.html", "./asr.html", "./tts.html", "./app.css", "./app.js", "./tts.js",
  "./piper/worker.js", "./piper/piper_phonemize.js", "./piper/piper_phonemize.wasm",
  "./tiny-ava/worker.js", "./tiny-ava/ort.wasm.min.js", "./tiny-ava/ort-wasm-simd-threaded.mjs",
  "./manifest.webmanifest", "./icon.svg", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", ev => ev.waitUntil(
  caches.open(SHELL).then(cache => cache.addAll(pages)).then(() => self.skipWaiting())
));
self.addEventListener("activate", ev => ev.waitUntil(self.clients.claim()));
self.addEventListener("fetch", ev => {
  const r = ev.request;
  const url = new URL(r.url);
  if (r.method !== "GET" || url.origin !== self.location.origin ||
      (r.cache === "only-if-cached" && r.mode !== "same-origin")) return;
  ev.respondWith((async () => {
    const cache = await caches.open(RUNTIME);
    const fromShell = async () => (await caches.open(SHELL)).match(r, { ignoreSearch: r.mode === "navigate" });
    const reusable = !r.headers.has("range") && !url.pathname.includes("/assets/") &&
      (url.pathname.includes("/tiny-ava/") || url.pathname.includes("/piper/") || url.pathname.endsWith(".wasm"));
    let res = reusable && !url.pathname.endsWith("/worker.js") ? await cache.match(r) : undefined;
    if (!res) {
      try {
        res = await fetch(r);
        if (reusable && res.ok) {
          try { await cache.put(r, res.clone()); } catch (error) { console.warn(error); }
        }
        if (reusable && res.status >= 500) res = (await cache.match(r)) ?? (await fromShell()) ?? res;
      } catch (error) {
        res = (reusable ? await cache.match(r) : undefined) ??
          await fromShell();
        if (!res) throw error;
      }
    }
    if (res.status === 0 || (res.headers.get("Cross-Origin-Opener-Policy") === "same-origin" &&
        res.headers.get("Cross-Origin-Embedder-Policy") === "require-corp")) return res;
    const h = new Headers(res.headers);
    h.set("Cross-Origin-Opener-Policy", "same-origin");
    h.set("Cross-Origin-Embedder-Policy", "require-corp");
    h.set("Cross-Origin-Resource-Policy", "cross-origin");
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers: h });
  })());
});
