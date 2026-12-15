<template>
	<div class="flex flex-col" :class="compact ? 'gap-2' : 'gap-4'">
		<section v-if="chips.fabrics.length" class="flex flex-col gap-2">
			<h2
				class="text-xs font-medium uppercase tracking-[0.08em] text-ink-gray-6"
				:class="compact && 'sr-only'"
			>
				Fabric
			</h2>
			<div :class="compact ? ROW : GRID">
				<button
					v-for="fabric in chips.fabrics"
					:key="fabric"
					type="button"
					class="chip"
					:class="[compact && 'chip-small', picked.fabric === fabric && 'chip-on']"
					:aria-pressed="picked.fabric === fabric"
					@click="emit('pick', 'fabric', fabric)"
				>
					<span class="line-clamp-2 text-center leading-tight">{{ fabric }}</span>
				</button>
			</div>
		</section>
		<section v-if="chips.colours.length" class="flex flex-col gap-2">
			<h2
				class="text-xs font-medium uppercase tracking-[0.08em] text-ink-gray-6"
				:class="compact && 'sr-only'"
			>
				Colour
			</h2>
			<div :class="compact ? ROW : GRID">
				<button
					v-for="colour in chips.colours"
					:key="colour.name"
					type="button"
					class="chip"
					:class="[compact && 'chip-small', picked.colour === colour.name && 'chip-on']"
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
		<section v-if="chips.dias?.length" class="flex flex-col gap-2">
			<h2
				class="text-xs font-medium uppercase tracking-[0.08em] text-ink-gray-6"
				:class="compact && 'sr-only'"
			>
				Dia
			</h2>
			<div :class="compact ? ROW : GRID">
				<button
					v-for="dia in chips.dias"
					:key="dia"
					type="button"
					class="chip"
					:class="[compact && 'chip-small', picked.dia === dia && 'chip-on']"
					:aria-pressed="picked.dia === dia"
					@click="emit('pick', 'dia', dia)"
				>
					<span class="line-clamp-2 text-center leading-tight tabular-nums">{{
						dia
					}}</span>
				</button>
			</div>
		</section>
	</div>
</template>

<script setup>
// The fabrics, colours and dias asked for most: one tap searches, and chips of different kinds
// narrow it together ("MARS 200 TRUE NAVY 68OW").
import ColourDot from "@/components/ColourDot.vue";

defineProps({
	chips: { type: Object, required: true },
	picked: { type: Object, required: true },
	// above the results: one scrolling line per kind, so the rows stay on the screen
	compact: { type: Boolean, default: false },
});
const GRID = "grid grid-cols-2 gap-2 min-[380px]:grid-cols-3";
const ROW = "no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4";
const emit = defineEmits(["pick"]);
</script>

<style scoped>
.chip {
	@apply flex min-h-12 items-center justify-center gap-2 rounded-field bg-surface-gray-2 px-2 text-sm font-medium text-ink-gray-9 transition-colors hover:bg-surface-gray-3 active:scale-[0.98];
}
.chip-small {
	@apply min-h-9 shrink-0 whitespace-nowrap px-3;
}
.chip-on {
	@apply bg-brand-soft text-brand-ink;
}
</style>
