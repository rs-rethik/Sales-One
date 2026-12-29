<template>
	<!-- the calendar of a date field (DateField.vue): a month, or the year's months to jump further -->
	<div class="flex flex-col gap-2 p-3" :class="large && 'mx-auto w-full max-w-sm px-5 pb-5'">
		<div class="flex items-center gap-1">
			<button
				type="button"
				class="min-w-0 flex-1 rounded-control px-2 py-1.5 text-left text-base font-semibold text-ink-gray-9 hover:bg-surface-gray-2"
				:aria-label="`${heading}. ${
					months ? 'Back to the days' : 'Pick another month or year'
				}`"
				@click="months = !months"
			>
				<span aria-live="polite">{{ heading }}</span>
				<LucideChevronDown
					class="mb-0.5 ml-1 inline size-4 text-ink-gray-5 transition-transform"
					:class="months && 'rotate-180'"
				/>
			</button>
			<button
				v-for="step in [-1, 1]"
				:key="step"
				type="button"
				:class="ARROW"
				:disabled="!canTurn(step)"
				:aria-label="`${step < 0 ? 'Previous' : 'Next'} ${months ? 'year' : 'month'}`"
				@click="turn(step)"
			>
				<LucideChevronLeft v-if="step < 0" class="size-4" />
				<LucideChevronRight v-else class="size-4" />
			</button>
		</div>

		<div v-if="months" class="grid grid-cols-3 gap-1.5">
			<button
				v-for="month in yearMonths"
				:key="month.key"
				type="button"
				class="rounded-field text-sm font-medium transition-colors disabled:text-ink-gray-4"
				:class="[
					large ? 'h-12' : 'h-10',
					month.picked
						? 'bg-brand text-white'
						: 'text-ink-gray-8 enabled:hover:bg-surface-gray-2',
				]"
				:disabled="month.off"
				@click="openMonth(month.first)"
			>
				{{ month.label }}
			</button>
		</div>

		<div v-else ref="grid" role="grid" :aria-label="heading" @keydown="onKey">
			<div role="row" class="grid grid-cols-7 pb-1">
				<span
					v-for="name in WEEKDAYS"
					:key="name"
					role="columnheader"
					:aria-label="name"
					class="text-center text-xs font-medium text-ink-gray-5"
					>{{ name.slice(0, 2) }}</span
				>
			</div>
			<div v-for="(week, index) in weeks" :key="index" role="row" class="grid grid-cols-7">
				<span
					v-for="day in week"
					:key="day.key"
					role="gridcell"
					:aria-selected="day.picked"
					class="grid place-items-center py-px"
				>
					<button
						type="button"
						:data-day="day.key"
						:tabindex="day.key === cursor ? 0 : -1"
						class="grid place-items-center rounded-full text-sm tabular-nums transition-colors disabled:text-ink-gray-4"
						:class="[
							large ? 'size-11' : 'size-9',
							day.picked
								? 'bg-brand font-semibold text-white'
								: day.today
								? 'font-semibold text-brand-ink ring-1 ring-inset ring-[color:var(--brand)] enabled:hover:bg-brand-soft'
								: day.other
								? 'text-ink-gray-5 enabled:hover:bg-surface-gray-2'
								: 'text-ink-gray-9 enabled:hover:bg-surface-gray-2',
						]"
						:disabled="day.off"
						:aria-label="day.label"
						:aria-current="day.today ? 'date' : undefined"
						@click="emit('pick', day.key)"
					>
						{{ day.number }}
					</button>
				</span>
			</div>
		</div>

		<div
			v-if="!isOff(today) || clearable"
			class="flex items-center justify-between border-t border-outline-gray-1 pt-2"
		>
			<button
				v-if="!isOff(today)"
				type="button"
				class="rounded-control px-2 py-1 text-sm font-semibold text-brand-ink hover:bg-brand-soft"
				@click="emit('pick', today)"
			>
				Today
			</button>
			<button
				v-if="clearable && value"
				type="button"
				class="ml-auto rounded-control px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2"
				@click="emit('pick', '')"
			>
				Clear
			</button>
		</div>
	</div>
</template>

<script setup>
// The arrow keys move by a day or a week, Page Up and Page Down by a month, Enter picks. Dates are
// "YYYY-MM-DD"; those before `min` or after `max` can't be picked.
import dayjs from "dayjs";
import { computed, nextTick, onMounted, ref } from "vue";

const props = defineProps({
	value: { type: String, default: "" },
	min: { type: String, default: "" },
	max: { type: String, default: "" },
	clearable: { type: Boolean, default: false },
	// bigger days for a finger
	large: { type: Boolean, default: false },
});
const emit = defineEmits(["pick"]);

const KEY = "YYYY-MM-DD";
const ARROW =
	"grid size-8 place-items-center rounded-full text-ink-gray-7 enabled:hover:bg-surface-gray-2 disabled:opacity-30";
const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const today = dayjs().format(KEY);
// text in this order compares as dates do
const isOff = (key) => Boolean((props.min && key < props.min) || (props.max && key > props.max));
const within = (key) =>
	props.min && key < props.min ? props.min : props.max && key > props.max ? props.max : key;

// the day the keyboard is on; the month shown is its month. A date that can't be picked any more (a
// closing date already past) opens on the nearest one that can.
const cursor = ref(within(props.value || today));
const shown = computed(() => dayjs(cursor.value).startOf("month"));
const months = ref(false);
const grid = ref(null);
const heading = computed(() => shown.value.format(months.value ? "YYYY" : "MMMM YYYY"));

const weeks = computed(() => {
	const first = shown.value.startOf("week");
	return Array.from({ length: 6 }, (_, week) =>
		Array.from({ length: 7 }, (_, weekday) => {
			const day = first.add(week * 7 + weekday, "day");
			const key = day.format(KEY);
			return {
				key,
				number: day.date(),
				label: day.format("dddd, D MMMM YYYY"),
				today: key === today,
				picked: key === props.value,
				other: day.month() !== shown.value.month(),
				off: isOff(key),
			};
		})
	);
});
const yearMonths = computed(() =>
	Array.from({ length: 12 }, (_, month) => {
		const first = shown.value.month(month);
		return {
			first,
			key: month,
			label: first.format("MMM"),
			picked: Boolean(props.value) && first.isSame(props.value, "month"),
			off: !reaches(first, "month"),
		};
	})
);

// whether a month or year has a day that can be picked
function reaches(date, unit) {
	const start = date.startOf(unit).format(KEY);
	const end = date.endOf(unit).format(KEY);
	return !(props.min && end < props.min) && !(props.max && start > props.max);
}
const unit = computed(() => (months.value ? "year" : "month"));
const canTurn = (step) => reaches(shown.value.add(step, unit.value), unit.value);
function turn(step) {
	cursor.value = within(shown.value.add(step, unit.value).format(KEY));
}
function openMonth(first) {
	cursor.value = within(first.format(KEY));
	months.value = false;
	focusDay();
}

const MOVES = {
	ArrowLeft: [-1, "day"],
	ArrowRight: [1, "day"],
	ArrowUp: [-7, "day"],
	ArrowDown: [7, "day"],
	PageUp: [-1, "month"],
	PageDown: [1, "month"],
};
function onKey(event) {
	const move = MOVES[event.key];
	if (!move) return;
	event.preventDefault();
	cursor.value = within(
		dayjs(cursor.value)
			.add(...move)
			.format(KEY)
	);
	focusDay();
}
async function focusDay() {
	await nextTick();
	grid.value?.querySelector(`[data-day="${cursor.value}"]`)?.focus({ preventScroll: true });
}
onMounted(focusDay);
</script>
