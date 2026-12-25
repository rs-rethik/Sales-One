<template>
	<Dropdown :options="options" placement="right">
		<Button
			variant="ghost"
			size="sm"
			class="tap"
			:aria-label="`Move ${title} to another day`"
			:loading="busy"
		>
			<template #prefix><LucideCalendarClock class="size-4" /></template>
			Move
		</Button>
	</Dropdown>
	<Dialog v-model="picking" :options="{ title: 'Move to which day?', size: 'sm' }">
		<template #body-content>
			<div class="flex flex-col gap-1.5">
				<label :for="inputId" class="text-sm font-medium text-ink-gray-7">Day</label>
				<input
					:id="inputId"
					v-model="picked"
					type="date"
					:min="today"
					class="h-10 rounded-control border-0 bg-surface-gray-2 px-3 text-base text-ink-gray-9 focus:ring-2 focus:ring-outline-gray-4"
				/>
			</div>
		</template>
		<template #actions>
			<Button
				variant="solid"
				size="lg"
				class="w-full"
				:disabled="!picked"
				@click="choose(picked)"
				>Move</Button
			>
		</template>
	</Dialog>
</template>

<script setup>
import { Button, Dialog, Dropdown } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref } from "vue";

const props = defineProps({
	task: { type: [String, Number], required: true },
	title: { type: String, default: "" },
	busy: { type: Boolean, default: false },
});
const emit = defineEmits(["move"]);

const today = dayjs().format("YYYY-MM-DD");
const inputId = `move-${props.task}`;
const picking = ref(false);
const picked = ref("");

function nextMonday() {
	const d = dayjs();
	return d.add((8 - d.day()) % 7 || 7, "day");
}

const options = computed(() => [
	{ label: "Tomorrow", onClick: () => choose(dayjs().add(1, "day")) },
	{ label: "In 2 days", onClick: () => choose(dayjs().add(2, "day")) },
	{
		label: `Next Monday (${nextMonday().format("D MMM")})`,
		onClick: () => choose(nextMonday()),
	},
	{ label: "Pick a day…", onClick: () => (picking.value = true) },
]);

function choose(day) {
	picking.value = false;
	emit("move", dayjs(day).format("YYYY-MM-DD"));
	picked.value = "";
}
</script>
