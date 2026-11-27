<template>
	<component
		:is="href ? 'a' : 'router-link'"
		:to="href ? undefined : to"
		:href="href"
		class="relative flex h-10 items-center lg:h-9 justify-center gap-2.5 rounded-control px-2.5 text-base transition-colors lg:justify-start"
		:title="label"
		:class="
			active
				? 'bg-brand-soft font-medium text-brand-ink'
				: 'text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3'
		"
		:aria-current="active ? 'page' : undefined"
	>
		<LucideSun v-if="icon === 'sun'" class="size-4 shrink-0" />
		<LucideKanban v-else-if="icon === 'kanban'" class="size-4 shrink-0" />
		<LucideBuilding2 v-else-if="icon === 'building'" class="size-4 shrink-0" />
		<LucideFileText v-else-if="icon === 'file'" class="size-4 shrink-0" />
		<LucideMapPin v-else-if="icon === 'map-pin'" class="size-4 shrink-0" />
		<LucideMessageCircle v-else-if="icon === 'message'" class="size-4 shrink-0" />
		<LucidePackage v-else-if="icon === 'package'" class="size-4 shrink-0" />
		<LucideUserRound v-else-if="icon === 'user'" class="size-4 shrink-0" />
		<LucideUsers v-else-if="icon === 'users'" class="size-4 shrink-0" />
		<LucideCircleCheck v-else-if="icon === 'check'" class="size-4 shrink-0" />
		<LucideSettings v-else-if="icon === 'settings'" class="size-4 shrink-0" />
		<span class="hidden min-w-0 flex-1 truncate lg:block">{{ label }}</span>
		<span class="sr-only lg:hidden">{{ label }}</span>
		<span
			v-if="count"
			class="hidden text-sm tabular-nums lg:inline"
			:class="active ? 'text-brand-ink' : 'text-ink-gray-5'"
			>{{ count }}</span
		>
		<!-- on the rail a count is a dot -->
		<span
			v-if="count"
			class="absolute right-2 top-1.5 size-1.5 rounded-full bg-brand lg:hidden"
		/>
	</component>
</template>

<script setup>
defineProps({
	label: { type: String, required: true },
	icon: { type: String, required: true },
	to: { type: Object, default: null },
	href: { type: String, default: "" },
	active: { type: Boolean, default: false },
	count: { type: Number, default: 0 },
	match: { type: Array, default: () => [] },
	connect: { type: Boolean, default: false },
});
</script>
