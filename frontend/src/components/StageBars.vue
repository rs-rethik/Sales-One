<template>
	<section class="panel flex flex-col gap-1 p-2" aria-label="Open deals by stage">
		<button
			v-for="{ column, index } in filled"
			:key="column.stage"
			type="button"
			class="grid grid-cols-[minmax(0,8rem)_1fr_4.5rem] items-center gap-3 rounded-field px-2.5 py-2 text-left transition-colors hover:bg-surface-gray-1 active:bg-surface-gray-2"
			@click="emit('select', index)"
		>
			<span class="flex min-w-0 flex-col">
				<span class="truncate text-base font-medium text-ink-gray-9">{{
					column.stage
				}}</span>
				<span class="text-sm text-ink-gray-6"
					>{{ column.count }} {{ column.count === 1 ? "deal" : "deals" }}</span
				>
			</span>
			<span class="h-2 overflow-hidden rounded-pill bg-surface-gray-2" aria-hidden="true">
				<span
					class="block h-full rounded-pill bg-brand transition-[width] duration-slow"
					:style="{ width: `${share(column)}%` }"
				/>
			</span>
			<span class="text-right text-base font-medium tabular-nums text-ink-gray-8">{{
				column.value ? money(column.value) : "—"
			}}</span>
		</button>
	</section>
</template>

<script setup>
// Open deals by stage: how much sits in each, as a bar against the fullest stage. Empty stages are left
// out here (the board still shows them). A row opens its column on the board.
import { computed } from "vue";
import { money } from "@/utils/format";

const props = defineProps({ columns: { type: Array, required: true } });
const emit = defineEmits(["select"]);

const filled = computed(() =>
	props.columns.map((column, index) => ({ column, index })).filter(({ column }) => column.count)
);
const top = computed(() => Math.max(...props.columns.map((c) => c.value || 0), 0));
const share = (column) =>
	top.value ? Math.max((100 * (column.value || 0)) / top.value, column.value ? 4 : 0) : 0;
</script>
