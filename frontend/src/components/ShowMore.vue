<template>
	<!-- a status column that has more leads than it shows -->
	<button
		v-if="left > 0"
		type="button"
		class="tap min-h-11 rounded-field border border-outline-gray-2 bg-surface-base px-3 text-sm font-medium text-ink-gray-8 transition-colors hover:bg-surface-gray-2 disabled:opacity-60"
		:disabled="column.loading"
		@click="emit('more', column)"
	>
		{{ column.loading ? "Loading…" : `Show more · ${left.toLocaleString("en-IN")} left` }}
	</button>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({ column: { type: Object, required: true } });
const emit = defineEmits(["more"]);
const left = computed(() => props.column.count - props.column.rows.length);
</script>
