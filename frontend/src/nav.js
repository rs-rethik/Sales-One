import { computed } from "vue";
import { useRoute } from "vue-router";
import { boot } from "@/boot";
import { ui } from "@/ui";

// The pages the phone's bottom bar already has (BottomBar.vue), so its menu drawer leaves them out.
const TAB_BAR = ["Today", "Pipeline", "Pranera Connect", "Catalogue and stock"];

// The app's pages, for the laptop sidebar (all of them) and the phone's menu drawer (the rest).
export function useNavLinks() {
	const route = useRoute();
	const links = computed(() =>
		[
			{ label: "Today", icon: "sun", to: { name: "Today" }, match: ["Today"] },
			{
				label: "Pipeline",
				icon: "kanban",
				to: { name: "Pipeline" },
				count: ui.counts.deals,
				match: ["Pipeline", "Deal", "Lead"],
			},
			{
				label: "Customers",
				icon: "building",
				to: { name: "Customers" },
				match: ["Customers", "Customer"],
			},
			{
				label: "Quotes and orders",
				icon: "file",
				to: { name: "Quotes" },
				match: ["Quotes"],
			},
			{
				label: "Visits",
				icon: "map-pin",
				to: { name: "Visits" },
				match: ["Visits", "VisitCheckIn"],
			},
			// Pranera Connect, the WhatsApp app, opens on its own
			boot.has_inbox && {
				label: "Pranera Connect",
				icon: "message",
				href: "/whatsapp/today",
				count: ui.counts.unread,
				connect: true,
			},
			{
				label: "Catalogue and stock",
				icon: "package",
				to: { name: "Stock" },
				match: ["Stock"],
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
