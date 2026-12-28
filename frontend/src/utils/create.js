// What the user may create: the ＋ sheet (NewSheet.vue) and the laptop's New menu (TopNav.vue).
import { boot } from "@/boot";

const can = (doctype) => boot.can_create?.[doctype] !== false;

export const createActions = () =>
	[
		can("CRM Lead") && {
			kind: "lead",
			label: "Lead",
			hint: "Someone to follow up",
			route: "NewLead",
			tone: "bg-surface-blue-2 text-ink-blue-7",
		},
		can("CRM Deal") && {
			kind: "deal",
			label: "Deal",
			hint: "Business you expect",
			route: "NewDeal",
			tone: "bg-surface-green-2 text-ink-green-7",
		},
		can("Quotation") && {
			kind: "quotation",
			label: "Quotation",
			hint: "Items, price, stock",
			route: "NewQuotation",
			tone: "bg-surface-violet-2 text-ink-violet-7",
		},
		can("CRM Task") && {
			kind: "follow-up",
			label: "Follow-up",
			hint: "Task with a date",
			route: "NewFollowUp",
			tone: "bg-surface-cyan-2 text-ink-cyan-8",
		},
		boot.has_hrms &&
			can("Expense Claim") && {
				kind: "expense",
				label: "Expense claim",
				hint: "Snap the bill",
				route: "NewExpense",
				tone: "bg-surface-red-2 text-ink-red-7",
			},
	].filter(Boolean);
