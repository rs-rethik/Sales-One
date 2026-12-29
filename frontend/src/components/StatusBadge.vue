<template>
	<span
		v-if="badge"
		class="shrink-0 whitespace-nowrap rounded-full"
		:class="[
			TONE_CLASSES[badge.tone],
			large
				? 'inline-flex items-center gap-2 px-3 py-1.5 text-base font-semibold'
				: 'px-2 py-0.5 text-xs font-medium',
		]"
	>
		<span v-if="large" class="size-2 shrink-0 rounded-full bg-current" aria-hidden="true" />
		<span
			v-else-if="dot"
			class="mr-1 inline-block size-1.5 rounded-full bg-current align-middle"
			aria-hidden="true"
		/>
		{{ badge.text }}
	</span>
</template>

<script setup>
import { TONE_CLASSES } from "@/utils/format";

defineProps({
	badge: { type: Object, default: null },
	// beside a page's title
	large: { type: Boolean, default: false },
	// a stage or state in a table
	dot: { type: Boolean, default: false },
});
</script>
