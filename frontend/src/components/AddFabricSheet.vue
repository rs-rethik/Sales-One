<template>
	<BottomSheet
		v-model="open"
		v-model:tall="tall"
		title="Add fabric"
		:subtitle="customerName ? `For ${customerName}` : ''"
		expandable
	>
		<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<div class="relative">
				<LucideSearch
					class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-gray-5"
				/>
				<input
					v-model="text"
					type="search"
					class="field !pl-10"
					placeholder="Fabric name, GSM or code"
					aria-label="Search fabrics"
					autocomplete="off"
					@focus="tall = true"
				/>
			</div>
			<ChoicePills v-model="chip" :options="chips" />

			<!-- the open fabric: its colours with stock, then the dia, quantity and rate -->
			<section
				v-if="fabric"
				class="flex flex-col gap-4 rounded-card border border-brand p-4"
			>
				<div class="flex items-start justify-between gap-3">
					<div class="flex min-w-0 flex-col">
						<h3 class="text-lg font-semibold text-ink-gray-9">{{ fabric.fabric }}</h3>
						<p class="text-sm text-ink-gray-6">{{ boughtLine(fabric) }}</p>
					</div>
					<span
						class="shrink-0 rounded-full px-2 py-px text-sm font-semibold tabular-nums"
						:class="
							fabric.available > 0
								? 'bg-surface-green-2 text-ink-green-8'
								: 'bg-surface-red-2 text-ink-red-8'
						"
						>{{ quantity(fabric.available, unitLabel(fabric.uom)) }}</span
					>
				</div>

				<SectionLabel label="Colour · stock now" />
				<div class="grid grid-cols-2 gap-2">
					<button
						v-for="row in fabric.rows"
						:key="row.colour"
						type="button"
						class="flex min-h-14 items-center gap-2.5 rounded-card border px-3 py-2 text-left"
						:class="
							colour?.colour === row.colour
								? 'border-brand bg-surface-green-1'
								: 'border-outline-gray-2 bg-surface-base hover:bg-surface-gray-1 active:bg-surface-gray-2'
						"
						:aria-pressed="colour?.colour === row.colour"
						@click="pickColour(row)"
					>
						<ColourDot :hex="row.hex" class="size-7" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span
								class="break-words text-sm font-semibold leading-snug text-ink-gray-9"
								>{{ row.colour || "No colour" }}</span
							>
							<span class="text-sm tabular-nums" :class="tileTone(row)">{{
								tileText(row)
							}}</span>
						</span>
					</button>
				</div>

				<template v-if="colour">
					<div
						v-if="loadingColour"
						class="h-12 animate-pulse rounded-field bg-surface-gray-2"
					/>
					<p v-else-if="colourError" role="alert" class="text-base text-ink-red-7">
						{{ colourError }}
					</p>
					<template v-else>
						<!-- one deal line is one item: a colour in more than one dia asks which -->
						<template v-if="dias.length > 1">
							<SectionLabel label="Dia" />
							<div class="flex flex-wrap gap-2" role="radiogroup">
								<button
									v-for="row in dias"
									:key="row.name"
									type="button"
									role="radio"
									:aria-checked="dia?.name === row.name"
									class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium"
									:class="
										dia?.name === row.name
											? 'border-transparent bg-brand-soft text-brand-ink'
											: 'border-outline-gray-2 bg-surface-base text-ink-gray-7'
									"
									@click="pickDia(row)"
								>
									{{ row.width ? `Dia ${row.width}` : "No dia" }} ·
									{{ quantity(row.available) }}
								</button>
							</div>
						</template>

						<SectionLabel label="Quantity" />
						<div v-if="isWeight(fabric.uom)" class="flex flex-wrap gap-2">
							<button
								v-for="chipQty in QTY_CHIPS"
								:key="chipQty"
								type="button"
								class="tap min-h-10 min-w-16 rounded-full border px-3.5 py-1.5 text-base font-medium tabular-nums"
								:class="
									Number(qty) === chipQty
										? 'border-brand bg-surface-green-1 text-ink-green-8'
										: 'border-outline-gray-2 bg-surface-base text-ink-gray-7'
								"
								@click="qty = chipQty"
							>
								{{ chipQty }}
							</button>
						</div>
						<label class="relative">
							<span class="sr-only">Quantity</span>
							<input
								v-model="qty"
								type="number"
								min="0"
								inputmode="decimal"
								class="field !pr-12 text-lg font-semibold tabular-nums"
								placeholder="0"
							/>
							<span
								class="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-sm font-semibold text-ink-gray-6"
								>{{ unitLabel(fabric.uom) }}</span
							>
						</label>
						<SupplyNote v-if="dia && Number(qty) > 0" :line="draft" />

						<SectionLabel label="Rate" />
						<div class="flex items-start gap-3">
							<label class="relative w-40 shrink-0">
								<span class="sr-only">Rate</span>
								<span
									class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-base font-semibold text-ink-gray-7"
									>₹</span
								>
								<input
									v-model="rate"
									type="number"
									min="0"
									inputmode="decimal"
									class="field !pl-7 !pr-12 text-lg font-semibold tabular-nums"
									placeholder="0"
								/>
								<span
									class="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-sm text-ink-gray-6"
									>/{{ unitLabel(fabric.uom) }}</span
								>
							</label>
							<p class="text-sm text-ink-gray-6">{{ rateHint(dia) }}</p>
						</div>
						<div
							v-if="ready"
							class="flex items-baseline justify-between gap-3 border-t border-dashed border-outline-gray-2 pt-3"
						>
							<span class="text-sm text-ink-gray-6">{{ summary }}</span>
							<span class="text-lg font-bold tabular-nums text-ink-gray-9">{{
								rupees(lineAmount(draft))
							}}</span>
						</div>
					</template>
				</template>
			</section>

			<!-- the fabric list: bought before, or what the search finds -->
			<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
				<div
					v-for="n in 3"
					:key="n"
					class="h-16 animate-pulse rounded-card bg-surface-gray-2"
				/>
			</div>
			<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
			<template v-else>
				<template v-for="group in groups" :key="group.label">
					<SectionLabel :label="group.label" />
					<button
						v-for="card in group.cards"
						:key="`${card.fabric}|${card.uom}`"
						type="button"
						class="panel flex w-full flex-col gap-1.5 px-4 py-3 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="pickFabric(card)"
					>
						<span class="flex items-start justify-between gap-3">
							<span class="min-w-0 text-base font-semibold text-ink-gray-9">{{
								card.fabric
							}}</span>
							<span
								class="shrink-0 rounded-full px-2 py-px text-xs font-semibold tabular-nums"
								:class="
									card.available > 0
										? 'bg-surface-green-2 text-ink-green-8'
										: 'bg-surface-red-2 text-ink-red-8'
								"
								>{{
									card.available > 0
										? quantity(card.available, unitLabel(card.uom))
										: "No stock"
								}}</span
							>
						</span>
						<span class="flex items-center gap-2 text-sm text-ink-gray-6">
							<span class="flex -space-x-1.5">
								<ColourDot
									v-for="row in card.rows.slice(0, 5)"
									:key="row.colour"
									:hex="row.hex"
									class="size-5"
								/>
							</span>
							{{ card.in_stock_colours }} of {{ card.colours }} colours in stock
						</span>
						<span v-if="card.last" class="text-sm text-ink-gray-6">{{
							boughtLine(card)
						}}</span>
					</button>
				</template>
				<p v-if="emptyText" class="px-1 text-base text-ink-gray-6">{{ emptyText }}</p>
			</template>
		</div>

		<template #footer>
			<div class="flex flex-col gap-2 border-t border-outline-gray-1 px-5 py-3">
				<p class="text-center text-sm text-ink-gray-5">{{ footerNote }}</p>
				<!-- side by side on a wide phone; on a narrow one the main button goes on top -->
				<div class="flex flex-wrap-reverse gap-2">
					<Button
						size="lg"
						class="btn-lg min-w-44 flex-1"
						:disabled="!ready"
						@click="add(true)"
					>
						Add &amp; pick another
					</Button>
					<Button
						variant="solid"
						size="lg"
						class="btn-lg min-w-44 flex-1"
						:disabled="!ready"
						@click="add(false)"
					>
						{{ editing ? "Update line" : "Add to deal" }}
					</Button>
				</div>
			</div>
		</template>
	</BottomSheet>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import ColourDot from "@/components/ColourDot.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import SupplyNote from "@/components/SupplyNote.vue";
import { errorText, get } from "@/utils/api";
import { quantity, rupees } from "@/utils/format";
import { QTY_CHIPS, isWeight, lineAmount, shortDate, supply, unitLabel } from "@/utils/quickDeal";

// Screens 5 and 6 of the design are one sheet: the fabric list (bought before, or a search), and
// the open fabric with its colours, dia, quantity and rate. Each colour added is one deal line.
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	customer: { type: String, default: "" },
	customerName: { type: String, default: "" },
	lines: { type: Array, default: () => [] },
});
const emit = defineEmits(["add"]);

const BOUGHT = "Bought before";
const ALL = "All fabrics";
const IN_STOCK = "In stock";

const tall = ref(false);
const text = ref("");
const chip = ref(ALL);
const cards = ref([]);
const boughtBefore = ref(false);
const loading = ref(false);
const error = ref("");
const fabric = ref(null);
const colour = ref(null);
const dias = ref([]);
const dia = ref(null);
const qty = ref("");
const rate = ref("");
const loadingColour = ref(false);
const colourError = ref("");
let timer = null;
let asked = 0;

const chips = computed(() => (boughtBefore.value ? [BOUGHT, ALL, IN_STOCK] : [ALL, IN_STOCK]));
const lineOf = (item) => props.lines.find((line) => line.item_code === item);
const editing = computed(() => Boolean(dia.value && lineOf(dia.value.name)));

const draft = computed(() => ({
	item_code: dia.value?.name,
	item_name: dia.value?.item_name,
	fabric: fabric.value?.fabric,
	colour: colour.value?.colour || "",
	hex: colour.value?.hex || null,
	width: dia.value?.width || "",
	uom: fabric.value?.uom,
	qty: Number(qty.value) || 0,
	rate: rate.value === "" || rate.value === null ? null : Number(rate.value),
	available: dia.value?.available || 0,
	last_billed: dia.value?.last_billed || null,
}));
const ready = computed(() => Boolean(dia.value) && draft.value.qty > 0 && draft.value.rate > 0);
const summary = computed(() => {
	const kind = supply(draft.value).kind;
	return [
		draft.value.colour,
		draft.value.width && `Dia ${draft.value.width}`,
		quantity(draft.value.qty, unitLabel(draft.value.uom)),
		kind === "mto" ? "made to order" : "ready stock",
	]
		.filter(Boolean)
		.join(" · ");
});

// the list under the open fabric, in the design's groups
const groups = computed(() => {
	let shown = cards.value.filter((card) => card.fabric !== fabric.value?.fabric);
	if (chip.value === IN_STOCK) shown = shown.filter((card) => card.available > 0);
	if (chip.value === BOUGHT) shown = shown.filter((card) => card.last);
	if (!shown.length) return [];
	if (!text.value.trim()) {
		const label = fabric.value ? "More fabrics bought before" : "Bought by this customer";
		return [{ label, cards: shown }];
	}
	const bought = shown.filter((card) => card.last);
	const other = shown.filter((card) => !card.last);
	return [
		bought.length && { label: "Bought by this customer", cards: bought },
		other.length && { label: bought.length ? "Other matches" : "Matches", cards: other },
	].filter(Boolean);
});
const emptyText = computed(() => {
	if (groups.value.length || fabric.value) return "";
	if (text.value.trim()) return `No fabric matches “${text.value.trim()}”.`;
	return props.customer && chip.value === BOUGHT
		? "This customer hasn't bought a fabric yet. Search for one."
		: "Type the fabric's name, GSM or code.";
});
const footerNote = computed(() => {
	const count = props.lines.length;
	if (!count) return "No fabric in this deal yet";
	return `${count} ${count === 1 ? "fabric" : "fabrics"} already in this deal`;
});

function boughtLine(card) {
	if (!card.last) return props.customer ? "Never bought by this customer" : "";
	return `Last bought ${shortDate(card.last.date)} · ${quantity(
		card.last.qty,
		unitLabel(card.uom)
	)} · ${rupees(card.last.rate)}/${unitLabel(card.uom)}`;
}

function addedQty(row) {
	return props.lines
		.filter((line) => line.fabric === fabric.value?.fabric && line.colour === row.colour)
		.reduce((sum, line) => sum + line.qty, 0);
}
function tileText(row) {
	const added = addedQty(row);
	if (added) return `Added · ${quantity(added, unitLabel(fabric.value.uom))}`;
	if (row.status === "Out") return "Out of stock";
	const amount = quantity(row.available, unitLabel(fabric.value.uom));
	return row.status === "Low" ? `Low · ${amount}` : amount;
}
function tileTone(row) {
	if (addedQty(row)) return "font-semibold text-ink-green-8";
	if (row.status === "Out") return "text-ink-red-7";
	if (row.status === "Low") return "text-ink-amber-8";
	return "text-ink-gray-6";
}
function rateHint(row) {
	const billed = row?.last_billed;
	if (billed)
		return `Last billed to this customer ${rupees(billed.rate)} · ${shortDate(
			billed.date
		)}. Type the rate.`;
	return props.customer
		? "Not billed to this customer before. Type the rate."
		: "Type the rate.";
}

async function load() {
	const ask = ++asked;
	loading.value = true;
	error.value = "";
	try {
		const result = await get("sales_one.api.deal_capture.get_deal_fabrics", {
			customer: props.customer || undefined,
			text: text.value.trim() || undefined,
		});
		if (ask !== asked) return;
		cards.value = result.fabrics;
		if (!text.value.trim()) boughtBefore.value = result.bought_before;
	} catch (e) {
		if (ask === asked) error.value = errorText(e, "Fabrics couldn't be loaded. Try again.");
	} finally {
		if (ask === asked) loading.value = false;
	}
}

function pickFabric(card) {
	fabric.value = card;
	clearColour();
	tall.value = true;
}

function clearColour() {
	colour.value = null;
	dias.value = [];
	dia.value = null;
	qty.value = "";
	rate.value = "";
}

async function pickColour(row) {
	clearColour();
	colour.value = row;
	loadingColour.value = true;
	colourError.value = "";
	try {
		const result = await get("sales_one.api.deal_capture.get_deal_colour", {
			fabric: fabric.value.fabric,
			colour: row.colour || undefined,
			uom: fabric.value.uom,
			customer: props.customer || undefined,
		});
		if (colour.value !== row) return;
		dias.value = result.dias;
		// one dia is picked by itself; with more, the line already in the deal, else none
		const known = result.dias.find((item) => lineOf(item.name));
		if (result.dias.length === 1) pickDia(result.dias[0]);
		else if (known) pickDia(known);
	} catch (e) {
		colourError.value = errorText(e, "The colour's stock couldn't be loaded. Try again.");
	} finally {
		loadingColour.value = false;
	}
}

// the same item again edits its line
function pickDia(row) {
	dia.value = row;
	const line = lineOf(row.name);
	qty.value = line ? line.qty : "";
	rate.value = line ? line.rate : "";
}

function add(another) {
	emit("add", { ...draft.value });
	if (another) clearColour();
	else open.value = false;
}

watch(text, () => {
	clearTimeout(timer);
	if (text.value.trim()) fabric.value = null;
	timer = setTimeout(load, text.value.trim() ? 300 : 0);
});

watch(open, async (value) => {
	if (!value) return;
	text.value = "";
	fabric.value = null;
	clearColour();
	cards.value = [];
	boughtBefore.value = false;
	await load();
	chip.value = boughtBefore.value ? BOUGHT : ALL;
});
</script>
