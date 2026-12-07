<template>
	<router-link
		:to="{ name: 'ChatThread', params: { name: row.name } }"
		class="flex items-center gap-3 px-4 py-2.5 transition-colors hover:bg-wa-chip"
		:class="active && 'bg-wa-chip'"
		:aria-current="active ? 'page' : undefined"
	>
		<span class="relative shrink-0">
			<span
				class="grid size-[3.125rem] place-items-center rounded-full bg-wa-chip text-base font-semibold text-wa-icon"
				aria-hidden="true"
				>{{ initials(row.title) }}</span
			>
			<span
				class="absolute -bottom-0.5 -right-0.5 grid size-5 place-items-center rounded-full text-white ring-2 ring-[color:var(--wa-panel)]"
				:class="channel.badge"
				:title="channel.label"
			>
				<LucideUsers v-if="row.is_group" class="size-2.5" />
				<LucideMessageCircle v-else class="size-2.5" />
			</span>
		</span>
		<span class="flex min-w-0 flex-1 flex-col gap-0.5">
			<span class="flex items-baseline gap-2">
				<span class="min-w-0 flex-1 truncate text-[17px] font-medium text-wa-text">{{
					row.title
				}}</span>
				<span
					class="shrink-0 text-xs tabular-nums"
					:class="row.unread ? 'font-medium text-wa-green' : 'text-wa-muted'"
					>{{ chatTime(row.last_message_at) }}</span
				>
			</span>
			<span class="flex items-center gap-2">
				<span class="min-w-0 flex-1 truncate text-[15px] text-wa-muted">{{
					previewText(row)
				}}</span>
				<span
					v-if="row.unread"
					class="grid h-5 min-w-5 shrink-0 place-items-center rounded-full bg-wa-green px-1.5 text-xs font-semibold tabular-nums text-white"
					:aria-label="`${row.unread_count || 1} unread`"
					>{{ unreadText }}</span
				>
			</span>
			<span v-if="tag || row.number_label" class="flex min-w-0 items-center gap-1.5">
				<span
					v-if="tag"
					class="shrink-0 rounded-full bg-wa-pill px-2 text-xs font-medium leading-5 text-wa-pill-ink"
					>{{ tag }}</span
				>
				<span class="truncate text-xs text-wa-muted">{{ row.number_label }}</span>
			</span>
		</span>
	</router-link>
</template>

<script setup>
// One chat in the Chat list, laid out like a WhatsApp chat row: who, the last message, the time and
// the unread count; under them the AI's tag and the number it came in on.
import { computed } from "vue";
import { CHANNELS, chatTime, previewText, tagLabel } from "@/utils/chat";
import { initials } from "@/utils/format";

const props = defineProps({
	row: { type: Object, required: true },
	active: { type: Boolean, default: false },
});

const channel = CHANNELS.whatsapp;
const tag = computed(() => tagLabel(props.row.ai_tag));
const unreadText = computed(() => {
	const count = props.row.unread_count || 1;
	return count > 99 ? "99+" : count;
});
</script>
