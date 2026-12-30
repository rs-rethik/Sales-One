<template>
	<component
		:is="href ? 'a' : 'router-link'"
		:to="href ? undefined : to"
		:href="href"
		class="relative flex shrink-0 items-center transition-colors"
		:title="label"
		:class="[
			expanded
				? 'h-11 gap-2.5 rounded-control px-2.5 text-base'
				: 'h-[3.25rem] flex-col justify-center gap-1 rounded-field px-1 text-xs font-medium',
			active
				? 'bg-brand-soft font-semibold text-brand-ink'
				: 'text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3',
		]"
		:aria-current="active ? 'page' : undefined"
	>
		<LucideSun v-if="icon === 'sun'" class="shrink-0" :class="iconSize" />
		<LucideListChecks v-else-if="icon === 'tasks'" class="shrink-0" :class="iconSize" />
		<LucideKanban v-else-if="icon === 'kanban'" class="shrink-0" :class="iconSize" />
		<LucideBuilding2 v-else-if="icon === 'building'" class="shrink-0" :class="iconSize" />
		<LucideFileText v-else-if="icon === 'file'" class="shrink-0" :class="iconSize" />
		<LucideTable2 v-else-if="icon === 'table'" class="shrink-0" :class="iconSize" />
		<LucideMapPin v-else-if="icon === 'map-pin'" class="shrink-0" :class="iconSize" />
		<LucideMessageCircle v-else-if="icon === 'message'" class="shrink-0" :class="iconSize" />
		<LucidePackage v-else-if="icon === 'package'" class="shrink-0" :class="iconSize" />
		<LucideUserRound v-else-if="icon === 'user'" class="shrink-0" :class="iconSize" />
		<LucideUsers v-else-if="icon === 'users'" class="shrink-0" :class="iconSize" />
		<LucideCircleCheck v-else-if="icon === 'check'" class="shrink-0" :class="iconSize" />
		<LucideBriefcaseBusiness
			v-else-if="icon === 'briefcase'"
			class="shrink-0"
			:class="iconSize"
		/>
		<span class="truncate" :class="expanded ? 'min-w-0 flex-1' : 'max-w-full'">{{
			(!expanded && short) || label
		}}</span>
		<span
			v-if="count && expanded"
			class="text-sm tabular-nums"
			:class="active ? 'text-brand-ink' : 'text-ink-gray-5'"
			>{{ count }}</span
		>
		<span
			v-else-if="count"
			class="absolute left-1/2 top-0.5 ml-2 grid h-4 min-w-4 place-items-center rounded-full bg-brand px-1 text-[10px] font-semibold tabular-nums text-white"
			>{{ count > 99 ? "99+" : count }}</span
		>
	</component>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
	label: { type: String, required: true },
	// its name on the tablet's rail, where the label is too long
	short: { type: String, default: "" },
	icon: { type: String, required: true },
	to: { type: Object, default: null },
	href: { type: String, default: "" },
	active: { type: Boolean, default: false },
	count: { type: Number, default: 0 },
	match: { type: Array, default: () => [] },
	connect: { type: Boolean, default: false },
	// in the phone's menu drawer: always the label and count, never the icon rail
	expanded: { type: Boolean, default: false },
});
const iconSize = computed(() => (props.expanded ? "size-4" : "size-5"));
</script>
