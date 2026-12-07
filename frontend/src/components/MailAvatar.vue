<template>
	<!-- Gmail's sender picture when there is none: the first letter on a colour kept per name -->
	<span
		class="relative grid size-10 shrink-0 select-none place-items-center rounded-full text-lg font-medium text-white"
		:style="{ backgroundColor: colour }"
		aria-hidden="true"
	>
		{{ letter }}
		<span
			v-if="badge"
			class="absolute -bottom-0.5 -right-0.5 grid size-5 place-items-center rounded-full bg-gm-surface"
		>
			<AppLogo app="gmail" class="h-3 w-4" />
		</span>
	</span>
</template>

<script setup>
import { computed } from "vue";
import AppLogo from "@/components/AppLogo.vue";

const props = defineProps({
	name: { type: String, default: "" },
	// the Gmail logo on the picture, where email sits among WhatsApp chats
	badge: { type: Boolean, default: false },
});

const COLOURS = [
	"#1a73e8",
	"#e8710a",
	"#188038",
	"#d93025",
	"#9334e6",
	"#007b83",
	"#b06000",
	"#c5221f",
];
const letter = computed(() => (props.name.trim()[0] || "?").toUpperCase());
const colour = computed(() => {
	let h = 0;
	for (const c of props.name) h = (h * 31 + c.charCodeAt(0)) >>> 0;
	return COLOURS[h % COLOURS.length];
});
</script>
