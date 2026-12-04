<template>
	<article class="panel flex flex-col gap-4 p-4">
		<header class="flex items-center gap-3">
			<span
				v-if="rank"
				class="grid size-7 shrink-0 place-items-center rounded-full text-sm font-bold tabular-nums"
				:class="
					rank === 1 && row.won_value
						? 'bg-brand text-white'
						: 'bg-surface-gray-2 text-ink-gray-7'
				"
				:aria-label="`Number ${rank}`"
			>
				<LucideTrophy v-if="rank === 1 && row.won_value" class="size-3.5" />
				<template v-else>{{ rank }}</template>
			</span>
			<span class="relative flex shrink-0">
				<Avatar :label="row.full_name" :image="row.user_image" size="2xl" />
				<span
					class="absolute -bottom-0.5 -right-0.5 size-3 rounded-full ring-2 ring-[color:var(--surface-base)]"
					:class="dot"
				/>
			</span>
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="flex items-center gap-2">
					<span class="truncate text-lg font-semibold text-ink-gray-9">{{
						row.full_name
					}}</span>
					<span
						v-if="row.is_me && reach !== 'me'"
						class="shrink-0 rounded-full bg-brand-soft px-2 py-0.5 text-xs font-semibold text-brand-ink"
						>You</span
					>
				</span>
				<span class="truncate text-sm text-ink-gray-6">{{
					row.designation || "Sales"
				}}</span>
			</span>
		</header>

		<p class="flex items-center gap-2 text-sm text-ink-gray-7">
			<span class="size-2 shrink-0 rounded-full" :class="dot" aria-hidden="true" />
			{{ todayText }}
			<span
				v-if="row.overdue"
				class="ml-auto shrink-0 rounded-full bg-danger-soft px-2 py-0.5 text-xs font-semibold text-danger"
				>{{ row.overdue }} overdue</span
			>
		</p>

		<!-- when and where they checked in (and out), and the day's log -->
		<div
			v-if="row.state !== 'not_started'"
			class="-mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm"
		>
			<!-- the line above says "since …" while they work: the in-time shows once the day has
			     ended, or when it was started again (the first check-in of the day) -->
			<span v-if="showTimes" class="tabular-nums text-ink-gray-6">
				In {{ timeOf(row.first_in || row.since) }}
				<template v-if="row.state === 'ended'"> · Out {{ timeOf(row.ended_at) }}</template>
			</span>
			<a
				v-if="place"
				:href="mapUrl(place)"
				target="_blank"
				rel="noopener"
				class="flex items-center gap-1 font-medium text-brand-ink hover:underline"
				:aria-label="`Where ${row.full_name} ${
					row.state === 'ended' ? 'ended the day' : 'checked in'
				}, on a map`"
			>
				<LucideMapPin class="size-3.5 shrink-0" aria-hidden="true" />
				Map
				<span v-if="accuracyText(place)" class="font-normal text-ink-gray-5">{{
					accuracyText(place)
				}}</span>
			</a>
			<span v-else class="text-ink-gray-5">No location shared</span>
			<button
				type="button"
				class="ml-auto flex items-center gap-1 font-medium text-brand-ink hover:underline"
				@click="dayOpen = true"
			>
				Today's log <LucideChevronRight class="size-3.5" aria-hidden="true" />
			</button>
		</div>
		<TeamDay v-model="dayOpen" :user="row.user" :name="row.full_name" />

		<div class="flex items-center gap-4">
			<!-- win rate: deals won out of deals closed (won or lost) in the period -->
			<div class="relative grid size-16 shrink-0 place-items-center sm:size-[76px]">
				<svg viewBox="0 0 36 36" class="absolute inset-0 -rotate-90" aria-hidden="true">
					<circle
						cx="18"
						cy="18"
						r="15.5"
						fill="none"
						stroke="var(--surface-gray-2)"
						stroke-width="4"
					/>
					<circle
						v-if="row.win_rate"
						cx="18"
						cy="18"
						r="15.5"
						fill="none"
						stroke="var(--brand)"
						stroke-width="4"
						stroke-linecap="round"
						:stroke-dasharray="`${(row.win_rate / 100) * 97.4} 97.4`"
					/>
				</svg>
				<span class="flex flex-col items-center leading-none">
					<span class="text-sm font-bold tabular-nums text-ink-gray-9 sm:text-base">{{
						row.win_rate === null ? "—" : `${row.win_rate}%`
					}}</span>
					<span class="pt-1 text-[10px] font-medium text-ink-gray-5 sm:text-[11px]"
						>win rate</span
					>
				</span>
			</div>
			<dl class="grid min-w-0 flex-1 grid-cols-2 gap-x-3 gap-y-2.5">
				<div v-for="figure in figures" :key="figure.label" class="min-w-0">
					<dt class="truncate text-xs font-medium text-ink-gray-5">
						{{ figure.label }}
					</dt>
					<dd class="truncate text-base font-semibold tabular-nums text-ink-gray-9">
						{{ figure.value }}
					</dd>
					<dd v-if="figure.sub" class="truncate text-xs text-ink-gray-5">
						{{ figure.sub }}
					</dd>
				</div>
			</dl>
		</div>

		<router-link
			:to="dealsLink"
			class="-mx-1 -mb-1 flex items-center gap-1 self-start rounded-control px-1 py-1 text-sm font-semibold text-brand-ink hover:underline"
		>
			{{ row.is_me ? "Your deals" : "Their deals" }}
			<LucideChevronRight class="size-4" />
		</router-link>
	</article>
</template>

<script setup>
// One person on the Team screen: today's status, the period's numbers, and a link to their deals.
import { Avatar } from "frappe-ui";
import { computed, ref } from "vue";
import TeamDay from "@/components/TeamDay.vue";
import { money, timeOf } from "@/utils/format";
import { accuracyText, mapUrl } from "@/utils/place";
import { statusOf } from "@/utils/status";

const props = defineProps({
	row: { type: Object, required: true },
	// their place by value won (0 when only one person shows)
	rank: { type: Number, default: 0 },
	reach: { type: String, default: "me" },
});

const dayOpen = ref(false);
const showTimes = computed(
	() =>
		props.row.state === "ended" ||
		(props.row.first_in && props.row.first_in !== props.row.since)
);
// where they are reported from: the check-out once the day has ended, else the latest check-in
const place = computed(() =>
	props.row.state === "ended" ? props.row.check_out : props.row.check_in
);

const dot = computed(() => statusOf(props.row.state === "on_duty" ? props.row.work_mode : "").dot);

const todayText = computed(() => {
	const row = props.row;
	if (row.state === "on_duty")
		return `${statusOf(row.work_mode).label} · since ${timeOf(row.since)}`;
	if (row.state === "ended") return `Day ended at ${timeOf(row.ended_at)}`;
	return "Hasn't started the day";
});

const deals = (count) => `${count} ${count === 1 ? "deal" : "deals"}`;
const figures = computed(() => {
	const row = props.row;
	return [
		{
			label: "Won",
			value: row.won_value ? money(row.won_value) : row.won_count,
			sub: row.won_value ? deals(row.won_count) : "",
		},
		{
			label: "Open pipeline",
			value: row.open_value ? money(row.open_value) : row.open_count,
			sub: row.open_value ? deals(row.open_count) : "",
		},
		{ label: "Quotes", value: row.quotes },
		{ label: "Tasks done", value: row.tasks_done },
	];
});

const dealsLink = computed(() =>
	props.row.is_me
		? { name: "Pipeline" }
		: {
				name: "Pipeline",
				query: { reach: "team", owner: props.row.user, name: props.row.full_name },
		  }
);
</script>
