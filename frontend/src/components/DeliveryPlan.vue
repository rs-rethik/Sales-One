<template>
	<!-- how each line goes to the customer: from stock by the wanted date, or made to order -->
	<section class="panel flex flex-col divide-y divide-outline-gray-1">
		<p
			v-for="row in rows"
			:key="row.line.item_code"
			class="flex items-start gap-3 px-4 py-3 text-sm"
		>
			<span
				class="grid size-8 shrink-0 place-items-center rounded-field"
				:class="TONES[row.kind].icon"
			>
				<LucideFactory v-if="row.kind === 'mto'" class="size-4" />
				<LucideTriangleAlert v-else-if="row.kind === 'short'" class="size-4" />
				<LucidePackageCheck v-else class="size-4" />
			</span>
			<span class="min-w-0 flex-1 text-ink-gray-7">
				<strong class="font-semibold text-ink-gray-9">{{ fabricName(row.line) }}</strong>
				· {{ quantity(row.line.qty, unitLabel(row.line.uom)) }}
				<span :class="TONES[row.kind].text">{{ row.text }}</span>
			</span>
		</p>
	</section>
</template>

<script setup>
import { computed } from "vue";
import { quantity } from "@/utils/format";
import { fabricName, shortDate, supply, unitLabel } from "@/utils/quickDeal";

// Under "Delivery wanted by" on the New deal form: what can go from stock by that date and what is
// made to order, whose date the sales head gives after the deal is saved.
const props = defineProps({
	lines: { type: Array, required: true },
	date: { type: String, default: "" },
});

const TONES = {
	stock: { icon: "bg-surface-green-2 text-ink-green-8", text: "" },
	short: { icon: "bg-surface-amber-2 text-ink-amber-8", text: "text-ink-amber-8" },
	mto: { icon: "bg-surface-blue-2 text-ink-blue-8", text: "" },
};

const rows = computed(() =>
	props.lines.map((line) => {
		const state = supply(line);
		const uom = unitLabel(line.uom);
		const text = {
			stock: props.date
				? `can go from stock by ${shortDate(props.date)}.`
				: "can go from stock.",
			short:
				state.available > 0
					? `Only ${quantity(state.available, uom)} in stock.`
					: "Out of stock right now.",
			mto: "is MTO. The Sales Head confirms the date after you save. Don't promise a date to the customer yet.",
		}[state.kind];
		return { line, kind: state.kind, text };
	})
);
</script>
