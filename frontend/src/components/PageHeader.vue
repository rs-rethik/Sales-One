<template>
	<header
		class="flex gap-3"
		:class="$slots.tools ? 'flex-wrap items-center gap-y-2.5' : 'items-end'"
	>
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
			<div
				class="flex flex-wrap gap-x-3 gap-y-1.5"
				:class="$slots.tools ? 'items-baseline' : 'items-center'"
			>
				<h1
					class="font-bold leading-tight tracking-tight [text-wrap:balance]"
					:class="hero ? 'text-[1.75rem] text-title' : 'text-display text-ink-gray-9'"
				>
					{{ title }}
				</h1>
				<slot name="badge" />
				<p v-if="subtitle && $slots.tools" class="text-sm tabular-nums text-ink-gray-6">
					{{ subtitle }}
				</p>
			</div>
			<p v-if="subtitle && !$slots.tools" class="text-base text-ink-gray-6">
				{{ subtitle }}
			</p>
		</div>
		<div class="flex shrink-0 items-center gap-2.5">
			<slot name="tools" />
			<slot name="actions" />
			<router-link
				v-if="create"
				:to="create.to"
				:aria-label="create.label"
				:title="create.label"
				class="flex h-11 shrink-0 items-center justify-center gap-1.5 rounded-pill text-sm font-semibold transition active:scale-95 max-md:w-11 md:h-10 md:pl-3 md:pr-4"
				:class="
					$slots.tools
						? 'border border-brand bg-surface-base text-brand-ink hover:bg-brand-soft'
						: 'bg-brand text-white hover:bg-surface-gray-9'
				"
			>
				<LucidePlus class="size-5 md:size-4" />
				<span class="max-md:hidden">{{ create.label }}</span>
			</router-link>
		</div>
	</header>
</template>

<script setup>
import BackButton from "@/components/BackButton.vue";

// A page's title block. A list's has its search and views beside the title (#tools), and its ＋ in outline:
// the top bar already has the one green button. At the head of a main page (hero) the title is green, as the Chat tab's "Inbox".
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
