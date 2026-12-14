import { reactive } from "vue";
import { get } from "@/utils/api";

// The choices the create forms offer (lead sources, expense types), read once per visit.
export const formOptions = reactive({
	loaded: false,
	sources: [],
	expense_types: [],
	has_employee: false,
	// the lead form's Scan visiting card: on where Sales One Settings has the AI key
	can_read_cards: false,
	// the lead form's State and City lists (sales_one/places.py)
	places: { states: [], cities: {}, home_state: "" },
	// the deal form's Existing customer: where the deal can keep one (sales_one/deal_form.py)
	can_pick_customer: false,
});

export async function loadFormOptions() {
	if (formOptions.loaded) return;
	Object.assign(formOptions, await get("sales_one.api.create.get_options"), { loaded: true });
}
