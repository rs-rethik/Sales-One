import { reactive } from "vue";
import { boot } from "@/boot";
import { onMailUpdate, startSocket } from "@/socket";
import { ui } from "@/ui";
import { get, post } from "@/utils/api";

// Email in the Chat tab, kept for the whole visit like the chats: the list loads when the app opens,
// and a thread opened before shows at once while it reloads.
export const mail = reactive({
	mailboxes: [],
	filter: { account: "", unread: false },
	rows: [],
	total: 0,
	unread: 0,
	// all the user's threads, for the All chip
	all: 0,
	loading: false,
	loaded: false,
	error: "",
	// the thread on screen: its new mail is read as it comes
	open: "",
});

// thread name -> what it showed last
export const mailThreads = reactive({});

let started = false;
let request = 0;

export function startMail() {
	if (started || !boot.has_mail) return;
	started = true;
	startSocket();
	onMailUpdate(({ thread }) => {
		reloadMail();
		if (thread && thread === mail.open)
			loadMailThread(thread).then(() => markThreadSeen(thread));
	});
	get("sales_one.api.mail.get_mailboxes")
		.then((rows) => (mail.mailboxes = rows))
		.catch(() => {});
	reloadMail();
}

export function reloadMail() {
	return Promise.all([loadMail(), loadMailCounts()]);
}

export async function loadMail({ more = false } = {}) {
	const id = ++request;
	mail.loading = true;
	mail.error = "";
	try {
		const result = await get("sales_one.api.mail.get_threads", {
			account: mail.filter.account || undefined,
			unread: mail.filter.unread ? 1 : 0,
			start: more ? mail.rows.length : 0,
		});
		if (id !== request) return;
		mail.rows = more ? [...mail.rows, ...result.threads] : result.threads;
		mail.total = result.total;
		mail.loaded = true;
	} catch {
		if (id === request)
			mail.error = "Email couldn't be loaded. Check your connection and try again.";
	} finally {
		if (id === request) mail.loading = false;
	}
}

export async function loadMailCounts() {
	const counts = await get("sales_one.api.mail.get_counts").catch(() => null);
	if (!counts) return;
	mail.unread = counts.unread;
	mail.all = counts.all;
	ui.counts.mail = counts.unread;
}

export function setMailFilter(values) {
	Object.assign(mail.filter, values);
	loadMail();
}

export async function loadMailThread(name) {
	const result = await get("sales_one.api.mail.get_thread", { thread: name });
	mailThreads[name] = result;
	return result;
}

export async function markThreadSeen(name) {
	const row = mail.rows.find((r) => r.thread === name);
	if (row && !row.unread) return;
	await post("sales_one.api.mail.mark_seen", { thread: name }).catch(() => {});
	if (row) row.unread = 0;
	loadMailCounts();
}
