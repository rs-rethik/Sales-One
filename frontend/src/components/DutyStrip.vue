<template>
	<!-- on duty -->
	<section
		v-if="attendance.state === 'on_duty'"
		class="flex items-center gap-3 rounded-card border border-outline-gray-1 bg-surface-base py-2.5 pl-3.5 pr-2"
	>
		<span class="relative flex size-2.5 shrink-0">
			<span
				class="absolute inline-flex size-full animate-ping rounded-full bg-surface-green-3 opacity-70 motion-reduce:hidden"
			/>
			<span class="relative inline-flex size-2.5 rounded-full bg-surface-green-6" />
		</span>
		<div class="flex min-w-0 flex-1 flex-col">
			<p class="truncate text-sm font-medium text-ink-gray-9">
				On duty since {{ timeOf(attendance.since) }}
			</p>
			<p class="truncate text-sm text-ink-gray-6">{{ details }}</p>
		</div>
		<Button variant="subtle" size="md" class="tap" @click="endOpen = true">
			<template #prefix><LucideLogOut class="size-4" /></template>
			End day
		</Button>
		<EndDayDialog v-model="endOpen" />
	</section>

	<!-- day ended -->
	<section
		v-else
		class="flex items-center gap-3 rounded-card border border-outline-gray-1 bg-surface-base px-3.5 py-2.5"
	>
		<LucideMoon class="size-4 shrink-0 text-ink-gray-6" />
		<p class="text-sm text-ink-gray-8">
			Day ended at {{ timeOf(attendance.ended_at) }}. Thanks for today.
		</p>
	</section>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import EndDayDialog from "@/components/EndDayDialog.vue";
import { attendance } from "@/attendance";
import { durationSince, timeOf } from "@/utils/format";

const props = defineProps({ now: { type: Object, required: true } });
const endOpen = ref(false);

const details = computed(() => durationSince(attendance.since, props.now));
</script>
