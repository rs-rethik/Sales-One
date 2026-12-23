// The screens a Sales Person opens most, downloaded once the app has started and is idle, so the first
// tap on each doesn't wait for its code. Not when the phone is saving data.
const SCREENS = [
	() => import("@/pages/Pipeline.vue"),
	() => import("@/pages/Record.vue"),
	() => import("@/pages/Stock.vue"),
	() => import("@/pages/Today.vue"),
	() => import("@/pages/Customers.vue"),
	() => import("@/pages/Customer.vue"),
	() => import("@/pages/Quotes.vue"),
];

const whenIdle = (work) =>
	"requestIdleCallback" in window
		? window.requestIdleCallback(work, { timeout: 5000 })
		: setTimeout(work, 1000);

export function preloadScreens() {
	if (navigator.connection?.saveData) return;
	const rest = [...SCREENS];
	// one at a time, so they never hold up what the user is doing
	const next = () => {
		const screen = rest.shift();
		if (screen)
			screen()
				.catch(() => {})
				.finally(() => whenIdle(next));
	};
	setTimeout(() => whenIdle(next), 2000);
}
