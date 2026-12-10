<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody title="Stock" :overline="updatedText" plain-overline width="md" hero>
			<template #actions>
				<Button
					variant="ghost"
					class="tap"
					aria-label="Refresh stock"
					:loading="loading && Boolean(state.rows.length)"
					@click="load()"
				>
					<template #icon><LucideRefreshCw class="size-4" /></template>
				</Button>
			</template>

			<label class="relative flex items-center">
				<span class="sr-only">Search item</span>
				<LucideSearch class="pointer-events-none absolute left-3 size-4 text-ink-gray-5" />
				<input
					ref="input"
					v-model="state.text"
					type="search"
					inputmode="search"
					enterkeyhint="search"
					autocomplete="off"
					:placeholder="
						listening
							? 'Listening… say a name, colour or dia'
							: 'Search name, colour, dia or batch'
					"
					class="search-input h-10 w-full rounded-field border border-transparent bg-surface-gray-2 pl-10 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0"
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
			<p
				v-if="voiceError"
				role="alert"
				class="-mt-2 flex items-center gap-2 rounded-field bg-surface-gray-2 px-3 py-2 text-sm text-ink-gray-8"
			>
				<LucideMicOff class="size-4 shrink-0 text-ink-gray-6" />
				{{ voiceError }}
			</p>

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

			<div
				v-else-if="loading && !state.rows.length"
				class="flex flex-col gap-2"
				aria-busy="true"
				aria-label="Loading stock"
			>
				<div v-for="n in 5" :key="n" class="panel flex items-center gap-3 p-3">
					<div class="size-12 animate-pulse rounded-field bg-surface-gray-2" />
					<div class="flex flex-1 flex-col gap-2">
						<div class="h-4 w-2/3 animate-pulse rounded bg-surface-gray-2" />
						<div class="grid grid-cols-2 gap-2">
							<div class="h-10 animate-pulse rounded-field bg-surface-gray-2" />
							<div class="h-10 animate-pulse rounded-field bg-surface-gray-2" />
						</div>
					</div>
				</div>
			</div>

			<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ error }}</p>
				<Button @click="load()">Try again</Button>
			</div>

			<p
				v-else-if="!state.rows.length"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				<template v-if="state.query">
					No stock item matches “{{ state.query }}”. Check the spelling, or try fewer
					words.
				</template>
				<template v-else>No stock items yet.</template>
			</p>

			<template v-else>
				<ul
					class="flex flex-col gap-2"
					:aria-label="state.query ? `Items matching ${state.query}` : 'Stock items'"
				>
					<li v-for="row in state.rows" :key="row.name" class="relative">
						<button
							type="button"
							class="panel flex w-full items-center gap-2.5 p-2.5 text-left transition-colors hover:bg-surface-gray-1 active:bg-surface-gray-2"
							@click="openItem(row)"
						>
							<ItemThumb :image="row.image" large />
							<span class="flex min-w-0 flex-1 flex-col gap-1.5">
								<span class="flex items-baseline gap-2">
									<span
										class="line-clamp-2 min-w-0 flex-1 text-sm font-semibold leading-snug text-ink-gray-9"
										>{{
											row.commercial_name || row.item_name || row.name
										}}</span
									>
									<!-- the unit once, here: "7,87,978.5 Nos" doesn't fit a chip on a phone -->
									<span class="shrink-0 text-xs text-ink-gray-5">{{
										row.stock_uom
									}}</span>
								</span>
								<!-- what tells one variant from the next: its colour and dia (width) -->
								<span
									v-if="row.color || row.width"
									class="flex min-w-0 flex-wrap items-center gap-1.5"
								>
									<span
										v-if="row.color"
										class="inline-flex max-w-full items-center gap-1 rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium text-ink-gray-8"
										><LucidePalette
											class="size-3 shrink-0 text-ink-gray-5"
											aria-hidden="true"
										/><span class="sr-only">Colour </span
										><span class="truncate">{{ row.color }}</span></span
									>
									<span
										v-if="row.width"
										class="inline-flex max-w-full items-center gap-1 rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-medium text-ink-gray-8"
										><LucideRuler
											class="size-3 shrink-0 text-ink-gray-5"
											aria-hidden="true"
										/><span class="text-ink-gray-5">Dia</span
										><span class="truncate tabular-nums">{{
											row.width
										}}</span></span
									>
								</span>
								<!-- found by its batch number: say which batch -->
								<span
									v-if="row.batch_no"
									class="flex min-w-0 items-center gap-1 text-xs text-ink-blue-8"
								>
									<LucideLayers class="size-3.5 shrink-0" aria-hidden="true" />
									<span class="min-w-0 break-words"
										>Batch <CodeText :text="row.batch_no"
									/></span>
								</span>
								<span class="grid grid-cols-2 gap-1.5 sm:max-w-sm">
									<span
										class="flex min-w-0 flex-col rounded-control bg-surface-gray-2 px-2 py-1"
									>
										<span class="truncate text-xs text-ink-gray-6"
											>In stock</span
										>
										<span
											class="truncate text-sm font-semibold tabular-nums text-ink-gray-9"
											>{{ quantity(row.in_stock) }}</span
										>
									</span>
									<span
										class="flex min-w-0 flex-col rounded-control px-2 py-1"
										:class="availableTone(row).box"
									>
										<span
											class="truncate text-xs"
											:class="availableTone(row).label"
											>{{ availableTone(row).text }}</span
										>
										<span
											class="truncate text-sm font-semibold tabular-nums"
											:class="availableTone(row).value"
											>{{ quantity(row.available) }}</span
										>
									</span>
								</span>
							</span>
							<LucideChevronRight
								class="size-4 shrink-0 text-ink-gray-4"
								aria-hidden="true"
							/>
						</button>
						<!-- a button may not hold another: the photo's zoom button lies over the card's photo -->
						<ItemThumb
							v-if="row.image"
							:image="row.image"
							large
							zoom
							:alt="row.commercial_name || row.item_name || row.name"
							class="absolute left-[calc(0.625rem+1px)] top-1/2 -translate-y-1/2"
						/>
					</li>
				</ul>
				<Button
					v-if="state.more"
					variant="subtle"
					size="lg"
					class="btn-round self-center"
					:loading="loading"
					@click="load(state.rows.length)"
				>
					Show more items
				</Button>
			</template>
		</PageBody>
		<StockSheet v-model="shown" :batch="shownBatch" />
	</div>
</template>

<script>
import { reactive } from "vue";

// The list stays when the Sales Person switches tabs and back.
const state = reactive({ text: "", query: "", rows: [], more: false, loadedAt: 0 });
</script>

<script setup>
// The Stock tab: every stock item as a card (photo, name, in stock and available over all
// warehouses), stock free to sell first. A card opens its warehouses (StockSheet).
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute } from "vue-router";
import CodeText from "@/components/CodeText.vue";
import ItemThumb from "@/components/ItemThumb.vue";
import PageBody from "@/components/PageBody.vue";
import StockSheet from "@/components/StockSheet.vue";
import { errorText, get } from "@/utils/api";
import { quantity } from "@/utils/format";
import { canListen, useVoice } from "@/utils/voice";

const loading = ref(false);
const error = ref("");
const noAccess = ref(false);
const route = useRoute();
// opened from search with an item: show its stock straight away
const shown = ref(route.query.item || null);
// the batch a search found: the drawer opens on it
const shownBatch = ref(null);
const input = ref(null);
let timer = null;
let latest = 0;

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

// available is the number to sell from: blue when there is some, amber when orders hold it all
function availableTone(row) {
	if (row.available > 0)
		return {
			box: "bg-surface-blue-1",
			label: "text-ink-blue-7",
			value: "text-ink-blue-8",
			text: "Available",
		};
	if (row.in_stock > 0)
		return {
			box: "bg-surface-amber-1",
			label: "text-ink-amber-8",
			value: "text-ink-amber-8",
			text: "All held",
		};
	return {
		box: "bg-surface-gray-2",
		label: "text-ink-gray-6",
		value: "text-ink-gray-5",
		text: "Available",
	};
}

async function load(start = 0) {
	clearTimeout(timer);
	const text = state.text.trim();
	const ticket = ++latest;
	loading.value = true;
	error.value = "";
	try {
		const result = await get("sales_one.api.stock.get_stock_list", {
			text: text || undefined,
			start,
		});
		if (ticket !== latest) return; // typed on: an older answer
		state.query = text;
		state.rows = start ? [...state.rows, ...result.rows] : result.rows;
		state.more = result.more;
		if (!start) state.loadedAt = Date.now();
		now.value = Date.now();
	} catch (e) {
		if (ticket !== latest) return;
		noAccess.value = e?.exc_type === "PermissionError";
		error.value = errorText(
			e,
			"The stock couldn't be loaded. Check your connection and try again."
		);
	} finally {
		if (ticket === latest) loading.value = false;
	}
}

function openItem(row) {
	shownBatch.value = row.batch_no || null;
	shown.value = row.name;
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

// search as the Sales Person types, once they pause
watch(
	() => state.text,
	() => {
		clearTimeout(timer);
		timer = setTimeout(() => load(), 300);
	}
);
// coming back to the tab: the kept list shows at once; numbers older than a minute are read again
if (!state.rows.length || Date.now() - state.loadedAt > 60000) load();
onBeforeUnmount(() => {
	clearTimeout(timer);
	clearInterval(clock);
});
</script>

<style scoped>
.search-input::-webkit-search-cancel-button {
	display: none;
}
</style>
