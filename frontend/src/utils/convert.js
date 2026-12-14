// Making a lead a deal: through the customer wizard when it's on, else CRM's own conversion. The lead
// then gets the status picked, if any: a Won status such as "Converted to Deal" is reached this way.
import { boot } from "@/boot";
import { post } from "@/utils/api";
import { toast } from "@/utils/toast";

export async function convertLead(router, name, status = "") {
	if (boot.customer_wizard)
		return router.push({
			name: "ConvertLead",
			params: { name },
			query: status ? { status } : {},
		});
	const deal = await post("sales_one.api.pipeline.convert_lead", {
		name,
		status: status || undefined,
	});
	toast.success(`Converted to ${deal.name}`);
	markConverted(deal.name);
	return router.push({ name: "Deal", params: { name: deal.name } });
}

// A deal just made from a lead asks for its next follow-up when the lead had none to carry over
// (Record.vue). The mark is read once, so a reload or Back doesn't ask again.
const CONVERTED_KEY = "sales_one_converted";

export function markConverted(deal) {
	sessionStorage.setItem(CONVERTED_KEY, deal);
}

export function takeConverted(deal) {
	const marked = sessionStorage.getItem(CONVERTED_KEY) === deal;
	if (marked) sessionStorage.removeItem(CONVERTED_KEY);
	return marked;
}

// A Won status on a lead not yet made a deal: picking it makes the deal
export const convertsLead = (doctype, stageType, hasDeal) =>
	doctype === "CRM Lead" && stageType === "Won" && !hasDeal;
