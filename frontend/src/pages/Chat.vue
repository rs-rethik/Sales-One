<template>
	<div class="flex min-h-0 flex-1">
		<!-- a phone shows one screen: the list, a chat or its info; a laptop shows the list and the
		     chat side by side, with the info beside them -->
		<ChatList
			class="lg:max-w-[26rem] lg:border-r lg:border-wa-divider"
			:class="name && 'hidden lg:flex'"
			:active-chat="name"
		/>
		<ChatThread v-if="name" :key="name" :name="name" :class="info && 'hidden lg:flex'" />
		<!-- a laptop with no chat open: a welcome on the wallpaper, like WhatsApp on the web -->
		<div
			v-else
			class="chat-wallpaper hidden min-h-0 flex-1 flex-col items-center justify-center border-b-[6px] border-wa-green bg-wa-chat-bg px-8 lg:flex"
		>
			<div
				class="flex max-w-md flex-col items-center gap-3 rounded-[1.5rem] bg-wa-panel px-10 py-9 text-center shadow-[0_1px_2px_rgb(11_20_26/0.12)]"
			>
				<BrandLogo class="size-16" />
				<h2 class="text-2xl font-semibold text-wa-text">Pranera Sales One</h2>
				<p class="text-base text-wa-muted">
					Your customers' WhatsApp chats, with their deals a tap away. Pick a chat on the
					left to read and reply.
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
	</div>
</template>

<script setup>
// The Chat screen, the app's first page: Pranera Connect's WhatsApp chats inside Sales One.
import BrandLogo from "@/components/BrandLogo.vue";
import ChatInfo from "@/components/ChatInfo.vue";
import ChatList from "@/components/ChatList.vue";
import ChatThread from "@/components/ChatThread.vue";
import { startChats } from "@/chats";

defineProps({
	name: { type: String, default: "" },
	info: { type: Boolean, default: false },
});

// normally started when the app opens (App.vue); a direct link starts it here
startChats();
</script>
