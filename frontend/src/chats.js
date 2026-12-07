import { reactive } from "vue";
import { boot } from "@/boot";
import { onChatUpdate, startSocket } from "@/socket";
import { ui } from "@/ui";
import { get, post } from "@/utils/api";

// The Chat screen's state, kept for the whole visit: the list loads when the app opens, so the
// Chat tab shows it at once, and a chat opened before shows its messages at once.
export const chats = reactive({
	rows: [],
	total: 0,
	counts: { all: 0, unread: 0, tags: {} },
	inboxes: [],
	filter: { number: "", tag: "", unread: false },
	loading: false,
	loaded: false,
	error: "",
	// the chat on screen: its new messages are read as they come
	open: "",
});

// chat name -> { messages, has_more }: what each opened chat showed last
export const threads = reactive({});

let started = false;
let request = 0;

export function startChats() {
	if (started || !boot.has_inbox) return;
	started = true;
	startSocket();
	onChatUpdate(({ chat }) => (chat ? refreshChat(chat) : reloadAll()));
	get("sales_one.api.chat.get_inboxes")
		.then((rows) => (chats.inboxes = rows))
		.catch(() => {});
	reloadAll();
}

export function reloadAll() {
	return Promise.all([loadChats(), loadCounts()]);
}

export async function loadChats({ more = false } = {}) {
	const id = ++request;
	chats.loading = true;
	chats.error = "";
	try {
		const result = await get("sales_one.api.chat.get_chats", {
			...listFilter(),
			start: more ? chats.rows.length : 0,
		});
		// a newer filter was picked meanwhile: its answer wins
		if (id !== request) return;
		chats.rows = more ? [...chats.rows, ...result.chats] : result.chats;
		chats.total = result.total;
		chats.loaded = true;
	} catch (e) {
		if (id === request)
			chats.error = "Chats couldn't be loaded. Check your connection and try again.";
	} finally {
		if (id === request) chats.loading = false;
	}
}

export async function loadCounts() {
	const counts = await get("sales_one.api.chat.get_counts", {
		number: chats.filter.number || undefined,
	}).catch(() => null);
	if (counts) chats.counts = counts;
	if (counts && !chats.filter.number) ui.counts.unread = counts.unread;
}

export function setFilter(values) {
	Object.assign(chats.filter, values);
	loadChats();
	if ("number" in values) loadCounts();
}

// One chat changed: show its new state in place, newest first, and refresh an open thread.
export async function refreshChat(name) {
	if (threads[name]) loadThread(name);
	if (name === chats.open) await seen(name);
	const row = await get("sales_one.api.chat.get_chat", { chat: name }).catch(() => null);
	loadCounts();
	if (!row) return;
	const at = chats.rows.findIndex((r) => r.name === name);
	const old = at >= 0 ? chats.rows[at] : null;
	if (at >= 0) chats.rows.splice(at, 1);
	if (old || matchesFilter(row)) chats.rows.unshift(row);
}

export async function loadThread(name, { older = false } = {}) {
	const current = threads[name];
	const before = older && current?.messages[0]?.message_timestamp;
	const page = await get("periskope_connector.api.inbox.get_messages", {
		chat: name,
		before: before || undefined,
	});
	threads[name] = {
		messages: older ? [...page.messages, ...current.messages] : page.messages,
		has_more: page.has_more,
	};
	return threads[name];
}

// The chat is on screen: its messages are read, for the server and in the list.
export async function seen(name) {
	await post("periskope_connector.api.inbox.mark_seen", { chat: name }).catch(() => {});
	const row = chats.rows.find((r) => r.name === name);
	if (row && row.unread) {
		row.unread = false;
		row.unread_count = 0;
		loadCounts();
	}
}

function listFilter() {
	const { number, tag, unread } = chats.filter;
	return { number: number || undefined, tag: tag || undefined, unread: unread ? 1 : undefined };
}

// A chat new to the list: only when it is one the list's filter shows (a tag waits for a reload).
function matchesFilter(row) {
	const { number, tag, unread } = chats.filter;
	if (tag) return false;
	if (number && row.whatsapp_number !== number) return false;
	if (unread && !row.unread) return false;
	return ["Open", "Pending"].includes(row.status);
}
