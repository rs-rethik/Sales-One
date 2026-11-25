import { boot } from "@/boot";

const MAX_SIDE = 1600;

// A phone photo is several MB; a business card reads fine at 1600 px. Returns a JPEG Blob.
export async function shrinkPhoto(file) {
	const bitmap = await createImageBitmap(file);
	const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
	const canvas = document.createElement("canvas");
	canvas.width = Math.round(bitmap.width * scale);
	canvas.height = Math.round(bitmap.height * scale);
	canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
	return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
}

// Upload a private file (Frappe's upload_file); returns its file_url.
export async function uploadPrivate(blob, fileName) {
	const body = new FormData();
	body.append("file", blob, fileName);
	body.append("is_private", "1");
	const response = await fetch("/api/method/upload_file", {
		method: "POST",
		body,
		headers: { "X-Frappe-CSRF-Token": boot.csrf_token || window.csrf_token || "" },
	});
	const data = await response.json().catch(() => ({}));
	if (!response.ok || !data.message?.file_url)
		throw new Error("The photo couldn't be uploaded.");
	return data.message.file_url;
}
