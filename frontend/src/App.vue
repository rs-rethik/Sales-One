<template>
	<FrappeUIProvider>
		<Toaster position="top" :offset="8" swipe="up" />
		<div class="safe-x app-canvas flex h-full w-full flex-col overflow-hidden">
			<AppLayout v-if="route.meta.shell && boot.can_use">
				<router-view v-slot="{ Component }">
					<Transition name="page">
						<!-- the inbox, a chat and its info are one page that stays: the list keeps its
						     place and an open chat stays loaded behind its info -->
						<component
							:is="Component"
							:key="route.meta.inbox ? 'chat' : route.fullPath"
						/>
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
import { startChats } from "@/chats";
import { startMail } from "@/mail";
import { startNotifications, stopNotifications } from "@/notifications";

// applies the saved light/dark choice (shared with Pranera Connect and the CRM)
const { currentTheme } = useTheme();

const route = useRoute();
// The phone's status bar takes the header's colour, in light and in dark: white on the Chat screens.
watch(
	[currentTheme, () => route.meta.inbox],
	async () => {
		await nextTick();
		const token = route.meta.inbox ? "--wa-panel" : "--chrome";
		const surface = getComputedStyle(document.documentElement).getPropertyValue(token);
		document
			.querySelector('meta[name="theme-color"]')
			?.setAttribute("content", surface.trim());
	},
	{ immediate: true }
);
const router = useRouter();

onMounted(() => {
	if (!boot.can_use) return;
	startNotifications((path) => router.push(path));
	// the chats load now, so the Chat tab shows them at once
	startChats();
	startMail();
});
onBeforeUnmount(stopNotifications);
</script>
