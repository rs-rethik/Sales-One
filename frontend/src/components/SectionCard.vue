<template>
	<section class="panel flex flex-col">
		<header class="flex items-center gap-3 px-4 pb-2 pt-3.5">
			<div class="flex min-w-0 flex-1 flex-col">
				<h2 class="text-base font-semibold text-ink-gray-9">
					{{ title }}
					<span v-if="count" class="ml-1 font-normal tabular-nums text-ink-gray-5">{{
						count
					}}</span>
				</h2>
				<p v-if="subtitle" class="truncate text-sm text-ink-gray-6">{{ subtitle }}</p>
			</div>
			<slot name="actions" />
		</header>
		<slot />
		<p v-if="more" class="border-t border-outline-gray-1 px-4 py-2.5 text-sm text-ink-gray-6">
			{{ more }}
		</p>
	</section>
</template>

<script setup>
defineProps({
	title: { type: String, required: true },
	count: { type: Number, default: 0 },
	subtitle: { type: String, default: "" },
	more: { type: String, default: "" },
});
</script>
