<template>
	<div class="flex min-h-0 flex-1">
		<!-- phones: the tab bar; tablets: an icon rail; laptops: the full sidebar -->
		<SideBar class="hidden md:flex" />
		<div class="flex min-h-0 min-w-0 flex-1 flex-col" :class="!route.meta.form && 'has-fab'">
			<AppHeader />
			<RefreshLine />
			<slot />
			<!-- forms keep their own footer button instead of the tab bar -->
			<BottomBar v-if="!route.meta.form" class="md:hidden" />
		</div>
		<NewSheet />
		<PhotoViewer />
		<PasskeyOffer />
	</div>
</template>

<script setup>
import { onBeforeUnmount, onMounted } from "vue";
import { useRoute } from "vue-router";
import AppHeader from "@/components/AppHeader.vue";
import BottomBar from "@/components/BottomBar.vue";
import PhotoViewer from "@/components/PhotoViewer.vue";
import NewSheet from "@/components/NewSheet.vue";
import PasskeyOffer from "@/components/PasskeyOffer.vue";
import RefreshLine from "@/components/RefreshLine.vue";
import SideBar from "@/components/SideBar.vue";
import { refreshCounts } from "@/ui";

const route = useRoute();

let timer = null;
onMounted(() => {
	refreshCounts().catch(() => {});
	timer = setInterval(() => refreshCounts().catch(() => {}), 120000);
});
onBeforeUnmount(() => clearInterval(timer));
</script>
