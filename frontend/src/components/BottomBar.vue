<template>
	<!-- WhatsApp's tab bar: equal tabs across the bottom, clear of the phone's home bar -->
	<nav
		class="safe-bottom relative shrink-0 border-t border-wa-divider bg-wa-panel"
		aria-label="Sales One"
	>
		<!-- the floating ＋ over the page (new lead or deal). Not on Stock: it would cover its rows -->
		<div v-if="!is('Stock')" class="absolute bottom-full right-4 z-10 mb-4">
			<button
				type="button"
				class="fab grid size-14 place-items-center rounded-2xl bg-wa-green text-white"
				aria-label="Create"
				@click="openNew()"
			>
				<LucidePlus class="size-7" />
			</button>
		</div>
		<div class="mx-auto grid w-full max-w-lg grid-cols-2 items-center px-1 pb-1 pt-1.5">
			<NavTab to="Pipeline" label="Lead/Deal" :active="is('Pipeline', 'Deal', 'Lead')">
				<LucideBriefcase class="size-6" />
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
import { openNew } from "@/ui";

const route = useRoute();
const is = (...names) => names.includes(route.name);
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
