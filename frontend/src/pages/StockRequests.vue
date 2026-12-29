<template>
	<PageBody
		title="My requests"
		subtitle="MTO requests and enquiries you logged from Stock"
		back="Stock"
		:back-to="{ name: 'Stock' }"
		width="full"
	>
		<div v-if="loading && !lists" class="flex flex-col gap-2" aria-busy="true">
			<div
				v-for="n in 4"
				:key="n"
				class="h-14 animate-pulse rounded-field bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load()">Try again</Button>
		</div>
		<p
			v-else-if="!lists.mto.length && !lists.enquiries.length"
			class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			Nothing yet. On the Stock page, tap a colour, then “Log enquiry” or “MTO request”.
		</p>

		<template v-else-if="isRoomy">
			<template v-for="table in tables" :key="table.title">
				<section v-if="table.rows.length" class="flex flex-col gap-2">
					<div class="flex items-baseline justify-between gap-3">
						<h2 class="text-base font-semibold text-ink-gray-9">{{ table.title }}</h2>
						<span v-if="table.hint" class="text-sm text-ink-gray-6">{{
							table.hint
						}}</span>
					</div>
					<DataTable
						:columns="table.columns"
						:rows="table.rows"
						:count="table.rows.length"
						:noun="table.noun"
						:opens="table.opens"
						@open="(row) => (closing = row)"
					/>
				</section>
			</template>
		</template>
		<template v-else>
			<section v-if="lists.mto.length" class="panel flex flex-col overflow-hidden">
				<h2 class="px-4 py-3 text-base font-semibold text-ink-gray-9">MTO requests</h2>
				<StockRequestRow v-for="row in lists.mto" :key="row.name" :row="row" />
			</section>
			<section v-if="lists.enquiries.length" class="panel flex flex-col overflow-hidden">
				<header class="flex items-baseline justify-between gap-3 px-4 py-3">
					<h2 class="text-base font-semibold text-ink-gray-9">Enquiries</h2>
					<span class="text-xs text-ink-gray-6">Tap an open one to close it</span>
				</header>
				<StockRequestRow
					v-for="row in lists.enquiries"
					:key="row.name"
					:row="row"
					:tappable="row.status === 'Open'"
					@click="row.status === 'Open' && (closing = row)"
				/>
			</section>
		</template>

		<BottomSheet v-model="sheet" title="Close enquiry" :subtitle="closingTitle">
			<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
				<Button
					variant="solid"
					size="lg"
					class="btn-round"
					:loading="saving === 'Supplied'"
					@click="close('Supplied')"
				>
					Supplied
				</Button>
				<div class="flex flex-col gap-2 border-t border-outline-gray-1 pt-4">
					<span class="text-sm font-medium text-ink-gray-8">Lost: why?</span>
					<ChoicePills v-model="reason" :options="lists?.lost_reasons || []" />
					<Button
						size="lg"
						class="btn-round"
						:disabled="!reason"
						:loading="saving === 'Lost'"
						@click="close('Lost')"
					>
						Close as lost
					</Button>
				</div>
			</div>
		</BottomSheet>
	</PageBody>
</template>

<script setup>
// The Sales Person's own made-to-order requests and enquiries. An open enquiry closes here: as
// supplied, or as lost with the reason, so the team sees why sales are lost.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import DataTable from "@/components/DataTable.vue";
import PageBody from "@/components/PageBody.vue";
import StockRequestRow from "@/components/StockRequestRow.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { quantity, shortDate } from "@/utils/format";
import { requestBadge } from "@/utils/stockRequests";
import { toast } from "@/utils/toast";

const lists = ref(null);
const loading = ref(false);
const error = ref("");
// the open enquiry being closed
const closing = ref(null);
const reason = ref("");
const saving = ref("");
// a reason picked for one enquiry must not carry over to the next
watch(closing, () => (reason.value = ""));

const column = (field, label, text, more = {}) => ({ field, label, text, sort: false, ...more });
const columnsOf = (asked) => [
	column("customer", "Customer", (row) => row.customer_name || "No customer", {
		kind: "main",
		share: "main",
		second: (row) => row.name,
	}),
	column("fabric", "Fabric", (row) => row.fabric, { strong: true, share: "name" }),
	column("colour", "Colour", (row) => row.colour, { share: "name" }),
	column("quantity", "Quantity", (row) => quantity(row.quantity, row.uom), {
		right: true,
		strong: true,
	}),
	column("status", "Status", null, { kind: "badge", dot: true, badge: requestBadge }),
	column("needed_by", "Needed by", (row) => shortDate(row.needed_by), { drop: 2 }),
	column(asked, "Asked on", (row) => shortDate(row[asked]), { drop: 1 }),
];
const MTO_COLUMNS = [
	...columnsOf("requested_on"),
	column("delivery_date", "Delivery", (row) => shortDate(row.delivery_date)),
];
const ENQUIRY_COLUMNS = [
	...columnsOf("enquired_on"),
	column("lost_reason", "Lost because", (row) => row.lost_reason, { drop: 3 }),
];
const tables = computed(() => [
	{
		title: "MTO requests",
		noun: "requests",
		columns: MTO_COLUMNS,
		rows: lists.value.mto,
		opens: () => false,
	},
	{
		title: "Enquiries",
		noun: "enquiries",
		hint: "Click an open one to close it",
		columns: ENQUIRY_COLUMNS,
		rows: lists.value.enquiries,
		opens: (row) => row.status === "Open",
	},
]);

const sheet = computed({
	get: () => !!closing.value,
	set: (value) => !value && (closing.value = null),
});
const closingTitle = computed(() => {
	const row = closing.value;
	if (!row) return "";
	return `${row.fabric} · ${row.colour || "No colour"} · ${quantity(row.quantity, row.uom)}`;
});

async function load() {
	loading.value = true;
	error.value = "";
	try {
		lists.value = await get("sales_one.api.stock.get_stock_requests");
	} catch (e) {
		error.value = errorText(e, "Your requests couldn't be loaded. Check your connection.");
	} finally {
		loading.value = false;
	}
}

async function close(status) {
	saving.value = status;
	try {
		await post("sales_one.api.stock.close_stock_enquiry", {
			name: closing.value.name,
			status,
			lost_reason: status === "Lost" ? reason.value : null,
		});
		closing.value = null;
		reason.value = "";
		toast.success(status === "Lost" ? "Closed as lost" : "Closed as supplied");
		await load();
	} catch (e) {
		toast.error(errorText(e, "The enquiry couldn't be closed. Try again."));
	} finally {
		saving.value = "";
	}
}

load();
</script>
