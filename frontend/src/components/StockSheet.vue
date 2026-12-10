<template>
	<BottomSheet v-model="open" :title="title" :subtitle="subtitle">
		<template v-if="item" #lead>
			<ItemThumb :image="item.image" zoom :alt="title" />
		</template>
		<div class="flex flex-col gap-3 px-5 pb-5 pt-1">
			<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
				<div class="h-9 animate-pulse rounded-field bg-surface-gray-2" />
				<div class="h-24 animate-pulse rounded-field bg-surface-gray-2" />
			</div>
			<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
			<template v-else-if="item">
				<PillTabs
					v-if="item.has_batch_no && item.warehouses.length"
					v-model="view"
					:tabs="VIEWS"
					aria-label="Show stock by"
				/>
				<p v-if="!item.warehouses.length" class="text-base text-ink-gray-6">
					No stock of this item in any warehouse.
				</p>
				<ItemBatches v-else-if="view === 'batch'" :item-code="item.name" :first="batch" />
				<div
					v-else
					class="overflow-hidden rounded-card border border-outline-gray-2"
					role="table"
					aria-label="Stock by warehouse"
				>
					<div
						role="row"
						class="grid grid-cols-[minmax(0,1fr)_5.25rem_5.25rem] gap-2 bg-surface-gray-1 px-3 py-2 text-xs font-semibold text-ink-gray-6"
					>
						<span role="columnheader">Warehouse</span>
						<!-- the unit once, up here: a cell with "10,259.03 Kgs" doesn't fit a phone -->
						<span role="columnheader" class="text-right"
							>In stock<span class="block font-normal">{{
								item.stock_uom
							}}</span></span
						>
						<span role="columnheader" class="text-right"
							>Available<span class="block font-normal">{{
								item.stock_uom
							}}</span></span
						>
					</div>
					<div
						v-for="row in item.warehouses"
						:key="row.warehouse"
						class="border-t border-outline-gray-1"
					>
						<component
							:is="item.has_batch_no ? 'button' : 'div'"
							:type="item.has_batch_no ? 'button' : undefined"
							role="row"
							class="grid w-full grid-cols-[minmax(0,1fr)_5.25rem_5.25rem] items-center gap-2 px-3 py-2.5 text-left text-sm"
							:class="[
								item.has_batch_no && 'hover:bg-surface-gray-1',
								expanded === row.warehouse && 'bg-surface-gray-1 font-medium',
							]"
							:aria-expanded="
								item.has_batch_no ? expanded === row.warehouse : undefined
							"
							@click="item.has_batch_no && toggle(row.warehouse)"
						>
							<span
								role="cell"
								class="flex min-w-0 items-center gap-1 text-ink-gray-9"
							>
								<span class="min-w-0 break-words"
									><CodeText :text="row.warehouse_name || row.warehouse"
								/></span>
								<LucideChevronDown
									v-if="item.has_batch_no"
									class="size-3.5 shrink-0 text-ink-gray-5 transition-transform"
									:class="expanded === row.warehouse && 'rotate-180'"
									aria-hidden="true"
								/>
							</span>
							<span
								role="cell"
								class="whitespace-nowrap text-right tabular-nums text-ink-gray-8"
								>{{ quantity(row.in_stock) }}</span
							>
							<span
								role="cell"
								class="whitespace-nowrap text-right font-semibold tabular-nums"
								:class="row.available ? 'text-ink-blue-8' : 'text-ink-gray-5'"
								>{{ quantity(row.available) }}</span
							>
						</component>
						<BatchList
							v-if="expanded === row.warehouse"
							:item-code="item.name"
							:warehouse="row.warehouse"
						/>
					</div>
					<div
						role="row"
						class="grid grid-cols-[minmax(0,1fr)_5.25rem_5.25rem] gap-2 border-t border-outline-gray-2 bg-surface-gray-1 px-3 py-2.5 text-sm font-semibold"
					>
						<span role="cell" class="text-ink-gray-9">Total</span>
						<span
							role="cell"
							class="whitespace-nowrap text-right tabular-nums text-ink-gray-9"
							>{{ quantity(item.in_stock) }}</span
						>
						<span
							role="cell"
							class="whitespace-nowrap text-right tabular-nums text-ink-blue-8"
							>{{ quantity(item.available) }}</span
						>
					</div>
				</div>
				<p v-if="view === 'warehouse' && item.reserved" class="text-sm text-ink-gray-6">
					{{ quantity(item.reserved, item.stock_uom) }} is held for sales orders, so less
					is available than in stock.
				</p>
				<p
					v-if="view === 'warehouse' && item.has_batch_no && item.warehouses.length"
					class="text-sm text-ink-gray-5"
				>
					Tap a warehouse to see its batches.
				</p>
			</template>
		</div>
	</BottomSheet>
</template>

<script setup>
// One item's stock: a table of the warehouses that hold it (in stock and available) with the
// total. A batch item's warehouse opens its batches, and By batch lists all its batches at once.
import { computed, ref, watch } from "vue";
import BatchList from "@/components/BatchList.vue";
import BottomSheet from "@/components/BottomSheet.vue";
import CodeText from "@/components/CodeText.vue";
import ItemBatches, { prefetchBatches } from "@/components/ItemBatches.vue";
import ItemThumb from "@/components/ItemThumb.vue";
import PillTabs from "@/components/PillTabs.vue";
import { errorText, get } from "@/utils/api";
import { quantity } from "@/utils/format";

// v-model holds the item code to show, or null.
const itemCode = defineModel({ type: String, default: null });
// a batch searched for: the drawer opens By batch with it first
const props = defineProps({ batch: { type: String, default: null } });

const item = ref(null);
const loading = ref(false);
const error = ref("");
const expanded = ref(null);
const VIEWS = [
	{ value: "warehouse", label: "By warehouse" },
	{ value: "batch", label: "By batch" },
];
const view = ref("warehouse");

const open = computed({
	get: () => !!itemCode.value,
	set: (value) => !value && (itemCode.value = null),
});
const title = computed(() =>
	item.value ? item.value.commercial_name || item.value.item_name || item.value.name : "Stock"
);
const subtitle = computed(() => {
	const count = item.value?.warehouses.length;
	if (!count) return item.value?.name || "";
	return `Stocked in ${count} warehouse${count === 1 ? "" : "s"}`;
});

function toggle(warehouse) {
	expanded.value = expanded.value === warehouse ? null : warehouse;
}

watch(
	itemCode,
	async (code) => {
		if (!code) return;
		loading.value = true;
		error.value = "";
		item.value = null;
		expanded.value = null;
		view.value = props.batch ? "batch" : "warehouse";
		try {
			item.value = await get("sales_one.api.stock.get_item_stock", { item_code: code });
			if (item.value.has_batch_no && item.value.warehouses.length) {
				prefetchBatches(code, props.batch).catch(() => {}); // ItemBatches shows the error
			}
		} catch (e) {
			error.value = errorText(e, "The stock of this item couldn't be loaded. Try again.");
		} finally {
			loading.value = false;
		}
	},
	{ immediate: true }
);
</script>
