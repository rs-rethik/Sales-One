<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<main class="min-h-0 flex-1 overflow-y-auto">
			<HeroBand>
				<div class="flex items-start gap-3">
					<div class="flex min-w-0 flex-1 flex-col gap-1.5">
						<p class="text-sm font-medium text-ink-gray-6">
							{{ now.format("dddd, D MMMM") }}
						</p>
						<h1
							class="text-[1.875rem] font-bold leading-9 tracking-tight text-ink-gray-9 [text-wrap:balance]"
						>
							{{ greeting(now) }}, {{ firstName(boot.full_name) }}
						</h1>
						<p v-if="dayLine" class="text-base text-ink-gray-6">{{ dayLine }}</p>
					</div>
					<button
						v-if="boot.can_use"
						type="button"
						class="tap grid size-10 shrink-0 place-items-center rounded-pill text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
						aria-label="Refresh"
						:disabled="loading"
						@click="load"
					>
						<LucideRefreshCw
							class="size-4"
							:class="loading && data && 'animate-spin'"
						/>
					</button>
				</div>
				<StatTiles v-if="data" :tiles="tiles" @select="scrollTo" />
				<div
					v-else-if="boot.can_use && loading"
					class="grid grid-cols-2 gap-2 sm:grid-cols-4"
					aria-busy="true"
					aria-label="Loading your day"
				>
					<div
						v-for="n in 4"
						:key="n"
						class="h-[76px] animate-pulse rounded-field bg-surface-gray-2"
					/>
				</div>
			</HeroBand>

			<div class="page-frame relative -mt-10 flex flex-col gap-4 pb-10">
				<!-- signed in, but not a Sales One user -->
				<section v-if="!boot.can_use" class="panel flex flex-col gap-3 p-5">
					<span
						class="grid size-10 place-items-center rounded-field bg-surface-amber-2 text-ink-amber-8"
					>
						<LucideLock class="size-5" />
					</span>
					<div class="flex flex-col gap-1">
						<h2 class="text-lg font-semibold text-ink-gray-9">
							You don't have access to Sales One yet
						</h2>
						<p class="text-base text-ink-gray-6">
							Ask your manager to give your user the Sales One User role, then sign
							in again.
						</p>
					</div>
				</section>

				<template v-else>
					<DutyStrip :now="now" />

					<div
						v-if="!data && loading"
						class="flex flex-col gap-4"
						aria-busy="true"
						aria-label="Loading your day"
					>
						<div
							v-for="n in 2"
							:key="n"
							class="h-40 animate-pulse rounded-card bg-surface-gray-2"
						/>
					</div>

					<div
						v-else-if="!data && error"
						class="panel flex flex-col items-start gap-3 p-5"
					>
						<p class="text-base text-ink-gray-8">{{ error }}</p>
						<Button @click="load">Try again</Button>
					</div>

					<template v-else-if="data">
						<!-- on a laptop: follow-ups on the left, leads, deals and items on the right -->
						<div class="grid items-start gap-4 md:grid-cols-2">
							<div class="flex min-w-0 flex-col gap-4">
								<SectionCard
									:ref="(el) => (sections.tasks_today = el)"
									title="Today's tasks"
									:count="data.tasks_today.total"
									subtitle="Due today"
									:more="moreText(data.tasks_today)"
								>
									<FollowUpList
										:rows="data.tasks_today.rows"
										:now="now"
										:busy="busyTask"
										empty-text="No tasks due today."
										@done="complete"
										@move="move"
										@open="openRecord"
									/>
								</SectionCard>

								<SectionCard
									v-if="data.overdue.total"
									:ref="(el) => (sections.overdue = el)"
									title="Overdue follow-ups"
									:count="data.overdue.total"
									subtitle="Past their due date, oldest first"
									:more="moreText(data.overdue)"
								>
									<FollowUpList
										:rows="data.overdue.rows"
										:now="now"
										:busy="busyTask"
										@done="complete"
										@move="move"
										@open="openRecord"
									/>
								</SectionCard>
							</div>
							<div class="flex min-w-0 flex-col gap-4">
								<SectionCard
									v-if="data.new_leads.total"
									:ref="(el) => (sections.new_leads = el)"
									title="New leads waiting for you"
									:count="data.new_leads.total"
									subtitle="Nobody has called, written or noted anything yet"
									:more="moreText(data.new_leads)"
								>
									<RecordList
										:rows="data.new_leads.rows"
										kind="new"
										:currency="data.currency"
										@open="openRecord"
									/>
								</SectionCard>

								<SectionCard
									v-if="data.past_closing.total"
									:ref="(el) => (sections.past_closing = el)"
									title="Deals past their closing date"
									:count="data.past_closing.total"
									subtitle="Still open: win, lose or move the date"
									:more="moreText(data.past_closing)"
								>
									<RecordList
										:rows="data.past_closing.rows"
										kind="past"
										:currency="data.currency"
										@open="openRecord"
									/>
								</SectionCard>

								<SectionCard
									v-if="data.idle_leads.total"
									:ref="(el) => (sections.idle_leads = el)"
									title="Leads with no action"
									:count="data.idle_leads.total"
									:subtitle="`No call, note, task or message for ${data.idle_leads.days}+ days`"
									:more="moreText(data.idle_leads)"
								>
									<RecordList
										:rows="data.idle_leads.rows"
										kind="idle"
										:currency="data.currency"
										@open="openRecord"
									/>
								</SectionCard>

								<SectionCard
									v-if="data.idle_deals.total"
									:ref="(el) => (sections.idle_deals = el)"
									title="Deals with no action"
									:count="data.idle_deals.total"
									:subtitle="`No call, note, task or message for ${data.idle_deals.days}+ days`"
									:more="moreText(data.idle_deals)"
								>
									<RecordList
										:rows="data.idle_deals.rows"
										kind="idle"
										:currency="data.currency"
										@open="openRecord"
									/>
								</SectionCard>

								<section
									v-if="allClear"
									class="flex items-center gap-3 rounded-card bg-surface-green-1 px-4 py-3 text-base text-ink-gray-8"
								>
									<LucideCircleCheck class="size-5 shrink-0 text-ink-green-7" />
									No leads or deals are waiting on you. Nice work.
								</section>

								<SectionCard
									title="Top-selling items"
									:subtitle="`Most ordered across the company, last ${data.top_items.days} days`"
								>
									<TopItems
										:rows="data.top_items.rows"
										:days="data.top_items.days"
										@open="(code) => (shownItem = code)"
									/>
								</SectionCard>
							</div>
						</div>
					</template>
				</template>
			</div>
		</main>
		<RecordSheet v-model="shown" :currency="data?.currency" />
		<StockSheet v-model="shownItem" />
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import { toast } from "@/utils/toast";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import DutyStrip from "@/components/DutyStrip.vue";
import FollowUpList from "@/components/FollowUpList.vue";
import HeroBand from "@/components/HeroBand.vue";
import RecordList from "@/components/RecordList.vue";
import RecordSheet from "@/components/RecordSheet.vue";
import SectionCard from "@/components/SectionCard.vue";
import StatTiles from "@/components/StatTiles.vue";
import StockSheet from "@/components/StockSheet.vue";
import TopItems from "@/components/TopItems.vue";
import { boot } from "@/boot";
import { refresh as refreshAttendance } from "@/attendance";
import { errorText, get, post } from "@/utils/api";
import { firstName, greeting } from "@/utils/format";

const router = useRouter();
const now = ref(dayjs());
const data = ref(null);
const loading = ref(false);
const error = ref("");
const busyTask = ref(null);
const shown = ref(null);
const shownItem = ref(null);
const sections = reactive({});

const needsAction = computed(() => {
	const d = data.value;
	return d.past_closing.total + d.idle_leads.total + d.idle_deals.total;
});
const allClear = computed(() => !data.value.new_leads.total && !needsAction.value);

const tiles = computed(() => {
	const d = data.value;
	return [
		{
			key: "overdue",
			value: d.overdue.total,
			label: "Overdue",
			alert: true,
		},
		{
			key: "tasks_today",
			value: d.tasks_today.total,
			label: "Today's tasks",
		},
		{
			key: "new_leads",
			value: d.new_leads.total,
			label: "New leads",
		},
		{
			key:
				["past_closing", "idle_leads", "idle_deals"].find((k) => d[k].total) ||
				"tasks_today",
			value: needsAction.value,
			label: "Needs action",
		},
	];
});

// Under the greeting: what the day holds, in a few words ("7 overdue, 2 due today").
const dayLine = computed(() => {
	const d = data.value;
	if (!d) return "";
	const parts = [
		d.overdue.total && `${d.overdue.total} overdue`,
		d.tasks_today.total && `${d.tasks_today.total} due today`,
		d.new_leads.total &&
			`${d.new_leads.total} new ${d.new_leads.total === 1 ? "lead" : "leads"}`,
	].filter(Boolean);
	return parts.length ? `${parts.join(", ")}.` : "Nothing is due. A clear day.";
});

function moreText(section) {
	const hidden = section.total - section.rows.length;
	return hidden > 0 ? `and ${hidden} more` : "";
}

async function load() {
	loading.value = true;
	error.value = "";
	try {
		data.value = await get("sales_one.api.today.get_today");
		now.value = dayjs();
	} catch (e) {
		// a new day (the app stayed open overnight), or the day ended on another phone
		const state = (await refreshAttendance().catch(() => null))?.state;
		if (state && state !== "on_duty") {
			router.replace({ name: "CheckIn" });
			return;
		}
		error.value = errorText(
			e,
			"Your day couldn't be loaded. Check your connection and try again."
		);
		if (data.value) toast.error(error.value);
	} finally {
		loading.value = false;
	}
}

async function changeTask(row, method, values, message) {
	busyTask.value = row.name;
	try {
		Object.assign(
			data.value,
			await post(`sales_one.api.today.${method}`, { task: row.name, ...values })
		);
		toast.success(message);
	} catch (e) {
		toast.error(errorText(e, "The task couldn't be changed. Try again."));
	} finally {
		busyTask.value = null;
	}
}

function complete(row) {
	changeTask(row, "complete_task", {}, `Done: ${row.title}`);
}

function move(row, day) {
	changeTask(row, "move_task", { due_date: day }, `Moved to ${dayjs(day).format("ddd D MMM")}`);
}

function openRecord(record) {
	shown.value = record;
}

function scrollTo(key) {
	sections[key]?.$el?.scrollIntoView({ behavior: "smooth", block: "start" });
}

// Fresh lists when the rep comes back to the app, and the clock moves on its own.
function onVisible() {
	if (document.visibilityState === "visible" && boot.can_use) load();
}
const timer = setInterval(() => (now.value = dayjs()), 30000);
onMounted(() => {
	if (boot.can_use) load();
	document.addEventListener("visibilitychange", onVisible);
});
onBeforeUnmount(() => {
	clearInterval(timer);
	document.removeEventListener("visibilitychange", onVisible);
});
</script>
