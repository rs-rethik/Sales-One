<template>
	<PageBody
		:title="pageTitle"
		:subtitle="subtitle"
		width="full"
		:create="
			kind === 'orders' ? null : { to: { name: 'NewQuotation' }, label: 'New quotation' }
		"
		hero
	>
		<!-- a laptop has Quotations and Sales orders in its top bar -->
		<template v-if="!isDesktop" #hero>
			<PillTabs v-model="tab" :tabs="tabs" />
		</template>
		<template v-if="isRoomy" #tools>
			<SearchField v-model="text" label="Search customer or number" />
		</template>
		<div v-if="isRoomy" class="flex flex-wrap items-center gap-x-5 gap-y-3">
			<FilterPills v-model="list.view" label="Status" :options="views" />
			<FilterPills
				v-if="boot.is_manager && !approving"
				v-model="list.reach"
				label="Made by"
				:options="REACHES"
			/>
		</div>
		<SkeletonRows v-if="!data && !error" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>
		<DataTable
			v-else-if="isRoomy"
			:columns="columns"
			:rows="rows"
			:count="data.count"
			:noun="noun"
			:total="{ label: 'Total value', text: money(data.value) }"
			:sort="list.sort"
			:descending="list.descending"
			:busy="adding"
			@open="(row) => router.push(pageOf(row))"
			@sort="sortBy"
			@more="more"
		>
			<template #empty>{{ emptyText }}</template>
		</DataTable>
		<p
			v-else-if="!rows.length"
			class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			{{ emptyText }}
		</p>
		<section v-else class="panel flex flex-col">
			<router-link
				v-for="row in rows"
				:key="row.name"
				:to="pageOf(row)"
				class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-3 text-left first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
			>
				<InitialsAvatar :name="customerOf(row)" />
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-base font-medium text-ink-gray-9">{{
						customerOf(row)
					}}</span>
					<span class="truncate text-sm text-ink-gray-6">
						{{ row.name }}<template v-if="approving"> · {{ row.owner_name }}</template
						><template v-else-if="kind === 'orders'">
							· {{ Math.round(row.per_delivered) }}% delivered</template
						>
					</span>
					<StatusBadge
						:badge="docBadge(row)"
						class="mt-1 max-w-full self-start truncate"
					/>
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
			<button
				v-if="rows.length < data.count"
				type="button"
				class="border-t border-outline-gray-1 px-4 py-3 text-base font-medium text-brand-ink hover:bg-surface-gray-1 disabled:opacity-60"
				:disabled="adding"
				@click="more"
			>
				{{ adding ? "Loading…" : "Show more" }}
			</button>
		</section>
	</PageBody>
</template>

<script>
import { reactive } from "vue";

// each list as it was left, so Back from a document finds it again
const fresh = (view) => ({
	view,
	reach: "all",
	text: "",
	sort: "transaction_date",
	descending: true,
});
const lists = reactive({ quotes: fresh("all"), orders: fresh("open") });
</script>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import DataTable from "@/components/DataTable.vue";
import FilterPills from "@/components/FilterPills.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import SearchField from "@/components/SearchField.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { boot } from "@/boot";
import { isDesktop, isRoomy } from "@/desktop";
import { ui } from "@/ui";
import { errorText, get } from "@/utils/api";
import { docBadge } from "@/utils/documents";
import { money, shortDate, wholeMoney } from "@/utils/format";
import { useKept } from "@/utils/kept";
import { toast } from "@/utils/toast";

const VIEWS = {
	quotes: [
		{ value: "all", label: "All" },
		{ value: "draft", label: "Draft" },
		{ value: "sent", label: "Sent" },
		{ value: "ordered", label: "Ordered" },
		{ value: "lost", label: "Lost or expired" },
	],
	orders: [
		{ value: "open", label: "Open" },
		{ value: "draft", label: "Draft" },
		{ value: "done", label: "Done" },
		{ value: "all", label: "All" },
	],
};
const REACHES = [
	{ value: "mine", label: "Me" },
	{ value: "all", label: "Everyone" },
];

const router = useRouter();
const route = useRoute();
const APPROVAL = "approval";
const kind = ref(route.meta.orders ? "orders" : "quotes");
if (!window.history.state?.forward)
	Object.assign(lists, { quotes: fresh("all"), orders: fresh("open") });
// opened at the approvals; Back from an order keeps the filter as it was left
if (route.meta.approvals && !window.history.state?.forward) lists.orders.view = APPROVAL;
const list = computed(() => lists[kind.value]);
// the orders that wait for the user's own step (sales_one/order_flow.py), whoever made them
const approving = computed(() => kind.value === "orders" && list.value.view === APPROVAL);
const offersApproval = computed(
	() => approving.value || Boolean(route.meta.approvals) || ui.counts.approvals > 0
);
const views = computed(() =>
	kind.value === "orders" && offersApproval.value
		? [
				...VIEWS.orders,
				{
					value: APPROVAL,
					label: ui.counts.approvals
						? `For my approval (${ui.counts.approvals})`
						: "For my approval",
				},
		  ]
		: VIEWS[kind.value]
);
const tabs = computed(() =>
	[
		offersApproval.value && {
			value: APPROVAL,
			label: "For my approval",
			count: ui.counts.approvals,
		},
		{ value: "quotes", label: "Quotations" },
		{ value: "orders", label: isRoomy.value ? "Sales orders" : "Open orders" },
	].filter(Boolean)
);
const tab = computed({
	get: () => (approving.value ? APPROVAL : kind.value),
	set: (value) => {
		if (value === APPROVAL) lists.orders.view = APPROVAL;
		else if (value === "orders" && lists.orders.view === APPROVAL) lists.orders.view = "open";
		kind.value = value === "quotes" ? "quotes" : "orders";
	},
});
const text = computed({
	get: () => list.value.text,
	set: (value) => (list.value.text = value),
});
const noun = computed(() => (kind.value === "quotes" ? "quotations" : "orders"));
const pageTitle = computed(() => {
	if (!isDesktop.value) return "Quotes and orders";
	return kind.value === "quotes" ? "Quotations" : "Sales orders";
});
const subtitle = computed(() => {
	if (approving.value) return "Sales orders that wait for you to move them on";
	const whose = boot.is_manager ? "Everyone in your team" : "The ones you made";
	const made = kind.value === "orders" ? "a new order is made from its deal" : "";
	if (!isDesktop.value || !data.value) return [whose, made].filter(Boolean).join(" · ");
	return [`${data.value.count.toLocaleString("en-IN")} ${noun.value}`, made]
		.filter(Boolean)
		.join(" · ");
});
const emptyText = computed(() => {
	if (text.value.trim()) return `No ${noun.value} match “${text.value.trim()}”.`;
	if (approving.value) return "No sales order waits for you.";
	if (list.value.view === "all") return `No ${noun.value} yet.`;
	const view = VIEWS[kind.value].find((option) => option.value === list.value.view);
	return `No ${view.label.toLowerCase()} ${noun.value}.`;
});

// a phone has no filters: it shows the list as it starts
const asked = () => {
	const start = approving.value ? APPROVAL : VIEWS[kind.value][0].value;
	const now = isRoomy.value ? list.value : fresh(start);
	return {
		kind: kind.value,
		view: now.view,
		reach: now.reach,
		text: now.text.trim() || undefined,
		sort: now.sort,
		descending: Number(now.descending),
	};
};
const read = (start) =>
	get("sales_one.api.customers.get_document_list", { ...asked(), start: start || undefined });
const { data, loading, error, load, show } = useKept(
	() => `documents:${JSON.stringify(asked())}`,
	() => read(0),
	"This list couldn't be loaded. Try again."
);
// the pages read after the first with "Show more"; a new answer starts at the first page again
const added = ref([]);
const adding = ref(false);
const rows = computed(() => [...(data.value?.rows || []), ...added.value]);
watch(data, () => (added.value = []), { flush: "sync" });
async function more() {
	const shown = data.value;
	adding.value = true;
	try {
		const next = await read(rows.value.length);
		if (data.value !== shown) return;
		const names = new Set(rows.value.map((row) => row.name));
		const fresh = next.rows.filter((row) => !names.has(row.name));
		added.value.push(...fresh);
		shown.count = fresh.length ? next.count : rows.value.length;
	} catch (e) {
		toast.error("More couldn't be loaded", errorText(e, "Try again."));
	} finally {
		adding.value = false;
	}
}

const customerOf = (row) => row.customer_name || row.party_name || row.customer;
const pageOf = (row) => ({
	name: kind.value === "quotes" ? "Quotation" : "Order",
	params: { name: row.name },
});
const date = (field, label, drop) => ({
	field,
	label,
	drop,
	text: (row) => shortDate(row[field]),
});
const columns = computed(() =>
	[
		{
			field: "customer_name",
			label: "Customer",
			kind: "main",
			share: "main",
			text: customerOf,
			second: (row) => row.name,
		},
		{ field: "status", label: "Status", kind: "badge", dot: true, badge: docBadge },
		{
			field: "grand_total",
			label: "Amount",
			right: true,
			strong: true,
			text: (row) => wholeMoney(row.grand_total, row.currency),
		},
		(approving.value || (boot.is_manager && list.value.reach === "all")) && {
			field: "owner",
			label: "Made by",
			kind: "person",
			share: "name",
			drop: 2,
			text: (row) => row.owner_name,
		},
		kind.value === "orders" && {
			field: "per_delivered",
			label: "Delivered",
			right: true,
			text: (row) => `${Math.round(row.per_delivered)}%`,
		},
		kind.value === "orders"
			? date("delivery_date", "Delivery date", 1)
			: date("valid_till", "Valid till", 1),
		date("transaction_date", "Date"),
	].filter(Boolean)
);
// a second tap turns it round; a new column starts with the biggest, the latest, or A
function sortBy(field) {
	const now = list.value;
	now.descending =
		now.sort === field
			? !now.descending
			: !["customer_name", "status", "owner"].includes(field);
	now.sort = field;
}

let timer = null;
let typed = text.value;
watch(asked, (now, before) => {
	if (JSON.stringify(now) === JSON.stringify(before)) return;
	clearTimeout(timer);
	const typing = typed !== text.value && now.kind === before.kind;
	typed = text.value;
	if (typing) return (timer = setTimeout(load, 300));
	show();
	load();
});
onBeforeUnmount(() => clearTimeout(timer));
load();
</script>
