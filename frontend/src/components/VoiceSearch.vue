<template>
	<div class="flex min-w-0 flex-1 flex-col gap-2">
		<label class="relative flex min-w-0 items-center">
			<span class="sr-only">{{ label }}</span>
			<LucideSearch class="pointer-events-none absolute left-3 size-4 text-ink-gray-5" />
			<input
				ref="input"
				v-model="text"
				type="text"
				inputmode="search"
				enterkeyhint="search"
				autocomplete="off"
				:placeholder="listening ? 'Listening… say a name, colour or dia' : placeholder"
				class="h-12 w-full rounded-field border border-transparent bg-surface-gray-2 pl-10 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0"
				:class="canListen && text ? 'pr-[4.75rem]' : 'pr-10'"
				@keydown.enter.prevent="$event.target.blur()"
			/>
			<button
				v-if="text"
				type="button"
				class="absolute grid size-8 place-items-center rounded-control text-ink-gray-5 hover:bg-surface-gray-3 hover:text-ink-gray-8"
				:class="canListen ? 'right-10' : 'right-1'"
				aria-label="Clear search"
				@click="clear"
			>
				<LucideX class="size-4" />
			</button>
			<!-- search by voice: tap, speak, and the words fill the box -->
			<button
				v-if="canListen"
				type="button"
				class="absolute right-1 grid size-8 place-items-center rounded-full"
				:class="
					listening
						? 'bg-surface-red-2 text-ink-red-6'
						: 'text-ink-gray-6 hover:bg-surface-gray-3'
				"
				:aria-label="listening ? 'Stop listening' : 'Search by voice'"
				:aria-pressed="listening"
				@click="toggleVoice"
			>
				<span
					v-if="listening"
					class="voice-ring absolute inset-0 rounded-full"
					aria-hidden="true"
				/>
				<LucideMic class="relative size-4" />
			</button>
		</label>
		<p
			v-if="error"
			role="alert"
			class="flex items-center gap-2 rounded-field bg-surface-gray-2 px-3 py-2 text-sm text-ink-gray-8"
		>
			<LucideMicOff class="size-4 shrink-0 text-ink-gray-6" /> {{ error }}
		</p>
	</div>
</template>

<script setup>
// The Stock page's search box: typed, or spoken where the browser can listen.
import { onBeforeUnmount, ref } from "vue";
import { canListen, useVoice } from "@/utils/voice";

const text = defineModel({ type: String, default: "" });
defineProps({
	label: { type: String, required: true },
	placeholder: { type: String, default: "" },
});
const input = ref(null);
const { listening, error, stop, toggle } = useVoice((words) => (text.value = words));

function toggleVoice() {
	if (!listening.value) text.value = "";
	toggle();
}
function clear() {
	text.value = "";
	input.value?.focus();
}
onBeforeUnmount(stop);
defineExpose({ focus: () => input.value?.focus() });
</script>
