<template>
	<div class="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
		<button
			v-for="tile in tiles"
			:key="tile.label"
			type="button"
			class="flex flex-col items-start gap-0.5 rounded-2xl border border-outline-gray-1 bg-surface-base px-3.5 py-3 text-left transition-colors hover:bg-surface-gray-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-4"
			@click="emit('select', tile.key)"
		>
			<span
				class="text-2xl font-semibold leading-tight tabular-nums tracking-tight"
				:class="tile.alert ? 'text-ink-red-7' : 'text-ink-gray-9'"
				>{{ tile.value }}</span
			>
			<span class="text-sm font-medium text-ink-gray-8">{{ tile.label }}</span>
			<span class="truncate text-sm text-ink-gray-6">{{ tile.sub }}</span>
		</button>
	</div>
</template>

<script setup>
defineProps({ tiles: { type: Array, required: true } });
const emit = defineEmits(["select"]);
</script>
