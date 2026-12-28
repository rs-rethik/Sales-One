<template>
	<!-- a tablet's side rail: every page as an icon with its name -->
	<aside
		class="side-panel w-[5.25rem] shrink-0 flex-col border-r border-outline-gray-1"
		aria-label="Sales One"
	>
		<router-link
			:to="{ name: 'Today' }"
			class="grid h-14 shrink-0 place-items-center"
			aria-label="Sales One, home"
		>
			<BrandLogo class="size-8" />
		</router-link>
		<div class="flex shrink-0 flex-col gap-1 px-1.5 pb-1">
			<button
				type="button"
				class="flex h-[3.25rem] w-full flex-col items-center justify-center gap-1 rounded-field bg-brand text-xs font-semibold text-white transition-colors hover:bg-surface-gray-9 active:scale-[0.98]"
				@click="openNew()"
			>
				<LucidePlus class="size-5" /> New
			</button>
			<button
				type="button"
				class="flex h-[3.25rem] w-full flex-col items-center justify-center gap-1 rounded-field text-xs font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
				title="Search (Ctrl K)"
				@click="ui.searchOpen = true"
			>
				<LucideSearch class="size-5" /> Search
			</button>
		</div>
		<nav class="no-scrollbar flex min-h-0 flex-1 flex-col gap-1 overflow-y-auto px-1.5 pb-3">
			<SideLink
				v-for="link in links"
				:key="link.label"
				v-bind="link"
				:active="!!link.match?.includes(route.name)"
				@click="(event) => link.connect && openLink(event)"
			/>
			<template v-if="managerLinks.length">
				<hr class="mx-2 my-1 border-outline-gray-1" />
				<SideLink
					v-for="link in managerLinks"
					:key="link.label"
					v-bind="link"
					:active="!!link.match?.includes(route.name)"
				/>
			</template>
		</nav>
	</aside>
</template>

<script setup>
import BrandLogo from "@/components/BrandLogo.vue";
import SideLink from "@/components/SideLink.vue";
import { useNavLinks } from "@/nav";
import { openNew, ui } from "@/ui";
import { openConnect } from "@/utils/connect";

const { links, managerLinks, route } = useNavLinks();

function openLink(event) {
	event.preventDefault();
	openConnect("/today", event);
}
</script>
