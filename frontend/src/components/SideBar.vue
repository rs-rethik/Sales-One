<template>
	<aside
		class="side-panel w-16 shrink-0 border-r border-outline-gray-1 flex-col lg:w-60"
		aria-label="Sales One"
	>
		<div class="flex h-14 items-center justify-center gap-2.5 px-4 lg:justify-start">
			<BrandLogo class="size-7" />
			<BrandName class="max-lg:hidden" />
		</div>
		<nav class="flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto px-2 pb-3 lg:px-3">
			<SideLink
				v-for="link in links"
				:key="link.label"
				v-bind="link"
				:active="!!link.match?.includes(route.name)"
			/>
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
import { openNew } from "@/ui";

const { links, route } = useNavLinks();
</script>
