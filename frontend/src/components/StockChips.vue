<template>
	<div class="flex flex-col" :class="grid ? 'gap-3' : 'gap-1.5'">
		<section
			v-for="line in lines"
			:key="line.kind"
			class="flex gap-2"
			:class="line.grid ? 'flex-col' : 'items-center'"
			:aria-label="line.label"
		>
			<h2
				class="shrink-0 text-xs font-medium text-ink-gray-6"
				:class="line.grid ? 'uppercase tracking-[0.08em]' : 'w-12'"
			>
				{{ line.label }}
			</h2>
			<!-- before a search the chips fill the screen, three to a line; above a search they are
			     one line that scrolls sideways, so the rows below stay on the screen -->
			<div
				:class="
					line.grid
						? 'grid grid-cols-3 gap-2'
						: [
								'no-scrollbar -mr-4 flex min-w-0 flex-1 gap-1.5 overflow-x-auto pr-4',
								wrap && 'xl:mr-0 xl:flex-wrap xl:pr-0',
						  ]
				"
			>
				<button
					v-for="chip in line.chips"
					:key="chip.name"
					type="button"
					class="flex items-center gap-1 font-medium transition-colors active:scale-[0.98]"
					:class="[
						line.grid
							? 'min-h-12 min-w-0 justify-center rounded-field px-1.5 py-1 text-center text-xs leading-tight'
							: 'min-h-9 shrink-0 whitespace-nowrap rounded-full px-3 text-sm',
						picked[line.kind] === chip.name
							? 'bg-brand-soft text-brand-ink'
							: 'bg-surface-gray-2 text-ink-gray-9 hover:bg-surface-gray-3',
					]"
					:aria-pressed="picked[line.kind] === chip.name"
					@click="emit('pick', line.kind, chip.name)"
				>
					<ColourDot
						v-if="line.kind === 'colour'"
						:hex="chip.hex"
						:class="line.grid ? '!size-3.5' : '!size-4'"
					/>
					<span class="min-w-0 break-words tabular-nums">{{ chip.name }}</span>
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
	// the page before a search: fabrics and colours as grids
	grid: { type: Boolean, default: false },
	// lines that wrap where there is room, for a mouse that can't scroll sideways
	wrap: { type: Boolean, default: false },
});
const emit = defineEmits(["pick"]);

const named = (names) => (names || []).map((name) => ({ name }));
const lines = computed(() =>
	[
		{ kind: "fabric", label: "Fabric", chips: named(props.chips.fabrics), grid: props.grid },
		{ kind: "colour", label: "Colour", chips: props.chips.colours || [], grid: props.grid },
		// dias are short and many: always one line
		{ kind: "dia", label: "Dia", chips: named(props.chips.dias), grid: false },
	].filter((line) => line.chips.length)
);
</script>
