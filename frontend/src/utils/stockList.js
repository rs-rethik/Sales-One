// "Your stock list": the colour rows a Sales Person ticked on the Stock page to send to a customer.
// It stays across searches and tabs, on this device, until it is sent or cleared.
import { reactive } from "vue";

const KEY = "sales_one_stock_list";
export const MAX_LINES = 40;

function kept() {
	try {
		const lines = JSON.parse(localStorage.getItem(KEY) || "[]");
		return Array.isArray(lines) ? lines.filter((line) => line?.fabric) : [];
	} catch {
		return [];
	}
}

// ticking: a tap on a row ticks it, where it otherwise opens the row
export const stockList = reactive({ lines: kept(), ticking: false });

const same = (line, fabric, colour) =>
	line.fabric === fabric && (line.colour || "") === (colour || "");

function keep() {
	try {
		localStorage.setItem(KEY, JSON.stringify(stockList.lines));
	} catch {
		// private mode or a full store: the list lasts as long as the page
	}
}

export function inStockList(fabric, colour) {
	return stockList.lines.some((line) => same(line, fabric, colour));
}

// Tick the line, or take the tick off. Returns false when the list is full.
export function toggleStockLine({ fabric, colour, uom, hex }) {
	if (inStockList(fabric, colour)) return removeStockLine(fabric, colour);
	if (stockList.lines.length >= MAX_LINES) return false;
	stockList.lines.push({ fabric, colour: colour || "", uom, hex: hex || null });
	keep();
	return true;
}

export function removeStockLine(fabric, colour) {
	stockList.lines = stockList.lines.filter((line) => !same(line, fabric, colour));
	keep();
	return true;
}

export function clearStockList() {
	stockList.lines = [];
	stockList.ticking = false;
	keep();
}

// [{ fabric, uom, rows }]: the lines by fabric, in the order the fabrics were first ticked
export function byFabric(rows) {
	const groups = [];
	for (const row of rows) {
		let group = groups.find((g) => g.fabric === row.fabric && g.uom === row.uom);
		if (!group) groups.push((group = { fabric: row.fabric, uom: row.uom, rows: [] }));
		group.rows.push(row);
	}
	return groups;
}
