<template>
	<div v-if="loading" class="flex flex-col gap-2" aria-busy="true" aria-label="Loading batches">
		<div v-for="n in 4" :key="n" class="h-11 animate-pulse rounded-field bg-surface-gray-2" />
	</div>
	<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
	<p v-else-if="batches && !batches.rows.length" class="text-base text-ink-gray-6">
		No batch of this item holds stock.
	</p>
	<div
		v-else-if="batches"
		class="overflow-hidden rounded-card border border-outline-gray-2"
		role="table"
		aria-label="Stock by batch"
	>
		<div
			role="row"
			class="grid grid-cols-[minmax(0,1fr)_auto] gap-3 bg-surface-gray-1 px-3 py-2 text-xs font-semibold text-ink-gray-6"
		>
			<span role="columnheader">Batch</span>
			<span role="columnheader" class="text-right"
				>In stock<span class="block font-normal">{{ batches.stock_uom }}</span></span
			>
		</div>
		<div
			v-for="row in batches.rows"
			:key="row.batch_no"
			role="row"
			class="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-3 border-t border-outline-gray-1 px-3 py-2.5"
			:class="row.batch_no === first && 'bg-surface-blue-1'"
			:aria-current="row.batch_no === first ? 'true' : undefined"
		>
			<span role="cell" class="flex min-w-0 flex-col gap-0.5">
				<span class="break-words text-sm font-medium text-ink-gray-9"
					><CodeText :text="row.batch_no"
				/></span>
				<span
					v-for="place in row.warehouses"
					:key="place.warehouse"
					class="break-words text-xs text-ink-gray-6"
					><CodeText :text="place.warehouse_name" /><template
						v-if="row.warehouses.length > 1"
					>
						· {{ quantity(place.qty) }}</template
					></span
				>
			</span>
			<span
				role="cell"
				class="whitespace-nowrap text-right text-sm font-semibold tabular-nums text-ink-gray-9"
				>{{ quantity(row.qty) }}</span
			>
		</div>
		<p
			v-if="batches.total > batches.rows.length"
			class="border-t border-outline-gray-1 px-3 py-2.5 text-sm text-ink-gray-6"
		>
			and {{ batches.total - batches.rows.length }} smaller batches
		</p>
	</div>
</template>

<script>
import { get } from "@/utils/api";

// Started when the stock drawer opens, so By batch is ready when it is tapped.
const loads = new Map();

export function prefetchBatches(itemCode, first = null) {
	const key = `${itemCode}|${first || ""}`;
	const load = get("sales_one.api.stock.get_batches", {
		item_code: itemCode,
		first: first || undefined,
	});
	loads.clear(); // one item's drawer at a time
	loads.set(key, load);
	load.catch(() => loads.delete(key));
	return load;
}

function loadBatches(itemCode, first) {
	return loads.get(`${itemCode}|${first || ""}`) || prefetchBatches(itemCode, first);
}
</script>

<script setup>
// Every batch of one item that holds stock, most first, and the warehouses it sits in
// (with what each holds when a batch is split).
import { onMounted, ref } from "vue";
import { errorText } from "@/utils/api";
import CodeText from "@/components/CodeText.vue";
import { quantity } from "@/utils/format";

const props = defineProps({
	itemCode: { type: String, required: true },
	// the batch searched for: listed first and marked
	first: { type: String, default: null },
});

const batches = ref(null);
const loading = ref(true);
const error = ref("");

onMounted(async () => {
	try {
		batches.value = await loadBatches(props.itemCode, props.first);
	} catch (e) {
		error.value = errorText(e, "The batches couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
});
</script>
