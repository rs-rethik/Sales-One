<template>
	<button
		type="button"
		class="flex min-h-14 w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-2 text-left transition-colors first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
	>
		<ColourDot :hex="row.hex" />
		<!-- the name has the row's width: the status sits under it, not beside it -->
		<span class="flex min-w-0 flex-1 flex-col gap-0.5">
			<span class="break-words text-base font-medium leading-snug text-ink-gray-9">{{
				name
			}}</span>
			<span class="flex flex-wrap items-center gap-x-2 gap-y-0.5">
				<StockStatus :status="row.status" />
				<!-- the dias this colour comes in, the ones with the most to sell first -->
				<span v-if="row.dias?.length" class="min-w-0 text-xs tabular-nums text-ink-gray-6">
					<span class="sr-only">Dia </span>{{ row.dias.join(" · ")
					}}<template v-if="row.more_dias"> +{{ row.more_dias }} more</template>
				</span>
				<!-- found by its batch number: say which batch -->
				<span v-if="row.batch_no" class="min-w-0 break-words text-xs text-ink-blue-8">
					Batch <CodeText :text="row.batch_no" />
				</span>
			</span>
		</span>
		<span class="flex shrink-0 flex-col items-end">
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
// One colour of a fabric: its dot, name, status, dias, and the number to sell from (available) above
// what is physically there (stock).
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
