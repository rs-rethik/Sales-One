<template>
	<article ref="sheet" class="paper" :aria-label="`The ${page.kind.toLowerCase()} as a page`">
		<header class="flex items-start justify-between gap-4 border-b-2 pb-4">
			<div class="flex min-w-0 items-center gap-3">
				<BrandLogo class="size-9 shrink-0" />
				<span class="text-base font-bold leading-tight">{{
					boot.company || "Pranera"
				}}</span>
			</div>
			<div class="shrink-0 text-right">
				<p class="text-lg font-bold uppercase tracking-[0.08em]">{{ page.kind }}</p>
				<p v-if="page.number" class="text-sm font-semibold">{{ page.number }}</p>
				<p class="muted text-sm">{{ longDate(page.date) }}</p>
			</div>
		</header>

		<div class="grid gap-4 py-4 sm:grid-cols-2">
			<section v-for="party in page.parties" :key="party.label" class="min-w-0">
				<h3>{{ party.label }}</h3>
				<p class="break-words text-base font-semibold">{{ party.name }}</p>
				<p class="muted break-words text-sm">{{ party.line }}</p>
			</section>
		</div>

		<table v-if="page.lines.length" class="w-full text-left text-sm">
			<thead>
				<tr>
					<th class="max-sm:hidden">#</th>
					<th>Item</th>
					<th class="!text-right">Qty</th>
					<th class="!text-right">Rate</th>
					<th class="!text-right">Amount</th>
				</tr>
			</thead>
			<tbody>
				<tr v-for="(line, index) in page.lines" :key="index">
					<td class="max-sm:hidden">{{ index + 1 }}</td>
					<td class="[overflow-wrap:anywhere]">
						<span class="font-semibold">{{ line.name }}</span>
						<span v-if="line.code" class="block text-xs">{{ line.code }}</span>
						<span v-if="line.description" class="muted block text-xs">{{
							line.description
						}}</span>
						<span v-if="line.note" class="muted block text-xs">{{ line.note }}</span>
					</td>
					<td class="text-right tabular-nums">
						{{ line.qty ? quantity(line.qty, line.uom) : "–" }}
					</td>
					<td class="text-right tabular-nums">{{ amount(line.rate) }}</td>
					<td class="text-right tabular-nums">{{ amount(line.amount) }}</td>
				</tr>
			</tbody>
		</table>
		<p v-else class="muted border-y py-4 text-center text-sm">No products yet.</p>
		<div v-if="page.total" class="total flex items-baseline justify-between gap-3 px-2 py-2.5">
			<span class="text-sm font-semibold"
				>Total before tax<template v-if="page.totalQty">
					· {{ page.totalQty }}</template
				></span
			>
			<span class="text-lg font-bold tabular-nums">{{ amount(page.total) }}</span>
		</div>

		<dl class="grid grid-cols-2 gap-x-4 gap-y-3 pt-4 text-sm">
			<div v-for="[label, value] in facts" :key="label" class="min-w-0">
				<dt>{{ label }}</dt>
				<dd class="break-words font-medium">{{ value }}</dd>
			</div>
		</dl>
		<section v-if="page.remarks" class="pt-4">
			<h3>Remarks</h3>
			<p class="whitespace-pre-line text-sm [overflow-wrap:anywhere]">{{ page.remarks }}</p>
		</section>
	</article>
</template>

<script setup>
// A deal or lead as a sheet of paper: DealPreview (not saved yet) and RecordPreview (saved).
// page: { kind, number, date, parties: [{ label, name, line }], lines: [{ name, code,
// description, note, qty, uom, rate, amount }], currency, total, totalQty, facts: [[label, value]], remarks }
import { computed, ref } from "vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { boot } from "@/boot";
import { exactMoney, longDate, quantity } from "@/utils/format";

const props = defineProps({ page: { type: Object, required: true } });

const facts = computed(() => props.page.facts.filter(([, value]) => value));
const amount = (value) => (value ? exactMoney(value, props.page.currency) : "–");

// Prints this sheet alone: a copy beside the app, which theme.css shows only on paper
const sheet = ref(null);
function print() {
	const copy = document.createElement("div");
	copy.className = "print-copy";
	copy.append(sheet.value.cloneNode(true));
	document.body.append(copy);
	window.addEventListener("afterprint", () => copy.remove(), { once: true });
	window.print();
}
defineExpose({ print });
</script>

<style scoped>
/* a sheet of paper: black on white in dark mode too */
.paper {
	padding: 1.25rem;
	background: #fff;
	color: #171717;
	border-radius: 0.375rem;
	box-shadow: 0 1px 4px rgb(0 0 0 / 0.14);
}
.paper header {
	border-color: #171717;
}
.muted {
	color: #5c5c5c;
}
h3,
dt {
	margin-bottom: 0.125rem;
	font-size: 0.6875rem;
	font-weight: 600;
	letter-spacing: 0.06em;
	text-transform: uppercase;
	color: #5c5c5c;
}
th,
td {
	padding: 0.5rem;
	vertical-align: top;
	border-bottom: 1px solid #dcdcdc;
}
th {
	font-size: 0.6875rem;
	letter-spacing: 0.04em;
	text-transform: uppercase;
	background: #f3f3f3;
}
.total {
	border-bottom: 2px solid #171717;
}
tr,
section {
	break-inside: avoid;
}
@media (min-width: 1024px) {
	.paper {
		padding: 2.25rem;
	}
}
@media print {
	.paper {
		padding: 0;
		box-shadow: none;
		print-color-adjust: exact;
		-webkit-print-color-adjust: exact;
	}
}
</style>
