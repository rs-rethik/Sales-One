<template>
	<router-link
		v-if="!disabled"
		:to="{ name: to }"
		class="relative flex flex-col items-center gap-0.5 pb-2 pt-2 text-xs transition-colors"
		:class="
			active
				? 'font-semibold text-brand-ink'
				: 'font-medium text-ink-gray-8 hover:text-ink-gray-9'
		"
		:aria-current="active ? 'page' : undefined"
	>
		<span
			class="relative grid h-7 w-14 place-items-center rounded-full transition-colors"
			:class="active ? 'bg-brand-soft' : ''"
		>
			<slot />
			<span
				v-if="badge"
				class="absolute -top-1 right-1.5 min-w-[18px] rounded-full bg-surface-red-5 px-1 text-center text-xs font-semibold leading-[18px] text-white"
				>{{ badge > 99 ? "99+" : badge }}</span
			>
		</span>
		{{ label }}
	</router-link>
	<span v-else class="flex flex-col items-center gap-0.5 pb-2 pt-2.5 text-xs text-ink-gray-4">
		<slot />
		{{ label }}
	</span>
</template>

<script setup>
defineProps({
	to: { type: String, required: true },
	label: { type: String, required: true },
	active: { type: Boolean, default: false },
	badge: { type: Number, default: 0 },
	disabled: { type: Boolean, default: false },
});
</script>
