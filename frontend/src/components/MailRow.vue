<template>
	<RouterLink
		:to="{ name: 'MailThread', params: { thread: row.thread } }"
		class="flex gap-3 px-4 py-2.5 transition-colors hover:bg-wa-chip"
		:class="active && 'bg-wa-chip'"
		:aria-current="active ? 'page' : undefined"
		:aria-label="`Email. ${unread ? 'Unread. ' : ''}${peopleText(row)}: ${row.subject}`"
	>
		<MailAvatar :name="lead" badge class="mt-0.5 !size-[3.125rem]" />
		<span class="flex min-w-0 flex-1 flex-col gap-0.5">
			<span class="flex items-baseline gap-2">
				<span
					class="min-w-0 flex-1 truncate text-[17px] text-gm-text"
					:class="unread ? 'font-bold' : 'font-normal'"
					>{{ peopleText(row) }}</span
				>
				<span
					class="shrink-0 text-xs tabular-nums"
					:class="unread ? 'font-bold text-gm-text' : 'text-gm-muted'"
					>{{ mailDate(row.last_at) }}</span
				>
			</span>
			<span
				class="truncate text-sm text-gm-text"
				:class="unread ? 'font-bold' : 'font-normal'"
				>{{ row.subject }}</span
			>
			<span class="flex items-center gap-2">
				<span class="min-w-0 flex-1 truncate text-sm text-gm-muted">{{
					row.preview
				}}</span>
				<LucidePaperclip
					v-if="row.has_attachment"
					class="size-4 shrink-0 text-gm-muted"
					aria-label="Has attachments"
				/>
			</span>
		</span>
	</RouterLink>
</template>

<script setup>
// One email thread in the Chat tab's list: who wrote, the subject, the last mail's first line;
// unread in bold. It carries the Gmail logo, as chats carry WhatsApp's.
import { computed } from "vue";
import MailAvatar from "@/components/MailAvatar.vue";
import { mailDate, peopleText, personName } from "@/utils/mail";

const props = defineProps({
	row: { type: Object, required: true },
	active: { type: Boolean, default: false },
});

const unread = computed(() => Number(props.row.unread) > 0);
// the picture is the first person in the thread who isn't us
const lead = computed(() => personName((props.row.people || []).find((p) => p !== "me") || "me"));
</script>
