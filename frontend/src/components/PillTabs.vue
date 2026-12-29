<template>
	<div class="no-scrollbar flex gap-1.5 overflow-x-auto pb-0.5 md:pb-0" role="tablist">
		<button
			v-for="tab in tabs"
			:key="tab.value"
			type="button"
			role="tab"
			:aria-selected="modelValue === tab.value"
			class="flex shrink-0 items-center gap-1.5 tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors active:scale-[0.97]"
			:class="
				modelValue === tab.value
					? 'border-transparent bg-brand-soft text-brand-ink'
					: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3'
			"
			@click="emit('update:modelValue', tab.value)"
		>
			{{ tab.label }}
			<span
				v-if="tab.count !== undefined && tab.count !== null"
				class="tabular-nums"
				:class="modelValue === tab.value ? 'opacity-75' : 'text-ink-gray-5'"
				>{{ tab.count }}</span
			>
		</button>
	</div>
</template>

<script setup>
defineProps({
	modelValue: { type: String, required: true },
	tabs: { type: Array, required: true },
});
const emit = defineEmits(["update:modelValue"]);
</script>
