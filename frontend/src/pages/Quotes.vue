<template>
	<PageBody
		title="Quotes and orders"
		:subtitle="boot.is_manager ? 'Everyone in your team' : 'The ones you made'"
	>
		<template #actions>
			<Button
				variant="solid"
				class="shrink-0"
				@click="router.push({ name: 'NewQuotation' })"
			>
				<template #prefix><LucidePlus class="size-4" /></template>
				Quotation
			</Button>
		</template>
		<PillTabs
			v-model="kind"
			:tabs="[
				{ value: 'quotes', label: 'Quotations' },
				{ value: 'orders', label: 'Open orders' },
			]"
		/>
		<div v-if="loading && !rows" class="panel h-64 animate-pulse" aria-busy="true" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>
		<p
			v-else-if="!rows.length"
			class="rounded-2xl bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			{{ kind === "quotes" ? "No quotations yet." : "No open orders." }}
		</p>
		<section v-else class="panel flex flex-col">
			<button
				v-for="row in rows"
				:key="row.name"
				type="button"
				class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-3 text-left first:border-t-0 hover:bg-surface-gray-1"
				@click="openCustomer(row)"
			>
				<InitialsAvatar :name="row.customer_name || row.party_name || row.customer" />
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-base font-medium text-ink-gray-9">{{
						row.customer_name || row.party_name || row.customer
					}}</span>
					<span class="truncate text-sm text-ink-gray-6">
						{{ row.name }} · {{ docState(row) }}
						<template v-if="kind === 'orders'">
							· {{ Math.round(row.per_delivered) }}% delivered</template
						>
					</span>
				</span>
				<span class="flex shrink-0 flex-col items-end">
					<span class="text-base font-medium tabular-nums text-ink-gray-9">{{
						money(row.grand_total, row.currency)
					}}</span>
					<span class="text-sm text-ink-gray-6">{{
						dayjs(row.transaction_date).format("D MMM")
					}}</span>
				</span>
			</button>
		</section>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { ref, watch } from "vue";
import { useRouter } from "vue-router";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import { boot } from "@/boot";
import { errorText, get } from "@/utils/api";
import { docState } from "@/utils/documents";
import { money } from "@/utils/format";

const router = useRouter();
const kind = ref("quotes");
const rows = ref(null);
const loading = ref(false);
const error = ref("");

async function load() {
	loading.value = true;
	error.value = "";
	try {
		rows.value = await get("sales_one.api.customers.get_documents", { kind: kind.value });
	} catch (e) {
		error.value = errorText(e, "This list couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}

function openCustomer(row) {
	const customer =
		row.customer || (row.party_name && row.quotation_to !== "Lead" ? row.party_name : null);
	if (customer) router.push({ name: "Customer", params: { name: customer } });
}

watch(kind, () => {
	rows.value = null;
	load();
});
load();
</script>
