import { TONE_CLASSES } from "@/utils/format";

// An expense claim's state in words, as the salesperson sees it (Me, My claims, the claim sheet).
export function claimLabel(row) {
	if (row.docstatus === 0) return "Draft";
	if (row.approval_status === "Rejected") return "Rejected";
	if (row.status === "Paid") return "Paid";
	if (row.approval_status === "Approved") return "Approved";
	return "Waiting";
}

const TONES = { Paid: "green", Approved: "green", Rejected: "red", Waiting: "amber" };

export const claimBadge = (row) => ({
	text: claimLabel(row),
	tone: TONES[claimLabel(row)] || "gray",
});
export const claimTone = (row) => TONE_CLASSES[claimBadge(row).tone];
