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
import { boot } from "@/boot";
import { startNotifications, stopNotifications } from "@/notifications";

// applies the saved light/dark choice (shared with Pranera Connect and the CRM)
const { currentTheme } = useTheme();

// The phone's status bar takes the header's colour, in light and in dark.
watch(
	currentTheme,
	async () => {
		await nextTick();
		const surface = getComputedStyle(document.documentElement).getPropertyValue(
			"--surface-base"
		);
		document
			.querySelector('meta[name="theme-color"]')
			?.setAttribute("content", surface.trim());
	},
	{ immediate: true }
);
const route = useRoute();
const router = useRouter();

onMounted(() => {
	if (boot.can_use) startNotifications((path) => router.push(path));
});
onBeforeUnmount(stopNotifications);
</script>
