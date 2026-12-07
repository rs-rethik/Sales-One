import dayjs from "dayjs";

// The AI's tags (Periskope Tag names) as the Chat screen shows them. `chip`: its filter chip's text.
export const TAGS = {
	new_order: { label: "New order" },
	stock_enquiry: { label: "Stock enquiry", chip: "Stock" },
	price_enquiry: { label: "Price enquiry", chip: "Price" },
	order_status: { label: "Order status", chip: "Order status" },
	sample_request: { label: "Sample request" },
	delivery_delay: { label: "Delivery delay" },
	quality_complaint: { label: "Complaint" },
	payment_issue: { label: "Payment" },
};
export const CHIP_TAGS = ["stock_enquiry", "price_enquiry", "order_status"];

// "general" says nothing about a chat: no pill for it.
export function tagLabel(tag) {
	if (!tag || tag === "general") return "";
	return TAGS[tag]?.label || tag.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
}

// The channels a chat comes in on. Only WhatsApp exists today. Pranera One is not built yet: its
// chip shows locked, marked Beta. Email, Instagram and Facebook come later.
export const CHANNELS = {
	whatsapp: { label: "WhatsApp", badge: "bg-wa-green" },
	pranera_one: { label: "Pranera One", short: "P1", badge: "bg-brand" },
};

// "12 min", "3 h", "Yesterday", "Mon", "4 Dec": when the chat's last message came.
export function chatTime(value, now = dayjs()) {
	if (!value) return "";
	const at = dayjs(value);
	const minutes = Math.max(0, now.diff(at, "minute"));
	if (minutes < 1) return "now";
	if (minutes < 60) return `${minutes} min`;
	if (at.isSame(now, "day")) return `${Math.floor(minutes / 60)} h`;
	if (at.isSame(now.subtract(1, "day"), "day")) return "Yesterday";
	if (now.diff(at, "day") < 7) return at.format("ddd");
	return at.format(at.isSame(now, "year") ? "D MMM" : "D MMM YYYY");
}

// The last message in the list: whose it was, and what it was when it has no text.
export function previewText(row) {
	const text = (row.last_message_preview || "").trim();
	const own = row.last_message_direction === "Outgoing" ? "You: " : "";
	return `${own}${text || "Attachment"}`;
}

// "+91 98765 43210" for an Indian mobile; other numbers as "+" and their digits.
export function phoneText(digits) {
	const number = String(digits || "").replace(/\D/g, "");
	if (!number) return "";
	if (number.length === 12 && number.startsWith("91"))
		return `+91 ${number.slice(2, 7)} ${number.slice(7)}`;
	return `+${number}`;
}

// The contact's number in a one-to-one chat. Older chats lack contact_number, but their WhatsApp id
// is the number itself ("919876543210@c.us"). Groups have none.
export function contactNumber(chat) {
	if (!chat || chat.is_group) return "";
	const fromId = (chat.chat_id || "").endsWith("@c.us") ? chat.chat_id.split("@")[0] : "";
	return String(chat.contact_number || fromId).replace(/\D/g, "");
}

// A tel: link that opens the phone's dialer for the contact.
export function callHref(chat) {
	const number = contactNumber(chat);
	return number ? `tel:+${number}` : "";
}

// The day label between messages of a conversation: "Today", "Yesterday", "Mon, 2 Nov".
export function dayLabel(value) {
	const day = dayjs(value);
	if (day.isSame(dayjs(), "day")) return "Today";
	if (day.isSame(dayjs().subtract(1, "day"), "day")) return "Yesterday";
	return day.format(day.isSame(dayjs(), "year") ? "ddd, D MMM" : "D MMM YYYY");
}
