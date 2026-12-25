// Sales One's service worker, served at /sales/sw.js (pwa.py) so it controls /sales/. It makes the
// app installable and quick to start: the built files (hashed, so they never change) are kept after
// the first use, pages always come from the server, and an offline page shows when there is no
// network. API data is never cached: it comes live from the server.

const VERSION = "__VERSION__";
const CACHE = `sales-one-${VERSION}`;
const OFFLINE = "/sales/__offline";
const KEEP = ["/assets/sales_one/frontend/", "/assets/sales_one/pwa/"];

const OFFLINE_PAGE = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Offline · Sales One</title>
<style>
body{margin:0;min-height:100vh;display:grid;place-items:center;font-family:system-ui,sans-serif;
background:#f0f2f5;color:#111b21;text-align:center;padding:24px;box-sizing:border-box}
@media (prefers-color-scheme:dark){body{background:#0b141a;color:#e9edef}p{color:#8696a0}}
img{width:72px;height:72px;border-radius:18px}h1{font-size:22px;margin:16px 0 6px}
p{color:#54656f;margin:0 0 20px;max-width:320px}
button{border:0;border-radius:12px;background:#008069;color:#fff;font-size:15px;padding:10px 22px}
</style></head><body><main>
<img src="/assets/sales_one/pwa/icon-192.png?v=3" alt="">
<h1>You're offline</h1><p>Sales One needs the internet to show your leads, deals and stock. It will be back as soon as you're online.</p>
<button onclick="location.reload()">Try again</button></main></body></html>`;

self.addEventListener("install", (event) => {
	event.waitUntil(
		caches.open(CACHE).then((cache) =>
			Promise.all([
				cache.put(
					OFFLINE,
					new Response(OFFLINE_PAGE, {
						headers: { "Content-Type": "text/html; charset=utf-8" },
					})
				),
				cache.add("/assets/sales_one/pwa/icon-192.png?v=3").catch(() => {}),
			])
		)
	);
});

self.addEventListener("activate", (event) => {
	event.waitUntil(
		caches
			.keys()
			.then((keys) => {
				// keep this version's cache and the one before it (a tab may still run the old code)
				const older = keys.filter((k) => k.startsWith("sales-one-") && k !== CACHE);
				return Promise.all(older.slice(0, -1).map((k) => caches.delete(k)));
			})
			.then(() => self.clients.claim())
	);
});

self.addEventListener("fetch", (event) => {
	const request = event.request;
	if (request.method !== "GET") return;
	const url = new URL(request.url);
	if (url.origin !== self.location.origin) return;
	if (request.mode === "navigate") {
		if (!url.pathname.startsWith("/sales")) return;
		event.respondWith(fetch(request).catch(() => caches.match(OFFLINE)));
		return;
	}
	if (!KEEP.some((prefix) => url.pathname.startsWith(prefix))) return;
	event.respondWith(
		caches.open(CACHE).then(async (cache) => {
			const hit = await caches.match(request);
			if (hit) return hit;
			const response = await fetch(request);
			if (response.ok) cache.put(request, response.clone());
			return response;
		})
	);
});
