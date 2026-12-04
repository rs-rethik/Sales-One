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
			<template v-else>
				<!-- who is available now: filter the cards by today's status -->
				<div
					v-if="data.reach !== 'me'"
					class="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4"
					role="radiogroup"
					aria-label="Today's status"
				>
					<button
						v-for="choice in availability"
						:key="choice.value"
						type="button"
						role="radio"
						:aria-checked="show === choice.value"
						class="flex h-9 shrink-0 items-center gap-2 rounded-pill border px-3.5 text-sm font-medium transition-colors"
						:class="
							show === choice.value
								? 'border-transparent bg-brand text-white'
								: 'border-outline-gray-2 bg-surface-base text-ink-gray-8 hover:bg-surface-gray-2'
						"
						@click="show = choice.value"
					>
						<span
							v-if="choice.dot"
							class="size-2 rounded-full"
							:class="choice.dot"
							aria-hidden="true"
						/>
						{{ choice.label }}
						<span
							class="tabular-nums"
							:class="show === choice.value ? 'text-white/80' : 'text-ink-gray-5'"
							>{{ choice.count }}</span
						>
					</button>
				</div>
				<p v-if="!shown.length" class="panel px-5 py-4 text-base text-ink-gray-7">
					{{ noOneText }}
				</p>
				<div v-else class="grid items-start gap-4 sm:grid-cols-2 xl:grid-cols-3">
					<TeamCard
						v-for="row in shown"
						:key="row.user"
						:row="row"
						:rank="data.rows.length > 1 ? data.rows.indexOf(row) + 1 : 0"
						:reach="data.reach"
					/>
				</div>
			</template>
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
// today's status filter: everyone, or who is working now, hasn't started, or has ended the day
const show = ref("all");

const availability = computed(() => {
	const { rows, totals } = data.value;
	return [
		{ value: "all", label: "Everyone", count: rows.length },
		{
			value: "on_duty",
			label: "Working now",
			count: totals.on_duty,
			dot: "bg-surface-green-6",
		},
		{
			value: "not_started",
			label: "Not started",
			count: totals.not_started,
			dot: "bg-surface-gray-5",
		},
		{ value: "ended", label: "Day ended", count: totals.ended, dot: "bg-surface-gray-7" },
	];
});
const shown = computed(() =>
	show.value === "all" ? data.value.rows : data.value.rows.filter((r) => r.state === show.value)
);
const noOneText = computed(
	() =>
		({
			on_duty: "No one is working right now.",
			not_started: "Everyone has started the day.",
			ended: "No one has ended the day yet.",
		}[show.value])
);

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
