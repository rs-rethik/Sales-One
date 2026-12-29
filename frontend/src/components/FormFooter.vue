<template>
	<footer class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base">
		<div class="page-frame">
			<div
				class="page-col flex flex-col gap-2 py-3 md:flex-row md:items-center md:justify-between md:gap-4"
				:class="!wide && 'page-col-sm'"
			>
				<p
					v-if="error"
					role="alert"
					class="text-center text-sm text-ink-red-7 md:text-left"
				>
					{{ error }}
				</p>
				<p v-else-if="note" class="text-center text-sm text-ink-gray-5 md:text-left">
					{{ note }}
				</p>
				<Button
					variant="solid"
					size="lg"
					class="btn-lg w-full md:ml-auto md:w-auto md:min-w-44 md:shrink-0"
					:disabled="disabled"
					:loading="loading"
					@click="emit('submit')"
				>
					{{ label }}
				</Button>
			</div>
		</div>
	</footer>
</template>

<script setup>
import { Button } from "frappe-ui";

// The form's one action, fixed at the bottom; the line above it says what the button does.
defineProps({
	label: { type: String, required: true },
	note: { type: String, default: "" },
	error: { type: String, default: "" },
	disabled: { type: Boolean, default: false },
	loading: { type: Boolean, default: false },
	// under a form as wide as the page
	wide: { type: Boolean, default: false },
});
const emit = defineEmits(["submit"]);
</script>
