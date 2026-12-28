// What a screen showed last, kept in memory only: coming back to it shows that at once, while the
// latest is read again. Nothing is stored on the phone: closing the app empties it, and so does logging
// out (utils/session.js).
import { ref } from "vue";
import { ui } from "@/ui";
import { errorText } from "@/utils/api";
import { toast } from "@/utils/toast";

const MAX = 40;
// older than this, a screen waits for the server instead of showing old amounts
const MAX_AGE = 15 * 60 * 1000;
const entries = new Map();

function keep(key, data) {
	entries.delete(key);
	entries.set(key, { data, at: Date.now() });
	if (entries.size > MAX) entries.delete(entries.keys().next().value);
}

function kept(key) {
	const entry = entries.get(key);
	if (entry && Date.now() - entry.at < MAX_AGE) return entry.data;
	entries.delete(key);
	return null;
}

export function forgetKept() {
	entries.clear();
}

// one screen's data, just changed on another screen; "notes:" drops every list of that screen
export function dropKept(key) {
	if (!key.endsWith(":")) entries.delete(key);
	else [...entries.keys()].filter((k) => k.startsWith(key)).forEach((k) => entries.delete(k));
}

// The server says no (access taken away, signed out, record removed): what was kept must go too. Any
// other failure, such as a weak signal, leaves it on the screen.
const REFUSED = ["PermissionError", "DoesNotExistError", "AuthenticationError", "SessionExpired"];
const refused = (e) => REFUSED.includes(e?.exc_type) || [401, 403, 404].includes(e?.status);

// A screen's data. `name` says what is shown (a function where one screen has several lists), `read`
// asks the server for it.
export function useKept(name, read, failedText) {
	const nameNow = () => (typeof name === "function" ? name() : name);
	let shown = nameNow();
	const data = ref(kept(shown));
	const loading = ref(false);
	const error = ref("");
	let latest = 0;

	// true when the answer is on the screen; false when it failed or a later read took its place
	async function load() {
		const ticket = ++latest;
		const key = nameNow();
		const again = Boolean(data.value);
		loading.value = true;
		error.value = "";
		if (again) ui.refreshing++;
		try {
			const answer = await read();
			if (ticket !== latest) return false;
			data.value = answer;
			shown = key;
			keep(key, answer);
			return true;
		} catch (e) {
			if (refused(e)) entries.delete(key);
			if (ticket !== latest) return false;
			const text = errorText(e, failedText);
			// what is on the screen stays only when it answers the same question
			if (data.value && shown === key && !refused(e)) {
				toast.error(e?.messages?.length ? text : "Not updated. Check your connection.");
			} else {
				data.value = null;
				error.value = text;
			}
			return false;
		} finally {
			if (again) ui.refreshing--;
			if (ticket === latest) loading.value = false;
		}
	}

	// another list was picked: what was kept of it, or nothing, until `load` answers
	function show() {
		shown = nameNow();
		data.value = kept(shown);
	}

	// The user changed something on the screen: a read that began before must not undo it. Says whether
	// there was one, so the caller can read again once the change is saved.
	function dropRead() {
		if (!loading.value) return false;
		latest++;
		loading.value = false;
		return true;
	}

	return { data, loading, error, load, show, dropRead };
}
