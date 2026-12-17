<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody title="Stock" width="md" hero>
			<template #actions>
				<router-link
					v-if="!noAccess"
					:to="{ name: 'StockRequests' }"
					class="tap grid size-9 shrink-0 place-items-center rounded-pill bg-surface-gray-2 text-ink-gray-8"
					aria-label="My requests"
				>
					<LucideClipboardList class="size-5" />
				</router-link>
				<!-- on a phone the ＋ sits here, not floating over the rows (BottomBar) -->
				<button
					type="button"
					class="grid size-9 shrink-0 place-items-center rounded-pill bg-brand text-white transition-transform active:scale-95 md:hidden"
					aria-label="Create"
					@click="openNew()"
				>
					<LucidePlus class="size-5" />
				</button>
			</template>

			<!-- the search box, with Ask AI beside it: the two ways to find stock -->
			<div class="flex items-center gap-2">
				<label class="relative flex min-w-0 flex-1 items-center">
					<span class="sr-only">Search item</span>
					<LucideSearch
						class="pointer-events-none absolute left-3 size-4 text-ink-gray-5"
					/>
					<input
						ref="input"
						v-model="state.text"
						type="search"
						inputmode="search"
						enterkeyhint="search"
						autocomplete="off"
						:placeholder="
							listening ? 'Listening… say a name, colour or dia' : 'Try “mars navy”'
						"
						class="search-input h-12 w-full rounded-field border border-transparent bg-surface-gray-2 pl-10 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0"
						:class="canListen && state.text ? 'pr-[4.75rem]' : 'pr-10'"
						@keydown.enter.prevent="load()"
					/>
					<button
						v-if="state.text"
						type="button"
						class="absolute grid size-8 place-items-center rounded-control text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-8 active:bg-surface-gray-3"
						:class="canListen ? 'right-10' : 'right-1'"
						aria-label="Clear search"
						@click="clear"
					>
						<LucideX class="size-4" />
					</button>
					<!-- search by voice: tap, speak, and the words fill the box -->
					<button
						v-if="canListen"
						type="button"
						class="absolute right-1 grid size-8 place-items-center rounded-full"
						:class="
							listening
								? 'bg-surface-red-2 text-ink-red-6'
								: 'text-ink-gray-6 hover:bg-surface-gray-3'
						"
						:aria-label="listening ? 'Stop listening' : 'Search by voice'"
						:aria-pressed="listening"
						@click="toggleVoice"
					>
						<span
							v-if="listening"
							class="voice-ring absolute inset-0 rounded-full"
							aria-hidden="true"
						/>
						<LucideMic class="relative size-4" />
					</button>
				</label>
				<router-link
					v-if="boot.has_jarvis"
					:to="{ name: 'StockAsk' }"
					class="tap flex h-12 shrink-0 items-center gap-1.5 rounded-field bg-brand-soft px-3.5 text-sm font-semibold text-brand-ink"
				>
					<LucideSparkles class="size-4" aria-hidden="true" /> Ask AI
				</router-link>
			</div>
			<p
				v-if="voiceError"
				role="alert"
				class="-mt-2 flex items-center gap-2 rounded-field bg-surface-gray-2 px-3 py-2 text-sm text-ink-gray-8"
			>
				<LucideMicOff class="size-4 shrink-0 text-ink-gray-6" />
				{{ voiceError }}
			</p>

			<!-- a weak signal: the last figures this phone read, and when -->
			<p
				v-if="state.stale && !noAccess"
				role="status"
				class="flex items-center gap-2 rounded-field bg-surface-amber-2 px-3 py-2 text-sm text-ink-amber-8"
			>
				<LucideTriangleAlert class="size-4 shrink-0" aria-hidden="true" />
				<span class="min-w-0 flex-1">No connection. Figures as of {{ asOf }}.</span>
				<button type="button" class="tap shrink-0 font-semibold underline" @click="load()">
					Retry
				</button>
			</p>
			<div v-if="!noAccess" class="-my-1.5 flex min-h-8 items-center justify-between gap-3">
				<!-- tick rows, over several searches, into one list to send to a customer -->
				<button
					type="button"
					class="flex min-h-8 items-center gap-1.5 text-xs font-medium"
					:class="stockList.ticking ? 'text-brand-ink' : 'text-ink-gray-8'"
					:aria-pressed="stockList.ticking"
					@click="stockList.ticking = !stockList.ticking"
				>
					<LucideListChecks class="size-4" aria-hidden="true" />
					{{ stockList.ticking ? "Tap rows to tick" : "Tick to share" }}
				</button>
				<!-- how fresh the numbers are, and a way to read them again -->
				<button
					v-if="updatedText && !state.stale"
					type="button"
					class="flex min-h-8 items-center gap-1.5 text-xs text-ink-gray-6 hover:text-ink-gray-8"
					:disabled="loading"
					@click="load()"
				>
					{{ updatedText }}
					<LucideRefreshCw class="size-3.5" :class="loading && 'animate-spin'" />
					<span class="font-medium text-ink-gray-8">Refresh</span>
				</button>
			</div>

			<!-- the quick chips: before a search, and above a search they made, to add or change one -->
			<StockChips
				v-if="!noAccess && (chipSearch || !state.text.trim())"
				:chips="state.chips"
				:picked="picked"
				:grid="!state.text.trim()"
				@pick="pick"
			/>

			<section v-if="noAccess" class="panel flex flex-col gap-3 p-5">
				<span
					class="grid size-10 place-items-center rounded-field bg-surface-amber-2 text-ink-amber-8"
				>
					<LucideLock class="size-5" />
				</span>
				<div class="flex flex-col gap-1">
					<h2 class="text-lg font-semibold text-ink-gray-9">You can't see stock yet</h2>
					<p class="text-base text-ink-gray-6">
						Ask your manager to give your user the Sales User role, then try again.
					</p>
				</div>
			</section>

			<!-- nothing searched: what this Sales Person looked at last -->
			<template v-else-if="!state.text.trim()">
				<template v-for="list in homeLists" :key="list.title">
					<section class="panel flex flex-col overflow-hidden">
						<h2 class="px-4 py-3 text-base font-semibold text-ink-gray-9">
							{{ list.title }}
						</h2>
						<div class="flex flex-col border-t border-outline-gray-1">
							<StockRow
								v-for="row in list.rows"
								:key="`${row.fabric}/${row.colour}`"
								:row="row"
								:starred="isStarred(row.fabric, row.colour)"
								:ticked="
									stockList.ticking ? inStockList(row.fabric, row.colour) : null
								"
								with-fabric
								@tick="tick(row, row)"
								@open="openRow(row, row)"
								@action="(kind) => act(kind, row, row)"
							/>
						</div>
					</section>
				</template>
				<p
					v-if="!homeLists.length && !state.chips.fabrics.length"
					class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
				>
					Search a fabric, a colour, a dia or a batch number.
				</p>
			</template>

			<div
				v-else-if="loading && !state.fabrics.length"
				class="flex flex-col gap-2"
				aria-busy="true"
				aria-label="Loading stock"
			>
				<div class="panel flex flex-col gap-3 p-4">
					<div class="h-5 w-1/2 animate-pulse rounded bg-surface-gray-2" />
					<div
						v-for="n in 5"
						:key="n"
						class="h-10 animate-pulse rounded-field bg-surface-gray-2"
					/>
				</div>
			</div>

			<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ error }}</p>
				<Button @click="load()">Try again</Button>
			</div>

			<p
				v-else-if="!state.fabrics.length"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				No stock item matches “{{ state.query }}”. Check the spelling, or try fewer words.
			</p>

			<!-- one colour found, and none of it to sell -->
			<StockOut
				v-else-if="outCard"
				:card="outCard"
				@open="(row) => openRow(outCard, row || outCard.rows[0])"
				@action="(kind, row) => act(kind, outCard, row)"
				@tick="(row) => tick(outCard, row)"
			/>

			<template v-else>
				<FabricCard
					v-for="card in state.fabrics"
					:key="`${card.fabric}/${card.uom}`"
					:card="card"
					@open="(row) => openRow(card, row)"
					@action="(kind, row) => act(kind, card, row)"
					@tick="(row) => tick(card, row)"
				/>
				<p v-if="!stockList.ticking" class="text-center text-xs text-ink-gray-6">
					Swipe a row to the left for Favourites, WhatsApp, quote and order.
				</p>
				<Button
					v-if="state.more"
					variant="subtle"
					size="lg"
					class="btn-round self-center"
					:loading="loading"
					@click="load(state.fabrics.length)"
				>
					Show more fabrics
				</Button>
			</template>
		</PageBody>
		<!-- your stock list: what is ticked so far, whatever the search shows now -->
		<div
			v-if="stockList.ticking || stockList.lines.length"
			class="flex shrink-0 items-center gap-3 border-t border-outline-gray-2 bg-surface-base px-4 py-2.5"
			role="region"
			aria-label="Your stock list"
		>
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="text-sm font-semibold text-ink-gray-9">{{ listCount }}</span>
				<button
					v-if="stockList.lines.length"
					type="button"
					class="self-start text-xs text-ink-gray-6 underline"
					@click="clearStockList()"
				>
					Clear list
				</button>
				<span v-else class="text-xs text-ink-gray-6">Tap a colour row to tick it</span>
			</span>
			<Button
				v-if="stockList.lines.length"
				variant="solid"
				size="lg"
				class="btn-round shrink-0"
				@click="router.push({ name: 'StockShare' })"
			>
				Share stock list
			</Button>
			<Button v-else size="lg" class="btn-round shrink-0" @click="stockList.ticking = false">
				Cancel
			</Button>
		</div>
		<ColourSheet v-model="colour" @item="pickDia" @listed="stockList.ticking = true" />
		<StockSheet v-model="shown" :batch="shownBatch" />
	</div>
</template>

<script>
import { reactive } from "vue";

// The search and its cards stay when the Sales Person switches tabs and back.
const state = reactive({
	text: "",
	query: "",
	fabrics: [],
	more: false,
	loadedAt: 0,
	chips: { fabrics: [], colours: [], dias: [] },
	recent: [],
	favourites: [],
	frequent: [],
	// the figures are the last this phone read, not today's
	stale: false,
});
</script>

<script setup>
// The Stock tab answers "do we have this fabric in this colour, and how much?": a search (typed,
// spoken or from the quick chips) gives one card per fabric with its colours, most ordered first.
// A colour opens its dias (ColourSheet), a dia its warehouses and batches (StockSheet).
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, onBeforeUnmount, reactive as local, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import ColourSheet from "@/components/ColourSheet.vue";
import FabricCard from "@/components/FabricCard.vue";
import PageBody from "@/components/PageBody.vue";
import StockChips from "@/components/StockChips.vue";
import StockOut from "@/components/StockOut.vue";
import StockRow, { closeStockRows } from "@/components/StockRow.vue";
import StockSheet from "@/components/StockSheet.vue";
import { boot } from "@/boot";
import { openCompose, openNew } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { recentStock, rememberStock } from "@/utils/recentStock";
import { keepStock, keptStock } from "@/utils/stockCache";
import {
	MAX_LINES,
	clearStockList,
	inStockList,
	stockList,
	toggleStockLine,
} from "@/utils/stockList";
import { requestRoute } from "@/utils/stockRequest";
import { shareText } from "@/utils/stockShare";
import { isStarred, setStars, toggleStar } from "@/utils/stockStars";
import { toast } from "@/utils/toast";
import { canListen, useVoice } from "@/utils/voice";

const HOME = "home";
const loading = ref(false);
const error = ref("");
const noAccess = ref(false);
const route = useRoute();
const router = useRouter();
// opened from search with an item: show its stock straight away
const shown = ref(route.query.item || null);
// the batch a search found: the drawer opens on it
const shownBatch = ref(null);
// the colour row whose dias show
const colour = ref(null);
// the chips that made the search: a fabric, a colour and a dia narrow it together
const picked = local({ fabric: "", colour: "", dia: "" });
const chipSearch = computed(
	() => Boolean(picked.fabric || picked.colour || picked.dia) && Boolean(state.text.trim())
);
const input = ref(null);
let timer = null;
let logTimer = null;
let latest = 0;

// the lists under the chips, the ones with rows
const homeLists = computed(() =>
	[
		{ title: "My recent", rows: state.recent },
		{ title: "Favourites", rows: state.favourites },
		{ title: "Frequently searched", rows: state.frequent },
	].filter((list) => list.rows.length)
);
// "mars wine" found one colour with nothing to sell: it gets the large card and the other colours
const outCard = computed(() => {
	const [card, more] = state.fabrics;
	return card && !more && card.rows.length === 1 && card.rows[0].status === "Out" ? card : null;
});
const asOf = computed(() => {
	const read = dayjs(state.loadedAt);
	return read.isSame(dayjs(now.value), "day")
		? read.format("h:mm A")
		: read.format("D MMM, h:mm A");
});

// "Updated 2 min ago": how fresh the numbers are, ticking while the page is open
const now = ref(Date.now());
const clock = setInterval(() => (now.value = Date.now()), 30000);
const updatedText = computed(() => {
	if (!state.loadedAt) return "";
	const minutes = Math.floor((now.value - state.loadedAt) / 60000);
	if (minutes < 1) return "Updated just now";
	if (minutes < 60) return `Updated ${minutes} min ago`;
	return `Updated ${dayjs(state.loadedAt).format("h:mm A")}`;
});

// a read failed: the last figures this phone read for the same search show, marked with their time
function failed(e, name, show) {
	noAccess.value = e?.exc_type === "PermissionError";
	const kept = noAccess.value ? null : keptStock(name);
	if (kept) {
		show(kept.data);
		state.loadedAt = kept.at;
		state.stale = true;
		return;
	}
	error.value = errorText(
		e,
		"The stock couldn't be loaded. Check your connection and try again."
	);
}

async function load(start = 0) {
	clearTimeout(timer);
	const text = state.text.trim();
	if (!text) return loadHome();
	const ticket = ++latest;
	loading.value = true;
	error.value = "";
	try {
		const result = await get("sales_one.api.stock.get_stock_board", { text, start });
		if (ticket !== latest) return; // typed on: an older answer
		showBoard(text, result, start);
		state.stale = false;
		if (!start) {
			state.loadedAt = Date.now();
			keepStock(text, result);
			logSoon(text, result.fabrics.length);
		}
		now.value = Date.now();
	} catch (e) {
		if (ticket === latest && !start) failed(e, text, (kept) => showBoard(text, kept, 0));
		else if (ticket === latest) toast.error("More fabrics couldn't be loaded. Try again.");
	} finally {
		if (ticket === latest) loading.value = false;
	}
}

function showBoard(text, result, start) {
	state.query = text;
	state.fabrics = start ? [...state.fabrics, ...result.fabrics] : result.fabrics;
	state.more = result.more;
}

function showHome({ chips, recent, saved }) {
	state.chips = chips;
	state.recent = recent;
	state.favourites = saved.favourites;
	state.frequent = saved.frequent;
	setStars(saved.starred);
}

// the page before a search: the chips, and today's numbers for the rows opened last, the starred
// rows and the rows every Sales Person opens most
async function loadHome() {
	const ticket = ++latest;
	loading.value = false;
	error.value = "";
	state.fabrics = [];
	try {
		const pairs = recentStock();
		const [chips, recent, saved] = await Promise.all([
			get("sales_one.api.stock.get_stock_chips"),
			pairs.length
				? get("sales_one.api.stock.get_recent_stock", { pairs: JSON.stringify(pairs) })
				: [],
			get("sales_one.api.stock.get_saved_stock"),
		]);
		if (ticket !== latest) return;
		showHome({ chips, recent, saved });
		keepStock(HOME, { chips, recent, saved });
		state.stale = false;
		state.loadedAt = Date.now();
		now.value = Date.now();
	} catch (e) {
		if (ticket === latest) failed(e, HOME, showHome);
	}
}

// The search log (sales_one/stock_saved.py) ranks the chips and Frequently searched. A search counts
// once it has stayed on the screen, not for each pause while typing; an opened row counts at once.
function logSoon(text, found) {
	clearTimeout(logTimer);
	logTimer = setTimeout(() => log({ text, found }), 2000);
}

function log(entry) {
	clearTimeout(logTimer);
	// the log is for ranking: a line that fails to save is not the Sales Person's problem
	post("sales_one.api.stock.log_stock_search", entry).catch(() => {});
}

// set while a chip fills the search box, so the watcher keeps the chips picked
let fromChips = false;

// a chip searches at once; the same chip again takes it back off
function pick(kind, name) {
	picked[kind] = picked[kind] === name ? "" : name;
	fromChips = true;
	state.text = [picked.fabric, picked.colour, picked.dia].filter(Boolean).join(" ");
}

function openRow(card, row) {
	rememberStock(card.fabric, row.colour);
	log({ text: state.text.trim(), fabric: card.fabric, colour: row.colour });
	shownBatch.value = row.batch_no || null;
	if (row.batch_item || row.item) shown.value = row.batch_item || row.item;
	else colour.value = { ...row, fabric: card.fabric, uom: card.uom };
}

// "3 selected · 2 fabrics"
const listCount = computed(() => {
	const lines = stockList.lines.length;
	if (!lines) return "Your stock list";
	const fabrics = new Set(stockList.lines.map((line) => line.fabric)).size;
	return `${lines} selected · ${fabrics} ${fabrics === 1 ? "fabric" : "fabrics"}`;
});

function tick(card, row) {
	const line = { fabric: card.fabric, colour: row.colour, uom: card.uom, hex: row.hex };
	if (!toggleStockLine(line)) toast.error(`A stock list holds ${MAX_LINES} lines.`);
}

// what a swiped row's buttons do
async function act(kind, card, row) {
	if (kind === "star") return star(card.fabric, row.colour);
	if (kind === "enquiry" || kind === "mto") {
		return router.push(requestRoute(kind, { fabric: card.fabric, colour: row.colour }));
	}
	if (kind === "whatsapp") {
		const group = { fabric: card.fabric, uom: card.uom, rows: [row] };
		return openCompose("whatsapp", { text: shareText([group]) });
	}
	const page = kind === "order" ? "NewOrder" : "NewQuotation";
	// one item behind the row goes straight to the form; several dias ask which one first
	if (row.item) return router.push({ name: page, query: { item: row.item } });
	const pick = kind === "order" ? "add it to the order" : "add it to the quotation";
	colour.value = { ...row, fabric: card.fabric, uom: card.uom, pick, page };
}

async function star(fabric, name) {
	try {
		const starred = await toggleStar(fabric, name);
		toast.success(starred ? "Added to Favourites" : "Taken off Favourites");
		const saved = await get("sales_one.api.stock.get_saved_stock");
		state.favourites = saved.favourites;
		state.frequent = saved.frequent;
	} catch (e) {
		toast.error(errorText(e, "Favourites couldn't be changed. Try again."));
	}
}

// a dia of the colour sheet: its stock, or the form the swipe asked for
function pickDia(item) {
	const page = colour.value?.page;
	if (!page) return (shown.value = item);
	colour.value = null;
	router.push({ name: page, query: { item } });
}

// a spoken search fills the box like typed text
const {
	listening,
	error: voiceError,
	toggle,
} = useVoice((words) => {
	state.text = words;
});

function toggleVoice() {
	if (!listening.value) state.text = "";
	toggle();
}

function clear() {
	state.text = "";
	input.value?.focus();
}

// search as the Sales Person types, once they pause; typed words let go of the chips
watch(
	() => state.text,
	() => {
		if (!fromChips) picked.fabric = picked.colour = picked.dia = "";
		fromChips = false;
		closeStockRows();
		clearTimeout(timer);
		clearTimeout(logTimer);
		timer = setTimeout(() => load(), state.text.trim() ? 300 : 0);
	}
);
// coming back to the tab: what was there shows at once; numbers older than a minute are read again
// opened from a "back in stock" notification: search that fabric and colour once; the link is then
// dropped, so coming back to the tab keeps the Sales Person's own search
const fromBell = route.query.q ? String(route.query.q) : "";
if (fromBell) router.replace({ name: route.name, query: {} });
if (fromBell && fromBell !== state.text) state.text = fromBell;
else if (!state.loadedAt || Date.now() - state.loadedAt > 60000) load();
onBeforeUnmount(() => {
	closeStockRows();
	clearTimeout(timer);
	clearTimeout(logTimer);
	clearInterval(clock);
});
</script>

<style scoped>
.search-input::-webkit-search-cancel-button {
	display: none;
}
</style>
