<template>
	<BottomSheet v-model="open" :title="title" expandable>
		<template #lead><ColourDot :hex="row?.hex" class="mt-1" /></template>
		<div class="flex flex-col gap-3 px-5 pb-5 pt-1">
			<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
				<div
					v-for="n in 3"
					:key="n"
					class="h-12 animate-pulse rounded-field bg-surface-gray-2"
				/>
			</div>
			<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
			<!-- the one number the Sales Person reads out to the customer -->
			<div v-if="row && !loading && !error" class="flex flex-col">
				<p
					class="text-3xl font-bold tabular-nums leading-tight"
					:class="row.available > 0 ? 'text-ink-blue-8' : 'text-ink-red-7'"
				>
					{{ quantity(row.available, row.uom) }}
				</p>
				<p class="text-sm text-ink-gray-6">
					available · {{ dias.length }} {{ dias.length === 1 ? "dia" : "dias" }}
				</p>
			</div>
			<div
				v-if="!loading && !error"
				class="overflow-hidden rounded-card border border-outline-gray-2"
				aria-label="Stock by dia"
			>
				<div
					class="flex items-baseline justify-between bg-surface-gray-1 px-3 py-2 text-xs font-semibold text-ink-gray-6"
				>
					<span>By dia</span>
					<span>Available · {{ row.uom }}</span>
				</div>
				<button
					v-for="dia in dias"
					:key="dia.name"
					type="button"
					class="flex min-h-12 w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
					@click="emit('item', dia.name)"
				>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base text-ink-gray-9">{{
							dia.width ? `Dia ${dia.width}` : "No dia"
						}}</span>
						<span class="truncate text-xs text-ink-gray-6"
							><CodeText :text="dia.name"
						/></span>
					</span>
					<span class="flex shrink-0 flex-col items-end">
						<span
							class="text-base font-bold tabular-nums"
							:class="dia.available > 0 ? 'text-ink-blue-8' : 'text-ink-gray-5'"
							>{{ quantity(dia.available) }}</span
						>
						<span class="text-xs tabular-nums text-ink-gray-6"
							>stock {{ quantity(dia.in_stock) }}</span
						>
					</span>
					<LucideChevronRight
						class="size-4 shrink-0 text-ink-gray-4"
						aria-hidden="true"
					/>
				</button>
			</div>
			<p v-if="!loading && !error" class="text-sm text-ink-gray-6">
				Tap a dia for its warehouses and batches.
			</p>
		</div>
		<!-- this colour for a customer: now, or on a list with others -->
		<template v-if="row && !loading && !error" #footer>
			<div class="flex shrink-0 gap-2 border-t border-outline-gray-1 px-5 py-3">
				<Button size="lg" class="btn-round flex-1" @click="list">
					{{ listed ? "Take off stock list" : "Add to stock list" }}
				</Button>
				<Button variant="solid" size="lg" class="btn-round flex-1" @click="share">
					Share this colour
				</Button>
			</div>
		</template>
	</BottomSheet>
</template>

<script setup>
// One colour of a fabric, split by dia: each is its own item, and opens its warehouses and batches.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import CodeText from "@/components/CodeText.vue";
import ColourDot from "@/components/ColourDot.vue";
import { errorText, get } from "@/utils/api";
import { quantity } from "@/utils/format";
import { MAX_LINES, inStockList, toggleStockLine } from "@/utils/stockList";
import { toast } from "@/utils/toast";

// v-model holds the colour row to show ({fabric, colour, uom, hex}), or null.
const row = defineModel({ type: Object, default: null });
const emit = defineEmits(["item", "listed"]);
const router = useRouter();
const dias = ref([]);
const loading = ref(false);
const error = ref("");

const open = computed({
	get: () => !!row.value,
	set: (value) => !value && (row.value = null),
});
const title = computed(() =>
	row.value ? `${row.value.fabric} · ${row.value.colour || "No colour"}` : "Stock"
);
const listed = computed(() => !!row.value && inStockList(row.value.fabric, row.value.colour));

function list() {
	const adding = !listed.value;
	if (!toggleStockLine(row.value)) return toast.error(`A stock list holds ${MAX_LINES} lines.`);
	if (adding) {
		toast.success("Added to your stock list");
		emit("listed");
	}
}

// the send screen, with this colour on the list
function share() {
	if (!listed.value && !toggleStockLine(row.value)) {
		return toast.error(`A stock list holds ${MAX_LINES} lines.`);
	}
	row.value = null;
	router.push({ name: "StockShare" });
}

watch(row, async (value) => {
	if (!value) return;
	loading.value = true;
	error.value = "";
	dias.value = [];
	try {
		const result = await get("sales_one.api.stock.get_colour_stock", {
			fabric: value.fabric,
			colour: value.colour,
			uom: value.uom,
		});
		dias.value = result.dias;
	} catch (e) {
		error.value = errorText(e, "This colour's stock couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
});
</script>
