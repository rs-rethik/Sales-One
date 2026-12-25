<template>
	<!-- a screen shows what it had last while it reads the latest: a thin line says so, once that takes
	     long enough to notice -->
	<div v-if="shown" class="refresh-line" role="status" aria-label="Updating"></div>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from "vue";
import { ui } from "@/ui";

const shown = ref(false);
let timer = null;
watch(
	() => ui.refreshing > 0,
	(busy) => {
		clearTimeout(timer);
		if (busy) timer = setTimeout(() => (shown.value = true), 400);
		else shown.value = false;
	},
	{ immediate: true }
);
onBeforeUnmount(() => clearTimeout(timer));
</script>

<style scoped>
.refresh-line {
	position: relative;
	z-index: 5;
	height: 2px;
	margin-bottom: -2px;
	flex-shrink: 0;
	overflow: hidden;
	background: var(--brand-soft);
}
.refresh-line::after {
	content: "";
	position: absolute;
	inset: 0;
	width: 40%;
	background: var(--brand);
	animation: refresh-line 1.1s ease-in-out infinite;
}
@keyframes refresh-line {
	from {
		transform: translateX(-100%);
	}
	to {
		transform: translateX(250%);
	}
}
@media (prefers-reduced-motion: reduce) {
	.refresh-line::after {
		width: 100%;
		animation: none;
	}
}
</style>
