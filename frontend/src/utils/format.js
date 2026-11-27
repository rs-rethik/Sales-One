import dayjs from "dayjs";

export function timeOf(value) {
	return value ? dayjs(value).format("h:mm A") : "";
}

export function greeting(now = dayjs()) {
	const hour = now.hour();
	if (hour < 12) return "Good morning";
	if (hour < 17) return "Good afternoon";
	return "Good evening";
}

// "3 h 20 min" since a time, for the on-duty card.
export function durationSince(value, now = dayjs()) {
	const minutes = Math.max(0, now.diff(dayjs(value), "minute"));
	const hours = Math.floor(minutes / 60);
	if (minutes < 1) return "Just started";
	return hours ? `${hours} h ${minutes % 60} min` : `${minutes} min`;
}

export function firstName(fullName) {
	return (fullName || "").trim().split(/\s+/)[0] || "";
}

export function initials(name) {
	const words = (name || "")
		.replace(/[^\p{L}\p{N}\s]/gu, " ")
		.trim()
		.split(/\s+/)
		.filter(Boolean);
	if (!words.length) return "?";
	return (words[0][0] + (words.length > 1 ? words[words.length - 1][0] : "")).toUpperCase();
}

// "₹42.6L", "₹4.3Cr": how Indian sales people say amounts. Other currencies use the browser's short form.
export function money(value, currency = "INR") {
	const amount = Number(value) || 0;
	if (currency !== "INR") {
		return new Intl.NumberFormat(undefined, {
			style: "currency",
			currency,
			notation: "compact",
		}).format(amount);
	}
	const short = (n, unit) =>
		`₹${(amount / n).toFixed(amount / n >= 100 ? 0 : 1).replace(/\.0$/, "")}${unit}`;
	if (amount >= 1e7) return short(1e7, "Cr");
	if (amount >= 1e5) return short(1e5, "L");
	if (amount >= 1e3) return short(1e3, "K");
	return `₹${Math.round(amount)}`;
}

// "₹1,24,500.50": the exact amount, for the lines and totals of a quotation or order.
export function exactMoney(value, currency = "INR") {
	return new Intl.NumberFormat("en-IN", {
		style: "currency",
		currency: currency || "INR",
		maximumFractionDigits: 2,
	}).format(Number(value) || 0);
}

// "₹1,24,500": whole rupees, for dues and claims.
export function rupees(value) {
	return new Intl.NumberFormat("en-IN", {
		style: "currency",
		currency: "INR",
		maximumFractionDigits: 0,
	}).format(Number(value) || 0);
}

// How long ago, short: "6m", "2h", "3d".
export function waitText(value, now = dayjs()) {
	const minutes = Math.max(0, now.diff(dayjs(value), "minute"));
	if (minutes < 60) return `${minutes}m`;
	if (minutes < 60 * 24) return `${Math.floor(minutes / 60)}h`;
	return `${Math.floor(minutes / (60 * 24))}d`;
}

// "Today", "2 days late", "Tomorrow", "Fri 21 Nov" for a follow-up's due date.
export function dueText(value, now = dayjs()) {
	const days = dayjs(value).startOf("day").diff(now.startOf("day"), "day");
	if (days === 0) return "Today";
	if (days === -1) return "1 day late";
	if (days < 0) return `${-days} days late`;
	if (days === 1) return "Tomorrow";
	return dayjs(value).format("ddd D MMM");
}

const qtyFormat = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

// "1,250.5 Kgs": stock quantities with the item's unit.
export function quantity(value, uom = "") {
	const number = qtyFormat.format(Number(value) || 0);
	return uom ? `${number} ${uom}` : number;
}

// The badge on a lead or deal card: the next follow-up's due day, or how long it has been quiet.
export function cardBadge(row, quietDays = 3, now = dayjs()) {
	if (row.next_due) {
		const days = dayjs(row.next_due).startOf("day").diff(now.startOf("day"), "day");
		if (days < 0) return { text: `${-days}d late`, tone: "red" };
		if (days === 0) return { text: "Due today", tone: "amber" };
	}
	if (row.idle_days >= quietDays) return { text: `Quiet ${row.idle_days} days`, tone: "gray" };
	return null;
}

export const TONE_CLASSES = {
	red: "bg-surface-red-2 text-ink-red-8",
	amber: "bg-surface-amber-2 text-ink-amber-8",
	green: "bg-surface-green-2 text-ink-green-8",
	blue: "bg-surface-blue-2 text-ink-blue-8",
	gray: "bg-surface-gray-2 text-ink-gray-7",
};
