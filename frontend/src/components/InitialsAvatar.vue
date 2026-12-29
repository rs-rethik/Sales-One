<template>
	<span
		class="inline-grid shrink-0 select-none place-items-center font-semibold"
		:class="[tone, square ? 'size-9 rounded-field text-xs' : [sizes[size], 'rounded-full']]"
		aria-hidden="true"
		>{{ initials(name) }}</span
	>
</template>

<script setup>
import { computed } from "vue";
import { initials } from "@/utils/format";

// Same look as Pranera Connect: the same name always gets the same soft colour.
const props = defineProps({
	name: { type: String, default: "" },
	size: { type: String, default: "md" },
	// a table's row
	square: { type: Boolean, default: false },
});

const TONES = [
	"bg-surface-green-2 text-ink-green-8",
	"bg-surface-blue-2 text-ink-blue-8",
	"bg-surface-amber-2 text-ink-amber-8",
	"bg-surface-violet-2 text-ink-violet-8",
	"bg-surface-red-2 text-ink-red-8",
	"bg-surface-cyan-2 text-ink-cyan-8",
];
const sizes = { xs: "size-6 text-[10px]", sm: "size-8 text-xs", md: "size-10 text-sm" };
const tone = computed(() => {
	let h = 0;
	for (const ch of props.name || "") h = (h * 31 + ch.charCodeAt(0)) >>> 0;
	return TONES[h % TONES.length];
});
</script>
