<template>
	<div class="relative">
		<input
			:id="id"
			v-model="value"
			type="text"
			autocomplete="off"
			class="field"
			:class="
				locked && 'cursor-default bg-surface-gray-2 pr-10 text-ink-gray-8 focus:ring-0'
			"
			:readonly="locked"
			:aria-readonly="locked"
			:placeholder="placeholder"
		/>
		<LucideLock
			v-if="locked"
			class="pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 text-ink-gray-5"
			aria-hidden="true"
		/>
	</div>
</template>

<script setup>
// A lead's company name. locked: it came from the GSTIN (GstinField.vue), so it can only change
// with the GSTIN; the lock shows why it can't be typed in.
const value = defineModel({ type: String, default: "" });
defineProps({
	id: { type: String, default: undefined },
	locked: { type: Boolean, default: false },
	placeholder: { type: String, default: "" },
});
</script>
