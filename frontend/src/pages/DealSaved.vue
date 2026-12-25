<template>
	<PageBody width="sm">
		<div v-if="saved" class="flex flex-col gap-4 pt-6">
			<div class="flex flex-col items-center gap-2 text-center">
				<span class="grid size-16 place-items-center rounded-full bg-surface-green-2">
					<LucideCheck class="size-8 text-ink-green-8" />
				</span>
				<h1 class="text-2xl font-bold text-ink-gray-9">Deal saved</h1>
				<p class="text-base text-ink-gray-6">{{ headline }}</p>
			</div>

			<SectionLabel label="What happens next" />
			<section v-if="saved.task" class="panel flex items-start gap-3 px-4 py-3">
				<span
					class="grid size-10 shrink-0 place-items-center rounded-field bg-surface-green-2"
				>
					<LucideListChecks class="size-5 text-ink-green-8" />
				</span>
				<span class="flex min-w-0 flex-col">
					<span class="text-base font-semibold text-ink-gray-9"
						>Task for you · due {{ dueText(saved.task.due_date).toLowerCase() }}</span
					>
					<span class="text-sm text-ink-gray-6"
						>{{ saved.task.title }}. Shows on Home under follow-ups.</span
					>
				</span>
			</section>
			<!-- made-to-order lines: the sales head gives the date (Phase 3); no date is promised here -->
			<section v-if="saved.mto" class="panel flex items-start gap-3 px-4 py-3">
				<span
					class="grid size-10 shrink-0 place-items-center rounded-field bg-surface-blue-2"
				>
					<LucideFactory class="size-5 text-ink-blue-8" />
				</span>
				<span class="flex min-w-0 flex-col">
					<span class="text-base font-semibold text-ink-gray-9">{{
						saved.mto.waits_for_customer
							? "MTO request after the set-up"
							: "MTO request saved"
					}}</span>
					<span class="text-sm text-ink-gray-6"
						>{{ mtoLines }}.
						{{
							saved.mto.waits_for_customer
								? `It goes to the Sales Head when ${saved.customer_name} is set up as a customer.`
								: "The Sales Head confirms the delivery date."
						}}
						Until then the deal shows “MTO date pending”.</span
					>
				</span>
			</section>
			<section v-if="!saved.customer" class="panel flex items-start gap-3 px-4 py-3">
				<span
					class="grid size-10 shrink-0 place-items-center rounded-field bg-surface-amber-2"
				>
					<LucideUserPlus class="size-5 text-ink-amber-8" />
				</span>
				<span class="flex min-w-0 flex-col">
					<span class="text-base font-semibold text-ink-gray-9"
						>Set up {{ saved.customer_name }} as a customer</span
					>
					<span class="text-sm text-ink-gray-6"
						>A quotation needs the customer in ERPNext. Create quotation sets it up
						first.</span
					>
				</span>
			</section>

			<Button
				variant="solid"
				size="lg"
				class="btn-lg w-full"
				@click="router.replace(quoteRoute(saved))"
			>
				Create quotation
			</Button>
			<Button
				size="lg"
				class="btn-lg w-full"
				@click="router.replace({ name: 'Deal', params: { name } })"
			>
				Open deal
			</Button>
			<button
				type="button"
				class="flex items-center justify-center gap-1.5 py-2 text-base font-semibold text-brand-ink"
				@click="router.replace({ name: 'NewDeal' })"
			>
				<LucidePlus class="size-4" /> Add another deal
			</button>
		</div>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";
import PageBody from "@/components/PageBody.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import { dueText, quantity, rupees } from "@/utils/format";
import { fabricName, lastSaved, quoteRoute, unitLabel } from "@/utils/quickDeal";

// After the quick New deal form: what was saved and what comes next. Opened again later (a reload),
// the page has nothing to show, so it opens the deal.
const props = defineProps({ name: { type: String, required: true } });
const router = useRouter();

const saved = computed(() => (lastSaved.value?.name === props.name ? lastSaved.value : null));
const headline = computed(() =>
	[
		saved.value.customer_name,
		rupees(saved.value.value),
		saved.value.uom ? quantity(saved.value.qty, saved.value.uom) : "",
	]
		.filter(Boolean)
		.join(" · ")
);

// "T 815 Maroon · 500 kg", one per made-to-order line
const mtoLines = computed(() => {
	const mto = saved.value?.mto;
	const rows = mto ? (mto.requests.length ? mto.requests : mto.lines) : [];
	return rows
		.map((row) => `${fabricName(row)} · ${quantity(row.quantity, unitLabel(row.uom))}`)
		.join(", ");
});

if (!saved.value) router.replace({ name: "Deal", params: { name: props.name } });
</script>
