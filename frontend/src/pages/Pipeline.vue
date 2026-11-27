<template>
	<PageBody title="Pipeline" :subtitle="subtitle" width="lg">
		<div class="flex flex-col gap-3">
			<label class="relative flex items-center">
				<span class="sr-only">Search deals and leads</span>
				<LucideSearch
					class="pointer-events-none absolute left-3.5 size-4 text-ink-gray-5"
				/>
				<input
					v-model="text"
					type="search"
					placeholder="Search deals and leads"
					autocomplete="off"
					class="h-11 w-full rounded-field border border-outline-gray-2 bg-surface-base pl-10 pr-4 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0"
				/>
			</label>
			<PillTabs v-model="view" :tabs="tabs" />
			<!-- whose records: mine, my region or team, and the queues a regional manager clears -->
			<div v-if="reaches.length > 1" class="flex items-center gap-2">
				<LucideUsersRound class="size-4 shrink-0 text-ink-gray-5" aria-hidden="true" />
				<PillTabs v-model="reach" :tabs="reaches" aria-label="Whose records" />
			</div>
			<p
				v-if="boot.has_sales_person === false && !boot.is_manager"
				class="rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-gray-8"
			>
				You see only records given to you: your user isn't linked to a Sales Person yet.
				Ask the office to link your Employee record to one.
			</p>
		</div>

		<div v-if="loading && !loaded" class="flex gap-3 overflow-hidden" aria-busy="true">
			<div
				v-for="n in 3"
				:key="n"
				class="h-72 w-72 shrink-0 animate-pulse rounded-card bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<!-- open deals: one column per stage, swipe sideways on a phone -->
		<template v-else-if="view === 'open' && deals">
			<div class="-mx-4 flex snap-x snap-mandatory gap-3 overflow-x-auto px-4 pb-2">
				<section
					v-for="column in deals.columns"
					:key="column.stage"
					class="flex w-[82%] max-w-[300px] shrink-0 snap-start flex-col gap-2 rounded-card bg-surface-gray-2 p-2.5 sm:w-72"
				>
					<header class="flex items-baseline gap-2 px-1.5 pt-0.5">
						<h2 class="text-base font-semibold text-ink-gray-9">{{ column.stage }}</h2>
						<span class="text-sm tabular-nums text-ink-gray-5">{{
							column.count
						}}</span>
						<span
							v-if="column.value"
							class="ml-auto text-sm tabular-nums text-ink-gray-6"
							>{{ money(column.value) }}</span
						>
					</header>
					<DealCard
						v-for="row in column.rows"
						:key="row.name"
						:row="row"
						:badge="cardBadge(row, deals.days)"
						:show-owner="reach !== 'mine'"
						@open="open(row)"
					/>
					<p v-if="!column.rows.length" class="px-1.5 pb-2 text-sm text-ink-gray-5">
						No deals here.
					</p>
				</section>
			</div>
			<p class="text-sm text-ink-gray-5">
				To move a deal to another stage, open it and tap Move.
			</p>
		</template>

		<!-- won or lost: the latest first -->
		<template v-else-if="(view === 'won' || view === 'lost') && deals">
			<section class="panel flex flex-col">
				<p v-if="!deals.count" class="px-4 py-4 text-base text-ink-gray-6">
					No {{ view }} deals{{ text ? " match" : " yet" }}.
				</p>
				<RecordRow
					v-for="row in deals.columns.flatMap((c) => c.rows)"
					:key="row.name"
					:row="row"
					:sub="
						[
							whose(row),
							row.status,
							row.deal_value && money(row.deal_value, row.currency),
						]
							.filter(Boolean)
							.join(' · ')
					"
					@open="open(row)"
				/>
			</section>
		</template>

		<!-- leads, grouped by status -->
		<template v-else-if="view === 'leads' && leads">
			<p
				v-if="!leads.count"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				No open leads{{ text ? " match your search" : "" }}.
			</p>
			<SectionCard
				v-for="group in leads.groups"
				:key="group.stage"
				:title="group.stage"
				:count="group.rows.length"
			>
				<RecordRow
					v-for="row in group.rows"
					:key="row.name"
					:row="row"
					:sub="
						[
							whose(row),
							row.organization !== row.title && row.organization,
							row.mobile_no,
						]
							.filter(Boolean)
							.join(' · ') || 'Lead'
					"
					:badge="cardBadge(row, leads.days)"
					@open="open(row)"
				/>
			</SectionCard>
		</template>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import DealCard from "@/components/DealCard.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import RecordRow from "@/components/RecordRow.vue";
import SectionCard from "@/components/SectionCard.vue";
import { errorText, get } from "@/utils/api";
import { cardBadge, money } from "@/utils/format";
import { boot } from "@/boot";
import { ui } from "@/ui";

const router = useRouter();
const view = ref("open");
const reaches = boot.reaches || [];
const reach = ref("mine");
// On a list that isn't only mine, each row says who has it and where: "Kaviya · Erode".
const whose = (row) =>
	reach.value === "mine"
		? ""
		: [row.owner_name || "Unassigned", row.territory].filter(Boolean).join(" · ");
const text = ref("");
const deals = ref(null);
const leads = ref(null);
const loading = ref(false);
const loaded = ref(false);
const error = ref("");
let timer = null;

const tabs = computed(() => [
	// the counts are the user's own open records, so they show on Mine only
	{ value: "open", label: "Deals", count: reach.value === "mine" ? ui.counts.deals : undefined },
	{
		value: "leads",
		label: "Leads",
		count: reach.value === "mine" ? ui.counts.leads : undefined,
	},
	{ value: "won", label: "Won" },
	{ value: "lost", label: "Lost" },
]);

const subtitle = computed(() => {
	if (view.value === "open" && deals.value)
		return `${money(deals.value.value)} open · ${deals.value.count} deals`;
	if (view.value === "leads" && leads.value) return `${leads.value.count} open leads`;
	return "";
});

async function load() {
	loading.value = true;
	error.value = "";
	try {
		const query = { text: text.value.trim() || undefined, reach: reach.value };
		if (view.value === "leads")
			leads.value = await get("sales_one.api.pipeline.get_leads", query);
		else
			deals.value = await get("sales_one.api.pipeline.get_deals", {
				...query,
				view: view.value,
			});
		loaded.value = true;
	} catch (e) {
		error.value = errorText(e, "The pipeline couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}

function open(row) {
	router.push({
		name: row.doctype === "CRM Lead" ? "Lead" : "Deal",
		params: { name: row.name },
	});
}

watch([view, reach], () => {
	loaded.value = false;
	deals.value = null;
	leads.value = null;
	load();
});
watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(load, 300);
});
load();
</script>
