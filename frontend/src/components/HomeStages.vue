<template>
	<HomePanel title="Pipeline by stage" :link="{ label: 'Pipeline', open: () => emit('open') }">
		<ul v-if="rows.length" class="flex flex-col px-2 pb-2">
			<li v-for="row in rows" :key="row.key">
				<button
					type="button"
					class="flex w-full flex-col gap-1.5 rounded-field px-2 py-2 text-left transition-colors hover:bg-surface-gray-1"
					:title="`Show ${row.label || 'these'} deals`"
					@click="emit('open', row.key)"
				>
					<span class="flex w-full items-baseline gap-2 text-sm">
						<span class="min-w-0 flex-1 truncate font-medium text-ink-gray-9">{{
							row.label || "No stage"
						}}</span>
						<span class="shrink-0 tabular-nums text-ink-gray-6">{{ row.count }}</span>
						<span
							class="w-16 shrink-0 text-right font-semibold tabular-nums text-ink-gray-9"
							>{{ row.value ? money(row.value) : "–" }}</span
						>
					</span>
					<span
						class="h-1.5 w-full overflow-hidden rounded-pill bg-surface-gray-2"
						aria-hidden="true"
					>
						<span
							class="block h-full rounded-pill bg-brand"
							:style="{ width: `${share(row)}%` }"
						/>
					</span>
				</button>
			</li>
		</ul>
		<p v-else class="px-4 pb-4 text-base text-ink-gray-6">No open deals yet.</p>
	</HomePanel>
</template>

<script setup>
// Home's open deals by stage, with a bar for how many each has: not by value, as many
// deals have none yet. A stage opens its deals.
import { computed } from "vue";
import HomePanel from "@/components/HomePanel.vue";
import { money } from "@/utils/format";

const props = defineProps({ rows: { type: Array, required: true } });
const emit = defineEmits(["open"]);

const top = computed(() => Math.max(0, ...props.rows.map((row) => row.count)));
const share = (row) => (top.value ? Math.max(2, (100 * row.count) / top.value) : 0);
</script>
