<template>
	<div
		class="flex h-9 items-center gap-0.5 rounded-pill border px-0.5 border-outline-gray-2 bg-surface-base"
		role="group"
		:aria-label="`Quantity of ${name}`"
	>
		<button
			type="button"
			class="tap grid size-8 shrink-0 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
			:aria-label="atLeast ? `Take ${name} off` : `One ${uom} less`"
			@click="down"
		>
			<LucideTrash2 v-if="atLeast" class="size-4 text-ink-red-7" />
			<LucideMinus v-else class="size-4" />
		</button>
		<label class="flex min-w-0 flex-1 items-baseline justify-center gap-0.5">
			<input
				:value="text"
				type="text"
				inputmode="decimal"
				class="w-full min-w-0 border-0 bg-transparent p-0 text-center text-sm font-semibold tabular-nums text-ink-gray-9 shadow-none outline-none placeholder:font-normal placeholder:text-ink-gray-5 focus:ring-0"
				placeholder="Qty"
				:aria-label="`Quantity of ${name} in ${uom}`"
				@input="typed($event.target)"
				@focus="$event.target.select()"
			/>
			<span
				v-if="uom && showUom"
				class="max-w-[2.5rem] shrink-0 truncate text-xs text-ink-gray-5"
				>{{ uom }}</span
			>
		</label>
		<button
			type="button"
			class="tap grid size-8 shrink-0 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
			:aria-label="`One ${uom} more`"
			@click="qty = (Number(qty) || 0) + 1"
		>
			<LucidePlus class="size-4" />
		</button>
	</div>
</template>

<script setup>
// A product's quantity in the cart: − and + by one, or typed (any amount, decimals for Kg). Empty is
// fine: a lead's quantity is "if known". − at 1 or below is a bin that takes the product off.
import { computed, ref, watch } from "vue";

const qty = defineModel({ type: Number, default: null });
defineProps({
	name: { type: String, required: true },
	uom: { type: String, default: "" },
	// a narrow product card says the unit elsewhere ("40 Nos free"): the number gets the room
	showUom: { type: Boolean, default: true },
});
const emit = defineEmits(["remove"]);

const atLeast = computed(() => !qty.value || qty.value <= 1);

function down() {
	if (atLeast.value) emit("remove");
	else qty.value = Math.max(1, Number(qty.value) - 1);
}

// the box's own text, so "1." stays while a decimal is typed
const text = ref(qty.value == null ? "" : String(qty.value));
watch(qty, (value) => {
	if (parseFloat(text.value) !== value) text.value = value == null ? "" : String(value);
});

function typed(box) {
	// digits and one dot only; letters and signs never show
	const clean = box.value.replace(/[^\d.]/g, "").replace(/(\..*)\./g, "$1");
	if (box.value !== clean) box.value = clean;
	text.value = clean;
	const number = parseFloat(clean);
	qty.value = Number.isFinite(number) ? number : null;
}
</script>
