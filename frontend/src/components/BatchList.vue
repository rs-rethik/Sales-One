<template>
	<div class="bg-surface-gray-1 py-2 pl-5 pr-3">
		<p v-if="loading" class="py-1 text-sm text-ink-gray-6" aria-busy="true">
			Loading batches…
		</p>
		<p v-else-if="error" role="alert" class="py-1 text-sm text-ink-red-7">{{ error }}</p>
		<template v-else-if="batches">
			<template v-if="batches.rows.length">
				<p class="pb-1 text-xs font-semibold text-ink-gray-6">
					{{ batches.total }} {{ batches.total === 1 ? "batch" : "batches" }}
				</p>
				<ul class="flex flex-col border-l-2 border-outline-gray-2">
					<li
						v-for="row in batches.rows"
						:key="row.batch_no"
						class="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-3 py-1.5 pl-3 text-sm"
					>
						<span class="min-w-0 break-words text-ink-gray-7"
							><CodeText :text="row.batch_no"
						/></span>
						<span class="whitespace-nowrap tabular-nums font-medium text-ink-gray-9">{{
							quantity(row.qty)
						}}</span>
					</li>
				</ul>
			</template>
			<p v-else class="py-1 text-sm text-ink-gray-6">No batch holds stock here.</p>
			<p v-if="batches.total > batches.rows.length" class="pt-1 text-sm text-ink-gray-6">
				and {{ batches.total - batches.rows.length }} smaller batches
			</p>
		</template>
	</div>
</template>

<script setup>
// The batches of one item in one warehouse, most first. The unit is in the stock table's headings.
import { onMounted, ref } from "vue";
import { errorText, get } from "@/utils/api";
import CodeText from "@/components/CodeText.vue";
import { quantity } from "@/utils/format";

const props = defineProps({
	itemCode: { type: String, required: true },
	warehouse: { type: String, required: true },
});

const batches = ref(null);
const loading = ref(true);
const error = ref("");

onMounted(async () => {
	try {
		batches.value = await get("sales_one.api.stock.get_batches", {
			item_code: props.itemCode,
			warehouse: props.warehouse,
		});
	} catch (e) {
		error.value = errorText(e, "The batches couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
});
</script>
