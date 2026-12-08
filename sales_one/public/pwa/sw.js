// Sales One's service worker, served at /sales/sw.js (pwa.py) so it controls /sales/. It makes the
// app installable and quick to start: the built files (hashed, so they never change) are kept after
// the first use, pages always come from the server, and an offline page shows when there is no
// network. API data is never cached: it comes live from the server.
//
// It also shows the phone notifications the server sends (sales_one/push.py), with the app closed
// and the screen off, and opens the right lead or deal when one is tapped.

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
<h1>You're offline</h1><p>Sales One needs the internet to show your day. It will be back as soon as you're online.</p>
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

// ---- phone notifications ----

// the app's first page, inside the installed app's area (the server redirects /sales/ to /sales);
// a user without chats or email goes on from it to Today (router.js)
const HOME = "/sales/chat";
const ICON = "/assets/sales_one/pwa/icon-192.png?v=3";
const BADGE = "/assets/sales_one/pwa/badge-96.png?v=2";
// kept by the page (notifications.js) so "Mark as read" can call the server
const STATE_CACHE = "salesone-state";
// iOS ends a subscription whose notifications don't show, so there every one shows
const APPLE =
	/iPhone|iPad|iPod|Macintosh/.test(self.navigator.userAgent) &&
	!/Chrome|Firefox|Edg/.test(self.navigator.userAgent);

async function appWindows() {
	const windows = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
	return windows.filter((client) => new URL(client.url).pathname.startsWith("/sales"));
}

async function onPush(data) {
	const windows = await appWindows();
	// The app is open in front of the user: it shows its own pill, and the phone stays quiet.
	const inFront = windows.some((client) => client.visibilityState === "visible");
	const shown = !inFront || APPLE;
	windows.forEach((client) => client.postMessage({ type: "sales-one-push", shown }));
	if (!shown) return;
	const options = {
		body: data.body || "",
		icon: ICON,
		badge: BADGE,
		data: { url: data.url || HOME, id: data.id || "" },
	};
	if (data.tag) {
		// one notification per lead, deal or burst: a newer one takes the place of the older
		options.tag = data.tag;
		options.renotify = Boolean(data.renotify);
	}
	if (data.id) {
		options.actions = [
			{ action: "open", title: "Open" },
			{ action: "read", title: "Mark as read" },
		];
	}
	await self.registration.showNotification(data.title, options);
}

self.addEventListener("push", (event) => {
	let data = {};
	try {
		data = event.data ? event.data.json() : {};
	} catch {
		return;
	}
	if (data.title) event.waitUntil(onPush(data));
});

async function openApp(url) {
	// only the app's own pages: the address came in a notification
	const target = String(url).startsWith("/sales/") ? url : HOME;
	const [open] = await appWindows();
	if (!open) return self.clients.openWindow(target);
	await open.focus();
	open.postMessage({ type: "sales-one-open", url: target });
}

async function markRead(id) {
	const cache = await caches.open(STATE_CACHE);
	const kept = await cache.match("/sales/__token");
	if (!kept || !id) return;
	await fetch("/api/method/sales_one.api.notifications.mark_read", {
		method: "POST",
		credentials: "same-origin",
		headers: { "Content-Type": "application/json", "X-Frappe-CSRF-Token": await kept.text() },
		body: JSON.stringify({ name: id }),
	}).catch(() => {});
}

self.addEventListener("notificationclick", (event) => {
	const { url, id } = event.notification.data || {};
	event.notification.close();
	event.waitUntil(event.action === "read" ? markRead(id) : openApp(url || HOME));
});

// The browser replaced this device's subscription: the app registers the new one when it next opens.
self.addEventListener("pushsubscriptionchange", (event) => {
	event.waitUntil(
		appWindows().then((windows) =>
			windows.forEach((client) =>
				client.postMessage({ type: "sales-one-push", shown: true })
			)
		)
	);
});
