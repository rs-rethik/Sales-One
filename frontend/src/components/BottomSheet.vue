<template>
	<Teleport to="body">
		<Transition name="sheet">
			<div
				v-if="open"
				class="fixed inset-0 z-50 flex items-end justify-center bg-[rgb(11_20_26/0.45)] lg:items-center"
				@click.self="open = false"
				@keydown.esc="open = false"
			>
				<div
					ref="panel"
					role="dialog"
					aria-modal="true"
					:aria-label="title"
					tabindex="-1"
					class="sheet-panel safe-bottom flex max-h-[90dvh] w-full max-w-lg flex-col rounded-t-card bg-surface-base shadow-overlay outline-none lg:rounded-card"
				>
					<div class="flex justify-center pt-2.5 lg:hidden">
						<span class="h-1 w-10 rounded-full bg-surface-gray-4" />
					</div>
					<header class="flex shrink-0 items-start gap-3 px-5 pb-2 pt-3">
						<!-- e.g. the item's photo before its name -->
						<slot name="lead" />
						<div class="flex min-w-0 flex-1 flex-col gap-0.5">
							<h2 class="text-lg font-semibold text-ink-gray-9">{{ title }}</h2>
							<p v-if="subtitle" class="truncate text-sm text-ink-gray-6">
								{{ subtitle }}
							</p>
						</div>
						<button
							type="button"
							class="tap grid size-8 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2 active:bg-surface-gray-3"
							aria-label="Close"
							@click="open = false"
						>
							<LucideX class="size-4" />
						</button>
					</header>
					<!-- a long sheet scrolls inside; its own footer slot stays put -->
					<div class="min-h-0 flex-1 overflow-y-auto">
						<slot />
					</div>
					<slot name="footer" />
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { nextTick, ref, watch } from "vue";
import { useBackClose } from "@/utils/back";

const open = defineModel({ type: Boolean, default: false });
defineProps({
	title: { type: String, required: true },
	subtitle: { type: String, default: "" },
});
const panel = ref(null);
// the phone's Back closes the sheet, as in WhatsApp
useBackClose(open, () => (open.value = false));
watch(open, async (value) => {
	if (!value) return;
	await nextTick();
	panel.value?.focus();
});
</script>

<style scoped>
.sheet-enter-active,
.sheet-leave-active {
	transition: opacity var(--duration-base) var(--ease-standard);
}
.sheet-enter-active .sheet-panel,
.sheet-leave-active .sheet-panel {
	transition: transform var(--duration-slow) var(--ease-standard);
}
.sheet-enter-from,
.sheet-leave-to {
	opacity: 0;
}
.sheet-enter-from .sheet-panel,
.sheet-leave-to .sheet-panel {
	transform: translateY(24px);
}
</style>
