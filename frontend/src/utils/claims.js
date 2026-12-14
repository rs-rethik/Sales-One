// An expense claim's state in words, as the salesperson sees it (Me, My claims, the claim sheet).
export function claimLabel(row) {
	if (row.docstatus === 0) return "Draft";
	if (row.approval_status === "Rejected") return "Rejected";
	if (row.status === "Paid") return "Paid";
	if (row.approval_status === "Approved") return "Approved";
	return "Waiting";
}

const TONES = {
	Paid: "bg-surface-green-2 text-ink-green-8",
	Approved: "bg-surface-green-2 text-ink-green-8",
	Rejected: "bg-surface-red-2 text-ink-red-8",
	Waiting: "bg-surface-amber-2 text-ink-amber-8",
};

export const claimTone = (row) => TONES[claimLabel(row)] || "bg-surface-gray-2 text-ink-gray-7";
