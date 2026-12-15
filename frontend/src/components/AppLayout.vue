<template>
	<div class="flex min-h-0 flex-1">
		<div class="flex min-h-0 min-w-0 flex-1 flex-col">
			<AppHeader />
			<slot />
		</div>
		<PhotoViewer />
		<PasskeyOffer />
	</div>
</template>

<script setup>
import AppHeader from "@/components/AppHeader.vue";
import PasskeyOffer from "@/components/PasskeyOffer.vue";
import PhotoViewer from "@/components/PhotoViewer.vue";
</script>
