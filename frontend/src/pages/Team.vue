<template>
	<PageBody title="Team" :subtitle="subtitle" width="lg">
		<PillTabs v-model="period" :tabs="periods" />

		<SkeletonRows v-if="loading && !data" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="data">
			<p
				v-if="!data.rows.length"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				No one has the Sales One User role yet.
			</p>
			<section v-else class="panel overflow-x-auto">
				<table class="w-full min-w-[560px] text-left">
					<thead>
						<tr class="text-sm text-ink-gray-5">
							<th class="px-4 py-2.5 font-medium">Person</th>
							<th class="px-3 py-2.5 font-medium">Today</th>
							<th class="px-3 py-2.5 text-right font-medium">Quotes</th>
							<th class="px-3 py-2.5 text-right font-medium">Won</th>
							<th class="px-4 py-2.5 text-right font-medium">Overdue</th>
						</tr>
					</thead>
					<tbody>
						<tr
							v-for="row in data.rows"
							:key="row.user"
							class="border-t border-outline-gray-1"
						>
							<td class="px-4 py-3">
								<span class="flex items-center gap-3">
									<span class="relative flex shrink-0">
										<Avatar
											:label="row.full_name"
											:image="row.user_image"
											size="lg"
										/>
										<span
											class="absolute -bottom-0.5 -right-0.5 size-3 rounded-full ring-2 ring-[color:var(--surface-base)]"
											:class="dot(row)"
										/>
									</span>
									<span class="truncate text-base text-ink-gray-9">{{
										row.full_name
									}}</span>
								</span>
							</td>
							<td class="px-3 py-3 text-sm text-ink-gray-7">{{ todayText(row) }}</td>
							<td
								class="px-3 py-3 text-right text-base tabular-nums text-ink-gray-9"
							>
								{{ row.quotes }}
							</td>
							<td
								class="px-3 py-3 text-right text-base tabular-nums text-ink-gray-9"
							>
								{{ row.won_value ? money(row.won_value) : row.won_count || 0 }}
							</td>
							<td
								class="px-4 py-3 text-right text-base font-medium tabular-nums"
								:class="row.overdue ? 'text-ink-red-7' : 'text-ink-gray-5'"
							>
								{{ row.overdue }}
							</td>
						</tr>
					</tbody>
				</table>
			</section>
			<p class="text-sm text-ink-gray-5">
				Visits per person show here once visit check-in arrives.
			</p>
		</template>

		<SectionCard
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
import { Avatar, Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, nextTick, ref, watch } from "vue";
import { useRoute } from "vue-router";
import PageBody from "@/components/PageBody.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import PillTabs from "@/components/PillTabs.vue";
import SectionCard from "@/components/SectionCard.vue";
import { errorText, get } from "@/utils/api";
import { money, timeOf } from "@/utils/format";
import { statusOf } from "@/utils/status";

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
	if (!data.value) return "";
	const onDuty = data.value.rows.filter((r) => r.state === "on_duty").length;
	return `${onDuty} of ${data.value.rows.length} on duty · numbers since ${dayjs(
		data.value.start
	).format("D MMM")}`;
});

const dot = (row) => statusOf(row.state === "on_duty" ? row.work_mode : "").dot;
function todayText(row) {
	if (row.state === "on_duty")
		return `${statusOf(row.work_mode).label} · since ${timeOf(row.since)}`;
	if (row.state === "ended") return `Ended at ${timeOf(row.ended_at)}`;
	return "Not started";
}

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
