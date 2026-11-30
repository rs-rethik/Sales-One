<template>
	<PageBody title="Team" :subtitle="subtitle" width="lg" hero>
		<template #hero>
			<PillTabs v-model="period" :tabs="periods" aria-label="Period" />
			<StatTiles v-if="data" :tiles="tiles" :columns="3" :interactive="false" />
			<div v-else-if="loading" class="grid grid-cols-3 gap-2" aria-busy="true">
				<div
					v-for="n in 3"
					:key="n"
					class="h-[76px] animate-pulse rounded-field bg-surface-gray-2"
				/>
			</div>
		</template>

		<div
			v-if="loading && !data"
			class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3"
			aria-busy="true"
			aria-label="Loading the team"
		>
			<div
				v-for="n in 3"
				:key="n"
				class="h-64 animate-pulse rounded-card bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="data">
			<p v-if="!data.rows.length" class="panel px-5 py-4 text-base text-ink-gray-7">
				{{ emptyText }}
			</p>
			<div v-else class="grid items-start gap-4 sm:grid-cols-2 xl:grid-cols-3">
				<TeamCard
					v-for="(row, index) in data.rows"
					:key="row.user"
					:row="row"
					:rank="data.rows.length > 1 ? index + 1 : 0"
					:reach="data.reach"
				/>
			</div>
			<p v-if="data.reach === 'me'" class="px-1 text-sm text-ink-gray-5">
				Only your own numbers show here. Your manager sees the whole team.
			</p>
		</template>

		<SectionCard
			v-if="boot.is_manager"
			id="approvals"
			ref="approvals"
			title="Approvals"
			subtitle="Discounts and expense claims waiting for you"
		>
			<div class="flex items-center gap-3 px-4 pb-4 pt-1 text-base text-ink-gray-6">
				<LucideCircleCheck class="size-5 text-ink-green-7" />
				Nothing is waiting. Discount and expense approvals aren't in Sales One yet.
			</div>
		</SectionCard>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, nextTick, ref, watch } from "vue";
import { useRoute } from "vue-router";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import SectionCard from "@/components/SectionCard.vue";
import StatTiles from "@/components/StatTiles.vue";
import TeamCard from "@/components/TeamCard.vue";
import { boot } from "@/boot";
import { errorText, get } from "@/utils/api";
import { money } from "@/utils/format";

const route = useRoute();
const period = ref("month");
const data = ref(null);
const loading = ref(false);
const error = ref("");
const approvals = ref(null);

const periods = [
	{ value: "today", label: "Today" },
	{ value: "month", label: "This month" },
	{ value: "quarter", label: "Quarter" },
];

const subtitle = computed(() => {
	const reach = data.value?.reach || boot.team_reach;
	const since = data.value ? ` · since ${dayjs(data.value.start).format("D MMM")}` : "";
	if (reach === "all") return `Every salesperson${since}`;
	if (reach === "team") return `You and your team${since}`;
	return `Your numbers${since}`;
});

const emptyText = computed(() =>
	data.value.reach === "me"
		? "Your numbers show here once your user is enabled for Sales One."
		: "No one has a Sales One role yet."
);

const tiles = computed(() => {
	const { totals, rows, reach } = data.value;
	const figures = [
		{ label: "Won", value: totals.won_value ? money(totals.won_value) : totals.won_count },
		{ label: "Open pipeline", value: totals.open_value ? money(totals.open_value) : 0 },
	];
	if (reach === "me") figures.push({ label: "Quotes", value: rows[0]?.quotes || 0 });
	else figures.push({ label: "On duty", value: `${totals.on_duty}/${rows.length}` });
	return figures;
});

async function load() {
	loading.value = true;
	error.value = "";
	try {
		data.value = await get("sales_one.api.me.get_team", { period: period.value });
	} catch (e) {
		error.value = errorText(e, "The team couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}

watch(period, load);
watch(
	() => route.hash,
	async (hash) => {
		if (hash !== "#approvals") return;
		await nextTick();
		approvals.value?.$el?.scrollIntoView({ behavior: "smooth", block: "start" });
	},
	{ immediate: true }
);
load();
</script>
