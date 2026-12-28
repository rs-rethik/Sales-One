<template>
	<button
		type="button"
		class="tap flex h-9 items-center gap-1.5 self-start rounded-full border border-outline-gray-3 bg-surface-base pl-2.5 pr-3.5 text-sm font-medium text-ink-gray-9 transition-colors hover:border-brand hover:bg-brand-soft hover:text-brand-ink active:scale-[0.97]"
		:aria-label="label === 'Back' ? undefined : `Back to ${label}`"
	>
		<LucideArrowLeft class="size-4 shrink-0" aria-hidden="true" /> {{ label }}
	</button>
</template>

<script setup>
// The way back at the head of a page, the same on every page.
defineProps({ label: { type: String, default: "Back" } });
</script>
