<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<main class="min-h-0 flex-1 overflow-y-auto">
			<div class="page-frame flex flex-col pb-10 pt-3">
				<div class="page-col page-col-md home flex flex-col gap-4">
					<!-- signed in, but not a Sales One user -->
					<section v-if="!boot.can_use" class="panel flex flex-col gap-3 p-5">
						<span
							class="grid size-10 place-items-center rounded-field bg-surface-amber-2 text-ink-amber-8"
						>
							<LucideLock class="size-5" />
						</span>
						<div class="flex flex-col gap-1">
							<h1 class="text-lg font-semibold text-ink-gray-9">
								You don't have access to Sales One yet
							</h1>
							<p class="text-base text-ink-gray-6">
								Ask your manager to give your user the Sales One User role, then
								sign in again.
							</p>
						</div>
					</section>

					<template v-else>
						<h1 v-if="!isDesktop || !data" class="sr-only">Today</h1>
						<div
							v-if="!data && loading"
							class="flex flex-col gap-4"
							aria-busy="true"
							aria-label="Loading your day"
						>
							<div class="h-44 animate-pulse rounded-card bg-surface-gray-2" />
							<div class="h-9 w-2/3 animate-pulse rounded-full bg-surface-gray-2" />
							<div class="h-40 animate-pulse rounded-card bg-surface-gray-2" />
						</div>

						<div
							v-else-if="!data && error"
							class="panel flex flex-col items-start gap-3 p-5"
						>
							<p class="text-base text-ink-gray-8">{{ error }}</p>
							<Button @click="load">Try again</Button>
						</div>

						<template v-else-if="data">
							<HomeDesk
								v-if="isDesktop"
								:day="data"
								:now="now"
								:reach="reach"
								:pipeline="pipeline"
								:month="month"
								:waiting="{ pipeline: pipelineWaits, month: monthWaits }"
							/>
							<router-link
								v-if="ui.counts.approvals"
								:to="{ name: 'Approvals' }"
								class="flex items-center gap-3 rounded-card bg-surface-amber-2 px-4 py-3.5 text-base font-medium text-ink-amber-8"
							>
								<LucideHourglass class="size-5 shrink-0" aria-hidden="true" />
								<span class="min-w-0 flex-1">{{
									ui.counts.approvals === 1
										? "1 sales order waits for your approval"
										: `${ui.counts.approvals} sales orders wait for your approval`
								}}</span>
								<LucideChevronRight class="size-4 shrink-0" aria-hidden="true" />
							</router-link>
							<div :class="isDesktop ? 'home-columns' : 'contents'">
								<div
									:class="isDesktop ? 'flex min-w-0 flex-col gap-4' : 'contents'"
								>
									<h2
										v-if="isDesktop && reach !== 'me'"
										class="-mb-1.5 text-base font-semibold text-ink-gray-9"
									>
										My day
									</h2>
									<UpNextCard
										v-if="upNext"
										:task="upNext"
										:now="now"
										:busy="busyTask === upNext.name"
										:wide="isDesktop"
										@open="openTask"
										@message="message"
										@log="logResult"
									/>
									<section
										v-else
										class="flex items-center gap-3 rounded-card bg-brand-soft px-4 py-3.5 text-base text-brand-ink"
									>
										<LucideCircleCheck class="size-5 shrink-0" />
										Nothing due today. A good day to call a new lead.
									</section>

									<HomeFigures
										v-if="!isDesktop"
										:figures="data.figures"
										@tasks="showTasks"
									/>

									<div ref="lists" class="flex scroll-mt-3 flex-col gap-2.5">
										<PillTabs v-model="tab" :tabs="tabs" />

										<template v-if="tab === 'tasks'">
											<div
												v-if="data.overdue.total"
												class="flex items-center gap-2 rounded-card bg-surface-amber-2 py-2 pl-3.5 pr-2"
												role="status"
											>
												<p
													class="min-w-0 flex-1 text-[13px] font-medium leading-snug text-ink-amber-8"
												>
													{{ overdueText }}
												</p>
												<Button
													size="sm"
													class="shrink-0"
													:loading="movingAll"
													@click="moveOverdue"
													>Move to tomorrow</Button
												>
											</div>
											<div class="panel overflow-hidden">
												<TaskList
													:rows="taskRows"
													:now="now"
													:busy="busyTask"
													empty-text="No tasks due today."
													@done="complete"
													@open="openTask"
													@message="message"
												/>
												<router-link
													v-if="hiddenTasks || isDesktop"
													:to="{ name: 'Tasks' }"
													class="block border-t border-outline-gray-1 px-4 py-2.5 text-sm font-semibold text-brand-ink hover:bg-surface-gray-1"
												>
													{{
														hiddenTasks
															? `See all tasks · ${hiddenTasks} more due`
															: "See all tasks"
													}}
												</router-link>
											</div>
										</template>

										<div
											v-else-if="tab === 'new'"
											class="panel overflow-hidden"
										>
											<RecordList
												v-if="data.new_leads.total"
												:rows="data.new_leads.rows"
												kind="new"
												:currency="data.currency"
												@open="openRecord"
											/>
											<p v-else class="px-4 py-4 text-base text-ink-gray-6">
												No new leads waiting for you.
											</p>
											<p
												v-if="moreText(data.new_leads)"
												class="border-t border-outline-gray-1 px-4 py-2.5 text-sm text-ink-gray-6"
											>
												{{ moreText(data.new_leads) }}
											</p>
										</div>

										<template v-else>
											<section
												v-for="group in waitingGroups"
												:key="group.key"
												class="panel flex flex-col overflow-hidden"
											>
												<h2
													class="px-4 pt-3 text-sm font-semibold text-ink-gray-6"
												>
													{{ group.title }}
													<span class="tabular-nums text-ink-gray-5">{{
														data[group.key].total
													}}</span>
												</h2>
												<RecordList
													:rows="data[group.key].rows"
													:kind="group.kind"
													:currency="data.currency"
													@open="openRecord"
												/>
												<p
													v-if="moreText(data[group.key])"
													class="border-t border-outline-gray-1 px-4 py-2.5 text-sm text-ink-gray-6"
												>
													{{ moreText(data[group.key]) }}
												</p>
											</section>
											<p
												v-if="!waitingGroups.length"
												class="panel flex items-center gap-3 px-4 py-4 text-base text-ink-gray-6"
											>
												<LucideCircleCheck
													class="size-5 shrink-0 text-ink-green-7"
												/>
												No leads or deals are waiting on you. Nice work.
											</p>
										</template>
									</div>
									<SellingFast
										:rows="data.top_items.rows"
										:days="data.top_items.days"
										@open="(code) => (shownItem = code)"
									/>
								</div>
								<aside v-if="isDesktop" class="flex min-w-0 flex-col gap-4">
									<h2
										v-if="reach !== 'me'"
										class="-mb-1.5 text-base font-semibold text-ink-gray-9"
									>
										{{ reach === "all" ? "Whole team" : "My team" }}
									</h2>
									<HomeStages
										v-if="pipeline"
										:rows="pipeline.rows"
										@open="
											(stage) => openPipeline(router, 'deals', reach, stage)
										"
									/>
									<div
										v-else-if="pipelineWaits"
										class="h-64 animate-pulse rounded-card bg-surface-gray-2"
									/>
									<HomeMonth v-if="month" :month="month" />
									<div
										v-else-if="monthWaits"
										class="h-40 animate-pulse rounded-card bg-surface-gray-2"
									/>
									<div
										v-if="sideError"
										class="panel flex flex-col items-start gap-3 p-4"
									>
										<p class="text-base text-ink-gray-8">{{ sideError }}</p>
										<Button @click="loadSide">Try again</Button>
									</div>
								</aside>
							</div>
						</template>
					</template>
				</div>
			</div>
		</main>
		<RecordSheet v-model="shown" :currency="data?.currency" @moved="load" />
		<StockSheet v-model="shownItem" />
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import HomeDesk from "@/components/HomeDesk.vue";
import HomeFigures from "@/components/HomeFigures.vue";
import HomeMonth from "@/components/HomeMonth.vue";
import HomeStages from "@/components/HomeStages.vue";
import PillTabs from "@/components/PillTabs.vue";
import RecordList from "@/components/RecordList.vue";
import RecordSheet from "@/components/RecordSheet.vue";
import SellingFast from "@/components/SellingFast.vue";
import StockSheet from "@/components/StockSheet.vue";
import TaskList from "@/components/TaskList.vue";
import UpNextCard from "@/components/UpNextCard.vue";
import { boot } from "@/boot";
import { isDesktop, isRoomy } from "@/desktop";
import { openCompose, refreshCounts, ui } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { useKept } from "@/utils/kept";
import { openPipeline } from "@/utils/pipelineView";
import { toast } from "@/utils/toast";

const router = useRouter();
const now = ref(dayjs());
const {
	data,
	loading,
	error,
	load: read,
	dropRead,
} = useKept(
	"today",
	() => get("sales_one.api.today.get_today"),
	"Your day couldn't be loaded. Check your connection and try again."
);
// A laptop's Home also has the open deals by stage and the month's results: the whole team's for a
// manager, as the numbers above them. A phone doesn't ask for them.
const reach = boot.team_reach || "me";
const {
	data: pipeline,
	loading: pipelineLoads,
	error: pipelineError,
	load: loadPipeline,
} = useKept(
	"home-pipeline",
	() =>
		get("sales_one.api.pipeline.get_report", {
			doctype: "CRM Deal",
			group_by: "status",
			reach: reach === "me" ? "mine" : "team",
		}),
	"The pipeline couldn't be loaded. Try again."
);
const {
	data: month,
	loading: monthLoads,
	error: monthError,
	load: loadMonth,
} = useKept(
	"home-month",
	() => get("sales_one.api.me.get_team", { period: "month" }),
	"This month's results couldn't be loaded. Try again."
);
const pipelineWaits = computed(() => !pipeline.value && pipelineLoads.value);
const monthWaits = computed(() => !month.value && monthLoads.value);
const sideError = computed(() =>
	[pipelineError.value, monthError.value].filter(Boolean).join(" ")
);
function loadSide() {
	if (!boot.can_use || !isDesktop.value) return;
	loadPipeline();
	loadMonth();
}
watch(isDesktop, loadSide);

const busyTask = ref(null);
const movingAll = ref(false);
const shown = ref(null);
const shownItem = ref(null);
const tab = ref("tasks");
const lists = ref(null);

// what waits on the user besides tasks and new leads
const WAITING = [
	{ key: "past_closing", title: "Deals past their closing date", kind: "past" },
	{ key: "idle_leads", title: "Leads with no action", kind: "idle" },
	{ key: "idle_deals", title: "Deals with no action", kind: "idle" },
];
const waitingGroups = computed(() => WAITING.filter((group) => data.value[group.key].total));
const waitingTotal = computed(() =>
	WAITING.reduce((sum, group) => sum + data.value[group.key].total, 0)
);

const tabs = computed(() => [
	{
		value: "tasks",
		label: "Tasks",
		count: data.value.overdue.total + data.value.tasks_today.total,
	},
	{ value: "new", label: "New leads", count: data.value.new_leads.total },
	{ value: "waiting", label: "Waiting on me", count: waitingTotal.value },
]);

// overdue first, so they are cleared first
const taskRows = computed(() => [...data.value.overdue.rows, ...data.value.tasks_today.rows]);
const hiddenTasks = computed(
	() => data.value.overdue.total + data.value.tasks_today.total - taskRows.value.length
);

// Up next: today's next task still to come, else the oldest overdue one, else today's first
const upNext = computed(() => {
	const today = data.value.tasks_today.rows;
	return (
		today.find((row) => !dayjs(row.due_date).isBefore(now.value)) ||
		data.value.overdue.rows[0] ||
		today[0] ||
		null
	);
});

const overdueText = computed(() => {
	const count = data.value.overdue.total;
	return count === 1
		? "1 follow-up is overdue. Clear it first."
		: `${count} follow-ups are overdue. Clear them first.`;
});

// a tile's own tasks are the list below it
function showTasks() {
	tab.value = "tasks";
	lists.value?.scrollIntoView({ behavior: "smooth", block: "start" });
}

function moreText(section) {
	const hidden = section.total - section.rows.length;
	return hidden > 0 ? `and ${hidden} more` : "";
}

async function load() {
	if (await read()) now.value = dayjs();
}

// a read that began before a change would bring the old list back: read once more
function readAgain() {
	if (dropRead()) load();
}

async function complete(row) {
	busyTask.value = row.name;
	try {
		Object.assign(
			data.value,
			await post("sales_one.api.today.complete_task", { task: row.name })
		);
		readAgain();
		toast.success(`Done: ${row.title}`);
		refreshCounts().catch(() => {});
		return true;
	} catch (e) {
		toast.error(errorText(e, "The task couldn't be changed. Try again."));
		return false;
	} finally {
		busyTask.value = null;
	}
}

async function moveOverdue() {
	movingAll.value = true;
	try {
		Object.assign(data.value, await post("sales_one.api.today.move_overdue_to_tomorrow"));
		readAgain();
		toast.success("Overdue follow-ups moved to tomorrow");
		refreshCounts().catch(() => {});
	} catch (e) {
		toast.error(errorText(e, "The follow-ups couldn't be moved. Try again."));
	} finally {
		movingAll.value = false;
	}
}

function recordOf(task) {
	return task.reference_docname
		? { doctype: task.reference_doctype, name: task.reference_docname }
		: null;
}

function openTask(task) {
	if (recordOf(task)) openRecord(recordOf(task));
}

// a phone opens a quick look first, a larger screen the record itself
function openRecord(record) {
	if (isRoomy.value)
		router.push({
			name: record.doctype === "CRM Lead" ? "Lead" : "Deal",
			params: { name: record.name },
		});
	else shown.value = record;
}

function message(task) {
	const record = recordOf(task);
	openCompose("whatsapp", {
		phone: task.mobile_no,
		record: record && { ...record, title: task.reference_title },
	});
}

// Log result: the task is done; its lead or deal opens to note where it now stands (status)
async function logResult(task) {
	if ((await complete(task)) && recordOf(task)) openRecord(recordOf(task));
}

// Fresh lists when the rep comes back to the app, and the clock moves on its own.
function onVisible() {
	if (document.visibilityState !== "visible" || !boot.can_use) return;
	load();
	loadSide();
}
const timer = setInterval(() => (now.value = dayjs()), 30000);
onMounted(() => {
	if (boot.can_use) load();
	loadSide();
	document.addEventListener("visibilitychange", onVisible);
});
onBeforeUnmount(() => {
	clearInterval(timer);
	document.removeEventListener("visibilitychange", onVisible);
});
</script>

<style scoped>
@media (min-width: 1024px) {
	/* its columns follow the room it has: the docked chat takes some */
	.home {
		container: home / inline-size;
	}
}
.home-columns {
	display: grid;
	gap: 1rem;
	align-items: start;
	grid-template-columns: minmax(0, 1fr) minmax(0, 21rem);
}
@container home (max-width: 48rem) {
	.home-columns {
		grid-template-columns: minmax(0, 1fr);
	}
}
</style>
