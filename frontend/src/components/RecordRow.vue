<template>
	<button
		type="button"
		class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-3 text-left transition-colors first-of-type:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
		@click="emit('open')"
	>
		<InitialsAvatar :name="row.title" />
		<span class="flex min-w-0 flex-1 flex-col">
			<span class="truncate text-base font-medium text-ink-gray-9">{{ row.title }}</span>
			<span class="truncate text-sm text-ink-gray-6">{{ sub }}</span>
			<slot name="meta" />
		</span>
		<StatusBadge :badge="badge" />
		<slot name="figure" />
		<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
	</button>
</template>

<script setup>
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import StatusBadge from "@/components/StatusBadge.vue";

defineProps({
	row: { type: Object, required: true },
	sub: { type: String, default: "" },
	badge: { type: Object, default: null },
});
const emit = defineEmits(["open"]);
</script>
