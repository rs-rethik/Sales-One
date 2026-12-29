<template>
	<div class="desk flex flex-col gap-4">
		<!-- how far along it is: a step for each stage up to the won ones -->
		<section v-if="step >= 0" class="panel flex flex-col gap-2 px-4 py-3">
			<p class="flex flex-wrap items-baseline gap-x-2 text-sm text-ink-gray-6">
				<span class="text-base font-semibold text-ink-gray-9">{{ record.status }}</span>
				Step {{ step + 1 }} of {{ steps.length }}
				<span v-if="steps[step + 1]" class="ml-auto truncate"
					>Next: {{ steps[step + 1].name }}</span
				>
			</p>
			<ol class="flex gap-1" aria-hidden="true">
				<li
					v-for="(stage, index) in steps"
					:key="stage.name"
					class="h-1.5 flex-1 rounded-pill"
					:class="index <= step ? 'bg-brand' : 'bg-surface-gray-3'"
					:title="stage.name"
				/>
			</ol>
		</section>

		<dl class="panel figures">
			<div v-for="figure in figures" :key="figure.label" class="min-w-0 px-4 py-3">
				<dt class="text-sm text-ink-gray-6">{{ figure.label }}</dt>
				<dd
					class="truncate text-lg font-semibold tabular-nums"
					:class="
						figure.late
							? 'text-danger'
							: figure.value
							? 'text-ink-gray-9'
							: 'text-ink-gray-4'
					"
					:title="figure.value || undefined"
				>
					{{ figure.value || "–" }}
				</dd>
				<dd v-if="figure.note" class="truncate text-sm text-ink-gray-6">
					{{ figure.note }}
				</dd>
			</div>
		</dl>

		<div class="columns">
			<div class="flex min-w-0 flex-col gap-4">
				<SectionCard
					class="overflow-clip"
					title="Products"
					:count="record.products.length"
				>
					<template v-if="record.can_edit" #actions>
						<button type="button" class="card-action tap" @click="emit('products')">
							<LucidePencil v-if="record.products.length" class="size-4" />
							<LucidePlus v-else class="size-4" />
							{{ record.products.length ? "Change" : "Add products" }}
						</button>
					</template>
					<p v-if="!record.products.length" class="px-4 pb-4 text-base text-ink-gray-6">
						No products yet.
					</p>
					<table v-else class="w-full text-left text-sm">
						<thead class="bg-surface-gray-1 text-ink-gray-6">
							<tr>
								<th class="w-full">Fabric</th>
								<th class="text-right">Qty</th>
								<th class="text-right">Rate</th>
								<th class="text-right">Amount</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="(row, index) in record.products"
								:key="index"
								class="border-t border-outline-gray-1"
							>
								<td class="!whitespace-normal [overflow-wrap:anywhere]">
									<span class="block text-base font-medium text-ink-gray-9">{{
										row.commercial_name || row.product_name
									}}</span>
									<span class="text-ink-gray-6">{{ row.item_code }}</span>
								</td>
								<td class="text-right">
									{{ row.qty ? quantity(row.qty, row.uom) : "–" }}
								</td>
								<td class="text-right">
									{{ row.rate ? exactMoney(row.rate, record.currency) : "–" }}
								</td>
								<td class="text-right font-medium text-ink-gray-9">
									{{
										row.amount ? exactMoney(row.amount, record.currency) : "–"
									}}
								</td>
							</tr>
						</tbody>
						<tfoot v-if="record.products_total">
							<tr class="border-t border-outline-gray-2 bg-surface-gray-1">
								<td class="font-semibold text-ink-gray-9">Total before tax</td>
								<td class="text-right font-semibold">{{ totalQty }}</td>
								<td />
								<td class="text-right text-base font-bold text-ink-gray-9">
									{{ exactMoney(record.products_total, record.currency) }}
								</td>
							</tr>
						</tfoot>
					</table>
				</SectionCard>

				<SectionCard
					:title="isDeal ? 'Quotations and orders' : 'Quotations'"
					:count="record.quotes.length"
					:subtitle="record.quotes.length ? 'Everything for this customer' : ''"
				>
					<RecordQuotes :record="record" />
				</SectionCard>

				<SectionCard title="Activity">
					<div class="px-4 pb-2 pt-1"><TimeLine :items="record.timeline" /></div>
				</SectionCard>
			</div>

			<div class="flex min-w-0 flex-col gap-4">
				<div class="soon flex flex-col gap-4">
					<slot name="next" />
					<section v-if="record.tasks.length > 1" class="panel flex flex-col gap-2 p-4">
						<h2 class="text-sm font-semibold text-ink-gray-8">Also planned</h2>
						<p
							v-for="task in record.tasks.slice(1)"
							:key="task.name"
							class="flex items-baseline gap-3 text-base text-ink-gray-9"
						>
							<span class="min-w-0 flex-1">{{ task.title }}</span>
							<span v-if="task.due_date" class="shrink-0 text-sm text-ink-gray-6">{{
								dueText(task.due_date)
							}}</span>
						</p>
					</section>
				</div>

				<SectionCard title="Details">
					<template v-if="canEditDetails && !record.converted" #actions>
						<button type="button" class="card-action tap" @click="emit('edit')">
							<LucidePencil class="size-4" /> Edit
						</button>
					</template>
					<dl class="grid grid-cols-[auto_1fr] gap-x-5 gap-y-2 px-4 pb-4 text-base">
						<template v-for="item in details" :key="item.label">
							<dt class="text-ink-gray-6">{{ item.label }}</dt>
							<dd class="min-w-0 break-words text-ink-gray-9">
								<a
									v-if="LINKS[item.label]"
									:href="LINKS[item.label] + item.value"
									class="text-brand-ink hover:underline"
									>{{ item.value }}</a
								>
								<template v-else>{{ item.value }}</template>
							</dd>
						</template>
					</dl>
				</SectionCard>

				<SectionCard title="Team">
					<template v-if="record.can_reassign" #actions>
						<button type="button" class="card-action tap" @click="emit('people')">
							<LucidePencil class="size-4" /> Change
						</button>
					</template>
					<ul class="flex flex-col gap-2 px-4 pb-4">
						<li
							v-for="person in record.people"
							:key="person.name"
							class="flex items-center gap-2.5"
						>
							<InitialsAvatar :name="person.full_name" size="sm" />
							<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
								person.full_name
							}}</span>
							<span v-if="person.is_owner" class="text-sm text-ink-gray-6"
								>Owner</span
							>
						</li>
						<li v-if="!record.people.length" class="text-base text-ink-gray-6">
							Nobody works on it yet.
						</li>
					</ul>
				</SectionCard>

				<SectionCard
					title="Files"
					:count="record.files.length + (record.more_in_chat || 0)"
					class="overflow-clip"
				>
					<RecordFiles :record="record" @added="emit('added')" />
				</SectionCard>
			</div>
		</div>
	</div>
</template>

<script setup>
// A deal or lead on a tablet or laptop: all of it on one page, where a phone has tabs (Record.vue). The
// work is on the left (products, quotations, what happened), who and what next on the right; when the
// page is narrow (the chat is open on a small laptop) the two go one under the other.
import dayjs from "dayjs";
import { computed } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import RecordFiles from "@/components/RecordFiles.vue";
import RecordQuotes from "@/components/RecordQuotes.vue";
import SectionCard from "@/components/SectionCard.vue";
import TimeLine from "@/components/TimeLine.vue";
import { dueText, exactMoney, longDate, quantity, wholeMoney } from "@/utils/format";

const props = defineProps({
	record: { type: Object, required: true },
	// [{ label, value }], as the phone's Details tab lists them
	details: { type: Array, required: true },
	canEditDetails: { type: Boolean, default: false },
});
const emit = defineEmits(["products", "edit", "people", "added"]);
const LINKS = { Mobile: "tel:", Email: "mailto:" };
const isDeal = computed(() => props.record.doctype === "CRM Deal");

// a lost or held record is on no step
const steps = computed(() =>
	props.record.stages.filter((stage) => ["Open", "Ongoing", "Won"].includes(stage.type))
);
const step = computed(() => steps.value.findIndex((s) => s.name === props.record.status));

// one figure only when every line is in the same unit
const totalQty = computed(() => {
	const rows = props.record.products;
	const units = new Set(rows.map((row) => row.uom));
	const sum = rows.reduce((total, row) => total + (Number(row.qty) || 0), 0);
	return units.size === 1 && sum ? quantity(sum, [...units][0]) : "";
});

const figures = computed(() => {
	const r = props.record;
	const task = r.next_task;
	const closing = r.expected_closure_date;
	const open = !["Won", "Lost"].includes(r.stages.find((s) => s.name === r.status)?.type);
	const follow = {
		label: "Next follow-up",
		value: task?.due_date ? dueText(task.due_date) : task ? "No date" : "",
		note: task?.title,
		late: task?.due_date && dayjs(task.due_date).isBefore(dayjs(), "day"),
	};
	if (!isDeal.value)
		return [
			{ label: "Temperature", value: r.lead_temperature },
			{ label: "Source", value: r.source },
			follow,
			{ label: "Created", value: longDate(r.creation) },
		];
	const value = r.deal_value || r.products_total;
	return [
		{
			label: "Value",
			value: value && wholeMoney(value, r.currency),
			note: !r.deal_value && value ? "From its products" : "",
		},
		{ label: "Quantity", value: totalQty.value },
		{
			label: "Expected closing",
			value: closing && longDate(closing),
			late: open && closing && dayjs(closing).isBefore(dayjs(), "day"),
		},
		follow,
	];
});
</script>

<style scoped>
.desk {
	container-type: inline-size;
}
.figures {
	display: grid;
	grid-template-columns: repeat(4, minmax(0, 1fr));
}
.figures > * + * {
	border-left: 1px solid var(--outline-gray-1);
}
.columns {
	display: grid;
	gap: 1rem;
	align-items: start;
}
@container (min-width: 52rem) {
	.columns {
		grid-template-columns: minmax(0, 1.9fr) minmax(18rem, 1fr);
	}
}
/* one column: what's next, then the work, then who it is for */
@container (max-width: 51.99rem) {
	.columns > * {
		display: contents;
	}
	.soon {
		order: -1;
	}
}
.card-action {
	@apply flex shrink-0 items-center gap-1.5 rounded-control px-2 py-1 text-sm font-medium text-brand-ink hover:bg-surface-gray-2;
}
th,
td {
	@apply whitespace-nowrap px-3 py-2.5 align-top tabular-nums first:pl-4 last:pr-4;
}
th {
	@apply py-2 font-semibold;
}
</style>
