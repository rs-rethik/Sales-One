<template>
	<section class="panel flex flex-col overflow-hidden" :aria-label="card.fabric">
		<header class="flex items-baseline justify-between gap-3 px-4 py-3">
			<h2 class="min-w-0 truncate text-base font-semibold text-ink-gray-9">
				{{ card.fabric }} <span class="font-normal text-ink-gray-6">· {{ card.uom }}</span>
			</h2>
			<span v-if="card.rows.length > 1" class="shrink-0 text-xs text-ink-gray-6"
				>Most ordered first</span
			>
		</header>
		<div class="flex flex-col border-t border-outline-gray-1">
			<StockRow
				v-for="row in shown"
				:key="row.colour"
				:row="row"
				:starred="isStarred(card.fabric, row.colour)"
				:ticked="stockList.ticking ? inStockList(card.fabric, row.colour) : null"
				@tick="emit('tick', row)"
				@open="emit('open', row)"
				@action="(kind) => emit('action', kind, row)"
			/>
		</div>
		<button
			v-if="card.rows.length > FIRST && !all"
			type="button"
			class="tap border-t border-outline-gray-1 px-4 py-3 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-1 active:bg-surface-gray-2"
			@click="all = true"
		>
			Show all {{ card.rows.length }} colours
		</button>
		<p
			v-else-if="card.colours > card.rows.length"
			class="border-t border-outline-gray-1 px-4 py-3 text-sm text-ink-gray-6"
		>
			Showing {{ card.rows.length }} of {{ card.colours }} colours. Add a colour to the
			search to find the rest.
		</p>
	</section>
</template>

<script setup>
// One fabric with its colours, the most ordered first: eight rows, then the rest on request.
import { computed, ref } from "vue";
import StockRow from "@/components/StockRow.vue";
import { inStockList, stockList } from "@/utils/stockList";
import { isStarred } from "@/utils/stockStars";

const props = defineProps({ card: { type: Object, required: true } });
const emit = defineEmits(["open", "action", "tick"]);
const FIRST = 8;
const all = ref(false);
const shown = computed(() => (all.value ? props.card.rows : props.card.rows.slice(0, FIRST)));
</script>
