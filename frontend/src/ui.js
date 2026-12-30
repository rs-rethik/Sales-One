import { reactive } from "vue";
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
	counts: { deals: 0, leads: 0, tasks: 0, approvals: 0, unread: 0, mail: 0 },
	// a new WhatsApp chat or email being written (NewChatSheet, NewMailSheet):
	// { kind: "whatsapp" | "email", phone, email, record: { doctype, name, title } }
	compose: null,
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

// Start a new chat or email, filled in for the lead or deal it is about, if any; a WhatsApp chat can
// start with a drafted message, and an email with a drafted subject and message.
export function openCompose(
	kind,
	{ phone = "", email = "", record = null, text = "", subject = "" } = {}
) {
	ui.compose = { kind, phone, email, record, text, subject };
}

export function openNew(context = null) {
	ui.newContext = context;
	ui.newOpen = true;
}

// The unread chats badge comes from the chat list (chats.js), which keeps it live.
export async function refreshCounts() {
	Object.assign(ui.counts, await get("sales_one.api.pipeline.get_counts"));
}
