import { reactive } from "vue";
import { boot } from "@/boot";
import { get } from "@/utils/api";

// App-wide UI state: the ＋ sheet, search, the phone's menu, and the menu badges.
export const ui = reactive({
	newOpen: false,
	// the record the ＋ sheet was opened from ({ doctype, name, title }), passed on to the form
	newContext: null,
	searchOpen: false,
	// the phone's menu drawer (NavDrawer)
	menuOpen: false,
	// where the opening animation for Pranera Connect starts ({ x, y }), while it plays
	connecting: null,
	counts: { deals: 0, leads: 0, unread: 0 },
});

export function openNew(context = null) {
	ui.newContext = context;
	ui.newOpen = true;
}

export async function refreshCounts() {
	const [pipeline, inbox] = await Promise.allSettled([
		get("sales_one.api.pipeline.get_counts"),
		boot.has_inbox ? get("periskope_connector.api.inbox.counts") : Promise.resolve(null),
	]);
	if (pipeline.status === "fulfilled") Object.assign(ui.counts, pipeline.value);
	if (inbox.status === "fulfilled" && inbox.value) ui.counts.unread = inbox.value.unread || 0;
}
