<template>
	<Teleport to="body">
		<Transition name="picker">
			<div
				v-if="open"
				class="fixed inset-0 z-50 flex flex-col bg-surface-gray-1"
				role="dialog"
				aria-modal="true"
				:aria-label="title"
				@keydown.esc="back"
			>
				<header
					class="safe-top flex shrink-0 items-center gap-2 border-b border-outline-gray-1 bg-surface-base px-4 py-2 lg:px-6"
				>
					<button
						type="button"
						class="tap -ml-2 grid size-9 shrink-0 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
						aria-label="Back"
						@click="back"
					>
						<LucideArrowLeft class="size-5" />
					</button>
					<div class="flex min-w-0 flex-1 flex-col">
						<h2 class="truncate text-lg font-semibold leading-tight text-ink-gray-9">
							{{ title }}
						</h2>
						<p v-if="subtitle" class="truncate text-sm text-ink-gray-6">
							{{ subtitle }}
						</p>
					</div>
					<Button @click="scanning = true">
						<template #prefix><LucideScanLine class="size-4" /></template>
						Scan
					</Button>
				</header>

				<div class="flex min-h-0 flex-1">
					<main class="min-w-0 flex-1 overflow-y-auto">
						<div
							class="mx-auto flex w-full max-w-[64rem] flex-col gap-4 px-4 pb-8 lg:px-6"
						>
							<!-- the search stays in reach while the fabrics scroll under it -->
							<div class="sticky top-0 z-10 -mx-4 bg-surface-gray-1 px-4 pb-1 pt-4">
								<VoiceSearch
									ref="searchBox"
									v-model="text"
									label="Search a product"
									placeholder="Try “mars navy”, a dia or an item code"
								/>
							</div>
							<StockChips
								v-if="chips.fabrics?.length || chips.colours?.length"
								:chips="chips"
								:picked="picked"
								wrap
								@pick="pick"
							/>
							<div class="flex min-h-8 items-center justify-between gap-3">
								<p class="text-sm text-ink-gray-6" aria-live="polite">
									{{ heading }}
								</p>
								<button
									type="button"
									class="tap flex min-h-9 shrink-0 items-center gap-1.5 rounded-full border px-3 text-sm font-medium"
									:class="
										stockOnly
											? 'border-transparent bg-brand-soft text-brand-ink'
											: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2'
									"
									:aria-pressed="stockOnly"
									@click="stockOnly = !stockOnly"
								>
									<LucideCheck v-if="stockOnly" class="size-4" /> In stock only
								</button>
							</div>

							<div
								v-if="loading && !cards.length"
								class="panel flex flex-col gap-3 p-4"
								aria-busy="true"
								aria-label="Loading products"
							>
								<div class="h-5 w-1/2 animate-pulse rounded bg-surface-gray-2" />
								<div
									v-for="n in 5"
									:key="n"
									class="h-10 animate-pulse rounded-field bg-surface-gray-2"
								/>
							</div>
							<div
								v-else-if="error"
								class="panel flex flex-col items-start gap-3 p-5"
							>
								<p role="alert" class="text-base text-ink-gray-8">{{ error }}</p>
								<Button @click="load()">Try again</Button>
							</div>
							<p
								v-else-if="!shown.length"
								class="rounded-card bg-surface-base px-4 py-3.5 text-base text-ink-gray-7"
							>
								{{ emptyText }}
							</p>
							<template v-else>
								<section
									v-for="card in shown"
									:key="card.key"
									class="panel shrink-0 overflow-hidden"
									:aria-label="card.title"
								>
									<header class="flex flex-col gap-0.5 px-4 py-3">
										<div class="flex items-baseline justify-between gap-3">
											<h3
												class="min-w-0 break-words text-base font-semibold text-ink-gray-9"
											>
												{{ card.title }}
												<span
													v-if="card.uom"
													class="font-normal text-ink-gray-6"
													>· {{ card.uom }}</span
												>
											</h3>
											<span
												v-if="card.uom"
												class="shrink-0 text-xs text-ink-gray-6"
												>{{ card.inStock }} of {{ card.colours }}
												{{ card.colours === 1 ? "colour" : "colours" }} in
												stock</span
											>
										</div>
										<p v-if="card.last" class="text-sm text-ink-gray-6">
											Last bought {{ shortDate(card.last.date) }} ·
											{{ quantity(card.last.qty, unitLabel(card.uom)) }} ·
											{{ exactMoney(card.last.rate) }}/{{
												unitLabel(card.uom)
											}}
										</p>
									</header>
									<div class="border-t border-outline-gray-1">
										<template
											v-for="row in card.all
												? card.rows
												: card.rows.slice(0, FIRST)"
											:key="row.key"
										>
											<StockRow
												:row="row"
												:actions="false"
												:expanded="opened === row.at"
												:with-fabric="!card.uom"
												@open="toggle(row)"
											>
												<template v-if="addedTo(row)" #note>
													<span
														class="flex items-center gap-1 rounded-full bg-brand px-2 py-px text-xs font-semibold text-white"
														><LucideCheck class="size-3" />
														{{ addedTo(row) }}</span
													>
												</template>
												<template #end>
													<LucideChevronDown
														class="size-4 shrink-0 text-ink-gray-5 transition-transform"
														:class="opened === row.at && 'rotate-180'"
														aria-hidden="true"
													/>
												</template>
											</StockRow>
											<!-- the open colour: every dia with its quantity and rate, added in place -->
											<div
												v-if="opened === row.at"
												:ref="(el) => (openPart = el || openPart)"
												class="border-t border-outline-gray-1 bg-surface-gray-1"
											>
												<div
													v-if="!dias[row.key]"
													class="px-4 py-3"
													aria-busy="true"
												>
													<div
														class="h-10 animate-pulse rounded-field bg-surface-gray-2"
													/>
												</div>
												<div
													v-else-if="dias[row.key].error"
													class="flex items-center gap-3 px-4 py-3"
												>
													<p
														role="alert"
														class="min-w-0 flex-1 text-base text-ink-red-7"
													>
														{{ dias[row.key].error }}
													</p>
													<Button @click="loadDias(row)"
														>Try again</Button
													>
												</div>
												<p
													v-else-if="!dias[row.key].rows.length"
													class="px-4 py-3 text-base text-ink-gray-6"
												>
													This colour isn't sold now. Pick another one.
												</p>
												<ProductDia
													v-for="dia in dias[row.key].rows"
													v-else
													:key="dia.name"
													:dia="dia"
													:uom="row.uom"
													:name="`${row.fabric} ${row.colour}`.trim()"
													:line="lineOf(dia.name)"
													:usual-rate="usualRate(row)"
													:qty-needed="deal"
													:only="dias[row.key].rows.length === 1"
													@add="(typed) => add(row, dia, typed)"
													@change="
														(change) =>
															changeLine(indexOf(dia.name), change)
													"
													@remove="removeLine(indexOf(dia.name))"
													@details="showItem(row, dia)"
												/>
											</div>
										</template>
									</div>
									<button
										v-if="card.rows.length > FIRST && !card.all"
										type="button"
										class="tap w-full border-t border-outline-gray-1 px-4 py-3 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-1"
										@click="expanded[card.key] = true"
									>
										Show all {{ card.rows.length }} colours
									</button>
									<p
										v-else-if="card.uom && card.colours > card.read"
										class="border-t border-outline-gray-1 px-4 py-3 text-sm text-ink-gray-6"
									>
										The {{ card.read }} most ordered of
										{{ card.colours }} colours. Add a colour to the search to
										find the rest.
									</p>
								</section>
							</template>
							<Button
								v-if="more && !error"
								variant="subtle"
								size="lg"
								class="btn-round self-center"
								:loading="loading"
								@click="load(cards.length)"
							>
								Show more fabrics
							</Button>
						</div>
					</main>

					<!-- a laptop: what is picked so far stays beside the list -->
					<aside
						v-if="isDesktop"
						class="flex w-[20rem] shrink-0 flex-col border-l border-outline-gray-1 bg-surface-base xl:w-[26rem]"
						:aria-label="cartTitle"
					>
						<h3 class="px-4 py-3 text-base font-semibold text-ink-gray-9">
							{{ cartTitle }}
							<span v-if="lines.length" class="font-normal text-ink-gray-5">{{
								lines.length
							}}</span>
						</h3>
						<div class="min-h-0 flex-1 overflow-y-auto border-t border-outline-gray-1">
							<ProductCart
								v-if="lines.length"
								:lines="lines"
								:qty-needed="deal"
								@change="changeLine"
								@remove="removeLine"
							/>
							<p v-else class="px-4 py-6 text-center text-base text-ink-gray-6">
								Nothing yet. Open a colour, then type the quantity and rate for its
								dia.
							</p>
							<p
								v-if="kept"
								class="border-t border-outline-gray-1 px-4 py-3 text-sm text-ink-gray-6"
							>
								{{ keptText }}
							</p>
						</div>
						<div class="flex flex-col gap-3 border-t border-outline-gray-2 px-4 py-3">
							<div class="flex items-baseline justify-between gap-3">
								<span class="text-sm text-ink-gray-6">
									{{ totalQty || "Total" }} · excl. tax</span
								>
								<span class="text-xl font-bold tabular-nums text-ink-gray-9">{{
									exactMoney(total)
								}}</span>
							</div>
							<p
								v-if="saveError || problem"
								role="alert"
								class="text-sm text-ink-red-7"
							>
								{{ saveError || problem }}
							</p>
							<Button
								variant="solid"
								size="lg"
								class="btn-lg w-full"
								:loading="saving"
								:disabled="blocked"
								@click="done"
							>
								{{ doneLabel }}
							</Button>
						</div>
					</aside>
				</div>

				<!-- a phone or tablet: the same in one bar, and in full on a tap -->
				<footer
					v-if="!isDesktop"
					class="safe-bottom shrink-0 border-t border-outline-gray-2 bg-surface-base px-4 py-2.5"
				>
					<p v-if="saveError" role="alert" class="pb-2 text-sm text-ink-red-7">
						{{ saveError }}
					</p>
					<div class="flex items-center gap-3">
						<button
							v-if="lines.length || kept"
							type="button"
							class="tap flex min-w-0 flex-1 items-center gap-2 text-left"
							aria-label="See what is picked"
							@click="cartOpen = true"
						>
							<span class="flex min-w-0 flex-col">
								<span class="flex items-center gap-1 text-sm text-ink-gray-6"
									>{{ countText }} <LucideChevronUp class="size-4"
								/></span>
								<span
									class="truncate text-lg font-bold leading-tight tabular-nums"
									:class="problem ? 'text-ink-red-7' : 'text-ink-gray-9'"
									>{{
										problem ? "Quantity or rate missing" : exactMoney(total)
									}}</span
								>
							</span>
						</button>
						<span v-else class="min-w-0 flex-1 text-sm text-ink-gray-6"
							>Nothing picked yet</span
						>
						<Button
							variant="solid"
							size="lg"
							class="btn-lg min-w-28 shrink-0"
							:loading="saving"
							:disabled="blocked"
							@click="done"
						>
							{{ doneLabel }}
						</Button>
					</div>
				</footer>

				<BottomSheet
					v-if="!isDesktop"
					v-model="cartOpen"
					:title="cartTitle"
					:subtitle="[countText, totalQty].filter(Boolean).join(' · ')"
				>
					<ProductCart
						:lines="lines"
						:qty-needed="deal"
						class="pb-4"
						@change="changeLine"
						@remove="removeLine"
					/>
					<p v-if="kept" class="px-5 pb-4 text-sm text-ink-gray-6">{{ keptText }}</p>
					<template #footer>
						<div
							class="flex items-baseline justify-between gap-3 border-t border-outline-gray-1 px-5 py-3"
						>
							<span class="text-sm text-ink-gray-6">{{
								problem || "Total, excl. tax"
							}}</span>
							<span class="text-xl font-bold tabular-nums text-ink-gray-9">{{
								exactMoney(total)
							}}</span>
						</div>
					</template>
				</BottomSheet>
				<BottomSheet v-model="leaving" title="Save the changes?">
					<p class="px-5 pb-5 text-base text-ink-gray-7">
						{{ problem || "The products were changed and are not saved yet." }}
					</p>
					<template #footer>
						<div class="flex gap-2 border-t border-outline-gray-1 px-5 py-3">
							<Button size="lg" class="btn-lg flex-1" @click="discard"
								>Discard</Button
							>
							<Button
								variant="solid"
								size="lg"
								class="btn-lg flex-1"
								@click="problem ? (leaving = false) : done()"
								>{{ problem ? "Keep editing" : "Save" }}</Button
							>
						</div>
					</template>
				</BottomSheet>
				<ItemSheet v-model="itemOpen" :row="item" />
				<BarcodeScanner v-model="scanning" @code="(code) => (text = code)" />
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
// The products of a lead or deal, picked like on the Stock page: search or tap the chips, open a colour,
// and type the quantity and rate beside the dia. The lines so far stay on the right on a laptop, in the
// bottom bar on a phone. v-model:lines changes at once; with `save` (a record already made) nothing is
// kept until that function has saved it.
import { Button } from "frappe-ui";
import { computed, nextTick, reactive, ref, watch } from "vue";
import BarcodeScanner from "@/components/BarcodeScanner.vue";
import BottomSheet from "@/components/BottomSheet.vue";
import ItemSheet from "@/components/ItemSheet.vue";
import ProductCart from "@/components/ProductCart.vue";
import ProductDia from "@/components/ProductDia.vue";
import StockChips from "@/components/StockChips.vue";
import StockRow from "@/components/StockRow.vue";
import VoiceSearch from "@/components/VoiceSearch.vue";
import { isDesktop } from "@/desktop";
import { errorText, get } from "@/utils/api";
import { hasRate } from "@/utils/cart";
import { exactMoney, quantity } from "@/utils/format";
import { lineAmount, shortDate, unitLabel } from "@/utils/quickDeal";
import { recentStock, rememberStock } from "@/utils/recentStock";

const open = defineModel({ type: Boolean, default: false });
const lines = defineModel("lines", { type: Array, required: true });
const props = defineProps({
	title: { type: String, default: "Add products" },
	// the ERPNext customer, whose fabrics bought before come first
	customer: { type: String, default: "" },
	subtitle: { type: String, default: "" },
	// a deal: every line needs its quantity and a rate above zero
	deal: { type: Boolean, default: false },
	// what the lines are for: "deal", "order"… heads the list of what is picked
	on: { type: String, default: "" },
	// saves the lines of a record already made; the picker closes once it is done
	save: { type: Function, default: null },
	// lines the picker can't show: they stay on the record
	kept: { type: Number, default: 0 },
});

// a fabric's first colours, the most ordered; the rest on request
const FIRST = 8;
const text = ref("");
const picked = reactive({ fabric: "", colour: "", dia: "" });
const stockOnly = ref(false);
const chips = ref({});
const cards = ref([]);
const more = ref(false);
const loading = ref(false);
const error = ref("");
const expanded = reactive({});
// the open colour, and {colour: its dias, or why they didn't load}
const opened = ref("");
const openPart = ref(null);
const dias = reactive({});
const scanning = ref(false);
const cartOpen = ref(false);
const itemOpen = ref(false);
const item = ref(null);
const leaving = ref(false);
const saving = ref(false);
const saveError = ref("");
const searchBox = ref(null);
let before = "";
let timer = null;
let asked = 0;
let fromChips = false;

// --- the list ------------------------------------------------------------------------------------

const same = (one, other) => (one || "").toUpperCase() === (other || "").toUpperCase();
const keyOf = (row) => [row.fabric, row.uom, row.colour].join("|").toUpperCase();

// a card is one fabric, or a list of rows of many ("My recent"), which has no unit of its own
function cardOf(card) {
	const key = card.title || `${card.fabric}|${card.uom}`;
	const rows = card.rows.map((row) => {
		const full = { fabric: card.fabric, uom: card.uom, ...row };
		return { ...full, key: keyOf(full), at: `${key}>${keyOf(full)}` };
	});
	return {
		key,
		title: card.title || card.fabric,
		uom: card.title ? "" : card.uom,
		colours: card.colours,
		inStock: card.in_stock_colours,
		last: card.last,
		read: rows.length,
		rows,
	};
}
const shown = computed(() =>
	cards.value
		.map((card) => ({
			...card,
			all: Boolean(expanded[card.key]),
			rows: stockOnly.value ? card.rows.filter((row) => row.available > 0) : card.rows,
		}))
		.filter((card) => card.rows.length)
);
const heading = computed(() => {
	if (loading.value) return "Loading…";
	if (!text.value.trim())
		return cards.value.some((card) => card.last) ? "Bought by this customer first" : "";
	return cards.value.length ? "Most ordered first" : "";
});
const emptyText = computed(() => {
	if (cards.value.length)
		return "None of these is in stock. Turn off “In stock only” to see them.";
	if (text.value.trim())
		return `No product matches “${text.value.trim()}”. Check the spelling, or try fewer words.`;
	return "Search a fabric, a colour, a dia or an item code.";
});

async function load(start = 0) {
	clearTimeout(timer);
	const ask = ++asked;
	const words = text.value.trim();
	loading.value = true;
	error.value = "";
	try {
		const result = words ? await search(words, start) : await home();
		if (ask !== asked) return;
		const found = result.cards.filter((card) => card.rows.length).map(cardOf);
		cards.value = start ? [...cards.value, ...found] : found;
		more.value = result.more;
		// one colour found (a scanned label, a full search): its dias show at once
		if (words && !start && found.length === 1 && found[0].rows.length === 1)
			openRow(found[0].rows[0]);
	} catch (e) {
		if (ask !== asked) return;
		if (!start) cards.value = [];
		error.value = errorText(e, "The products couldn't be loaded. Try again.");
	} finally {
		if (ask === asked) loading.value = false;
	}
}

async function search(words, start) {
	const result = await get("sales_one.api.deal_capture.get_deal_fabrics", {
		customer: props.customer || undefined,
		text: words,
		start,
	});
	return { cards: result.fabrics, more: result.more };
}

// before a search: what this customer bought, then the Stock page's own lists
async function home() {
	const pairs = recentStock();
	const [bought, recent, saved] = await Promise.all([
		props.customer
			? get("sales_one.api.deal_capture.get_deal_fabrics", { customer: props.customer })
			: { fabrics: [] },
		pairs.length
			? get("sales_one.api.stock.get_recent_stock", { pairs: JSON.stringify(pairs) })
			: [],
		get("sales_one.api.stock.get_saved_stock"),
	]);
	return {
		cards: [
			...bought.fabrics,
			{ title: "My recent", rows: recent },
			{ title: "Favourites", rows: saved.favourites },
			{ title: "Frequently searched", rows: saved.frequent },
		],
		more: false,
	};
}

// a chip searches at once; the same chip again takes it back off
function pick(kind, name) {
	picked[kind] = picked[kind] === name ? "" : name;
	const words = [picked.fabric, picked.colour, picked.dia].filter(Boolean).join(" ");
	fromChips = words !== text.value;
	text.value = words;
}

// --- one colour ----------------------------------------------------------------------------------

function openRow(row) {
	opened.value = row.at;
	if (!dias[row.key]?.rows) loadDias(row);
}

async function toggle(row) {
	if (opened.value === row.at) return (opened.value = "");
	openRow(row);
	rememberStock(row.fabric, row.colour);
	await nextTick();
	openPart.value?.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

async function loadDias(row) {
	delete dias[row.key];
	try {
		const result = await get("sales_one.api.deal_capture.get_deal_colour", {
			fabric: row.fabric,
			colour: row.colour || undefined,
			uom: row.uom,
			customer: props.customer || undefined,
		});
		dias[row.key] = { rows: result.dias };
	} catch (e) {
		dias[row.key] = { error: errorText(e, "The dias couldn't be loaded.") };
	}
}

function showItem(row, dia) {
	item.value = {
		name: dia.name,
		item_name: dia.item_name,
		commercial_name: row.fabric,
		stock_uom: row.uom,
	};
	itemOpen.value = true;
}

// --- the lines -----------------------------------------------------------------------------------

const indexOf = (code) => lines.value.findIndex((line) => line.item_code === code);
const lineOf = (code) => lines.value[indexOf(code)] || null;

function add(row, dia, typed) {
	lines.value = [
		...lines.value,
		{
			item_code: dia.name,
			item_name: dia.item_name,
			description: dia.description || "",
			fabric: row.fabric,
			colour: row.colour || "",
			hex: row.hex || null,
			width: dia.width || "",
			uom: row.uom,
			available: dia.available || 0,
			last_billed: dia.last_billed || null,
			...typed,
		},
	];
}
function changeLine(index, change) {
	lines.value = lines.value.map((line, at) => (at === index ? { ...line, ...change } : line));
}
function removeLine(index) {
	lines.value = lines.value.filter((_line, at) => at !== index);
}

// "300 kg added", on the colour's row
function addedTo(row) {
	const own = lines.value.filter(
		(line) =>
			same(line.fabric, row.fabric) &&
			same(line.colour, row.colour) &&
			same(line.uom, row.uom)
	);
	if (!own.length) return "";
	const qty = own.reduce((sum, line) => sum + (Number(line.qty) || 0), 0);
	return qty ? `${quantity(qty, unitLabel(row.uom))} added` : "Added";
}
const usualRate = (row) =>
	lines.value.filter((line) => same(line.fabric, row.fabric) && same(line.uom, row.uom)).at(-1)
		?.rate ?? null;

const total = computed(() => lines.value.reduce((sum, line) => sum + lineAmount(line), 0));
// "450 kg + 20 Pcs"
const totalQty = computed(() => {
	const units = {};
	for (const line of lines.value) {
		const unit = unitLabel(line.uom);
		if (Number(line.qty) > 0) units[unit] = (units[unit] || 0) + Number(line.qty);
	}
	return Object.entries(units)
		.map(([unit, qty]) => quantity(qty, unit))
		.join(" + ");
});
const countText = computed(
	() => `${lines.value.length} ${lines.value.length === 1 ? "product" : "products"}`
);
const cartTitle = computed(() => `On this ${props.on || (props.deal ? "deal" : "lead")}`);
const keptText = computed(() =>
	props.kept === 1
		? "1 more line has no stock item to show here. It stays as it is."
		: `${props.kept} more lines have no stock item to show here. They stay as they are.`
);
const problem = computed(() => {
	if (props.deal && lines.value.some((line) => !(line.qty > 0)))
		return "Type the quantity of every product.";
	if (lines.value.some((line) => !hasRate(line, props.deal)))
		return "Type the rate of every product.";
	return "";
});

// --- closing -------------------------------------------------------------------------------------

const dirty = computed(() => Boolean(props.save) && JSON.stringify(lines.value) !== before);
const blocked = computed(() => Boolean(props.save) && (Boolean(problem.value) || !dirty.value));
const doneLabel = computed(() => (props.save ? "Save" : "Done"));

async function done() {
	leaving.value = false;
	if (props.save) {
		saving.value = true;
		saveError.value = "";
		try {
			await props.save();
		} catch (e) {
			saveError.value = errorText(e, "The products couldn't be saved. Try again.");
			return;
		} finally {
			saving.value = false;
		}
	}
	open.value = false;
}

function back() {
	if (saving.value) return;
	if (dirty.value) leaving.value = true;
	else open.value = false;
}

function discard() {
	leaving.value = false;
	open.value = false;
}

watch(lines, () => (saveError.value = ""));

watch(text, () => {
	if (!fromChips) picked.fabric = picked.colour = picked.dia = "";
	fromChips = false;
	opened.value = "";
	clearTimeout(timer);
	timer = setTimeout(() => load(), text.value.trim() ? 300 : 0);
});

watch(open, async (value) => {
	clearTimeout(timer);
	if (!value) {
		asked++;
		cartOpen.value = false;
		return;
	}
	before = JSON.stringify(lines.value);
	saveError.value = "";
	opened.value = "";
	// the stock is read again each time the picker opens
	for (const key of Object.keys(dias)) delete dias[key];
	if (text.value !== searchFor) text.value = searchFor;
	searchFor = "";
	load();
	if (!chips.value.fabrics)
		get("sales_one.api.stock.get_stock_chips").then(
			(result) => (chips.value = result),
			// the chips are a shortcut: the search works without them
			() => {}
		);
	await nextTick();
	// a laptop types at once; a phone keeps its keyboard down to browse
	if (matchMedia("(pointer: fine)").matches) searchBox.value?.focus();
});

// find(code): opens on a scanned label's item
let searchFor = "";
defineExpose({
	find(code) {
		searchFor = code;
		open.value = true;
	},
});
</script>

<style scoped>
.picker-enter-active,
.picker-leave-active {
	transition: opacity var(--duration-base) var(--ease-standard),
		transform var(--duration-slow) var(--ease-standard);
}
.picker-enter-from,
.picker-leave-to {
	opacity: 0;
	transform: translateY(24px);
}
</style>
