import { call, frappeRequest } from "frappe-ui";

// Reads are GET methods on the server (they don't commit); writes are POST.
export function get(method, params = {}) {
	// frappe-ui turns an undefined value into the text "undefined": leave empty values out
	const query = Object.fromEntries(
		Object.entries(params).filter(([, value]) => value !== undefined && value !== null)
	);
	return frappeRequest({ url: `/api/method/${method}`, method: "GET", params: query });
}

export function post(method, params = {}) {
	return call(method, params);
}

// The message to show for a failed call: the server's own message when it sent one.
export function errorText(e, fallback = "That didn't work. Please try again.") {
	const message = plainText(e?.messages?.[0] || e?.message || "");
	// frappe-ui puts the method path in front of some messages: show only the reason.
	return message && !message.startsWith("/api/") ? message : fallback;
}

// Some apps' messages carry HTML (HRMS links the record to fix); the forms show them as text.
function plainText(message) {
	if (!message.includes("<")) return message;
	const lines = message.replace(/<br\s*\/?>/gi, "\n");
	return new DOMParser().parseFromString(lines, "text/html").body.textContent.trim();
}
