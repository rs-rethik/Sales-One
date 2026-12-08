<template>
	<section class="hero-band">
		<div class="page-frame">
			<div class="page-col flex flex-col gap-5 pb-5 pt-3" :class="column">
				<slot />
			</div>
		</div>
	</section>
</template>

<script setup>
// The head of a main page: its title and its figures, on white under the white top bar, as WhatsApp's
// own tabs. The page's cards follow on the canvas below.
defineProps({ column: { type: String, default: "" } });
</script>
