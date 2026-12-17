// 300 kg and above of a colour is made to order, not sold from ready stock (the Stock brief's rule).
export const MTO_FROM_KG = 300;
const WEIGHT_UNITS = ["kg", "kgs"];

export function isMadeToOrder(amount, uom) {
	return WEIGHT_UNITS.includes(String(uom || "").toLowerCase()) && Number(amount) >= MTO_FROM_KG;
}

// The request form for one colour row: kind is "enquiry" or "mto".
export function requestRoute(kind, { fabric, colour }, wants = null) {
	const query = { fabric, colour: colour || "" };
	if (wants) query.quantity = String(wants);
	return { name: "StockRequest", params: { kind }, query };
}
