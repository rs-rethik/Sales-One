<template>
	<PageBody
		title="Customers"
		:overline="boot.company ? `${boot.company} · Sales` : 'Sales'"
		:subtitle="subtitle"
		:create="{ to: { name: 'NewLead' }, label: 'New lead' }"
		hero
	>
		<template #actions>
			<router-link
				:to="{ name: 'Stock' }"
				class="hidden shrink-0 items-center gap-1.5 rounded-control border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-2 active:bg-surface-gray-3 sm:flex"
			>
				<LucidePackage class="size-4" /> Catalogue and stock
			</router-link>
		</template>
		<div class="flex flex-col gap-3">
			<label class="relative flex items-center">
				<span class="sr-only">Search customers</span>
				<LucideSearch
					class="pointer-events-none absolute left-3.5 size-4 text-ink-gray-5"
				/>
				<input
					v-model="text"
					type="search"
					placeholder="Name, phone or GSTIN"
					autocomplete="off"
					class="h-11 w-full rounded-field border border-outline-gray-2 bg-surface-base pl-10 pr-4 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0"
				/>
			</label>
			<PillTabs v-model="view" :tabs="views" />
		</div>

		<SkeletonRows v-if="loading && !rows.length" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load()">Try again</Button>
		</div>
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
						@open="router.push({ name: 'Customer', params: { name: row.name } })"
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
				:loading="loading"
				@click="load(rows.length)"
			>
				Show more customers
			</Button>
		</template>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import PageBody from "@/components/PageBody.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import PillTabs from "@/components/PillTabs.vue";
import RecordRow from "@/components/RecordRow.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import { boot } from "@/boot";
import { errorText, get } from "@/utils/api";
import { money } from "@/utils/format";

const views = [
	{ value: "all", label: "All", section: "Your customers" },
	{ value: "billed", label: "Billed this month", section: "Billed this month" },
	{ value: "overdue", label: "Overdue", section: "With overdue invoices" },
];

const router = useRouter();
const text = ref("");
const view = ref("all");
const rows = ref([]);
const anySales = computed(() => rows.value.some((row) => row.sales_this_month));
const more = ref(false);
const total = ref(0);
const loading = ref(false);
const error = ref("");
let timer = null;
let latest = 0;

const subtitle = computed(() => {
	if (!total.value) return "Sales, dues and orders from ERPNext";
	return `${total.value === 1 ? "1 customer" : `${total.value} customers`} · from ERPNext`;
});

const emptyText = computed(() => {
	const search = text.value.trim();
	if (search) return `No customer matches “${search}”.`;
	if (view.value === "billed") return "No customer has been billed this month yet.";
	if (view.value === "overdue") return "No customer has an overdue invoice.";
	return "No customers yet.";
});

async function load(start = 0) {
	const ticket = ++latest;
	loading.value = true;
	error.value = "";
	try {
		const result = await get("sales_one.api.customers.search_customers", {
			text: text.value.trim() || undefined,
			view: view.value,
			start,
		});
		if (ticket !== latest) return;
		rows.value = start ? [...rows.value, ...result.rows] : result.rows;
		more.value = result.more;
		total.value = result.total;
	} catch (e) {
		if (ticket === latest)
			error.value = errorText(e, "Customers couldn't be loaded. Try again.");
	} finally {
		if (ticket === latest) loading.value = false;
	}
}

watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(() => load(), 300);
});
watch(view, () => load());
load();
</script>
