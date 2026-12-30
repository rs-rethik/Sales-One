import { computed } from "vue";
import { useRoute } from "vue-router";
import { boot } from "@/boot";
import { ui } from "@/ui";

// The phone's menu drawer (NavDrawer.vue), opened from the brand in the top bar. Off for now: the top bar
// shows the app's name, and the pages outside the bottom bar open from the search's "Go to" list.
export const MENU_DRAWER = false;

// The pages the phone's bottom bar already has (BottomBar.vue), so its menu drawer leaves them out.
const TAB_BAR = ["Today", "Pipeline", "Chat", "Catalogue and stock"];

const DEAL_PAGES = [
	"Pipeline",
	"Deal",
	"Lead",
	"NewDeal",
	"NewLead",
	"EditLead",
	"DealSaved",
	"ConvertLead",
	"DealCustomer",
];

// The laptop's top bar, in the design's order (TopNav.vue); the other pages are under its More.
export function useTopLinks() {
	const route = useRoute();
	return computed(() =>
		[
			{ label: "Home", name: "Today", pages: ["Today"] },
			{ label: "Leads & deals", name: "Pipeline", pages: DEAL_PAGES },
			{ label: "Stock", name: "Stock", pages: ["Stock", "StockAsk", "StockShare"] },
			{
				label: "Quotations",
				name: "Quotes",
				pages: ["Quotes", "Quotation", "NewQuotation"],
			},
			{
				label: "Sales orders",
				name: "Orders",
				count: ui.counts.approvals,
				pages: ["Orders", "Approvals", "Order", "NewOrder"],
			},
			{
				label: "Tasks",
				name: "Tasks",
				count: ui.counts.tasks,
				pages: ["Tasks"],
			},
			{
				label: "OOS enquiries",
				name: "StockRequests",
				pages: ["StockRequests", "StockRequest"],
			},
			{ label: "Reports", name: "Reports", pages: ["Reports"] },
		].map(({ label, name, count, pages }) => ({
			label,
			to: { name },
			count,
			active: pages.includes(route.name),
		}))
	);
}

// The app's pages, for the tablet's rail (all of them) and the phone's menu drawer (the rest).
export function useNavLinks() {
	const route = useRoute();
	const links = computed(() =>
		[
			{ label: "Today", icon: "sun", to: { name: "Today" }, match: ["Today"] },
			{
				label: "Tasks",
				icon: "tasks",
				to: { name: "Tasks" },
				count: ui.counts.tasks,
				match: ["Tasks"],
			},
			{
				label: "Pipeline",
				icon: "kanban",
				to: { name: "Pipeline" },
				count: ui.counts.deals,
				match: DEAL_PAGES,
			},
			{
				label: "Customers",
				icon: "building",
				to: { name: "Customers" },
				match: ["Customers", "Customer"],
			},
			{
				label: "Quotes and orders",
				short: "Quotes",
				icon: "file",
				to: { name: "Quotes" },
				match: [
					"Quotes",
					"Orders",
					"Approvals",
					"Quotation",
					"Order",
					"NewQuotation",
					"NewOrder",
				],
			},
			{ label: "Reports", icon: "table", to: { name: "Reports" }, match: ["Reports"] },
			{
				label: "Visits",
				icon: "map-pin",
				to: { name: "Visits" },
				match: ["Visits", "VisitCheckIn"],
			},
			(boot.has_inbox || boot.has_mail) && {
				label: "Chat",
				icon: "message",
				to: { name: boot.has_inbox ? "Chat" : "Mail" },
				count: ui.counts.unread + ui.counts.mail,
				match: ["Chat", "ChatThread", "ChatInfo", "Mail", "MailThread"],
			},
			{
				label: "Catalogue and stock",
				short: "Stock",
				icon: "package",
				to: { name: "Stock" },
				match: ["Stock", "StockAsk", "StockShare", "StockRequests", "StockRequest"],
			},
			// everyone: a manager sees every salesperson, a regional manager their team, a rep themselves
			{
				label: "Team",
				icon: "users",
				to: { name: "Team" },
				match: route.hash === "#approvals" ? [] : ["Team"],
			},
			{ label: "Me", icon: "user", to: { name: "Me" }, match: ["Me"] },
			// Frappe HR's own app (leave, attendance, payslips, expenses) opens on its own, like Pranera
			// Connect; only for a user with an Employee record, as it opens on an error without one
			boot.has_hr_app && { label: "HR", icon: "briefcase", href: "/hrms" },
		].filter(Boolean)
	);
	// a manager's own section
	const managerLinks = computed(() =>
		boot.is_manager
			? [
					{
						label: "Approvals",
						icon: "check",
						to: { name: "Team", hash: "#approvals" },
						match: route.hash === "#approvals" ? ["Team"] : [],
					},
			  ]
			: []
	);
	const drawerLinks = computed(() =>
		links.value.filter((link) => !TAB_BAR.includes(link.label))
	);
	return { links, drawerLinks, managerLinks, route };
}
