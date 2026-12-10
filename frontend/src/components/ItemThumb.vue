<template>
	<span
		class="grid shrink-0 place-items-center overflow-hidden rounded-field bg-surface-gray-2 text-ink-gray-5"
		:class="large ? 'size-14' : 'size-10'"
	>
		<img
			v-if="image && !broken"
			:src="image"
			alt=""
			class="size-full object-cover"
			loading="lazy"
			@error="broken = true"
		/>
		<LucidePackage v-else :class="large ? 'size-6' : 'size-5'" />
	</span>
</template>

<script setup>
import { ref } from "vue";

// large: the Stock page's cards
defineProps({ image: { type: String, default: "" }, large: { type: Boolean, default: false } });
const broken = ref(false);
</script>
