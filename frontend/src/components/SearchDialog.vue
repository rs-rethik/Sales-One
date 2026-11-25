<template>
	<Teleport to="body">
		<div
			v-if="ui.searchOpen"
			class="fixed inset-0 z-50 flex justify-center bg-[oklch(20%_0.02_180/0.45)] sm:items-start sm:pt-[12vh]"
			@click.self="close"
			@keydown.esc="close"
		>
			<div
				role="dialog"
				aria-modal="true"
				aria-label="Search"
				class="flex h-full w-full flex-col bg-surface-base sm:h-auto sm:max-h-[70vh] sm:max-w-xl sm:rounded-2xl sm:shadow-2xl"
			>
				<div class="safe-top flex items-center gap-2 border-b border-outline-gray-1 px-4">
					<LucideSearch class="size-5 shrink-0 text-ink-gray-5" />
					<input
						ref="input"
						v-model="text"
						type="search"
						class="search-input h-14 min-w-0 flex-1 border-0 bg-transparent px-1 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:outline-none focus:ring-0"
						placeholder="Names, phone numbers, GSTIN, items"
						autocomplete="off"
						enterkeyhint="search"
					/>
					<button
						type="button"
						class="rounded-lg px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2"
						@click="close"
					>
						Close
					</button>
				</div>
				<div class="min-h-0 flex-1 overflow-y-auto p-2">
					<p v-if="!text.trim()" class="px-3 py-6 text-center text-base text-ink-gray-6">
						Search deals, leads, customers and items from anywhere.
					</p>
					<p
						v-else-if="loading && !hasResults"
						class="px-3 py-6 text-center text-base text-ink-gray-6"
					>
						Searching…
					</p>
					<p
						v-else-if="error"
						role="alert"
						class="px-3 py-6 text-center text-base text-ink-red-7"
					>
						{{ error }}
					</p>
					<p
						v-else-if="!hasResults"
						class="px-3 py-6 text-center text-base text-ink-gray-6"
					>
						Nothing matches “{{ text.trim() }}”.
					</p>
					<template v-else>
						<section v-for="group in groups" :key="group.key" class="pb-2">
							<h3
								class="px-3 pb-1 pt-2 text-xs font-semibold uppercase tracking-wider text-ink-gray-5"
							>
								{{ group.label }}
							</h3>
							<button
								v-for="row in group.rows"
								:key="row.name"
								type="button"
								class="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left hover:bg-surface-gray-2"
								@click="open(group.key, row)"
							>
								<InitialsAvatar :name="row.title" />
								<span class="flex min-w-0 flex-1 flex-col">
									<span class="truncate text-base text-ink-gray-9">{{
										row.title
									}}</span>
									<span class="truncate text-sm text-ink-gray-6">{{
										row.sub
									}}</span>
								</span>
							</button>
						</section>
					</template>
				</div>
			</div>
		</div>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import { useRouter } from "vue-router";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { errorText, get } from "@/utils/api";
import { ui } from "@/ui";

const router = useRouter();
const input = ref(null);
const text = ref("");
const result = ref(null);
const loading = ref(false);
const error = ref("");
let timer = null;
let latest = 0;

const groups = computed(() => {
	const r = result.value || {};
	return [
		{
			key: "deals",
			label: "Deals",
			rows: (r.deals || []).map((d) => ({
				...d,
				title: d.organization || d.lead_name || d.name,
				sub: `Deal · ${d.status}`,
			})),
		},
		{
			key: "leads",
			label: "Leads",
			rows: (r.leads || []).map((l) => ({
				...l,
				title: l.lead_name || l.organization || l.name,
				sub: `Lead · ${l.status}`,
			})),
		},
		{
			key: "customers",
			label: "Customers",
			rows: (r.customers || []).map((c) => ({
				...c,
				title: c.customer_name,
				sub: c.territory || "Customer",
			})),
		},
		{
			key: "items",
			label: "Items",
			rows: (r.items || []).map((i) => ({
				...i,
				title: i.item_name || i.name,
				sub: `${i.name} · ${i.item_group}`,
			})),
		},
	].filter((g) => g.rows.length);
});
const hasResults = computed(() => groups.value.length > 0);

watch(
	() => ui.searchOpen,
	async (open) => {
		if (!open) return;
		await nextTick();
		input.value?.focus();
	}
);

watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(search, 250);
});

async function search() {
	const query = text.value.trim();
	if (!query) {
		result.value = null;
		return;
	}
	const ticket = ++latest;
	loading.value = true;
	error.value = "";
	try {
		const found = await get("sales_one.api.search.search_everything", { text: query });
		if (ticket === latest) result.value = found;
	} catch (e) {
		if (ticket === latest) error.value = errorText(e, "Search didn't work. Try again.");
	} finally {
		if (ticket === latest) loading.value = false;
	}
}

function open(kind, row) {
	const target = {
		deals: { name: "Deal", params: { name: row.name } },
		leads: { name: "Lead", params: { name: row.name } },
		customers: { name: "Customer", params: { name: row.name } },
		items: { name: "Stock", query: { item: row.name } },
	}[kind];
	close();
	router.push(target);
}

function close() {
	ui.searchOpen = false;
}
</script>

<style scoped>
.search-input::-webkit-search-cancel-button {
	display: none;
}
</style>
