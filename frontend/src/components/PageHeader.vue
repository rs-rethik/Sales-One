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
				class="text-xs font-semibold uppercase tracking-[0.08em] text-ink-gray-5"
			>
				{{ overline }}
			</p>
			<h1
				class="font-bold leading-tight tracking-tight text-ink-gray-9 [text-wrap:balance]"
				:class="onBlue ? 'text-[1.875rem]' : 'text-display'"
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
				class="grid size-11 shrink-0 place-items-center rounded-pill transition-transform active:scale-95"
				:class="
					onBlue
						? 'bg-[oklch(100%_0_0)] text-[color:var(--chrome)] shadow-raised'
						: 'bg-brand text-white hover:bg-surface-gray-9'
				"
			>
				<LucidePlus class="size-5" />
			</router-link>
		</div>
	</header>
</template>

<script setup>
// A page's title block. On the blue band (onBlue) the title is larger and the ＋ turns white.
defineProps({
	title: { type: String, required: true },
	subtitle: { type: String, default: "" },
	overline: { type: String, default: "" },
	// the page's own ＋: { to, label }, e.g. a new lead on Pipeline
	create: { type: Object, default: null },
	back: { type: String, default: "" },
	onBlue: { type: Boolean, default: false },
});
const emit = defineEmits(["back"]);
</script>
