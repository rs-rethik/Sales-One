<template>
	<!-- a WhatsApp tab: the selected one has its icon on a light green pill and a bold label -->
	<!-- a tab replaces the page instead of adding one, so the phone's Back leaves the app -->
	<a
		v-if="!disabled"
		:href="router.resolve({ name: to }).href"
		class="relative flex flex-col items-center gap-1 pb-1.5 pt-1 text-[13px] transition-colors"
		:class="active ? 'font-semibold text-wa-text' : 'font-medium text-wa-icon'"
		:aria-current="active ? 'page' : undefined"
		@click.prevent="openTab(router, to)"
	>
		<span
			class="relative grid h-8 w-16 place-items-center rounded-full transition-colors"
			:class="active ? 'bg-wa-pill text-wa-pill-ink' : ''"
		>
			<slot />
			<span
				v-if="badge"
				class="absolute -top-1 right-2 min-w-5 rounded-full bg-wa-green px-1 text-center text-xs font-semibold leading-5 text-white"
				>{{ badge > 99 ? "99+" : badge }}</span
			>
		</span>
		{{ label }}
	</a>
	<span v-else class="flex flex-col items-center gap-1 pb-1.5 pt-1 text-[13px] text-wa-muted">
		<slot />
		{{ label }}
	</span>
</template>

<script setup>
import { useRouter } from "vue-router";
import { openTab } from "@/utils/back";

const router = useRouter();
defineProps({
	to: { type: String, required: true },
	label: { type: String, required: true },
	active: { type: Boolean, default: false },
	badge: { type: Number, default: 0 },
	disabled: { type: Boolean, default: false },
});
</script>
