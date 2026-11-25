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

export function docState(doc) {
	if (doc.docstatus === 0) return "Draft";
	return WORDS[doc.status] || doc.status || "";
}
