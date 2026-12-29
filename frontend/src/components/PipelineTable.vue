<template>
	<section
		ref="box"
		class="panel table-box"
		:class="tooWide ? 'overflow-x-auto overflow-y-hidden' : 'overflow-clip'"
	>
		<table ref="table" class="w-full text-left text-sm">
			<thead class="pinned-head">
				<tr>
					<th
						v-for="column in columns"
						:key="column.field"
						:class="[
							column.share && `share-${column.share}`,
							column.right && 'text-right',
						]"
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
						<span v-if="column.sort === false">{{ column.label }}</span>
						<button
							v-else
							type="button"
							class="gap-1 font-semibold hover:bg-surface-gray-2 hover:text-ink-gray-9"
							:class="[
								sort === column.field && 'text-ink-gray-9',
								column.right && 'justify-end',
							]"
							@click="emit('sort', column.field)"
						>
							{{ column.label }}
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
						:class="[
							column.share && `share-${column.share}`,
							column.right && 'text-right',
						]"
					>
						<template v-if="column.main">
							<button
								type="button"
								class="block truncate rounded-control text-left text-base font-semibold text-ink-gray-9"
								:title="row.title"
								@click.stop="emit('open', row)"
							>
								{{ row.title }}
							</button>
							<span class="block truncate text-ink-gray-6" :title="second(row)">{{
								second(row)
							}}</span>
						</template>
						<span
							v-else-if="column.field === 'status'"
							class="stage inline-block truncate rounded-full px-2 py-0.5 align-middle text-xs font-medium"
							:class="TONE_CLASSES[tone(row.status)]"
							:title="row.status"
							>{{ row.status }}</span
						>
						<StatusBadge
							v-else-if="column.field === 'follow_up' && followUp(row)"
							:badge="followUp(row)"
						/>
						<span
							v-else
							class="block tabular-nums"
							:class="[
								text(column.field, row) ? 'text-ink-gray-8' : 'text-ink-gray-4',
								column.share && 'truncate',
							]"
							:title="hover(column.field, row)"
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
// columns are as wide as what they hold; the lesser ones go when it is tight.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import LucideArrowDown from "~icons/lucide/arrow-down";
import LucideArrowUp from "~icons/lucide/arrow-up";
import StatusBadge from "@/components/StatusBadge.vue";
import { TONE_CLASSES, cardBadge, dueText, longDate, rupees, wholeMoney } from "@/utils/format";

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

// `share`: a name, which takes the free width and is cut short when there is little; the other columns
// are as wide as what they hold. `drop`: the order columns leave in when they don't all fit.
const all = computed(() =>
	(isDeal.value
		? [
				{ field: "organization", label: "Customer", main: true, share: "main" },
				{ field: "status", label: "Stage" },
				{ field: "deal_value", label: "Value", right: true },
				props.showOwner && { field: "deal_owner", label: "Owner", share: "name" },
				{ field: "territory", label: "Territory", share: "name", drop: 1 },
				{ field: "expected_closure_date", label: "Closing", drop: 3 },
				{ field: "follow_up", label: "Follow-up", sort: false },
				{ field: "modified", label: "Updated", drop: 2 },
		  ]
		: [
				{ field: "lead_name", label: "Lead", main: true, share: "main" },
				{ field: "status", label: "Status" },
				{ field: "mobile_no", label: "Mobile", sort: false },
				props.showOwner && { field: "lead_owner", label: "Owner", share: "name" },
				{ field: "territory", label: "Territory", share: "name", drop: 2 },
				{ field: "source", label: "Source", share: "name", drop: 1 },
				{ field: "follow_up", label: "Follow-up", sort: false },
				{ field: "creation", label: "Created", drop: 3 },
		  ]
	).filter(Boolean)
);
const LAST_DROP = 3;
const dropped = ref(0);
// not even the last few fit: only then does the box scroll sideways, which unpins the headings
const tooWide = ref(false);
const columns = computed(() => all.value.filter((c) => !c.drop || c.drop > dropped.value));

// every column that fits: all of them, then one fewer until the table is no wider than its box
const box = ref(null);
const table = ref(null);
let latest = 0;
async function fit() {
	const ticket = ++latest;
	dropped.value = 0;
	await nextTick();
	const over = () => box.value && table.value.offsetWidth > box.value.clientWidth;
	while (ticket === latest && over() && dropped.value < LAST_DROP) {
		dropped.value++;
		await nextTick();
	}
	if (ticket === latest) tooWide.value = Boolean(over());
}
let width = 0;
const observer = new ResizeObserver(([entry]) => {
	if (entry.contentRect.width === width) return;
	width = entry.contentRect.width;
	fit();
});
onMounted(() => observer.observe(box.value));
onBeforeUnmount(() => observer.disconnect());
watch([all, () => props.rows.length, () => props.rows, () => props.sort], fit);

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
// another currency's deal says what it counts for in the totals
function hover(field, row) {
	const foreign = field === "deal_value" && row.deal_value && (row.currency || "INR") !== "INR";
	const shown = text(field, row) || undefined;
	return foreign ? `${shown}, counted as ${rupees(row.base_value)}` : shown;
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
	--main: 13.5rem;
	--name: 8.25rem;
	--stage: 13rem;
}
td {
	@apply px-2.5 py-2.5 align-middle first:pl-4 last:pr-4;
}
th,
td {
	width: 1px;
	white-space: nowrap;
}
/* the whole heading sorts, not only its word: an easy target for a finger */
th {
	@apply p-0 font-semibold;
}
th > * {
	@apply flex w-full items-center px-2.5;
	min-height: 2.5rem;
}
th:first-child > * {
	@apply pl-4;
}
th:last-child > * {
	@apply pr-4;
}
@media (pointer: coarse) {
	th > * {
		min-height: 2.75rem;
	}
}
/* the free width goes to the names, most of it to the customer's */
.share-main {
	width: auto;
}
.share-name {
	width: 13%;
}
th.share-main > * {
	min-width: var(--main);
}
th.share-name > * {
	min-width: var(--name);
}
/* a long name never widens its column: it fills what the column has */
td.share-main > *,
td.share-name > * {
	width: 0;
	min-width: 100%;
}
.stage {
	max-width: var(--stage);
}
@container (max-width: 48rem) {
	table {
		--main: 9rem;
		--name: 6.25rem;
		--stage: 7.5rem;
	}
	th > *,
	td {
		@apply px-2;
	}
}
</style>
