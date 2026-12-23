// The browser's Back can bring back a page from before a logout just as it was left, with the last
// user's name and lists on it. Frappe's `user_id` cookie says who is signed in now: when that is someone
// else, the page is hidden and loaded again.
import { boot } from "@/boot";

function signedIn() {
	const cookie = document.cookie.split("; ").find((part) => part.startsWith("user_id="));
	return cookie ? decodeURIComponent(cookie.slice("user_id=".length)) : "Guest";
}

window.addEventListener("pageshow", (event) => {
	const [visit] = performance.getEntriesByType("navigation");
	// only a page Back or Forward brought: the reload itself is not one, so this can't go round
	if (!event.persisted && visit?.type !== "back_forward") return;
	if (signedIn() === (boot.user || "Guest")) return;
	document.documentElement.style.visibility = "hidden";
	window.location.reload();
});
