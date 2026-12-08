<template>
	<div class="grid gap-2" :class="columns === 3 ? 'grid-cols-3' : 'grid-cols-2 sm:grid-cols-4'">
		<component
			:is="interactive ? 'button' : 'div'"
			v-for="tile in tiles"
			:key="tile.label"
			:type="interactive ? 'button' : undefined"
			class="flex min-w-0 flex-col items-start gap-0.5 overflow-hidden rounded-field bg-surface-gray-2 px-3 py-3 text-left ring-1 ring-inset ring-[color:var(--outline-gray-1)] sm:px-3.5"
			:class="
				interactive &&
				'transition-[background-color,transform] hover:bg-surface-gray-3 active:scale-[0.98]'
			"
			@click="interactive && emit('select', tile.key)"
		>
			<span class="flex items-center gap-1.5">
				<span
					class="font-bold leading-8 tabular-nums tracking-tight"
					:class="[
						columns === 3 ? 'text-[clamp(1.0625rem,5.2vw,1.75rem)]' : 'text-[1.75rem]',

						!tile.value
							? 'text-ink-gray-5'
							: tile.alert
							? 'text-[color:var(--hero-alert)]'
							: 'text-ink-gray-9',
					]"
					>{{ tile.value }}</span
				>
				<span
					v-if="tile.alert && tile.value"
					class="size-2 rounded-full bg-[color:var(--hero-alert)]"
					aria-hidden="true"
				/>
			</span>
			<span class="text-sm font-medium leading-tight text-ink-gray-7">{{ tile.label }}</span>
		</component>
	</div>
</template>

<script setup>
// The figures at the head of a main page (HeroBand): grey tiles, as WhatsApp's own chips. A tile that needs
// attention (alert) shows in rose with a dot; an empty one (0) dims.
defineProps({
	tiles: { type: Array, required: true },
	columns: { type: Number, default: 4 },
	interactive: { type: Boolean, default: true },
});
const emit = defineEmits(["select"]);
</script>
