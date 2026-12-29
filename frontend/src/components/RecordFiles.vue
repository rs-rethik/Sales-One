<template>
	<p v-if="!files.length" class="px-4 py-4 text-base text-ink-gray-6">No files yet.</p>
	<a
		v-for="file in files"
		:key="file.name"
		:href="file.file_url"
		target="_blank"
		rel="noopener"
		class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
	>
		<LucidePaperclip class="size-5 shrink-0 text-ink-gray-5" />
		<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{ file.file_name }}</span>
		<span class="shrink-0 text-sm text-ink-gray-6">{{
			dayjs(file.creation).format("D MMM")
		}}</span>
	</a>
</template>

<script setup>
// The files of a deal or lead, as rows (Record.vue, RecordDesk.vue).
import dayjs from "dayjs";

defineProps({ files: { type: Array, required: true } });
</script>
