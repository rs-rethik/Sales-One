<template>
	<!-- the catalogue's category: one button, and × to go back to every category -->
	<div class="flex min-w-0 items-center gap-2">
		<button
			type="button"
			class="tap flex h-9 min-w-0 flex-1 items-center gap-2 rounded-pill border px-3 text-left text-sm font-medium transition-colors"
			:class="
				model
					? 'border-transparent bg-brand-soft text-brand-ink'
					: 'border-outline-gray-2 bg-surface-base text-ink-gray-8 hover:bg-surface-gray-2'
			"
			aria-haspopup="dialog"
			@click="openSheet"
		>
			<LucideLayoutGrid class="size-4 shrink-0" aria-hidden="true" />
			<span class="min-w-0 flex-1 truncate">{{
				model ? pretty(model) : "All categories"
			}}</span>
			<LucideChevronDown class="size-4 shrink-0" aria-hidden="true" />
		</button>
		<button
			v-if="model"
			type="button"
			class="tap grid size-9 shrink-0 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2"
			aria-label="Show every category"
			@click="model = ''"
		>
			<LucideX class="size-4" />
		</button>
	</div>

	<BottomSheet v-model="open" title="Category">
		<div class="sticky top-0 z-10 flex flex-col gap-2 bg-surface-base px-5 pb-2">
			<div class="relative">
				<LucideSearch
					class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-gray-5"
				/>
				<input
					v-model="text"
					type="text"
					enterkeyhint="search"
					autocomplete="off"
					class="field"
					style="padding-left: 2.25rem"
					placeholder="Search categories"
					aria-label="Search categories"
				/>
			</div>
			<!-- where we are in the tree: tap a step to go back up -->
			<nav
				v-if="!searching"
				class="no-scrollbar flex items-center gap-1 overflow-x-auto text-sm"
				aria-label="Category path"
			>
				<button
					type="button"
					class="shrink-0 rounded-control px-1.5 py-1 font-medium"
					:class="trail.length ? 'text-brand-ink hover:underline' : 'text-ink-gray-9'"
					@click="browse(null)"
				>
					All
				</button>
				<template v-for="(step, index) in trail" :key="step">
					<LucideChevronRight
						class="size-3.5 shrink-0 text-ink-gray-5"
						aria-hidden="true"
					/>
					<button
						type="button"
						class="shrink-0 rounded-control px-1.5 py-1 font-medium"
						:class="
							index === trail.length - 1
								? 'text-ink-gray-9'
								: 'text-brand-ink hover:underline'
						"
						@click="browse(step)"
					>
						{{ short(step, trail[index - 1]) }}
					</button>
				</template>
			</nav>
		</div>

		<p v-if="error" role="alert" class="px-5 py-6 text-center text-base text-ink-red-7">
			{{ error }}
		</p>
		<ul v-else class="flex flex-col px-2 pb-3" :aria-busy="loading">
			<!-- inside a category: all of it, its sub-categories included -->
			<li v-if="!searching && parent && trail.length">
				<button
					type="button"
					class="flex min-h-11 w-full items-center gap-3 rounded-field px-3 py-2 text-left text-base font-semibold text-brand-ink hover:bg-surface-gray-1"
					@click="pick(parent)"
				>
					<LucideCheckCheck class="size-5 shrink-0" aria-hidden="true" />
					<span class="min-w-0 flex-1"
						>All in {{ short(parent, trail[trail.length - 2]) }}</span
					>
				</button>
			</li>
			<li v-for="row in rows" :key="row.name">
				<button
					type="button"
					class="flex min-h-11 w-full items-center gap-3 rounded-field px-3 py-2 text-left text-base hover:bg-surface-gray-1 active:bg-surface-gray-2"
					:class="
						row.name === model ? 'font-semibold text-brand-ink' : 'text-ink-gray-9'
					"
					@click="!searching && row.is_group ? browse(row.name) : pick(row.name)"
				>
					<span class="min-w-0 flex-1">{{
						searching ? pretty(row.name) : short(row.name, parent)
					}}</span>
					<span class="shrink-0 text-sm tabular-nums text-ink-gray-5">{{
						row.count.toLocaleString("en-IN")
					}}</span>
					<LucideChevronRight
						v-if="!searching && row.is_group"
						class="size-4 shrink-0 text-ink-gray-5"
						aria-label="Open"
					/>
					<LucideCheck v-else-if="row.name === model" class="size-4 shrink-0" />
				</button>
			</li>
			<li
				v-if="loading && !rows.length"
				class="px-3 py-6 text-center text-base text-ink-gray-6"
			>
				Loading…
			</li>
			<li
				v-else-if="!loading && !rows.length"
				class="px-3 py-6 text-center text-base text-ink-gray-6"
			>
				{{ searching ? `No category matches “${text.trim()}”.` : "No products here." }}
			</li>
		</ul>
	</BottomSheet>
</template>

<script setup>
// The catalogue's category, from the Item Group tree (thousands of groups, so never all at once).
// The sheet starts at the top of the tree; a category with sub-categories opens one level down,
// and "All in …" picks it whole. Search finds any category by name. Each shows how many products it
// holds, its sub-categories' included. v-model: the Item Group, "" for every category.
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { errorText, get } from "@/utils/api";

const model = defineModel({ type: String, default: "" });

const open = ref(false);
const text = ref("");
const parent = ref(null);
const trail = ref([]);
const rows = ref([]);
const loading = ref(false);
const error = ref("");
let ticket = 0;
let timer = null;
// browse() clears the search itself: the watcher leaves that one alone
let cleared = false;

const searching = computed(() => Boolean(text.value.trim()));

// "FABRIC/KNITS/POLY" under "FABRIC/KNITS" reads "POLY"; a name that doesn't start with its
// parent's keeps its own
function short(name, above) {
	return above && name.startsWith(`${above}/`) ? name.slice(above.length + 1) : name;
}
const pretty = (name) => name.replaceAll("/", " › ");

async function load(params) {
	const mine = ++ticket;
	loading.value = true;
	error.value = "";
	try {
		const result = await get("sales_one.api.stock.get_item_groups", params);
		if (mine !== ticket) return;
		rows.value = result.rows;
		if (!params.text) {
			parent.value = result.parent;
			trail.value = result.trail;
		}
	} catch (e) {
		if (mine === ticket) error.value = errorText(e, "The categories couldn't be loaded.");
	} finally {
		if (mine === ticket) loading.value = false;
	}
}

function browse(name) {
	if (text.value) {
		cleared = true;
		text.value = "";
	}
	rows.value = [];
	load({ parent: name || "" });
}

function pick(name) {
	model.value = name;
	open.value = false;
}

function openSheet() {
	open.value = true;
	text.value = "";
	// opens at the level last browsed; the first time, at the top of the tree
	if (cleared || !rows.value.length || parent.value === null) browse(parent.value);
}

watch(text, (value) => {
	clearTimeout(timer);
	if (cleared) {
		cleared = false;
		return;
	}
	timer = setTimeout(
		() => (value.trim() ? load({ text: value.trim() }) : browse(parent.value)),
		250
	);
});
</script>
