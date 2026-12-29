<template>
	<p v-if="!items.length" class="text-base text-ink-gray-6">Nothing has happened here yet.</p>
	<ol v-else class="flex flex-col">
		<li v-for="(item, index) in items" :key="index" class="flex gap-3">
			<div class="flex flex-col items-center">
				<span
					class="grid size-8 shrink-0 place-items-center rounded-full"
					:class="tone(item.kind)"
				>
					<LucidePhone v-if="item.kind === 'call'" class="size-4" />
					<LucideStickyNote v-else-if="item.kind === 'note'" class="size-4" />
					<LucideMail v-else-if="item.kind === 'email'" class="size-4" />
					<LucideMessageSquare v-else-if="item.kind === 'comment'" class="size-4" />
					<LucideCalendarClock v-else-if="item.kind === 'task'" class="size-4" />
					<LucideArrowRightLeft v-else-if="item.kind === 'stage'" class="size-4" />
					<LucideSparkle v-else class="size-4" />
				</span>
				<span v-if="index < items.length - 1" class="w-px flex-1 bg-outline-gray-2" />
			</div>
			<div class="flex min-w-0 flex-1 flex-col gap-0.5 pb-4">
				<p class="text-base text-ink-gray-9">
					<span class="font-medium">{{ label(item) }}</span> {{ item.title }}
				</p>
				<p
					v-if="item.text"
					class="whitespace-pre-line break-words text-sm text-ink-gray-7"
				>
					{{ item.text }}
				</p>
				<!-- what came with an email or comment -->
				<div v-if="item.files?.length" class="flex flex-wrap gap-1.5 py-1">
					<a
						v-for="file in item.files"
						:key="file.name"
						:href="file.url"
						target="_blank"
						rel="noopener"
						class="flex max-w-full items-center gap-1.5 rounded-control border border-outline-gray-2 px-2.5 py-1.5 text-sm text-ink-gray-8 hover:bg-surface-gray-1"
					>
						<LucidePaperclip class="size-4 shrink-0 text-ink-gray-5" />
						<span class="truncate">{{ file.file_name }}</span>
					</a>
				</div>
				<p class="text-sm text-ink-gray-5">
					{{ dayjs(item.time).format("D MMM, h:mm A")
					}}<template v-if="item.by"> · {{ item.by }}</template>
				</p>
			</div>
		</li>
	</ol>
</template>

<script setup>
import dayjs from "dayjs";

defineProps({ items: { type: Array, required: true } });

const LABELS = {
	stage: "Stage",
	task: "Task:",
	note: "Note:",
	email: "Email:",
	call: "",
	comment: "",
	created: "",
};
const label = (item) => LABELS[item.kind] ?? "";
const tone = (kind) =>
	({
		call: "bg-surface-green-2 text-ink-green-7",
		email: "bg-surface-blue-2 text-ink-blue-7",
		stage: "bg-surface-violet-2 text-ink-violet-7",
		task: "bg-surface-amber-2 text-ink-amber-8",
	}[kind] || "bg-surface-gray-2 text-ink-gray-7");
</script>
