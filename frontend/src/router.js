import { createRouter, createWebHistory } from "vue-router";
import { boot, isGuest } from "@/boot";

const page = (name, path, file, meta = {}) => ({
	path,
	name,
	component: () => import(`@/pages/${file}.vue`),
	meta: { shell: true, ...meta },
	props: true,
});

const routes = [
	{ path: "/login", name: "Login", component: () => import("@/pages/Login.vue") },
	// Today lives at /home, not at /: the server redirects /sales/ to /sales, which an installed app
	// counts as outside itself, and the phone then shows the browser's bar over the app.
	page("Today", "/home", "Today"),
	// Chat is the first page for a user with Pranera Connect's inbox; Today for the others
	page("Chat", "/chat", "Chat", { inbox: true }),
	page("ChatThread", "/chat/:name", "Chat", { inbox: true, form: true }),
	// the contact's (or group's) details, like WhatsApp's contact info
	{
		...page("ChatInfo", "/chat/:name/info", "Chat", { inbox: true, form: true }),
		props: (route) => ({ name: route.params.name, info: true }),
	},
	{ path: "/", redirect: () => ({ name: boot.has_inbox ? "Chat" : "Today" }) },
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
	{ path: "/:pathMatch(.*)*", redirect: () => ({ name: boot.has_inbox ? "Chat" : "Today" }) },
];

export const NEXT_KEY = "sales_one_next";
export const HOME = "/sales/chat";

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
		if (!["Today", "Chat"].includes(to.name)) sessionStorage.setItem(NEXT_KEY, to.fullPath);
		return { name: "Login" };
	}
	if (to.name === "Login") return { name: "Today" };
	// Today explains what to do when the user has no Sales One role.
	if (!boot.can_use) return to.name === "Today" ? true : { name: "Today" };
	if (to.meta.manager && !boot.is_manager) return { name: "Today" };
	if (to.meta.inbox && !boot.has_inbox) return { name: "Today" };
	return true;
});

export default router;
