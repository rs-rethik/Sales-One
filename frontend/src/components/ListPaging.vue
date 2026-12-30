<template>
	<footer
		class="flex min-h-12 flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2 text-sm text-ink-gray-6"
	>
		<div
			v-if="size && count > PAGE_SIZES[0]"
			class="flex overflow-hidden rounded-control border border-outline-gray-2 bg-surface-base"
			role="group"
			aria-label="Rows at a time"
		>
			<button
				v-for="option in PAGE_SIZES"
				:key="option"
				type="button"
				class="min-h-8 border-l border-outline-gray-2 px-2.5 tabular-nums transition-colors first:border-l-0 max-md:min-h-10 max-md:px-3"
				:class="
					option === size
						? 'bg-brand-soft font-semibold text-brand-ink'
						: 'text-ink-gray-7 hover:bg-surface-gray-2'
				"
				:aria-pressed="option === size"
				@click="emit('size', option)"
			>
				{{ option }}
			</button>
		</div>
		<span class="tabular-nums">Showing {{ text }} {{ noun }}</span>
		<span class="ml-auto flex flex-wrap items-center gap-x-4 gap-y-2 max-md:w-full">
			<span v-if="total" class="flex items-baseline gap-2.5">
				{{ total.label }}
				<strong class="text-base font-bold tabular-nums text-ink-gray-9">{{
					total.text
				}}</strong>
			</span>
			<button
				v-if="shown < count"
				type="button"
				class="min-h-8 rounded-control border border-outline-gray-2 bg-surface-base px-3 font-semibold text-brand-ink hover:bg-surface-gray-2 disabled:opacity-60 max-md:min-h-11 max-md:w-full"
				:disabled="busy"
				@click="emit('more')"
			>
				{{ busy ? "Loading…" : "Load more" }}
			</button>
		</span>
	</footer>
</template>

<script setup>
// Under a list, as in Frappe: how many rows at a time, how many are shown, and Load more.
import { computed } from "vue";
import { PAGE_SIZES } from "@/utils/listPages";

const props = defineProps({
	shown: { type: Number, required: true },
	count: { type: Number, required: true },
	noun: { type: String, required: true },
	// the rows at a time; 0 for a list that always comes whole
	size: { type: Number, default: 0 },
	// the whole list's sum: { label, text }
	total: { type: Object, default: null },
	busy: { type: Boolean, default: false },
});
const emit = defineEmits(["size", "more"]);

const number = (value) => value.toLocaleString("en-IN");
const text = computed(() =>
	props.shown < props.count
		? `${number(props.shown)} of ${number(props.count)}`
		: number(props.shown)
);
</script>
