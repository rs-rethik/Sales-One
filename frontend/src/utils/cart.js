// The product cart of a lead or deal: the lead form (CaptureProducts.vue) and the lead's own
// Products tab (Record.vue) add, change and take off lines the same way.
import { get } from "@/utils/api";

export async function searchItems(text) {
	return (await get("sales_one.api.stock.search_items", { text })).rows;
}

// A new cart line for a catalogue or search row. simple: the lead form's cart, which starts at
// one, like a shop's, with the list rate (before tax) when there is one; Capture asks both later.
export function cartLine(row, simple) {
	return {
		item_code: row.name,
		item_name: row.item_name || row.name,
		uom: row.stock_uom,
		available: row.available,
		image: row.image || "",
		colour: "",
		qty: simple ? 1 : null,
		rate: simple && row.rate != null ? Number(row.rate) : null,
		want: "Price",
		required_date: "",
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
