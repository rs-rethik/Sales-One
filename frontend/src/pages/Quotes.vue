<template>
	<PageBody
		:title="pageTitle"
		:subtitle="boot.is_manager ? 'Everyone in your team' : 'The ones you made'"
		:create="
			kind === 'orders' && isDesktop
				? { to: { name: 'NewOrder' }, label: 'New sales order' }
				: { to: { name: 'NewQuotation' }, label: 'New quotation' }
		"
		hero
	>
		<!-- a laptop has Quotations and Sales orders in its top bar -->
		<template v-if="!isDesktop" #hero>
			<PillTabs
				v-model="kind"
				:tabs="[
					{ value: 'quotes', label: 'Quotations' },
					{ value: 'orders', label: 'Open orders' },
				]"
			/>
		</template>
		<SkeletonRows v-if="loading && !rows" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>
		<p
			v-else-if="!rows.length"
			class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			{{ kind === "quotes" ? "No quotations yet." : "No open orders." }}
		</p>
		<section v-else class="panel flex flex-col">
			<router-link
				v-for="row in rows"
				:key="row.name"
				:to="{
					name: kind === 'quotes' ? 'Quotation' : 'Order',
					params: { name: row.name },
				}"
				class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-3 text-left first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
			>
				<InitialsAvatar :name="row.customer_name || row.party_name || row.customer" />
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-base font-medium text-ink-gray-9">{{
						row.customer_name || row.party_name || row.customer
					}}</span>
					<span class="truncate text-sm text-ink-gray-6">
						{{ row.name
						}}<template v-if="kind === 'orders'">
							· {{ Math.round(row.per_delivered) }}% delivered</template
						>
					</span>
					<StatusBadge :badge="docBadge(row)" class="mt-1 self-start" />
				</span>
				<span class="flex shrink-0 flex-col items-end">
					<span class="text-base font-medium tabular-nums text-ink-gray-9">{{
						money(row.grand_total, row.currency)
					}}</span>
					<span class="text-sm text-ink-gray-6">{{
						dayjs(row.transaction_date).format("D MMM")
					}}</span>
				</span>
			</router-link>
		</section>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import { useRoute } from "vue-router";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import PillTabs from "@/components/PillTabs.vue";
import { boot } from "@/boot";
import { isDesktop } from "@/desktop";
import { get } from "@/utils/api";
import { docBadge } from "@/utils/documents";
import { money } from "@/utils/format";
import { useKept } from "@/utils/kept";

const kind = ref(useRoute().meta.orders ? "orders" : "quotes");
const pageTitle = computed(() => {
	if (!isDesktop.value) return "Quotes and orders";
	return kind.value === "quotes" ? "Quotations" : "Sales orders";
});
const {
	data: rows,
	loading,
	error,
	load,
	show,
} = useKept(
	() => `documents:${kind.value}`,
	() => get("sales_one.api.customers.get_documents", { kind: kind.value }),
	"This list couldn't be loaded. Try again."
);

watch(kind, () => {
	show();
	load();
});
load();
</script>
