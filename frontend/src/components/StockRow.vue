<template>
	<div class="relative overflow-hidden border-t border-outline-gray-1 first:border-t-0">
		<!-- the actions under the row: a swipe to the left (or a long press) shows them -->
		<div
			v-if="swipes"
			class="absolute inset-y-0 right-0 flex"
			:style="{ width: `${TRAY}px` }"
			:inert="!isOpen"
		>
			<button
				type="button"
				class="grid w-12 shrink-0 place-items-center bg-surface-amber-2 text-ink-amber-8"
				:aria-label="starred ? 'Take off Favourites' : 'Add to Favourites'"
				:aria-pressed="starred"
				@click="act('star')"
			>
				<LucideStar class="size-5" :class="starred && 'fill-current'" />
			</button>
			<button
				v-for="action in ACTIONS"
				:key="action.kind"
				type="button"
				class="flex min-w-0 flex-1 flex-col items-center justify-center gap-0.5 text-xs font-semibold"
				:class="action.tone"
				@click="act(action.kind)"
			>
				<component :is="action.icon" class="size-4" aria-hidden="true" />
				{{ action.label }}
			</button>
		</div>
		<button
			type="button"
			class="row relative flex min-h-14 w-full items-center gap-3 bg-surface-base px-4 py-2 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
			:class="!dragging && 'transition-transform duration-200'"
			:style="{ transform: `translateX(${offset}px)` }"
			:aria-expanded="swipes ? isOpen : expanded ?? undefined"
			:role="ticking ? 'checkbox' : undefined"
			:aria-checked="ticking ? ticked : undefined"
			@pointerdown="start"
			@pointermove="move"
			@pointerup="end"
			@pointercancel="end"
			@contextmenu.prevent="swipes && show()"
			@click="tap"
		>
			<!-- ticking lines for the stock list: the box says whether this one is on it -->
			<span
				v-if="ticking"
				class="grid size-6 shrink-0 place-items-center rounded-md border-2"
				:class="
					ticked
						? 'border-transparent bg-brand text-white'
						: 'border-outline-gray-4 bg-surface-base'
				"
				aria-hidden="true"
			>
				<LucideCheck v-if="ticked" class="size-4" />
			</span>
			<ColourDot :hex="row.hex" />
			<!-- the name has the row's width: the status sits under it, not beside it -->
			<span class="flex min-w-0 flex-1 flex-col gap-0.5">
				<span class="break-words text-base font-medium leading-snug text-ink-gray-9">
					{{ name }}
					<LucideStar
						v-if="starred"
						class="mb-0.5 inline size-3.5 fill-current text-ink-amber-8"
						aria-label="In Favourites"
					/>
				</span>
				<span class="flex flex-wrap items-center gap-x-2 gap-y-0.5">
					<StockStatus :status="row.status" />
					<!-- the dias this colour comes in, the ones with the most to sell first -->
					<span
						v-if="row.dias?.length"
						class="min-w-0 text-xs tabular-nums text-ink-gray-6"
					>
						<span class="sr-only">Dia </span>{{ row.dias.join(" · ")
						}}<template v-if="row.more_dias"> +{{ row.more_dias }} more</template>
					</span>
					<!-- found by its batch number: say which batch -->
					<span v-if="row.batch_no" class="min-w-0 break-words text-xs text-ink-blue-8">
						Batch <CodeText :text="row.batch_no" />
					</span>
					<slot name="note" />
				</span>
			</span>
			<span class="flex shrink-0 flex-col items-end">
				<span class="text-lg font-bold leading-tight tabular-nums" :class="figure">
					<span class="sr-only">Available </span>{{ quantity(row.available) }}
				</span>
				<span class="text-xs tabular-nums text-ink-gray-6"
					>stock {{ quantity(row.in_stock) }}</span
				>
			</span>
			<slot name="end" />
		</button>
	</div>
</template>

<script>
import { ref } from "vue";

// one row shows its actions at a time, across every card on the page
const openRow = ref(null);
let rows = 0;

export function closeStockRows() {
	openRow.value = null;
}
</script>

<script setup>
// One colour of a fabric: its dot, name, status, dias, and the number to sell from (available) above
// what is physically there (stock). Swiped to the left it shows what to do with it: star it, send it
// on WhatsApp, quote it or order it.
import { computed } from "vue";
import CodeText from "@/components/CodeText.vue";
import ColourDot from "@/components/ColourDot.vue";
import StockStatus from "@/components/StockStatus.vue";
import { quantity } from "@/utils/format";
import LucideFilePlus from "~icons/lucide/file-plus";
import LucideMessageCircle from "~icons/lucide/message-circle";
import LucideShoppingCart from "~icons/lucide/shopping-cart";

const props = defineProps({
	row: { type: Object, required: true },
	// My recent names the fabric too: "Mars 200 · True Navy"
	withFabric: { type: Boolean, default: false },
	// off where a row is only a way in (a pick list)
	actions: { type: Boolean, default: true },
	starred: { type: Boolean, default: false },
	// a pick list that opens the row in place: whether it is open
	expanded: { type: Boolean, default: null },
	// while lines are ticked for the stock list: whether this row is on it; null otherwise
	ticked: { type: Boolean, default: null },
});
const emit = defineEmits(["open", "action", "tick"]);

const TRAY = 252;
// a finger that moved this far sideways is swiping, not tapping
const SLOP = 10;
const ACTIONS = [
	{
		kind: "whatsapp",
		label: "WhatsApp",
		icon: LucideMessageCircle,
		tone: "bg-surface-green-2 text-ink-green-8",
	},
	{
		kind: "quote",
		label: "Quote",
		icon: LucideFilePlus,
		tone: "bg-surface-blue-2 text-ink-blue-8",
	},
	{ kind: "order", label: "Order", icon: LucideShoppingCart, tone: "bg-brand text-white" },
];

const ticking = computed(() => props.ticked !== null);
// a row being ticked is not swiped
const swipes = computed(() => props.actions && !ticking.value);
const id = ++rows;
const isOpen = computed(() => openRow.value === id);
const dragging = ref(false);
const dragged = ref(0);
const offset = computed(() => {
	const base = isOpen.value ? -TRAY : 0;
	return Math.min(0, Math.max(-TRAY, base + dragged.value));
});
let from = null;
let swiped = false;

const name = computed(() => {
	const colour = props.row.colour || "No colour";
	return props.withFabric ? `${props.row.fabric} · ${colour}` : colour;
});
const figure = computed(() =>
	props.row.status === "Out" ? "text-ink-gray-5" : "text-ink-blue-8"
);

function show() {
	openRow.value = id;
}

function start(event) {
	if (!swipes.value || (event.pointerType === "mouse" && event.button !== 0)) return;
	from = { x: event.clientX, y: event.clientY };
	swiped = false;
}

function move(event) {
	if (!from) return;
	const dx = event.clientX - from.x;
	const dy = event.clientY - from.y;
	if (!dragging.value) {
		// up and down is the page scrolling
		if (Math.abs(dx) < SLOP || Math.abs(dx) < Math.abs(dy)) return;
		dragging.value = true;
		event.currentTarget.setPointerCapture?.(event.pointerId);
	}
	dragged.value = dx;
}

function end() {
	if (dragging.value) {
		swiped = true;
		openRow.value = offset.value < -TRAY / 3 ? id : isOpen.value ? null : openRow.value;
	}
	from = null;
	dragging.value = false;
	dragged.value = 0;
}

function tap() {
	// the click that ends a swipe is not a tap
	if (swiped) return (swiped = false);
	if (isOpen.value) return closeStockRows();
	emit(ticking.value ? "tick" : "open");
}

function act(kind) {
	closeStockRows();
	emit("action", kind);
}
</script>

<style scoped>
/* sideways is the swipe; up and down stays the page's scroll */
.row {
	touch-action: pan-y;
}
</style>
