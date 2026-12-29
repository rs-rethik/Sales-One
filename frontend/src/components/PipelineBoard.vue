<template>
	<!-- one column per status: on a laptop they share the width, and scroll sideways only when there
	     are too many for it; swipe sideways on a phone -->
	<div
		ref="board"
		class="-mx-4 flex gap-3 overflow-x-auto px-4 pb-2 lg:-mx-6 lg:px-6"
		:class="!drag.lifted && 'snap-x snap-mandatory'"
		@touchmove="holdStill"
	>
		<section
			v-for="(column, index) in columns"
			:key="column.stage"
			:ref="(el) => (columnEls[index] = el)"
			:data-stage="column.stage"
			class="flex w-[82%] max-w-[300px] shrink-0 snap-start flex-col gap-2 rounded-card p-2.5 transition-[background-color,box-shadow] sm:w-72 md:w-auto md:min-w-48 md:max-w-none md:flex-1"
			:class="
				over === column.stage && over !== drag.row?.status
					? 'bg-brand-soft ring-2 ring-[color:var(--brand)]'
					: 'bg-surface-gray-2'
			"
			:aria-label="`${column.stage}, ${column.count}`"
		>
			<header class="flex items-baseline gap-2 px-1.5 pt-0.5">
				<h2 class="truncate text-base font-semibold text-ink-gray-9" :title="column.stage">
					{{ column.stage }}
				</h2>
				<span class="text-sm tabular-nums text-ink-gray-5">{{ column.count }}</span>
				<span v-if="column.value" class="ml-auto text-sm tabular-nums text-ink-gray-6">{{
					money(column.value)
				}}</span>
			</header>
			<BoardCard
				v-for="row in column.rows"
				:key="row.name"
				:data-name="row.name"
				:row="row"
				:badge="cardBadge(row, days)"
				:show-owner="showOwner"
				:lifted="drag.lifted && drag.row?.name === row.name"
				aria-keyshortcuts="ArrowLeft ArrowRight"
				@pointerdown="press($event, row)"
				@click="tap(row)"
				@keydown="nudge($event, row, index)"
				@contextmenu="drag.row && $event.preventDefault()"
			/>
			<p v-if="!column.rows.length" class="px-1.5 pb-2 text-sm text-ink-gray-5">
				{{ drag.lifted ? "Drop here" : `No ${noun} here.` }}
			</p>
			<ShowMore :column="column" @more="emit('more', column)" />
		</section>
	</div>
</template>

<script setup>
// The Pipeline board for deals or leads. A card opens on a tap, and moves to another status by
// dragging it there: with a mouse, drag it; on a phone, press and hold it, then drag (a plain swipe
// still scrolls the board). Near an edge the board and the page scroll along. From the keyboard, a
// focused card moves with ← and →. The page saves the move (the move event).
import { nextTick, onBeforeUnmount, reactive, ref } from "vue";
import BoardCard from "@/components/BoardCard.vue";
import ShowMore from "@/components/ShowMore.vue";
import { cardBadge, money } from "@/utils/format";

const props = defineProps({
	columns: { type: Array, required: true },
	// the quiet-days limit for the cards' badges
	days: { type: Number, default: 0 },
	showOwner: { type: Boolean, default: false },
	noun: { type: String, default: "deals" },
});
const emit = defineEmits(["open", "move", "more"]);

const LONG_PRESS_MS = 350; // a phone's press-and-hold before a card lifts
const SLOP_PX = 8; // movement still counted as a tap
const EDGE_PX = 48; // how near an edge the board scrolls along
const SCROLL_PX = 10; // per frame at the very edge, slower further in

const board = ref(null);
const columnEls = [];
const drag = reactive({ row: null, lifted: false });
const over = ref(null);
let start = null;
let point = { x: 0, y: 0 };
let timer = null;
let ghost = null;
let frame = 0;
let dropped = false;

function press(event, row) {
	if (event.button > 0) return;
	start = {
		x: event.clientX,
		y: event.clientY,
		el: event.currentTarget,
		touch: event.pointerType !== "mouse",
	};
	point = { x: event.clientX, y: event.clientY };
	drag.row = row;
	if (start.touch) timer = setTimeout(lift, LONG_PRESS_MS);
	window.addEventListener("pointermove", onMove);
	window.addEventListener("pointerup", onUp);
	window.addEventListener("pointercancel", reset);
}

function onMove(event) {
	point = { x: event.clientX, y: event.clientY };
	if (!drag.lifted) {
		if (Math.hypot(point.x - start.x, point.y - start.y) <= SLOP_PX) return;
		// on a phone, moving before the hold is a swipe: the board scrolls instead
		if (start.touch) return reset();
		lift();
	}
	follow();
}

function lift() {
	clearTimeout(timer);
	const rect = start.el.getBoundingClientRect();
	start.offset = { x: start.x - rect.left, y: start.y - rect.top };
	ghost = start.el.cloneNode(true);
	Object.assign(ghost.style, {
		position: "fixed",
		left: "0",
		top: "0",
		width: `${rect.width}px`,
		margin: "0",
		zIndex: "70",
		pointerEvents: "none",
		opacity: "1",
		boxShadow: "var(--shadow-overlay)",
		transition: "none",
	});
	document.body.appendChild(ghost);
	drag.lifted = true;
	navigator.vibrate?.(12);
	follow();
	frame = requestAnimationFrame(scrollAlong);
}

function follow() {
	ghost.style.transform = `translate(${point.x - start.offset.x}px, ${
		point.y - start.offset.y
	}px) rotate(2deg)`;
	over.value = stageAt(point);
}

function stageAt({ x, y }) {
	const column = document.elementFromPoint(x, y)?.closest("[data-stage]");
	return column && board.value?.contains(column) ? column.dataset.stage : null;
}

// near the board's sides it scrolls sideways; near the page's top or foot, the page scrolls
function scrollAlong() {
	const box = board.value.getBoundingClientRect();
	board.value.scrollLeft += speed(point.x - box.left, box.right - point.x);
	const page = board.value.closest("main");
	if (page) {
		const area = page.getBoundingClientRect();
		page.scrollTop += speed(point.y - area.top, area.bottom - point.y);
	}
	over.value = stageAt(point);
	frame = requestAnimationFrame(scrollAlong);
}

// how far to scroll this frame: faster the nearer the finger is to an edge, none away from them
function speed(toStart, toEnd) {
	const pull = (distance) => Math.max(0, 1 - distance / EDGE_PX);
	return Math.round(SCROLL_PX * (pull(toEnd) - pull(toStart)));
}

function onUp() {
	if (drag.lifted) {
		const row = drag.row;
		const to = over.value;
		// the click that follows a drop isn't a tap
		dropped = true;
		setTimeout(() => (dropped = false), 50);
		if (to && to !== row.status) emit("move", row, to);
	}
	reset();
}

function reset() {
	clearTimeout(timer);
	cancelAnimationFrame(frame);
	ghost?.remove();
	ghost = null;
	start = null;
	drag.lifted = false;
	drag.row = null;
	over.value = null;
	window.removeEventListener("pointermove", onMove);
	window.removeEventListener("pointerup", onUp);
	window.removeEventListener("pointercancel", reset);
}
onBeforeUnmount(reset);

// while a card is lifted, the finger drags the card, not the page
function holdStill(event) {
	if (drag.lifted) event.preventDefault();
}

function tap(row) {
	if (!dropped) emit("open", row);
}

async function nudge(event, row, index) {
	const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
	const target = step && props.columns[index + step];
	if (!target) return;
	event.preventDefault();
	emit("move", row, target.stage);
	await nextTick();
	board.value
		?.querySelector(`[data-name="${CSS.escape(row.name)}"]`)
		?.focus({ preventScroll: false });
}

// the Pipeline's stage bars bring a column into view
function showColumn(index) {
	columnEls[index]?.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "start" });
}
defineExpose({ showColumn });
</script>
