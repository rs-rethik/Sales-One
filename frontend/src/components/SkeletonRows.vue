<template>
	<!-- The shape of a list while it loads: an avatar, two lines and a figure per row. -->
	<section class="panel flex flex-col" aria-busy="true" aria-label="Loading">
		<div
			v-for="n in rows"
			:key="n"
			class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
		>
			<span v-if="avatar" class="skeleton size-10 shrink-0 !rounded-full" />
			<span class="flex min-w-0 flex-1 flex-col gap-2">
				<span class="skeleton h-3.5" :class="n % 2 ? 'w-1/2' : 'w-2/5'" />
				<span class="skeleton h-3" :class="n % 2 ? 'w-1/3' : 'w-1/4'" />
			</span>
			<span class="skeleton h-3.5 w-12 shrink-0" />
		</div>
	</section>
</template>

<script setup>
defineProps({
	rows: { type: Number, default: 5 },
	avatar: { type: Boolean, default: true },
});
</script>
