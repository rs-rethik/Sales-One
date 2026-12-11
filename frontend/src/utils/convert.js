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
	return router.push({ name: "Deal", params: { name: deal.name } });
}

// A Won status on a lead not yet made a deal: picking it makes the deal
export const convertsLead = (doctype, stageType, hasDeal) =>
	doctype === "CRM Lead" && stageType === "Won" && !hasDeal;
