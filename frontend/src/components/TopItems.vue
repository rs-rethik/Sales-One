<template>
	<ol v-if="rows.length" class="flex flex-col px-4 pb-3">
		<li
			v-for="(row, index) in rows"
			:key="row.item_code"
			class="border-t border-outline-gray-1 first:border-t-0"
		>
			<button
				type="button"
				class="-mx-2 flex w-[calc(100%+1rem)] items-center gap-3 rounded-control px-2 py-2.5 text-left transition-colors hover:bg-surface-gray-1 active:bg-surface-gray-2"
				:aria-label="`${row.item_name || row.item_code}: see stock`"
				@click="emit('open', row.item_code)"
			>
				<span
					class="grid size-7 shrink-0 place-items-center rounded-full text-sm font-semibold tabular-nums"
					:class="
						index === 0
							? 'bg-surface-amber-2 text-ink-amber-8'
							: 'bg-surface-gray-2 text-ink-gray-7'
					"
					>{{ index + 1 }}</span
				>
				<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
					row.item_name || row.item_code
				}}</span>
				<span class="shrink-0 text-sm text-ink-gray-5">Stock</span>
				<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
			</button>
		</li>
	</ol>
	<div v-else class="flex items-center gap-3 px-4 pb-4 pt-1 text-base text-ink-gray-6">
		<LucidePackage class="size-5 text-ink-gray-5" />
		No orders in the last {{ days }} days yet.
	</div>
</template>

<script setup>
defineProps({ rows: { type: Array, required: true }, days: { type: Number, default: 7 } });
const emit = defineEmits(["open"]);
</script>
