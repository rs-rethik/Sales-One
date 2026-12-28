<template>
	<article class="flex flex-col gap-2 border-t border-outline-gray-1 px-4 py-3 first:border-t-0">
		<p v-if="note.title" class="text-base font-medium text-ink-gray-9">{{ note.title }}</p>
		<p v-if="note.text" class="whitespace-pre-line break-words text-base text-ink-gray-9">
			{{ note.text }}
		</p>
		<VoicePlayer v-if="note.voice" :src="voiceUrl(note.name)" :seconds="note.voice" />
		<div class="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-ink-gray-6">
			<slot />
			<span>
				{{ dayjs(note.time).format("D MMM, h:mm A")
				}}<template v-if="showBy"> · {{ note.by }}</template>
			</span>
		</div>
	</article>
</template>

<script setup>
import dayjs from "dayjs";
import VoicePlayer from "@/components/VoicePlayer.vue";
import { voiceUrl } from "@/utils/notes";

// one note: its text, its recording, and in the slot what it is about
defineProps({
	note: { type: Object, required: true },
	showBy: { type: Boolean, default: false },
});
</script>
