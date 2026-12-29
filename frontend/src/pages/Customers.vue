<template>
	<PageBody
		title="Customers"
		:subtitle="subtitle"
		width="full"
		:create="{ to: { name: 'NewLead' }, label: 'New lead' }"
		hero
	>
		<template #tools>
			<SearchField v-model="text" label="Name, phone or GSTIN" />
		</template>
		<FilterPills v-if="isRoomy" v-model="view" label="Show" :options="views" />
		<PillTabs v-else v-model="view" :tabs="views" />

		<SkeletonRows v-if="loading && !data" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load()">Try again</Button>
		</div>
		<DataTable
			v-else-if="isRoomy"
			:columns="columns"
			:rows="rows"
			:count="total"
			noun="customers"
			:sort="sort.field"
			:descending="sort.descending"
			:busy="loadingMore"
			@open="openCustomer"
			@sort="sortBy"
			@more="loadMore"
		>
			<template #empty>{{ emptyText }}</template>
		</DataTable>
		<p
			v-else-if="!rows.length"
			class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			{{ emptyText }}
		</p>
		<template v-else>
			<div class="flex flex-col gap-2">
				<SectionLabel
					:label="views.find((v) => v.value === view).section"
					:caption="anySales ? 'Sales this month' : ''"
				/>
				<section class="panel flex flex-col">
					<RecordRow
						v-for="row in rows"
						:key="row.name"
						:row="{ ...row, title: row.customer_name }"
						:sub="
							[row.territory, row.mobile_no || row.gstin]
								.filter(Boolean)
								.join(' · ') || row.customer_group
						"
						@open="openCustomer(row)"
					>
						<template v-if="row.overdue" #meta>
							<span
								class="mt-1 self-start rounded-full bg-surface-red-2 px-2 py-0.5 text-xs font-medium text-ink-red-8"
							>
								{{ money(row.overdue) }} overdue
							</span>
						</template>
						<template v-if="anySales" #figure>
							<span
								class="w-16 shrink-0 text-right text-base font-semibold tabular-nums"
								:class="
									row.sales_this_month ? 'text-ink-gray-9' : 'text-ink-gray-5'
								"
							>
								{{ row.sales_this_month ? money(row.sales_this_month) : "—" }}
							</span>
						</template>
					</RecordRow>
				</section>
			</div>
			<Button
				v-if="more"
				variant="subtle"
				size="lg"
				class="self-center btn-round"
				:loading="loading || loadingMore"
				@click="loadMore"
			>
				Show more customers
			</Button>
		</template>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import DataTable from "@/components/DataTable.vue";
import FilterPills from "@/components/FilterPills.vue";
import PageBody from "@/components/PageBody.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import PillTabs from "@/components/PillTabs.vue";
import RecordRow from "@/components/RecordRow.vue";
import SearchField from "@/components/SearchField.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import { isRoomy } from "@/desktop";
import { errorText, get } from "@/utils/api";
import { money, wholeMoney } from "@/utils/format";
import { useKept } from "@/utils/kept";
import { toast } from "@/utils/toast";

const views = [
	{ value: "all", label: "All", section: "Your customers" },
	{ value: "billed", label: "Billed this month", section: "Billed this month" },
	{ value: "overdue", label: "Overdue", section: "With overdue invoices" },
];

const router = useRouter();
const text = ref("");
const view = ref("all");
const sort = reactive({ field: "customer_name", descending: false });
const { data, loading, error, load, show } = useKept(
	() => `customers:${view.value}:${sort.field}:${sort.descending}:${text.value.trim()}`,
	() => page(0),
	"Customers couldn't be loaded. Try again."
);
// pages read after the first with "Show more"; coming back starts at the first page again
const added = ref([]);
const loadingMore = ref(false);
const rows = computed(() => [
	...(data.value?.rows || []),
	...added.value.flatMap((result) => result.rows),
]);
const more = computed(() => (added.value.at(-1) || data.value)?.more);
const total = computed(() => data.value?.total || 0);
const anySales = computed(() => rows.value.some((row) => row.sales_this_month));
let timer = null;

const subtitle = computed(() => {
	if (!total.value) return "Sales, dues and orders from ERPNext";
	return total.value === 1 ? "1 customer" : `${total.value.toLocaleString("en-IN")} customers`;
});

const columns = [
	{
		field: "customer_name",
		label: "Customer",
		kind: "main",
		share: "main",
		text: (row) => row.customer_name,
		second: (row) => [row.mobile_no, row.gstin].filter(Boolean).join(" · ") || row.name,
	},
	{
		field: "customer_group",
		label: "Group",
		share: "name",
		drop: 1,
		text: (row) => row.customer_group,
	},
	{
		field: "territory",
		label: "Territory",
		share: "name",
		drop: 2,
		text: (row) => row.territory,
	},
	{
		field: "sales_this_month",
		label: "Sales this month",
		right: true,
		strong: true,
		sort: false,
		text: (row) => (row.sales_this_month ? wholeMoney(row.sales_this_month) : ""),
	},
	{
		field: "overdue",
		label: "Overdue",
		kind: "badge",
		sort: false,
		badge: (row) => (row.overdue ? { text: wholeMoney(row.overdue), tone: "red" } : null),
	},
];
function sortBy(field) {
	sort.descending = sort.field === field && !sort.descending;
	sort.field = field;
}
const openCustomer = (row) => router.push({ name: "Customer", params: { name: row.name } });

const emptyText = computed(() => {
	const search = text.value.trim();
	if (search) return `No customer matches “${search}”.`;
	if (view.value === "billed") return "No customer has been billed this month yet.";
	if (view.value === "overdue") return "No customer has an overdue invoice.";
	return "No customers yet.";
});

function page(start) {
	return get("sales_one.api.customers.search_customers", {
		text: text.value.trim() || undefined,
		view: view.value,
		sort: sort.field,
		descending: Number(sort.descending),
		start,
	});
}

async function loadMore() {
	const list = data.value;
	loadingMore.value = true;
	try {
		const result = await page(rows.value.length);
		if (data.value === list) added.value.push(result);
	} catch (e) {
		toast.error("More customers couldn't be loaded", errorText(e, "Try again."));
	} finally {
		loadingMore.value = false;
	}
}

watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(() => load(), 300);
});
watch([view, sort], () => {
	show();
	load();
});
// a new list: the pages added to the old one go
watch(data, () => (added.value = []), { flush: "sync" });
load();
</script>
