<template>
	<span
		class="shrink-0 rounded-full px-2 py-px text-xs font-semibold"
		:class="TONES[status] || TONES.Available"
		>{{ status }}</span
	>
</template>

<script setup>
// Available, Low or Out: the word as well as the colour, so it reads without telling colours apart.
defineProps({ status: { type: String, required: true } });
const TONES = {
	Available: "bg-surface-green-2 text-ink-green-8",
	Low: "bg-surface-amber-2 text-ink-amber-8",
	Out: "bg-surface-red-2 text-ink-red-8",
};
</script>
