<template>
	<section
		class="thread-enter flex min-h-0 min-w-0 flex-1 flex-col bg-gm-canvas"
		:aria-label="subject"
	>
		<!-- who the conversation is with and their address; in email's own colours, so it never
		     reads as a WhatsApp chat -->
		<header
			class="safe-top box-content flex h-16 shrink-0 items-center gap-2 border-b border-gm-divider bg-gm-surface px-2 lg:px-4"
		>
			<a
				:href="router.resolve(inbox).href"
				@click.prevent="goBack(router, inbox)"
				class="tap grid size-10 shrink-0 place-items-center rounded-full text-gm-text hover:bg-gm-hover lg:hidden"
				aria-label="Back to the inbox"
			>
				<LucideArrowLeft class="size-5" />
			</a>
			<MailAvatar :name="who" badge class="ml-0.5" />
			<span class="flex min-w-0 flex-1 flex-col pl-1">
				<span class="truncate text-[17px] font-medium text-gm-text">{{ who }}</span>
				<span v-if="address" class="truncate text-[13px] text-gm-muted">{{
					address
				}}</span>
			</span>
			<Dropdown :options="menu" placement="right">
				<button
					type="button"
					class="tap grid size-10 shrink-0 place-items-center rounded-full text-gm-text hover:bg-gm-hover"
					aria-label="More"
				>
					<LucideEllipsisVertical class="size-5" />
				</button>
			</Dropdown>
		</header>
		<!-- the whole subject, never cut short; it stays in view while the mails scroll under it -->
		<h1
			class="shrink-0 break-words border-b border-gm-divider bg-gm-surface px-4 py-2.5 text-[16px] font-semibold leading-snug text-gm-text lg:px-14"
		>
			<span class="font-normal text-gm-muted">Subject:</span> {{ subject }}
		</h1>

		<div
			ref="scroller"
			class="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 py-3 lg:px-14"
			@scroll.passive="onScroll"
		>
			<p
				v-if="error"
				class="mx-auto max-w-sm rounded-lg bg-gm-search p-4 text-base text-gm-text"
			>
				{{ error }}
			</p>
			<div
				v-else-if="!data"
				class="flex flex-col gap-3"
				aria-busy="true"
				aria-label="Loading email"
			>
				<span
					v-for="n in 4"
					:key="n"
					class="animate-pulse rounded-lg bg-gm-surface"
					:class="n % 2 ? 'mr-auto h-20 w-3/4' : 'ml-auto h-12 w-1/2'"
				/>
			</div>
			<div v-else ref="content" class="flex flex-col gap-2">
				<p
					v-if="data.mails.length >= 100"
					class="mx-auto mb-1 rounded-lg bg-gm-search px-3 py-1.5 text-[12.5px] text-gm-muted"
				>
					Showing the latest 100 mails of this conversation.
				</p>
				<template v-for="(item, index) in mails" :key="item.name">
					<p
						v-if="newDay(index)"
						class="mx-auto my-2 rounded-lg bg-gm-search px-3 py-1.5 text-[12.5px] text-gm-muted"
					>
						{{ dayLabel(item.communication_date) }}
					</p>
					<MailBubble
						:item="item"
						:own="ownAddress"
						:can-reply="data.can_reply"
						:answered="target?.name === item.name"
						@reply="answer(item, $event)"
					/>
				</template>
			</div>
		</div>

		<MailComposer
			v-if="data"
			:thread="thread"
			:can-reply="data.can_reply"
			ref="composer"
			v-model:all="all"
			:to="replyAddresses(answered, ownAddress, false)"
			:to-all="replyAddresses(answered, ownAddress, true)"
			:answering="target"
			:send="send"
			@latest="target = null"
		/>
	</section>
</template>

<script setup>
// An email conversation in the Chat tab: the mails as cards, oldest first, the customer's on the
// left and ours on the right, and the reply box pinned under them. It has email's own blue and
// white look (the gm colours), apart from the green WhatsApp chats. Opening it marks its mail read. A reply
// shows at once, with a clock until the server has it.
import dayjs from "dayjs";
import { Dropdown } from "frappe-ui";
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { boot } from "@/boot";
import MailAvatar from "@/components/MailAvatar.vue";
import MailBubble from "@/components/MailBubble.vue";
import MailComposer from "@/components/MailComposer.vue";
import { loadMailThread, mail, mailThreads, markThreadSeen, reloadMail } from "@/mail";
import { errorText, post } from "@/utils/api";
import { goBack } from "@/utils/back";
import { dayLabel } from "@/utils/chat";
import { addressesIn, personName, replyAddresses } from "@/utils/mail";

const props = defineProps({ thread: { type: String, required: true } });
const router = useRouter();
// the list the back arrow returns to
const inbox = { name: boot.has_inbox ? "Chat" : "Mail" };

const scroller = ref(null);
const content = ref(null);
const error = ref("");
// replies on their way to the server, shown under the thread's own mails
const sending = ref([]);
// an earlier mail the user chose to answer; without one a reply answers the latest mail
const composer = ref(null);
const target = ref(null);
const all = ref(false);
// true while the user is at the latest mail: new ones, and frames that grow, keep it in view
let atEnd = true;
let sizes = null;

const data = computed(() => mailThreads[props.thread]);
const mails = computed(() => [...(data.value?.mails || []), ...sending.value]);
const last = computed(() => data.value?.mails.at(-1));
const answered = computed(() => target.value || last.value);
const row = computed(() => mail.rows.find((r) => r.thread === props.thread));
const subject = computed(() => data.value?.subject || row.value?.subject || "Email");
const mailbox = computed(() => mail.mailboxes.find((m) => m.name === data.value?.email_account));
const ownAddress = computed(() => mailbox.value?.email || data.value?.email_account || "");

// the customer's side of the conversation: everyone who wrote in, or whom our first mail went to
const customers = computed(() => {
	const items = data.value?.mails || [];
	const senders = items
		.filter((m) => m.sent_or_received === "Received")
		.map((m) => ({ name: m.sender_full_name || personName(m.sender), address: m.sender }));
	if (senders.length) return senders;
	return addressesIn(items[0]?.recipients).map((a) => ({ name: personName(a), address: a }));
});
const who = computed(() => {
	const names = [...new Set(customers.value.map((c) => c.name))];
	if (names.length) return names.slice(0, 3).join(", ");
	const first = (row.value?.people || []).find((p) => p !== "me");
	return first ? personName(first) : "Email";
});

// the first customer's bare address, without the name around it
const address = computed(() =>
	(addressesIn(customers.value[0]?.address)[0] || "").replace(/^.*<|>.*$/g, "")
);

const menu = computed(() => {
	const record = data.value?.mails.find((m) => m.record)?.record;
	return [
		record && {
			label: `Open the ${record.doctype === "CRM Deal" ? "deal" : "lead"}`,
			onClick: () =>
				router.push({
					name: record.doctype === "CRM Deal" ? "Deal" : "Lead",
					params: { name: record.name },
				}),
		},
		address.value && {
			label: "Copy the email address",
			onClick: () => navigator.clipboard?.writeText(address.value),
		},
	].filter(Boolean);
});

watch(
	() => props.thread,
	(name) => {
		mail.open = name;
		sending.value = [];
		target.value = null;
		all.value = false;
		open(name);
	},
	{ immediate: true }
);

async function open(name) {
	error.value = "";
	atEnd = true;
	if (mailThreads[name]) toEnd();
	try {
		await loadMailThread(name);
		toEnd();
		markThreadSeen(name);
	} catch (e) {
		if (!mailThreads[name]) error.value = errorText(e, "This email couldn't be loaded.");
	}
}

// Reply or Reply all on one mail: the reply box now answers that mail, not the latest one.
function answer(item, toAll) {
	target.value = item.name === last.value?.name ? null : item;
	all.value = toAll;
	composer.value?.focus();
}

// Sends a reply: its bubble shows at once. Resolves to "" or to why it failed.
async function send({ text, files, all }) {
	const to = answered.value;
	const draft = {
		name: `sending-${Date.now()}`,
		sent_or_received: "Sent",
		sender: ownAddress.value,
		recipients: replyAddresses(to, ownAddress.value, all).join(", "),
		content: asHtml(text),
		communication_date: dayjs().format("YYYY-MM-DD HH:mm:ss"),
		attachments: files.map((f) => ({ ...f, url: f.file_url })),
		pending: true,
	};
	sending.value = [...sending.value, draft];
	toEnd({ smooth: true });
	try {
		await post("sales_one.api.mail.reply", {
			thread: props.thread,
			text,
			reply_all: all ? 1 : 0,
			files: files.map((f) => f.name),
			mail: to?.name,
		});
		target.value = null;
		await loadMailThread(props.thread);
		reloadMail();
		return "";
	} catch (e) {
		return errorText(e, "The reply wasn't sent. Please try again.");
	} finally {
		sending.value = sending.value.filter((m) => m.name !== draft.name);
		toEnd({ smooth: true });
	}
}

// typed text as the HTML a mail holds: escaped, its line breaks kept
function asHtml(text) {
	const holder = document.createElement("div");
	holder.textContent = text;
	return holder.innerHTML.replace(/\n/g, "<br>");
}

function newDay(index) {
	if (index === 0) return true;
	return !dayjs(mails.value[index].communication_date).isSame(
		mails.value[index - 1].communication_date,
		"day"
	);
}

function onScroll() {
	const el = scroller.value;
	atEnd = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
}

async function toEnd({ smooth = false } = {}) {
	atEnd = true;
	await nextTick();
	const el = scroller.value;
	if (el) el.scrollTo({ top: el.scrollHeight, behavior: smooth ? "smooth" : "auto" });
}

// a designed mail's frame grows as it loads, and the reply box as it fills: stay at the latest mail
watch(content, (el) => {
	sizes?.disconnect();
	if (!el) return;
	sizes = new ResizeObserver(() => {
		if (atEnd && scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight;
	});
	sizes.observe(el);
	sizes.observe(scroller.value);
});

onBeforeUnmount(() => {
	sizes?.disconnect();
	if (mail.open === props.thread) mail.open = "";
});
</script>
