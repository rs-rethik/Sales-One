<template>
	<!-- white, as WhatsApp's top bar -->
	<header
		class="safe-top box-content flex h-12 shrink-0 items-center gap-2 bg-surface-base px-4 md:h-14"
		style="--header-bg: var(--surface-base)"
	>
		<!-- the brand: outside the app (no access yet), or on a phone; tablets and laptops have the
		     sidebar, which shows it -->
		<div
			v-if="!ui.barTitles"
			class="flex items-center gap-2"
			:class="showProfile && 'md:hidden'"
		>
			<BrandLogo class="size-6 shrink-0" />
			<BrandName />
		</div>
		<!-- a main page's title and actions (PageBody) -->
		<div id="page-title" class="flex min-w-0 flex-1 items-center gap-2" />
		<div class="ml-auto flex shrink-0 items-center gap-1">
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
import { logOut } from "@/utils/session";
import { ui } from "@/ui";

// Outside the app's layout (no access) the menu has no Profile and there is no sidebar.
const props = defineProps({ showProfile: { type: Boolean, default: true } });

const { currentTheme, toggleTheme } = useTheme();
const router = useRouter();

const menu = computed(() =>
	[
		props.showProfile && {
			label: "Profile",
			icon: "lucide-user",
			onClick: () => router.push({ name: "Profile" }),
		},
		{
			label: currentTheme.value === "dark" ? "Light mode" : "Dark mode",
			icon: currentTheme.value === "dark" ? "lucide-sun" : "lucide-moon",
			onClick: toggleTheme,
		},
		{ label: "Log out", icon: "lucide-log-out", onClick: logOut },
	].filter(Boolean)
);
</script>
