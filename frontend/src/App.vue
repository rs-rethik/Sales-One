<template>
	<!-- not frappe-ui's FrappeUIProvider: its toasts and dialogs called from code are not used here -->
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
			<!-- signed in without the Sales One role: the page explains, the header keeps Log out -->
			<AppHeader :show-profile="false" />
			<router-view />
		</template>
		<router-view v-else />
	</div>
</template>

<script setup>
import { useTheme } from "frappe-ui";
import { Toaster } from "dynaura/vue";
import "dynaura/styles-no-font.css";
import { nextTick, watch } from "vue";
import { useRoute } from "vue-router";
import AppHeader from "@/components/AppHeader.vue";
import AppLayout from "@/components/AppLayout.vue";
import { boot } from "@/boot";

// applies the saved light/dark choice (shared with Pranera Connect and the CRM)
const { currentTheme } = useTheme();

const route = useRoute();
// The phone's status bar takes the top bar's colour (white, or dark grey in dark mode).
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
</script>
