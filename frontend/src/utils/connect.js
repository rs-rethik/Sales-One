import { ui } from "@/ui";

const CONNECT = "/whatsapp";
const ANIMATION_MS = 700;

// Opened from the home screen as an installed app (not in a browser tab).
export function isInstalledApp() {
	return (
		window.matchMedia("(display-mode: standalone)").matches ||
		window.navigator.standalone === true
	);
}

// Open Pranera Connect (the WhatsApp app) at a path, e.g. "/inbox/<chat>". In the installed app a
// short animation plays from where the user tapped; in a browser it simply opens.
export function openConnect(path = "/today", event = null) {
	const url = `${CONNECT}${path}`;
	const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
	if (!isInstalledApp()) {
		window.location.href = url;
		return;
	}
	const rect = event?.currentTarget?.getBoundingClientRect?.();
	ui.connecting = {
		x: rect ? rect.left + rect.width / 2 : window.innerWidth / 2,
		y: rect ? rect.top + rect.height / 2 : window.innerHeight - 40,
	};
	setTimeout(() => (window.location.href = url), reduced ? 150 : ANIMATION_MS);
}

// Coming back to Sales One (back button, app switcher): the page may come from the browser's cache
// with the animation still on screen.
window.addEventListener("pageshow", () => (ui.connecting = null));
