<template>
	<!-- 300 kg or more is made to order; less than that above the stock is a warning only -->
	<p
		v-if="state.kind === 'mto'"
		class="rounded-field bg-surface-blue-1 px-3 py-2 text-sm text-ink-blue-8"
	>
		{{ MTO_FROM_KG }} kg or more is taken as MTO. Stock in hand:
		{{ quantity(state.available, unitLabel(line.uom)) }}.
	</p>
	<p
		v-else-if="state.kind === 'short'"
		class="flex items-start gap-1.5 rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-amber-8"
	>
		<LucideTriangleAlert class="mt-0.5 size-4 shrink-0" />
		<span
			>{{
				state.available > 0
					? `Only ${quantity(state.available, unitLabel(line.uom))} in stock.`
					: "Out of stock right now."
			}}
			The line is saved as ready stock.</span
		>
	</p>
</template>

<script setup>
import { computed } from "vue";
import { quantity } from "@/utils/format";
import { supply, unitLabel } from "@/utils/quickDeal";
import { MTO_FROM_KG } from "@/utils/stockRequest";

// How a deal line will be supplied, under its quantity.
const props = defineProps({ line: { type: Object, required: true } });
const state = computed(() => supply(props.line));
</script>
