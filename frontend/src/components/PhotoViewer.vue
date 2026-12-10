<template>
	<!-- a photo full screen: pinch, double-tap or scroll to zoom, drag to look around -->
	<Teleport to="body">
		<Transition
			enter-from-class="opacity-0"
			leave-to-class="opacity-0"
			enter-active-class="transition-opacity duration-150"
			leave-active-class="transition-opacity duration-150"
		>
			<div
				v-if="ui.photo"
				class="fixed inset-0 z-[60] flex flex-col bg-black"
				role="dialog"
				aria-modal="true"
				:aria-label="ui.photo.alt || 'Photo'"
				@keydown.esc="close"
			>
				<div
					class="absolute inset-x-0 top-0 z-10 flex items-center gap-3 bg-gradient-to-b from-black/70 to-transparent px-4 pb-6 pt-[max(0.75rem,env(safe-area-inset-top))]"
				>
					<p class="min-w-0 flex-1 truncate text-base font-medium text-white">
						{{ ui.photo.alt }}
					</p>
					<button
						ref="closeButton"
						type="button"
						class="grid size-11 shrink-0 place-items-center rounded-full bg-white/15 text-white hover:bg-white/25"
						aria-label="Close photo"
						@click="close"
					>
						<LucideX class="size-5" />
					</button>
				</div>
				<div
					ref="stage"
					class="relative flex flex-1 touch-none select-none items-center justify-center overflow-hidden"
					@pointerdown="down"
					@pointermove="move"
					@pointerup="up"
					@pointercancel="up"
					@wheel.prevent="wheel"
				>
					<img
						:src="ui.photo.src"
						:alt="ui.photo.alt"
						draggable="false"
						class="size-full object-contain"
						:class="!pointers.size && 'transition-transform duration-200'"
						:style="{ transform: `translate(${x}px, ${y}px) scale(${scale})` }"
					/>
				</div>
				<p
					class="pointer-events-none absolute inset-x-0 bottom-0 pb-[max(1rem,env(safe-area-inset-bottom))] text-center text-sm text-white/70"
				>
					{{
						scale > 1
							? "Drag to look around · double-tap to fit"
							: "Pinch or double-tap to zoom"
					}}
				</p>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, reactive, ref, watch } from "vue";
import { ui } from "@/ui";
import { useBackClose } from "@/utils/back";

const MAX = 5;
const DOUBLE_TAP = 2.5;

const stage = ref(null);
const closeButton = ref(null);
const scale = ref(1);
const x = ref(0);
const y = ref(0);
// the fingers (or mouse) on the photo: pointerId -> { x, y }
const pointers = reactive(new Map());
let pinch = null;
let lastTap = 0;

const isOpen = computed(() => Boolean(ui.photo));
useBackClose(isOpen, () => (ui.photo = null));

watch(isOpen, async (open) => {
	reset();
	if (open) {
		await nextTick();
		closeButton.value?.focus();
	}
});

function close() {
	ui.photo = null;
}

function reset() {
	scale.value = 1;
	x.value = 0;
	y.value = 0;
}

// a point on screen, from the stage's centre
function fromCentre(clientX, clientY) {
	const box = stage.value.getBoundingClientRect();
	return { x: clientX - box.left - box.width / 2, y: clientY - box.top - box.height / 2 };
}

// zoom to `next`, keeping the point under the finger where it is
function zoomAt(next, point) {
	next = Math.min(MAX, Math.max(1, next));
	const ratio = next / scale.value;
	x.value = point.x - (point.x - x.value) * ratio;
	y.value = point.y - (point.y - y.value) * ratio;
	scale.value = next;
	clamp();
}

// keep the photo on screen: no panning past its edges
function clamp() {
	if (scale.value <= 1) return reset();
	const box = stage.value.getBoundingClientRect();
	const maxX = ((scale.value - 1) * box.width) / 2;
	const maxY = ((scale.value - 1) * box.height) / 2;
	x.value = Math.min(maxX, Math.max(-maxX, x.value));
	y.value = Math.min(maxY, Math.max(-maxY, y.value));
}

function spread() {
	const [a, b] = [...pointers.values()];
	return {
		distance: Math.hypot(a.x - b.x, a.y - b.y),
		centre: fromCentre((a.x + b.x) / 2, (a.y + b.y) / 2),
	};
}

function down(event) {
	stage.value.setPointerCapture(event.pointerId);
	pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
	if (pointers.size === 2) pinch = { ...spread(), scale: scale.value };
}

function move(event) {
	const last = pointers.get(event.pointerId);
	if (!last) return;
	const now = { x: event.clientX, y: event.clientY };
	pointers.set(event.pointerId, now);
	if (pointers.size === 2 && pinch) {
		const { distance, centre } = spread();
		zoomAt((pinch.scale * distance) / pinch.distance, centre);
	} else if (pointers.size === 1 && scale.value > 1) {
		x.value += now.x - last.x;
		y.value += now.y - last.y;
		clamp();
	}
}

function up(event) {
	if (!pointers.has(event.pointerId)) return;
	pointers.delete(event.pointerId);
	if (pointers.size < 2) pinch = null;
	if (pointers.size || event.type === "pointercancel") return;
	const now = Date.now();
	if (now - lastTap < 300) {
		lastTap = 0;
		if (scale.value > 1) reset();
		else zoomAt(DOUBLE_TAP, fromCentre(event.clientX, event.clientY));
	} else {
		lastTap = now;
	}
}

function wheel(event) {
	zoomAt(
		scale.value * (event.deltaY < 0 ? 1.2 : 1 / 1.2),
		fromCentre(event.clientX, event.clientY)
	);
}
</script>
