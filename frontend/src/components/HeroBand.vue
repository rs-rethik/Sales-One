<template>
	<section class="on-blue hero-band">
		<div class="page-frame">
			<div class="page-col flex flex-col gap-5 pb-16 pt-3" :class="column">
				<slot />
			</div>
		</div>
	</section>
</template>

<script setup>
// The blue band at the top of a main page: its title and its figures, in white. The page's first card
// rises over the band's foot (the content below it starts with -mt-10).
defineProps({ column: { type: String, default: "" } });
</script>
