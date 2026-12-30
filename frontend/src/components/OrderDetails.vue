<template>
	<SectionCard title="Order details">
		<dl class="flex flex-col gap-2 px-4 pb-4 text-base">
			<div v-for="[label, value] in facts" :key="label" class="flex gap-3">
				<dt class="w-32 shrink-0 text-ink-gray-6">{{ label }}</dt>
				<dd class="min-w-0 flex-1 text-ink-gray-9 [overflow-wrap:anywhere]">
					{{ value }}
				</dd>
			</div>
		</dl>
	</SectionCard>

	<SectionCard v-if="details.contact_display || addresses.length" title="Contact and address">
		<div class="flex flex-col gap-3 px-4 pb-4 text-base">
			<div v-if="details.contact_display" class="flex flex-wrap items-center gap-x-3">
				<span class="text-ink-gray-9">{{ details.contact_display }}</span>
				<a
					v-if="details.contact_mobile"
					:href="`tel:${details.contact_mobile}`"
					class="tap flex items-center gap-1.5 text-brand-ink hover:underline"
				>
					<LucidePhone class="size-4" aria-hidden="true" /> {{ details.contact_mobile }}
				</a>
			</div>
			<div v-for="[label, text] in addresses" :key="label">
				<h3 class="text-sm text-ink-gray-6">{{ label }}</h3>
				<p class="whitespace-pre-line text-ink-gray-9 [overflow-wrap:anywhere]">
					{{ text }}
				</p>
			</div>
		</div>
	</SectionCard>
</template>

<script setup>
// A sales order's dates, terms, people and addresses (sales_one/order_details.py): only what is filled in.
import dayjs from "dayjs";
import { computed } from "vue";
import SectionCard from "@/components/SectionCard.vue";
import { exactMoney } from "@/utils/format";

const props = defineProps({
	details: { type: Object, required: true },
	currency: { type: String, default: "" },
});
const day = (date) => date && dayjs(date).format("D MMM YYYY");

const facts = computed(() => {
	const d = props.details;
	return [
		["Order date", day(d.transaction_date)],
		["Deliver by", day(d.delivery_date)],
		["Customer's PO", [d.po_no, day(d.po_date)].filter(Boolean).join(" · ")],
		["Billed", d.per_billed && `${Math.round(d.per_billed)}%`],
		["Advance paid", d.advance_paid && exactMoney(d.advance_paid, props.currency)],
		["Payment terms", d.payment_terms],
		["Delivery terms", d.delivery_terms],
		["Deliver to", d.delivery_to],
		["Transporter", d.transporter_name],
		["Packing", d.packing_type],
		["Ships from", d.warehouse],
		["Sales person", d.sales_people.join(", ")],
		["Made by", d.made_by],
		["Submitted by", d.submitted_by !== d.made_by && d.submitted_by],
	].filter(([, value]) => value);
});

const addresses = computed(() => {
	const { billing_address: billing, delivery_address: delivery } = props.details;
	if (billing && billing === delivery) return [["Billing and delivery address", billing]];
	return [
		["Delivery address", delivery],
		["Billing address", billing],
	].filter(([, text]) => text);
});
</script>
