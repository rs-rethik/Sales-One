import { computed } from "vue";
import { useRoute } from "vue-router";
import { ui } from "@/ui";

// The app's pages, for the laptop sidebar. The phone's bottom bar has the same two (BottomBar.vue).
export function useNavLinks() {
	const route = useRoute();
	const links = computed(() => [
		{
			label: "Leads and deals",
			icon: "kanban",
			to: { name: "Pipeline" },
			count: ui.counts.deals,
			match: ["Pipeline", "Deal", "Lead"],
		},
		{ label: "Stock", icon: "package", to: { name: "Stock" }, match: ["Stock"] },
	]);
	return { links, route };
}
