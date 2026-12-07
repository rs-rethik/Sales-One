<template>
	<section
		class="chat-wallpaper flex min-h-0 min-w-0 flex-1 flex-col bg-wa-chat-bg"
		:aria-label="title"
	>
		<header
			class="safe-top box-content flex h-16 shrink-0 items-center gap-2 border-b border-wa-divider bg-wa-panel px-2 lg:px-4"
		>
			<router-link
				:to="{ name: 'Chat' }"
				class="tap grid size-10 shrink-0 place-items-center rounded-full text-wa-text hover:bg-wa-chip lg:hidden"
				aria-label="Back to the inbox"
			>
				<LucideArrowLeft class="size-5" />
			</router-link>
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
			<Dropdown :options="menu" placement="right">
				<button
					type="button"
					class="tap grid size-10 shrink-0 place-items-center rounded-full text-wa-text hover:bg-wa-chip"
					aria-label="More"
				>
					<LucideEllipsisVertical class="size-5" />
				</button>
			</Dropdown>
		</header>

		<div
			ref="scroller"
			class="min-h-0 flex-1 overflow-y-auto px-3 py-3 lg:px-14"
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
							{{ dayText(message.message_timestamp) }}
						</p>
						<ChatBubble :message="message" :show-sender="showSender(message)" />
					</template>
				</div>
			</template>
		</div>

		<ChatComposer v-if="chat" :chat="chat" @sent="onSent" />
	</section>
</template>

<script setup>
// One chat: its messages, oldest first (older ones load when it scrolls to the top), and the
// composer. A chat opened before shows its last messages at once while they reload.
import dayjs from "dayjs";
import { Dropdown } from "frappe-ui";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import ChatBubble from "@/components/ChatBubble.vue";
import ChatComposer from "@/components/ChatComposer.vue";
import { chats, loadThread, refreshChat, seen, threads } from "@/chats";
import { errorText, get } from "@/utils/api";
import { callHref, contactNumber, phoneText } from "@/utils/chat";
import { openConnect } from "@/utils/connect";
import { initials } from "@/utils/format";

const props = defineProps({ name: { type: String, required: true } });

const scroller = ref(null);
const chat = ref(chats.rows.find((r) => r.name === props.name) || null);
const error = ref("");
const loadingOlder = ref(false);

const router = useRouter();

const thread = computed(() => threads[props.name]);
const callLink = computed(() => callHref(chat.value));
const menu = computed(() => [
	{
		label: chat.value?.is_group ? "Group info" : "Contact info",
		icon: "info",
		onClick: () => router.push({ name: "ChatInfo", params: { name: props.name } }),
	},
	{
		// assigning, the CRM panel, scheduling: Pranera Connect
		label: "Open in Pranera Connect",
		icon: "external-link",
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

// a new message arrives through the socket (chats.js reloads the thread): follow it when at the end
watch(
	() => thread.value?.messages.length,
	(now, before) => {
		const el = scroller.value;
		if (!el || !before || now <= before) return;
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

function dayText(value) {
	const day = dayjs(value);
	if (day.isSame(dayjs(), "day")) return "Today";
	if (day.isSame(dayjs().subtract(1, "day"), "day")) return "Yesterday";
	return day.format(day.isSame(dayjs(), "year") ? "ddd, D MMM" : "D MMM YYYY");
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
	if (chats.open === props.name) chats.open = "";
});
</script>
