<template>
	<div class="flex" :class="mine ? 'justify-end' : 'justify-start'">
		<!-- WhatsApp bubbles: white for the customer, light green for ours, a corner where the tail is -->
		<div
			class="bubble flex max-w-[85%] flex-col rounded-lg px-2 pb-1 pt-1.5 text-[15px] leading-5 text-wa-text sm:max-w-[65%]"
			:class="mine ? 'rounded-tr-none bg-wa-out' : 'rounded-tl-none bg-wa-in'"
		>
			<span
				v-if="showSender && message.sender_label"
				class="px-1 pb-0.5 text-[13px] font-medium text-wa-green-deep"
				>{{ message.sender_label }}</span
			>
			<p v-if="message.is_deleted" class="px-1 italic text-wa-muted">
				This message was deleted.
			</p>
			<template v-else>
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
				{{ dayjs(message.message_timestamp).format("h:mm a") }}
				<component
					:is="tick.icon"
					v-if="mine && tick"
					class="size-4"
					:class="tick.read && 'text-wa-tick-read'"
					:title="tick.title"
				/>
			</span>
		</div>
	</div>
</template>

<script setup>
// One message in a chat. The customer's on the left, ours (a sales person's, the AI's) on the right.
import dayjs from "dayjs";
import { computed } from "vue";
import LucideCheck from "~icons/lucide/check";
import LucideCheckCheck from "~icons/lucide/check-check";
import LucideClock from "~icons/lucide/clock";

const props = defineProps({
	message: { type: Object, required: true },
	// in a group, or when someone other than the user answered
	showSender: { type: Boolean, default: false },
});

const mine = computed(() => props.message.direction === "Outgoing");
const failed = computed(() => ["Failed", "Not Sent"].includes(props.message.send_status));
// Pranera Connect sends the file; its link to Periskope stays on the server
const mediaUrl = computed(
	() =>
		`/api/method/periskope_connector.api.inbox.media?message=${encodeURIComponent(
			props.message.name
		)}`
);
const kindText = computed(() => {
	const kinds = {
		location: "Location",
		contact: "Contact card",
		poll: "Poll",
		sticker: "Sticker",
	};
	return kinds[props.message.message_type] || "Message";
});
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
</style>
