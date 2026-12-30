<template>
	<SectionCard title="Activity">
		<ol class="flex flex-col px-4 pt-1">
			<li v-for="(item, index) in items" :key="index" class="flex gap-3">
				<div class="flex flex-col items-center" aria-hidden="true">
					<span
						class="grid size-8 shrink-0 place-items-center rounded-full"
						:class="TONES[item.kind]"
					>
						<LucideCheck v-if="item.kind === 'approved'" class="size-4" />
						<LucideX v-else-if="item.kind === 'rejected'" class="size-4" />
						<LucideMessageSquare v-else-if="item.kind === 'comment'" class="size-4" />
						<LucideSparkle v-else-if="item.kind === 'created'" class="size-4" />
						<LucideArrowRight v-else class="size-4" />
					</span>
					<span v-if="index < items.length - 1" class="w-px flex-1 bg-outline-gray-2" />
				</div>
				<div class="flex min-w-0 flex-1 flex-col gap-0.5 pb-4 pt-1">
					<p class="text-base text-ink-gray-9">
						<span class="font-medium">{{ item.title }}</span>
						by {{ item.by
						}}<span v-if="item.role" class="text-ink-gray-6"> · {{ item.role }}</span>
					</p>
					<p
						v-if="item.text"
						class="self-start whitespace-pre-line rounded-control bg-surface-gray-2 px-3 py-2 text-sm text-ink-gray-8 [overflow-wrap:anywhere]"
					>
						{{ item.text }}
					</p>
					<p class="text-sm text-ink-gray-6">
						{{ dayjs(item.time).format("D MMM YYYY, h:mm A")
						}}<template v-if="item.state"> · then {{ item.state }}</template>
					</p>
				</div>
			</li>
		</ol>
		<button
			v-if="items.length < history.length"
			type="button"
			class="tap min-h-11 w-full border-t border-outline-gray-1 px-4 text-left text-sm font-medium text-brand-ink hover:bg-surface-gray-1"
			@click="all = true"
		>
			Show {{ history.length - items.length }} more
		</button>
	</SectionCard>
</template>

<script setup>
// Who approved, rejected or commented on a sales order, newest first (sales_one/order_flow.py).
import dayjs from "dayjs";
import { computed, ref } from "vue";
import SectionCard from "@/components/SectionCard.vue";

const props = defineProps({ history: { type: Array, required: true } });
const FIRST = 8;
const all = ref(false);
const items = computed(() => (all.value ? props.history : props.history.slice(0, FIRST)));
const TONES = {
	approved: "bg-surface-green-2 text-ink-green-7",
	rejected: "bg-surface-red-2 text-ink-red-7",
	comment: "bg-surface-gray-2 text-ink-gray-7",
	created: "bg-surface-gray-2 text-ink-gray-7",
	step: "bg-surface-blue-2 text-ink-blue-7",
};
</script>
