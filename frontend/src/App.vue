<template>
	<FrappeUIProvider>
		<Toaster position="top" :offset="8" swipe="up" />
		<div class="safe-x app-canvas flex h-full w-full flex-col overflow-hidden">
			<AppLayout v-if="route.meta.shell && boot.can_use">
				<router-view v-slot="{ Component }">
					<Transition name="page">
						<component :is="Component" :key="route.fullPath" />
					</Transition>
				</router-view>
			</AppLayout>
			<template v-else-if="route.meta.shell">
				<!-- signed in without the Sales One role: Today explains, the header keeps Log out -->
				<AppHeader :show-search="false" />
				<router-view />
			</template>
			<router-view v-else />
		</div>
	</FrappeUIProvider>
</template>

<script setup>
import { FrappeUIProvider, useTheme } from "frappe-ui";
import { Toaster } from "dynaura/vue";
import "dynaura/styles-no-font.css";
import { nextTick, onBeforeUnmount, onMounted, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppHeader from "@/components/AppHeader.vue";
import AppLayout from "@/components/AppLayout.vue";
import { refresh as refreshAttendance } from "@/attendance";
import { boot } from "@/boot";
import { startNotifications, stopNotifications } from "@/notifications";

// applies the saved light/dark choice (shared with Pranera Connect and the CRM)
const { currentTheme } = useTheme();

// The phone's status bar takes the header's colour, in light and in dark.
watch(
	currentTheme,
	async () => {
		await nextTick();
		const surface = getComputedStyle(document.documentElement).getPropertyValue("--chrome");
		document
			.querySelector('meta[name="theme-color"]')
			?.setAttribute("content", surface.trim());
	},
	{ immediate: true }
);
const route = useRoute();
const router = useRouter();

// Back to the app: the day may have ended on another phone, or a new one begun overnight. The route
// guard then shows the check-in screen in place of the page.
async function onVisible() {
	if (document.visibilityState !== "visible" || !boot.can_use || !route.meta.shell) return;
	const state = await refreshAttendance().catch(() => null);
	if (state && state.state !== "on_duty") router.replace({ name: "CheckIn" });
}

onMounted(() => {
	if (boot.can_use) startNotifications((path) => router.push(path));
	document.addEventListener("visibilitychange", onVisible);
});
onBeforeUnmount(() => {
	stopNotifications();
	document.removeEventListener("visibilitychange", onVisible);
});
</script>
