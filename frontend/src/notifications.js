import { reactive, shallowRef } from "vue";
import { dynaura } from "dynaura/vue";
import { get, post } from "@/utils/api";

// The app's notifications: the unread count on the bell, the pill that drops from the top when
// something arrives while the app is open, and this device's phone notifications (Web Push).
export const notes = reactive({
	ready: false,
	unread: 0,
	settings: {},
	// whether the site can send to phones at all (the server has the push library)
	canPush: false,
	// this device: "on", "off", "blocked" (the browser refuses), "install" (iPhone, not installed
	// yet) or "unsupported"
	device: "off",
});

// The browser's offer to install the app (Android and desktop Chrome), kept until Settings uses it.
export const installPrompt = shallowRef(null);
window.addEventListener("beforeinstallprompt", (event) => {
	event.preventDefault();
	installPrompt.value = event;
});

const API = "sales_one.api.notifications";
const POLL_MS = 60000;
// kept apart from the app's file cache, which each release clears
const STATE_CACHE = "salesone-state";
const seen = new Set();
let navigate = () => {};
let timer = null;

export function platform() {
	const agent = navigator.userAgent;
	// an iPad says it is a Mac, but a Mac has no touch screen
	if (
		/iPhone|iPad|iPod/.test(agent) ||
		(/Macintosh/.test(agent) && navigator.maxTouchPoints > 1)
	)
		return "iPhone";
	return /Android/.test(agent) ? "Android" : "Computer";
}

export function isInstalled() {
	return (
		window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true
	);
}

const pushSupported = () =>
	"serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

async function subscription() {
	if (!pushSupported()) return null;
	const registration = await navigator.serviceWorker.getRegistration("/sales/");
	return registration ? registration.pushManager.getSubscription() : null;
}

async function readDevice() {
	if (!notes.canPush) return "unsupported";
	// an iPhone gets notifications only in the app added to its home screen
	if (platform() === "iPhone" && !isInstalled()) return "install";
	if (!pushSupported()) return "unsupported";
	if (Notification.permission === "denied") return "blocked";
	return (await subscription()) ? "on" : "off";
}

// ---- start, polling and the pill ----

export async function startNotifications(go) {
	navigate = go;
	navigator.serviceWorker?.addEventListener("message", onWorkerMessage);
	document.addEventListener("visibilitychange", () => {
		if (document.visibilityState === "visible") refresh();
	});
	rememberToken();
	await refresh({ quiet: true });
	notes.device = await readDevice();
	notes.ready = true;
	if (notes.device === "on" || (notes.device === "off" && wantsPhoneHere())) keepDevice();
	timer = setInterval(() => document.visibilityState === "visible" && refresh(), POLL_MS);
}

export function stopNotifications() {
	clearInterval(timer);
}

// Reads the unread notifications. New ones show as a pill unless `quiet` (the first load, or a
// notification the phone already showed).
export async function refresh({ quiet = false } = {}) {
	let state;
	try {
		state = await get(`${API}.get_state`);
	} catch {
		return; // offline, or signed out: the next round tries again
	}
	notes.unread = state.unread;
	notes.settings = state.settings;
	notes.canPush = state.can_push;
	// a message notification counts up under the same name: its count is part of what was seen
	const key = (row) => `${row.name}:${row.times}`;
	const fresh = state.newest.filter((row) => !seen.has(key(row)));
	state.newest.forEach((row) => seen.add(key(row)));
	if (!quiet && fresh.length) showPill(fresh);
}

function showPill(rows) {
	if (rows.length > 1) {
		dynaura.info({
			id: "notifications",
			title: `${rows.length} new notifications`,
			avatar: rows.map((row) => ({ name: row.customer })),
			duration: 6000,
			button: { title: "See them", onClick: () => navigate("/notifications") },
			onClick: () => navigate("/notifications"),
		});
		return;
	}
	const [row] = rows;
	const open = () => openNotification(row);
	dynaura.info({
		id: row.name,
		title: row.times > 1 ? `${row.times} new messages` : row.title,
		description: row.customer,
		avatar: { name: row.customer },
		duration: 6000,
		button: { title: "Open", onClick: open },
		onClick: open,
	});
}

export function openNotification(row) {
	markRead({ name: row.name });
	navigate(row.url.replace(/^\/sales/, ""));
}

export async function markRead(target = {}) {
	try {
		notes.unread = await post(`${API}.mark_read`, target);
	} catch {
		// the count corrects itself on the next refresh
	}
}

function onWorkerMessage(event) {
	const message = event.data || {};
	if (message.type === "sales-one-push") refresh({ quiet: Boolean(message.shown) });
	if (message.type === "sales-one-open") {
		refresh({ quiet: true });
		navigate(String(message.url || "/").replace(/^\/sales/, "") || "/");
	}
}

// The service worker marks a notification read from its own button: it needs the page's token.
async function rememberToken() {
	if (!("caches" in window) || !window.csrf_token) return;
	try {
		const cache = await caches.open(STATE_CACHE);
		await cache.put("/sales/__token", new Response(window.csrf_token));
	} catch {
		// private browsing: the button then only closes the notification
	}
}

// ---- this device's phone notifications ----

const wantsPhoneHere = () =>
	Boolean(notes.settings.phone_notifications) && Notification.permission === "granted";

function keyBytes(key) {
	const padded = key + "=".repeat((4 - (key.length % 4)) % 4);
	const raw = atob(padded.replace(/-/g, "+").replace(/_/g, "/"));
	return Uint8Array.from(raw, (char) => char.charCodeAt(0));
}

async function subscribeDevice() {
	const registration = await navigator.serviceWorker.ready;
	let found = await registration.pushManager.getSubscription();
	if (!found) {
		const key = await get(`${API}.get_push_key`);
		found = await registration.pushManager.subscribe({
			userVisibleOnly: true,
			applicationServerKey: keyBytes(key),
		});
	}
	const { endpoint, keys } = found.toJSON();
	await post(`${API}.register_device`, {
		endpoint,
		p256dh: keys.p256dh,
		auth: keys.auth,
		platform: platform(),
	});
}

// On every start: tells the server this device is still here, and subscribes it again when the
// browser dropped the subscription (it does after a long time unused, or a cleared site).
async function keepDevice() {
	try {
		await subscribeDevice();
		notes.device = "on";
	} catch {
		notes.device = await readDevice();
	}
}

// Turned on in Settings: the only place the browser's permission question is asked.
export async function turnOnPhone() {
	notes.device = await readDevice();
	if (["install", "unsupported", "blocked"].includes(notes.device)) return notes.device;
	const answer = await Notification.requestPermission();
	if (answer !== "granted") {
		notes.device = answer === "denied" ? "blocked" : "off";
		return notes.device;
	}
	await subscribeDevice();
	notes.settings = await post(`${API}.save_settings`, { phone_notifications: true });
	notes.device = "on";
	return "on";
}

export async function turnOffPhone() {
	await forgetDevice(true);
	notes.settings = { ...notes.settings, phone_notifications: 0 };
	notes.device = await readDevice();
}

// Logging out: this phone stops getting the user's notifications.
export async function forgetDevice(turnOff = false) {
	try {
		const found = await subscription();
		if (found) {
			await post(`${API}.unregister_device`, {
				endpoint: found.endpoint,
				turn_off: turnOff,
			});
			await found.unsubscribe();
		} else if (turnOff) {
			await post(`${API}.save_settings`, { phone_notifications: false });
		}
		if ("caches" in window) await caches.delete(STATE_CACHE);
	} catch {
		// logging out goes on: the server drops a device its push service says is gone
	}
}

export const saveChoice = async (key, value) => {
	notes.settings = await post(`${API}.save_settings`, { [key]: value });
};

export const sendTest = () => post(`${API}.send_test`);
