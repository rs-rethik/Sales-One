<template>
	<span
		v-if="badge"
		class="shrink-0 rounded-full px-2 py-0.5 text-xs font-medium"
		:class="TONE_CLASSES[badge.tone]"
		>{{ badge.text }}</span
	>
</template>

<script setup>
import { TONE_CLASSES } from "@/utils/format";

defineProps({ badge: { type: Object, default: null } });
</script>
