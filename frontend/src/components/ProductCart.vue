<template>
	<ul class="flex flex-col">
		<li
			v-for="(line, index) in lines"
			:key="`${index}/${line.item_code}`"
			class="flex flex-col gap-2 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
		>
			<div class="flex items-start gap-3">
				<ColourDot :hex="line.hex" class="mt-0.5" />
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="break-words text-base font-medium leading-snug text-ink-gray-9">{{
						lineName(line)
					}}</span>
					<span v-if="lineDetail(line)" class="break-words text-sm text-ink-gray-6">{{
						lineDetail(line)
					}}</span>
				</span>
				<button
					type="button"
					class="tap grid size-8 shrink-0 place-items-center rounded-control text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-red-7"
					:aria-label="`Remove ${lineName(line)} ${lineDetail(line)}`"
					@click="emit('remove', index)"
				>
					<LucideTrash2 class="size-4" />
				</button>
			</div>
			<div class="grid grid-cols-2 gap-2">
				<NumberBox
					:model-value="line.qty || null"
					:label="`Quantity on the list: ${lineName(line)} ${lineDetail(line)}`"
					placeholder="Qty"
					:unit="unitLabel(line.uom)"
					:missing="qtyNeeded && !(line.qty > 0)"
					@update:model-value="emit('change', index, { qty: $event })"
				/>
				<NumberBox
					:model-value="line.rate"
					:label="`Rate on the list: ${lineName(line)} ${lineDetail(line)}`"
					placeholder="Rate"
					prefix="₹"
					:unit="`/${unitLabel(line.uom)}`"
					:missing="!hasRate(line, qtyNeeded)"
					@update:model-value="emit('change', index, { rate: $event })"
				/>
			</div>
			<div class="flex items-center justify-between gap-3">
				<span
					class="rounded-full px-2 py-0.5 text-xs font-semibold tabular-nums"
					:class="stockBadge(line).tone"
					>{{ stockBadge(line).text }}</span
				>
				<span class="text-base font-semibold tabular-nums text-ink-gray-9">{{
					line.qty && line.rate ? exactMoney(lineAmount(line)) : "—"
				}}</span>
			</div>
		</li>
	</ul>
</template>

<script setup>
// The products picked so far, each with its quantity, rate and amount to change in place: beside the
// list on a laptop, in a sheet on a phone (ProductPicker.vue).
import ColourDot from "@/components/ColourDot.vue";
import NumberBox from "@/components/NumberBox.vue";
import { hasRate, lineDetail, lineName } from "@/utils/cart";
import { exactMoney } from "@/utils/format";
import { lineAmount, stockBadge, unitLabel } from "@/utils/quickDeal";

defineProps({
	lines: { type: Array, required: true },
	qtyNeeded: { type: Boolean, default: false },
});
const emit = defineEmits(["change", "remove"]);
</script>
