<template>
	<!-- a floating bar over the canvas, clear of the phone's home bar -->
	<nav class="safe-bottom shrink-0 px-3 pb-2 pt-1" aria-label="Sales One">
		<div
			class="mx-auto grid w-full max-w-lg grid-cols-5 items-center rounded-[1.75rem] border border-outline-gray-1 bg-surface-base px-1 shadow-raised"
		>
			<NavTab to="Today" label="Today" :active="is('Today')">
				<LucideSun class="size-5" />
			</NavTab>
			<NavTab to="Pipeline" label="Pipeline" :active="is('Pipeline', 'Deal', 'Lead')">
				<LucideKanban class="size-5" />
			</NavTab>
			<div class="flex justify-center">
				<button
					type="button"
					class="grid size-12 place-items-center rounded-pill bg-brand text-white shadow-raised transition-transform active:scale-95"
					aria-label="Create"
					@click="openNew()"
				>
					<LucidePlus class="size-6" />
				</button>
			</div>
			<!-- Pranera Connect, the WhatsApp app, opens on its own -->
			<a
				v-if="boot.has_inbox"
				href="/whatsapp/today"
				class="relative flex flex-col items-center gap-0.5 pb-2 pt-2 text-sm font-medium text-ink-gray-5 transition-colors hover:text-ink-gray-7"
				@click.prevent="openConnect('/today', $event)"
			>
				<span class="relative grid h-7 w-14 place-items-center">
					<LucideMessageCircle class="size-5" />
					<span
						v-if="ui.counts.unread"
						class="absolute -top-1 right-1.5 min-w-[18px] rounded-full bg-surface-red-5 px-1 text-center text-xs font-semibold leading-[18px] text-white"
						>{{ ui.counts.unread > 99 ? "99+" : ui.counts.unread }}</span
					>
				</span>
				Connect
			</a>
			<span v-else />
			<NavTab
				to="Me"
				label="Me"
				:active="is('Me', 'Customers', 'Customer', 'Stock', 'Team', 'Quotes', 'Visits')"
			>
				<LucideUserRound class="size-5" />
			</NavTab>
		</div>
	</nav>
</template>

<script setup>
import { useRoute } from "vue-router";
import NavTab from "@/components/NavTab.vue";
import { boot } from "@/boot";
import { openNew, ui } from "@/ui";
import { openConnect } from "@/utils/connect";

const route = useRoute();
const is = (...names) => names.includes(route.name);
</script>
