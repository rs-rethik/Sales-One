<template>
	<span
		class="grid size-10 shrink-0 place-items-center overflow-hidden rounded-field bg-surface-gray-2 text-ink-gray-5"
	>
		<img
			v-if="image && !broken"
			:src="image"
			alt=""
			class="size-full object-cover"
			loading="lazy"
			@error="broken = true"
		/>
		<LucidePackage v-else class="size-5" />
	</span>
</template>

<script setup>
import { ref } from "vue";

defineProps({ image: { type: String, default: "" } });
const broken = ref(false);
</script>
