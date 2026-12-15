<template>
	<!-- WhatsApp's tab bar: equal tabs across the bottom, clear of the phone's home bar -->
	<nav
		class="safe-bottom relative shrink-0 border-t border-wa-divider bg-wa-panel"
		aria-label="Sales One"
	>
		<!-- WhatsApp's floating buttons over the page: ＋ (new lead, deal, quote...) and a smaller
		     search above it (the top bar has no search on a phone). Not on Stock: they would cover
		     its rows, and it has its own search and a ＋ in its header -->
		<div
			v-if="!is('Stock')"
			class="absolute bottom-full right-4 z-10 mb-4 flex flex-col items-center gap-3"
		>
			<button
				type="button"
				class="fab grid size-11 place-items-center rounded-xl bg-wa-panel text-wa-text"
				aria-label="Search"
				@click="ui.searchOpen = true"
			>
				<LucideSearch class="size-5" />
			</button>
			<button
				type="button"
				class="fab grid size-14 place-items-center rounded-2xl bg-wa-green text-white"
				aria-label="Create"
				@click="openNew()"
			>
				<LucidePlus class="size-7" />
			</button>
		</div>
		<div
			class="mx-auto grid w-full max-w-lg items-center px-1 pb-1 pt-1.5"
			:class="hasChat ? 'grid-cols-4' : 'grid-cols-3'"
		>
			<NavTab to="Today" label="Home" :active="is('Today')">
				<LucideHouse class="size-6" />
			</NavTab>
			<NavTab to="Pipeline" label="Lead/Deal" :active="is('Pipeline', 'Deal', 'Lead')">
				<LucideBriefcase class="size-6" />
			</NavTab>
			<!-- WhatsApp chats and email; a user with only email opens on it -->
			<NavTab
				v-if="hasChat"
				:to="boot.has_inbox ? 'Chat' : 'Mail'"
				label="Chat"
				:active="is('Chat', 'ChatThread', 'ChatInfo', 'Mail', 'MailThread')"
				:badge="ui.counts.unread + ui.counts.mail"
			>
				<LucideMessageCircle class="size-6" />
			</NavTab>
			<NavTab to="Stock" label="Stock" :active="is('Stock')">
				<LucideBox class="size-6" />
			</NavTab>
		</div>
	</nav>
</template>

<script setup>
import { useRoute } from "vue-router";
import NavTab from "@/components/NavTab.vue";
import { boot } from "@/boot";
import { openNew, ui } from "@/ui";

const route = useRoute();
const is = (...names) => names.includes(route.name);
const hasChat = boot.has_inbox || boot.has_mail;
</script>

<style scoped>
.fab {
	box-shadow: 0 1px 3px rgb(11 20 26 / 0.2), 0 4px 10px rgb(11 20 26 / 0.16);
	transition: transform 0.15s ease;
}
.fab:active {
	transform: scale(0.94);
}
</style>
