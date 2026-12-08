<template>
	<Teleport to="body">
		<!-- over the whole screen: a tap outside closes it -->
		<div
			class="fixed inset-0 z-50 bg-[rgb(11_20_26/0.28)]"
			role="presentation"
			@click.self="emit('close')"
			@keydown.esc="emit('close')"
		>
			<!-- WhatsApp's row of quick reactions, above the held message -->
			<div
				v-if="can.react && !emojiOpen"
				ref="bar"
				class="menu-in absolute flex items-center gap-0.5 rounded-full bg-wa-panel px-1.5 py-1 shadow-overlay"
				:style="barStyle"
				role="group"
				aria-label="React"
			>
				<button
					v-for="emoji in QUICK"
					:key="emoji"
					type="button"
					class="grid size-10 place-items-center rounded-full text-2xl transition-transform active:scale-90"
					:class="own === emoji ? 'bg-wa-chip' : 'hover:bg-wa-chip'"
					:aria-label="own === emoji ? `Remove ${emoji}` : `React with ${emoji}`"
					:aria-pressed="own === emoji"
					@click="emit('react', own === emoji ? '' : emoji)"
				>
					{{ emoji }}
				</button>
				<button
					type="button"
					class="grid size-10 place-items-center rounded-full text-wa-icon hover:bg-wa-chip"
					aria-label="More emoji"
					@click="emojiOpen = true"
				>
					<LucidePlus class="size-5" />
				</button>
			</div>

			<div
				v-if="!emojiOpen"
				ref="menu"
				class="menu-in absolute flex w-56 flex-col rounded-xl bg-wa-panel py-1.5 text-base text-wa-text shadow-overlay outline-none"
				:style="menuStyle"
				role="menu"
				tabindex="-1"
				aria-label="Message actions"
			>
				<!-- deleting can't be undone: ask once more, in place -->
				<template v-if="step === 'delete'">
					<p class="px-4 pb-1 pt-2 text-sm text-wa-muted">
						Delete this message for everyone in the chat?
					</p>
					<button
						type="button"
						role="menuitem"
						class="item text-ink-red-6"
						@click="emit('delete')"
					>
						<LucideTrash2 class="size-5" />
						Delete for everyone
					</button>
					<button type="button" role="menuitem" class="item" @click="step = ''">
						<LucideX class="size-5 text-wa-icon" />
						Cancel
					</button>
				</template>
				<template v-else-if="step === 'pin'">
					<p class="px-4 pb-1 pt-2 text-sm text-wa-muted">Pin in the chat for</p>
					<button
						v-for="days in PIN_DAYS"
						:key="days"
						type="button"
						role="menuitem"
						class="item"
						@click="emit('pin', days)"
					>
						<LucidePin class="size-5 text-wa-icon" />
						{{ days === 1 ? "1 day" : `${days} days` }}
					</button>
					<button type="button" role="menuitem" class="item" @click="emit('pin', 0)">
						<LucidePinOff class="size-5 text-wa-icon" />
						Unpin
					</button>
				</template>
				<template v-else>
					<button type="button" role="menuitem" class="item" @click="emit('reply')">
						<LucideReply class="size-5 text-wa-icon" />
						Reply
					</button>
					<button
						v-if="can.forward"
						type="button"
						role="menuitem"
						class="item"
						@click="emit('forward')"
					>
						<LucideForward class="size-5 text-wa-icon" />
						Forward
					</button>
					<button
						v-if="message.body"
						type="button"
						role="menuitem"
						class="item"
						@click="emit('copy')"
					>
						<LucideCopy class="size-5 text-wa-icon" />
						Copy
					</button>
					<button
						v-if="can.pin"
						type="button"
						role="menuitem"
						class="item"
						@click="step = 'pin'"
					>
						<LucidePin class="size-5 text-wa-icon" />
						Pin
					</button>
					<button
						v-if="can.edit"
						type="button"
						role="menuitem"
						class="item"
						@click="emit('edit')"
					>
						<LucidePencil class="size-5 text-wa-icon" />
						Edit
					</button>
					<button
						v-if="can.delete"
						type="button"
						role="menuitem"
						class="item text-ink-red-6"
						@click="step = 'delete'"
					>
						<LucideTrash2 class="size-5" />
						Delete
					</button>
				</template>
			</div>

			<!-- every emoji, in the keyboard's place -->
			<div v-if="emojiOpen" class="safe-bottom absolute inset-x-0 bottom-0 bg-wa-panel">
				<ChatEmojiPanel @pick="emit('react', $event)" />
			</div>
		</div>
	</Teleport>
</template>

<script setup>
// The actions of one WhatsApp message, opened by press and hold as in WhatsApp: quick reactions
// above the message and a menu below it. Pranera Connect does the work and decides who may do
// what (api/message_actions.py); here only what can work is offered.
import dayjs from "dayjs";
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import ChatEmojiPanel from "@/components/ChatEmojiPanel.vue";
import { useBackClose } from "@/utils/back";

const props = defineProps({
	message: { type: Object, required: true },
	chat: { type: Object, required: true },
	// the message's bubble, to open beside
	anchor: { type: Object, required: true },
});
const emit = defineEmits(["close", "react", "reply", "forward", "copy", "pin", "edit", "delete"]);

const QUICK = ["👍", "❤️", "😂", "😮", "😢", "🙏"];
const PIN_DAYS = [1, 7, 30];
// WhatsApp lets a message be edited in its first 15 minutes
const EDIT_MINUTES = 15;
const GAP = 8;

const bar = ref(null);
const menu = ref(null);
const barStyle = ref({ visibility: "hidden" });
const menuStyle = ref({ visibility: "hidden" });
const emojiOpen = ref(false);
const step = ref("");
// the phone's Back closes the menu (or the full emoji list first), as in WhatsApp
useBackClose(ref(true), () => emit("close"));
useBackClose(emojiOpen, () => (emojiOpen.value = false));

const mine = computed(() => props.message.direction === "Outgoing");
// our reaction is kept under the chat's own number
const own = computed(() => (props.message.reactions || {})[props.chat.whatsapp_number] || "");
const can = computed(() => {
	// Periskope does these; a Meta number's chat takes only a reply
	const periskope = props.chat.source !== "Meta";
	const fresh = dayjs().diff(props.message.message_timestamp, "minute") < EDIT_MINUTES;
	return {
		react: periskope,
		forward: periskope,
		pin: periskope,
		edit: periskope && mine.value && fresh && !!props.message.body,
		delete: periskope && mine.value,
	};
});

// The reactions go above the message and the menu below it, on the message's own side, both kept
// on the screen: a tall message fills it, so they then sit over the message.
function place() {
	const box = props.anchor.getBoundingClientRect();
	const high = window.innerHeight;
	const wide = window.innerWidth;
	const side = (width) => {
		const left = mine.value ? box.right - width : box.left;
		return `${Math.max(GAP, Math.min(left, wide - width - GAP))}px`;
	};
	// offset sizes: the opening animation scales the boxes, and that must not move them
	const menuTop = Math.max(
		GAP,
		Math.min(box.bottom + GAP, high - menu.value.offsetHeight - GAP)
	);
	menuStyle.value = { top: `${menuTop}px`, left: side(menu.value.offsetWidth) };
	if (!bar.value) return;
	const above = Math.min(box.top, menuTop) - bar.value.offsetHeight - GAP;
	barStyle.value = { top: `${Math.max(GAP, above)}px`, left: side(bar.value.offsetWidth) };
}

onMounted(async () => {
	await nextTick();
	place();
	menu.value?.focus();
	window.addEventListener("resize", place);
});
onBeforeUnmount(() => window.removeEventListener("resize", place));
</script>

<style scoped>
.item {
	display: flex;
	align-items: center;
	gap: 0.875rem;
	min-height: 2.75rem;
	padding: 0 1rem;
	text-align: left;
}
.item:hover,
.item:focus-visible {
	background: var(--wa-chip);
	outline: none;
}
.menu-in {
	animation: menu-in 0.16s cubic-bezier(0.2, 0.8, 0.2, 1) both;
}
@keyframes menu-in {
	from {
		opacity: 0;
		transform: scale(0.92);
	}
}
@media (prefers-reduced-motion: reduce) {
	.menu-in {
		animation: none;
	}
}
</style>
