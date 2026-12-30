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

	<OrderContact :details="details" />
</template>

<script setup>
// A sales order's dates, terms and people, its contact and addresses (sales_one/order_details.py): only what is filled in.
import dayjs from "dayjs";
import { computed } from "vue";
import OrderContact from "@/components/OrderContact.vue";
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
</script>
