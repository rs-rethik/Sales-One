export function initials(name) {
	const words = (name || "")
		.replace(/[^\p{L}\p{N}\s]/gu, " ")
		.trim()
		.split(/\s+/)
		.filter(Boolean);
	if (!words.length) return "?";
	return (words[0][0] + (words.length > 1 ? words[words.length - 1][0] : "")).toUpperCase();
}

// "₹1,24,500.50": the exact amount, for the lines and totals of a quotation or order.
export function exactMoney(value, currency = "INR") {
	return new Intl.NumberFormat("en-IN", {
		style: "currency",
		currency: currency || "INR",
		maximumFractionDigits: 2,
	}).format(Number(value) || 0);
}

const qtyFormat = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

// "1,250.5 Kgs": stock quantities with the item's unit.
export function quantity(value, uom = "") {
	const number = qtyFormat.format(Number(value) || 0);
	return uom ? `${number} ${uom}` : number;
}
