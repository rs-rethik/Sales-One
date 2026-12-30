<template>
	<section
		class="desk-card rounded-card max-md:bg-surface-gray-2 max-md:p-4 md:!p-5"
		aria-label="Total"
	>
		<dl class="flex flex-col gap-1.5 md:ml-auto md:w-full md:max-w-sm">
			<div v-if="totalQty" class="flex justify-between gap-3 text-base text-ink-gray-7">
				<dt>Quantity</dt>
				<dd class="text-right tabular-nums">{{ totalQty }}</dd>
			</div>
			<div class="flex justify-between gap-3 text-base text-ink-gray-7">
				<dt>Total before tax</dt>
				<dd class="tabular-nums">{{ exactMoney(total) }}</dd>
			</div>
			<!-- the last figures stay, faded, while the new ones are worked out -->
			<template v-if="totals && !totalsError">
				<div
					v-for="tax in totals.taxes"
					:key="tax.label"
					class="flex justify-between gap-3 text-base text-ink-gray-7 transition-opacity"
					:class="counting && 'opacity-40'"
				>
					<dt class="min-w-0 break-words">
						{{ tax.label }}<template v-if="tax.rate"> · {{ tax.rate }}%</template>
					</dt>
					<dd class="shrink-0 tabular-nums">
						{{ exactMoney(tax.amount, totals.currency) }}
					</dd>
				</div>
				<div
					v-if="totals.rounding"
					class="flex justify-between gap-3 text-base text-ink-gray-7 transition-opacity"
					:class="counting && 'opacity-40'"
				>
					<dt>Rounding</dt>
					<dd class="tabular-nums">
						{{ exactMoney(totals.rounding, totals.currency) }}
					</dd>
				</div>
				<div
					class="mt-1.5 flex items-baseline justify-between gap-3 border-t border-outline-gray-2 pt-3 transition-opacity"
					:class="counting && 'opacity-40'"
				>
					<dt class="text-base font-semibold text-ink-gray-9">Total</dt>
					<dd class="text-xl font-bold tabular-nums text-ink-gray-9">
						{{ exactMoney(totals.grand_total, totals.currency) }}
					</dd>
				</div>
			</template>
		</dl>
		<div
			v-if="totalsError"
			class="mt-2 flex flex-col items-start gap-2 text-sm text-ink-red-7"
		>
			<p role="alert">The tax couldn't be worked out. {{ totalsError }}</p>
			<Button @click="recount">Try again</Button>
		</div>
		<p v-else-if="!totals" class="mt-1 text-sm text-ink-gray-6">
			{{
				counting
					? "Working out the tax…"
					: "The tax shows once the customer, quantities and rates are in."
			}}
		</p>
		<p
			v-else-if="!totals.taxes.length && !counting"
			class="mt-2 rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-amber-8"
		>
			ERPNext adds no tax here. Check the customer's address and the items' tax.
		</p>
	</section>
</template>

<script setup>
// Under the items of a quotation or order being made or changed: the quantity, and the taxes and total as
// ERPNext will save them, asked again as the lines change.
import { Button } from "frappe-ui";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { errorText } from "@/utils/api";
import { exactMoney, quantity } from "@/utils/format";
import { lineAmount, unitLabel } from "@/utils/quickDeal";

const props = defineProps({
	lines: { type: Array, required: true },
	// what the taxes depend on, as text; empty until they can be worked out
	ready: { type: String, default: "" },
	// asks the server for the totals
	count: { type: Function, required: true },
});

const total = computed(() => props.lines.reduce((sum, line) => sum + lineAmount(line), 0));
// "450 kg + 20 Pcs"
const totalQty = computed(() => {
	const units = {};
	for (const line of props.lines) {
		const unit = unitLabel(line.uom);
		if (line.qty > 0) units[unit] = (units[unit] || 0) + line.qty;
	}
	return Object.entries(units)
		.map(([unit, qty]) => quantity(qty, unit))
		.join(" + ");
});

const totals = ref(null);
const totalsError = ref("");
const counting = ref(false);
let counted = 0;
let countTimer = null;
async function recount() {
	const ask = ++counted;
	counting.value = true;
	totalsError.value = "";
	try {
		const result = await props.count();
		if (ask === counted) totals.value = result;
	} catch (e) {
		if (ask === counted) totalsError.value = errorText(e, "Check the connection.");
	} finally {
		if (ask === counted) counting.value = false;
	}
}
watch(
	() => props.ready,
	(ready) => {
		clearTimeout(countTimer);
		counted++;
		totalsError.value = "";
		counting.value = Boolean(ready);
		if (ready) countTimer = setTimeout(recount, 400);
		else totals.value = null;
	},
	{ immediate: true }
);
onBeforeUnmount(() => clearTimeout(countTimer));
</script>
