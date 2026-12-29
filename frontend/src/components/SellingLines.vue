<template>
	<div class="lines" :class="fixed && 'lines-fixed'">
		<div
			class="line head border-b border-outline-gray-1 pb-2 text-xs font-semibold uppercase tracking-[0.06em] text-ink-gray-6"
			aria-hidden="true"
		>
			<span>Item</span>
			<span>Quantity</span>
			<span>Rate</span>
			<span class="text-right">Amount</span>
			<span v-if="!fixed" />
		</div>
		<ul class="flex flex-col">
			<li
				v-for="(line, index) in lines"
				:key="line.quotation_item || `${index}/${line.item_code}`"
				class="line border-t border-outline-gray-1 py-3 first:border-t-0"
			>
				<div class="item flex min-w-0 items-start gap-3">
					<ColourDot :hex="line.hex" class="mt-0.5" />
					<span class="flex min-w-0 flex-1 flex-col items-start">
						<span
							class="break-words text-base font-semibold leading-snug text-ink-gray-9"
							>{{ lineName(line) }}</span
						>
						<span class="break-words text-sm text-ink-gray-6">{{
							lineDetail(line) || line.item_code
						}}</span>
						<span
							v-if="line.available != null"
							class="mt-1 rounded-full px-2 py-px text-xs font-semibold tabular-nums"
							:class="stockBadge(line).tone"
							>{{ stockBadge(line).text }}</span
						>
					</span>
				</div>
				<div class="qty flex min-w-0 flex-col gap-1">
					<NumberBox
						:model-value="line.qty"
						:label="`Quantity of ${lineName(line)} ${lineDetail(line)}`"
						placeholder="Qty"
						:unit="unitLabel(line.uom)"
						:missing="qtyWrong(line, index)"
						@update:model-value="emit('change', index, { qty: $event })"
					/>
					<span
						v-if="limitText(line, index)"
						class="text-xs"
						:class="qtyWrong(line, index) ? 'text-ink-red-7' : 'text-ink-gray-6'"
						>{{ limitText(line, index) }}</span
					>
				</div>
				<div class="rate flex min-w-0 flex-col gap-1">
					<p
						v-if="line.quotation_item"
						class="flex h-10 items-center text-base tabular-nums text-ink-gray-9"
					>
						{{ exactMoney(line.rate) }}/{{ unitLabel(line.uom) }}
					</p>
					<template v-else>
						<NumberBox
							:model-value="line.rate"
							:label="`Rate of ${lineName(line)} ${lineDetail(line)}`"
							placeholder="Rate"
							prefix="₹"
							:unit="`/${unitLabel(line.uom)}`"
							:missing="line.rate == null"
							@update:model-value="emit('change', index, { rate: $event })"
						/>
						<span v-if="line.rate === 0" class="text-xs text-ink-amber-8"
							>Free of charge</span
						>
						<button
							v-if="line.last_billed && line.last_billed.rate !== line.rate"
							type="button"
							class="tap self-start text-left text-xs text-brand-ink hover:underline"
							@click="emit('change', index, { rate: line.last_billed.rate })"
						>
							Last billed {{ exactMoney(line.last_billed.rate) }}
						</button>
						<span v-else-if="line.last_billed" class="text-xs text-ink-gray-6">
							As billed {{ shortDate(line.last_billed.date) }}
						</span>
					</template>
				</div>
				<div class="amount flex items-center justify-between gap-3">
					<span class="amount-label text-sm text-ink-gray-6">Amount</span>
					<span class="text-base font-semibold tabular-nums text-ink-gray-9">{{
						lineAmount(line) ? exactMoney(lineAmount(line)) : "—"
					}}</span>
				</div>
				<div v-if="!fixed" class="remove">
					<button
						type="button"
						class="tap grid size-8 place-items-center rounded-control text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-red-7"
						:aria-label="`Remove ${lineName(line)} ${lineDetail(line)}`"
						@click="emit('remove', index)"
					>
						<LucideTrash2 class="size-4" />
					</button>
				</div>
			</li>
		</ul>
	</div>
</template>

<script setup>
// The items of a new quotation or order, each with its quantity and rate typed in place: rows under one
// heading where there is room, stacked on a phone or beside an open chat.
import ColourDot from "@/components/ColourDot.vue";
import NumberBox from "@/components/NumberBox.vue";
import { lineDetail, lineName } from "@/utils/cart";
import { exactMoney, quantity } from "@/utils/format";
import { lineAmount, shortDate, stockBadge, unitLabel } from "@/utils/quickDeal";

const props = defineProps({
	// a quoted line has quotation_item and max: its rate is fixed, and 0 leaves it out
	lines: { type: Array, required: true },
	// what each line may be, from the deal (utils/dealMatch.js)
	limits: { type: Array, default: () => [] },
	// the lines come from a deal or quotation: none is removed
	fixed: { type: Boolean, default: false },
});
const emit = defineEmits(["change", "remove"]);

function qtyWrong(line, index) {
	if (line.quotation_item) return line.qty > line.max;
	return !(line.qty > 0) || Boolean(props.limits[index]?.off);
}

function limitText(line, index) {
	const unit = unitLabel(line.uom);
	if (line.quotation_item) return `${quantity(line.max, unit)} left to order`;
	const limit = props.limits[index];
	if (!limit) return "";
	return limit.off
		? `Deal ${quantity(limit.qty, unit)}: type ${limit.from} to ${limit.to}`
		: `Deal ${quantity(limit.qty, unit)}`;
}
</script>

<style scoped>
.lines {
	container-type: inline-size;
}
.line {
	display: grid;
	grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) 2rem;
	grid-template-areas: "item item remove" "qty rate rate" "amount amount amount";
	gap: 0.625rem 0.75rem;
}
.lines-fixed .line {
	grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
	grid-template-areas: "item item" "qty rate" "amount amount";
}
.head {
	display: none;
}
.item {
	grid-area: item;
}
.qty {
	grid-area: qty;
}
.rate {
	grid-area: rate;
}
.amount {
	grid-area: amount;
}
.remove {
	grid-area: remove;
}
@container (min-width: 37rem) {
	.line,
	.lines-fixed .line {
		display: grid;
		grid-template-columns: minmax(0, 1fr) 7.5rem 8.5rem 6.5rem 2rem;
		grid-template-areas: none;
	}
	.lines-fixed .line {
		grid-template-columns: minmax(0, 1fr) 7.5rem 8.5rem 6.5rem;
	}
	.line > * {
		grid-area: auto;
	}
	.amount {
		height: 2.5rem;
		justify-content: flex-end;
	}
	.amount-label {
		display: none;
	}
	.remove {
		padding-top: 0.25rem;
	}
}
</style>
