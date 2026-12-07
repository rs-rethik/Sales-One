<template>
	<!-- WhatsApp's attach menu: round coloured icons above the composer -->
	<div class="fixed inset-0 z-30" aria-hidden="true" @click="emit('close')" />
	<div
		class="absolute bottom-full left-2 right-2 z-40 mb-2 grid grid-cols-3 gap-y-5 rounded-2xl bg-wa-panel px-4 py-5 shadow-overlay sm:left-auto sm:w-96"
		role="menu"
		aria-label="Attach"
		@keydown.esc="emit('close')"
	>
		<label v-for="item in FILE_ITEMS" :key="item.key" class="item" role="menuitem">
			<span class="icon" :style="{ background: item.color }">
				<component :is="item.icon" class="size-6" />
			</span>
			{{ item.label }}
			<input
				type="file"
				class="sr-only"
				:accept="item.accept"
				:capture="item.capture"
				@change="onFile"
			/>
		</label>
		<button type="button" class="item" role="menuitem" @click="emit('pick', 'location')">
			<span class="icon" style="background: #1daa61">
				<LucideMapPin class="size-6" />
			</span>
			Location
		</button>
		<button type="button" class="item" role="menuitem" @click="emit('pick', 'contact')">
			<span class="icon" style="background: #009de2">
				<LucideUserRound class="size-6" />
			</span>
			Contact
		</button>
		<!-- polls need Pranera Connect to send WhatsApp's own poll message: not yet -->
		<span class="item cursor-not-allowed opacity-50" role="menuitem" aria-disabled="true">
			<span class="icon relative" style="background: #ffbc38">
				<LucideChartBarBig class="size-6" />
				<LucideLock
					class="absolute -bottom-0.5 -right-0.5 size-4 rounded-full bg-wa-panel p-0.5 text-wa-icon"
				/>
			</span>
			Poll · Soon
		</span>
	</div>
</template>

<script setup>
// What can go into a chat besides text. Files go up as they are. Location and Contact go as text
// (a Maps link, a name and number) until Pranera Connect sends WhatsApp's own pins and cards.
import LucideCamera from "~icons/lucide/camera";
import LucideFileText from "~icons/lucide/file-text";
import LucideImage from "~icons/lucide/image";

const emit = defineEmits(["file", "pick", "close"]);

const FILE_ITEMS = [
	{ key: "document", label: "Document", icon: LucideFileText, color: "#7f66ff", accept: "" },
	{
		key: "camera",
		label: "Camera",
		icon: LucideCamera,
		color: "#ff2e74",
		accept: "image/*",
		// a phone opens its camera; a laptop shows the file picker
		capture: "environment",
	},
	{
		key: "gallery",
		label: "Gallery",
		icon: LucideImage,
		color: "#007bfc",
		accept: "image/*,video/*",
	},
];

function onFile(event) {
	const file = event.target.files?.[0];
	event.target.value = "";
	if (file) emit("file", file);
}
</script>

<style scoped>
.item {
	@apply flex cursor-pointer flex-col items-center gap-2 text-center text-[13px] text-wa-muted;
}
.icon {
	@apply grid size-14 place-items-center rounded-full text-white;
}
</style>
