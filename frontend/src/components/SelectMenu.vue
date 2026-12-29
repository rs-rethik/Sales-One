<template>
	<Teleport to="body">
		<div
			ref="menu"
			class="fixed z-[60] overflow-y-auto overscroll-contain rounded-field border border-outline-gray-2 bg-surface-base shadow-overlay"
			:style="place"
			@keydown.esc.stop.prevent="close(true)"
			@keydown.tab="close(true)"
		>
			<slot />
		</div>
	</Teleport>
</template>

<script setup>
// A laptop's dropdown: the choices under their field (`anchor`), or over it where there is more room.
// Clicking elsewhere, scrolling the page or Esc closes it.
import { onBeforeUnmount, onMounted, ref } from "vue";

const props = defineProps({ anchor: { type: Object, required: true } });
const emit = defineEmits(["close"]);
const menu = ref(null);
const GAP = 4;
const EDGE = 12;
const TALLEST = 320;
const NARROWEST = 192;

const box = props.anchor.getBoundingClientRect();
const below = window.innerHeight - box.bottom - GAP - EDGE;
const above = box.top - GAP - EDGE;
const over = below < 200 && above > below;
const width = Math.max(box.width, NARROWEST);
const place = {
	left: `${Math.min(box.left, window.innerWidth - width - EDGE)}px`,
	width: `${width}px`,
	maxHeight: `${Math.min(TALLEST, over ? above : below)}px`,
	...(over
		? { bottom: `${window.innerHeight - box.top + GAP}px` }
		: { top: `${box.bottom + GAP}px` }),
};

// back: the field has the keyboard again
function close(back = false) {
	if (back) props.anchor.focus();
	emit("close");
}
function outside(event) {
	// a click on the field itself closes it there
	if (!menu.value?.contains(event.target) && !props.anchor.contains(event.target)) close();
}
// the page scrolled under the menu: only when that took the field away
function scrolled() {
	if (Math.abs(props.anchor.getBoundingClientRect().top - box.top) > 2) close();
}
const resized = () => close();
onMounted(() => {
	document.addEventListener("pointerdown", outside, true);
	document.addEventListener("scroll", scrolled, true);
	window.addEventListener("resize", resized);
});
onBeforeUnmount(() => {
	document.removeEventListener("pointerdown", outside, true);
	document.removeEventListener("scroll", scrolled, true);
	window.removeEventListener("resize", resized);
});
</script>
