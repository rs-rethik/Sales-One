// App lock: with it on, Sales One opens behind a lock screen, and locks again when it comes back from
// the background after the chosen time. The phone's fingerprint or face unlocks it (AppLock.vue), and
// the server checks that answer. The choice is this phone's, for the user who made it.
import { reactive } from "vue";
import { boot, isGuest } from "@/boot";

const KEY = "sales-one.app-lock"; // { user, after }: after how many seconds away it locks
// When this tab last left the page unlocked (a refresh, the login): no lock if it's back soon. Kept
// for the tab only, so closing the app and opening it again still locks.
const LEFT = "sales-one.left-unlocked";
const RELOAD_GRACE = 15000; // ms a reload may take, also with "Immediately"

export const LOCK_AFTER = [
	{ value: 0, label: "Immediately" },
	{ value: 60, label: "After 1 minute" },
	{ value: 1800, label: "After 30 minutes" },
];
export const DEFAULT_AFTER = 60;

function saved() {
	try {
		const settings = JSON.parse(localStorage.getItem(KEY) || "null");
		return settings?.user === boot.user ? settings : null;
	} catch {
		return null;
	}
}

export const appLock = reactive({ settings: saved(), locked: false });

export function startAppLock() {
	appLock.locked =
		Boolean(appLock.settings) && !isGuest() && Boolean(boot.can_use) && !backSoon();
	document.addEventListener("visibilitychange", onVisibility);
	window.addEventListener("pagehide", noteLeaving);
}

function backSoon() {
	const left = Number(sessionStorage.getItem(LEFT)) || 0;
	sessionStorage.removeItem(LEFT);
	const away = Date.now() - left;
	const allowed = Math.max((appLock.settings?.after || 0) * 1000, RELOAD_GRACE);
	return left > 0 && away >= 0 && away < allowed;
}

// a locked screen that is refreshed stays locked: only an unlocked page notes it left
function noteLeaving() {
	if (!appLock.locked) sessionStorage.setItem(LEFT, String(Date.now()));
}

export function turnOnAppLock(after = DEFAULT_AFTER) {
	appLock.settings = { user: boot.user, after };
	localStorage.setItem(KEY, JSON.stringify(appLock.settings));
}

export function turnOffAppLock() {
	appLock.settings = null;
	localStorage.removeItem(KEY);
}

// logged in a moment ago: no lock on the first load after it
export const markJustLoggedIn = () => sessionStorage.setItem(LEFT, String(Date.now()));

let hiddenAt = 0;
function onVisibility() {
	if (!appLock.settings || appLock.locked) return;
	if (document.hidden) {
		hiddenAt = Date.now();
		return;
	}
	if (hiddenAt && Date.now() - hiddenAt >= appLock.settings.after * 1000) appLock.locked = true;
	hiddenAt = 0;
}
