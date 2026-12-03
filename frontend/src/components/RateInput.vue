<template>
	<label
		class="flex h-9 min-w-0 items-center gap-1 rounded-pill border bg-surface-base px-3"
		:class="missing ? 'border-[color:var(--danger)]' : 'border-outline-gray-2'"
	>
		<span class="shrink-0 text-sm text-ink-gray-5">₹</span>
		<input
			:value="text"
			type="text"
			inputmode="decimal"
			class="w-full min-w-0 border-0 bg-transparent p-0 text-sm font-semibold tabular-nums text-ink-gray-9 shadow-none outline-none placeholder:font-normal placeholder:text-ink-gray-5 focus:ring-0"
			placeholder="Rate"
			:aria-label="`Rate of ${name}${uom ? ` per ${uom}` : ''}, before tax`"
			:aria-invalid="missing"
			@input="typed($event.target)"
			@focus="$event.target.select()"
		/>
		<span v-if="uom" class="max-w-[3rem] shrink-0 truncate text-xs text-ink-gray-5"
			>/ {{ uom }}</span
		>
	</label>
</template>

<script setup>
// The rate a salesperson quotes for a product, per unit and before tax. Digits and one dot only;
// empty means not given yet, and the box is outlined red so it gets noticed.
import { computed, ref, watch } from "vue";

const rate = defineModel({ type: Number, default: null });
defineProps({
	name: { type: String, required: true },
	uom: { type: String, default: "" },
});

const missing = computed(() => rate.value == null);

// the box's own text, so "150." stays while a decimal is typed
const text = ref(rate.value == null ? "" : String(rate.value));
watch(rate, (value) => {
	if (parseFloat(text.value) !== value) text.value = value == null ? "" : String(value);
});

function typed(box) {
	const clean = box.value.replace(/[^\d.]/g, "").replace(/(\..*)\./g, "$1");
	if (box.value !== clean) box.value = clean;
	text.value = clean;
	const number = parseFloat(clean);
	rate.value = Number.isFinite(number) ? number : null;
}
</script>
