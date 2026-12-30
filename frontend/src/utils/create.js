// What the user may create: the ＋ sheet (NewSheet.vue) and the laptop's New menu (TopNav.vue). A quotation
// or sales order is made from its deal (RecordActions.vue).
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
