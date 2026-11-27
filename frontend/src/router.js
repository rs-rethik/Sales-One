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
	page("Today", "/", "Today"),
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
	page("Stock", "/stock", "Stock"),
	page("Team", "/team", "Team", { manager: true }),
	{ path: "/:pathMatch(.*)*", redirect: { name: "Today" } },
];

const router = createRouter({ history: createWebHistory("/sales/"), routes });

router.beforeEach((to) => {
	if (isGuest()) return to.name === "Login" ? true : { name: "Login" };
	if (to.name === "Login") return { name: "Today" };
	// Today explains what to do when the user has no Sales One role.
	if (!boot.can_use) return to.name === "Today" ? true : { name: "Today" };
	// The day starts with a check-in: until then the check-in screen is the only screen.
	const started = attendance.state !== "not_started";
	if (to.name === "CheckIn") return started ? { name: "Today" } : true;
	if (!started) return { name: "CheckIn" };
	if (to.meta.manager && !boot.is_manager) return { name: "Today" };
	return true;
});

export default router;
