<template>
	<Teleport to="body">
		<Transition name="drawer">
			<div
				v-if="ui.menuOpen"
				class="fixed inset-0 z-50 bg-[oklch(15%_0.03_262/0.5)] md:hidden"
				@click.self="close"
				@keydown.esc="close"
			>
				<aside
					ref="panel"
					role="dialog"
					aria-modal="true"
					aria-label="Menu"
					tabindex="-1"
					class="drawer-panel side-panel on-blue safe-top safe-bottom flex h-full w-[84%] max-w-[320px] flex-col rounded-r-card shadow-overlay outline-none"
				>
					<header class="flex h-16 shrink-0 items-center gap-2.5 px-4">
						<BrandLogo class="size-8" />
						<span class="flex-1 text-lg font-bold text-ink-gray-9">Sales One</span>
						<button
							type="button"
							class="tap grid size-10 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
							aria-label="Close menu"
							@click="close"
						>
							<LucideX class="size-5" />
						</button>
					</header>

					<nav class="flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto px-3 pb-3">
						<SideLink
							v-for="link in drawerLinks"
							:key="link.label"
							v-bind="link"
							expanded
							:active="!!link.match?.includes(route.name)"
						/>
						<template v-if="managerLinks.length">
							<p class="section">Manager</p>
							<SideLink
								v-for="link in managerLinks"
								:key="link.label"
								v-bind="link"
								expanded
								:active="!!link.match?.includes(route.name)"
							/>
						</template>
						<hr class="mx-2.5 my-2 border-outline-gray-1" />
						<button
							type="button"
							role="switch"
							:aria-checked="currentTheme === 'dark'"
							class="flex h-11 items-center gap-2.5 rounded-control px-2.5 text-base text-ink-gray-7 hover:bg-surface-gray-2"
							@click="toggleTheme"
						>
							<LucideMoon class="size-4 shrink-0" />
							<span class="flex-1 text-left">Dark mode</span>
							<span
								class="relative h-6 w-10 rounded-full transition-colors"
								:class="currentTheme === 'dark' ? 'bg-brand' : 'bg-surface-gray-3'"
								aria-hidden="true"
							>
								<span
									class="absolute top-0.5 size-5 rounded-full bg-[oklch(100%_0_0)] shadow transition-[left]"
									:class="currentTheme === 'dark' ? 'left-[18px]' : 'left-0.5'"
								/>
							</span>
						</button>
					</nav>

					<footer
						class="flex shrink-0 items-center gap-3 border-t border-outline-gray-1 p-3"
					>
						<span class="relative flex">
							<Avatar :label="boot.full_name" :image="boot.user_image" size="xl" />
							<span
								v-if="attendance.state !== 'not_started'"
								class="absolute -bottom-0.5 -right-0.5 size-3 rounded-full ring-2 ring-[color:var(--sidebar)]"
								:class="statusOf(onDuty ? attendance.work_mode : '').dot"
							/>
						</span>
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base font-semibold text-ink-gray-9">{{
								boot.full_name
							}}</span>
							<span class="truncate text-sm text-ink-gray-6">{{ dutyText }}</span>
						</span>
						<button
							type="button"
							class="tap grid size-10 shrink-0 place-items-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
							aria-label="Log out"
							title="Log out"
							@click="logOut"
						>
							<LucideLogOut class="size-5" />
						</button>
					</footer>
				</aside>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
// The phone's menu: the pages the bottom bar has no room for, in a drawer from the left (on a tablet or
// laptop the sidebar shows every page). It closes on a tap outside, Esc, the close button, or on going to a page.
import { Avatar, useTheme } from "frappe-ui";
import { computed, nextTick, ref, watch } from "vue";
import BrandLogo from "@/components/BrandLogo.vue";
import SideLink from "@/components/SideLink.vue";
import { attendance } from "@/attendance";
import { boot } from "@/boot";
import { useNavLinks } from "@/nav";
import { ui } from "@/ui";
import { timeOf } from "@/utils/format";
import { logOut } from "@/utils/session";
import { statusOf } from "@/utils/status";

// only what the bottom bar (Today, Pipeline, Connect, Me) and the top bar (search, bell) don't have
const { drawerLinks, managerLinks, route } = useNavLinks();
const { currentTheme, toggleTheme } = useTheme();
const panel = ref(null);

const onDuty = computed(() => attendance.state === "on_duty");
const dutyText = computed(() => {
	if (onDuty.value)
		return `${statusOf(attendance.work_mode).label} · since ${timeOf(attendance.since)}`;
	if (attendance.state === "ended") return "Day ended";
	return "Not on duty";
});

function close() {
	ui.menuOpen = false;
}

watch(
	() => route.fullPath,
	() => close()
);
watch(
	() => ui.menuOpen,
	async (open) => {
		if (!open) return;
		await nextTick();
		panel.value?.focus();
	}
);
</script>

<style scoped>
.section {
	padding: 0.875rem 0.625rem 0.25rem;
	font-size: 0.75rem;
	font-weight: 600;
	letter-spacing: 0.08em;
	text-transform: uppercase;
	color: var(--ink-gray-5);
}
.drawer-enter-active,
.drawer-leave-active {
	transition: opacity var(--duration-base) var(--ease-standard);
}
.drawer-enter-active .drawer-panel,
.drawer-leave-active .drawer-panel {
	transition: transform var(--duration-slow) var(--ease-standard);
}
.drawer-enter-from,
.drawer-leave-to {
	opacity: 0;
}
.drawer-enter-from .drawer-panel,
.drawer-leave-to .drawer-panel {
	transform: translateX(-100%);
}
</style>
