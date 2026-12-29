<template>
	<div class="flex flex-wrap gap-1.5">
		<a
			v-for="file in files"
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
</template>

<script setup>
// What came with an email or comment (TimeLine.vue, EmailPanel.vue).
defineProps({ files: { type: Array, required: true } });
</script>
