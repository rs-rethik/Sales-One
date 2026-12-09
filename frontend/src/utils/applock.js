// App lock: with it on, Sales One opens behind a lock screen, and locks again when it comes back from
// the background after the chosen time. The phone's fingerprint or face unlocks it (AppLock.vue), and
// the server checks that answer. The choice is this phone's, for the user who made it.
import { reactive } from "vue";
import { boot, isGuest } from "@/boot";

const KEY = "sales-one.app-lock"; // { user, after }: after how many seconds away it locks
const JUST_IN = "sales-one.just-in"; // logged in a moment ago: no lock on this first load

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
	const justIn = sessionStorage.getItem(JUST_IN) === "1";
	sessionStorage.removeItem(JUST_IN);
	appLock.locked = Boolean(appLock.settings) && !isGuest() && Boolean(boot.can_use) && !justIn;
	document.addEventListener("visibilitychange", onVisibility);
}

export function turnOnAppLock(after = DEFAULT_AFTER) {
	appLock.settings = { user: boot.user, after };
	localStorage.setItem(KEY, JSON.stringify(appLock.settings));
}

export function turnOffAppLock() {
	appLock.settings = null;
	localStorage.removeItem(KEY);
}

export const markJustLoggedIn = () => sessionStorage.setItem(JUST_IN, "1");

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
