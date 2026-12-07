<template>
	<Teleport to="body">
		<div
			v-if="ui.searchOpen"
			class="fixed inset-0 z-50 flex justify-center bg-[oklch(20%_0.03_258/0.45)] sm:items-start sm:pt-[12vh]"
			@click.self="close"
			@keydown.esc="close"
		>
			<div
				role="dialog"
				aria-modal="true"
				aria-label="Search"
				class="flex h-full w-full flex-col bg-surface-base sm:h-auto sm:max-h-[70vh] sm:max-w-xl sm:rounded-card sm:shadow-overlay"
			>
				<div class="safe-top flex items-center gap-2 border-b border-outline-gray-1 px-4">
					<LucideSearch class="size-5 shrink-0 text-ink-gray-5" />
					<input
						ref="input"
						v-model="text"
						type="search"
						class="search-input h-14 min-w-0 flex-1 border-0 bg-transparent px-1 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:outline-none focus:ring-0"
						:aria-label="label"
						:placeholder="placeholder"
						autocomplete="off"
						enterkeyhint="search"
					/>
					<button
						type="button"
						class="tap rounded-control px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
						@click="close"
					>
						Close
					</button>
				</div>
				<div class="min-h-0 flex-1 overflow-y-auto p-2">
					<section v-if="!text.trim()" class="pb-2">
						<h3
							class="px-3 pb-1 pt-2 text-xs font-semibold uppercase tracking-wider text-ink-gray-5"
						>
							Go to
						</h3>
						<button
							v-for="place in PLACES"
							:key="place.name"
							type="button"
							class="flex min-h-11 w-full items-center gap-3 rounded-field px-3 py-2 text-left text-base text-ink-gray-9 hover:bg-surface-gray-2 active:bg-surface-gray-3"
							@click="go(place.name)"
						>
							<span class="shrink-0">{{ place.label }}</span>
							<span class="ml-auto min-w-0 truncate text-sm text-ink-gray-5">{{
								place.hint
							}}</span>
						</button>
					</section>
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
							<!-- chats and email keep their own rows, with the WhatsApp or Gmail badge -->
							<ul v-if="group.message" class="-mx-2">
								<li
									v-for="row in group.rows"
									:key="row.name || row.thread"
									@click="close"
								>
									<ChatRow v-if="group.key === 'chats'" :row="row" />
									<MailRow v-else :row="row" />
								</li>
							</ul>
							<template v-else>
								<button
									v-for="row in group.rows"
									:key="row.name"
									type="button"
									class="flex w-full items-center gap-3 rounded-field px-3 py-2 text-left hover:bg-surface-gray-2 active:bg-surface-gray-3"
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
							</template>
						</section>
					</template>
				</div>
			</div>
		</div>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import ChatRow from "@/components/ChatRow.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import MailRow from "@/components/MailRow.vue";
import { boot } from "@/boot";
import { errorText, get } from "@/utils/api";
import { ui } from "@/ui";

const router = useRouter();
const route = useRoute();
const input = ref(null);
const text = ref("");
const result = ref(null);
const loading = ref(false);
const error = ref("");
let timer = null;
let latest = 0;

const MESSAGE_PAGES = ["Chat", "ChatThread", "ChatInfo", "Mail", "MailThread"];
const hasMessages = Boolean(boot.has_inbox || boot.has_mail);
const label = hasMessages
	? "Search deals, leads, customers, items, chats and email"
	: "Search deals, leads, customers and items";
const placeholder = hasMessages
	? "Names, phone numbers, items, messages"
	: "Names, phone numbers, GSTIN, items";

const groups = computed(() => {
	const r = result.value || {};
	const messages = [
		{ key: "chats", label: "WhatsApp chats", message: true, rows: r.chats || [] },
		{ key: "mails", label: "Email", message: true, rows: r.mails || [] },
	];
	// from the Chat screen, messages come first; elsewhere, after the records
	const fromChat = MESSAGE_PAGES.includes(route.name);
	const records = [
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
	];
	const all = fromChat ? [...messages, ...records] : [...records, ...messages];
	return all.filter((g) => g.rows.length);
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

// Before anything is typed: the places a search usually ends at.
const PLACES = [
	{ name: "Pipeline", label: "Pipeline", hint: "Deals and leads" },
	{ name: "Customers", label: "Customers", hint: "Sales, dues, orders" },
	{ name: "Quotes", label: "Quotes and orders", hint: "What you sent and booked" },
	{ name: "Stock", label: "Catalogue and stock", hint: "Every item, every warehouse" },
	{ name: "NewLead", label: "New lead", hint: "Someone to follow up" },
];
function go(name) {
	close();
	router.push({ name });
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
