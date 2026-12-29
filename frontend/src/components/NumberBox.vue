<template>
	<label
		class="flex h-10 min-w-0 items-center gap-1 rounded-control border bg-surface-base px-2.5 focus-within:border-brand focus-within:shadow-focus"
		:class="missing ? 'border-[color:var(--danger)]' : 'border-outline-gray-2'"
	>
		<span v-if="prefix" class="shrink-0 text-sm text-ink-gray-5">{{ prefix }}</span>
		<input
			:value="text"
			type="text"
			inputmode="decimal"
			autocomplete="off"
			class="w-full min-w-0 border-0 bg-transparent p-0 text-base font-semibold tabular-nums text-ink-gray-9 shadow-none outline-none placeholder:font-normal placeholder:text-ink-gray-5 focus:ring-0"
			:placeholder="placeholder"
			:aria-label="label"
			:aria-invalid="missing"
			@input="typed($event.target)"
			@focus="$event.target.select()"
		/>
		<span v-if="unit" class="max-w-[3rem] shrink-0 truncate text-sm text-ink-gray-5">{{
			unit
		}}</span>
	</label>
</template>

<script setup>
// A quantity or a rate, typed: digits and one dot only. Empty is null, and missing outlines it in red.
import { ref, watch } from "vue";

const number = defineModel({ type: Number, default: null });
defineProps({
	label: { type: String, required: true },
	placeholder: { type: String, default: "" },
	prefix: { type: String, default: "" },
	unit: { type: String, default: "" },
	missing: { type: Boolean, default: false },
});

// the box's own text, so "150." stays while a decimal is typed
const shown = (value) => (value == null ? "" : String(value));
const text = ref(shown(number.value));
watch(number, (value) => {
	const now = parseFloat(text.value);
	if ((Number.isFinite(now) ? now : null) !== (value ?? null)) text.value = shown(value);
});

function typed(box) {
	const clean = box.value.replace(/[^\d.]/g, "").replace(/(\..*)\./g, "$1");
	if (box.value !== clean) box.value = clean;
	text.value = clean;
	const value = parseFloat(clean);
	number.value = Number.isFinite(value) ? value : null;
}
</script>
