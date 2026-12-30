import { quantity } from "@/utils/format";

// ERPNext document states in plain words: "Sent to customer", not "Submitted".
const WORDS = {
	Draft: "Draft",
	Open: "Sent to customer",
	Replied: "Customer replied",
	"Partially Ordered": "Partly ordered",
	Ordered: "Ordered",
	Lost: "Lost",
	Expired: "Expired",
	Cancelled: "Cancelled",
	"To Deliver and Bill": "To deliver",
	"To Deliver": "To deliver",
	"To Bill": "Delivered, to bill",
	"On Hold": "On hold",
	Completed: "Done",
	Closed: "Closed",
};

const TONES = {
	Draft: "amber",
	"On Hold": "amber",
	Ordered: "green",
	Completed: "green",
	Lost: "red",
	Expired: "red",
	Cancelled: "red",
	Closed: "gray",
	Paid: "green",
	Overdue: "red",
};

export function docState(doc) {
	// a sales order's step in its workflow: "Awaiting Files" (sales_one/order_flow.py)
	if (doc.flow_state) return doc.flow_state;
	if (doc.docstatus === 0) return "Draft";
	return WORDS[doc.status] || doc.status || "";
}

// The state as a coloured badge (StatusBadge); still under way is blue.
export function docBadge(doc) {
	return {
		text: docState(doc),
		tone: doc.flow_state
			? "amber"
			: TONES[doc.docstatus === 0 ? "Draft" : doc.status] || "blue",
	};
}

const INVOICE_KINDS = { delivery: "Invoice", return: "Goods returned", price: "Price correction" };
export const invoiceKind = (invoice) => INVOICE_KINDS[invoice.kind];

// "260.3 Kgs, 40 Pcs" from [{qty, uom}]
export const quantities = (units) => units.map((unit) => quantity(unit.qty, unit.uom)).join(", ");
