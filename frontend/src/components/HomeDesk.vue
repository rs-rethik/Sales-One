<template>
	<!-- the head of a laptop's Home: the day in a line, what to add, and the numbers -->
	<header class="flex flex-wrap items-end gap-x-4 gap-y-3">
		<div class="home-title flex min-w-0 flex-1 flex-col gap-1">
			<h1 class="text-display font-bold leading-tight tracking-tight text-ink-gray-9">
				{{ greeting }}
			</h1>
			<p class="text-base text-ink-gray-6">
				{{ now.format("dddd, D MMMM") }} · {{ dayLine }}
			</p>
		</div>
		<nav class="flex shrink-0 gap-2" aria-label="Add">
			<router-link
				v-for="action in actions"
				:key="action.kind"
				:to="{ name: action.route }"
				class="flex h-9 items-center gap-1.5 rounded-pill border border-outline-gray-2 bg-surface-base pl-3 pr-3.5 text-sm font-medium text-ink-gray-8 transition-colors hover:bg-surface-gray-2"
			>
				<component :is="ICONS[action.kind]" class="size-4 text-brand-ink" />
				New {{ action.label.toLowerCase() }}
			</router-link>
		</nav>
	</header>

	<section class="flex flex-col gap-2.5" :aria-label="HEADINGS[reach]">
		<h2 v-if="reach !== 'me'" class="text-base font-semibold text-ink-gray-9">
			{{ HEADINGS[reach] }}
		</h2>
		<div class="home-tiles">
			<button
				v-for="tile in tiles"
				:key="tile.key"
				type="button"
				class="panel flex min-w-0 items-start gap-3 p-4 text-left transition-colors hover:border-outline-gray-3 hover:bg-surface-gray-1"
				@click="open(tile.key)"
			>
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-sm font-medium text-ink-gray-6">{{
						tile.label
					}}</span>
					<span
						v-if="tile.waiting"
						class="my-1.5 h-6 w-16 animate-pulse rounded-control bg-surface-gray-2"
					/>
					<span
						v-else
						class="truncate text-2xl font-bold leading-9 tabular-nums tracking-tight"
						:class="
							tile.alert
								? 'text-[color:var(--hero-alert)]'
								: tile.value === 0
								? 'text-ink-gray-5'
								: 'text-ink-gray-9'
						"
						>{{ tile.value }}</span
					>
					<span class="truncate text-sm tabular-nums text-ink-gray-6">{{
						tile.sub
					}}</span>
				</span>
				<span
					class="grid size-8 shrink-0 place-items-center rounded-field"
					:class="tile.tone"
					aria-hidden="true"
				>
					<component :is="tile.icon" class="size-4" />
				</span>
			</button>
		</div>
	</section>
</template>

<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import LucideCalendarCheck from "~icons/lucide/calendar-check";
import LucideClockAlert from "~icons/lucide/clock-alert";
import LucideFileText from "~icons/lucide/file-text";
import LucideListPlus from "~icons/lucide/list-plus";
import LucideTrendingUp from "~icons/lucide/trending-up";
import LucideTrophy from "~icons/lucide/trophy";
import LucideUserPlus from "~icons/lucide/user-plus";
import LucideUsers from "~icons/lucide/users";
import { boot } from "@/boot";
import { createActions } from "@/utils/create";
import { firstName, money } from "@/utils/format";
import { openPipeline } from "@/utils/pipelineView";

const props = defineProps({
	day: { type: Object, required: true },
	now: { type: Object, required: true },
	// me, team or all: whose numbers these are
	reach: { type: String, required: true },
	// open deals by stage, and the month's results: null while they load or when they can't
	pipeline: { type: Object, default: null },
	month: { type: Object, default: null },
	waiting: { type: Object, required: true },
});
const router = useRouter();
const HEADINGS = { all: "Whole team", team: "My team", me: "Your numbers" };

const greeting = computed(() => {
	const hour = props.now.hour();
	const part = hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening";
	return [`Good ${part}`, firstName(boot.full_name)].filter(Boolean).join(", ");
});

const count = (n, one, many = `${one}s`) => `${n.toLocaleString("en-IN")} ${n === 1 ? one : many}`;
// the user's own tasks, also for a manager
const dayLine = computed(() => {
	const { overdue, tasks_today: today } = props.day;
	const parts = [
		overdue.total && `${count(overdue.total, "follow-up")} overdue`,
		today.total && `${count(today.total, "task")} due today`,
	].filter(Boolean);
	return parts.length ? `You have ${parts.join(" and ")}` : "Nothing due today";
});

// New deal is the top bar's own button
const ICONS = { lead: LucideUserPlus, quotation: LucideFileText, "follow-up": LucideListPlus };
const actions = createActions().filter((action) => ICONS[action.kind]);

const GREEN = "bg-surface-green-2 text-ink-green-8";
const number = (value) => (value ? value.toLocaleString("en-IN") : 0);
const tiles = computed(() => {
	const { figures } = props.day;
	const { pipeline, month } = props;
	const won = month?.totals;
	return [
		{
			key: "deals",
			label: "Open pipeline",
			value: pipeline ? (pipeline.value ? money(pipeline.value) : 0) : "–",
			sub: pipeline ? count(pipeline.count, "open deal") : "",
			waiting: props.waiting.pipeline,
			icon: LucideTrendingUp,
			tone: GREEN,
		},
		{
			key: "won",
			label: "Won this month",
			value: won ? (won.won_value ? money(won.won_value) : won.won_count) : "–",
			sub: !won
				? ""
				: won.won_value
				? count(won.won_count, "deal")
				: won.won_count === 1
				? "deal, no value set"
				: won.won_count
				? "deals, no value set"
				: "No deals yet",
			waiting: props.waiting.month,
			icon: LucideTrophy,
			tone: "bg-surface-amber-2 text-ink-amber-8",
		},
		{
			key: "leads",
			label: "Open leads",
			value: number(figures.leads),
			sub: "Not converted yet",
			icon: LucideUsers,
			tone: "bg-surface-blue-2 text-ink-blue-8",
		},
		{
			key: "follow_ups",
			label: "Overdue follow-ups",
			value: number(figures.follow_ups),
			sub: figures.follow_ups ? "Clear these first" : "All caught up",
			alert: Boolean(figures.follow_ups),
			icon: LucideClockAlert,
			tone: "bg-surface-red-2 text-ink-red-8",
		},
		{
			key: "tasks",
			label: "Tasks today",
			value: number(figures.tasks),
			sub: figures.tasks ? "Still to do" : "Nothing due",
			icon: LucideCalendarCheck,
			tone: "bg-surface-gray-2 text-ink-gray-7",
		},
	];
});

function open(key) {
	if (key === "deals" || key === "leads") openPipeline(router, key, props.reach);
	else if (key === "won") router.push({ name: "Team" });
	else
		router.push({
			name: "Tasks",
			query: {
				view: key === "tasks" ? "today" : "overdue",
				reach: props.reach === "me" ? undefined : "team",
			},
		});
}
</script>

<style scoped>
.home-tiles {
	display: grid;
	gap: 0.75rem;
	grid-template-columns: repeat(5, minmax(0, 1fr));
}
/* the docked chat takes width from the page: three over two */
@container home (max-width: 48rem) {
	.home-title {
		flex-basis: 100%;
	}
}
@container home (max-width: 58rem) {
	.home-tiles {
		grid-template-columns: repeat(6, minmax(0, 1fr));
	}
	.home-tiles > * {
		grid-column: span 2;
	}
	.home-tiles > :nth-child(n + 4) {
		grid-column: span 3;
	}
}
</style>
