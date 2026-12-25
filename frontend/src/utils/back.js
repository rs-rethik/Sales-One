// The phone's Back button, as in WhatsApp:
// - a sheet, menu or search that is open closes, and the page under it stays;
// - an opened chat or record goes back to the list it came from;
// - on a tab (Home, Deals, Chat, Stock) Back leaves the app: tabs don't pile up as pages.
//
// An open overlay adds a history entry with the same address, so Back has something to take away.
// This file is imported before the router, so its popstate listener runs first and hides these
// entries from the router: for the router the page never changed.
import { onBeforeUnmount, watch } from "vue";

const START_KEY = "sales_one_history_start";
// open overlays, the last opened on top: { close, pushed } (pushed: its history entry is there)
const stack = [];
// Back steps the app takes itself (an overlay closed by a button), still to arrive
let own = 0;
let settled = null;
let settle = null;

window.addEventListener("popstate", (event) => {
	if (own) {
		own -= 1;
		event.stopImmediatePropagation();
		if (!own) settle?.();
		return;
	}
	if (!stack.some((entry) => entry.pushed)) return;
	// the phone's Back: the top overlay closes, the page under it doesn't move
	event.stopImmediatePropagation();
	const at = stack.findLastIndex((entry) => entry.pushed);
	stack.splice(at, 1)[0].close();
});

// useBackClose(isOpen, close): while isOpen is true, the phone's Back calls close() instead of
// leaving the page. Closing it any other way takes its history entry away again.
export function useBackClose(isOpen, close) {
	let entry = null;
	const add = async () => {
		const mine = { close: () => ((entry = null), close()), pushed: false };
		entry = mine;
		stack.push(mine);
		// an overlay that just closed is still taking its entry away: add this one after that
		if (own) await settled;
		if (!stack.includes(mine)) return;
		mine.pushed = true;
		window.history.pushState({ ...window.history.state, overlay: true }, "");
	};
	const drop = () => {
		const mine = entry;
		entry = null;
		const at = stack.indexOf(mine);
		if (at < 0) return;
		stack.splice(at, 1);
		if (mine.pushed) stepBack(1);
	};
	watch(
		isOpen,
		(open) => {
			if (open && !entry) add();
			else if (!open && entry) drop();
		},
		{ immediate: true }
	);
	onBeforeUnmount(() => entry && drop());
}

function stepBack(steps) {
	if (!own) settled = new Promise((resolve) => (settle = resolve));
	own += steps;
	window.history.go(-steps);
}

// Before the router changes the page: close what is open and wait until its history entries are
// gone, so the new page is added after them and not lost to a Back still on its way.
export async function settleOverlays() {
	if (stack.length) {
		const open = stack.splice(0);
		open.reverse().forEach((entry) => entry.close());
		const pushed = open.filter((entry) => entry.pushed).length;
		if (pushed) stepBack(pushed);
	}
	if (own) await settled;
}

// The first history entry of the app in this tab. Tabs go back to it, so Back on a tab leaves.
export function rememberStart(position) {
	if (sessionStorage.getItem(START_KEY) === null)
		sessionStorage.setItem(START_KEY, String(position ?? 0));
}

export function forgetStart() {
	sessionStorage.removeItem(START_KEY);
}

// Open a tab as WhatsApp does: back to the app's first entry, then that entry becomes the tab.
export async function openTab(router, name) {
	const start = Number(sessionStorage.getItem(START_KEY) ?? 0);
	const steps = (window.history.state?.position ?? 0) - start;
	if (steps > 0) {
		await new Promise((resolve) => {
			const stop = router.afterEach(() => {
				stop();
				resolve();
			});
			router.go(-steps);
		});
	}
	if (router.currentRoute.value.name !== name) await router.replace({ name });
}

// A screen's own back arrow: back to where the user came from, or else to the list it belongs to,
// without adding a page the phone's Back would then return to.
export function goBack(router, fallback) {
	if (window.history.state?.back) router.back();
	else router.replace(fallback);
}
