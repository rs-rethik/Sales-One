<template>
	<!-- a flat tab bar across the bottom, as in WhatsApp, clear of the phone's home bar -->
	<nav
		class="safe-bottom relative shrink-0 border-t border-wa-divider bg-wa-panel"
		aria-label="Sales One"
	>
		<!-- on the inbox, search floats over the list like WhatsApp's new chat button -->
		<button
			v-if="is('Chat')"
			type="button"
			class="absolute -top-[4.5rem] right-4 z-10 grid size-14 place-items-center rounded-2xl bg-wa-green text-white shadow-raised transition-transform active:scale-95"
			aria-label="Search"
			@click="ui.searchOpen = true"
		>
			<LucideSearch class="size-6" />
		</button>
		<div class="mx-auto grid w-full max-w-lg grid-cols-5 items-center px-1 pb-1 pt-1.5">
			<NavTab to="Today" label="Home" :active="is('Today')">
				<LucideHouse class="size-6" />
			</NavTab>
			<NavTab to="Pipeline" label="Deals" :active="is('Pipeline', 'Deal', 'Lead')">
				<LucideBriefcase class="size-6" />
			</NavTab>
			<div class="flex justify-center">
				<button
					type="button"
					class="grid size-14 place-items-center rounded-full bg-wa-green text-white shadow-raised transition-transform active:scale-95"
					aria-label="Create"
					@click="openNew()"
				>
					<LucidePlus class="size-7" />
				</button>
			</div>
			<NavTab
				v-if="boot.has_inbox"
				to="Chat"
				label="Chat"
				:active="is('Chat', 'ChatThread', 'ChatInfo')"
				:badge="ui.counts.unread"
			>
				<LucideMessageCircle class="size-6" />
			</NavTab>
			<span v-else />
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
</script>
