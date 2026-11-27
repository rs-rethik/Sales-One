<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<main class="min-h-0 flex-1 overflow-y-auto">
			<div class="page-frame">
				<div class="page-col page-col-md flex flex-col gap-4 pb-10 pt-2">
					<div class="flex flex-col gap-1">
						<h1
							class="text-display font-semibold leading-tight tracking-tight text-ink-gray-9"
						>
							Catalogue and stock
						</h1>
						<p class="text-base text-ink-gray-6">
							Find an item to see how much is in each warehouse.
						</p>
					</div>

					<label class="relative flex items-center">
						<span class="sr-only">Item code or name</span>
						<LucideSearch
							class="pointer-events-none absolute left-3.5 size-5 text-ink-gray-5"
						/>
						<input
							ref="input"
							v-model="state.text"
							type="search"
							inputmode="search"
							enterkeyhint="search"
							autocomplete="off"
							placeholder="Item code or name, e.g. PC matte navy"
							class="search-input h-12 w-full rounded-field border border-outline-gray-2 bg-surface-base pl-11 pr-11 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0"
							@keydown.enter.prevent="search()"
						/>
						<button
							v-if="state.text"
							type="button"
							class="absolute right-2 grid size-8 place-items-center rounded-control text-ink-gray-5 hover:bg-surface-gray-2 active:bg-surface-gray-3 hover:text-ink-gray-8"
							aria-label="Clear search"
							@click="clear"
						>
							<LucideX class="size-4" />
						</button>
					</label>

					<section v-if="noAccess" class="panel flex flex-col gap-3 p-5">
						<span
							class="grid size-10 place-items-center rounded-field bg-surface-amber-2 text-ink-amber-8"
						>
							<LucideLock class="size-5" />
						</span>
						<div class="flex flex-col gap-1">
							<h2 class="text-lg font-semibold text-ink-gray-9">
								You can't see stock yet
							</h2>
							<p class="text-base text-ink-gray-6">
								Ask your manager to give your user the Sales User role, then try
								again.
							</p>
						</div>
					</section>

					<div
						v-else-if="!state.query"
						class="flex items-start gap-3 rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
					>
						<LucidePackageSearch class="mt-0.5 size-5 shrink-0 text-ink-gray-5" />
						<p>
							Type a few letters of the code or name. Words can be in any part of the
							name: <span class="font-medium text-ink-gray-8">matte navy</span> finds
							<span class="font-medium text-ink-gray-8">PC MATTE COLLAR NAVY</span>.
						</p>
					</div>

					<div
						v-else-if="loading && !state.rows.length"
						class="panel flex flex-col"
						aria-busy="true"
						aria-label="Searching"
					>
						<div
							v-for="n in 5"
							:key="n"
							class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
						>
							<div class="size-10 animate-pulse rounded-field bg-surface-gray-2" />
							<div class="flex flex-1 flex-col gap-1.5">
								<div class="h-4 w-2/3 animate-pulse rounded bg-surface-gray-2" />
								<div class="h-3 w-1/3 animate-pulse rounded bg-surface-gray-2" />
							</div>
						</div>
					</div>

					<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
						<p class="text-base text-ink-gray-8">{{ error }}</p>
						<Button @click="search()">Try again</Button>
					</div>

					<p
						v-else-if="!state.rows.length"
						class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
					>
						No stock item matches “{{ state.query }}”. Check the spelling, or try fewer
						words.
					</p>

					<template v-else>
						<ul
							class="panel flex flex-col"
							:aria-label="`Items matching ${state.query}`"
						>
							<li
								v-for="row in state.rows"
								:key="row.name"
								class="border-t border-outline-gray-1 first:border-t-0"
							>
								<button
									type="button"
									class="flex w-full items-center gap-3 px-4 py-3 text-left transition-colors first:rounded-t-[14px] hover:bg-surface-gray-1 active:bg-surface-gray-2"
									@click="shown = row.name"
								>
									<ItemThumb :image="row.image" />
									<span class="flex min-w-0 flex-1 flex-col">
										<span
											class="line-clamp-2 text-base leading-snug text-ink-gray-9"
											>{{ row.item_name || row.name }}</span
										>
										<span class="truncate text-sm text-ink-gray-6">{{
											row.name
										}}</span>
									</span>
									<span class="flex w-24 shrink-0 flex-col items-end text-right">
										<template v-if="row.in_stock > 0">
											<span
												class="text-base font-semibold tabular-nums"
												:class="
													row.available
														? 'text-ink-gray-9'
														: 'text-ink-amber-8'
												"
												>{{ quantity(row.available, row.stock_uom) }}</span
											>
											<span class="text-sm text-ink-gray-6">{{
												row.available ? "available" : "all held"
											}}</span>
										</template>
										<span v-else class="text-sm text-ink-gray-5"
											>No stock</span
										>
									</span>
									<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
								</button>
							</li>
						</ul>
						<Button
							v-if="state.more"
							variant="subtle"
							size="lg"
							class="self-center btn-round"
							:loading="loading"
							@click="search(state.rows.length)"
						>
							Show more items
						</Button>
					</template>
				</div>
			</div>
		</main>
		<StockSheet v-model="shown" />
	</div>
</template>

<script>
import { reactive } from "vue";

// The last search stays when the rep switches to Today and back.
const state = reactive({ text: "", query: "", rows: [], more: false });
</script>

<script setup>
import { Button } from "frappe-ui";
import { onBeforeUnmount, ref, watch } from "vue";
import { useRoute } from "vue-router";
import ItemThumb from "@/components/ItemThumb.vue";
import StockSheet from "@/components/StockSheet.vue";
import { errorText, get } from "@/utils/api";
import { quantity } from "@/utils/format";

const loading = ref(false);
const error = ref("");
const noAccess = ref(false);
const route = useRoute();
// opened from search with an item: show its stock straight away
const shown = ref(route.query.item || null);
const input = ref(null);
let timer = null;
let latest = 0;

async function search(start = 0) {
	clearTimeout(timer);
	const text = state.text.trim();
	if (!text) {
		Object.assign(state, { query: "", rows: [], more: false });
		return;
	}
	const ticket = ++latest;
	loading.value = true;
	error.value = "";
	if (!start) state.query = text;
	try {
		const result = await get("sales_one.api.stock.search_items", { text, start });
		if (ticket !== latest) return; // the rep typed on: an older answer
		state.rows = start ? [...state.rows, ...result.rows] : result.rows;
		state.more = result.more;
	} catch (e) {
		if (ticket !== latest) return;
		noAccess.value = e?.exc_type === "PermissionError";
		error.value = errorText(e, "The search didn't work. Check your connection and try again.");
	} finally {
		if (ticket === latest) loading.value = false;
	}
}

function clear() {
	state.text = "";
	search();
	input.value?.focus();
}

// Search as the rep types, once they pause.
watch(
	() => state.text,
	() => {
		clearTimeout(timer);
		timer = setTimeout(() => search(), 300);
	}
);
onBeforeUnmount(() => clearTimeout(timer));
</script>

<style scoped>
.search-input::-webkit-search-cancel-button {
	display: none;
}
</style>
