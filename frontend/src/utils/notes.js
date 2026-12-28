import { boot } from "@/boot";

// A note's recording (sales_one/notes.py checks who may hear it).
export const voiceUrl = (note) =>
	`/api/method/sales_one.api.notes.voice?note=${encodeURIComponent(note)}`;

const ENDINGS = [
	["mp4", "m4a"],
	["ogg", "ogg"],
];

// Save a note with its recording in one request, so neither is kept without the other.
export async function saveNote({ text, record, voice }) {
	const body = new FormData();
	body.append("text", text);
	if (record) {
		body.append("reference_doctype", record.doctype);
		body.append("reference_docname", record.name);
	}
	if (voice) {
		const ending = ENDINGS.find(([type]) => voice.blob.type.includes(type))?.[1] || "webm";
		body.append("voice", voice.blob, `voice-note.${ending}`);
		body.append("seconds", String(voice.seconds));
	}
	const response = await fetch("/api/method/sales_one.api.notes.save_note", {
		method: "POST",
		headers: {
			Accept: "application/json",
			"X-Frappe-CSRF-Token": boot.csrf_token || window.csrf_token || "",
		},
		body,
	});
	const answer = await response.json().catch(() => ({}));
	if (response.ok) return answer.message;
	throw { messages: serverMessages(answer), status: response.status };
}

function serverMessages(answer) {
	try {
		return JSON.parse(answer._server_messages).map((row) => JSON.parse(row).message);
	} catch {
		return [];
	}
}

// Where a note's record opens
const PAGES = { "CRM Deal": "Deal", "CRM Lead": "Lead", Customer: "Customer" };
export const recordKind = (doctype) => PAGES[doctype] || "";
export const recordRoute = (record) => ({
	name: PAGES[record.doctype],
	params: { name: record.name },
});
