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

		<div v-if="loading && !data" class="flex flex-col gap-2" aria-busy="true">
			<div
				v-for="n in 4"
				:key="n"
				class="h-16 animate-pulse rounded-field bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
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
			:count="count"
			noun="claims"
			:size="size"
			:busy="adding"
			@open="(row) => openClaim(row.name)"
			@size="(value) => (size = value)"
			@more="more"
		/>
		<section v-else class="panel flex flex-col overflow-hidden [&>*:first-child]:border-t-0">
			<ClaimRow v-for="row in rows" :key="row.name" :row="row" @open="openClaim" />
			<ListPaging
				class="border-t border-outline-gray-1"
				:shown="rows.length"
				:count="count"
				noun="claims"
				:size="size"
				:busy="adding"
				@size="(value) => (size = value)"
				@more="more"
			/>
		</section>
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
import ListPaging from "@/components/ListPaging.vue";
import PageBody from "@/components/PageBody.vue";
import { boot } from "@/boot";
import { isRoomy } from "@/desktop";
import { get } from "@/utils/api";
import { claimBadge } from "@/utils/claims";
import { rupees, shortDate } from "@/utils/format";
import { useKept } from "@/utils/kept";
import { useListPages } from "@/utils/listPages";

const router = useRouter();
const question = () => "claims";
const { data, loading, error, load } = useKept(
	question,
	() => readPages(),
	"Your claims couldn't be loaded. Try again."
);
const { rows, count, size, adding, more, readPages } = useListPages({
	name: question,
	question,
	read: (start, limit) => get("sales_one.api.me.get_claims", { start, limit }),
	data,
	load,
});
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

function openClaim(name) {
	picked.value = name;
	viewing.value = true;
}

load();
</script>
