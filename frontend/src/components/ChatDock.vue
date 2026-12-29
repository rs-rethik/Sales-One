<template>
	<!-- folded, or no chats to show: a rail with the unread count -->
	<aside
		v-if="!dock.open || (empty && !dock.wanted)"
		class="flex w-[3.25rem] shrink-0 flex-col items-center gap-1 border-l border-outline-gray-1 bg-surface-base pt-2.5"
		aria-label="Chat"
	>
		<button
			type="button"
			class="relative grid size-9 place-items-center rounded-control bg-brand-soft text-brand-ink"
			:aria-label="
				chats.counts.unread ? `Open chat, ${chats.counts.unread} unread` : 'Open chat'
			"
			@click="unfold"
		>
			<LucideMessageCircle class="size-[18px]" />
			<span
				v-if="chats.counts.unread"
				class="absolute -right-1.5 -top-1.5 rounded-full bg-brand px-1 text-[10px] font-semibold leading-4 tabular-nums text-white"
				>{{ chats.counts.unread > 99 ? "99+" : chats.counts.unread }}</span
			>
		</button>
		<span class="text-[11px] text-ink-gray-6">Chat</span>
	</aside>

	<aside
		v-else
		class="flex w-[21rem] shrink-0 flex-col border-l border-outline-gray-1 bg-wa-panel xl:w-[22.875rem]"
		aria-label="Chat"
	>
		<ChatThread v-if="dock.chat" :key="dock.chat" :name="dock.chat" docked>
			<template #banner="{ chat }">
				<p
					v-if="isLinked(chat)"
					class="bg-brand-soft px-4 py-2 text-[13px] text-brand-ink"
				>
					✓ This chat is linked to the {{ record.word }} open on the left
				</p>
			</template>
		</ChatThread>
		<template v-else>
			<header
				class="flex h-[3.375rem] shrink-0 items-center gap-1 border-b border-wa-divider px-4"
			>
				<h2 class="min-w-0 flex-1 text-base font-bold text-wa-text">Chats</h2>
				<router-link
					:to="{ name: 'Chat' }"
					class="dock-button"
					aria-label="Open the full inbox"
					title="Open the full inbox"
				>
					<LucideMaximize2 class="size-4" />
				</router-link>
				<button
					type="button"
					class="dock-button"
					aria-label="Hide chat"
					title="Hide chat"
					@click="fold"
				>
					<LucidePanelRightClose class="size-4" />
				</button>
			</header>

			<!-- offered, not opened by itself: opening a chat marks its messages as read -->
			<section v-if="related.length" class="border-b border-wa-divider bg-brand-soft p-3">
				<p class="pb-1.5 text-xs font-semibold text-brand-ink">
					Chats of this {{ record.word }}
				</p>
				<button
					v-for="chat in related"
					:key="chat.name"
					type="button"
					class="flex w-full items-center gap-2 rounded-control bg-surface-base px-3 py-2 text-left text-sm font-medium text-ink-gray-9 hover:bg-surface-gray-1 [&+&]:mt-1.5"
					@click="dock.chat = chat.name"
				>
					<LucideMessageCircle class="size-4 shrink-0 text-brand-ink" />
					<span class="min-w-0 flex-1 truncate">{{ chat.number_label }}</span>
					<span class="shrink-0 text-xs text-ink-gray-6">{{
						chatTime(chat.last_message_at)
					}}</span>
				</button>
			</section>

			<div class="min-h-0 flex-1 overflow-y-auto" @scroll.passive="onScroll">
				<p v-if="!chats.loaded && !chats.error" class="p-5 text-sm text-wa-muted">
					Loading…
				</p>
				<p v-else-if="chats.error" class="p-5 text-sm text-wa-text">{{ chats.error }}</p>
				<p v-else-if="!chats.rows.length" class="p-5 text-sm text-wa-muted">
					No open chats yet.
				</p>
				<ul v-else>
					<!-- the row is a link to the inbox; here it opens in the panel -->
					<li
						v-for="row in chats.rows"
						:key="row.name"
						@click.capture="openHere($event, row.name)"
					>
						<ChatRow :row="row" />
					</li>
				</ul>
			</div>
		</template>
	</aside>
</template>

<script setup>
// The chat beside every screen of a laptop: the list, one chat, or folded to a rail.
import { computed, ref, watch } from "vue";
import { useRoute } from "vue-router";
import ChatRow from "@/components/ChatRow.vue";
import ChatThread from "@/components/ChatThread.vue";
import { chats, loadChats } from "@/chats";
import { dock } from "@/desktop";
import { get } from "@/utils/api";
import { chatTime } from "@/utils/chat";

const route = useRoute();
const RECORDS = {
	Deal: { doctype: "CRM Deal", field: "crm_deal", word: "deal" },
	Lead: { doctype: "CRM Lead", field: "crm_lead", word: "lead" },
};
const record = computed(() => {
	const kind = RECORDS[route.name];
	return kind ? { ...kind, name: route.params.name } : null;
});
const isLinked = (chat) =>
	Boolean(record.value && chat && chat[record.value.field] === record.value.name);

const related = ref([]);

// An inbox with no chats has nothing to put in a panel, so it stays a rail until it is opened by hand
// or a chat comes. What it was last time is remembered, so the page doesn't move while chats load.
const EMPTY_KEY = "sales_one_chat_empty";
const wasEmpty = localStorage.getItem(EMPTY_KEY) === "1";
const filtered = computed(() => Object.values(chats.filter).some(Boolean));
const none = computed(() => !chats.rows.length && !chats.error && !filtered.value);
watch([() => chats.loaded, none], ([loaded, value]) => {
	if (loaded && !filtered.value) localStorage.setItem(EMPTY_KEY, value ? "1" : "0");
});
const empty = computed(
	() => none.value && (chats.loaded || wasEmpty) && !dock.chat && !related.value.length
);
function unfold() {
	dock.open = true;
	dock.wanted = true;
}
function fold() {
	dock.open = false;
	dock.wanted = false;
}
let asked = 0;
watch(
	() => record.value?.name,
	async () => {
		const id = ++asked;
		related.value = [];
		if (!record.value) return;
		const { doctype, name } = record.value;
		const rows = await get("periskope_connector.api.crm_panel.chats_for_record", {
			doctype,
			name,
		}).catch(() => []);
		if (id === asked) related.value = rows.slice(0, 3);
	},
	{ immediate: true }
);

function openHere(event, name) {
	// a new tab stays a new tab
	if (event.ctrlKey || event.metaKey || event.shiftKey) return;
	event.preventDefault();
	event.stopPropagation();
	dock.chat = name;
}

function onScroll({ target }) {
	const nearEnd = target.scrollTop + target.clientHeight > target.scrollHeight - 300;
	if (nearEnd && !chats.loading && chats.rows.length < chats.total) loadChats({ more: true });
}
</script>

<style scoped>
.dock-button {
	@apply grid size-8 shrink-0 place-items-center rounded-control text-wa-icon hover:bg-wa-chip;
}
</style>
