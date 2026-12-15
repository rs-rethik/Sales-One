<template>
	<div class="flex min-w-0 flex-col gap-1.5">
		<label :for="id" class="text-sm font-medium text-ink-gray-8">{{ label }}</label>
		<slot :id="id" />
		<p v-if="hint" class="text-sm text-ink-gray-5">{{ hint }}</p>
	</div>
</template>

<script setup>
// min-w-0: in a two-column row a field keeps to its column, however long its choices (a select)
import { useId } from "vue";

defineProps({ label: { type: String, required: true }, hint: { type: String, default: "" } });
const id = useId();
</script>
