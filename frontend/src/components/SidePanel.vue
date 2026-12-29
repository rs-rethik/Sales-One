<template>
	<Teleport to="body">
		<Transition name="side">
			<div
				v-if="open"
				class="fixed inset-0 z-50 flex justify-end bg-[rgb(11_20_26/0.45)]"
				@click.self="open = false"
				@keydown.esc="open = false"
			>
				<div
					ref="panel"
					role="dialog"
					aria-modal="true"
					:aria-label="title"
					tabindex="-1"
					class="reading-panel safe-bottom flex h-dvh w-full flex-col bg-surface-base shadow-overlay outline-none md:max-w-2xl"
				>
					<header
						class="flex shrink-0 items-start gap-3 border-b border-outline-gray-1 px-5 py-4"
					>
						<div class="flex min-w-0 flex-1 flex-col items-start gap-1.5">
							<h2
								class="text-lg font-semibold text-ink-gray-9 [overflow-wrap:anywhere]"
							>
								{{ title }}
							</h2>
							<slot name="badge" />
						</div>
						<button
							type="button"
							class="tap grid size-9 shrink-0 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2 active:bg-surface-gray-3"
							aria-label="Close"
							@click="open = false"
						>
							<LucideX class="size-5" />
						</button>
					</header>
					<div class="min-h-0 flex-1 overflow-y-auto"><slot /></div>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
// Something to read beside the page: slides in from the right, over the whole screen on a phone.
import { nextTick, ref, watch } from "vue";
import { useBackClose } from "@/utils/back";

const open = defineModel({ type: Boolean, default: false });
defineProps({ title: { type: String, required: true } });

const panel = ref(null);
useBackClose(open, () => (open.value = false));
watch(open, async (value) => {
	if (!value) return;
	await nextTick();
	panel.value?.focus();
});
</script>

<style scoped>
.side-enter-active,
.side-leave-active {
	transition: opacity var(--duration-base) var(--ease-standard);
}
.side-enter-active .reading-panel,
.side-leave-active .reading-panel {
	transition: transform var(--duration-slow) var(--ease-standard);
}
.side-enter-from,
.side-leave-to {
	opacity: 0;
}
.side-enter-from .reading-panel,
.side-leave-to .reading-panel {
	transform: translateX(100%);
}
@media (prefers-reduced-motion: reduce) {
	.reading-panel {
		transition: none !important;
	}
}
</style>
