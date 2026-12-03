<template>
	<header
		class="on-blue safe-top box-content flex h-14 shrink-0 items-center gap-2.5 bg-chrome px-4"
	>
		<!-- phones: the brand is the menu button, a pill that opens the menu drawer; on a narrow phone
		     the logo alone. Tablets and laptops have the sidebar, which shows the brand. -->
		<button
			v-if="showSearch"
			type="button"
			class="tap -ml-1.5 flex h-10 shrink-0 items-center gap-2 rounded-full border border-outline-gray-2 bg-surface-gray-1 py-1 pl-1.5 pr-2.5 transition-colors hover:bg-surface-gray-2 active:bg-surface-gray-3 md:hidden"
			aria-label="Open menu"
			aria-haspopup="dialog"
			:aria-expanded="ui.menuOpen"
			@click="ui.menuOpen = true"
		>
			<BrandLogo class="size-7 shrink-0" />
			<span
				class="whitespace-nowrap text-base font-semibold text-ink-gray-9 max-[419px]:hidden"
				>Sales One</span
			>
			<LucideChevronDown class="size-4 shrink-0 text-ink-gray-6" aria-hidden="true" />
		</button>
		<!-- outside the app (no access yet) the brand only -->
		<template v-else>
			<BrandLogo class="size-7 shrink-0" />
			<span class="whitespace-nowrap text-base font-semibold text-ink-gray-9"
				>Sales One</span
			>
		</template>
		<div class="ml-auto flex items-center gap-2">
			<button
				v-if="showSearch"
				type="button"
				class="tap grid size-9 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3 md:hidden"
				aria-label="Search"
				@click="ui.searchOpen = true"
			>
				<LucideSearch class="size-5" />
			</button>
			<router-link
				v-if="showSearch"
				:to="{ name: 'Notifications' }"
				class="tap relative grid size-9 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
				:aria-label="
					notes.unread ? `Notifications, ${notes.unread} unread` : 'Notifications'
				"
			>
				<LucideBell class="size-5" />
				<span
					v-if="notes.unread"
					class="absolute -right-0.5 -top-0.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-surface-red-5 px-1 text-xs font-semibold tabular-nums text-white ring-2 ring-[color:var(--chrome)]"
					>{{ notes.unread > 99 ? "99+" : notes.unread }}</span
				>
			</router-link>
			<StatusPicker />
			<Dropdown :options="menu" placement="right">
				<button
					class="tap flex items-center gap-2 rounded-full py-1 pl-1 pr-1 text-sm text-ink-gray-8 hover:bg-surface-gray-2 active:bg-surface-gray-3 sm:pr-3"
					aria-label="Your account"
				>
					<span class="relative flex">
						<Avatar :label="boot.full_name" :image="boot.user_image" size="lg" />
						<!-- the status dot on the avatar, as in Teams -->
						<span
							v-if="attendance.state !== 'not_started'"
							class="absolute -bottom-1 -right-1 size-2.5 rounded-full ring-2 ring-[color:var(--chrome)]"
							:class="
								statusOf(
									attendance.state === 'on_duty' ? attendance.work_mode : ''
								).dot
							"
						/>
					</span>
					<span class="hidden sm:inline">{{ boot.full_name }}</span>
				</button>
			</Dropdown>
		</div>
	</header>
</template>

<script setup>
import { Avatar, Dropdown, useTheme } from "frappe-ui";
import { computed } from "vue";
import BrandLogo from "@/components/BrandLogo.vue";
import StatusPicker from "@/components/StatusPicker.vue";
import { attendance } from "@/attendance";
import { statusOf } from "@/utils/status";
import { boot } from "@/boot";
import { notes } from "@/notifications";
import { logOut } from "@/utils/session";
import { ui } from "@/ui";

// Outside the app's layout (check-in, no access) there is no search and no sidebar.
defineProps({ showSearch: { type: Boolean, default: true } });

const { currentTheme, toggleTheme } = useTheme();

const menu = computed(() => [
	{
		label: currentTheme.value === "dark" ? "Light mode" : "Dark mode",
		icon: currentTheme.value === "dark" ? "sun" : "moon",
		onClick: toggleTheme,
	},
	{ label: "Log out", icon: "log-out", onClick: logOut },
]);
</script>
