<template>
	<button
		ref="field"
		v-bind="$attrs"
		:id="id"
		type="button"
		class="field flex items-center gap-2 text-left"
		aria-haspopup="dialog"
		:aria-expanded="open"
		:aria-label="`${label}: ${text || placeholder}`"
		@click="open = !open"
	>
		<LucideCalendar class="size-4 shrink-0 text-ink-gray-5" aria-hidden="true" />
		<span
			class="date-text min-w-0 flex-1 truncate tabular-nums"
			:class="text ? 'text-ink-gray-9' : 'text-ink-gray-5'"
		>
			<template v-if="day"
				><span class="weekday">{{ dayjs(day).format("ddd") }}, </span
				>{{ dayjs(day).format("D MMM YYYY") }}</template
			>
			<template v-else>{{ placeholder }}</template>
		</span>
	</button>

	<SelectMenu
		v-if="open && isRoomy"
		:anchor="field"
		:size="{ width: 300, height: 356 }"
		role="dialog"
		:aria-label="label"
		@close="open = false"
	>
		<DateCalendar v-bind="calendar" @pick="pick" />
	</SelectMenu>
	<BottomSheet v-else-if="!isRoomy" v-model="open" :title="label">
		<DateCalendar v-bind="calendar" large @pick="pick" />
	</BottomSheet>
</template>

<script setup>
// A date in the app's own look: "Wed, 30 Dec 2026". It opens a calendar under the field on a tablet or
// laptop, and in a sheet on a phone. v-model: "YYYY-MM-DD", or "" when there is none.
import dayjs from "dayjs";
import { computed, ref } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import DateCalendar from "@/components/DateCalendar.vue";
import SelectMenu from "@/components/SelectMenu.vue";
import { isRoomy } from "@/desktop";

defineOptions({ inheritAttrs: false });

const model = defineModel({ type: String, default: "" });
const props = defineProps({
	id: { type: String, default: undefined },
	// the sheet's title, and the field's name for a screen reader
	label: { type: String, default: "Date" },
	placeholder: { type: String, default: "Pick a date" },
	min: { type: String, default: "" },
	max: { type: String, default: "" },
	// the date may be left out: the calendar can clear it
	clearable: { type: Boolean, default: false },
});

const open = ref(false);
const field = ref(null);
const day = computed(() => (model.value ? dayjs(model.value).format("YYYY-MM-DD") : ""));
const text = computed(() => (day.value ? dayjs(day.value).format("ddd, D MMM YYYY") : ""));
const calendar = computed(() => ({
	value: day.value,
	min: props.min,
	max: props.max,
	clearable: props.clearable,
}));

function pick(value) {
	model.value = value;
	open.value = false;
	if (isRoomy.value) field.value?.focus();
}
</script>

<style scoped>
/* a narrow field drops the weekday, so the year is never cut */
.date-text {
	container-type: inline-size;
}
@container (max-width: 8.5rem) {
	.weekday {
		display: none;
	}
}
</style>
