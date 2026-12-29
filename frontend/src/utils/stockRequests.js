// Where an enquiry or a made-to-order request is, as a badge.
const TONES = {
	Open: "amber",
	Supplied: "green",
	Lost: "red",
	Requested: "blue",
	Forwarded: "blue",
	"Planning Checked": "blue",
	"Date Confirmed": "green",
	"Sent Back": "amber",
};

export const requestBadge = (row) => ({ text: row.status, tone: TONES[row.status] || "gray" });
