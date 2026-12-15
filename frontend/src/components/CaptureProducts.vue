<template>
	<section class="flex flex-col gap-3" aria-labelledby="capture-products">
		<div class="flex items-center gap-2">
			<h2 id="capture-products" class="flex-1 text-base font-semibold text-ink-gray-9">
				Products they're interested in
				<span v-if="items.length" class="font-normal text-ink-gray-5">{{
					items.length
				}}</span>
			</h2>
			<Button class="tap" @click="scanning = true">
				<template #prefix><LucideScanLine class="size-4" /></template>
				Scan
			</Button>
		</div>

		<!-- a shop-style catalogue to browse and add from (ProductCatalog.vue) -->
		<button
			type="button"
			class="panel flex items-center gap-3 p-3 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
			@click="browsing = true"
		>
			<span class="grid size-10 shrink-0 place-items-center rounded-field bg-brand-soft">
				<LucideShoppingBag class="size-5 text-brand-ink" aria-hidden="true" />
			</span>
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="text-base font-semibold text-ink-gray-9">{{
					items.length ? "Add more products" : "Add products"
				}}</span>
				<span class="truncate text-sm text-ink-gray-6"
					>Browse the catalogue or search</span
				>
			</span>
			<LucideChevronRight class="size-5 shrink-0 text-ink-gray-5" aria-hidden="true" />
		</button>
		<p v-if="notice" role="status" class="text-sm text-ink-amber-8">{{ notice }}</p>

		<!-- a review of the cart; quantities change in the catalogue, so a tap opens it -->
		<button
			v-if="items.length"
			type="button"
			class="panel flex flex-col overflow-hidden text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
			aria-label="Change the products, their quantities or rates"
			@click="browsing = true"
		>
			<!-- each product: quantity × rate and the amount, before tax -->
			<span
				v-for="line in items"
				:key="line.item_code"
				class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
			>
				<ItemThumb :image="line.image" />
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-base font-medium text-ink-gray-9">{{
						line.item_name
					}}</span>
					<span class="truncate text-sm tabular-nums text-ink-gray-6">
						{{ quantity(line.qty || 0, line.uom) }} ×
						<span v-if="line.rate != null">{{ exactMoney(line.rate) }}</span>
						<span v-else class="font-medium text-danger">rate needed</span>
					</span>
				</span>
				<span
					class="shrink-0 text-base font-semibold tabular-nums"
					:class="line.rate != null ? 'text-ink-gray-9' : 'text-ink-gray-5'"
					>{{ line.rate != null ? exactMoney(amountOf(line)) : "—" }}</span
				>
			</span>
			<span
				class="flex items-center gap-3 border-t border-outline-gray-1 bg-surface-gray-1 px-4 py-3"
			>
				<span class="min-w-0 flex-1 text-sm text-ink-gray-7">Total (excl. tax)</span>
				<span class="shrink-0 text-base font-bold tabular-nums text-ink-gray-9">{{
					exactMoney(total)
				}}</span>
			</span>
		</button>

		<ProductCatalog
			v-model="browsing"
			:lines="items"
			@add="add"
			@qty="setQty"
			@rate="setRate"
			@remove="removeCode"
			@scan="scanning = true"
		/>
		<BarcodeScanner v-model="scanning" @code="onCode" />
	</section>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import BarcodeScanner from "@/components/BarcodeScanner.vue";
import ItemThumb from "@/components/ItemThumb.vue";
import ProductCatalog from "@/components/ProductCatalog.vue";
import { cartLine, scannedRow, setLine, withoutCode } from "@/utils/cart";
import { exactMoney, quantity } from "@/utils/format";

// v-model: the product lines, each an item with a quantity and the rate quoted (before tax).
const items = defineModel({ type: Array, required: true });
const notice = ref("");
const scanning = ref(false);
const browsing = ref(false);

function add(row) {
	notice.value = "";
	if (items.value.some((line) => line.item_code === row.name)) {
		notice.value = `${row.item_name || row.name} is already on the list.`;
	} else {
		items.value.push(cartLine(row));
	}
}

function setQty(code, qty) {
	setLine(items.value, code, "qty", qty);
}

function setRate(code, rate) {
	setLine(items.value, code, "rate", rate);
}

const amountOf = (line) => (Number(line.qty) || 0) * (Number(line.rate) || 0);
const total = computed(() => items.value.reduce((sum, line) => sum + amountOf(line), 0));

function removeCode(code) {
	items.value = withoutCode(items.value, code);
}

// A scanned label carries the ERPNext item code.
async function onCode(code) {
	const row = await scannedRow(code);
	if (row) add(row);
	else notice.value = `No product with the code “${code}”. Search for it instead.`;
}
</script>
