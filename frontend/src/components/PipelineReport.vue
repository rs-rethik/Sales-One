<template>
	<section class="panel overflow-clip">
		<header class="flex flex-wrap items-center gap-2 px-4 py-3">
			<label for="report-group" class="text-sm font-medium text-ink-gray-7">Group by</label>
			<select
				id="report-group"
				class="field !w-auto"
				:value="report.group_by"
				@change="emit('group', $event.target.value)"
			>
				<option v-for="[field, label] in GROUPS[doctype]" :key="field" :value="field">
					{{ label }}
				</option>
			</select>
			<router-link
				:to="{ name: 'Reports' }"
				class="tap flex items-center gap-1.5 rounded-control px-2 py-1.5 text-sm font-medium text-brand-ink hover:bg-surface-gray-2"
			>
				<LucideSparkles class="size-4" aria-hidden="true" /> Build your own report
			</router-link>
			<div
				v-if="isDeal"
				class="ml-auto flex items-center gap-1"
				role="radiogroup"
				aria-label="Bars show"
			>
				<button
					v-for="[value, label] in [
						['count', 'Number'],
						['value', 'Value'],
					]"
					:key="value"
					type="button"
					role="radio"
					:aria-checked="measure === value"
					class="tap rounded-full px-3 py-1.5 text-sm font-medium"
					:class="
						measure === value
							? 'bg-brand-soft text-brand-ink'
							: 'text-ink-gray-6 hover:bg-surface-gray-2'
					"
					@click="measure = value"
				>
					{{ label }}
				</button>
			</div>
		</header>
		<table class="w-full table-fixed text-left text-sm">
			<thead class="pinned-head">
				<tr>
					<th class="w-[34%]">{{ groupLabel }}</th>
					<th><span class="sr-only">Share</span></th>
					<th class="w-20 text-right">{{ isDeal ? "Deals" : "Leads" }}</th>
					<th class="w-28 whitespace-nowrap text-right">
						% of {{ measured === "value" ? "value" : isDeal ? "deals" : "leads" }}
					</th>
					<th v-if="isDeal" class="w-36 text-right">Value</th>
				</tr>
			</thead>
			<tbody>
				<tr
					v-for="row in sorted"
					:key="row.key"
					class="cursor-pointer border-t border-outline-gray-1 hover:bg-surface-gray-1"
					@click="emit('pick', row)"
				>
					<td>
						<button
							type="button"
							class="block max-w-full truncate rounded-control text-left text-base font-medium"
							:class="row.key ? 'text-ink-gray-9' : 'text-ink-gray-5'"
							:title="`Show ${name(row)} in the list`"
							@click.stop="emit('pick', row)"
						>
							{{ name(row) }}
						</button>
					</td>
					<td>
						<span class="block h-2 overflow-hidden rounded-pill bg-surface-gray-2">
							<span
								class="block h-full rounded-pill bg-brand"
								:style="{ width: `${bar(row)}%` }"
							/>
						</span>
					</td>
					<td class="text-right tabular-nums">
						{{ row.count.toLocaleString("en-IN") }}
					</td>
					<td class="text-right tabular-nums text-ink-gray-6">{{ share(row) }}</td>
					<td v-if="isDeal" class="text-right tabular-nums">
						{{ row.value ? rupees(row.value) : "–" }}
					</td>
				</tr>
			</tbody>
			<tfoot
				v-if="report.rows.length"
				class="border-t border-outline-gray-3 bg-surface-gray-1 font-semibold text-ink-gray-9"
			>
				<tr>
					<td colspan="2">Total</td>
					<td class="text-right tabular-nums">
						{{ report.count.toLocaleString("en-IN") }}
					</td>
					<td class="text-right">100%</td>
					<td v-if="isDeal" class="text-right tabular-nums">
						{{ rupees(report.value) }}
					</td>
				</tr>
			</tfoot>
		</table>
		<p
			v-if="!report.rows.length"
			class="border-t border-outline-gray-1 px-4 py-10 text-center text-base text-ink-gray-6"
		>
			<slot name="empty" />
		</p>
	</section>
</template>

<script setup>
// The Pipeline added up by stage, owner, territory and so on. A row opens its records in the list.
import dayjs from "dayjs";
import { computed } from "vue";
import { rupees } from "@/utils/format";
import { listOf } from "@/utils/pipelineView";

const props = defineProps({
	doctype: { type: String, required: true },
	report: { type: Object, required: true },
});
const emit = defineEmits(["group", "pick"]);

const GROUPS = {
	"CRM Deal": [
		["status", "Stage"],
		["deal_owner", "Owner"],
		["territory", "Territory"],
		["source", "Source"],
		["industry", "Industry"],
		["expected_closure_date", "Closing month"],
		["creation", "Month created"],
	],
	"CRM Lead": [
		["status", "Status"],
		["lead_owner", "Owner"],
		["territory", "Territory"],
		["source", "Source"],
		["lead_temperature", "Temperature"],
		["industry", "Industry"],
		["creation", "Month created"],
	],
};
const isDeal = computed(() => props.doctype === "CRM Deal");
const byMonth = computed(() =>
	["expected_closure_date", "creation"].includes(props.report.group_by)
);
const groupLabel = computed(
	() => GROUPS[props.doctype].find(([field]) => field === props.report.group_by)?.[1]
);
// kept with the grouping: this is made anew each time the report loads
const measure = computed({
	get: () => listOf(props.doctype).measure,
	set: (value) => (listOf(props.doctype).measure = value),
});
const measured = computed(() => (isDeal.value ? measure.value : "count"));
// the biggest first, by what the bars show; months stay in their order
const sorted = computed(() =>
	byMonth.value
		? props.report.rows
		: [...props.report.rows].sort((a, b) => b[measured.value] - a[measured.value])
);
const top = computed(() => Math.max(1, ...props.report.rows.map((row) => row[measured.value])));

const name = (row) =>
	!row.key
		? "Not filled in"
		: byMonth.value
		? dayjs(`${row.key}-01`).format("MMM YYYY")
		: row.label;
const bar = (row) =>
	row[measured.value] ? Math.max(1, (100 * row[measured.value]) / top.value) : 0;
function share(row) {
	const all = props.report[measured.value];
	const part = all ? (100 * row[measured.value]) / all : 0;
	return part && part < 1 ? "<1%" : `${Math.round(part)}%`;
}
</script>

<style scoped>
th {
	@apply px-2.5 py-2.5 font-semibold first:pl-4 last:pr-4;
}
td {
	@apply px-2.5 py-3 align-middle first:pl-4 last:pr-4;
}
</style>
