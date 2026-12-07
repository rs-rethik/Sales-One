import dayjs from "dayjs";

// A mail's date like Gmail's list: the time today, "12 Nov" this year, "12/11/25" before.
export function mailDate(value, now = dayjs()) {
	if (!value) return "";
	const at = dayjs(value);
	if (at.isSame(now, "day")) return at.format("h:mm A");
	if (at.isSame(now, "year")) return at.format("D MMM");
	return at.format("DD/MM/YY");
}

// The full date on a mail in a thread: "Mon, 12 Nov 2026, 4:05 PM".
export function mailFullDate(value) {
	return value ? dayjs(value).format("ddd, D MMM YYYY, h:mm A") : "";
}

// "Asha Kumar <asha@x.com>" → "Asha Kumar"; a bare address → its name part.
export function personName(value) {
	if (!value) return "";
	const match = value.match(/^\s*"?([^"<]+?)"?\s*<[^>]+>\s*$/);
	if (match) return match[1].trim();
	return value.split("@")[0];
}

// The people in a thread for the list row, Gmail's way: "Asha, me (3)".
export function peopleText(row) {
	const people = row.people || [];
	// one person: their full name; several: first names, like Gmail
	const names = people.map((p) =>
		p === "me" ? "me" : people.length > 1 ? personName(p).split(" ")[0] : personName(p)
	);
	const shown = names.slice(-3).join(", ") || "(unknown sender)";
	return row.count > 1 ? `${shown} (${row.count})` : shown;
}

// A file size: "312 KB", "2.4 MB".
export function fileSize(bytes) {
	if (!bytes) return "";
	if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
	return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

const QUOTED =
	".gmail_quote, blockquote[type=cite], #appendonsend, #divRplyFwdMsg, #divRplyFwdMsg ~ *";
const BLOCK_END = /<(br|\/p|\/div|\/li|\/tr|\/h\d)[^>]*>/gi;

// True for a designed mail (tables, pictures, its own styles): it keeps its own look in a frame.
// A plain written mail shows as text in the bubble instead.
export function isRichMail(html) {
	return /<(table|img|style|font|center)\b|bgcolor|background(-color)?\s*[:=]/i.test(html || "");
}

export function hasQuotedMail(html) {
	return /gmail_quote|type="?cite|divRplyFwdMsg|appendonsend/.test(html || "");
}

// A written mail as plain text: its lines kept, links as "text (address)", and the earlier mails it
// quotes left out unless asked for. The text is shown as text, never as HTML.
export function mailText(html, { quoted = false } = {}) {
	// a line break where a line ends, and an empty line between paragraphs
	const lines = (html || "").replace(BLOCK_END, "$&\n").replace(/<\/p>/gi, "$&\n");
	const doc = new DOMParser().parseFromString(lines, "text/html");
	doc.querySelectorAll("script, style").forEach((el) => el.remove());
	if (!quoted) doc.querySelectorAll(QUOTED).forEach((el) => el.remove());
	doc.querySelectorAll("a[href^='http']").forEach((a) => {
		const label = a.textContent.trim();
		const href = a.getAttribute("href");
		if (label && label !== href && !href.includes(label)) a.textContent = `${label} (${href})`;
	});
	return (doc.body.textContent || "")
		.replace(/[ \t]+\n/g, "\n")
		.replace(/\n{3,}/g, "\n\n")
		.trim();
}

// The addresses in "A <a@x.com>, b@y.com".
export function addressesIn(text) {
	return (text || "")
		.split(/[,;]/)
		.map((a) => a.trim())
		.filter((a) => a.includes("@"));
}

function bare(address) {
	const match = address.match(/<([^>]+)>/);
	return (match ? match[1] : address).trim().toLowerCase();
}

// Whom a reply to this mail goes to, the same way the server picks them (sales_one/mail_send.py):
// the sender, or for our own mail its recipients; Reply all adds everyone else on it.
export function replyAddresses(item, own, all) {
	if (!item) return [];
	const mine = (own || "").toLowerCase();
	const source = item.sent_or_received === "Received" ? item.sender : item.recipients;
	const to = addressesIn(source).filter((a) => bare(a) !== mine);
	if (!all) return to;
	const rest = addressesIn([item.recipients, item.cc].filter(Boolean).join(","));
	const seen = new Set(to.map(bare));
	return [...to, ...rest.filter((a) => bare(a) !== mine && !seen.has(bare(a)))];
}

// True when Reply all would reach more people than Reply.
export function hasOthers(item, own) {
	return replyAddresses(item, own, true).length > replyAddresses(item, own, false).length;
}
