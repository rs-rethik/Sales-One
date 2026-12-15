import { reactive } from "vue";
import { get } from "@/utils/api";

// The choices the lead form offers, read once per visit.
export const formOptions = reactive({
	loaded: false,
	sources: [],
	// Scan visiting card: on where Sales One Settings has the AI key
	can_read_cards: false,
	// the State and City lists (sales_one/places.py)
	places: { states: [], cities: {}, home_state: "" },
	// the current event, for a lead met at an exhibition
	event: null,
});

export async function loadFormOptions() {
	if (formOptions.loaded) return;
	Object.assign(formOptions, await get("sales_one.api.create.get_options"), { loaded: true });
}
