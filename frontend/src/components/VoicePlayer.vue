<template>
	<!-- the length from the server: a browser's own recording often doesn't say how long it is -->
	<div class="flex min-w-0 items-center gap-2">
		<audio
			:src="src"
			controls
			preload="none"
			class="h-10 w-full min-w-0 max-w-xs"
			aria-label="Voice note"
			@error="failed = true"
			@playing="failed = false"
		/>
		<span class="shrink-0 text-sm tabular-nums text-ink-gray-6">{{ clock(seconds) }}</span>
	</div>
	<p v-if="failed" role="alert" class="text-sm text-ink-red-7">
		This recording couldn't be played. Check your connection and try again.
	</p>
</template>

<script setup>
import { ref } from "vue";
import { clock } from "@/utils/recorder";

defineProps({
	src: { type: String, required: true },
	seconds: { type: Number, default: 0 },
});
const failed = ref(false);
</script>
