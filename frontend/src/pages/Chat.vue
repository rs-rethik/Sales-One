<template>
	<div class="flex min-h-0 flex-1">
		<!-- a phone shows one screen: the list, a chat or its info; a tablet shows the list with
		     the chat (or its info) beside it; a laptop all three -->
		<!-- the list follows the channel chip; the right pane follows what is open, so opening an
		     email from the All list keeps that list in place -->
		<ChatList
			class="md:max-w-[17.5rem] md:border-r md:border-wa-divider lg:max-w-[20rem] 2xl:max-w-[24rem]"
			:class="open && 'hidden md:flex'"
			:active-chat="name"
			:active-thread="thread"
		/>
		<MailThread v-if="thread" :key="thread" :thread="thread" />
		<template v-else>
			<ChatThread v-if="name" :key="name" :name="name" :class="info && 'hidden lg:flex'" />
			<!-- a laptop on the email list with nothing open -->
			<div
				v-else-if="chats.channel === 'email'"
				class="hidden min-h-0 flex-1 flex-col items-center justify-center gap-4 bg-gm-canvas px-8 text-center md:flex"
			>
				<AppLogo app="gmail" class="h-12 w-16" />
				<p class="max-w-sm text-base text-gm-muted">
					Pick an email on the left to read it and reply.
				</p>
			</div>
			<!-- a laptop with no chat open: a welcome on the wallpaper, like WhatsApp on the web -->
			<div
				v-else
				class="chat-wallpaper hidden min-h-0 flex-1 flex-col items-center justify-center border-b-[6px] border-wa-green bg-wa-chat-bg px-8 md:flex"
			>
				<div
					class="flex max-w-md flex-col items-center gap-3 rounded-[1.5rem] bg-wa-panel px-10 py-9 text-center shadow-[0_1px_2px_rgb(11_20_26/0.12)]"
				>
					<BrandLogo class="size-16" />
					<h2 class="text-2xl font-semibold text-wa-text">Pranera Sales One</h2>
					<p class="text-base text-wa-muted">
						Your customers' WhatsApp chats, with their deals a tap away. Pick a chat on
						the left to read and reply.
					</p>
					<p class="mt-2 flex items-center gap-1.5 text-sm text-wa-muted">
						<LucideShieldCheck class="size-4" />
						Sent through Pranera Connect from the company's numbers
					</p>
				</div>
			</div>
			<ChatInfo
				v-if="name && info"
				:name="name"
				class="lg:max-w-[24rem] lg:border-l lg:border-wa-divider"
			/>
			<!-- a wide laptop: the chat's deal and customer; the contact info takes its place -->
			<ChatPanel v-else-if="name && isWide" :name="name" />
		</template>
	</div>
</template>

<script setup>
// The Chat screen, the app's first page: Pranera Connect's WhatsApp chats inside Sales One.
import AppLogo from "@/components/AppLogo.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import ChatInfo from "@/components/ChatInfo.vue";
import ChatPanel from "@/components/ChatPanel.vue";
import ChatList from "@/components/ChatList.vue";
import ChatThread from "@/components/ChatThread.vue";
import MailThread from "@/components/MailThread.vue";
import { computed, watch } from "vue";
import { chats, setChannel, startChats } from "@/chats";
import { isWide } from "@/desktop";
import { startMail } from "@/mail";

const props = defineProps({
	name: { type: String, default: "" },
	info: { type: Boolean, default: false },
	// "" for the chats (and, under All, email mixed in), "mail" for email alone
	mode: { type: String, default: "" },
	thread: { type: String, default: "" },
});

const open = computed(() => props.name || props.thread);

// /chat/mail (the side menu for a user with only email, an old link): show the email list
watch(
	() => props.mode,
	(mode) => mode === "mail" && !props.thread && setChannel("email"),
	{ immediate: true }
);

// normally started when the app opens (App.vue); a direct link starts it here
startChats();
startMail();
</script>
