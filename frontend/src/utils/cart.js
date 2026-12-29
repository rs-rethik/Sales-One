// The products of a lead or deal: Capture searches items itself; the lead and deal forms pick them in
// ProductPicker.vue.
import { get } from "@/utils/api";

export async function searchItems(text) {
	return (await get("sales_one.api.stock.search_items", { text })).rows;
}

// A new line on Capture, for a search row: it asks the quantity later.
export function cartLine(row) {
	return {
		item_code: row.name,
		item_name: row.item_name || row.name,
		commercial_name: row.commercial_name || "",
		description: row.description || "",
		uom: row.stock_uom,
		available: row.available,
		colour: "",
		qty: null,
		want: "Price",
		required_date: "",
	};
}

// A picked line said aloud, in labels: "MARS 200", "TRUE NAVY · Dia 68OW".
export const lineName = (line) => line.fabric || line.item_name;
export const lineDetail = (line) =>
	[line.colour, line.width && `Dia ${line.width}`].filter(Boolean).join(" · ");

// a deal's rate is above zero; a lead's only has to be given
export const hasRate = (line, deal) => (deal ? line.rate > 0 : line.rate != null);

// The row for a scanned label, which carries the ERPNext item code; null when none matches.
export async function scannedRow(code) {
	const rows = await searchItems(code).catch(() => []);
	return rows.find((r) => r.name === code) || (rows.length === 1 ? rows[0] : null);
}
