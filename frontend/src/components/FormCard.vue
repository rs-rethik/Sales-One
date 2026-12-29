<template>
	<section class="desk-card md:!gap-4 md:!p-5" :aria-label="title || undefined">
		<h2 v-if="title" class="text-base font-semibold text-ink-gray-9 max-md:hidden">
			{{ title }}
		</h2>
		<slot />
	</section>
</template>

<script setup>
// A part of a form: a titled card on a tablet or laptop, only its fields on a phone. A part with its own
// heading gives no title.
defineProps({ title: { type: String, default: "" } });
</script>
