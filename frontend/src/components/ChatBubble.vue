<template>
	<div
		class="row flex transition-colors duration-200"
		:class="[
			mine ? 'justify-end' : 'justify-start',
			active && 'bg-[color-mix(in_srgb,var(--wa-green)_14%,transparent)]',
			hasReactions && 'mb-5',
		]"
	>
		<!-- WhatsApp bubbles: white for the customer, light green for ours, a corner where the tail is.
		     Press and hold (or right-click, or the arrow on a laptop) opens the message's actions. -->
		<div
			ref="bubble"
			class="bubble group relative flex max-w-[85%] flex-col rounded-lg px-2 pb-1 pt-1.5 text-[15px] leading-5 text-wa-text sm:max-w-[65%]"
			:class="mine ? 'rounded-tr-none bg-wa-out' : 'rounded-tl-none bg-wa-in'"
			@pointerdown="onDown"
			@pointermove="onMove"
			@pointerup="cancelHold"
			@pointercancel="cancelHold"
			@pointerleave="cancelHold"
			@contextmenu="onContext"
		>
			<button
				v-if="hasMenu"
				type="button"
				class="absolute right-1 top-1 z-10 hidden size-6 place-items-center rounded-full text-wa-icon opacity-0 transition-opacity focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:hover)]:grid"
				:class="mine ? 'bg-wa-out' : 'bg-wa-in'"
				aria-label="Message actions"
				aria-haspopup="menu"
				@click="openMenu"
			>
				<LucideChevronDown class="size-4" />
			</button>
			<span
				v-if="showSender && message.sender_label"
				class="px-1 pb-0.5 text-[13px] font-medium text-wa-green-deep"
				>{{ message.sender_label }}</span
			>
			<p v-if="message.is_deleted" class="px-1 italic text-wa-muted">
				This message was deleted.
			</p>
			<template v-else>
				<!-- the message this one answers -->
				<div
					v-if="message.quoted"
					class="mb-1 flex flex-col rounded-md border-l-4 border-wa-green bg-[color-mix(in_srgb,currentColor_7%,transparent)] px-2 py-1 text-[13px] leading-[1.35]"
				>
					<!-- in a group the quoted message's writer is not known here: no name then -->
					<span v-if="quotedName" class="font-medium text-wa-green-deep">{{
						quotedName
					}}</span>
					<span class="line-clamp-2 break-words text-wa-muted">{{
						message.quoted.body || quotedKind
					}}</span>
				</div>
				<template v-if="message.has_media">
					<a
						v-if="message.message_type === 'image'"
						:href="mediaUrl"
						target="_blank"
						rel="noopener"
						class="-mx-1 -mt-0.5 mb-1 block"
					>
						<img
							:src="`${mediaUrl}&thumb=1`"
							class="max-h-72 rounded-md"
							loading="lazy"
							alt="Photo"
						/>
					</a>
					<audio
						v-else-if="message.message_type === 'audio'"
						:src="mediaUrl"
						controls
						preload="none"
						class="mb-1 w-60"
					/>
					<video
						v-else-if="message.message_type === 'video'"
						:src="mediaUrl"
						controls
						preload="none"
						class="mb-1 max-h-72 rounded-md"
					/>
					<a
						v-else
						:href="mediaUrl"
						target="_blank"
						rel="noopener"
						class="mb-1 flex items-center gap-2 rounded-md bg-black/5 px-2 py-2 text-sm"
					>
						<LucideFileText class="size-5 shrink-0 text-wa-icon" />
						<span class="truncate">{{ message.media_filename || "Document" }}</span>
					</a>
				</template>
				<!-- text is shown as text: Vue escapes it -->
				<p v-if="message.body" class="whitespace-pre-wrap break-words px-1">
					{{ message.body }}
				</p>
				<p v-else-if="!message.has_media" class="px-1 italic text-wa-muted">
					{{ kindText }}
				</p>
			</template>
			<span
				class="flex items-center justify-end gap-1 self-end pl-3 text-[11px] leading-4 tabular-nums text-wa-muted"
			>
				<span v-if="failed" class="font-medium text-ink-red-6">Not sent</span>
				<span v-else-if="message.edited_on && !message.is_deleted">Edited</span>
				{{ dayjs(message.message_timestamp).format("h:mm a") }}
				<component
					:is="tick.icon"
					v-if="mine && tick"
					class="size-4"
					:class="tick.read && 'text-wa-tick-read'"
					:title="tick.title"
				/>
			</span>
			<!-- reactions hang off the bubble's lower edge, as in WhatsApp -->
			<button
				v-if="hasReactions"
				type="button"
				class="absolute -bottom-5 flex h-6 items-center gap-0.5 rounded-full border border-wa-divider bg-wa-panel px-1.5 text-[13px] leading-none"
				:class="mine ? 'right-2' : 'left-2'"
				:aria-label="`Reactions: ${reactionList.map((r) => r.emoji).join(' ')}`"
				@click="openMenu"
			>
				<span v-for="r in reactionList" :key="r.emoji">{{ r.emoji }}</span>
				<span v-if="reactionTotal > 1" class="pl-0.5 text-[12px] text-wa-muted">{{
					reactionTotal
				}}</span>
			</button>
		</div>
	</div>
</template>

<script setup>
// One message in a chat. The customer's on the left, ours (a sales person's, the AI's) on the right.
import dayjs from "dayjs";
import { computed, onBeforeUnmount, ref } from "vue";
import LucideCheck from "~icons/lucide/check";
import LucideCheckCheck from "~icons/lucide/check-check";
import LucideClock from "~icons/lucide/clock";

const props = defineProps({
	message: { type: Object, required: true },
	// in a group, or when someone other than the user answered
	showSender: { type: Boolean, default: false },
	// the chat's name, for a quoted message of the customer's
	contact: { type: String, default: "" },
	// true while this message's actions are open
	active: { type: Boolean, default: false },
});
// menu(element): the user asked for this message's actions
const emit = defineEmits(["menu"]);

const HOLD_MS = 450;
const MOVE_PX = 10;
const KINDS = {
	image: "Photo",
	video: "Video",
	audio: "Voice message",
	document: "Document",
	location: "Location",
	contact: "Contact card",
	poll: "Poll",
	sticker: "Sticker",
};

const bubble = ref(null);
let hold = null;
let start = null;

const mine = computed(() => props.message.direction === "Outgoing");
const failed = computed(() => ["Failed", "Not Sent"].includes(props.message.send_status));
// Pranera Connect sends the file; its link to Periskope stays on the server
const mediaUrl = computed(
	() =>
		`/api/method/periskope_connector.api.inbox.media?message=${encodeURIComponent(
			props.message.name
		)}`
);
const kindText = computed(() => KINDS[props.message.message_type] || "Message");
const quotedName = computed(() =>
	props.message.quoted?.direction === "Outgoing" ? "You" : props.contact
);
const quotedKind = computed(() => KINDS[props.message.quoted?.message_type] || "Message");
// a deleted message, or one still on its way to WhatsApp, has no actions
const hasMenu = computed(
	() =>
		!props.message.is_deleted &&
		props.message.message_id &&
		!props.message.message_id.startsWith("local_")
);
// {who: emoji} -> each emoji once, the most used first
const reactionList = computed(() => {
	const counts = {};
	for (const emoji of Object.values(props.message.reactions || {}))
		counts[emoji] = (counts[emoji] || 0) + 1;
	return Object.entries(counts)
		.map(([emoji, count]) => ({ emoji, count }))
		.sort((a, b) => b.count - a.count);
});
const reactionTotal = computed(() => Object.keys(props.message.reactions || {}).length);
const hasReactions = computed(() => reactionTotal.value > 0 && !props.message.is_deleted);

function openMenu() {
	if (hasMenu.value) emit("menu", bubble.value);
}

// press and hold on a touch screen; a moving finger is a scroll, not a hold
function onDown(event) {
	if (event.pointerType === "mouse" || !hasMenu.value) return;
	start = { x: event.clientX, y: event.clientY };
	hold = setTimeout(() => {
		hold = null;
		navigator.vibrate?.(10);
		openMenu();
	}, HOLD_MS);
}
function onMove(event) {
	if (!hold) return;
	if (Math.hypot(event.clientX - start.x, event.clientY - start.y) > MOVE_PX) cancelHold();
}
function cancelHold() {
	clearTimeout(hold);
	hold = null;
}
// right-click on a laptop; on a phone it stops the browser's own menu over the held message
function onContext(event) {
	if (!hasMenu.value) return;
	event.preventDefault();
	if (event.pointerType !== "touch") openMenu();
}
onBeforeUnmount(cancelHold);
// Periskope's delivery state ("ack"): 0 waiting, 1-2 sent, 3 delivered, 4-5 read (blue ticks).
const tick = computed(() => {
	if (props.message.send_status === "Sending") return { icon: LucideClock, title: "Sending" };
	if (failed.value) return null;
	const ack = String(props.message.ack ?? "").toLowerCase();
	if (["4", "5", "read", "played"].includes(ack))
		return { icon: LucideCheckCheck, title: "Read", read: true };
	if (["3", "delivered"].includes(ack)) return { icon: LucideCheckCheck, title: "Delivered" };
	if (["0", "pending"].includes(ack)) return { icon: LucideClock, title: "Waiting to send" };
	return { icon: LucideCheck, title: "Sent" };
});
</script>

<style scoped>
.bubble {
	box-shadow: 0 1px 0.5px rgb(11 20 26 / 0.13);
}
/* a held message opens its actions, so a touch does not start a text selection (Copy is there) */
@media (pointer: coarse) {
	.bubble {
		-webkit-touch-callout: none;
		user-select: none;
	}
}
/* the highlight of the message whose actions are open runs the row's full width */
.row {
	margin-inline: -0.75rem;
	padding-inline: 0.75rem;
}
</style>
