<template>
	<DataTable
		:columns="columns"
		:rows="rows"
		:count="count"
		:noun="isDeal ? 'deals' : 'leads'"
		:total="total"
		:sort="sort"
		:descending="descending"
		:size="size"
		:busy="busy"
		@open="(row) => emit('open', row)"
		@sort="(field) => emit('sort', field)"
		@size="(value) => emit('size', value)"
		@more="emit('more')"
	>
		<template #empty><slot name="empty" /></template>
	</DataTable>
</template>

<script setup>
// The Pipeline as a list: a row for each deal or lead (DataTable).
import { computed } from "vue";
import DataTable from "@/components/DataTable.vue";
import { cardBadge, dueText, rupees, shortDate, wholeMoney } from "@/utils/format";

const props = defineProps({
	doctype: { type: String, required: true },
	rows: { type: Array, required: true },
	count: { type: Number, required: true },
	total: { type: Object, default: null },
	// each stage's type, in the stages' order
	stages: { type: Object, default: () => ({}) },
	days: { type: Number, default: 0 },
	showOwner: { type: Boolean, default: false },
	sort: { type: String, required: true },
	descending: { type: Boolean, default: true },
	size: { type: Number, default: 0 },
	busy: { type: Boolean, default: false },
});
const emit = defineEmits(["open", "sort", "size", "more"]);
const isDeal = computed(() => props.doctype === "CRM Deal");

const stage = (label) => ({
	field: "status",
	label,
	kind: "badge",
	dot: true,
	badge: (row) => ({ text: row.status, tone: tone(row.status) }),
});
const main = (field, label) => ({
	field,
	label,
	kind: "main",
	share: "main",
	text: (row) => row.title,
	second,
});
const owner = (field) => ({
	field,
	label: "Owner",
	kind: "person",
	share: "name",
	text: (row) => row.owner_name,
});
const territory = (drop) => ({
	field: "territory",
	label: "Territory",
	share: "name",
	drop,
	text: (row) => row.territory,
});
const date = (field, label, drop) => ({
	field,
	label,
	drop,
	text: (row) => shortDate(row[field]),
});
const follow = {
	field: "follow_up",
	label: "Follow-up",
	kind: "badge",
	sort: false,
	badge: followUp,
};

const columns = computed(() =>
	(isDeal.value
		? [
				main("organization", "Customer"),
				stage("Stage"),
				{
					field: "deal_value",
					label: "Value",
					right: true,
					strong: true,
					text: value,
					hover,
				},
				props.showOwner && owner("deal_owner"),
				territory(1),
				date("expected_closure_date", "Closing", 3),
				follow,
				date("modified", "Updated", 2),
		  ]
		: [
				main("lead_name", "Lead"),
				stage("Status"),
				{
					field: "mobile_no",
					label: "Mobile",
					sort: false,
					text: (row) => row.mobile_no,
				},
				props.showOwner && owner("lead_owner"),
				territory(2),
				{
					field: "source",
					label: "Source",
					share: "name",
					drop: 1,
					text: (row) => row.source,
				},
				follow,
				date("creation", "Created", 3),
		  ]
	).filter(Boolean)
);

// green for won and for the last stage before it
const TONES = { Won: "green", Lost: "red", "On Hold": "amber", Ongoing: "blue" };
const lastStage = computed(() =>
	Object.keys(props.stages).findLast((name) => props.stages[name] === "Ongoing")
);
const tone = (status) =>
	isDeal.value && status === lastStage.value ? "green" : TONES[props.stages[status]] || "gray";

function second(row) {
	const other = isDeal.value ? row.lead_name : row.organization;
	return [other !== row.title && other, row.name].filter(Boolean).join(" · ");
}
function followUp(row) {
	return (
		cardBadge(row, props.days) ||
		(row.next_due ? { text: dueText(row.next_due), tone: "blue" } : null)
	);
}
function value(row) {
	return row.deal_value ? wholeMoney(row.deal_value, row.currency) : "";
}
// another currency's deal says what it counts for in the totals
function hover(row) {
	const foreign = row.deal_value && (row.currency || "INR") !== "INR";
	return foreign ? `${value(row)}, counted as ${rupees(row.base_value)}` : value(row);
}
</script>
