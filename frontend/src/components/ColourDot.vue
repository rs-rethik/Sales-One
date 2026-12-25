<template>
	<!-- the colour itself beside its name; grey with a dash when Sales One Settings has no code for it -->
	<span
		class="grid size-6 shrink-0 place-items-center rounded-full border border-outline-gray-3"
		:class="!hex && 'bg-surface-gray-3'"
		:style="hex ? { backgroundColor: hex } : null"
		aria-hidden="true"
	>
		<LucideMinus v-if="!hex" class="size-3 text-ink-gray-5" />
	</span>
</template>

<script setup>
defineProps({ hex: { type: String, default: null } });
</script>
