import { createRouter, createWebHistory } from "vue-router";
import { boot, isGuest } from "@/boot";
import { attendance } from "@/attendance";

const page = (name, path, file, meta = {}) => ({
	path,
	name,
	component: () => import(`@/pages/${file}.vue`),
	meta: { shell: true, ...meta },
	props: true,
});

const routes = [
	{ path: "/login", name: "Login", component: () => import("@/pages/Login.vue") },
	{ path: "/check-in", name: "CheckIn", component: () => import("@/pages/CheckIn.vue") },
	// Today lives at /home, not at /: the server redirects /sales/ to /sales, which an installed app
	// counts as outside itself, and the phone then shows the browser's bar over the app.
	page("Today", "/home", "Today"),
	{ path: "/", redirect: { name: "Today" } },
	page("Pipeline", "/pipeline", "Pipeline"),
	page("Deal", "/deal/:name", "Record", { doctype: "CRM Deal" }),
	page("Lead", "/lead/:name", "Record", { doctype: "CRM Lead" }),
	page("Customers", "/customers", "Customers"),
	page("Customer", "/customer/:name", "Customer"),
	page("Quotes", "/quotes", "Quotes"),
	page("Quotation", "/quotation/:name", "Document", { doctype: "Quotation" }),
	page("Order", "/order/:name", "Document", { doctype: "Sales Order" }),
	page("Visits", "/visits", "Visits"),
	page("VisitCheckIn", "/visit/new", "VisitCheckIn", { form: true }),
	page("Capture", "/capture", "Capture", { form: true }),
	page("NewLead", "/new/lead", "NewLead", { form: true }),
	page("NewDeal", "/new/deal", "NewDeal", { form: true }),
	page("NewQuotation", "/new/quotation", "NewQuotation", { form: true }),
	page("NewOrder", "/new/order", "NewQuotation", { form: true, order: true }),
	page("ConvertLead", "/lead/:name/convert", "CustomerWizard", { form: true, wizard: "lead" }),
	page("DealCustomer", "/deal/:name/customer", "CustomerWizard", { form: true, wizard: "deal" }),
	page("NewReceipt", "/new/receipt", "NewSimple", { kind: "receipt", form: true }),
	page("NewFollowUp", "/new/follow-up", "NewSimple", { kind: "follow-up", form: true }),
	page("NewExpense", "/new/expense", "NewSimple", { kind: "expense", form: true }),
	page("Me", "/me", "Me"),
	page("Notifications", "/notifications", "Notifications"),
	page("NotificationSettings", "/notifications/settings", "NotificationSettings"),
	page("Stock", "/stock", "Stock"),
	page("Team", "/team", "Team"),
	{ path: "/:pathMatch(.*)*", redirect: { name: "Today" } },
];

export const NEXT_KEY = "sales_one_next";
export const HOME = "/sales/home";

// Where the login goes on to: the page a signed-out user tried to open, when it is one of the app's.
export function takeNext() {
	const next = sessionStorage.getItem(NEXT_KEY) || "";
	sessionStorage.removeItem(NEXT_KEY);
	return next.startsWith("/") && !next.startsWith("//") ? `/sales${next}` : HOME;
}

const router = createRouter({ history: createWebHistory("/sales/"), routes });

router.beforeEach((to) => {
	if (isGuest()) {
		if (to.name === "Login") return true;
		// a notification opened while signed out: the login goes on to the record
		if (to.name !== "Today") sessionStorage.setItem(NEXT_KEY, to.fullPath);
		return { name: "Login" };
	}
	if (to.name === "Login") return { name: "Today" };
	// Today explains what to do when the user has no Sales One role.
	if (!boot.can_use) return to.name === "Today" ? true : { name: "Today" };
	// Sales One is open while the user is on duty: before the day starts and after it ends, the
	// check-in screen is the only screen (it offers Pranera Connect once the day has ended).
	const onDuty = attendance.state === "on_duty";
	if (to.name === "CheckIn") return onDuty ? { name: "Today" } : true;
	if (!onDuty) return { name: "CheckIn" };
	if (to.meta.manager && !boot.is_manager) return { name: "Today" };
	return true;
});

export default router;
