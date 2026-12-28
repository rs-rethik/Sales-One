<template>
	<div class="flex min-h-0 flex-1">
		<!-- phones: the tab bar; tablets: an icon rail; laptops: a top bar, and the chat docked on
		     the right of every screen but the inbox itself -->
		<SideBar v-if="!isDesktop" class="hidden md:flex" />
		<div class="flex min-h-0 min-w-0 flex-1 flex-col" :class="!route.meta.form && 'has-fab'">
			<TopNav v-if="isDesktop" />
			<!-- the Chat screens have their own headers on a phone, as in WhatsApp -->
			<AppHeader v-else :class="route.meta.inbox && 'max-lg:hidden'" />
			<RefreshLine />
			<slot />
			<!-- forms keep their own footer button instead of the tab bar -->
			<BottomBar v-if="!route.meta.form" class="md:hidden" />
		</div>
		<ChatDock v-if="isDesktop && boot.has_inbox && !route.meta.inbox" />
		<NewSheet />
		<NewChatSheet v-if="boot.has_inbox" />
		<NewMailSheet v-if="boot.has_mail" />
		<PhotoViewer />
		<NavDrawer v-if="MENU_DRAWER" />
		<SearchDialog />
		<ConnectTransition />
		<PasskeyOffer />
	</div>
</template>

<script setup>
import { onBeforeUnmount, onMounted } from "vue";
import { useRoute } from "vue-router";
import { boot } from "@/boot";
import AppHeader from "@/components/AppHeader.vue";
import BottomBar from "@/components/BottomBar.vue";
import ChatDock from "@/components/ChatDock.vue";
import ConnectTransition from "@/components/ConnectTransition.vue";
import NavDrawer from "@/components/NavDrawer.vue";
import NewChatSheet from "@/components/NewChatSheet.vue";
import NewMailSheet from "@/components/NewMailSheet.vue";
import PhotoViewer from "@/components/PhotoViewer.vue";
import NewSheet from "@/components/NewSheet.vue";
import PasskeyOffer from "@/components/PasskeyOffer.vue";
import RefreshLine from "@/components/RefreshLine.vue";
import SearchDialog from "@/components/SearchDialog.vue";
import SideBar from "@/components/SideBar.vue";
import TopNav from "@/components/TopNav.vue";
import { isDesktop } from "@/desktop";
import { MENU_DRAWER } from "@/nav";
import { refreshCounts, ui } from "@/ui";

const route = useRoute();

// Ctrl K (⌘K on a Mac) opens search from any screen.
function onKey(event) {
	if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
		event.preventDefault();
		ui.searchOpen = true;
	}
}
let timer = null;
onMounted(() => {
	window.addEventListener("keydown", onKey);
	refreshCounts().catch(() => {});
	timer = setInterval(() => refreshCounts().catch(() => {}), 120000);
});
onBeforeUnmount(() => {
	window.removeEventListener("keydown", onKey);
	clearInterval(timer);
});
</script>
