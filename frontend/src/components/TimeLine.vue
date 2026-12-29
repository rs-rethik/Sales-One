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
				<!-- an email: its subject and how it went; View opens it beside the page -->
				<div v-if="item.email" class="flex items-start gap-3">
					<p class="min-w-0 flex-1 text-base text-ink-gray-9 [overflow-wrap:anywhere]">
						<span class="font-medium">{{ item.sent ? "Emailed:" : "Email:" }}</span>
						{{ item.title }}
						<StatusBadge :badge="item.status" class="ml-1 inline-block align-middle" />
					</p>
					<button
						type="button"
						class="tap flex shrink-0 items-center gap-1.5 rounded-control px-2 py-1 text-sm font-medium text-brand-ink hover:bg-surface-gray-2"
						:aria-label="`View email: ${item.title}`"
						@click="view(item)"
					>
						<LucideEye class="size-4" /> View
					</button>
				</div>
				<p v-else class="text-base text-ink-gray-9">
					<span class="font-medium">{{ label(item) }}</span> {{ item.title }}
				</p>
				<p
					v-if="item.text"
					class="whitespace-pre-line break-words text-sm text-ink-gray-7"
				>
					{{ item.text }}
				</p>
				<!-- what came with an email or comment -->
				<FileChips v-if="item.files?.length" :files="item.files" class="py-1" />
				<p class="text-sm text-ink-gray-5">
					{{ dayjs(item.time).format("D MMM, h:mm A")
					}}<template v-if="who(item)"> · {{ who(item) }}</template>
				</p>
			</div>
		</li>
	</ol>
	<EmailPanel v-model="reading" :record="record" :item="email" />
</template>

<script setup>
// What happened on a deal or lead, newest first (Record.vue, RecordDesk.vue).
import dayjs from "dayjs";
import { computed, ref } from "vue";
import EmailPanel from "@/components/EmailPanel.vue";
import FileChips from "@/components/FileChips.vue";
import StatusBadge from "@/components/StatusBadge.vue";

const props = defineProps({ record: { type: Object, required: true } });
const items = computed(() => props.record.timeline);

const reading = ref(false);
const email = ref(null);
function view(item) {
	email.value = item;
	reading.value = true;
}
// a received email has no user behind it: who wrote it
const who = (item) =>
	item.email ? item.with && `${item.sent ? "to" : "from"} ${item.with}` : item.by;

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
