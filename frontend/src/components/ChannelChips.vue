<template>
	<!-- channels: All mixes WhatsApp chats and email by time; Pranera One (P1) is still being built -->
	<div class="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4" aria-label="Channels">
		<button
			v-if="boot.has_inbox && boot.has_mail"
			type="button"
			class="chip"
			:class="chats.channel === 'all' ? 'chip-on' : 'chip-off'"
			:aria-pressed="chats.channel === 'all'"
			@click="setChannel('all')"
		>
			All <span class="tabular-nums">{{ chats.counts.all + mail.all }}</span>
		</button>
		<button
			v-if="boot.has_inbox"
			type="button"
			class="chip"
			:class="chats.channel === 'whatsapp' ? 'chip-on' : 'chip-off'"
			:aria-pressed="chats.channel === 'whatsapp'"
			aria-label="WhatsApp"
			@click="setChannel('whatsapp')"
		>
			<AppLogo app="whatsapp" class="size-5" />
			<span class="tabular-nums">{{ chats.counts.all }}</span>
		</button>
		<button
			v-if="boot.has_mail"
			type="button"
			class="chip"
			:class="chats.channel === 'email' ? 'chip-on' : 'chip-off'"
			:aria-pressed="chats.channel === 'email'"
			aria-label="Gmail"
			@click="setChannel('email')"
		>
			<AppLogo app="gmail" class="h-4 w-5" />
			<span class="tabular-nums">{{ mail.all }}</span>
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
</template>

<script setup>
// The channel chips at the top of the Chat tab. They pick what the list shows; an open chat or
// email stays open.
import { boot } from "@/boot";
import { chats, setChannel } from "@/chats";
import AppLogo from "@/components/AppLogo.vue";
import { mail } from "@/mail";
import { CHANNELS } from "@/utils/chat";
</script>

<style scoped>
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
