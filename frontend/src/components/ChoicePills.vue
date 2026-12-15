<template>
	<div class="flex flex-wrap gap-2" role="radiogroup">
		<button
			v-for="option in options"
			:key="option"
			type="button"
			role="radio"
			:aria-checked="modelValue === option"
			class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors active:scale-[0.97]"
			:class="
				modelValue === option
					? 'border-transparent bg-brand-soft text-brand-ink'
					: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3'
			"
			@click="emit('update:modelValue', modelValue === option ? '' : option)"
		>
			{{ option }}
		</button>
	</div>
</template>

<script setup>
defineProps({
	modelValue: { type: String, default: "" },
	options: { type: Array, required: true },
});
const emit = defineEmits(["update:modelValue"]);
</script>
