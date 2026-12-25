// The quick New deal form (sales_one/deal_capture.py): its fixed choices and small sums.
import dayjs from "dayjs";
import { ref } from "vue";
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

// "Delivery wanted by": when the customer wants the goods. Optional; "This week" ends on Sunday.
export function deliveryChoices(now = dayjs()) {
	return [
		{ label: "Immediate", date: now.format("YYYY-MM-DD") },
		{ label: "This week", date: now.add((7 - now.day()) % 7, "day").format("YYYY-MM-DD") },
		{ label: "2 weeks", date: now.add(14, "day").format("YYYY-MM-DD") },
		{ label: "This month", date: now.endOf("month").format("YYYY-MM-DD") },
	];
}

// "T 815 Maroon": a line's fabric and colour
export const fabricName = (row) => [row.fabric, row.colour].filter(Boolean).join(" ");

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
