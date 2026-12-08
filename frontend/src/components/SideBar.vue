<template>
	<aside
		class="side-panel w-16 shrink-0 border-r border-outline-gray-1 flex-col lg:w-60"
		aria-label="Sales One"
	>
		<div class="flex h-14 items-center justify-center gap-2.5 px-4 lg:justify-start">
			<BrandLogo class="size-7" />
			<BrandName class="max-lg:hidden" />
		</div>
		<div class="px-2 pb-2 lg:px-3">
			<button
				type="button"
				class="flex h-10 w-full items-center justify-center gap-2 rounded-control border lg:h-9 border-outline-gray-2 bg-surface-base px-2.5 text-sm text-ink-gray-5 hover:border-outline-gray-3 lg:justify-start"
				aria-label="Search"
				title="Search (Ctrl K)"
				@click="ui.searchOpen = true"
			>
				<LucideSearch class="size-4 shrink-0" />
				<span class="hidden flex-1 text-left lg:inline">Search</span>
				<kbd
					class="hidden rounded-control border border-outline-gray-2 px-1 text-xs lg:inline"
					>Ctrl K</kbd
				>
			</button>
		</div>
		<nav class="flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto px-2 pb-3 lg:px-3">
			<SideLink
				v-for="link in links"
				:key="link.label"
				v-bind="link"
				:active="!!link.match?.includes(route.name)"
				@click="(event) => link.connect && openLink(event)"
			/>
			<template v-if="managerLinks.length">
				<p
					class="hidden px-2.5 pb-1 pt-4 text-xs font-semibold uppercase tracking-wider text-ink-gray-5 lg:block"
				>
					Manager
				</p>
				<hr class="mx-2 my-2 border-outline-gray-1 lg:hidden" />
				<SideLink
					v-for="link in managerLinks"
					:key="link.label"
					v-bind="link"
					:active="!!link.match?.includes(route.name)"
				/>
			</template>
		</nav>
		<div class="border-t border-outline-gray-1 p-2 lg:p-3">
			<button
				type="button"
				class="flex h-10 w-full items-center justify-center gap-2 rounded-pill bg-brand px-3 text-base font-medium text-white transition-colors hover:bg-surface-gray-9 active:scale-[0.98]"
				aria-label="New"
				title="New"
				@click="openNew()"
			>
				<LucidePlus class="size-4 shrink-0" /> <span class="hidden lg:inline">New</span>
			</button>
		</div>
	</aside>
</template>

<script setup>
import BrandLogo from "@/components/BrandLogo.vue";
import BrandName from "@/components/BrandName.vue";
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
