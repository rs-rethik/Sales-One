<template>
	<aside class="side-panel on-blue w-16 shrink-0 flex-col lg:w-60" aria-label="Sales One">
		<div class="flex h-14 items-center justify-center gap-2.5 px-4 lg:justify-start">
			<BrandLogo class="size-7" />
			<span class="hidden text-base font-semibold text-ink-gray-9 lg:inline">Sales One</span>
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
			<template v-if="boot.is_manager">
				<p
					class="hidden px-2.5 pb-1 pt-4 text-xs font-semibold uppercase tracking-wider text-ink-gray-5 lg:block"
				>
					Manager
				</p>
				<hr class="mx-2 my-2 border-outline-gray-1 lg:hidden" />
				<SideLink
					label="Approvals"
					icon="check"
					:to="{ name: 'Team', hash: '#approvals' }"
					:active="route.name === 'Team' && route.hash === '#approvals'"
				/>
				<SideLink label="Settings" icon="settings" href="/app/sales-one-settings" />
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
		// everyone: a manager sees every salesperson, a regional manager their team, a rep themselves
		{
			label: "Team",
			icon: "users",
			to: { name: "Team" },
			match: route.hash === "#approvals" ? [] : ["Team"],
		},
		{ label: "Me", icon: "user", to: { name: "Me" }, match: ["Me"] },
	].filter(Boolean)
);
</script>
