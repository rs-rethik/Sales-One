// 300 kg and above of a colour is made to order, not sold from ready stock (the Stock brief's rule).
import { quantity } from "@/utils/format";
import { customerQuantity } from "@/utils/stockShare";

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

// Ask AI's first WhatsApp reply to a customer, from the answer card's numbers. The customer sees
// capped quantities, and a bulk order is never promised from ready stock or given a date: only the
// sales head gives that. The Sales Person edits the draft and sends it.
export function customerReply({ fabric, colour, uom, available, asked, verdict }) {
	const name = `${fabric} in ${colour || "this colour"}`;
	const wanted = quantity(asked, uom);
	if (isMadeToOrder(asked, uom))
		return `${name}, ${wanted}: orders of ${MTO_FROM_KG} kg and above are made to order. We will check and confirm the delivery date.`;
	if (verdict === "Out of stock" || !(Number(available) > 0))
		return `${name} is out of stock right now. We will let you know when it is back.`;
	if (verdict === "Short")
		return `${name}: ${customerQuantity(
			available,
			uom
		)} now, against your ${wanted}. We will check the balance and get back to you.`;
	return `${name}: ${customerQuantity(
		available,
		uom
	)}. Stock changes daily. Please confirm before ordering.`;
}
