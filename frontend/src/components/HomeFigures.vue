<template>
	<section class="flex flex-col gap-2.5" :aria-label="heading || 'Your numbers'">
		<div v-if="heading" class="flex items-baseline gap-2">
			<h2 class="min-w-0 flex-1 text-base font-semibold text-ink-gray-9">{{ heading }}</h2>
			<router-link
				:to="{ name: 'Team' }"
				class="tap shrink-0 text-sm font-semibold text-brand-ink hover:underline"
				>Team</router-link
			>
		</div>
		<StatTiles :tiles="tiles" :columns="3" white @select="open" />
	</section>
</template>

<script setup>
// Home's three numbers: open leads, overdue follow-ups and tasks due today. A manager gets the whole
// team's, under a heading that says so, as the lists below them stay the manager's own.
import { computed } from "vue";
import { useRouter } from "vue-router";
import StatTiles from "@/components/StatTiles.vue";

const props = defineProps({ figures: { type: Object, required: true } });
const emit = defineEmits(["tasks"]);
const router = useRouter();

const HEADINGS = { all: "Whole team", team: "My team" };
const heading = computed(() => HEADINGS[props.figures.reach] || "");
// 0 stays a number: the tile dims it
const shown = (count) => (count ? count.toLocaleString("en-IN") : 0);
const tiles = computed(() => [
	{ key: "leads", label: "Open leads", value: shown(props.figures.leads) },
	{
		key: "follow_ups",
		label: "Overdue follow-ups",
		value: shown(props.figures.follow_ups),
		alert: true,
	},
	{ key: "tasks", label: "Tasks today", value: shown(props.figures.tasks) },
]);

// the leads have their list in Pipeline; the user's tasks are below, and a team's are on Team
function open(key) {
	if (key === "leads") {
		const reach = heading.value ? "team" : undefined;
		router.push({ name: "Pipeline", query: { view: "leads", reach } });
	} else if (heading.value) {
		router.push({ name: "Team" });
	} else {
		emit("tasks");
	}
}
</script>
