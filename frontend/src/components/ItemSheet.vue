<template>
	<!-- one catalogue item in full: its names, codes, price, stock by warehouse and description -->
	<BottomSheet v-model="open" :title="title" :subtitle="subtitle">
		<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<button
				v-if="row?.image && !broken"
				type="button"
				class="tap block overflow-hidden rounded-card"
				:aria-label="`Zoom photo of ${title}`"
				@click="showPhoto(row.image, title)"
			>
				<img
					:src="row.image"
					:alt="title"
					class="aspect-[4/3] w-full bg-surface-gray-2 object-cover"
					@error="broken = true"
				/>
			</button>

			<dl class="grid grid-cols-[auto_1fr] gap-x-5 gap-y-2 text-sm">
				<template v-for="fact in facts" :key="fact.label">
					<dt class="text-ink-gray-6">{{ fact.label }}</dt>
					<dd class="min-w-0 text-ink-gray-9 [overflow-wrap:anywhere]">
						{{ fact.value }}
					</dd>
				</template>
			</dl>

			<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
				<div class="h-20 animate-pulse rounded-card bg-surface-gray-2" />
				<div class="h-12 animate-pulse rounded-field bg-surface-gray-2" />
			</div>
			<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
			<template v-else-if="item">
				<div class="grid grid-cols-2 gap-2.5">
					<div class="rounded-card bg-surface-green-1 px-3.5 py-3">
						<p class="text-sm font-medium text-ink-green-8">Free to sell</p>
						<p class="text-xl font-semibold tabular-nums text-ink-gray-9">
							{{ quantity(item.available, item.stock_uom) }}
						</p>
					</div>
					<div class="rounded-card bg-surface-gray-2 px-3.5 py-3">
						<p class="text-sm font-medium text-ink-gray-7">In stock</p>
						<p class="text-xl font-semibold tabular-nums text-ink-gray-9">
							{{ quantity(item.in_stock, item.stock_uom) }}
						</p>
					</div>
				</div>

				<section v-if="item.description" class="flex flex-col gap-1">
					<h3 class="text-sm font-semibold text-ink-gray-8">Description</h3>
					<p class="text-base leading-relaxed text-ink-gray-8">{{ item.description }}</p>
				</section>

				<section v-if="item.warehouses.length" class="flex flex-col gap-1.5">
					<h3 class="text-sm font-semibold text-ink-gray-8">By warehouse</h3>
					<div
						v-for="place in item.warehouses"
						:key="place.warehouse"
						class="flex items-center gap-3 rounded-field bg-surface-gray-2 px-3 py-2"
					>
						<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
							place.warehouse_name || place.warehouse
						}}</span>
						<span class="shrink-0 text-sm tabular-nums text-ink-gray-7"
							>{{ quantity(place.available) }} free</span
						>
					</div>
				</section>
			</template>
		</div>
		<template #footer>
			<div class="safe-bottom border-t border-outline-gray-1 px-4 py-3">
				<Button
					v-if="!inCart"
					variant="solid"
					size="lg"
					class="btn-lg w-full"
					@click="add"
				>
					<template #prefix><LucidePlus class="size-4" /></template>
					Add to the lead
				</Button>
				<Button v-else size="lg" class="btn-lg w-full" @click="open = false">
					<template #prefix><LucideCheck class="size-4" /></template>
					On the lead · close
				</Button>
			</div>
		</template>
	</BottomSheet>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { errorText, get } from "@/utils/api";
import { exactMoney, quantity } from "@/utils/format";
import { showPhoto } from "@/ui";

// row: the catalogue's card (names, code, group, rate); the sheet adds stock by warehouse and the
// full description. inCart: the item is on the lead already, so the sheet only closes.
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	row: { type: Object, default: null },
	inCart: { type: Boolean, default: false },
});
const emit = defineEmits(["add"]);

const item = ref(null);
const loading = ref(false);
const error = ref("");
const broken = ref(false);

const title = computed(() => props.row?.commercial_name || props.row?.item_name || "");
const subtitle = computed(() =>
	props.row?.commercial_name && props.row.item_name !== props.row.commercial_name
		? props.row.item_name
		: ""
);
const facts = computed(() => {
	const row = props.row || {};
	return [
		{ label: "Item code", value: row.name },
		{ label: "Category", value: row.item_group },
		{ label: "HSN", value: row.gst_hsn_code },
		{
			label: "Rate",
			value:
				row.rate != null
					? `${exactMoney(row.rate)} / ${row.stock_uom} (excl. tax)`
					: "On request",
		},
	].filter((fact) => fact.value);
});

function add() {
	emit("add", props.row);
	open.value = false;
}

watch(open, async (isOpen) => {
	if (!isOpen || !props.row) return;
	item.value = null;
	broken.value = false;
	error.value = "";
	loading.value = true;
	try {
		item.value = await get("sales_one.api.stock.get_item_stock", {
			item_code: props.row.name,
		});
	} catch (e) {
		error.value = errorText(e, "The item's stock couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
});
</script>
