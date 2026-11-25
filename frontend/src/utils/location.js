import dayjs from "dayjs";

// Accuracy worse than this (metres) is shown as a warning; the check-in still goes through.
export const LOW_ACCURACY_METRES = 200;

// The phone's position once, fresh (no cached fix). Rejects with { kind } so the screen can explain.
export function locate({ timeout = 20000 } = {}) {
	return new Promise((resolve, reject) => {
		if (!window.isSecureContext) return reject({ kind: "insecure" });
		if (!navigator.geolocation) return reject({ kind: "unsupported" });
		navigator.geolocation.getCurrentPosition(
			(position) =>
				resolve({
					latitude: position.coords.latitude,
					longitude: position.coords.longitude,
					accuracy: Math.round(position.coords.accuracy),
				}),
			(error) =>
				reject({
					kind:
						{ 1: "denied", 2: "unavailable", 3: "timeout" }[error.code] ||
						"unavailable",
				}),
			{ enableHighAccuracy: true, timeout, maximumAge: 0 }
		);
	});
}

// What the server stores next to its own time: the phone's clock, in the phone's local time.
export function deviceTime() {
	return dayjs().format("YYYY-MM-DD HH:mm:ss");
}

// One id per tap, so a retry after a dropped connection is saved only once.
export function newClientId() {
	if (window.crypto?.randomUUID) return window.crypto.randomUUID();
	return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}

export function mapsLink({ latitude, longitude }) {
	return `https://www.google.com/maps?q=${latitude},${longitude}`;
}
