<template>
	<!-- a phone's pipeline: the stages one under another, scrolled up and down, not sideways -->
	<div class="flex flex-col gap-5">
		<section
			v-for="column in shown"
			:key="column.stage"
			class="flex flex-col gap-2"
			:aria-label="`${column.stage}, ${column.count}`"
		>
			<header class="flex items-baseline gap-2 px-1">
				<h2 class="text-base font-semibold text-ink-gray-9">{{ column.stage }}</h2>
				<span class="text-sm tabular-nums text-ink-gray-5">{{ column.count }}</span>
				<span v-if="column.value" class="ml-auto text-sm tabular-nums text-ink-gray-6">{{
					money(column.value)
				}}</span>
			</header>
			<BoardCard
				v-for="row in column.rows"
				:key="row.name"
				:row="row"
				:badge="cardBadge(row, days)"
				:show-owner="showOwner"
				@click="emit('open', row)"
			/>
			<p v-if="!column.rows.length" class="px-1 text-sm text-ink-gray-5">
				No {{ noun }} here.
			</p>
			<ShowMore :column="column" @more="emit('more', column)" />
		</section>
		<p v-if="!shown.length" class="panel px-4 py-4 text-base text-ink-gray-6">
			No {{ state }} {{ noun }}{{ searching ? " match" : "" }}.
		</p>
	</div>
</template>

<script setup>
// The Pipeline on a phone: every stage with its deals or leads (or one stage, from the filter), one
// under another. A card opens its quick look; the stage changes from the record's status chip.
import { computed } from "vue";
import BoardCard from "@/components/BoardCard.vue";
import ShowMore from "@/components/ShowMore.vue";
import { cardBadge, money } from "@/utils/format";

const props = defineProps({
	columns: { type: Array, required: true },
	// one stage only; empty: every stage that has something in it
	stage: { type: String, default: "" },
	days: { type: Number, default: 0 },
	showOwner: { type: Boolean, default: false },
	noun: { type: String, default: "deals" },
	// which of them the list holds: open, converted or lost
	state: { type: String, default: "open" },
	searching: { type: Boolean, default: false },
});
const emit = defineEmits(["open", "more"]);

const shown = computed(() =>
	props.stage
		? props.columns.filter((column) => column.stage === props.stage)
		: props.columns.filter((column) => column.rows.length)
);
</script>
