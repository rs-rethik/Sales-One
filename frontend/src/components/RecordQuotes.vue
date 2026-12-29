<template>
	<p v-if="!record.quotes.length" class="px-4 py-4 text-base text-ink-gray-6">
		{{
			!isDeal && !record.deal
				? "Quotations and orders are made from the deal. Convert this lead to a deal first."
				: isDeal && !record.customer
				? "No ERPNext customer yet: Quote or Order sets it up first."
				: `No quotations or orders for this ${isDeal ? "deal" : "lead"} yet.`
		}}
	</p>
	<router-link
		v-for="quote in record.quotes"
		:key="quote.name"
		:to="{
			name: quote.doctype === 'Sales Order' ? 'Order' : 'Quotation',
			params: { name: quote.name },
		}"
		class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
	>
		<LucideShoppingCart
			v-if="quote.doctype === 'Sales Order'"
			class="size-5 shrink-0 text-ink-gray-5"
		/>
		<LucideFileText v-else class="size-5 shrink-0 text-ink-gray-5" />
		<div class="flex min-w-0 flex-1 flex-col">
			<span class="truncate text-base text-ink-gray-9">{{ quote.name }}</span>
			<span class="truncate text-sm text-ink-gray-6">
				{{ quote.doctype === "Sales Order" ? "Order" : "Quote"
				}}<template v-if="quote.valid_till">
					· valid till
					{{ dayjs(quote.valid_till).format("D MMM") }}</template
				><template v-if="quote.delivery_date">
					· deliver by
					{{ dayjs(quote.delivery_date).format("D MMM") }}</template
				>
			</span>
			<StatusBadge :badge="docBadge(quote)" class="mt-1 self-start" />
		</div>
		<span class="shrink-0 text-base font-medium tabular-nums text-ink-gray-9">{{
			money(quote.grand_total, quote.currency)
		}}</span>
	</router-link>
</template>

<script setup>
// The quotations and orders made for a deal, or for the deal a lead became (Record.vue, RecordDesk.vue).
import dayjs from "dayjs";
import { computed } from "vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { docBadge } from "@/utils/documents";
import { money } from "@/utils/format";

const props = defineProps({ record: { type: Object, required: true } });
const isDeal = computed(() => props.record.doctype === "CRM Deal");
</script>
