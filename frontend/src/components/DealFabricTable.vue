<template>
	<table class="w-full text-left text-sm">
		<thead class="bg-surface-gray-1 text-xs uppercase tracking-[0.06em] text-ink-gray-6">
			<tr>
				<th>Fabric</th>
				<th>Colour</th>
				<th>Dia</th>
				<!-- a tablet shows the stock under the fabric -->
				<th class="max-lg:hidden">Stock</th>
				<th class="!text-right">Qty</th>
				<th class="!text-right">Rate</th>
				<th class="!text-right">Value</th>
				<th><span class="sr-only">Remove</span></th>
			</tr>
		</thead>
		<tbody>
			<tr
				v-for="(line, index) in lines"
				:key="line.item_code"
				class="border-t border-outline-gray-1"
			>
				<td class="font-semibold text-ink-gray-9">
					{{ line.fabric }}
					<span
						v-if="supply(line).kind === 'mto'"
						class="block text-xs font-normal text-ink-gray-6 max-lg:hidden"
						>MTO · {{ MTO_FROM_KG }} kg or more</span
					>
					<span
						class="mt-1 inline-block whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-semibold tabular-nums lg:hidden"
						:class="stockBadge(line).tone"
						>{{ stockBadge(line).text }}</span
					>
				</td>
				<td>{{ line.colour || "None" }}</td>
				<td>{{ line.width || "–" }}</td>
				<td class="max-lg:hidden">
					<span
						class="whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-semibold tabular-nums"
						:class="stockBadge(line).tone"
						>{{ stockBadge(line).text }}</span
					>
				</td>
				<td class="text-right">
					<span class="inline-flex items-center gap-1.5">
						<input
							:value="line.qty || ''"
							type="number"
							min="0"
							class="cell-field w-20"
							:aria-label="`Quantity of ${line.fabric} ${line.colour}`"
							@input="set(index, { qty: Number($event.target.value) || 0 })"
						/>
						{{ unitLabel(line.uom) }}
					</span>
				</td>
				<td class="text-right">
					<span class="inline-flex items-center gap-1.5">
						₹
						<input
							:value="line.rate ?? ''"
							type="number"
							min="0"
							class="cell-field w-20"
							:class="line.rate == null && '!border-outline-amber-3'"
							:aria-label="`Rate of ${line.fabric} ${line.colour}`"
							@input="
								set(index, {
									rate:
										$event.target.value === ''
											? null
											: Number($event.target.value),
								})
							"
						/>
					</span>
					<span class="block text-xs text-ink-gray-6">{{ rateHint(line) }}</span>
				</td>
				<td class="text-right font-semibold tabular-nums text-ink-gray-9">
					{{ rupees(lineAmount(line)) }}
				</td>
				<td class="w-10 !pl-0">
					<button
						type="button"
						class="grid size-7 place-items-center rounded-control text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-red-7"
						:aria-label="`Remove ${line.fabric} ${line.colour} from the deal`"
						@click="emit('remove', index)"
					>
						<LucideTrash2 class="size-4" />
					</button>
				</td>
			</tr>
		</tbody>
		<tfoot class="border-t border-outline-gray-1 bg-surface-gray-1 text-ink-gray-9">
			<tr>
				<td colspan="3" class="font-semibold">Deal value</td>
				<td class="max-lg:hidden" />
				<td class="text-right font-semibold tabular-nums">{{ totalQty }}</td>
				<td />
				<td class="text-right text-lg font-bold tabular-nums">{{ rupees(value) }}</td>
				<td />
			</tr>
		</tfoot>
	</table>
</template>

<script setup>
// The deal's fabrics on a laptop: one row per item, quantity and rate typed in place. A phone shows
// the same lines as cards (DealFabricCard.vue).
import { rupees } from "@/utils/format";
import { lineAmount, rateHint, stockBadge, supply, unitLabel } from "@/utils/quickDeal";
import { MTO_FROM_KG } from "@/utils/stockRequest";

const props = defineProps({
	lines: { type: Array, required: true },
	totalQty: { type: String, default: "" },
	value: { type: Number, default: 0 },
});
const emit = defineEmits(["update", "remove"]);

const set = (index, change) => emit("update", index, { ...props.lines[index], ...change });
</script>

<style scoped>
th {
	@apply px-2 py-2 font-semibold first:pl-4 lg:px-3 lg:first:pl-4;
}
td {
	@apply px-2 py-2.5 align-middle first:pl-4 lg:px-3 lg:first:pl-4;
}
.cell-field {
	@apply h-8 rounded-control border border-outline-gray-2 bg-surface-base px-2 text-right text-sm font-medium tabular-nums text-ink-gray-9 focus:border-brand focus:shadow-focus focus:outline-none focus:ring-0;
}
</style>
