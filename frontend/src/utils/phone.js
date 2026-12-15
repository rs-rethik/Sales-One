// A mobile number is saved as one text, the country code first: "+91 9843012345". The form shows
// the code as a picker and the rest as digits only (MobileInput.vue). The server checks the same
// rules (sales_one/phone.py).

export const DEFAULT_CODE = "+91";

// India first, then the countries Pranera's buyers call from most. digits: how many digits the
// mobile number has after the code (fewest, most); starts: the digits an Indian mobile starts with.
export const COUNTRY_CODES = [
	{ code: "+91", country: "India", digits: [10, 10], starts: "6789" },
	{ code: "+971", country: "United Arab Emirates", digits: [9, 9] },
	{ code: "+966", country: "Saudi Arabia", digits: [9, 9] },
	{ code: "+974", country: "Qatar", digits: [8, 8] },
	{ code: "+968", country: "Oman", digits: [8, 8] },
	{ code: "+965", country: "Kuwait", digits: [8, 8] },
	{ code: "+973", country: "Bahrain", digits: [8, 8] },
	{ code: "+94", country: "Sri Lanka", digits: [9, 9] },
	{ code: "+880", country: "Bangladesh", digits: [10, 10] },
	{ code: "+977", country: "Nepal", digits: [10, 10] },
	{ code: "+65", country: "Singapore", digits: [8, 8] },
	{ code: "+60", country: "Malaysia", digits: [9, 10] },
	{ code: "+61", country: "Australia", digits: [9, 9] },
	{ code: "+49", country: "Germany", digits: [10, 11] },
	{ code: "+33", country: "France", digits: [9, 9] },
	{ code: "+39", country: "Italy", digits: [9, 10] },
	{ code: "+44", country: "United Kingdom", digits: [10, 10] },
	{ code: "+1", country: "United States / Canada", digits: [10, 10] },
];

// longest code first, so "+971" isn't read as "+97…" and "+1" doesn't take "+16…"
const BY_LENGTH = [...COUNTRY_CODES].sort((a, b) => b.code.length - a.code.length);

export const countryOf = (code) =>
	COUNTRY_CODES.find((row) => row.code === code) || COUNTRY_CODES[0];

/** The saved text as { code, number }. A number without "+" is an Indian one, as typed before. */
export function splitMobile(value) {
	const text = (value || "").trim();
	if (!text.startsWith("+")) return { code: DEFAULT_CODE, number: text };
	const digits = text.replace(/\D/g, "");
	const known = BY_LENGTH.find((c) => digits.startsWith(c.code.slice(1)));
	if (!known) return { code: DEFAULT_CODE, number: digits };
	return { code: known.code, number: digits.slice(known.code.length - 1) };
}

/** The text to save: "" when no number is typed, so an empty field stays empty. */
export function joinMobile(code, number) {
	const typed = (number || "").trim();
	return typed ? `${code} ${typed}` : "";
}

/**
 * What is typed or pasted into the number box, as the digits to keep: no spaces, signs or letters,
 * no leading 0, no country code in front (a pasted "919843012345"), and no more than the country's
 * longest number.
 */
export function cleanNumber(code, typed) {
	const most = countryOf(code).digits[1];
	let digits = (typed || "").replace(/\D/g, "").replace(/^0+/, "");
	const codeDigits = code.slice(1);
	if (digits.length > most && digits.startsWith(codeDigits))
		digits = digits.slice(codeDigits.length);
	return digits.slice(0, most);
}

/** What is wrong with the number, or "" when it is a whole, valid mobile number (or empty). */
export function mobileProblem(value) {
	const { code, number } = splitMobile(value);
	const digits = number.replace(/\D/g, "");
	if (!digits) return "";
	const country = countryOf(code);
	const [fewest, most] = country.digits;
	if (/[^\d\s]/.test(number)) return "Use digits only.";
	if (country.starts && !country.starts.includes(digits[0]))
		return `A mobile number in ${country.country} starts with 6, 7, 8 or 9.`;
	if (digits.length < fewest || digits.length > most) {
		const count = fewest === most ? fewest : `${fewest} to ${most}`;
		return `A mobile number in ${country.country} has ${count} digits. This one has ${digits.length}.`;
	}
	return "";
}

/**
 * A number as printed or read somewhere (a visiting card: "919843012345", "+91 98430 12345",
 * "098430 12345") in the saved form, "+91 9843012345". Digits longer than a local number carry their
 * country code.
 */
export function mobileFromText(text) {
	const trimmed = (text || "").trim();
	const digits = trimmed.replace(/\D/g, "");
	if (!digits) return "";
	const withCode = trimmed.startsWith("+") || digits.length <= 10 ? trimmed : `+${digits}`;
	const { code, number } = splitMobile(withCode);
	return joinMobile(code, cleanNumber(code, number));
}

/** A whole, valid number: it can be looked up and saved. */
export function mobileComplete(value) {
	return Boolean(splitMobile(value).number) && !mobileProblem(value);
}
