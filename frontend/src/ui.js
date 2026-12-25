import { reactive } from "vue";
import { get } from "@/utils/api";

// App-wide UI state: the ＋ sheet and the menu badges.
export const ui = reactive({
	newOpen: false,
	// the record the ＋ sheet was opened from ({ doctype, name, title }), passed on to the form
	newContext: null,
	counts: { deals: 0, leads: 0 },
	// a photo shown full screen to zoom into (PhotoViewer): { src, alt }
	photo: null,
	// main pages showing their title in the top bar (PageBody); the brand steps aside meanwhile
	barTitles: 0,
	// screens showing what they had last while they read it again (utils/kept.js, RefreshLine)
	refreshing: 0,
});

export function showPhoto(src, alt = "") {
	if (src) ui.photo = { src, alt };
}

// Hand a drafted message to WhatsApp, or to the phone's mail app: the Sales Person picks who gets it.
export function openCompose(kind, { text = "", subject = "" } = {}) {
	if (kind === "email") {
		window.location.href = `mailto:?subject=${encodeURIComponent(
			subject
		)}&body=${encodeURIComponent(text)}`;
		return;
	}
	window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank", "noopener");
}

export function openNew(context = null) {
	ui.newContext = context;
	ui.newOpen = true;
}

export async function refreshCounts() {
	Object.assign(ui.counts, await get("sales_one.api.pipeline.get_counts"));
}
