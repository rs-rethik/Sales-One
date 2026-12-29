<template>
	<span class="flex min-w-0 flex-col items-start [overflow-wrap:anywhere]">
		<span class="text-base font-semibold leading-snug text-ink-gray-9">{{ texts.name }}</span>
		<span v-if="texts.code" class="text-sm text-ink-gray-7">{{ texts.code }}</span>
		<!-- two lines are enough to know it; the rest shows on hover -->
		<span
			v-if="texts.description"
			class="line-clamp-2 text-xs leading-snug text-ink-gray-6"
			:title="texts.description"
			>{{ texts.description }}</span
		>
		<slot />
	</span>
</template>

<script setup>
// One item in a list: commercial name, item code, description (utils/itemText.js). The slot goes under it.
import { computed } from "vue";
import { itemTexts } from "@/utils/itemText";

const props = defineProps({ item: { type: Object, required: true } });
const texts = computed(() => itemTexts(props.item));
</script>
