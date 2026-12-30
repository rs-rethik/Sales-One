// The quick New deal form (sales_one/deal_capture.py): its fixed choices and small sums.
import dayjs from "dayjs";
import { ref } from "vue";
import { quantity, rupees } from "@/utils/format";
import { isMadeToOrder } from "@/utils/stockRequest";

// one set of quantity chips for every fabric (kg only); the card shows the first three
export const QTY_CHIPS = [100, 300, 500, 1000];
export const ROLES = ["Owner", "Purchase", "Merchandiser", "Accounts", "Other"];
// the first sources shown as chips; "More…" shows the rest
export const SOURCE_CHIPS = 7;

const WEIGHT_UNITS = ["kg", "kgs"];
export const isWeight = (uom) => WEIGHT_UNITS.includes(String(uom || "").toLowerCase());
export const unitLabel = (uom) => (isWeight(uom) ? "kg" : uom || "");

// "Today", "Tomorrow", "In 3 days", "Next week", then a picked date
export function dueChoices(now = dayjs()) {
	return [
		{ label: "Today", date: now.format("YYYY-MM-DD") },
		{ label: "Tomorrow", date: now.add(1, "day").format("YYYY-MM-DD") },
		{ label: "In 3 days", date: now.add(3, "day").format("YYYY-MM-DD") },
		{ label: "Next week", date: now.add(7, "day").format("YYYY-MM-DD") },
	];
}

export const lineAmount = (line) => (Number(line.qty) || 0) * (Number(line.rate) || 0);

// How a line is supplied: 300 kg or more is made to order; above the stock, a warning only
// (the owner's rule, 18 Dec 2026: saved as ready stock)
export function supply(line) {
	const qty = Number(line.qty) || 0;
	const available = Number(line.available) || 0;
	if (isMadeToOrder(qty, line.uom)) return { kind: "mto", available };
	if (qty > available) return { kind: "short", available };
	return { kind: "stock", available };
}

// the stock badge of a line, and the note under its rate
export function stockBadge(line) {
	const { kind, available } = supply(line);
	const amount = quantity(available, unitLabel(line.uom));
	if (kind === "mto") return { text: "MTO", tone: "bg-surface-blue-2 text-ink-blue-8" };
	if (!(available > 0)) return { text: "Out of stock", tone: "bg-surface-red-2 text-ink-red-8" };
	if (kind === "short")
		return { text: `Only ${amount}`, tone: "bg-surface-amber-2 text-ink-amber-8" };
	return { text: `In stock · ${amount}`, tone: "bg-surface-green-2 text-ink-green-8" };
}

export function rateHint(line) {
	const billed = line.last_billed;
	if (line.rate == null) return "Type the rate";
	if (billed) return `Last billed ${rupees(billed.rate)} · ${shortDate(billed.date)}`;
	if (line.list_rate && Number(line.rate) === Number(line.list_rate)) return "Price list rate";
	return "Typed by you";
}

// "12 Nov": the day a rate was last billed or a fabric last bought
export const shortDate = (value) => (value ? dayjs(value).format("D MMM") : "");

// the saved deal, handed from the form to the Deal saved page
export const lastSaved = ref(null);

// Save & quote: a new customer is set up with the wizard first, which then opens the quotation
export function quoteRoute(result) {
	if (result.customer)
		return {
			name: "NewQuotation",
			query: { doctype: "CRM Deal", name: result.name, title: result.customer_name },
		};
	return {
		name: "DealCustomer",
		params: { name: result.name },
		query: { next: "quote", title: result.customer_name },
	};
}
