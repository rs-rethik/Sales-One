<template>
	<div class="flex flex-col gap-4">
		<section v-if="chips.fabrics.length" class="flex flex-col gap-2">
			<h2 class="text-xs font-medium uppercase tracking-[0.08em] text-ink-gray-6">Fabric</h2>
			<div class="grid grid-cols-2 gap-2 min-[380px]:grid-cols-3">
				<button
					v-for="fabric in chips.fabrics"
					:key="fabric"
					type="button"
					class="chip"
					:class="picked.fabric === fabric && 'chip-on'"
					:aria-pressed="picked.fabric === fabric"
					@click="emit('pick', 'fabric', fabric)"
				>
					<span class="line-clamp-2 text-center leading-tight">{{ fabric }}</span>
				</button>
			</div>
		</section>
		<section v-if="chips.colours.length" class="flex flex-col gap-2">
			<h2 class="text-xs font-medium uppercase tracking-[0.08em] text-ink-gray-6">Colour</h2>
			<div class="grid grid-cols-2 gap-2 min-[380px]:grid-cols-3">
				<button
					v-for="colour in chips.colours"
					:key="colour.name"
					type="button"
					class="chip"
					:class="picked.colour === colour.name && 'chip-on'"
					:aria-pressed="picked.colour === colour.name"
					@click="emit('pick', 'colour', colour.name)"
				>
					<ColourDot :hex="colour.hex" class="!size-4" />
					<span class="line-clamp-2 min-w-0 text-left leading-tight">{{
						colour.name
					}}</span>
				</button>
			</div>
		</section>
	</div>
</template>

<script setup>
// The fabrics and colours asked for most: one tap searches, a fabric and a colour together narrow it.
import ColourDot from "@/components/ColourDot.vue";

defineProps({
	chips: { type: Object, required: true },
	picked: { type: Object, required: true },
});
const emit = defineEmits(["pick"]);
</script>

<style scoped>
.chip {
	@apply flex min-h-12 items-center justify-center gap-2 rounded-field bg-surface-gray-2 px-2 text-sm font-medium text-ink-gray-9 transition-colors hover:bg-surface-gray-3 active:scale-[0.98];
}
.chip-on {
	@apply bg-brand-soft text-brand-ink;
}
</style>
