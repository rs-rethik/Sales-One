<template>
	<PageBody
		title="My claims"
		subtitle="Your expense claims, newest first"
		back="Me"
		:back-to="{ name: 'Me' }"
	>
		<template #actions>
			<Button
				v-if="boot.can_create?.['Expense Claim'] !== false"
				variant="solid"
				class="tap"
				@click="router.push({ name: 'NewExpense' })"
			>
				<template #prefix><LucidePlus class="size-4" /></template>
				New claim
			</Button>
		</template>

		<div v-if="!rows.length && loading" class="flex flex-col gap-2" aria-busy="true">
			<div
				v-for="n in 4"
				:key="n"
				class="h-16 animate-pulse rounded-field bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="!rows.length && error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load(true)">Try again</Button>
		</div>
		<p
			v-else-if="!rows.length"
			class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			No claims yet. Add the bills of a trip or a day with New claim.
		</p>

		<DataTable
			v-else-if="isRoomy"
			:columns="columns"
			:rows="rows"
			:count="more ? rows.length + 1 : rows.length"
			noun="claims"
			:open-ended="more"
			:busy="loading"
			@open="(row) => openClaim(row.name)"
			@more="load()"
		/>
		<section v-else class="panel flex flex-col overflow-hidden [&>*:first-child]:border-t-0">
			<ClaimRow v-for="row in rows" :key="row.name" :row="row" @open="openClaim" />
			<button
				v-if="more"
				type="button"
				class="border-t border-outline-gray-1 px-4 py-3 text-base font-medium text-brand-ink hover:bg-surface-gray-1 disabled:opacity-60"
				:disabled="loading"
				@click="load()"
			>
				{{ loading ? "Loading…" : "Show more" }}
			</button>
		</section>
		<p v-if="rows.length && error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>

		<ClaimSheet v-model="viewing" :name="picked" />
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { ref } from "vue";
import { useRouter } from "vue-router";
import ClaimRow from "@/components/ClaimRow.vue";
import ClaimSheet from "@/components/ClaimSheet.vue";
import DataTable from "@/components/DataTable.vue";
import PageBody from "@/components/PageBody.vue";
import { boot } from "@/boot";
import { isRoomy } from "@/desktop";
import { errorText, get } from "@/utils/api";
import { claimBadge } from "@/utils/claims";
import { rupees, shortDate } from "@/utils/format";

const router = useRouter();
const rows = ref([]);
const more = ref(false);
const loading = ref(false);
const error = ref("");
const viewing = ref(false);
const picked = ref("");

const columns = [
	{
		field: "name",
		label: "Claim",
		kind: "main",
		share: "main",
		sort: false,
		text: (row) => row.name,
	},
	{ field: "status", label: "Status", kind: "badge", dot: true, sort: false, badge: claimBadge },
	{
		field: "total_claimed_amount",
		label: "Amount",
		right: true,
		strong: true,
		sort: false,
		text: (row) => rupees(row.total_claimed_amount),
	},
	{
		field: "posting_date",
		label: "Date",
		sort: false,
		text: (row) => shortDate(row.posting_date),
	},
];

async function load(again = false) {
	loading.value = true;
	error.value = "";
	try {
		const start = again ? 0 : rows.value.length;
		const page = await get("sales_one.api.me.get_claims", { start });
		rows.value = start ? [...rows.value, ...page.rows] : page.rows;
		more.value = page.more;
	} catch (e) {
		error.value = errorText(e, "Your claims couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}

function openClaim(name) {
	picked.value = name;
	viewing.value = true;
}

load(true);
</script>
