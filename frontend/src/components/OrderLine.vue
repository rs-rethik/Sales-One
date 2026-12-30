<template>
	<span v-if="facts" class="text-sm text-ink-gray-6">{{ facts }}</span>
	<span v-if="delivered" class="mt-1.5 flex w-full max-w-sm flex-col gap-1">
		<span class="h-1.5 overflow-hidden rounded-pill bg-surface-gray-3" aria-hidden="true">
			<span
				class="block h-full rounded-pill bg-brand"
				:style="{ width: `${delivered.percent}%` }"
			/>
		</span>
		<span class="text-sm tabular-nums text-ink-gray-7">
			{{ quantity(delivered.delivered) }} of
			{{ quantity(delivered.ordered, delivered.uom) }} delivered
			<span v-if="delivered.over" class="text-ink-amber-8">· more than ordered</span>
			<span v-else-if="delivered.complete" class="text-success">· complete</span>
			<span v-else-if="delivered.delivered > 0"
				>·
				{{ quantity(delivered.ordered - delivered.delivered, delivered.uom) }} left</span
			>
		</span>
	</span>
</template>

<script setup>
// Under one item of a sales order: its colour, width and date, and how much of it was delivered.
import dayjs from "dayjs";
import { computed } from "vue";
import { quantity } from "@/utils/format";

const props = defineProps({
	line: { type: Object, required: true },
	// the order's delivery date: a line shows its own only when it differs
	orderDate: { type: String, default: "" },
	// its line in the order's progress (sales_one/order_progress.py)
	delivered: { type: Object, default: null },
});
const facts = computed(() => {
	const { color, width, delivery_date: date, item_status: status } = props.line;
	return [
		color,
		width && `Width ${width}`,
		date && date !== props.orderDate && `Deliver by ${dayjs(date).format("D MMM YYYY")}`,
		status,
	]
		.filter(Boolean)
		.join(" · ");
});
</script>
