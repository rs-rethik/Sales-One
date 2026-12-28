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
					class="sheet-panel safe-bottom flex w-full flex-col bg-surface-base shadow-overlay outline-none lg:rounded-card"
					:class="[height, wide ? 'max-w-lg lg:max-w-3xl' : 'max-w-lg']"
				>
					<!-- an expandable sheet grows to full height when its handle is dragged up -->
					<div
						class="flex justify-center pt-2.5 lg:hidden"
						:class="expandable && 'touch-none pb-1'"
						@pointerdown="dragStart"
						@pointermove="dragMove"
						@pointerup="dragEnd"
						@pointercancel="dragEnd"
					>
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
					<div class="min-h-0 flex-1 overflow-y-auto" @scroll="grow">
						<slot />
					</div>
					<slot name="footer" />
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import { useBackClose } from "@/utils/back";

const open = defineModel({ type: Boolean, default: false });
// an expandable sheet opens at part height and grows to the full screen when it is dragged up or
// scrolled inside; the page can make it full too (v-model:tall), e.g. while the keyboard is up
const tall = defineModel("tall", { type: Boolean, default: false });
const props = defineProps({
	title: { type: String, required: true },
	subtitle: { type: String, default: "" },
	expandable: { type: Boolean, default: false },
	// a page to read: wider on a laptop
	wide: { type: Boolean, default: false },
});
const height = computed(() => {
	if (!props.expandable) return "max-h-[90dvh] rounded-t-card";
	return tall.value
		? "sheet-height h-dvh max-h-dvh lg:h-auto lg:max-h-[90dvh]"
		: "sheet-height max-h-[62dvh] rounded-t-card lg:max-h-[90dvh]";
});

function grow(event) {
	if (props.expandable && event.target.scrollTop > 8) tall.value = true;
}

// the handle: up grows the sheet, down shrinks it to part height, and down again closes it
let dragFrom = null;
function dragStart(event) {
	if (!props.expandable) return;
	dragFrom = event.clientY;
	event.currentTarget.setPointerCapture?.(event.pointerId);
}
function dragMove(event) {
	if (dragFrom === null) return;
	const moved = event.clientY - dragFrom;
	if (moved < -30) {
		tall.value = true;
		dragFrom = null;
	} else if (moved > 60) {
		if (tall.value) tall.value = false;
		else open.value = false;
		dragFrom = null;
	}
}
function dragEnd() {
	dragFrom = null;
}
const panel = ref(null);
// the phone's Back closes the sheet, as in WhatsApp
useBackClose(open, () => (open.value = false));
watch(open, async (value) => {
	if (!value) return;
	tall.value = false;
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
.sheet-height {
	transition: max-height var(--duration-base) var(--ease-standard);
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
