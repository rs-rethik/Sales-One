<template>
	<section class="flex min-h-0 min-w-0 flex-1 flex-col bg-wa-panel" aria-label="Inbox">
		<header class="flex shrink-0 flex-col gap-3 px-4 pb-2 pt-3">
			<div class="flex items-center gap-3">
				<h1 class="min-w-0 flex-1 text-[1.625rem] font-bold leading-9 text-wa-green">
					Inbox
				</h1>
				<!-- one number or none (chats reach them as their own leads and deals): nothing to pick -->
				<Dropdown v-if="chats.inboxes.length > 1" :options="inboxMenu" placement="right">
					<button
						type="button"
						class="tap flex h-9 max-w-[13rem] items-center gap-1.5 rounded-full bg-wa-chip px-3.5 text-sm font-medium text-wa-text"
					>
						<span class="truncate">{{ inboxText }}</span>
						<LucideChevronDown class="size-4 shrink-0 text-wa-icon" />
					</button>
				</Dropdown>
				<span
					v-else
					class="flex h-9 max-w-[13rem] items-center rounded-full bg-wa-chip px-3.5 text-sm font-medium text-wa-text"
					><span class="truncate">{{
						chats.inboxes[0]?.label || "All inboxes"
					}}</span></span
				>
			</div>

			<!-- channels: WhatsApp now; Pranera One (P1) is still being built -->
			<div class="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4" aria-label="Channels">
				<button
					type="button"
					class="chip"
					:class="channel === 'all' ? 'chip-on' : 'chip-off'"
					:aria-pressed="channel === 'all'"
					@click="channel = 'all'"
				>
					All <span class="tabular-nums">{{ chats.counts.all }}</span>
				</button>
				<button
					type="button"
					class="chip"
					:class="channel === 'whatsapp' ? 'chip-on' : 'chip-off'"
					:aria-pressed="channel === 'whatsapp'"
					aria-label="WhatsApp"
					@click="channel = 'whatsapp'"
				>
					<span
						class="grid size-5 place-items-center rounded-full text-white"
						:class="CHANNELS.whatsapp.badge"
					>
						<LucideMessageCircle class="size-3" />
					</span>
					<span class="tabular-nums">{{ chats.counts.all }}</span>
				</button>
				<button
					type="button"
					class="chip chip-off cursor-not-allowed opacity-60"
					disabled
					title="Pranera One is coming soon"
					aria-label="Pranera One, beta, not open yet"
				>
					<span
						class="grid size-5 place-items-center rounded-full text-[9px] font-bold text-white"
						:class="CHANNELS.pranera_one.badge"
						>P1</span
					>
					<LucideLock class="size-3.5" />
					<span class="text-[11px] font-semibold uppercase tracking-wide">Beta</span>
				</button>
			</div>

			<div class="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4" aria-label="Filters">
				<button
					type="button"
					class="chip"
					:class="chats.filter.unread ? 'chip-on' : 'chip-off'"
					:aria-pressed="chats.filter.unread"
					@click="setFilter({ unread: !chats.filter.unread })"
				>
					Unread <span class="tabular-nums">{{ chats.counts.unread }}</span>
				</button>
				<button
					v-for="tag in CHIP_TAGS"
					:key="tag"
					type="button"
					class="chip"
					:class="chats.filter.tag === tag ? 'chip-on' : 'chip-off'"
					:aria-pressed="chats.filter.tag === tag"
					@click="setFilter({ tag: chats.filter.tag === tag ? '' : tag })"
				>
					{{ TAGS[tag].chip }}
					<span class="tabular-nums">{{ chats.counts.tags[tag] || 0 }}</span>
				</button>
			</div>
		</header>

		<div ref="scroller" class="min-h-0 flex-1 overflow-y-auto" @scroll.passive="onScroll">
			<div v-if="!chats.loaded && chats.loading" aria-busy="true" aria-label="Loading chats">
				<div v-for="n in 6" :key="n" class="flex items-center gap-3 px-4 py-3">
					<span class="size-12 shrink-0 animate-pulse rounded-full bg-wa-chip" />
					<span class="flex flex-1 flex-col gap-2">
						<span class="h-4 w-2/3 animate-pulse rounded bg-wa-chip" />
						<span class="h-3.5 w-full animate-pulse rounded bg-wa-chip" />
					</span>
				</div>
			</div>
			<div
				v-else-if="chats.error && !chats.rows.length"
				class="flex flex-col items-start gap-3 p-5"
			>
				<p class="text-base text-wa-text">{{ chats.error }}</p>
				<Button @click="reloadAll">Try again</Button>
			</div>
			<p
				v-else-if="!chats.rows.length"
				class="px-5 py-8 text-center text-base text-wa-muted"
			>
				{{ emptyText }}
			</p>
			<ul v-else>
				<li v-for="row in chats.rows" :key="row.name">
					<ChatRow :row="row" :active="row.name === activeChat" />
				</li>
			</ul>
			<p v-if="chats.loading && chats.loaded" class="py-4 text-center text-sm text-wa-muted">
				Loading…
			</p>
		</div>
	</section>
</template>

<script setup>
// The Chat screen's list, in a WhatsApp look: the inboxes menu, channel chips, filter chips, then
// the chats, newest first. More load as the list scrolls to its end.
import { Button, Dropdown } from "frappe-ui";
import { computed, ref } from "vue";
import ChatRow from "@/components/ChatRow.vue";
import { chats, loadChats, reloadAll, setFilter } from "@/chats";
import { CHANNELS, CHIP_TAGS, TAGS } from "@/utils/chat";

defineProps({ activeChat: { type: String, default: "" } });

// only WhatsApp exists, so "All" and "WhatsApp" show the same chats
const channel = ref("all");
const scroller = ref(null);

const inboxText = computed(() => {
	const picked = chats.inboxes.find((i) => i.name === chats.filter.number);
	return picked ? picked.label : `All inboxes · ${chats.inboxes.length}`;
});
const inboxMenu = computed(() => [
	{ label: "All inboxes", onClick: () => setFilter({ number: "" }) },
	...chats.inboxes.map((inbox) => ({
		label: inbox.label,
		onClick: () => setFilter({ number: inbox.name }),
	})),
]);
const emptyText = computed(() => {
	if (chats.filter.unread) return "No unread chats. You're up to date.";
	if (chats.filter.tag) return `No chats tagged ${TAGS[chats.filter.tag].label.toLowerCase()}.`;
	return "No open chats yet.";
});

function onScroll() {
	const el = scroller.value;
	const nearEnd = el.scrollTop + el.clientHeight > el.scrollHeight - 300;
	if (nearEnd && !chats.loading && chats.rows.length < chats.total) loadChats({ more: true });
}
</script>

<style scoped>
/* WhatsApp's filter chips: grey, and light green when picked */
.chip {
	@apply flex h-8 shrink-0 items-center gap-1.5 rounded-full px-3.5 text-sm font-medium transition-colors;
}
.chip-on {
	@apply bg-wa-pill text-wa-pill-ink;
}
.chip-off {
	@apply bg-wa-chip text-wa-icon;
}
</style>
