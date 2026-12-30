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

// Chat (WhatsApp) for a user with Pranera Connect's inbox, else their email, else Today
function firstPage() {
	if (boot.has_inbox) return "Chat";
	if (boot.has_mail) return "Mail";
	return "Today";
}

const routes = [
	{ path: "/login", name: "Login", component: () => import("@/pages/Login.vue") },
	// Today lives at /home, not at /: the server redirects /sales/ to /sales, which an installed app
	// counts as outside itself, and the phone then shows the browser's bar over the app.
	page("Today", "/home", "Today"),
	// Chat is the first page for a user with Pranera Connect's inbox; Today for the others
	page("Chat", "/chat", "Chat", { inbox: true }),
	// email, inside the Chat tab (sales_one/mail.py)
	{
		...page("Mail", "/chat/mail", "Chat", { inbox: true, mail: true }),
		props: () => ({ mode: "mail" }),
	},
	{
		...page("MailThread", "/chat/mail/:thread", "Chat", {
			inbox: true,
			mail: true,
			form: true,
		}),
		props: (route) => ({ mode: "mail", thread: route.params.thread }),
	},
	page("ChatThread", "/chat/:name", "Chat", { inbox: true, form: true }),
	// the contact's (or group's) details, like WhatsApp's contact info
	{
		...page("ChatInfo", "/chat/:name/info", "Chat", { inbox: true, form: true }),
		props: (route) => ({ name: route.params.name, info: true }),
	},
	{ path: "/", redirect: () => ({ name: firstPage() }) },
	page("Tasks", "/tasks", "Tasks"),
	page("Pipeline", "/pipeline", "Pipeline"),
	page("Deal", "/deal/:name", "Record", { doctype: "CRM Deal" }),
	page("Lead", "/lead/:name", "Record", { doctype: "CRM Lead" }),
	page("Customers", "/customers", "Customers"),
	page("Customer", "/customer/:name", "Customer"),
	page("Quotes", "/quotes", "Quotes"),
	page("Orders", "/orders", "Quotes", { orders: true }),
	// the sales orders that wait for the user's approval
	page("Approvals", "/approvals", "Quotes", { orders: true, approvals: true }),
	page("Quotation", "/quotation/:name", "Document", { doctype: "Quotation" }),
	page("Order", "/order/:name", "Document", { doctype: "Sales Order" }),
	page("Reports", "/reports", "Reports"),
	page("Visits", "/visits", "Visits"),
	page("VisitCheckIn", "/visit/new", "VisitCheckIn", { form: true }),
	page("Capture", "/capture", "Capture", { form: true }),
	page("NewLead", "/new/lead", "NewLead", { form: true }),
	page("NewDeal", "/new/deal", "NewDeal", { form: true }),
	page("DealSaved", "/new/deal/saved/:name", "DealSaved"),
	page("NewQuotation", "/new/quotation", "NewQuotation", { form: true }),
	page("NewOrder", "/new/order", "NewQuotation", { form: true, order: true }),
	page("EditOrder", "/order/:name/edit", "EditOrder", { form: true }),
	page("EditLead", "/lead/:name/edit", "EditLead", { form: true }),
	page("EditDeal", "/deal/:name/edit", "EditDeal", { form: true }),
	page("ConvertLead", "/lead/:name/convert", "CustomerWizard", { form: true, wizard: "lead" }),
	page("DealCustomer", "/deal/:name/customer", "CustomerWizard", { form: true, wizard: "deal" }),
	page("NewReceipt", "/new/receipt", "NewSimple", { kind: "receipt", form: true }),
	page("NewFollowUp", "/new/follow-up", "NewSimple", { kind: "follow-up", form: true }),
	page("NewExpense", "/new/expense", "NewExpense", { form: true }),
	page("Me", "/me", "Me"),
	page("Claims", "/claims", "Claims"),
	page("Profile", "/profile", "Profile"),
	page("Notifications", "/notifications", "Notifications"),
	page("NotificationSettings", "/notifications/settings", "NotificationSettings"),
	page("Stock", "/stock", "Stock"),
	page("StockAsk", "/stock/ask", "StockAsk", { form: true }),
	page("StockShare", "/stock/share", "StockShare", { form: true }),
	page("StockRequests", "/stock/requests", "StockRequests", { form: true }),
	page("StockRequest", "/stock/request/:kind(enquiry|mto)", "StockRequest", { form: true }),
	page("Team", "/team", "Team"),
	{ path: "/:pathMatch(.*)*", redirect: () => ({ name: firstPage() }) },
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

router.beforeEach(async (to) => {
	// a sheet or search still open closes first, so the new page comes after it in the history
	await settleOverlays();
	if (isGuest()) {
		if (to.name === "Login") return true;
		// a notification opened while signed out: the login goes on to the record
		if (!["Today", "Chat"].includes(to.name)) sessionStorage.setItem(NEXT_KEY, to.fullPath);
		return { name: "Login" };
	}
	if (to.name === "Login") return { name: firstPage() };
	if (opensOnOldHome(to)) return { name: firstPage() };
	// Today explains what to do when the user has no Sales One role.
	if (!boot.can_use) return to.name === "Today" ? true : { name: "Today" };
	if (to.meta.manager && !boot.is_manager) return { name: "Today" };
	// WhatsApp chats need Pranera Connect's inbox; email needs a mailbox (Sales One Settings)
	if (to.meta.inbox && !to.meta.mail && !boot.has_inbox) return { name: firstPage() };
	if (to.meta.mail && !boot.has_mail) return { name: firstPage() };
	return true;
});

// An app installed before Chat became the first page still opens on Today: the phone keeps the
// start address it was installed with. Opening the installed app there goes to the first page; a
// reload of Today, or a tap on its tab, stays on Today.
let opening = true;
function opensOnOldHome(to) {
	const first = opening;
	opening = false;
	if (!first || to.name !== "Today" || firstPage() === "Today") return false;
	const installed = window.matchMedia("(display-mode: standalone)").matches;
	const [entry] = performance.getEntriesByType("navigation");
	return installed && entry?.type === "navigate" && !document.referrer;
}

router.afterEach(() => rememberStart(window.history.state?.position));

export default router;
