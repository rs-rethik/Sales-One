import { createRouter, createWebHistory } from "vue-router";
import { boot, isGuest } from "@/boot";
import { rememberStart, settleOverlays } from "@/utils/back";

const page = (name, path, file, meta = {}) => ({
	path,
	name,
	component: () => import(`@/pages/${file}.vue`),
	meta: { shell: true, ...meta },
	props: true,
});

// The first release has leads only: their list is the app's first page.
const FIRST_PAGE = "Leads";

const routes = [
	{ path: "/login", name: "Login", component: () => import("@/pages/Login.vue") },
	{ path: "/", redirect: { name: FIRST_PAGE } },
	page("Leads", "/leads", "Leads"),
	page("NewLead", "/new/lead", "NewLead", { form: true }),
	page("Lead", "/lead/:name", "Record", { doctype: "CRM Lead" }),
	page("Profile", "/profile", "Profile"),
	// signed in without the Sales One role
	page("NoAccess", "/no-access", "NoAccess"),
	{ path: "/:pathMatch(.*)*", redirect: { name: FIRST_PAGE } },
];

export const NEXT_KEY = "sales_one_next";
export const HOME = "/sales/leads";

// Where the login goes on to: the page a signed-out user tried to open, when it is one of the app's.
export function takeNext() {
	const next = sessionStorage.getItem(NEXT_KEY) || "";
	sessionStorage.removeItem(NEXT_KEY);
	return next.startsWith("/") && !next.startsWith("//") ? `/sales${next}` : HOME;
}

const router = createRouter({ history: createWebHistory("/sales/"), routes });

router.beforeEach(async (to) => {
	// a sheet still open closes first, so the new page comes after it in the history
	await settleOverlays();
	if (isGuest()) {
		if (to.name === "Login") return true;
		if (to.name !== FIRST_PAGE) sessionStorage.setItem(NEXT_KEY, to.fullPath);
		return { name: "Login" };
	}
	if (to.name === "Login") return { name: FIRST_PAGE };
	if (!boot.can_use) return to.name === "NoAccess" ? true : { name: "NoAccess" };
	if (to.name === "NoAccess") return { name: FIRST_PAGE };
	return true;
});

router.afterEach(() => rememberStart(window.history.state?.position));

export default router;
