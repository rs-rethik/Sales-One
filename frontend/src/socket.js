import { boot } from "@/boot";

// Frappe's socket.io. Jarvis sends "jarvis:event" for each step of a reply it writes; Ask AI on Stock
// shows the reply as it grows.
const jarvisListeners = new Set();
let started = false;

export async function startSocket() {
	if (started || !boot.has_jarvis) return;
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
	socket.on("jarvis:event", (data) => jarvisListeners.forEach((fn) => fn(data || {})));
}

export function onJarvisEvent(fn) {
	jarvisListeners.add(fn);
	return () => jarvisListeners.delete(fn);
}
