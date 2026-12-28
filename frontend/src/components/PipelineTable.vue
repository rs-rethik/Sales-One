<template>
	<section class="panel table-box overflow-hidden">
		<table class="w-full table-fixed text-left text-sm">
			<thead class="bg-surface-gray-1 text-ink-gray-6">
				<tr>
					<th
						v-for="column in columns"
						:key="column.field"
						:class="[column.width, column.hide, column.right && 'text-right']"
						:aria-sort="
							column.sort === false
								? undefined
								: sort !== column.field
								? 'none'
								: descending
								? 'descending'
								: 'ascending'
						"
					>
						<template v-if="column.sort === false">{{ column.label }}</template>
						<button
							v-else
							type="button"
							class="inline-flex max-w-full items-center gap-1 rounded-control font-semibold hover:text-ink-gray-9"
							:class="sort === column.field && 'text-ink-gray-9'"
							@click="emit('sort', column.field)"
						>
							<span class="truncate">{{ column.label }}</span>
							<component
								:is="descending ? LucideArrowDown : LucideArrowUp"
								v-if="sort === column.field"
								class="size-3.5 shrink-0"
								aria-hidden="true"
							/>
						</button>
					</th>
				</tr>
			</thead>
			<tbody>
				<tr
					v-for="row in rows"
					:key="row.name"
					class="cursor-pointer border-t border-outline-gray-1 hover:bg-surface-gray-1"
					@click="emit('open', row)"
				>
					<td
						v-for="column in columns"
						:key="column.field"
						:class="[column.hide, column.right && 'text-right tabular-nums']"
					>
						<template v-if="column.main">
							<button
								type="button"
								class="block max-w-full truncate rounded-control text-left text-base font-semibold text-ink-gray-9"
								@click.stop="emit('open', row)"
							>
								{{ row.title }}
							</button>
							<span class="block truncate text-ink-gray-6">{{ second(row) }}</span>
						</template>
						<span
							v-else-if="column.field === 'status'"
							class="inline-block max-w-full truncate rounded-full px-2 py-0.5 align-middle text-xs font-medium"
							:class="TONE_CLASSES[tone(row.status)]"
							:title="row.status"
							>{{ row.status }}</span
						>
						<StatusBadge
							v-else-if="column.field === 'follow_up'"
							:badge="followUp(row)"
						/>
						<span
							v-else
							class="block truncate"
							:class="
								text(column.field, row) ? 'text-ink-gray-8' : 'text-ink-gray-4'
							"
							:title="text(column.field, row) || undefined"
							>{{ text(column.field, row) || "–" }}</span
						>
					</td>
				</tr>
			</tbody>
		</table>
		<p
			v-if="!rows.length"
			class="border-t border-outline-gray-1 px-4 py-10 text-center text-base text-ink-gray-6"
		>
			<slot name="empty" />
		</p>
		<div
			v-else
			class="flex items-center justify-between gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-sm text-ink-gray-6"
		>
			<span class="tabular-nums"
				>{{ rows.length.toLocaleString("en-IN") }} of
				{{ count.toLocaleString("en-IN") }}</span
			>
			<Button v-if="rows.length < count" :loading="busy" @click="emit('more')"
				>Show more</Button
			>
		</div>
	</section>
</template>

<script setup>
// The Pipeline as a list: a row for each deal or lead, sorted by a tap on a column's name. The
// columns share the width and the lesser ones go when it is tight, so it never scrolls sideways.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed } from "vue";
import LucideArrowDown from "~icons/lucide/arrow-down";
import LucideArrowUp from "~icons/lucide/arrow-up";
import StatusBadge from "@/components/StatusBadge.vue";
import { TONE_CLASSES, cardBadge, dueText, longDate, wholeMoney } from "@/utils/format";

const props = defineProps({
	doctype: { type: String, required: true },
	rows: { type: Array, required: true },
	count: { type: Number, required: true },
	stages: { type: Object, default: () => ({}) },
	days: { type: Number, default: 0 },
	showOwner: { type: Boolean, default: false },
	sort: { type: String, required: true },
	descending: { type: Boolean, default: true },
	busy: { type: Boolean, default: false },
});
const emit = defineEmits(["open", "sort", "more"]);
const isDeal = computed(() => props.doctype === "CRM Deal");

const columns = computed(() =>
	(isDeal.value
		? [
				{ field: "organization", label: "Customer", main: true, width: "w-[24%]" },
				{ field: "status", label: "Stage", width: "w-[21%]" },
				{ field: "deal_value", label: "Value", right: true },
				props.showOwner && { field: "deal_owner", label: "Owner" },
				{ field: "territory", label: "Territory", hide: "low" },
				{ field: "expected_closure_date", label: "Closing", hide: "mid" },
				{ field: "follow_up", label: "Follow-up", sort: false },
				{ field: "modified", label: "Updated", hide: "low" },
		  ]
		: [
				{ field: "lead_name", label: "Lead", main: true, width: "w-[24%]" },
				{ field: "status", label: "Status", width: "w-[20%]" },
				{ field: "mobile_no", label: "Mobile", sort: false },
				props.showOwner && { field: "lead_owner", label: "Owner" },
				{ field: "territory", label: "Territory", hide: "low" },
				{ field: "source", label: "Source", hide: "low" },
				{ field: "follow_up", label: "Follow-up", sort: false },
				{ field: "creation", label: "Created", hide: "mid" },
		  ]
	).filter(Boolean)
);

const TONES = { Won: "green", Lost: "red", "On Hold": "amber", Ongoing: "blue" };
const tone = (status) => TONES[props.stages[status]] || "gray";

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
function text(field, row) {
	if (field === "deal_value") return row.deal_value && wholeMoney(row.deal_value, row.currency);
	if (field === "deal_owner" || field === "lead_owner") return row.owner_name;
	if (["expected_closure_date", "creation", "modified"].includes(field))
		return (
			row[field] &&
			(dayjs(row[field]).isSame(dayjs(), "year")
				? dayjs(row[field]).format("D MMM")
				: longDate(row[field]))
		);
	return row[field];
}
</script>

<style scoped>
.table-box {
	container-type: inline-size;
}
th {
	@apply px-2.5 py-2.5 font-semibold first:pl-4 last:pr-4;
}
td {
	@apply px-2.5 py-2.5 align-middle first:pl-4 last:pr-4;
}
@container (max-width: 60rem) {
	.low {
		display: none;
	}
}
@container (max-width: 44rem) {
	.mid {
		display: none;
	}
}
</style>
