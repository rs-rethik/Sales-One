<template>
	<section class="panel flex flex-col" :aria-label="title">
		<header class="flex items-baseline gap-2 px-4 pb-2 pt-3.5">
			<h2 class="min-w-0 flex-1 truncate text-base font-semibold text-ink-gray-9">
				{{ title }}
			</h2>
			<button
				type="button"
				class="tap shrink-0 text-sm font-semibold text-brand-ink hover:underline"
				@click="link.open()"
			>
				{{ link.label }}
			</button>
		</header>
		<slot />
	</section>
</template>

<script setup>
// A card in the right column of a laptop's Home, with the way to its page: { label, open }.
defineProps({
	title: { type: String, required: true },
	link: { type: Object, required: true },
});
</script>
