// How the Pipeline is shown on a tablet or laptop: as a list, a board or a report, with the user's
// filters. The view is remembered on this device; the filters until the app is closed or reloaded, so
// coming back from a deal finds the same list.
import { reactive, ref, watch } from "vue";
import dayjs from "dayjs";
import { get } from "@/utils/api";

const KEY = "sales_one_pipeline_view";
export const LAYOUTS = ["list", "board", "report"];
const saved = localStorage.getItem(KEY);
export const layout = ref(LAYOUTS.includes(saved) ? saved : "list");
watch(layout, (value) => localStorage.setItem(KEY, value));

// measure: what the report's bars and shares show, "count" or "value"
const fresh = () => ({
	filters: [],
	sort: "modified",
	descending: true,
	groupBy: "status",
	measure: "count",
});
const kept = reactive({ "CRM Deal": fresh(), "CRM Lead": fresh() });
export const listOf = (doctype) => kept[doctype];

// what each doctype can be filtered by, read once and again when the filter form opens
export const fields = reactive({ "CRM Deal": [], "CRM Lead": [] });
export async function loadFields(doctype) {
	fields[doctype] = await get("sales_one.api.pipeline.get_filter_fields", { doctype });
}

export const OPERATOR_LABELS = {
	is: "is",
	"is not": "is not",
	contains: "contains",
	within: "is in",
	set: "is filled in",
	"not set": "is empty",
};
const COMPARE = {
	number: { ">=": "at least", "<=": "at most" },
	date: { ">=": "from", "<=": "up to" },
};
export const operatorLabel = (kind, operator) =>
	COMPARE[kind]?.[operator] || OPERATOR_LABELS[operator];
export const needsValue = (operator) => !["set", "not set"].includes(operator);

export const TIMESPANS = [
	"today",
	"yesterday",
	"tomorrow",
	"this week",
	"last week",
	"next week",
	"this month",
	"last month",
	"next month",
	"this quarter",
	"last quarter",
	"this year",
	"last year",
];

// "Owner is Kaviya", "Closing date from 1 Jan 2027": a filter as its chip says it
export function filterText(doctype, [name, operator, value]) {
	const field = fields[doctype].find((f) => f.field === name);
	if (!field) return name;
	const words = [field.label, operatorLabel(field.kind, operator)];
	if (needsValue(operator)) words.push(valueText(field, operator, value));
	return words.join(" ");
}

function valueText(field, operator, value) {
	if (field.kind === "pick") {
		const names = value.map((one) => field.options.find((o) => o.value === one)?.label || one);
		// "A", "A or B", "A, B or 3 more"
		if (names.length > 3) names.splice(2, names.length, `${names.length - 2} more`);
		const last = names.pop();
		return names.length ? `${names.join(", ")} or ${last}` : last;
	}
	if (field.kind === "number") return `₹${Number(value).toLocaleString("en-IN")}`;
	if (field.kind === "date" && operator !== "within") return dayjs(value).format("D MMM YYYY");
	return value;
}

// where the user was on the Pipeline ({ view, reach, owner… }), for Back from a record
export const place = {};

// Home's way in: the open leads or deals its numbers count, of one stage or all. Filters set before go,
// or the list would show fewer than the number did.
export function openPipeline(router, view, reach, stage) {
	const doctype = view === "leads" ? "CRM Lead" : "CRM Deal";
	kept[doctype].filters = stage ? [["status", "is", [stage]]] : [];
	const query = { view: view === "leads" ? view : undefined };
	if (reach !== "me") query.reach = "team";
	router.push({ name: "Pipeline", query });
}

export const filterParam = (doctype) => {
	const { filters } = kept[doctype];
	return filters.length ? JSON.stringify(filters) : undefined;
};
