import { io } from "socket.io-client";
import { boot } from "@/boot";

// Frappe's socket.io. Pranera Connect sends "periskope_inbox" with a chat's name when the chat
// changes (a message in or out, read, assigned). Listeners reload what they show.
const listeners = new Set();
let socket = null;

export function startSocket() {
	if (socket || !boot.has_inbox) return;
	// On a port (bench start) the socket server has its own port; behind nginx it is on the site's address.
	const { protocol, hostname, port } = window.location;
	const socketPort = port ? `:${boot.socketio_port || 9000}` : "";
	socket = io(`${protocol}//${hostname}${socketPort}/${boot.site_name}`, {
		withCredentials: true,
		reconnectionDelayMax: 10000,
	});
	let dropped = false;
	socket.on("disconnect", () => (dropped = true));
	// updates sent while the socket was down were missed: reload everything shown
	socket.on("connect", () => {
		if (dropped) listeners.forEach((fn) => fn({ chat: null }));
		dropped = false;
	});
	socket.on("periskope_inbox", (data) => listeners.forEach((fn) => fn(data || {})));
}

export function onChatUpdate(fn) {
	listeners.add(fn);
	return () => listeners.delete(fn);
}
