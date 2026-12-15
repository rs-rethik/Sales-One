<template>
	<button
		type="button"
		class="flex min-h-14 w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-2 text-left transition-colors first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
	>
		<ColourDot :hex="row.hex" />
		<span class="flex min-w-0 flex-1 flex-col">
			<span class="line-clamp-2 text-base leading-snug text-ink-gray-9">{{ name }}</span>
			<!-- found by its batch number: say which batch -->
			<span v-if="row.batch_no" class="truncate text-xs text-ink-blue-8">
				Batch <CodeText :text="row.batch_no" />
			</span>
		</span>
		<StockStatus :status="row.status" />
		<span class="flex w-[5.5rem] shrink-0 flex-col items-end">
			<span class="text-lg font-bold leading-tight tabular-nums" :class="figure">
				<span class="sr-only">Available </span>{{ quantity(row.available) }}
			</span>
			<span class="text-xs tabular-nums text-ink-gray-6"
				>stock {{ quantity(row.in_stock) }}</span
			>
		</span>
	</button>
</template>

<script setup>
// One colour of a fabric: its dot, name, status, and the number to sell from (available) above what
// is physically there (stock).
import { computed } from "vue";
import CodeText from "@/components/CodeText.vue";
import ColourDot from "@/components/ColourDot.vue";
import StockStatus from "@/components/StockStatus.vue";
import { quantity } from "@/utils/format";

const props = defineProps({
	row: { type: Object, required: true },
	// My recent names the fabric too: "Mars 200 · True Navy"
	withFabric: { type: Boolean, default: false },
});
const name = computed(() => {
	const colour = props.row.colour || "No colour";
	return props.withFabric ? `${props.row.fabric} · ${colour}` : colour;
});
const figure = computed(() =>
	props.row.status === "Out" ? "text-ink-gray-5" : "text-ink-blue-8"
);
</script>
