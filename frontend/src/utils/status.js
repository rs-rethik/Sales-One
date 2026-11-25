// A sales person's status during the day (Sales Status Change). The values match the doctype.
export const STATUSES = [
	{ value: "Field", label: "Field", hint: "Out visiting customers", dot: "bg-surface-green-6" },
	{
		value: "Office",
		label: "Office",
		hint: "Working from the office",
		dot: "bg-surface-blue-6",
	},
	{
		value: "Customer First",
		label: "Customer first",
		hint: "Going straight to a customer",
		dot: "bg-surface-amber-6",
	},
	{
		value: "Work From Home",
		label: "From home",
		hint: "Calls and follow-ups",
		dot: "bg-surface-violet-6",
	},
];

export const OFF_DUTY = { value: "", label: "Off duty", hint: "", dot: "bg-surface-gray-5" };

export function statusOf(value) {
	return STATUSES.find((s) => s.value === value) || OFF_DUTY;
}
