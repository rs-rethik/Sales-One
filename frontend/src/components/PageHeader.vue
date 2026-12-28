<template>
	<header class="flex items-end gap-3">
		<div class="flex min-w-0 flex-1 flex-col gap-1">
			<BackButton v-if="back" :label="back" class="mb-1.5" @click="emit('back')" />
			<p
				v-if="overline"
				:class="
					plainOverline
						? 'text-sm text-ink-gray-6'
						: 'text-xs font-semibold uppercase tracking-[0.08em] text-ink-gray-5'
				"
			>
				{{ overline }}
			</p>
			<div class="flex flex-wrap items-center gap-x-3 gap-y-1.5">
				<h1
					class="font-bold leading-tight tracking-tight [text-wrap:balance]"
					:class="hero ? 'text-[1.75rem] text-title' : 'text-display text-ink-gray-9'"
				>
					{{ title }}
				</h1>
				<slot name="badge" />
			</div>
			<p v-if="subtitle" class="text-base text-ink-gray-6">{{ subtitle }}</p>
		</div>
		<div class="flex shrink-0 items-center gap-2">
			<slot name="actions" />
			<router-link
				v-if="create"
				:to="create.to"
				:aria-label="create.label"
				:title="create.label"
				class="flex h-11 shrink-0 items-center justify-center gap-1.5 rounded-pill bg-brand text-sm font-semibold text-white transition-transform hover:bg-surface-gray-9 active:scale-95 max-md:w-11 md:h-10 md:pl-3 md:pr-4"
			>
				<LucidePlus class="size-5 md:size-4" />
				<span class="max-md:hidden">{{ create.label }}</span>
			</router-link>
		</div>
	</header>
</template>

<script setup>
import BackButton from "@/components/BackButton.vue";

// A page's title block. At the head of a main page (hero) the title is green, as the Chat tab's "Inbox".
defineProps({
	title: { type: String, required: true },
	subtitle: { type: String, default: "" },
	overline: { type: String, default: "" },
	// a status line ("Updated 2 min ago") rather than a label: normal case
	plainOverline: { type: Boolean, default: false },
	// the page's own ＋: { to, label }, e.g. a new lead on Pipeline
	create: { type: Object, default: null },
	back: { type: String, default: "" },
	hero: { type: Boolean, default: false },
});
const emit = defineEmits(["back"]);
</script>
