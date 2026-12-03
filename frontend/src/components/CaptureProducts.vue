<template>
	<section class="flex flex-col gap-3" aria-labelledby="capture-products">
		<div class="flex items-center gap-2">
			<h2 id="capture-products" class="flex-1 text-base font-semibold text-ink-gray-9">
				{{ simple ? "Products they're interested in" : "What they looked at" }}
				<span v-if="items.length" class="font-normal text-ink-gray-5">{{
					items.length
				}}</span>
			</h2>
			<Button class="tap" @click="scanning = true">
				<template #prefix><LucideScanLine class="size-4" /></template>
				Scan
			</Button>
		</div>

		<!-- the lead form: a shop-style catalogue to browse and add from (ProductCatalog.vue) -->
		<button
			v-if="simple"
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
		<div v-else class="relative">
			<LucideSearch
				class="pointer-events-none absolute left-3.5 top-3.5 size-4 text-ink-gray-5"
			/>
			<input
				v-model="text"
				type="search"
				class="field !pl-10"
				placeholder="Search a product by name or code"
				autocomplete="off"
				aria-label="Search a product"
			/>
			<ul
				v-if="found.length"
				class="panel absolute inset-x-0 top-full z-10 mt-1 flex max-h-72 flex-col overflow-y-auto"
			>
				<li v-for="row in found" :key="row.name">
					<button
						type="button"
						class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="add(row)"
					>
						<ItemThumb :image="row.image" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								row.item_name || row.name
							}}</span>
							<span class="truncate text-sm text-ink-gray-6"
								>{{ quantity(row.available, row.stock_uom) }} free ·
								{{ row.name }}</span
							>
						</span>
					</button>
				</li>
			</ul>
		</div>
		<p v-if="notice" role="status" class="text-sm text-ink-amber-8">{{ notice }}</p>

		<p
			v-if="!items.length && !simple"
			class="rounded-card bg-surface-gray-1 px-4 py-3 text-sm text-ink-gray-6"
		>
			No products yet. Scan the swatch card or search, then mark what they want for each.
		</p>

		<!-- the lead form: a review of the cart; quantities change in the catalogue, so a tap opens it -->
		<button
			v-if="simple && items.length"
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

		<div
			v-for="(line, index) in simple ? [] : items"
			:key="line.item_code"
			class="panel flex flex-col gap-3 p-4"
		>
			<div class="flex items-start gap-3">
				<ItemThumb v-if="simple" :image="line.image" />
				<div class="flex min-w-0 flex-1 flex-col">
					<span class="text-base font-medium text-ink-gray-9">{{ line.item_name }}</span>
					<span class="text-sm text-ink-gray-6"
						>{{ quantity(line.available, line.uom) }} free to sell</span
					>
				</div>
				<button
					type="button"
					class="grid size-8 shrink-0 place-items-center rounded-full text-ink-gray-5 hover:bg-surface-gray-2 active:bg-surface-gray-3"
					:aria-label="`Remove ${line.item_name}`"
					@click="items.splice(index, 1)"
				>
					<LucideX class="size-4" />
				</button>
			</div>
			<ChoicePills
				v-if="!simple"
				v-model="line.want"
				:options="WANTS"
				:aria-label="`What they want for ${line.item_name}`"
			/>
			<div class="grid gap-3" :class="simple ? 'grid-cols-1' : 'grid-cols-2'">
				<FormField v-if="!simple" v-slot="{ id }" label="Colour">
					<input
						:id="id"
						v-model="line.colour"
						type="text"
						class="field"
						placeholder="Navy"
					/>
				</FormField>
				<FormField v-slot="{ id }" :label="`Quantity (${line.uom})`">
					<input
						:id="id"
						v-model.number="line.qty"
						type="number"
						min="0"
						inputmode="decimal"
						class="field tabular-nums"
						placeholder="If known"
					/>
				</FormField>
			</div>
			<FormField v-if="!simple && needsDate(line)" v-slot="{ id }" label="Needed by">
				<input
					:id="id"
					v-model="line.required_date"
					type="date"
					:min="today"
					class="field"
				/>
			</FormField>
		</div>

		<ProductCatalog
			v-if="simple"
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
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import BarcodeScanner from "@/components/BarcodeScanner.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import FormField from "@/components/FormField.vue";
import ItemThumb from "@/components/ItemThumb.vue";
import ProductCatalog from "@/components/ProductCatalog.vue";
import { get } from "@/utils/api";
import { exactMoney, quantity } from "@/utils/format";

// v-model: the product lines; each needs a want, and a date for a bulk enquiry or confirmed order.
// simple: only the item and a quantity (the lead form), without the want, colour and date.
const items = defineModel({ type: Array, required: true });
const props = defineProps({ simple: { type: Boolean, default: false } });
const WANTS = ["Price", "Swatch", "Bulk Enquiry", "Confirmed Order"];
const today = dayjs().format("YYYY-MM-DD");
const text = ref("");
const found = ref([]);
const notice = ref("");
const scanning = ref(false);
const browsing = ref(false);
let timer = null;

const needsDate = (line) => ["Bulk Enquiry", "Confirmed Order"].includes(line.want);

async function search(value) {
	return (await get("sales_one.api.stock.search_items", { text: value })).rows;
}

watch(text, (value) => {
	clearTimeout(timer);
	notice.value = "";
	if (!value.trim()) {
		found.value = [];
		return;
	}
	timer = setTimeout(async () => {
		found.value = (await search(value.trim()).catch(() => [])).slice(0, 8);
	}, 250);
});

function add(row) {
	if (items.value.some((line) => line.item_code === row.name)) {
		notice.value = `${row.item_name || row.name} is already on the list.`;
	} else {
		items.value.push({
			item_code: row.name,
			item_name: row.item_name || row.name,
			uom: row.stock_uom,
			available: row.available,
			image: row.image || "",
			colour: "",
			// the lead form's cart starts at one, like a shop's; Capture asks for it on the line
			qty: props.simple ? 1 : null,
			// the lead form asks the rate, before tax: the list rate to start with, when there is one
			rate: props.simple && row.rate != null ? Number(row.rate) : null,
			want: "Price",
			required_date: "",
		});
	}
	text.value = "";
	found.value = [];
}

function setQty(code, qty) {
	const line = items.value.find((row) => row.item_code === code);
	if (line) line.qty = qty;
}

function setRate(code, rate) {
	const line = items.value.find((row) => row.item_code === code);
	if (line) line.rate = rate;
}

const amountOf = (line) => (Number(line.qty) || 0) * (Number(line.rate) || 0);
const total = computed(() => items.value.reduce((sum, line) => sum + amountOf(line), 0));

function removeCode(code) {
	items.value = items.value.filter((line) => line.item_code !== code);
}

// A scanned label carries the ERPNext item code.
async function onCode(code) {
	const rows = await search(code).catch(() => []);
	const row = rows.find((r) => r.name === code) || (rows.length === 1 ? rows[0] : null);
	if (row) add(row);
	else notice.value = `No product with the code “${code}”. Search for it instead.`;
}
</script>
