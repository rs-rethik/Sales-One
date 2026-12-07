<template>
	<Teleport to="body">
		<Transition name="catalogue">
			<div
				v-if="open"
				class="fixed inset-0 z-50 flex flex-col bg-surface-gray-1"
				role="dialog"
				aria-modal="true"
				aria-label="Add products"
				@keydown.esc="open = false"
			>
				<header
					class="safe-top flex shrink-0 flex-col gap-3 border-b border-outline-gray-1 bg-surface-base px-4 pb-3 pt-3"
				>
					<div class="flex items-center gap-2">
						<button
							type="button"
							class="tap -ml-2 grid size-9 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
							aria-label="Back to the lead"
							@click="open = false"
						>
							<LucideArrowLeft class="size-5" />
						</button>
						<h2 class="min-w-0 flex-1 truncate text-lg font-semibold text-ink-gray-9">
							Add products
						</h2>
						<Button class="tap" @click="$emit('scan')">
							<template #prefix><LucideScanLine class="size-4" /></template>
							Scan
						</Button>
					</div>
					<div class="relative">
						<LucideSearch
							class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-gray-5"
						/>
						<input
							ref="searchBox"
							v-model="text"
							type="text"
							enterkeyhint="search"
							autocomplete="off"
							class="field"
							style="padding-left: 2.25rem"
							placeholder="Search by name or code"
							aria-label="Search products"
						/>
					</div>
					<!-- the Item Group tree, thousands of groups: one button, a sheet to browse or search -->
					<CategoryPicker v-model="itemGroup" />
				</header>

				<main class="min-h-0 flex-1 overflow-y-auto">
					<p v-if="error" role="alert" class="p-6 text-center text-base text-ink-red-7">
						{{ error }}
					</p>
					<p
						v-else-if="!loading && !rows.length"
						class="p-8 text-center text-base text-ink-gray-6"
					>
						{{
							text.trim()
								? `No products match “${text.trim()}”.`
								: "No products here."
						}}
					</p>
					<ul
						v-else
						class="grid grid-cols-2 gap-3 p-4 sm:grid-cols-3 lg:grid-cols-4"
						aria-label="Products"
					>
						<li
							v-for="row in rows"
							:key="row.name"
							class="panel flex flex-col overflow-hidden"
							:class="chosen.has(row.name) && 'ring-2 ring-[color:var(--brand)]'"
						>
							<!-- the photo, else the item's group on a tinted tile -->
							<div class="relative aspect-[4/3] bg-surface-gray-2">
								<img
									v-if="row.image && !broken.has(row.name)"
									:src="row.image"
									:alt="row.item_name || row.name"
									class="size-full object-cover"
									loading="lazy"
									@error="broken.add(row.name)"
								/>
								<div
									v-else
									class="flex size-full flex-col items-center justify-center gap-1 text-ink-gray-5"
								>
									<LucidePackage class="size-8" aria-hidden="true" />
									<span class="max-w-full truncate px-2 text-xs">{{
										row.item_group
									}}</span>
								</div>
								<span
									class="absolute left-2 top-2 rounded-pill px-2 py-0.5 text-xs font-semibold"
									:class="
										row.available > 0
											? 'bg-[oklch(95%_0.06_150)] text-[oklch(40%_0.12_150)]'
											: 'bg-surface-base text-ink-gray-6'
									"
								>
									{{ row.available > 0 ? "In stock" : "Out of stock" }}
								</span>
							</div>
							<div class="flex flex-1 flex-col gap-1 p-3">
								<span
									class="line-clamp-2 min-h-[2.75em] text-sm font-semibold leading-snug text-ink-gray-9"
									>{{ row.item_name || row.name }}</span
								>
								<span class="truncate text-xs text-ink-gray-5">{{
									row.name
								}}</span>
								<span class="mt-auto pt-1 text-base font-bold text-ink-gray-9">
									<template v-if="row.rate"
										>{{ exactMoney(row.rate)
										}}<span class="text-xs font-medium text-ink-gray-5">
											/ {{ row.stock_uom }}</span
										></template
									>
									<span v-else class="text-sm font-medium text-ink-gray-5"
										>Price on request</span
									>
								</span>
								<!-- always there, so prices and buttons line up across a row -->
								<span
									class="truncate text-xs tabular-nums"
									:class="
										row.available > 0 ? 'text-ink-gray-6' : 'text-ink-gray-5'
									"
									>{{
										row.available > 0
											? `${quantity(row.available, row.stock_uom)} free`
											: "None free"
									}}</span
								>
							</div>
							<div class="px-3 pb-3">
								<!-- in the cart: its quantity right here; − at 1 takes it off -->
								<QtyStepper
									v-if="chosen.has(row.name)"
									:model-value="lineOf(row.name).qty"
									:name="row.item_name || row.name"
									:uom="row.stock_uom"
									:show-uom="false"
									@update:model-value="(qty) => $emit('qty', row.name, qty)"
									@remove="$emit('remove', row.name)"
								/>
								<RateInput
									v-if="chosen.has(row.name)"
									class="mt-2"
									:model-value="lineOf(row.name).rate"
									:name="row.item_name || row.name"
									:uom="row.stock_uom"
									@update:model-value="(rate) => $emit('rate', row.name, rate)"
								/>
								<button
									v-else
									type="button"
									class="tap flex h-9 w-full items-center justify-center gap-1.5 rounded-pill bg-brand text-sm font-semibold text-white hover:opacity-90"
									:aria-label="`Add ${row.item_name || row.name}`"
									@click="$emit('add', row)"
								>
									<LucidePlus class="size-4" /> Add
								</button>
							</div>
						</li>
						<template v-if="loading">
							<li
								v-for="n in rows.length ? 2 : 6"
								:key="`wait-${n}`"
								class="panel h-64 animate-pulse bg-surface-gray-2"
								aria-hidden="true"
							/>
						</template>
					</ul>
					<div v-if="more && !loading" class="flex justify-center px-4 pb-6">
						<Button size="lg" class="btn-lg" @click="load(rows.length)">
							Show more products
						</Button>
					</div>
				</main>

				<!-- the cart bar: the bag opens the cart, Done goes back to the lead -->
				<footer
					class="safe-bottom flex shrink-0 items-center gap-3 border-t border-outline-gray-1 bg-surface-base px-4 py-3"
				>
					<button
						type="button"
						class="tap flex min-w-0 flex-1 items-center gap-3 rounded-field text-left disabled:cursor-default"
						:disabled="!chosen.size"
						@click="cartOpen = true"
					>
						<span
							class="relative grid size-10 shrink-0 place-items-center rounded-full bg-brand-soft"
						>
							<LucideShoppingBag class="size-5 text-brand-ink" aria-hidden="true" />
							<span
								v-if="chosen.size"
								class="absolute -right-1 -top-1 grid min-w-5 place-items-center rounded-full bg-brand px-1 text-xs font-bold text-white"
								>{{ chosen.size }}</span
							>
						</span>
						<span class="flex min-w-0 flex-1 flex-col text-sm" aria-live="polite">
							<span class="truncate text-ink-gray-7">{{
								chosen.size
									? `${chosen.size} ${
											chosen.size === 1 ? "product" : "products"
									  } on the lead`
									: "Add what they asked about"
							}}</span>
							<span v-if="chosen.size" class="font-semibold text-brand-ink"
								>View cart</span
							>
						</span>
					</button>
					<Button variant="solid" size="lg" class="btn-lg" @click="open = false"
						>Done</Button
					>
				</footer>

				<!-- the cart: each product with its quantity, or off the lead -->
				<BottomSheet v-model="cartOpen" title="Cart" :subtitle="cartSubtitle">
					<ul class="flex flex-col px-4 pb-4">
						<li
							v-for="line in lines"
							:key="line.item_code"
							class="flex flex-col gap-2 border-t border-outline-gray-1 py-3 first:border-t-0"
						>
							<div class="flex items-center gap-3">
								<ItemThumb :image="line.image" />
								<span class="flex min-w-0 flex-1 flex-col">
									<span class="truncate text-base font-medium text-ink-gray-9">{{
										line.item_name
									}}</span>
									<span class="truncate text-sm text-ink-gray-6"
										>{{ quantity(line.available, line.uom) }} free to
										sell</span
									>
								</span>
							</div>
							<QtyStepper
								:model-value="line.qty"
								:name="line.item_name"
								:uom="line.uom"
								@update:model-value="(qty) => $emit('qty', line.item_code, qty)"
								@remove="$emit('remove', line.item_code)"
							/>
							<div class="flex items-center gap-3">
								<RateInput
									class="flex-1"
									:model-value="line.rate"
									:name="line.item_name"
									:uom="line.uom"
									@update:model-value="
										(rate) => $emit('rate', line.item_code, rate)
									"
								/>
								<span
									class="w-28 shrink-0 text-right text-base font-semibold tabular-nums"
									:class="
										line.rate != null ? 'text-ink-gray-9' : 'text-ink-gray-5'
									"
									>{{
										line.rate != null
											? exactMoney((Number(line.qty) || 0) * line.rate)
											: "—"
									}}</span
								>
							</div>
						</li>
						<li
							v-if="!lines.length"
							class="py-6 text-center text-base text-ink-gray-6"
						>
							The cart is empty.
						</li>
					</ul>
					<template #footer>
						<div class="safe-bottom border-t border-outline-gray-1 px-4 py-3">
							<Button
								variant="solid"
								size="lg"
								class="btn-lg w-full"
								@click="finish"
							>
								Done
							</Button>
						</div>
					</template>
				</BottomSheet>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
// The products a lead is interested in, picked like in a shop: browse every item or one group,
// search by name or code, and tap Add on a card. Its quantity is set on the card, or in the cart
// (the bag in the footer). Done goes back to the form.
// add(row) and remove(item_code), and gets the item codes already on the list.
import { Button } from "frappe-ui";
import { computed, nextTick, reactive, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import CategoryPicker from "@/components/CategoryPicker.vue";
import ItemThumb from "@/components/ItemThumb.vue";
import QtyStepper from "@/components/QtyStepper.vue";
import RateInput from "@/components/RateInput.vue";
import { errorText, get } from "@/utils/api";
import { exactMoney, quantity } from "@/utils/format";

const open = defineModel({ type: Boolean, default: false });
// lines: the products on the lead ({ item_code, item_name, uom, available, image, qty, rate })
const props = defineProps({ lines: { type: Array, default: () => [] } });
defineEmits(["add", "remove", "qty", "rate", "scan"]);

const text = ref("");
const itemGroup = ref("");
const rows = ref([]);
const more = ref(false);
const loading = ref(false);
const error = ref("");
const broken = reactive(new Set());
const searchBox = ref(null);
let ticket = 0;
let timer = null;

const chosen = computed(() => new Set(props.lines.map((line) => line.item_code)));
const lineOf = (code) => props.lines.find((line) => line.item_code === code) || {};
const cartOpen = ref(false);
const cartSubtitle = computed(() => {
	const count = props.lines.length;
	const counted = props.lines.filter((line) => line.qty).length;
	return `${count} ${count === 1 ? "product" : "products"} · ${counted} with a quantity`;
});

// the cart's Done: back to the lead form
function finish() {
	cartOpen.value = false;
	open.value = false;
}

async function load(start = 0) {
	const mine = ++ticket;
	loading.value = true;
	error.value = "";
	if (!start) rows.value = [];
	try {
		const result = await get("sales_one.api.stock.get_catalogue", {
			text: text.value.trim(),
			item_group: itemGroup.value,
			start,
		});
		if (mine !== ticket) return;
		rows.value = start ? [...rows.value, ...result.rows] : result.rows;
		more.value = result.more;
	} catch (e) {
		if (mine === ticket)
			error.value = errorText(e, "The products couldn't be loaded. Try again.");
	} finally {
		if (mine === ticket) loading.value = false;
	}
}

watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(() => load(), 250);
});
watch(itemGroup, () => load());

watch(open, async (value) => {
	if (!value) return;
	if (!rows.value.length) load();
	await nextTick();
	// a laptop types at once; a phone keeps its keyboard down to browse
	if (matchMedia("(pointer: fine)").matches) searchBox.value?.focus();
});
</script>

<style scoped>
.catalogue-enter-active,
.catalogue-leave-active {
	transition: opacity var(--duration-base) var(--ease-standard),
		transform var(--duration-slow) var(--ease-standard);
}
.catalogue-enter-from,
.catalogue-leave-to {
	opacity: 0;
	transform: translateY(24px);
}
</style>
