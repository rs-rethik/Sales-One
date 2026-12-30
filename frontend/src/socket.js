import { boot } from "@/boot";

// Frappe's socket.io. Pranera Connect sends "periskope_inbox" with a chat's name when the chat
// changes (a message in or out, read, assigned). Listeners reload what they show. Jarvis sends
// "jarvis:event" for each step of a reply it writes; utils/jarvisChat.js shows the reply as it grows.
const listeners = new Set();
const mailListeners = new Set();
const jarvisListeners = new Set();
let started = false;

export async function startSocket() {
	if (started || !(boot.has_inbox || boot.has_mail || boot.has_jarvis || boot.has_report_ai))
		return;
	started = true;
	// on its own, so the first screen does not wait for it
	let io;
	try {
		({ io } = await import("socket.io-client"));
	} catch {
		// a weak signal: try again in a while
		started = false;
		setTimeout(startSocket, 10000);
		return;
	}
	// On a port (bench start) the socket server has its own port; behind nginx it is on the site's address.
	const { protocol, hostname, port } = window.location;
	const socketPort = port ? `:${boot.socketio_port || 9000}` : "";
	const socket = io(`${protocol}//${hostname}${socketPort}/${boot.site_name}`, {
		withCredentials: true,
		reconnectionDelayMax: 10000,
	});
	let dropped = false;
	socket.on("disconnect", () => (dropped = true));
	// updates sent while the socket was down were missed: reload everything shown
	socket.on("connect", () => {
		if (dropped) {
			listeners.forEach((fn) => fn({ chat: null }));
			mailListeners.forEach((fn) => fn({ thread: null }));
		}
		dropped = false;
	});
	socket.on("periskope_inbox", (data) => listeners.forEach((fn) => fn(data || {})));
	// Sales One's own event for email: a thread of one of the user's mailboxes changed
	socket.on("sales_one_mail", (data) => mailListeners.forEach((fn) => fn(data || {})));
	socket.on("jarvis:event", (data) => jarvisListeners.forEach((fn) => fn(data || {})));
}

export function onChatUpdate(fn) {
	listeners.add(fn);
	return () => listeners.delete(fn);
}

export function onMailUpdate(fn) {
	mailListeners.add(fn);
	return () => mailListeners.delete(fn);
}

export function onJarvisEvent(fn) {
	jarvisListeners.add(fn);
	return () => jarvisListeners.delete(fn);
}
