<template>
	<!-- with zoom and a photo, a tap shows the photo full screen (PhotoViewer) -->
	<component
		:is="canZoom ? 'button' : 'span'"
		:type="canZoom ? 'button' : undefined"
		class="grid shrink-0 place-items-center overflow-hidden rounded-field bg-surface-gray-2 text-ink-gray-5"
		:class="[large ? 'size-12' : 'size-10', canZoom && 'tap']"
		:aria-label="canZoom ? `Zoom photo${alt ? ` of ${alt}` : ''}` : undefined"
		@click.stop="canZoom && showPhoto(image, alt)"
	>
		<img
			v-if="image && !broken"
			:src="image"
			alt=""
			class="size-full object-cover"
			loading="lazy"
			@error="broken = true"
		/>
		<LucidePackage v-else class="size-5" />
	</component>
</template>

<script setup>
import { computed, ref } from "vue";
import { showPhoto } from "@/ui";

// large: the Stock page's cards; zoom: a tap on the photo shows it full screen, named by alt
const props = defineProps({
	image: { type: String, default: "" },
	large: { type: Boolean, default: false },
	zoom: { type: Boolean, default: false },
	alt: { type: String, default: "" },
});
const broken = ref(false);
const canZoom = computed(() => props.zoom && Boolean(props.image) && !broken.value);
</script>
