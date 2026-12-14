<template>
	<button
		type="button"
		class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-4 py-3 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
		:aria-label="`Claim ${row.name}, ${rupees(row.total_claimed_amount)}, ${claimLabel(row)}`"
		@click="emit('open', row.name)"
	>
		<LucideReceipt class="size-5 shrink-0 text-ink-gray-5" />
		<span class="flex min-w-0 flex-1 flex-col">
			<span class="truncate text-base tabular-nums text-ink-gray-9">{{
				rupees(row.total_claimed_amount)
			}}</span>
			<span class="text-sm text-ink-gray-6">{{
				dayjs(row.posting_date).format("D MMM YYYY")
			}}</span>
		</span>
		<span
			class="shrink-0 rounded-full px-2 py-0.5 text-xs font-medium"
			:class="claimTone(row)"
			>{{ claimLabel(row) }}</span
		>
		<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" aria-hidden="true" />
	</button>
</template>

<script setup>
import dayjs from "dayjs";
import { claimLabel, claimTone } from "@/utils/claims";
import { rupees } from "@/utils/format";

// One expense claim in a list (Me, My claims). Emits "open" with its name.
defineProps({ row: { type: Object, required: true } });
const emit = defineEmits(["open"]);
</script>
