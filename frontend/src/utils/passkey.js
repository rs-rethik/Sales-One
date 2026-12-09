// Login with fingerprint or face (passkeys). The phone makes and keeps the key; the server
// (sales_one/passkey.py) checks it. This phone's passkey id is remembered here, so the login page
// offers the fingerprint only on a phone that has one.
import { get, post } from "@/utils/api";
import { turnOffAppLock } from "@/utils/applock";

const API = "sales_one.api.passkey";
const HERE = "sales-one.passkey"; // the id of this phone's passkey
const ASKED = "sales-one.passkey-asked"; // this phone was offered one already
const OFFER = "sales-one.passkey-offer"; // just logged in with a password: offer one now

export const passkeyHere = () => localStorage.getItem(HERE) || "";
const rememberHere = (id) => localStorage.setItem(HERE, id);
export const forgetHere = () => localStorage.removeItem(HERE);

// A phone with a fingerprint or face lock that the browser can use (on https only).
export async function canUsePasskeys() {
	if (!window.PublicKeyCredential?.isUserVerifyingPlatformAuthenticatorAvailable) return false;
	try {
		return await window.PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable();
	} catch {
		return false;
	}
}

// After a password login: offer a passkey once on this phone, on the next screen.
export function offerAfterLogin() {
	if (!passkeyHere() && !localStorage.getItem(ASKED)) sessionStorage.setItem(OFFER, "1");
}
export function takeOffer() {
	const due = sessionStorage.getItem(OFFER) === "1";
	sessionStorage.removeItem(OFFER);
	return due;
}
export const markAsked = () => localStorage.setItem(ASKED, "1");

// "Log in with password instead" on the lock screen: the login page then opens on the password form
const PASSWORD = "sales-one.use-password";
export const choosePassword = () => sessionStorage.setItem(PASSWORD, "1");
export function takePasswordChoice() {
	const chosen = sessionStorage.getItem(PASSWORD) === "1";
	sessionStorage.removeItem(PASSWORD);
	return chosen;
}

export async function addPasskey() {
	const options = await post(`${API}.get_registration_options`);
	const credential = await navigator.credentials.create({
		publicKey: {
			...options,
			challenge: toBytes(options.challenge),
			user: { ...options.user, id: toBytes(options.user.id) },
			excludeCredentials: (options.excludeCredentials || []).map(withBytes),
		},
	});
	const response = credential.response;
	const row = await post(`${API}.add_passkey`, {
		credential: {
			...common(credential),
			response: {
				clientDataJSON: toText(response.clientDataJSON),
				attestationObject: toText(response.attestationObject),
				transports: response.getTransports?.() || [],
			},
		},
		device: deviceName(),
	});
	rememberHere(row.credential_id);
	markAsked();
	return row;
}

export async function logInWithPasskey() {
	const { token, options } = await post(`${API}.get_login_options`);
	const credential = await askPhone(options);
	try {
		await post(`${API}.log_in`, { token, credential: answerOf(credential) });
	} catch (e) {
		// removed on the server: stop offering it here, and tell the phone where it can (Chrome)
		if (/isn't set up/.test(e?.messages?.[0] || e?.message || "")) {
			forgetHere();
			window.PublicKeyCredential.signalUnknownCredential?.({
				rpId: options.rpId,
				credentialId: toText(credential.rawId),
			}).catch(() => {});
		}
		throw e;
	}
	rememberHere(toText(credential.rawId));
}

// App lock: the signed-in user's own finger or face, checked by the server. No new session.
export async function unlockWithPasskey() {
	const credential = await confirmWithPasskey("unlock");
	await post(`${API}.unlock`, { credential });
}

// The signed-in user's finger or face, answered for one purpose ("unlock", "password"): the server
// checks the answer with the call it goes with.
export async function confirmWithPasskey(purpose) {
	const options = await post(`${API}.get_confirm_options`, { purpose });
	// only this phone's own passkey counts; one removed elsewhere doesn't
	if (!options.allowCredentials?.some((c) => c.id === passkeyHere()))
		throw new Error(NO_PASSKEY);
	return answerOf(await askPhone(options));
}
export const NO_PASSKEY =
	"You have no fingerprint or face login any more. Log in with your password.";

function askPhone(options) {
	return navigator.credentials.get({
		publicKey: {
			...options,
			challenge: toBytes(options.challenge),
			allowCredentials: (options.allowCredentials || []).map(withBytes),
		},
	});
}

function answerOf(credential) {
	const response = credential.response;
	return {
		...common(credential),
		response: {
			clientDataJSON: toText(response.clientDataJSON),
			authenticatorData: toText(response.authenticatorData),
			signature: toText(response.signature),
			userHandle: response.userHandle ? toText(response.userHandle) : null,
		},
	};
}

export const getPasskeys = () => get(`${API}.get_passkeys`);
export async function removePasskey(row) {
	await post(`${API}.remove_passkey`, { name: row.name });
	if (row.credential_id !== passkeyHere()) return;
	// this phone can't unlock the app any more
	forgetHere();
	turnOffAppLock();
}

// The person closed the phone's prompt or let it time out: not an error worth showing.
export const cancelled = (e) => e?.name === "NotAllowedError" || e?.name === "AbortError";

// "Pixel 8", "iPhone", "Windows computer": how the list on Me names this device.
function deviceName() {
	const agent = navigator.userAgent;
	if (/iPhone/.test(agent)) return "iPhone";
	if (/iPad/.test(agent)) return "iPad";
	if (/Android/.test(agent)) {
		const model = agent.match(/Android [\d.]+; ([^;)]+)/)?.[1]?.trim();
		// Chrome hides the model ("K") unless the site asks for it
		return model && model !== "K" ? model : "Android phone";
	}
	if (/Mac/.test(agent)) return "Mac";
	if (/Windows/.test(agent)) return "Windows computer";
	return "This device";
}

function common(credential) {
	return {
		id: credential.id,
		rawId: toText(credential.rawId),
		type: credential.type,
		clientExtensionResults: credential.getClientExtensionResults?.() || {},
		authenticatorAttachment: credential.authenticatorAttachment,
	};
}

const withBytes = (descriptor) => ({ ...descriptor, id: toBytes(descriptor.id) });

// WebAuthn speaks bytes; the server speaks base64url text.
function toBytes(text) {
	const base64 = text.replace(/-/g, "+").replace(/_/g, "/");
	const padded = base64.padEnd(Math.ceil(base64.length / 4) * 4, "=");
	return Uint8Array.from(atob(padded), (c) => c.charCodeAt(0));
}

function toText(buffer) {
	let binary = "";
	for (const byte of new Uint8Array(buffer)) binary += String.fromCharCode(byte);
	return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
