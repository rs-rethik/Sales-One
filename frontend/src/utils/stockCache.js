// The last stock figures this device read, kept for a weak signal: when a read fails, the page shows
// them again with the time they were read ("as of 12:04 PM").
const KEY = "sales_one_stock_cache";
const MAX = 15;

function all() {
	try {
		const entries = JSON.parse(localStorage.getItem(KEY) || "[]");
		return Array.isArray(entries) ? entries : [];
	} catch {
		return [];
	}
}

// name: "home", or the search text
export function keepStock(name, data) {
	const rest = all().filter((entry) => entry.name !== name);
	try {
		localStorage.setItem(
			KEY,
			JSON.stringify([{ name, at: Date.now(), data }, ...rest].slice(0, MAX))
		);
	} catch {
		// private mode or a full store: nothing is kept, and a failed read shows its error
	}
}

export function keptStock(name) {
	return all().find((entry) => entry.name === name) || null;
}
