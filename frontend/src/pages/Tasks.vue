<template>
	<PageBody
		title="Tasks"
		:subtitle="subtitle"
		width="full"
		:create="{ to: { name: 'NewFollowUp' }, label: 'New follow-up' }"
		hero
	>
		<template v-if="isRoomy" #tools>
			<SearchField v-model="list.text" label="Search task or customer" />
		</template>
		<div v-if="isRoomy" class="flex flex-wrap items-center gap-x-5 gap-y-3">
			<FilterPills v-model="list.view" label="Show" :options="views" />
			<FilterPills
				v-if="teamName"
				v-model="list.reach"
				label="Whose"
				:options="[
					{ value: 'mine', label: 'Mine' },
					{ value: 'team', label: teamName },
				]"
			/>
			<SelectField
				v-if="list.reach === 'team'"
				v-model="list.person"
				class="!min-h-8 !w-56 !py-1"
				label="Person"
				placeholder="Everyone"
				allow-empty
				:options="people"
			/>
		</div>
		<PillTabs v-else v-model="list.view" :tabs="views" />

		<SkeletonRows v-if="!data && !error" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>
		<DataTable
			v-else-if="isRoomy"
			:columns="columns"
			:rows="rows"
			:count="count"
			noun="tasks"
			:busy="adding"
			:group="list.view === 'done' ? null : groupOf"
			:opens="opens"
			@open="openTask"
			@more="more"
		>
			<template #done="{ row }">
				<button
					v-if="row.can_change && row.status !== 'Done'"
					type="button"
					class="tap grid size-6 place-items-center rounded-full border-2 text-transparent transition-colors hover:border-brand hover:text-brand disabled:opacity-50"
					:class="
						row.overdue ? 'border-[color:var(--ink-amber-8)]' : 'border-outline-gray-3'
					"
					:aria-label="`Mark ${row.title} done`"
					title="Mark as done"
					:disabled="busy === row.name"
					@click.stop="complete(row)"
				>
					<LucideCheck class="size-3.5" />
				</button>
				<LucideCircleCheck
					v-else-if="row.status === 'Done'"
					class="size-6 text-ink-green-7"
					aria-label="Done"
				/>
				<span v-else class="block size-6 rounded-full border-2 border-outline-gray-1" />
			</template>
			<template #due_date="{ row }">
				<span
					class="block tabular-nums"
					:class="row.overdue ? 'font-semibold text-ink-red-7' : 'text-ink-gray-7'"
					:title="
						row.due_date ? dayjs(row.due_date).format('ddd, D MMM YYYY, h:mm A') : ''
					"
					>{{ dueLine(row) }}</span
				>
			</template>
			<template #actions="{ row }">
				<div class="flex items-center justify-end gap-1" @click.stop>
					<template v-if="row.mobile_no">
						<a
							:href="`tel:${row.mobile_no}`"
							:class="ICON_BUTTON"
							:aria-label="`Call ${row.reference_title}`"
							:title="`Call ${row.mobile_no}`"
						>
							<LucidePhone class="size-4" />
						</a>
						<button
							v-if="boot.has_inbox"
							type="button"
							:class="ICON_BUTTON"
							:aria-label="`WhatsApp ${row.reference_title}`"
							title="WhatsApp"
							@click="message(row)"
						>
							<LucideMessageCircle class="size-4" />
						</button>
					</template>
					<MoveTaskMenu
						v-if="row.can_change && row.status !== 'Done'"
						:title="row.title"
						:busy="moving === row.name"
						@move="(day) => move(row, day)"
					/>
				</div>
			</template>
			<template #empty>{{ emptyText }}</template>
		</DataTable>
		<p
			v-else-if="!rows.length"
			class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			{{ emptyText }}
		</p>
		<template v-else>
			<section v-for="group in groups" :key="group.label" class="flex flex-col gap-2">
				<h2
					class="px-1 text-sm font-semibold"
					:class="group.alert ? 'text-ink-red-7' : 'text-ink-gray-7'"
				>
					{{ group.label }}
				</h2>
				<div class="panel overflow-hidden">
					<TaskList
						:rows="group.rows"
						:now="now"
						:busy="busy"
						@done="complete"
						@open="openTask"
						@message="message"
					/>
				</div>
			</section>
			<Button
				v-if="rows.length < count"
				variant="subtle"
				size="lg"
				class="btn-round self-center"
				:loading="adding"
				@click="more"
			>
				Show more tasks
			</Button>
		</template>
	</PageBody>
</template>

<script>
import { reactive } from "vue";

// the list as it was left, so Back from a deal finds it again
const fresh = () => ({ view: "open", reach: "mine", person: "", text: "" });
const list = reactive(fresh());
</script>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import DataTable from "@/components/DataTable.vue";
import FilterPills from "@/components/FilterPills.vue";
import MoveTaskMenu from "@/components/MoveTaskMenu.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import SearchField from "@/components/SearchField.vue";
import SelectField from "@/components/SelectField.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import TaskList from "@/components/TaskList.vue";
import { boot } from "@/boot";
import { isRoomy } from "@/desktop";
import { openCompose, refreshCounts } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { dueText, shortDate } from "@/utils/format";
import { useKept } from "@/utils/kept";
import { toast } from "@/utils/toast";

const ICON_BUTTON =
	"tap grid size-8 shrink-0 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2";
const VIEWS = [
	{ value: "open", label: "All open" },
	{ value: "overdue", label: "Overdue" },
	{ value: "today", label: "Today" },
	{ value: "upcoming", label: "Upcoming" },
	{ value: "done", label: "Done" },
];
// a manager's or regional manager's people
const teamName = { all: "Whole team", team: "My team" }[boot.team_reach];

const route = useRoute();
const router = useRouter();
if (!window.history.state?.forward) {
	// Home's numbers open their own tasks: ?view=overdue&reach=team
	const { view, reach } = route.query;
	Object.assign(list, fresh(), {
		view: VIEWS.some((option) => option.value === view) ? view : "open",
		reach: teamName && reach === "team" ? "team" : "mine",
	});
}
watch(
	() => list.reach,
	() => (list.person = "")
);

// a phone shows the user's own, without the search
const asked = () =>
	isRoomy.value
		? {
				view: list.view,
				reach: list.reach,
				person: list.person || undefined,
				text: list.text.trim() || undefined,
		  }
		: { view: list.view, reach: "mine" };
const read = (start) =>
	get("sales_one.api.today.get_tasks", { ...asked(), start: start || undefined });
const { data, error, load, show } = useKept(
	() => `tasks:${JSON.stringify(asked())}`,
	() => read(0),
	"Your tasks couldn't be loaded. Try again."
);
const now = ref(dayjs());
const added = ref([]);
const adding = ref(false);
const rows = computed(() => [...(data.value?.rows || []), ...added.value]);
const count = computed(() => data.value?.counts[list.view] || 0);
watch(
	data,
	() => {
		added.value = [];
		now.value = dayjs();
	},
	{ flush: "sync" }
);
async function more() {
	const shown = data.value;
	adding.value = true;
	try {
		const next = await read(rows.value.length);
		if (data.value !== shown) return;
		const names = new Set(rows.value.map((row) => row.name));
		added.value.push(...next.rows.filter((row) => !names.has(row.name)));
		shown.counts = next.counts;
	} catch (e) {
		toast.error("More couldn't be loaded", errorText(e, "Try again."));
	} finally {
		adding.value = false;
	}
}

// each view with how many it has; Done is a record, not work to count
const views = computed(() =>
	VIEWS.map(({ value, label }) => {
		const total = value === "done" ? 0 : data.value?.counts[value];
		return isRoomy.value
			? { value, label: total ? `${label} · ${total.toLocaleString("en-IN")}` : label }
			: { value, label, count: total };
	})
);
const people = computed(() =>
	(data.value?.people || []).map((person) => ({
		value: person.name,
		label: person.overdue
			? `${person.full_name} · ${person.overdue} overdue`
			: person.full_name,
		short: person.full_name,
	}))
);
const subtitle = computed(() => {
	if (!data.value) return "";
	const { open, overdue } = data.value.counts;
	return [`${open.toLocaleString("en-IN")} open`, overdue && `${overdue} overdue`]
		.filter(Boolean)
		.join(" · ");
});
const emptyText = computed(() => {
	if (isRoomy.value && list.text.trim()) return `No tasks match “${list.text.trim()}”.`;
	return {
		open: "No open tasks. Add a follow-up so no deal is forgotten.",
		overdue: "Nothing is overdue.",
		today: "Nothing due today.",
		upcoming: "Nothing planned after today.",
		done: "No finished tasks yet.",
	}[list.view];
});

// Overdue, Today, Tomorrow, This week (to Sunday), Later
function groupOf(row) {
	if (row.status === "Done") return { label: "Done" };
	if (!row.due_date) return { label: "No date" };
	if (row.overdue) return { label: "Overdue", alert: true };
	const today = now.value.startOf("day");
	const days = dayjs(row.due_date).startOf("day").diff(today, "day");
	if (days <= 0) return { label: "Today" };
	if (days === 1) return { label: "Tomorrow" };
	return { label: days <= (7 - today.day()) % 7 ? "This week" : "Later" };
}
const groups = computed(() => {
	const found = [];
	for (const row of rows.value) {
		const group = groupOf(row);
		if (found.at(-1)?.label !== group.label) found.push({ ...group, rows: [] });
		found.at(-1).rows.push(row);
	}
	return found;
});

function dueLine(row) {
	if (row.status === "Done") return shortDate(row.modified);
	if (!row.due_date) return "No date";
	const text = dueText(row.due_date, now.value);
	return row.overdue ? text : `${text}, ${dayjs(row.due_date).format("h:mm A")}`;
}
const columns = computed(() =>
	[
		{ field: "done", label: "", kind: "slot" },
		{
			field: "title",
			label: "Task",
			kind: "main",
			share: "main",
			avatar: false,
			text: (row) => row.title,
			second: (row) => row.reference_title,
		},
		{ field: "due_date", label: list.view === "done" ? "Done on" : "Due", kind: "slot" },
		list.reach === "team" && {
			field: "assigned_to",
			label: "Assigned to",
			kind: "person",
			share: "name",
			text: (row) => row.assigned_name,
		},
		{ field: "priority", label: "Priority", drop: 1, text: (row) => row.priority },
		{ field: "actions", label: "", kind: "slot", right: true },
	]
		.filter(Boolean)
		.map((column) => ({ ...column, sort: false }))
);

// a deal or lead the user can't open has no title
const opens = (row) =>
	Boolean(row.reference_title) && ["CRM Deal", "CRM Lead"].includes(row.reference_doctype);
function openTask(row) {
	if (!opens(row)) return;
	router.push({
		name: row.reference_doctype === "CRM Lead" ? "Lead" : "Deal",
		params: { name: row.reference_docname },
	});
}
function message(row) {
	openCompose("whatsapp", {
		phone: row.mobile_no,
		record: opens(row) && {
			doctype: row.reference_doctype,
			name: row.reference_docname,
			title: row.reference_title,
		},
	});
}

const busy = ref(null);
const moving = ref(null);
async function change(mark, row, method, values, done, failed) {
	mark.value = row.name;
	try {
		await post(`sales_one.api.today.${method}`, { task: row.name, ...values });
		toast.success(done);
		refreshCounts().catch(() => {});
		await load();
	} catch (e) {
		toast.error(errorText(e, failed));
	} finally {
		mark.value = null;
	}
}
const complete = (row) =>
	change(
		busy,
		row,
		"complete_task",
		{},
		`Done: ${row.title}`,
		"The task couldn't be changed. Try again."
	);
const move = (row, day) =>
	change(
		moving,
		row,
		"move_task",
		{ due_date: day },
		`Moved to ${dayjs(day).format("ddd, D MMM")}`,
		"The task couldn't be moved. Try again."
	);

let timer = null;
let typed = list.text;
watch(asked, (after, before) => {
	if (JSON.stringify(after) === JSON.stringify(before)) return;
	clearTimeout(timer);
	const typing = typed !== list.text;
	typed = list.text;
	if (typing) return (timer = setTimeout(load, 300));
	show();
	load();
});
// fresh when the user comes back to the app
const onVisible = () => document.visibilityState === "visible" && load();
onMounted(() => document.addEventListener("visibilitychange", onVisible));
onBeforeUnmount(() => {
	clearTimeout(timer);
	document.removeEventListener("visibilitychange", onVisible);
});
load();
</script>
