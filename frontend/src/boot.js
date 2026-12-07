import { reactive } from "vue";

// What www/sales.py put on the page: who is signed in and what they may use.
export const boot = reactive(window.sales_boot || { user: "Guest" });

export function isGuest() {
	return !boot.user || boot.user === "Guest";
}
