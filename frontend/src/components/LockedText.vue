<template>
	<div
		role="textbox"
		aria-readonly="true"
		class="field flex items-center gap-2 !bg-surface-gray-2 text-ink-gray-8"
	>
		<span class="min-w-0 flex-1 truncate">{{ text }}</span>
		<LucideLock class="size-4 shrink-0 text-ink-gray-5" aria-hidden="true" />
	</div>
</template>

<script setup>
// A form field that is only shown: the user can't change it on this form, as the lock says.
defineProps({ text: { type: String, required: true } });
</script>
