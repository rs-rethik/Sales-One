<template>
	<header class="flex items-end gap-3">
		<div class="flex min-w-0 flex-1 flex-col gap-1">
			<button
				v-if="back"
				type="button"
				class="tap -ml-1 flex items-center gap-1 self-start rounded-control px-1 py-0.5 text-sm text-ink-gray-6 hover:text-ink-gray-9"
				@click="emit('back')"
			>
				<LucideChevronLeft class="size-4" /> {{ back }}
			</button>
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
			<h1
				class="font-bold leading-tight tracking-tight [text-wrap:balance]"
				:class="hero ? 'text-[1.75rem] text-title' : 'text-display text-ink-gray-9'"
			>
				{{ title }}
			</h1>
			<p v-if="subtitle" class="text-base text-ink-gray-6">{{ subtitle }}</p>
		</div>
		<div class="flex shrink-0 items-center gap-2">
			<slot name="actions" />
			<router-link
				v-if="create"
				:to="create.to"
				:aria-label="create.label"
				:title="create.label"
				class="grid size-11 shrink-0 place-items-center rounded-pill bg-brand text-white transition-transform hover:bg-surface-gray-9 active:scale-95"
			>
				<LucidePlus class="size-5" />
			</router-link>
		</div>
	</header>
</template>

<script setup>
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
