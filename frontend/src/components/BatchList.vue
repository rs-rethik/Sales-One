<template>
	<div class="border-t border-outline-gray-3 px-3 pb-2.5 pt-2">
		<p v-if="loading" class="text-sm text-ink-gray-6" aria-busy="true">Loading batches…</p>
		<p v-else-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
		<template v-else-if="batches">
			<ul v-if="batches.rows.length" class="flex flex-col">
				<li
					v-for="row in batches.rows"
					:key="row.batch_no"
					class="flex items-center gap-3 py-1 text-sm"
				>
					<span class="min-w-0 flex-1 truncate text-ink-gray-8">{{ row.batch_no }}</span>
					<span class="shrink-0 tabular-nums text-ink-gray-9">{{
						quantity(row.qty, batches.stock_uom)
					}}</span>
				</li>
			</ul>
			<p v-else class="text-sm text-ink-gray-6">No batch holds stock here.</p>
			<p v-if="batches.total > batches.rows.length" class="pt-1 text-sm text-ink-gray-6">
				and {{ batches.total - batches.rows.length }} smaller batches
			</p>
		</template>
	</div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { errorText, get } from "@/utils/api";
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
