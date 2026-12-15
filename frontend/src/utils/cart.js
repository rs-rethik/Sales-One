// The lead form's product cart (CaptureProducts.vue): lines are added, changed and taken off the
// same way from the catalogue and from a scanned label.
import { get } from "@/utils/api";

async function searchItems(text) {
	return (await get("sales_one.api.stock.search_items", { text })).rows;
}

// A new cart line for a catalogue or search row. It starts at one, like a shop's, with the list
// rate (before tax) when there is one.
export function cartLine(row) {
	return {
		item_code: row.name,
		item_name: row.item_name || row.name,
		uom: row.stock_uom,
		available: row.available,
		image: row.image || "",
		qty: 1,
		rate: row.rate != null ? Number(row.rate) : null,
	};
}

// The row for a scanned label, which carries the ERPNext item code; null when none matches.
export async function scannedRow(code) {
	const rows = await searchItems(code).catch(() => []);
	return rows.find((r) => r.name === code) || (rows.length === 1 ? rows[0] : null);
}

export function setLine(lines, code, field, value) {
	const line = lines.find((row) => row.item_code === code);
	if (line) line[field] = value;
}

export const withoutCode = (lines, code) => lines.filter((line) => line.item_code !== code);
