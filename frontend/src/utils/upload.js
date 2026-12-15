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

// Upload a private file (Frappe's upload_file); returns its file_url. onProgress gets the share sent
// so far (0 to 1): XMLHttpRequest reports upload progress, fetch doesn't.
export async function uploadPrivate(blob, fileName, onProgress = null) {
	return (await uploadPrivateFile(blob, fileName, onProgress)).file_url;
}

// The same upload; returns the saved File ({ name, file_url, ... }).
export function uploadPrivateFile(blob, fileName, onProgress = null) {
	const body = new FormData();
	body.append("file", blob, fileName);
	body.append("is_private", "1");
	return new Promise((resolve, reject) => {
		const request = new XMLHttpRequest();
		request.open("POST", "/api/method/upload_file");
		request.setRequestHeader(
			"X-Frappe-CSRF-Token",
			boot.csrf_token || window.csrf_token || ""
		);
		request.setRequestHeader("Accept", "application/json");
		if (onProgress)
			request.upload.onprogress = (event) =>
				event.lengthComputable && onProgress(event.loaded / event.total);
		request.onload = () => {
			let data = {};
			try {
				data = JSON.parse(request.responseText);
			} catch {
				// not JSON: an error page from the server or a proxy
			}
			if (request.status >= 200 && request.status < 300 && data.message?.file_url)
				resolve(data.message);
			else reject(new Error("The server didn't take the photo."));
		};
		request.onerror = () => reject(new Error("Connection lost."));
		request.ontimeout = () => reject(new Error("Connection too slow."));
		request.send(body);
	});
}
