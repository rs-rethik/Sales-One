<template>
	<!-- create: a phone has its own ＋ (BottomBar) -->
	<PageBody
		title="Pipeline"
		:subtitle="subtitle"
		width="full"
		hero
		:create="
			!phone && boot.can_create?.[LEAD] !== false
				? { to: { name: 'NewLead' }, label: 'New lead' }
				: null
		"
	>
		<template #tools>
			<SearchField v-model="text" label="Search deals and leads" />
			<!-- a phone: every filter in one sheet, so the list keeps the screen -->
			<button
				v-if="phone"
				type="button"
				class="tap relative grid size-11 shrink-0 place-items-center rounded-field border transition-colors"
				:class="
					filterCount
						? 'border-transparent bg-brand-soft text-brand-ink'
						: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2'
				"
				:aria-label="`Filter: ${filterSummary}`"
				aria-haspopup="dialog"
				@click="filtering = true"
			>
				<LucideSlidersHorizontal class="size-5" aria-hidden="true" />
				<span
					v-if="filterCount"
					class="absolute -right-1 -top-1 grid min-w-5 place-items-center rounded-full bg-brand px-1 text-xs font-bold text-white"
					>{{ filterCount }}</span
				>
			</button>
			<template v-if="!phone">
				<button
					type="button"
					class="tap flex h-11 shrink-0 items-center gap-2 rounded-field border px-3.5 lg:h-10 text-sm font-medium transition-colors"
					:class="
						list.filters.length
							? 'border-transparent bg-brand-soft text-brand-ink'
							: 'border-outline-gray-2 bg-surface-base text-ink-gray-8 hover:bg-surface-gray-2'
					"
					aria-haspopup="dialog"
					@click="filtering = true"
				>
					<LucideListFilter class="size-4" aria-hidden="true" /> Filter
					<span v-if="list.filters.length" class="tabular-nums">{{
						list.filters.length
					}}</span>
				</button>
				<div
					class="flex h-11 shrink-0 items-center gap-0.5 lg:h-10 rounded-field border border-outline-gray-2 bg-surface-base p-1"
					role="radiogroup"
					aria-label="Show as"
				>
					<button
						v-for="option in LAYOUT_OPTIONS"
						:key="option.value"
						type="button"
						role="radio"
						:aria-checked="layout === option.value"
						class="tap flex h-full items-center gap-1.5 rounded-control px-3 text-sm font-medium transition-colors"
						:class="
							layout === option.value
								? 'bg-brand-soft text-brand-ink'
								: 'text-ink-gray-6 hover:bg-surface-gray-2'
						"
						@click="layout = option.value"
					>
						<component :is="option.icon" class="size-4" aria-hidden="true" />
						{{ option.label }}
					</button>
				</div>
			</template>
		</template>
		<div class="flex flex-col gap-3">
			<!-- the filters in use, each with its own ✕ -->
			<div v-if="!phone && list.filters.length" class="flex flex-wrap items-center gap-2">
				<span
					v-for="(filter, index) in list.filters"
					:key="filter.join('|')"
					class="flex max-w-full items-center gap-1 rounded-full bg-surface-gray-2 py-1 pl-3 pr-1 text-sm text-ink-gray-8"
				>
					<span class="truncate">{{ filterText(doctype, filter) }}</span>
					<button
						type="button"
						class="grid size-6 shrink-0 place-items-center rounded-full hover:bg-surface-gray-4"
						:aria-label="`Remove filter: ${filterText(doctype, filter)}`"
						@click="list.filters.splice(index, 1)"
					>
						<LucideX class="size-3.5" />
					</button>
				</span>
				<button
					type="button"
					class="tap rounded-control px-2 py-1 text-sm font-medium text-brand-ink hover:bg-surface-gray-2"
					@click="list.filters = []"
				>
					Clear all
				</button>
			</div>
			<PipelineFilters v-if="!phone" v-model="filtering" :doctype="doctype" />
			<!-- deals or leads: the user's own choice, always in sight; won and lost are in Filter -->
			<PillTabs v-if="phone" v-model="kind" :tabs="tabs" aria-label="Show" />
			<p v-if="phone" class="flex items-center gap-2 text-sm text-ink-gray-6">
				<span class="min-w-0 flex-1 truncate">{{ filterSummary }}</span>
				<button
					v-if="filterCount"
					type="button"
					class="tap shrink-0 rounded-control px-2 py-1 font-medium text-brand-ink hover:bg-surface-gray-2"
					@click="clearFilters"
				>
					Clear
				</button>
			</p>
			<!-- the filters: in a row on a laptop, in the Filter sheet on a phone -->
			<component
				:is="phone ? BottomSheet : 'div'"
				v-bind="
					phone
						? {
								modelValue: filtering,
								title: 'Filter',
								'onUpdate:modelValue': (value) => (filtering = value),
						  }
						: {}
				"
			>
				<div
					class="flex flex-col gap-3"
					:class="
						phone
							? 'gap-5 px-5 pb-5 pt-1'
							: 'md:flex-row md:flex-wrap md:items-center md:gap-x-5'
					"
				>
					<template v-if="!phone">
						<PillTabs v-model="kind" joined :tabs="tabs" aria-label="Show" />
						<FilterPills
							v-if="kind === 'open'"
							v-model="view"
							label="Status"
							:options="DEAL_VIEWS"
						/>
						<FilterPills
							v-else
							v-model="leadView"
							label="Status"
							:options="LEAD_VIEWS"
						/>
						<FilterPills
							v-if="reaches.length > 1"
							v-model="reach"
							label="Owner"
							:options="reaches"
						/>
					</template>
					<!-- deals: the open ones, or the won or lost ones, the latest first -->
					<section v-if="phone && kind === 'open'" class="flex flex-col gap-2">
						<h3 class="text-sm font-semibold text-ink-gray-8">Deals</h3>
						<div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Deals">
							<button
								v-for="option in DEAL_VIEWS"
								:key="option.value"
								type="button"
								role="radio"
								:aria-checked="view === option.value"
								class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors"
								:class="view === option.value ? selected : unselected"
								@click="view = option.value"
							>
								{{ option.label }}
							</button>
						</div>
					</section>
					<!-- leads: the open ones, or the converted or lost ones -->
					<section v-if="phone && view === 'leads'" class="flex flex-col gap-2">
						<h3 class="text-sm font-semibold text-ink-gray-8">Leads</h3>
						<div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Leads">
							<button
								v-for="option in LEAD_VIEWS"
								:key="option.value"
								type="button"
								role="radio"
								:aria-checked="leadView === option.value"
								class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors"
								:class="leadView === option.value ? selected : unselected"
								@click="leadView = option.value"
							>
								{{ option.label }}
							</button>
						</div>
					</section>
					<!-- a phone's list: one stage, or all of them -->
					<section v-if="phone && stageOptions.length > 1" class="flex flex-col gap-2">
						<h3 class="text-sm font-semibold text-ink-gray-8">Stage</h3>
						<div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Stage">
							<button
								v-for="option in [{ stage: '', count: null }, ...stageOptions]"
								:key="option.stage"
								type="button"
								role="radio"
								:aria-checked="stage === option.stage"
								class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors"
								:class="stage === option.stage ? selected : unselected"
								@click="stage = option.stage"
							>
								{{ option.stage || "All stages" }}
								<span
									v-if="option.count !== null"
									class="tabular-nums opacity-70"
									>{{ option.count }}</span
								>
							</button>
						</div>
					</section>
					<!-- whose records: mine, my region or team, and the queues a regional manager clears -->
					<h3
						v-if="phone && reaches.length > 1"
						class="-mb-1 text-sm font-semibold text-ink-gray-8"
					>
						Whose
					</h3>
					<PillTabs
						v-if="phone && reaches.length > 1"
						v-model="reach"
						:tabs="reaches"
						class="flex-wrap"
						aria-label="Whose records"
					/>
					<!-- a phone, on a team list: everyone, or one person's records (Team's "Their deals" opens here) -->
					<div
						v-if="phone && reach === 'team' && (people.length || owner)"
						class="flex flex-wrap gap-1.5 pb-0.5"
						role="radiogroup"
						aria-label="Whose records"
					>
						<button
							type="button"
							role="radio"
							:aria-checked="!owner"
							class="tap min-h-9 shrink-0 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors"
							:class="!owner ? selected : unselected"
							@click="owner = ''"
						>
							Everyone
						</button>
						<button
							v-for="person in shownPeople"
							:key="person.name"
							type="button"
							role="radio"
							:aria-checked="owner === person.name"
							class="tap flex min-h-9 shrink-0 items-center gap-2 rounded-full border py-1 pl-1 pr-3.5 text-sm font-medium transition-colors"
							:class="owner === person.name ? selected : unselected"
							@click="owner = person.name"
						>
							<InitialsAvatar :name="person.full_name" size="xs" />
							{{ firstName(person.full_name) }}
						</button>
					</div>
				</div>
				<template v-if="phone" #footer>
					<div class="safe-bottom border-t border-outline-gray-1 px-4 py-3">
						<Button
							variant="solid"
							size="lg"
							class="btn-lg w-full"
							@click="filtering = false"
						>
							Show {{ view === "leads" ? "leads" : "deals" }}
						</Button>
					</div>
				</template>
			</component>
			<p
				v-if="boot.has_sales_person === false && !boot.is_manager"
				class="rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-gray-8"
			>
				You see only records given to you: your user isn't linked to a Sales Person yet.
				Ask the office to link your Employee record to one.
			</p>
		</div>

		<div v-if="loading && !board" class="flex gap-3 overflow-hidden" aria-busy="true">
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

		<PipelineTable
			v-else-if="shape === 'list' && board"
			:doctype="doctype"
			:rows="board.rows"
			:count="board.count"
			:total="listTotal"
			:days="board.days"
			:stages="board.stages"
			:show-owner="reach !== 'mine'"
			:sort="list.sort"
			:descending="list.descending"
			:busy="adding"
			@open="open"
			@sort="sortBy"
			@more="moreRows"
		>
			<template #empty>{{ emptyText }}</template>
		</PipelineTable>
		<PipelineReport
			v-else-if="shape === 'report' && board"
			class="w-full max-w-6xl"
			:doctype="doctype"
			:report="board"
			@group="(field) => (list.groupBy = field)"
			@pick="showGroup"
		>
			<template #empty>{{ emptyText }}</template>
		</PipelineReport>

		<!-- open deals: one column per stage, swipe sideways on a phone -->
		<template v-else-if="view === 'open' && deals">
			<!-- phones go straight to the board: its column headers carry the same counts and values -->
			<StageBars
				v-if="deals.value"
				class="max-md:hidden"
				:columns="deals.columns"
				@select="(index) => dealBoard?.showColumn(index)"
			/>
			<PipelineList
				v-if="phone"
				:columns="deals.columns"
				:stage="stage"
				:days="deals.days"
				:show-owner="reach !== 'mine'"
				:searching="Boolean(text.trim())"
				@open="open"
			/>
			<PipelineBoard
				v-else
				ref="dealBoard"
				:columns="deals.columns"
				:days="deals.days"
				:show-owner="reach !== 'mine'"
				@open="open"
				@move="move"
			/>
			<p class="text-sm text-ink-gray-5">{{ hint }}</p>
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

		<!-- leads: one column per status, dragged like deals -->
		<template v-else-if="view === 'leads' && leads">
			<p
				v-if="!leads.count && text && !phone"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				No {{ leadView }} leads match your search.
			</p>
			<PipelineList
				v-if="phone"
				:columns="leads.columns"
				:stage="stage"
				:days="leads.days"
				:show-owner="reach !== 'mine'"
				:searching="Boolean(text.trim())"
				:state="leadView"
				noun="leads"
				@open="open"
				@more="more"
			/>
			<PipelineBoard
				v-else
				:columns="leads.columns"
				:days="leads.days"
				:show-owner="reach !== 'mine'"
				noun="leads"
				@open="open"
				@move="move"
				@more="more"
			/>
			<p class="text-sm text-ink-gray-5">{{ hint }}</p>
		</template>
		<RecordSheet v-model="shown" @moved="load" />
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import LucideChartBar from "~icons/lucide/chart-bar";
import LucideColumns3 from "~icons/lucide/columns-3";
import LucideList from "~icons/lucide/list";
import BottomSheet from "@/components/BottomSheet.vue";
import FilterPills from "@/components/FilterPills.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import PipelineBoard from "@/components/PipelineBoard.vue";
import PipelineFilters from "@/components/PipelineFilters.vue";
import PipelineList from "@/components/PipelineList.vue";
import PipelineReport from "@/components/PipelineReport.vue";
import PipelineTable from "@/components/PipelineTable.vue";
import RecordRow from "@/components/RecordRow.vue";
import RecordSheet from "@/components/RecordSheet.vue";
import SearchField from "@/components/SearchField.vue";
import { convertLead, convertsLead } from "@/utils/convert";
import StageBars from "@/components/StageBars.vue";
import { toast } from "@/utils/toast";
import { errorText, get, post } from "@/utils/api";
import { firstName, money } from "@/utils/format";
import { useKept } from "@/utils/kept";
import {
	fields,
	filterParam,
	filterText,
	layout,
	listOf,
	loadFields,
	place,
} from "@/utils/pipelineView";
import { boot } from "@/boot";
import { isRoomy } from "@/desktop";
import { ui } from "@/ui";

const router = useRouter();
const route = useRoute();
const LEAD = "CRM Lead";
const DEAL = "CRM Deal";
// Home's "Open leads" opens the leads
// Back from a record finds the list as it was left, whatever link first opened it
const returned = Boolean(window.history.state?.forward && place.view);
const back = returned ? { ...place } : {};
const view = ref(back.view || (route.query.view === "leads" ? "leads" : "open"));
// which leads: open, converted or lost
const leadView = ref(back.leadView || "open");
const LEAD_VIEWS = [
	{ value: "open", label: "Open" },
	{ value: "converted", label: "Converted" },
	{ value: "lost", label: "Lost" },
];
const reaches = boot.reaches || [];
// Team's "Their deals" opens the team list narrowed to one person (the server keeps it in scope)
const reach = ref(
	back.reach || (reaches.some((r) => r.value === route.query.reach) ? route.query.reach : "mine")
);
const owner = ref(
	returned ? back.owner : reach.value === route.query.reach ? route.query.owner || "" : ""
);
// who the user may pick on a team list: the team for a regional manager, and for a manager every
// Sales Person who owns a lead (or a deal) in Frappe CRM
const people = ref([]);
function loadPeople() {
	if (reaches.length < 2) return;
	get("sales_one.api.pipeline.get_owners", { doctype: view.value === "leads" ? LEAD : DEAL })
		.then((rows) => (people.value = rows))
		.catch(() => {});
}
// a person picked from Team stays on the row even if they aren't on the list
const shownPeople = computed(() =>
	owner.value && !people.value.some((p) => p.name === owner.value)
		? [{ name: owner.value, full_name: route.query.name || owner.value }, ...people.value]
		: people.value
);
const selected = "border-transparent bg-brand-soft text-brand-ink";
const unselected =
	"border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3";
const shown = ref(null);
// On a list that isn't only mine, each row says who has it and where: "Kaviya · Erode".
const whose = (row) =>
	reach.value === "mine"
		? ""
		: [row.owner_name || "Unassigned", row.territory].filter(Boolean).join(" · ");
const text = ref(back.text || "");
// a phone lists the stages one under another and keeps its filters in a sheet; a laptop has the board
const narrow = window.matchMedia("(max-width: 767px)");
const phone = ref(narrow.matches);
const onWidth = (event) => (phone.value = event.matches);
narrow.addEventListener("change", onWidth);
onBeforeUnmount(() => narrow.removeEventListener("change", onWidth));
const filtering = ref(false);
const stage = ref(back.stage || "");

// a tablet or laptop: the list, the board or the report, with the user's filters (utils/pipelineView.js)
const LAYOUT_OPTIONS = [
	{ value: "list", label: "List", icon: LucideList },
	{ value: "board", label: "Kanban", icon: LucideColumns3 },
	{ value: "report", label: "Report", icon: LucideChartBar },
];
const doctype = computed(() => (view.value === "leads" ? LEAD : DEAL));
const list = computed(() => listOf(doctype.value));
// won and lost deals have no board: they are a list there too
const shape = computed(() => {
	if (phone.value) return "board";
	return layout.value === "board" && ["won", "lost"].includes(view.value)
		? "list"
		: layout.value;
});
const emptyText = computed(() => {
	const noun = `${onLeads() ? leadView.value : view.value} ${onLeads() ? "leads" : "deals"}`;
	return list.value.filters.length || text.value.trim()
		? `No ${noun} match. Change the search or the filters.`
		: `No ${noun} here.`;
});
// a person picked on Team is a filter here, and a chip like any other
if (!phone.value && owner.value) {
	list.value.filters = [["deal_owner", "is", [owner.value]]];
	owner.value = "";
}
const needFields = () =>
	!phone.value && !fields[doctype.value].length && loadFields(doctype.value).catch(() => {});
watch(doctype, needFields, { immediate: true });

function sortBy(field) {
	// a second tap turns it round; a new column starts with the biggest, the latest, or A
	const down = ["deal_value", "expected_closure_date", "creation", "modified"].includes(field);
	list.value.descending = list.value.sort === field ? !list.value.descending : down;
	list.value.sort = field;
}

// a report's row, as the filters that make the same records in the list
function showGroup(row) {
	const field = list.value.groupBy;
	const others = list.value.filters.filter(([name]) => name !== field);
	const month = ["expected_closure_date", "creation"].includes(field);
	const day = (date) => date.format("YYYY-MM-DD");
	if (!row.key) others.push([field, "not set", ""]);
	else if (month) {
		const first = dayjs(`${row.key}-01`);
		others.push([field, ">=", day(first)], [field, "<=", day(first.endOf("month"))]);
	} else others.push([field, "is", [row.key]]);
	list.value.filters = others;
	layout.value = "list";
}
function query() {
	return {
		text: text.value.trim() || undefined,
		reach: reach.value,
		owner: owner.value || undefined,
		filters: phone.value ? undefined : filterParam(doctype.value),
	};
}
const onLeads = () => view.value === "leads";
const listView = () => (onLeads() ? leadView.value : view.value);
// what only the list or only the report asks for
const order = () =>
	({
		list: { sort: list.value.sort, descending: Number(list.value.descending) },
		report: { group_by: list.value.groupBy },
	}[shape.value]);
const tableQuery = () => ({
	...query(),
	...order(),
	doctype: doctype.value,
	view: listView(),
});
// the list the filters ask for, as the server sends it: a board of deals or of leads
const {
	data: board,
	loading,
	error,
	load,
	show,
	dropRead,
} = useKept(
	() => `pipeline:${JSON.stringify([onLeads(), listView(), query(), shape.value, order()])}`,
	async () => {
		if (shape.value !== "board") {
			if (shape.value === "report")
				return get("sales_one.api.pipeline.get_report", tableQuery());
			return readTable();
		}
		const method = onLeads() ? "get_leads" : "get_deals";
		const answer = await get(`sales_one.api.pipeline.${method}`, {
			...query(),
			view: listView(),
		});
		// how many the first page has: coming back shows that page, as the server sends it again
		for (const column of answer.columns || []) column.first = column.rows.length;
		return answer;
	},
	"The pipeline couldn't be loaded. Try again."
);
const columnsOf = () => (board.value?.columns ? board.value : null);
const deals = computed(() => (onLeads() ? null : columnsOf()));
const leads = computed(() => (onLeads() ? columnsOf() : null));

// The list again, as many rows of it as are on the screen: after Show more, coming back or changing a
// record doesn't cut it to the first page.
const TABLE_PAGE = 50;
async function readTable() {
	const pages = Math.min(10, Math.ceil((board.value?.rows?.length || 1) / TABLE_PAGE));
	const asked = tableQuery();
	const answers = await Promise.all(
		Array.from({ length: pages }, (_, page) =>
			get("sales_one.api.pipeline.get_table", { ...asked, start: page * TABLE_PAGE })
		)
	);
	const rows = new Map(answers.flatMap((a) => a.rows).map((row) => [row.name, row]));
	return { ...answers[0], rows: [...rows.values()] };
}

// the list's next page, under the rows shown
const adding = ref(false);
async function moreRows() {
	const shownNow = board.value;
	adding.value = true;
	try {
		const next = await get("sales_one.api.pipeline.get_table", {
			...tableQuery(),
			start: shownNow.rows.length,
		});
		// another list was asked for meanwhile
		if (board.value !== shownNow) return;
		const names = new Set(shownNow.rows.map((row) => row.name));
		const fresh = next.rows.filter((row) => !names.has(row.name));
		shownNow.rows.push(...fresh);
		shownNow.count = fresh.length ? next.count : shownNow.rows.length;
	} catch (e) {
		toast.error("More couldn't be loaded", errorText(e, "Try again."));
	} finally {
		adding.value = false;
	}
}
function firstPages() {
	for (const column of board.value?.columns || [])
		if (column.rows.length > column.first) column.rows = column.rows.slice(0, column.first);
}
let timer = null;

const tabs = computed(() => [
	// the counts are the user's own open records, so they show on Mine only
	{ value: "open", label: "Deals", count: reach.value === "mine" ? ui.counts.deals : undefined },
	{
		value: "leads",
		label: "Leads",
		count: reach.value === "mine" ? ui.counts.leads : undefined,
	},
]);

// deals (open, won or lost, picked beside it, or in a phone's Filter) or leads
const kind = computed({
	get: () => (view.value === "leads" ? "leads" : "open"),
	set: (value) => (view.value = value),
});
const DEAL_VIEWS = [
	{ value: "open", label: "Open" },
	{ value: "won", label: "Won" },
	{ value: "lost", label: "Lost" },
];

const subtitle = computed(() => {
	if (!board.value) return "";
	const count = board.value.count.toLocaleString("en-IN");
	if (view.value === "leads") return `${count} ${leadView.value} leads`;
	if (view.value === "open" || shape.value !== "board")
		return `${count} ${view.value} deals · ${money(board.value.value)}`;
	return "";
});
// under the list: "Open value ₹10.2Cr"
const listTotal = computed(() =>
	onLeads()
		? null
		: {
				label: `${DEAL_VIEWS.find((option) => option.value === view.value).label} value`,
				text: money(board.value.value),
		  }
);

// the stages of the list shown, with how many each has
const stageOptions = computed(() => {
	const board =
		view.value === "leads" ? leads.value : view.value === "open" ? deals.value : null;
	return (board?.columns || []).map((column) => ({ stage: column.stage, count: column.count }));
});
// how many of the sheet's filters differ from the default: open deals, every stage, mine, everyone
const filterCount = computed(
	() =>
		Number(["won", "lost"].includes(view.value)) +
		Number(view.value === "leads" && leadView.value !== "open") +
		Number(Boolean(stage.value)) +
		Number(reach.value !== "mine") +
		Number(Boolean(owner.value))
);
const filterSummary = computed(() => {
	const person = shownPeople.value.find((p) => p.name === owner.value);
	return [
		["won", "lost"].includes(view.value) && `${view.value === "won" ? "Won" : "Lost"} deals`,
		view.value === "leads" &&
			leadView.value !== "open" &&
			`${LEAD_VIEWS.find((option) => option.value === leadView.value).label} leads`,
		stageOptions.value.length > 1 && (stage.value || "All stages"),
		reaches.find((r) => r.value === reach.value)?.label,
		person && firstName(person.full_name),
	]
		.filter(Boolean)
		.join(" · ");
});

function clearFilters() {
	if (view.value !== "leads") view.value = "open";
	leadView.value = "open";
	stage.value = "";
	reach.value = "mine";
	owner.value = "";
}

const refreshed = () => new Promise((done) => watch(loading, () => done(), { once: true }));

// A status column shows a page of its leads; this reads the next page under them.
async function more(column) {
	column.loading = true;
	if (loading.value) {
		// a refresh is on its way and starts at the first page again: the next page goes under that
		const list = () => JSON.stringify([onLeads(), leadView.value, query()]);
		const asked = list();
		await refreshed();
		column.loading = false;
		if (asked !== list()) return;
		column = board.value?.columns?.find((other) => other.stage === column.stage);
		if (!column || column.rows.length >= column.count) return;
		column.loading = true;
	}
	try {
		const rows = await get("sales_one.api.pipeline.get_more_leads", {
			...query(),
			view: leadView.value,
			stage: column.stage,
			start: column.rows.length,
		});
		const shownNames = new Set(column.rows.map((row) => row.name));
		const fresh = rows.filter((row) => !shownNames.has(row.name));
		column.rows.push(...fresh);
		// nothing new came: the list changed meanwhile, so the count follows what is there
		if (!fresh.length) column.count = column.rows.length;
	} catch (e) {
		toast.error("More leads couldn't be loaded", errorText(e, "Try again."));
	} finally {
		column.loading = false;
	}
}

// a phone opens a quick look first, with the way into the full record; a larger screen the record itself
function open(row) {
	if (isRoomy.value)
		return router.push({
			name: row.doctype === LEAD ? "Lead" : "Deal",
			params: { name: row.name },
		});
	shown.value = { doctype: row.doctype, name: row.name };
}

// Moving a card to another status: it moves at once, then the move is saved; one that can't be moved
// (no right to edit it) goes back, with the reason.
const dealBoard = ref(null);
// a mouse or trackpad drags straight away; a finger presses and holds first
const finePointer = window.matchMedia("(pointer: fine)").matches;
const hint = computed(() => {
	if (phone.value) return "Tap a card for a quick look. Open it to change its status.";
	return finePointer
		? "Click a card to open it. Drag it to another status, or focus it and press ← or →."
		: "Tap a card to open it. To move it, press and hold, then drag it to another status.";
});

async function move(row, to) {
	const columns = (row.doctype === "CRM Lead" ? leads.value : deals.value).columns;
	const from = columns.find((c) => c.rows.includes(row));
	const target = columns.find((c) => c.stage === to);
	if (!from || !target) return;
	// a lead dropped on a Won status becomes a deal first (the server refuses a plain move there)
	if (convertsLead(row.doctype, target.type, false)) return makeDeal(row, to);
	const again = dropRead();
	shift(row, from, target);
	try {
		await post("sales_one.api.pipeline.move_stage", {
			doctype: row.doctype,
			name: row.name,
			status: to,
		});
		toast.success(`${row.title} → ${to}`);
	} catch (e) {
		shift(row, target, from);
		toast.error(
			`${row.title} wasn't moved`,
			errorText(e, "Check your connection and try again.")
		);
	} finally {
		if (again) load();
	}
}

async function makeDeal(row, status) {
	try {
		await convertLead(router, row.name, status);
	} catch (e) {
		toast.error(`${row.title} wasn't made a deal`, errorText(e, "Try again."));
	}
}

function shift(row, from, to) {
	from.rows = from.rows.filter((r) => r !== row);
	to.rows = [row, ...to.rows];
	row.status = to.stage;
	// a lead column counts every lead of its status, not only the ones on the screen
	from.count -= 1;
	to.count += 1;
	for (const column of [from, to]) {
		if ("value" in column)
			column.value = column.rows.reduce((sum, r) => sum + (r.base_value || 0), 0);
	}
}

// one person's records stay on team lists only
watch(reach, (value) => {
	if (value !== "team") owner.value = "";
});
watch(owner, (value) => {
	if (!value) router.replace({ query: {} });
});
watch([view, leadView], () => (stage.value = ""));
watch(
	[view, leadView, reach, owner, stage, text],
	() =>
		Object.assign(place, {
			view: view.value,
			leadView: leadView.value,
			reach: reach.value,
			owner: owner.value,
			stage: stage.value,
			text: text.value,
		}),
	{ immediate: true }
);
watch(() => view.value === "leads", loadPeople, { immediate: true });
watch([view, leadView, reach, owner, shape, order, () => query().filters], (now, before) => {
	if (JSON.stringify(now) === JSON.stringify(before)) return;
	show();
	firstPages();
	load();
});
watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(load, 300);
});
firstPages();
load();
</script>
