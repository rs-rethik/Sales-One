<template>
	<div class="flex flex-col gap-1.5">
		<section
			v-for="line in lines"
			:key="line.kind"
			class="flex items-center gap-2"
			:aria-label="line.label"
		>
			<h2 class="w-12 shrink-0 text-xs font-medium text-ink-gray-6">{{ line.label }}</h2>
			<!-- one line per kind, scrolling sideways: the rows below stay on the screen -->
			<div class="no-scrollbar -mr-4 flex min-w-0 flex-1 gap-1.5 overflow-x-auto pr-4">
				<button
					v-for="chip in line.chips"
					:key="chip.name"
					type="button"
					class="flex min-h-9 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-3 text-sm font-medium transition-colors active:scale-[0.98]"
					:class="
						picked[line.kind] === chip.name
							? 'bg-brand-soft text-brand-ink'
							: 'bg-surface-gray-2 text-ink-gray-9 hover:bg-surface-gray-3'
					"
					:aria-pressed="picked[line.kind] === chip.name"
					@click="emit('pick', line.kind, chip.name)"
				>
					<ColourDot v-if="line.kind === 'colour'" :hex="chip.hex" class="!size-4" />
					<span class="tabular-nums">{{ chip.name }}</span>
				</button>
			</div>
		</section>
	</div>
</template>

<script setup>
// The fabrics, colours and dias asked for most: one tap searches, and chips of different kinds
// narrow it together ("MARS 200 TRUE NAVY 68OW").
import { computed } from "vue";
import ColourDot from "@/components/ColourDot.vue";

const props = defineProps({
	chips: { type: Object, required: true },
	picked: { type: Object, required: true },
});
const emit = defineEmits(["pick"]);

const named = (names) => (names || []).map((name) => ({ name }));
const lines = computed(() =>
	[
		{ kind: "fabric", label: "Fabric", chips: named(props.chips.fabrics) },
		{ kind: "colour", label: "Colour", chips: props.chips.colours || [] },
		{ kind: "dia", label: "Dia", chips: named(props.chips.dias) },
	].filter((line) => line.chips.length)
);
</script>
