<template>
	<!-- white, as WhatsApp's top bar -->
	<header
		class="safe-top box-content flex h-12 shrink-0 items-center gap-2 bg-surface-base px-4 md:h-14"
		style="--header-bg: var(--surface-base)"
	>
		<!-- phones: the brand is the menu button, a pill that opens the menu drawer (when MENU_DRAWER is
		     on); on a narrow phone the logo alone. Tablets and laptops have the sidebar, which shows the
		     brand. -->
		<button
			v-if="showSearch && MENU_DRAWER"
			type="button"
			class="tap -ml-1.5 flex h-10 shrink-0 items-center gap-2 rounded-full border border-outline-gray-2 bg-surface-gray-1 py-1 pl-1.5 pr-2.5 transition-colors hover:bg-surface-gray-2 active:bg-surface-gray-3 md:hidden"
			aria-label="Open menu"
			aria-haspopup="dialog"
			:aria-expanded="ui.menuOpen"
			@click="ui.menuOpen = true"
		>
			<BrandLogo class="size-7 shrink-0" />
			<BrandName class="max-[419px]:hidden" />
			<LucideChevronDown class="size-4 shrink-0 text-ink-gray-6" aria-hidden="true" />
		</button>
		<!-- the brand only: outside the app (no access yet), or on a phone while the drawer is off -->
		<div
			v-else-if="!ui.barTitles"
			class="flex items-center gap-2"
			:class="showSearch && 'md:hidden'"
		>
			<BrandLogo class="size-6 shrink-0" />
			<BrandName />
		</div>
		<!-- a main page's title and actions (PageBody) -->
		<div id="page-title" class="flex min-w-0 flex-1 items-center gap-2" />
		<div class="ml-auto flex shrink-0 items-center gap-1">
			<router-link
				v-if="showSearch"
				:to="{ name: 'Notifications' }"
				class="tap relative grid size-8 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
				:aria-label="
					notes.unread ? `Notifications, ${notes.unread} unread` : 'Notifications'
				"
			>
				<LucideBell class="size-[18px]" />
				<span
					v-if="notes.unread"
					class="absolute -right-0.5 -top-0.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-surface-red-5 px-1 text-xs font-semibold tabular-nums text-white ring-2 ring-[color:var(--header-bg)]"
					>{{ notes.unread > 99 ? "99+" : notes.unread }}</span
				>
			</router-link>
			<Dropdown :options="menu" placement="right">
				<button
					class="tap flex items-center gap-2 rounded-full py-1 pl-1 pr-1 text-sm text-ink-gray-8 hover:bg-surface-gray-2 active:bg-surface-gray-3 sm:pr-3"
					aria-label="Your account"
				>
					<Avatar :label="boot.full_name" :image="boot.user_image" size="md" />
					<span class="hidden sm:inline">{{ boot.full_name }}</span>
				</button>
			</Dropdown>
		</div>
	</header>
</template>

<script setup>
import { Avatar, Dropdown, useTheme } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";
import BrandLogo from "@/components/BrandLogo.vue";
import BrandName from "@/components/BrandName.vue";
import { boot } from "@/boot";
import { MENU_DRAWER } from "@/nav";
import { notes } from "@/notifications";
import { logOut } from "@/utils/session";
import { ui } from "@/ui";

// Outside the app's layout (no access) there is no search and no sidebar.
defineProps({ showSearch: { type: Boolean, default: true } });

const { currentTheme, toggleTheme } = useTheme();
const router = useRouter();

const menu = computed(() => [
	{ label: "Profile", icon: "lucide-user", onClick: () => router.push({ name: "Profile" }) },
	{
		label: currentTheme.value === "dark" ? "Light mode" : "Dark mode",
		icon: currentTheme.value === "dark" ? "lucide-sun" : "lucide-moon",
		onClick: toggleTheme,
	},
	{ label: "Log out", icon: "lucide-log-out", onClick: logOut },
]);
</script>
