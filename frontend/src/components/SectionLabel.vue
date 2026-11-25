<template>
	<div class="flex items-baseline justify-between gap-3 px-1">
		<h2 class="text-xs font-semibold uppercase tracking-[0.08em] text-ink-gray-6">
			{{ label }}
		</h2>
		<span v-if="caption" class="text-sm text-ink-gray-5">{{ caption }}</span>
	</div>
</template>

<script setup>
// A list's small label, with what the number on the right of each row means.
defineProps({
	label: { type: String, required: true },
	caption: { type: String, default: "" },
});
</script>
