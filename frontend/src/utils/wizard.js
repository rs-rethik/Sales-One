// The customer wizard's rules, the same as Pranera CRM's Convert to Deal wizard
// (pranera_crm/frontend/src/lib/questions.js and validation.js): the server re-checks all of them.

export const GSTIN_FORMAT = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;
export const PINCODE_FORMAT = /^[1-9][0-9]{5}$/;
export const CUSTOMER_TYPE = "customer_type";
export const GST_GATE = "gst_registered";

/** The answer that applies untouched: the option marked default, or the only option. */
export function defaultAnswer(question) {
	if (question.question_type !== "Fixed") return null;
	const options = question.options || [];
	const marked = options.find((o) => o.is_default);
	if (marked) return marked.value;
	return options.length === 1 ? options[0].value : null;
}

function isVisible(question, answers, byKey) {
	if (!question.depends_on_question) return true;
	const parent = byKey[question.depends_on_question];
	if (!parent || !isVisible(parent, answers, byKey)) return false;
	const given = answers[parent.question_key] ?? defaultAnswer(parent);
	if (given == null) return false;
	const matches = given === question.depends_on_option;
	return question.depends_on_operator === "Is not" ? !matches : matches;
}

/** The questions shown for these answers, in the server's order. */
export function visibleQuestions(questions, answers) {
	const byKey = Object.fromEntries((questions || []).map((q) => [q.question_key, q]));
	return (questions || []).filter((q) => isVisible(q, answers, byKey));
}

/** Shown questions that must be answered and have no answer, default or fallback yet. */
export function unansweredMandatory(questions, answers) {
	return visibleQuestions(questions, answers).filter(
		(q) =>
			q.is_mandatory &&
			!(q.question_key in (answers || {})) &&
			!defaultAnswer(q) &&
			!q.fallback_value
	);
}

/** The label of the answer that applies to a question (given, default or none). */
export function answerLabel(question, answers) {
	const value = answers[question.question_key] ?? defaultAnswer(question);
	if (value == null) return question.fallback_value ? "Default" : "";
	return (question.options || []).find((o) => o.value === value)?.label || value;
}

/** Only the filled values, trimmed. */
export function cleaned(values) {
	const out = {};
	for (const [key, value] of Object.entries(values || {})) {
		const v = typeof value === "string" ? value.trim() : value;
		if (v !== "" && v != null) out[key] = v;
	}
	return out;
}
