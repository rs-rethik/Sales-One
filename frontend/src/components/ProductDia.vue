<template>
	<div
		class="flex flex-col gap-2 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 lg:pl-[3.25rem]"
		:class="line && 'bg-surface-green-1'"
		@focusin="active = true"
		@keydown.enter.prevent="!line && add()"
	>
		<div class="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-3">
			<div class="flex min-w-0 flex-1 items-center gap-2">
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="text-base font-medium text-ink-gray-9">{{
						dia.width ? `Dia ${dia.width}` : "No dia"
					}}</span>
					<span
						class="text-sm tabular-nums"
						:class="dia.available > 0 ? 'text-ink-gray-6' : 'text-ink-red-7'"
						>{{
							dia.available > 0
								? `${quantity(dia.available, unit)} free`
								: "Out of stock"
						}}</span
					>
				</span>
				<button
					type="button"
					class="tap grid size-8 shrink-0 place-items-center rounded-full text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-8"
					:aria-label="`Details of ${named}`"
					@click="emit('details')"
				>
					<LucideInfo class="size-4" />
				</button>
			</div>
			<div class="flex items-center gap-2">
				<NumberBox
					ref="qtyBox"
					v-model="qty"
					class="flex-1 sm:w-28 sm:flex-none"
					:label="`Quantity of ${named}`"
					placeholder="Qty"
					:unit="unit"
					:missing="Boolean(wrong) && qtyNeeded && !(qty > 0)"
				/>
				<NumberBox
					v-model="rate"
					class="flex-1 sm:w-32 sm:flex-none"
					:label="`Rate of ${named}, before tax`"
					placeholder="Rate"
					prefix="₹"
					:unit="`/${unit}`"
					:missing="Boolean(wrong) && !(rate > 0)"
				/>
				<button
					v-if="!line"
					type="button"
					class="tap flex h-10 shrink-0 items-center justify-center gap-1 rounded-control bg-brand px-3 text-sm font-semibold text-white hover:opacity-90 sm:w-20"
					:aria-label="`Add ${named}`"
					@click="add"
				>
					<LucidePlus class="size-4" /> Add
				</button>
				<button
					v-else
					type="button"
					class="tap flex h-10 shrink-0 items-center justify-center gap-1 rounded-control border border-outline-gray-2 bg-surface-base px-3 text-sm font-medium text-ink-gray-7 hover:text-ink-red-7 sm:w-20"
					:aria-label="`Take ${named} off`"
					@click="emit('remove')"
				>
					<LucideTrash2 class="size-4" />
				</button>
			</div>
		</div>
		<!-- one tap for the usual amounts, and for the rate this customer paid last -->
		<div
			v-if="!line && (active || only) && (isWeight(uom) || dia.last_billed)"
			class="flex flex-wrap items-center gap-1.5"
		>
			<template v-if="isWeight(uom)">
				<button
					v-for="amount in QTY_CHIPS"
					:key="amount"
					type="button"
					class="tap min-h-8 rounded-full border px-3 text-sm font-medium tabular-nums"
					:class="
						qty === amount
							? 'border-transparent bg-brand-soft text-brand-ink'
							: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2'
					"
					:aria-label="`${amount} ${unit}`"
					@click="qty = amount"
				>
					{{ amount }}
				</button>
			</template>
			<button
				v-if="dia.last_billed"
				type="button"
				class="tap min-h-8 rounded-full border border-outline-gray-2 bg-surface-base px-3 text-sm font-medium tabular-nums text-ink-gray-7 hover:bg-surface-gray-2"
				@click="rate = dia.last_billed.rate"
			>
				Last billed {{ exactMoney(dia.last_billed.rate) }} ·
				{{ shortDate(dia.last_billed.date) }}
			</button>
		</div>
		<p v-if="wrong && !line" role="alert" class="text-sm text-ink-red-7">{{ wrong }}</p>
		<SupplyNote v-if="qty > 0" :line="{ qty, uom, available: dia.available }" />
	</div>
</template>

<script setup>
// One dia of the open colour, which is one item: its free stock, and the quantity and rate to add. Once
// it is on the list its boxes change the line itself.
import { computed, ref } from "vue";
import NumberBox from "@/components/NumberBox.vue";
import SupplyNote from "@/components/SupplyNote.vue";
import { exactMoney, quantity } from "@/utils/format";
import { QTY_CHIPS, isWeight, shortDate, unitLabel } from "@/utils/quickDeal";

const props = defineProps({
	dia: { type: Object, required: true },
	uom: { type: String, default: "" },
	// "MARS 200 TRUE NAVY", for the labels
	name: { type: String, required: true },
	// its line on the list, once added
	line: { type: Object, default: null },
	// the rate typed for this fabric last: its other colours and dias mostly sell at the same
	usualRate: { type: Number, default: null },
	// a deal needs the quantity; a lead's can be asked later
	qtyNeeded: { type: Boolean, default: false },
	// the colour's only dia: its quick amounts show at once
	only: { type: Boolean, default: false },
});
const emit = defineEmits(["add", "change", "remove", "details"]);

const unit = computed(() => unitLabel(props.uom));
const named = computed(() => `${props.name}${props.dia.width ? ` dia ${props.dia.width}` : ""}`);
const active = ref(false);
const tried = ref(false);
const typedQty = ref(null);
const typedRate = ref(undefined);

const qty = computed({
	get: () => (props.line ? props.line.qty || null : typedQty.value),
	set: (value) => (props.line ? emit("change", { qty: value }) : (typedQty.value = value)),
});
const rate = computed({
	get: () => {
		if (props.line) return props.line.rate;
		return typedRate.value === undefined ? props.usualRate : typedRate.value;
	},
	set: (value) => (props.line ? emit("change", { rate: value }) : (typedRate.value = value)),
});
const wrong = computed(() => {
	if (!tried.value && !props.line) return "";
	const needs = [
		props.qtyNeeded && !(qty.value > 0) && "quantity",
		!(rate.value > 0) && "rate",
	].filter(Boolean);
	return needs.length ? `Type the ${needs.join(" and the ")}.` : "";
});

function add() {
	tried.value = true;
	if (wrong.value) return;
	emit("add", { qty: qty.value || 0, rate: rate.value });
	// taken off again, the boxes start fresh
	tried.value = false;
	typedQty.value = null;
	typedRate.value = undefined;
}
</script>
