<template>
	<header
		ref="bar"
		class="top-nav flex h-[3.375rem] shrink-0 items-stretch gap-3 border-b border-outline-gray-1 bg-surface-base px-4"
	>
		<router-link
			:to="{ name: 'Today' }"
			class="flex shrink-0 items-center gap-2"
			aria-label="Sales One, home"
		>
			<BrandLogo class="size-6 shrink-0" />
			<span class="text-[15px] font-extrabold tracking-tight text-brand-ink">SALES ONE</span>
		</router-link>

		<nav class="flex min-w-0 flex-1 items-stretch" aria-label="Sales One">
			<router-link
				v-for="link in shown"
				:key="link.label"
				:to="link.to"
				class="nav-link"
				:class="link.active && 'nav-link-on'"
				:aria-current="link.active ? 'page' : undefined"
			>
				{{ link.label }}
				<span
					v-if="link.count"
					class="rounded-full bg-surface-red-2 px-1.5 text-xs font-semibold leading-5 tabular-nums text-ink-red-8"
					>{{ link.count > 99 ? "99+" : link.count }}</span
				>
			</router-link>
			<Dropdown :options="moreMenu" placement="left">
				<button
					type="button"
					class="nav-link"
					:class="moreActive && 'nav-link-on'"
					aria-haspopup="menu"
				>
					More <LucideChevronDown class="size-3.5" />
				</button>
			</Dropdown>
		</nav>

		<div class="flex shrink-0 items-center gap-2">
			<button
				type="button"
				class="grid size-8 place-items-center rounded-control border border-outline-gray-2 text-ink-gray-8 hover:bg-surface-gray-2"
				aria-label="Search"
				title="Search (Ctrl K)"
				@click="ui.searchOpen = true"
			>
				<LucideSearch class="size-4" />
			</button>
			<router-link
				:to="{ name: 'Notifications' }"
				class="relative grid size-8 place-items-center rounded-control border border-outline-gray-2 text-ink-gray-8 hover:bg-surface-gray-2"
				:aria-label="
					notes.unread ? `Notifications, ${notes.unread} unread` : 'Notifications'
				"
				title="Notifications"
			>
				<LucideBell class="size-4" />
				<span
					v-if="notes.unread"
					class="absolute -right-1.5 -top-1.5 grid h-4 min-w-4 place-items-center rounded-full bg-surface-red-5 px-1 text-[10px] font-semibold tabular-nums text-white"
					>{{ notes.unread > 99 ? "99+" : notes.unread }}</span
				>
			</router-link>
			<div
				v-if="canDeal || createMenu.length"
				class="flex h-8 items-stretch rounded-control bg-brand"
			>
				<router-link
					v-if="canDeal"
					:to="{ name: 'NewDeal' }"
					class="flex items-center gap-1 rounded-l-control pl-3 pr-2.5 text-sm font-semibold text-white hover:bg-surface-gray-9"
				>
					<LucidePlus class="size-3.5" /> New deal
				</router-link>
				<Dropdown v-if="createMenu.length" :options="createMenu" placement="right">
					<button
						type="button"
						class="flex h-full items-center gap-1 text-sm font-semibold text-white hover:bg-surface-gray-9"
						:class="
							canDeal
								? 'rounded-r-control border-l border-white/30 px-1.5'
								: 'rounded-control px-3'
						"
						:aria-label="canDeal ? 'Create a lead or something else' : undefined"
						:title="canDeal ? 'New lead, quotation…' : undefined"
						aria-haspopup="menu"
					>
						<template v-if="!canDeal">New</template>
						<LucideChevronDown class="size-4" />
					</button>
				</Dropdown>
			</div>
			<Dropdown :options="accountMenu" placement="right">
				<button type="button" class="rounded-full" aria-label="Your account">
					<Avatar :label="boot.full_name" :image="boot.user_image" size="lg" />
				</button>
			</Dropdown>
		</div>
	</header>
</template>

<script setup>
// The laptop's top bar: the sections of the sales work, and everything else under More. A section
// that has no room moves into More, so none is ever cut off (the docked chat takes width from it).
import { Avatar, Dropdown } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import BrandLogo from "@/components/BrandLogo.vue";
import { boot } from "@/boot";
import { useNavLinks, useTopLinks } from "@/nav";
import { notes } from "@/notifications";
import { ui } from "@/ui";
import { useAccountMenu } from "@/utils/account";
import { createActions } from "@/utils/create";

const router = useRouter();
const accountMenu = useAccountMenu();
const topLinks = useTopLinks();
const { links, managerLinks, route } = useNavLinks();

const canDeal = boot.can_create?.["CRM Deal"] !== false;
const createMenu = createActions()
	.filter((action) => action.kind !== "deal")
	.map((action) => ({
		label: `New ${action.label.toLowerCase()}`,
		onClick: () => router.push({ name: action.route }),
	}));

const bar = ref(null);
const width = ref(1280);
let observer = null;
onMounted(() => {
	observer = new ResizeObserver(([entry]) => (width.value = entry.contentRect.width));
	observer.observe(bar.value);
});
onBeforeUnmount(() => observer?.disconnect());

// room for the sections, beside the brand and the buttons
const LINK_ROOM = [
	[970, 7],
	[850, 6],
	[760, 5],
	[650, 4],
];
const fits = computed(() => LINK_ROOM.find(([from]) => width.value >= from)?.[1] ?? 3);
const shown = computed(() => topLinks.value.slice(0, fits.value));

const IN_TOP_BAR = ["Today", "Pipeline", "Quotes and orders", "Catalogue and stock"];
const others = computed(() => [
	...topLinks.value.slice(fits.value),
	...links.value
		.filter((link) => !IN_TOP_BAR.includes(link.label))
		.concat(managerLinks.value)
		.map((link) => ({ ...link, active: !!link.match?.includes(route.name) })),
]);
const moreActive = computed(() => others.value.some((link) => link.active));
const moreMenu = computed(() => [
	...others.value.map((link) => ({
		label: link.count ? `${link.label} (${link.count})` : link.label,
		onClick: () => (link.href ? window.location.assign(link.href) : router.push(link.to)),
	})),
]);
</script>

<style scoped>
.nav-link {
	@apply relative flex shrink-0 items-center gap-1.5 px-2.5 text-[13px] font-medium text-ink-gray-7 transition-colors hover:text-ink-gray-9;
}
.nav-link-on {
	@apply font-semibold text-ink-gray-9;
}
.nav-link-on::after {
	content: "";
	@apply absolute inset-x-1.5 bottom-0 h-0.5 rounded-full bg-brand;
}
</style>
