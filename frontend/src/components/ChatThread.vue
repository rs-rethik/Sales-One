<template>
	<section
		class="chat-wallpaper thread-enter flex min-h-0 min-w-0 flex-1 flex-col bg-wa-chat-bg"
		:aria-label="title"
	>
		<header
			class="safe-top box-content flex shrink-0 items-center gap-2 border-b border-wa-divider bg-wa-panel px-2"
			:class="docked ? 'h-[calc(3.375rem-1px)]' : 'h-16 lg:px-4'"
		>
			<button
				v-if="docked"
				type="button"
				class="grid size-8 shrink-0 place-items-center rounded-control text-wa-text hover:bg-wa-chip"
				aria-label="Back to the chats"
				@click="dock.chat = ''"
			>
				<LucideChevronLeft class="size-5" />
			</button>
			<a
				v-else
				:href="router.resolve({ name: 'Chat' }).href"
				@click.prevent="goBack(router, { name: 'Chat' })"
				class="tap grid size-10 shrink-0 place-items-center rounded-full text-wa-text hover:bg-wa-chip lg:hidden"
				aria-label="Back to the inbox"
			>
				<LucideArrowLeft class="size-5" />
			</a>
			<!-- like WhatsApp: tap the contact to see its details -->
			<router-link
				:to="{ name: 'ChatInfo', params: { name } }"
				class="flex min-w-0 flex-1 items-center gap-2.5 rounded-lg py-1 pr-2"
				:aria-label="`${title}, contact info`"
			>
				<span
					class="grid size-10 shrink-0 place-items-center rounded-full bg-wa-chip text-sm font-semibold text-wa-icon"
					aria-hidden="true"
				>
					<LucideUsers v-if="chat?.is_group" class="size-5" />
					<template v-else>{{ initials(title) }}</template>
				</span>
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-[17px] font-medium text-wa-text">{{ title }}</span>
					<span class="truncate text-[13px] text-wa-muted">{{ subtitle }}</span>
				</span>
			</router-link>
			<!-- the phone's own dialer: a normal call to the customer, not a WhatsApp call -->
			<a
				v-if="callLink"
				:href="callLink"
				class="tap grid size-10 shrink-0 place-items-center rounded-full text-wa-text hover:bg-wa-chip"
				:title="`Call ${phoneText(contactNumber(chat))}`"
				:aria-label="`Call ${title}`"
			>
				<LucidePhone class="size-5" />
			</a>
			<template v-if="docked">
				<router-link
					:to="{ name: 'ChatThread', params: { name } }"
					class="grid size-8 shrink-0 place-items-center rounded-control text-wa-icon hover:bg-wa-chip"
					aria-label="Open in the full inbox"
					title="Open in the full inbox"
				>
					<LucideMaximize2 class="size-4" />
				</router-link>
				<button
					type="button"
					class="grid size-8 shrink-0 place-items-center rounded-control text-wa-icon hover:bg-wa-chip"
					aria-label="Hide chat"
					title="Hide chat"
					@click="dock.open = false"
				>
					<LucidePanelRightClose class="size-4" />
				</button>
			</template>
			<Dropdown v-else :options="headerMenu" placement="right">
				<button
					type="button"
					class="tap grid size-10 shrink-0 place-items-center rounded-full text-wa-text hover:bg-wa-chip"
					aria-label="More"
				>
					<LucideEllipsisVertical class="size-5" />
				</button>
			</Dropdown>
		</header>
		<slot name="banner" :chat="chat" />

		<div
			ref="scroller"
			class="min-h-0 flex-1 overflow-y-auto px-3 py-3"
			:class="!docked && 'lg:px-14 xl:px-6'"
			@scroll.passive="onScroll"
		>
			<p
				v-if="error"
				class="mx-auto max-w-sm rounded-lg bg-wa-day p-4 text-base text-wa-text"
			>
				{{ error }}
			</p>
			<div
				v-else-if="!thread"
				class="flex flex-col gap-3"
				aria-busy="true"
				aria-label="Loading messages"
			>
				<span
					v-for="n in 5"
					:key="n"
					class="h-10 animate-pulse rounded-lg bg-wa-in"
					:class="n % 2 ? 'mr-auto w-2/3' : 'ml-auto w-1/2'"
				/>
			</div>
			<template v-else>
				<p v-if="loadingOlder" class="pb-3 text-center text-sm text-wa-muted">Loading…</p>
				<p
					v-else-if="!thread.messages.length"
					class="py-10 text-center text-base text-wa-muted"
				>
					No messages yet.
				</p>
				<div class="flex flex-col gap-1">
					<template v-for="(message, index) in thread.messages" :key="message.name">
						<p
							v-if="newDay(index)"
							class="mx-auto my-2 rounded-lg bg-wa-day px-3 py-1.5 text-[12.5px] text-wa-icon shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]"
						>
							{{ dayLabel(message.message_timestamp) }}
						</p>
						<ChatBubble
							:message="message"
							:show-sender="showSender(message)"
							:contact="chat?.is_group ? '' : title"
							:active="menu?.message.name === message.name"
							@menu="menu = { message, anchor: $event }"
						/>
					</template>
				</div>
			</template>
		</div>

		<!-- what an action did, or why it didn't work; it goes away on its own -->
		<p
			v-if="notice"
			class="mx-auto mb-1 w-fit max-w-[90%] rounded-full px-3.5 py-1.5 text-center text-[13px] shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]"
			:class="notice.failed ? 'bg-surface-red-2 text-ink-red-6' : 'bg-wa-day text-wa-text'"
			:role="notice.failed ? 'alert' : 'status'"
		>
			{{ notice.text }}
		</p>
		<ChatComposer
			v-if="chat"
			:chat="chat"
			:reply-to="replyTo"
			:editing="editing"
			@sent="onSent"
			@edited="onEdited"
			@clear="stop"
		/>
		<ChatMessageMenu
			v-if="menu && chat"
			:message="menu.message"
			:chat="chat"
			:anchor="menu.anchor"
			@close="menu = null"
			@react="react"
			@reply="pick('reply')"
			@edit="pick('edit')"
			@forward="pick('forward')"
			@copy="copy"
			@pin="pin"
			@delete="remove"
		/>
		<ChatForwardSheet
			v-if="chat"
			v-model="forwardOpen"
			:message="forwarding"
			:chat="chat"
			@done="say"
		/>
	</section>
</template>

<script setup>
// One chat: its messages, oldest first (older ones load when it scrolls to the top), and the
// composer. A chat opened before shows its last messages at once while they reload. A held
// message opens its actions (ChatMessageMenu.vue): react, reply, forward, copy, pin, edit, delete.
import dayjs from "dayjs";
import { Dropdown } from "frappe-ui";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import ChatBubble from "@/components/ChatBubble.vue";
import ChatComposer from "@/components/ChatComposer.vue";
import ChatForwardSheet from "@/components/ChatForwardSheet.vue";
import ChatMessageMenu from "@/components/ChatMessageMenu.vue";
import { chats, loadThread, refreshChat, seen, threads } from "@/chats";
import { dock } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { goBack } from "@/utils/back";
import { callHref, contactNumber, dayLabel, phoneText } from "@/utils/chat";
import { openConnect } from "@/utils/connect";
import { initials } from "@/utils/format";

const props = defineProps({
	name: { type: String, required: true },
	// in the laptop's side panel (ChatDock.vue), not the inbox
	docked: { type: Boolean, default: false },
});

const scroller = ref(null);
const chat = ref(chats.rows.find((r) => r.name === props.name) || null);
const error = ref("");
const loadingOlder = ref(false);
// the message whose actions are open, and its bubble: { message, anchor }
const menu = ref(null);
const replyTo = ref(null);
const editing = ref(null);
const forwarding = ref(null);
const forwardOpen = ref(false);
// { text, failed }: the last action's outcome
const notice = ref(null);
let noticeTimer = null;

const ACTIONS = "periskope_connector.api.message_actions";
const NOTICE_MS = 4000;

const router = useRouter();

const thread = computed(() => threads[props.name]);
const callLink = computed(() => callHref(chat.value));
const headerMenu = computed(() => [
	{
		label: chat.value?.is_group ? "Group info" : "Contact info",
		icon: "lucide-info",
		onClick: () => router.push({ name: "ChatInfo", params: { name: props.name } }),
	},
	{
		// assigning, the CRM panel, scheduling: Pranera Connect
		label: "Open in Pranera Connect",
		icon: "lucide-external-link",
		onClick: () => openConnect(`/inbox/${encodeURIComponent(props.name)}`),
	},
]);
const title = computed(() => chat.value?.title || "Chat");
const subtitle = computed(() => {
	const c = chat.value;
	if (!c) return "";
	const parts = [c.number_label];
	if (c.deal_title) parts.push(c.deal_title);
	else if (c.lead_title) parts.push(c.lead_title);
	return parts.filter(Boolean).join(" · ");
});

async function open() {
	error.value = "";
	try {
		const [row] = await Promise.all([
			get("sales_one.api.chat.get_chat", { chat: props.name }),
			loadThread(props.name),
		]);
		chat.value = row;
		await scrollToEnd();
		seen(props.name);
	} catch (e) {
		error.value = errorText(
			e,
			"This chat couldn't be opened. Check your connection and try again."
		);
	}
}

async function scrollToEnd() {
	await nextTick();
	const el = scroller.value;
	if (el) el.scrollTop = el.scrollHeight;
}

// The thread reloads through the socket (chats.js) with a new message, or with a message that
// grew (a quoted reply, who sent it): stay at the end when the user is there.
watch(
	() => thread.value?.messages,
	(now, before) => {
		const el = scroller.value;
		if (!el || !before || !now) return;
		if (el.scrollHeight - el.scrollTop - el.clientHeight < 200) scrollToEnd();
	}
);

async function onScroll() {
	const el = scroller.value;
	if (el.scrollTop > 80 || loadingOlder.value || !thread.value?.has_more) return;
	loadingOlder.value = true;
	const height = el.scrollHeight;
	try {
		await loadThread(props.name, { older: true });
		await nextTick();
		// keep the message that was on top where it was
		el.scrollTop = el.scrollHeight - height;
	} finally {
		loadingOlder.value = false;
	}
}

// Reply, Edit and Forward carry on outside the menu: in the composer, or in the forward sheet.
function pick(action) {
	const { message } = menu.value;
	menu.value = null;
	replyTo.value = action === "reply" ? message : null;
	editing.value = action === "edit" ? message : null;
	if (action !== "forward") return;
	forwarding.value = message;
	forwardOpen.value = true;
}

function stop() {
	replyTo.value = null;
	editing.value = null;
}

// Runs one action of the open menu on the server and shows its result on the message.
async function act(method, args, done, failure) {
	const { message } = menu.value;
	menu.value = null;
	try {
		const result = await post(`${ACTIONS}.${method}`, { message: message.name, ...args });
		// the changed message comes back; a pin answers only that it is pinned
		if (result?.name) update(result);
		if (done) say(done);
	} catch (e) {
		say(errorText(e, failure), true);
	}
}

const react = (emoji) => act("react", { emoji }, "", "The reaction wasn't sent. Try again.");
const remove = () =>
	act("delete", {}, "Message deleted", "The message wasn't deleted. Try again.");
function pin(days) {
	const done = days ? `Pinned for ${days === 1 ? "1 day" : `${days} days`}` : "Unpinned";
	return act(
		"pin",
		{ pinned: days ? 1 : 0, days: days || 7 },
		done,
		"The message wasn't pinned."
	);
}

async function copy() {
	const { message } = menu.value;
	menu.value = null;
	try {
		await navigator.clipboard.writeText(message.body);
		say("Copied");
	} catch {
		say("The text couldn't be copied.", true);
	}
}

// the server's row replaces the message in place; what only the list call adds (quoted) stays
function update(row) {
	const message = thread.value?.messages.find((m) => m.name === row.name);
	if (message) Object.assign(message, row);
}

function onEdited(row) {
	update(row);
	stop();
}

function say(text, failed = false) {
	notice.value = { text, failed };
	clearTimeout(noticeTimer);
	noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS);
}

function onSent(message) {
	threads[props.name]?.messages.push(message);
	scrollToEnd();
	refreshChat(props.name);
}

function newDay(index) {
	const messages = thread.value.messages;
	if (index === 0) return true;
	return !dayjs(messages[index].message_timestamp).isSame(
		messages[index - 1].message_timestamp,
		"day"
	);
}

// in a group the customer's messages say who wrote; ours say which of us did
function showSender(message) {
	if (chat.value?.is_group) return true;
	return message.direction === "Outgoing" && !!message.sender_label;
}

onMounted(() => {
	chats.open = props.name;
	open();
});
onBeforeUnmount(() => {
	clearTimeout(noticeTimer);
	if (chats.open === props.name) chats.open = "";
});
</script>
