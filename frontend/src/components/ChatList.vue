<template>
	<!-- on a phone the inbox is the top of the screen: clear of the status bar -->
	<section class="safe-top flex min-h-0 min-w-0 flex-1 flex-col bg-wa-panel" aria-label="Inbox">
		<header class="flex shrink-0 flex-col gap-3 px-4 pb-2 pt-3">
			<div class="flex items-center gap-3">
				<h1 class="min-w-0 flex-1 text-[1.625rem] font-bold leading-9 text-wa-green">
					Inbox
				</h1>
				<!-- one number or mailbox, or none: nothing to pick -->
				<Dropdown v-if="pickFrom.length > 1" :options="pickMenu" placement="right">
					<button
						type="button"
						class="tap flex h-9 max-w-[13rem] items-center gap-1.5 rounded-full bg-wa-chip px-3.5 text-sm font-medium text-wa-text"
					>
						<span class="truncate">{{ pickText }}</span>
						<LucideChevronDown class="size-4 shrink-0 text-wa-icon" />
					</button>
				</Dropdown>
				<span
					v-else
					class="flex h-9 max-w-[13rem] items-center rounded-full bg-wa-chip px-3.5 text-sm font-medium text-wa-text"
					><span class="truncate">{{ pickText }}</span></span
				>
				<!-- write first: a new WhatsApp chat or email (one tap when there is only one kind) -->
				<Dropdown v-if="newMenu.length > 1" :options="newMenu" placement="right">
					<button
						type="button"
						class="tap grid size-9 shrink-0 place-items-center rounded-full bg-wa-green text-white"
						aria-label="New chat or email"
					>
						<LucideSquarePen class="size-[1.125rem]" />
					</button>
				</Dropdown>
				<button
					v-else-if="newMenu.length"
					type="button"
					class="tap grid size-9 shrink-0 place-items-center rounded-full bg-wa-green text-white"
					:aria-label="newMenu[0].label"
					@click="newMenu[0].onClick()"
				>
					<LucideSquarePen class="size-[1.125rem]" />
				</button>
			</div>

			<ChannelChips />

			<div class="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4" aria-label="Filters">
				<button
					type="button"
					class="chip"
					:class="chats.filter.unread ? 'chip-on' : 'chip-off'"
					:aria-pressed="chats.filter.unread"
					@click="setUnread(!chats.filter.unread)"
				>
					Unread <span class="tabular-nums">{{ unreadCount }}</span>
				</button>
				<button
					v-for="tag in onlyMail ? [] : CHIP_TAGS"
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

		<div
			ref="scroller"
			class="fab-room min-h-0 flex-1 overflow-y-auto"
			@scroll.passive="onScroll"
		>
			<div v-if="!loaded" aria-busy="true" aria-label="Loading chats">
				<div v-for="n in 6" :key="n" class="flex items-center gap-3 px-4 py-3">
					<span class="size-12 shrink-0 animate-pulse rounded-full bg-wa-chip" />
					<span class="flex flex-1 flex-col gap-2">
						<span class="h-4 w-2/3 animate-pulse rounded bg-wa-chip" />
						<span class="h-3.5 w-full animate-pulse rounded bg-wa-chip" />
					</span>
				</div>
			</div>
			<div v-else-if="error && !items.length" class="flex flex-col items-start gap-3 p-5">
				<p class="text-base text-wa-text">{{ error }}</p>
				<Button @click="retry">Try again</Button>
			</div>
			<p v-else-if="!items.length" class="px-5 py-8 text-center text-base text-wa-muted">
				{{ emptyText }}
			</p>
			<ul v-else>
				<li v-for="item in items" :key="item.key">
					<MailRow
						v-if="item.mail"
						:row="item.row"
						:active="item.row.thread === activeThread"
					/>
					<ChatRow v-else :row="item.row" :active="item.row.name === activeChat" />
				</li>
			</ul>
			<p
				v-if="loaded && ((showsChats && chats.loading) || (showsMail && mail.loading))"
				class="py-4 text-center text-sm text-wa-muted"
			>
				Loading…
			</p>
		</div>
	</section>
</template>

<script setup>
// The Chat screen's list, in a WhatsApp look: the inboxes menu, channel chips (ChannelChips.vue), filter chips, then
// the chats and email threads, newest first. The channel chip picks which: All mixes them, WhatsApp
// or Gmail shows one. More load as the list scrolls to its end.
import { Button, Dropdown } from "frappe-ui";
import dayjs from "dayjs";
import { computed, nextTick, ref, watch } from "vue";
import ChannelChips from "@/components/ChannelChips.vue";
import ChatRow from "@/components/ChatRow.vue";
import MailRow from "@/components/MailRow.vue";
import { boot } from "@/boot";
import { chats, loadChats, reloadAll, setFilter, setUnread } from "@/chats";
import { loadMail, mail, reloadMail, setMailFilter } from "@/mail";
import { openCompose } from "@/ui";
import { CHIP_TAGS, TAGS } from "@/utils/chat";

defineProps({
	activeChat: { type: String, default: "" },
	activeThread: { type: String, default: "" },
});

const scroller = ref(null);

// All mixes email into the chats; a tag belongs to WhatsApp, so a tag shows chats alone
const onlyMail = computed(() => chats.channel === "email");
const mixed = computed(() => chats.channel === "all" && boot.has_mail && !chats.filter.tag);
const showsChats = computed(() => !onlyMail.value);
const showsMail = computed(() => onlyMail.value || mixed.value);
const loaded = computed(
	() => (!showsChats.value || chats.loaded) && (!showsMail.value || mail.loaded)
);
const error = computed(() => (showsChats.value && chats.error) || (showsMail.value && mail.error));
const unreadCount = computed(
	() => (showsChats.value ? chats.counts.unread : 0) + (showsMail.value ? mail.unread : 0)
);

function retry() {
	if (showsChats.value) reloadAll();
	if (showsMail.value) reloadMail();
}

// The chats and email threads, newest first. Each list comes in pages, so the mixed order is
// certain only down to the newer of the two oldest rows loaded; what is older waits for the next page.
const items = computed(() => {
	const chatItems = onlyMail.value
		? []
		: chats.rows.map((row) => ({
				key: row.name,
				at: time(row.last_message_at),
				row,
		  }));
	if (!showsMail.value) return chatItems;
	const mailItems = mail.rows.map((row) => ({
		key: `mail:${row.thread}`,
		at: time(row.last_at),
		row,
		mail: true,
	}));
	if (onlyMail.value) return mailItems;
	const all = [...chatItems, ...mailItems].sort((a, b) => b.at - a.at);
	const cutoff = Math.max(oldestOpen(chatItems, chatsMore()), oldestOpen(mailItems, mailMore()));
	return all.filter((item) => item.at >= cutoff);
});

const chatsMore = () => chats.rows.length < chats.total;
const mailMore = () => mail.rows.length < mail.total;

function oldestOpen(list, more) {
	return more && list.length ? list[list.length - 1].at : -Infinity;
}

function time(value) {
	return value ? dayjs(value).valueOf() : 0;
}

// the menu beside the title: the company's WhatsApp numbers, or on the Gmail chip the mailboxes
const pickFrom = computed(() =>
	onlyMail.value
		? mail.mailboxes.map((box) => ({ name: box.name, label: box.email || box.name }))
		: chats.inboxes
);
const picked = computed(() => (onlyMail.value ? mail.filter.account : chats.filter.number));
const pickText = computed(() => {
	const one = pickFrom.value.find((i) => i.name === picked.value);
	if (one) return one.label;
	if (pickFrom.value.length === 1) return pickFrom.value[0].label;
	const all = onlyMail.value ? "All mailboxes" : "All inboxes";
	return pickFrom.value.length ? `${all} · ${pickFrom.value.length}` : all;
});
const newMenu = computed(() =>
	[
		boot.has_inbox && { label: "New WhatsApp chat", onClick: () => openCompose("whatsapp") },
		boot.has_mail && { label: "New email", onClick: () => openCompose("email") },
	].filter(Boolean)
);

const pickMenu = computed(() => {
	const pick = onlyMail.value
		? (name) => setMailFilter({ account: name })
		: (name) => setFilter({ number: name });
	return [
		{ label: onlyMail.value ? "All mailboxes" : "All inboxes", onClick: () => pick("") },
		...pickFrom.value.map((one) => ({ label: one.label, onClick: () => pick(one.name) })),
	];
});
// a short mixed list can't scroll: fetch on until the screen is full or both lists are done
watch(
	() => items.value.length,
	() => nextTick(onScroll)
);

const emptyText = computed(() => {
	if (onlyMail.value)
		return chats.filter.unread ? "No unread email. You're up to date." : "No email yet.";
	if (chats.filter.unread && mixed.value) return "No unread chats or email. You're up to date.";
	if (chats.filter.unread) return "No unread chats. You're up to date.";
	if (mixed.value) return "No chats or email yet.";
	if (chats.filter.tag) return `No chats tagged ${TAGS[chats.filter.tag].label.toLowerCase()}.`;
	return "No open chats yet.";
});

function onScroll() {
	const el = scroller.value;
	if (!el) return;
	const nearEnd = el.scrollTop + el.clientHeight > el.scrollHeight - 300;
	if (!nearEnd || chats.loading || mail.loading) return;
	if (onlyMail.value) {
		if (mailMore()) loadMail({ more: true });
		return;
	}
	if (!mixed.value) {
		if (chatsMore()) loadChats({ more: true });
		return;
	}
	// load the list whose oldest row is the newer one: that is where the mixed order stops
	const lastChat = time(chats.rows.at(-1)?.last_message_at);
	const lastMail = time(mail.rows.at(-1)?.last_at);
	if (chatsMore() && (!mailMore() || lastChat >= lastMail)) loadChats({ more: true });
	else if (mailMore()) loadMail({ more: true });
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
