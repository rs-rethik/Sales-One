<template>
	<div class="flex items-center gap-2.5">
		<span
			class="text-xs font-semibold uppercase tracking-[0.08em] text-ink-gray-5"
			aria-hidden="true"
			>{{ label }}</span
		>
		<div class="flex flex-wrap gap-2" role="radiogroup" :aria-label="label">
			<button
				v-for="option in options"
				:key="option.value"
				type="button"
				role="radio"
				:aria-checked="value === option.value"
				class="tap min-h-8 rounded-full border px-3.5 py-1 text-sm transition-colors"
				:class="
					value === option.value
						? 'border-brand bg-brand-soft font-semibold text-brand-ink'
						: 'border-outline-gray-2 bg-surface-base font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3'
				"
				@click="value = option.value"
			>
				{{ option.label }}
			</button>
		</div>
	</div>
</template>

<script setup>
// One of a list's quick filters, named: STATUS Open · Won · Lost.
defineProps({
	label: { type: String, required: true },
	options: { type: Array, required: true },
});
const value = defineModel({ type: String, required: true });
</script>
