<template>
	<div
		class="no-scrollbar flex overflow-x-auto"
		:class="joined ? 'rounded-full bg-surface-gray-3 p-0.5' : 'gap-1.5 pb-0.5 md:pb-0'"
		role="tablist"
	>
		<button
			v-for="tab in tabs"
			:key="tab.value"
			type="button"
			role="tab"
			:aria-selected="modelValue === tab.value"
			class="flex shrink-0 items-center gap-1.5 tap rounded-full border px-3.5 text-sm font-medium transition-colors active:scale-[0.97]"
			:class="[
				joined ? 'min-h-8 py-1' : 'min-h-9 py-1.5',
				joined
					? modelValue === tab.value
						? 'border-transparent bg-surface-base font-semibold text-ink-gray-9 shadow-sm'
						: 'border-transparent text-ink-gray-6 hover:text-ink-gray-9'
					: modelValue === tab.value
					? 'border-transparent bg-brand-soft text-brand-ink'
					: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3',
			]"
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
	// one control with the picked tab raised, for the lists a page switches between
	joined: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue"]);
</script>
