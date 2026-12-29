<template>
	<!-- the one task to do next, with what it takes to do it -->
	<section
		class="flex gap-3 rounded-card bg-brand p-4 text-white shadow-sm"
		:class="wide ? 'flex-wrap items-end justify-between px-5' : 'flex-col'"
		aria-label="Up next"
	>
		<div class="flex items-center gap-2" :class="wide && 'w-full'">
			<p
				class="min-w-0 flex-1 truncate text-xs font-semibold uppercase tracking-[0.08em] text-white/80"
			>
				Up next · {{ when }}
			</p>
			<span
				class="shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold"
				:class="
					task.overdue ? 'bg-surface-red-2 text-ink-red-8' : 'bg-white/20 text-white'
				"
				>{{ task.overdue ? "Overdue" : "Follow-up" }}</span
			>
		</div>
		<button
			type="button"
			class="flex min-w-0 flex-col gap-1 text-left"
			:disabled="!task.reference_docname"
			@click="emit('open', task)"
		>
			<h2 class="text-lg font-semibold leading-snug [text-wrap:balance]">
				{{ task.title }}
			</h2>
			<p v-if="task.reference_docname" class="truncate text-sm text-white/80">
				{{ task.reference_title || task.reference_docname }} ·
				{{ task.reference_doctype === "CRM Deal" ? "Deal" : "Lead" }}
			</p>
		</button>
		<div
			:class="
				wide
					? 'up-next-wide flex shrink-0 gap-2'
					: ['grid gap-2', task.mobile_no ? 'grid-cols-3' : 'grid-cols-1']
			"
		>
			<template v-if="task.mobile_no">
				<a
					:href="`tel:${task.mobile_no}`"
					class="tap flex h-10 items-center justify-center gap-1.5 rounded-pill bg-white text-sm font-semibold text-brand"
					:aria-label="`Call ${task.reference_title || task.mobile_no}`"
				>
					<LucidePhone class="size-4" /> Call
				</a>
				<button
					v-if="boot.has_inbox"
					type="button"
					class="tap flex h-10 items-center justify-center gap-1.5 rounded-pill bg-white/15 text-sm font-semibold hover:bg-white/25"
					:aria-label="`WhatsApp ${task.reference_title || task.mobile_no}`"
					@click="emit('message', task)"
				>
					<LucideMessageCircle class="size-4" /> WhatsApp
				</button>
			</template>
			<button
				type="button"
				class="tap flex h-10 items-center justify-center gap-1.5 rounded-pill bg-white/15 px-2 text-sm font-semibold hover:bg-white/25 disabled:opacity-60"
				:class="task.mobile_no && !boot.has_inbox && 'col-span-2'"
				:disabled="busy"
				@click="emit('log', task)"
			>
				Log result
			</button>
		</div>
	</section>
</template>

<script setup>
import dayjs from "dayjs";
import { computed } from "vue";
import { boot } from "@/boot";
import { dueText } from "@/utils/format";

const props = defineProps({
	task: { type: Object, required: true },
	now: { type: Object, required: true },
	busy: { type: Boolean, default: false },
	// a laptop: the buttons beside the task, not across the whole card
	wide: { type: Boolean, default: false },
});
const emit = defineEmits(["open", "message", "log"]);

const when = computed(() =>
	props.task.overdue
		? dueText(props.task.due_date, props.now)
		: dayjs(props.task.due_date).format("h:mm A")
);
</script>

<style scoped>
.up-next-wide > * {
	@apply px-4;
}
</style>
