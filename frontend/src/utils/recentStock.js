// The colour rows a Sales Person opened last on the Stock page, kept on this device: [fabric, colour].
const KEY = "sales_one_recent_stock";
const MAX = 6;

export function recentStock() {
	try {
		const pairs = JSON.parse(localStorage.getItem(KEY) || "[]");
		return Array.isArray(pairs) ? pairs.filter((p) => Array.isArray(p) && p.length === 2) : [];
	} catch {
		return [];
	}
}

export function rememberStock(fabric, colour) {
	const rest = recentStock().filter((p) => p[0] !== fabric || p[1] !== colour);
	try {
		localStorage.setItem(KEY, JSON.stringify([[fabric, colour], ...rest].slice(0, MAX)));
	} catch {
		// private mode or a full store: the list just isn't kept
	}
}
