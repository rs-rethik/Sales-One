<template>
	<div class="relative">
		<input
			:id="id"
			v-model="value"
			:type="shown ? 'text' : 'password'"
			class="field pr-11"
			:autocomplete="autocomplete"
			:disabled="disabled"
			:aria-invalid="invalid || undefined"
		/>
		<button
			type="button"
			class="absolute right-0 top-0 grid size-11 place-items-center text-ink-gray-5 hover:text-ink-gray-8"
			:aria-label="shown ? 'Hide password' : 'Show password'"
			@click="shown = !shown"
		>
			<LucideEyeOff v-if="shown" class="size-4" />
			<LucideEye v-else class="size-4" />
		</button>
	</div>
</template>

<script setup>
// A password field with show and hide, as on the login page.
import { ref } from "vue";

const value = defineModel({ type: String, default: "" });
defineProps({
	id: { type: String, required: true },
	autocomplete: { type: String, default: "current-password" },
	disabled: { type: Boolean, default: false },
	invalid: { type: Boolean, default: false },
});
const shown = ref(false);
</script>
