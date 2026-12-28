<template>
	<BottomSheet v-model="open" title="Deal preview" subtitle="Not saved yet" wide>
		<div class="bg-surface-gray-2 p-3 lg:p-5">
			<article class="paper" aria-label="The deal as a page">
				<header class="flex items-start justify-between gap-4 border-b-2 pb-4">
					<div class="flex min-w-0 items-center gap-3">
						<BrandLogo class="size-9 shrink-0" />
						<span class="text-base font-bold leading-tight">{{
							boot.company || "Pranera"
						}}</span>
					</div>
					<div class="shrink-0 text-right">
						<p class="text-lg font-bold uppercase tracking-[0.08em]">Deal</p>
						<p class="muted text-sm">{{ longDate() }}</p>
					</div>
				</header>

				<div class="grid gap-4 py-4 sm:grid-cols-2">
					<section>
						<h3>Customer</h3>
						<p class="text-base font-semibold">{{ deal.customer }}</p>
						<p class="muted text-sm">{{ deal.customerLine }}</p>
					</section>
					<section>
						<h3>Contact</h3>
						<p class="text-base font-semibold">{{ deal.contact }}</p>
						<p class="muted text-sm">{{ deal.contactLine }}</p>
					</section>
				</div>

				<table class="w-full text-left text-sm">
					<thead>
						<tr>
							<th class="max-sm:hidden">#</th>
							<th>Fabric</th>
							<th class="!text-right">Qty</th>
							<th class="!text-right">Rate</th>
							<th class="!text-right">Amount</th>
						</tr>
					</thead>
					<tbody>
						<tr v-for="(line, index) in deal.lines" :key="line.item_code">
							<td class="max-sm:hidden">{{ index + 1 }}</td>
							<td>
								<span class="font-semibold">{{ line.fabric }}</span>
								<span class="muted block text-xs">{{ lineNote(line) }}</span>
							</td>
							<td class="whitespace-nowrap text-right tabular-nums">
								{{ quantity(line.qty, unitLabel(line.uom)) }}
							</td>
							<td class="text-right tabular-nums">{{ exactMoney(line.rate) }}</td>
							<td class="text-right tabular-nums">
								{{ exactMoney(lineAmount(line)) }}
							</td>
						</tr>
					</tbody>
				</table>
				<div class="total flex items-baseline justify-between gap-3 px-2 py-2.5">
					<span class="text-sm font-semibold"
						>Total before tax<template v-if="deal.totalQty">
							· {{ deal.totalQty }}</template
						></span
					>
					<span class="text-lg font-bold tabular-nums">{{
						exactMoney(deal.value)
					}}</span>
				</div>

				<dl class="grid grid-cols-2 gap-x-4 gap-y-3 pt-4 text-sm">
					<div v-for="[label, value] in facts" :key="label">
						<dt>{{ label }}</dt>
						<dd class="font-medium">{{ value }}</dd>
					</div>
				</dl>
				<section v-if="deal.remarks" class="pt-4">
					<h3>Remarks</h3>
					<p class="whitespace-pre-line text-sm [overflow-wrap:anywhere]">
						{{ deal.remarks }}
					</p>
				</section>
			</article>
		</div>
		<template #footer>
			<footer class="flex shrink-0 flex-col gap-2 border-t border-outline-gray-1 px-4 py-3">
				<p v-if="error" role="alert" class="text-center text-sm text-ink-red-7">
					{{ error }}
				</p>
				<div class="grid grid-cols-[2fr_3fr_3fr] gap-2 lg:w-[26rem] lg:self-end">
					<Button
						size="lg"
						class="btn-lg"
						:disabled="Boolean(saving)"
						@click="open = false"
					>
						Edit
					</Button>
					<Button
						size="lg"
						class="btn-lg"
						:disabled="Boolean(saving)"
						:loading="saving === 'quote'"
						@click="emit('save', 'quote')"
					>
						Save &amp; quote
					</Button>
					<Button
						variant="solid"
						size="lg"
						class="btn-lg"
						:disabled="Boolean(saving)"
						:loading="saving === 'deal'"
						@click="emit('save', 'deal')"
					>
						Save deal
					</Button>
				</div>
			</footer>
		</template>
	</BottomSheet>
</template>

<script setup>
// The New deal form as a clean page, to check before saving. Drawn from the form: nothing is saved.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { boot } from "@/boot";
import { exactMoney, quantity } from "@/utils/format";
import { lineAmount, supply, unitLabel } from "@/utils/quickDeal";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	deal: { type: Object, required: true },
	saving: { type: String, default: "" },
	error: { type: String, default: "" },
});
const emit = defineEmits(["save"]);

const longDate = (value) => dayjs(value || undefined).format("D MMM YYYY");
const lineNote = (line) =>
	[
		line.colour,
		line.width && `Dia ${line.width}`,
		supply(line).kind === "mto" && "Made to order",
	]
		.filter(Boolean)
		.join(" · ");
const facts = computed(() =>
	[
		["Source", props.deal.source],
		["Expected closing", props.deal.closing && longDate(props.deal.closing)],
		["Next action", `${props.deal.nextAction} · ${longDate(props.deal.dueDate)}`],
		["Prepared by", boot.full_name],
	].filter(([, value]) => value)
);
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
@media (min-width: 1024px) {
	.paper {
		padding: 2.25rem;
	}
}
</style>
