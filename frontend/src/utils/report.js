// The report on the Reports page: running it, its figures as text, and its Excel file.
import dayjs from "dayjs";
import { boot } from "@/boot";
import { post } from "@/utils/api";
import { exactMoney, wholeMoney } from "@/utils/format";
import { TIMESPANS as PIPELINE_TIMESPANS, operatorLabel } from "@/utils/pipelineView";

export const runReport = (recipe, start, limit) =>
	post("sales_one.api.reports.run", { recipe, start, limit });
export const describe = (doctype, texts) =>
	texts.length ? post("sales_one.api.reports.describe", { doctype, texts }) : {};

// the server's own list (sales_one/report_recipe.py)
export const TIMESPANS = [
	...PIPELINE_TIMESPANS,
	"last 7 days",
	"last 30 days",
	"last 90 days",
	"next 7 days",
	"next 30 days",
	"this financial year",
	"last financial year",
];

export const isNumber = (kind) => ["number", "money", "percent"].includes(kind);
export const isDate = (kind) => ["date", "datetime"].includes(kind);

// a condition in words, for this kind of field
export function conditionLabel(kind, operator) {
	if (operator === ">") return "more than";
	if (operator === "<") return "less than";
	return operatorLabel(isNumber(kind) ? "number" : isDate(kind) ? "date" : kind, operator);
}

const number = (value) => Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const FORMATS = {
	number,
	percent: (value) => `${number(value)}%`,
	// a rate per kg needs its paise; an order's value doesn't
	money: (value) =>
		Number.isInteger(Number(value)) || Math.abs(value) >= 1000
			? wholeMoney(value)
			: exactMoney(value),
	check: (value) => (value ? "Yes" : "No"),
	date: (value) => dayjs(value).format("D MMM YYYY"),
	datetime: (value) => dayjs(value).format("D MMM YYYY, h:mm A"),
	month: (value) => dayjs(`${value}-01`).format("MMM YYYY"),
	quarter: (value) => value.split("-").reverse().join(" "),
};
export function cellText(value, kind) {
	if (value === null || value === undefined || value === "") return "";
	return FORMATS[kind]?.(value) ?? String(value);
}

// "sum(items.qty)" is the field items.qty, added up; any other formula stays as it is
const TOTAL = /^(sum|avg|min|max|count)\(([\w.]+)\)$/i;
export function splitValue(value) {
	const [, total, path] = value.replace(/\s/g, "").match(TOTAL) || [];
	if (path) return { total: total.toLowerCase(), path };
	return /^[A-Za-z_][\w.]*$/.test(value) ? { total: "", path: value } : { total: "", path: "" };
}

export async function downloadExcel(recipe) {
	const response = await fetch("/api/method/sales_one.api.reports.export", {
		method: "POST",
		headers: {
			"Content-Type": "application/json",
			Accept: "application/json",
			"X-Frappe-CSRF-Token": boot.csrf_token || window.csrf_token || "",
			"X-Frappe-Site-Name": window.location.hostname,
		},
		body: JSON.stringify({ recipe }),
	});
	if (!response.ok) throw new Error(await serverMessage(response));
	const named = /filename\*?=(?:UTF-8'')?"?([^";]+)/i.exec(
		response.headers.get("Content-Disposition") || ""
	);
	const link = document.createElement("a");
	link.href = URL.createObjectURL(await response.blob());
	link.download = named ? decodeURIComponent(named[1]) : "report.xlsx";
	link.click();
	setTimeout(() => URL.revokeObjectURL(link.href), 60000);
}

async function serverMessage(response) {
	try {
		const { _server_messages } = await response.json();
		return JSON.parse(JSON.parse(_server_messages)[0]).message;
	} catch {
		return "The Excel file couldn't be made. Try again.";
	}
}
