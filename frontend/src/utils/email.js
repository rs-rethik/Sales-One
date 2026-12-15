// Email addresses on leads and deals: a real address, not junk typed to get past the field. The same
// rules as the server (sales_one/email_check.py), which checks again on save.

const SHAPE =
	/^[a-z0-9](?:[a-z0-9._%+'-]*[a-z0-9_-])?@[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*\.[a-z]{2,}$/;
// what people type when they have no address
const JUNK_NAMES = new Set([
	"na",
	"nil",
	"none",
	"null",
	"no",
	"noemail",
	"nomail",
	"noreply",
	"test",
	"abc",
	"xyz",
	"asdf",
	"qwerty",
	"dummy",
	"sample",
]);
const JUNK_DOMAINS = new Set([
	"example.com",
	"example.org",
	"example.net",
	"test.com",
	"abc.com",
	"xyz.com",
	"asdf.com",
	"na.com",
	"nil.com",
	"none.com",
	"noemail.com",
	"nomail.com",
	"domain.com",
]);
// endings that never take mail
const JUNK_ENDINGS = [".local", ".localhost", ".test", ".invalid", ".example", ".lan"];
const THROWAWAY = new Set([
	"mailinator.com",
	"yopmail.com",
	"guerrillamail.com",
	"10minutemail.com",
	"tempmail.com",
	"temp-mail.org",
	"trashmail.com",
	"sharklasers.com",
	"getnada.com",
	"dispostable.com",
	"maildrop.cc",
]);
// common slips in the big providers' names
const MISSPELT = {
	"gmail.com": [
		"gmial.com",
		"gmal.com",
		"gamil.com",
		"gnail.com",
		"gmaill.com",
		"gmail.co",
		"gmail.cm",
		"gmail.con",
		"gmai.com",
		"gmail.in",
	],
	"yahoo.com": ["yaho.com", "yahooo.com", "yahoo.co", "yahoo.con", "yhoo.com"],
	"hotmail.com": ["hotmal.com", "hotmial.com", "hotmail.co", "hotmail.con"],
	"outlook.com": ["outlok.com", "outlook.co", "outlook.con"],
	"rediffmail.com": ["redifmail.com", "rediffmail.co", "rediffmial.com"],
};
const TYPO_OF = Object.fromEntries(
	Object.entries(MISSPELT).flatMap(([right, typos]) => typos.map((typo) => [typo, right]))
);

/** Why the address can't be used, or "" when it can (or is empty: email is optional). */
export function emailProblem(value) {
	const email = (value || "").trim().toLowerCase();
	if (!email) return "";
	if (email.length > 254 || !SHAPE.test(email) || email.includes(".."))
		return "This isn't an email address. Type it as name@company.com.";
	const at = email.lastIndexOf("@");
	const name = email.slice(0, at);
	const domain = email.slice(at + 1);
	if (name.length > 64) return "This isn't an email address: the part before @ is too long.";
	// the field offers the fix as a button (EmailInput.vue); the server names it in its message
	if (TYPO_OF[domain]) return "This looks misspelt.";
	if (THROWAWAY.has(domain))
		return "This is a throwaway inbox. Ask for their own email address.";
	const placeholder =
		JUNK_DOMAINS.has(domain) ||
		JUNK_ENDINGS.some((ending) => domain.endsWith(ending)) ||
		JUNK_NAMES.has(name) ||
		new Set(name.replace(/\./g, "")).size === 1;
	if (placeholder) return "This isn't a real email address. Leave it empty if they have none.";
	return "";
}

/** The suggested address for a misspelt provider ("ravi@gmial.com" → "ravi@gmail.com"), or "". */
export function emailFix(value) {
	const email = (value || "").trim().toLowerCase();
	const at = email.lastIndexOf("@");
	const right = at > 0 && TYPO_OF[email.slice(at + 1)];
	return right ? `${email.slice(0, at)}@${right}` : "";
}
