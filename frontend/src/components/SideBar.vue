<template>
	<aside
		class="side-panel w-60 shrink-0 flex-col border-r border-outline-gray-1"
		aria-label="Sales One"
	>
		<div class="flex h-14 items-center gap-2.5 px-4">
			<BrandLogo class="size-7" />
			<span class="text-base font-semibold text-ink-gray-9">Sales One</span>
		</div>
		<div class="px-3 pb-2">
			<button
				type="button"
				class="flex w-full items-center gap-2 rounded-lg border border-outline-gray-2 bg-surface-base px-2.5 py-1.5 text-sm text-ink-gray-5 hover:border-outline-gray-3"
				@click="ui.searchOpen = true"
			>
				<LucideSearch class="size-4" />
				<span class="flex-1 text-left">Search</span>
				<kbd class="rounded border border-outline-gray-2 px-1 text-xs">Ctrl K</kbd>
			</button>
		</div>
		<nav class="flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto px-3 pb-3">
			<SideLink
				v-for="link in links"
				:key="link.label"
				v-bind="link"
				:active="!!link.match?.includes(route.name)"
				@click="(event) => link.connect && openLink(event)"
			/>
			<template v-if="boot.is_manager">
				<p
					class="px-2.5 pb-1 pt-4 text-xs font-semibold uppercase tracking-wider text-ink-gray-5"
				>
					Manager
				</p>
				<SideLink
					label="Team"
					icon="users"
					:to="{ name: 'Team' }"
					:active="route.name === 'Team' && route.hash !== '#approvals'"
				/>
				<SideLink
					label="Approvals"
					icon="check"
					:to="{ name: 'Team', hash: '#approvals' }"
					:active="route.name === 'Team' && route.hash === '#approvals'"
				/>
				<SideLink label="Settings" icon="settings" href="/app/sales-one-settings" />
			</template>
		</nav>
		<div class="border-t border-outline-gray-1 p-3">
			<button
				type="button"
				class="flex w-full items-center justify-center gap-2 rounded-lg bg-surface-gray-10 px-3 py-2 text-base font-medium text-ink-base hover:opacity-90"
				@click="openNew()"
			>
				<LucidePlus class="size-4" /> New
			</button>
		</div>
	</aside>
</template>

<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import BrandLogo from "@/components/BrandLogo.vue";
import SideLink from "@/components/SideLink.vue";
import { boot } from "@/boot";
import { openNew, ui } from "@/ui";
import { openConnect } from "@/utils/connect";

const route = useRoute();

function openLink(event) {
	event.preventDefault();
	openConnect("/today", event);
}

const links = computed(() =>
	[
		{ label: "Today", icon: "sun", to: { name: "Today" }, match: ["Today"] },
		{
			label: "Pipeline",
			icon: "kanban",
			to: { name: "Pipeline" },
			count: ui.counts.deals,
			match: ["Pipeline", "Deal", "Lead"],
		},
		{
			label: "Customers",
			icon: "building",
			to: { name: "Customers" },
			match: ["Customers", "Customer"],
		},
		{ label: "Quotes and orders", icon: "file", to: { name: "Quotes" }, match: ["Quotes"] },
		{
			label: "Visits",
			icon: "map-pin",
			to: { name: "Visits" },
			match: ["Visits", "VisitCheckIn"],
		},
		// Pranera Connect, the WhatsApp app, opens on its own
		boot.has_inbox && {
			label: "Pranera Connect",
			icon: "message",
			href: "/whatsapp/today",
			count: ui.counts.unread,
			connect: true,
		},
		{ label: "Catalogue and stock", icon: "package", to: { name: "Stock" }, match: ["Stock"] },
		{ label: "Me", icon: "user", to: { name: "Me" }, match: ["Me"] },
	].filter(Boolean)
);
</script>
