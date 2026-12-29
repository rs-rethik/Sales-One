<template>
	<label class="relative flex min-w-0 flex-1 items-center lg:w-56 lg:flex-none xl:w-72">
		<span class="sr-only">{{ label }}</span>
		<LucideSearch class="pointer-events-none absolute left-3.5 size-4 text-ink-gray-5" />
		<input
			ref="input"
			v-model="text"
			type="search"
			:placeholder="label"
			autocomplete="off"
			aria-keyshortcuts="/"
			class="peer h-11 w-full rounded-field border border-outline-gray-2 bg-surface-base pl-10 pr-4 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0 lg:h-10 lg:text-sm"
		/>
		<kbd
			v-if="isDesktop && !text"
			class="pointer-events-none absolute right-3 rounded border border-outline-gray-2 px-1.5 font-sans text-xs leading-5 text-ink-gray-5 peer-focus:hidden"
			aria-hidden="true"
			>/</kbd
		>
	</label>
</template>

<script setup>
// A list's search. On a laptop "/" goes to it.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { isDesktop } from "@/desktop";

defineProps({ label: { type: String, required: true } });
const text = defineModel({ type: String, default: "" });
const input = ref(null);

function onKey(event) {
	if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) return;
	if (!isDesktop.value || event.defaultPrevented) return;
	if (event.target.closest?.("input, textarea, select, [contenteditable], [role=dialog]"))
		return;
	event.preventDefault();
	input.value?.focus();
}
onMounted(() => window.addEventListener("keydown", onKey));
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
</script>
