<template>
	<section
		v-for="order in orders"
		:key="order.name"
		class="panel flex flex-col gap-2.5 px-4 py-3.5"
	>
		<div class="flex flex-wrap items-center gap-x-3 gap-y-1">
			<h2 class="text-base font-semibold text-ink-gray-9">
				Delivery
				<router-link
					v-if="!own"
					:to="{ name: 'Order', params: { name: order.name } }"
					class="ml-1 font-medium text-brand-ink hover:underline"
					>{{ order.name }}</router-link
				>
			</h2>
			<StatusBadge :badge="badge(order)" />
			<span class="ml-auto text-lg font-semibold tabular-nums text-ink-gray-9"
				>{{ order.percent }}%</span
			>
		</div>
		<div
			class="h-2.5 overflow-hidden rounded-pill bg-surface-gray-3"
			role="progressbar"
			aria-valuemin="0"
			aria-valuemax="100"
			:aria-valuenow="order.percent"
			:aria-label="`Delivered on ${order.name}`"
		>
			<div
				class="h-full rounded-pill transition-[width] duration-500"
				:class="order.closed && !order.complete ? 'bg-surface-gray-5' : 'bg-brand'"
				:style="{ width: `${order.percent}%` }"
			/>
		</div>
		<p class="flex flex-wrap gap-x-2 text-sm text-ink-gray-6">
			<span class="tabular-nums text-ink-gray-8">{{ totals(order) }} delivered</span>
			<span v-if="order.lines.length > 1"
				>· {{ order.lines.filter((line) => line.complete).length }} of
				{{ order.lines.length }} items complete</span
			>
			<span v-if="over(order)" class="text-ink-amber-8">· {{ over(order) }}</span>
			<span v-if="order.last_invoice"
				>· last invoice {{ dayjs(order.last_invoice).format("D MMM YYYY") }}</span
			>
			<!-- the order's own page has its items under this -->
			<button
				v-if="!own && order.lines.length > 1"
				type="button"
				class="tap ml-auto flex items-center gap-1 font-medium text-brand-ink"
				:aria-expanded="open.has(order.name)"
				@click="toggle(order.name)"
			>
				{{ open.has(order.name) ? "Hide items" : "Show items" }}
				<LucideChevronDown
					class="size-4 transition-transform"
					:class="open.has(order.name) && 'rotate-180'"
				/>
			</button>
		</p>
		<ul v-if="open.has(order.name)" class="flex flex-col border-t border-outline-gray-1">
			<li
				v-for="(line, index) in order.lines"
				:key="index"
				class="flex items-start gap-3 border-b border-outline-gray-1 py-2 text-sm last:border-b-0 last:pb-0"
			>
				<LucideCircleCheck
					v-if="line.complete"
					class="mt-0.5 size-4 shrink-0 text-success"
					aria-label="Delivered"
				/>
				<LucideCircle
					v-else
					class="mt-0.5 size-4 shrink-0 text-ink-gray-4"
					aria-hidden="true"
				/>
				<ItemText :item="line" class="flex-1" />
				<span class="shrink-0 text-right tabular-nums text-ink-gray-7">
					{{ plain(line.delivered) }} of {{ quantity(line.ordered, line.uom) }}
					<span v-if="line.over" class="block text-ink-amber-8">more than ordered</span>
				</span>
			</li>
		</ul>
	</section>
</template>

<script setup>
// How much of each Sales Order has been delivered, from its Sales Invoices: a deal's orders, or the one
// order on its own page. A line within 5% of its quantity counts as delivered (sales_one/order_progress.py).
import dayjs from "dayjs";
import { reactive } from "vue";
import ItemText from "@/components/ItemText.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { quantity } from "@/utils/format";

defineProps({
	orders: { type: Array, required: true },
	// on the order's own page, which already shows its number
	own: { type: Boolean, default: false },
});

const open = reactive(new Set());
const toggle = (name) => (open.has(name) ? open.delete(name) : open.add(name));
const plain = (value) => quantity(value).trim();

// more than 5% over; with one item on the order there is nothing to count
function over(order) {
	const count = order.lines.filter((line) => line.over).length;
	if (!count) return "";
	if (order.lines.length === 1) return "more than ordered";
	return `${count} ${count === 1 ? "item" : "items"} more than ordered`;
}

function badge(order) {
	if (order.docstatus === 0) return { text: "Draft order", tone: "gray" };
	if (order.complete) return { text: "Delivered", tone: "green" };
	if (order.closed) return { text: "Order closed", tone: "gray" };
	if (order.percent || order.last_invoice) return { text: "Partly delivered", tone: "amber" };
	return { text: "Not delivered yet", tone: "gray" };
}

// "260.3 of 325 Kgs", for each unit on the order
function totals(order) {
	const units = new Map();
	for (const line of order.lines) {
		const sum = units.get(line.uom) || { ordered: 0, delivered: 0 };
		sum.ordered += line.ordered;
		sum.delivered += line.delivered;
		units.set(line.uom, sum);
	}
	return [...units]
		.map(([uom, sum]) => `${plain(sum.delivered)} of ${quantity(sum.ordered, uom)}`)
		.join(", ");
}
</script>
