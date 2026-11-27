<template>
	<button
		type="button"
		class="flex w-full flex-col gap-2 rounded-field border border-outline-gray-1 bg-surface-base p-3 text-left transition-colors hover:border-outline-gray-3"
		@click="emit('open')"
	>
		<span class="flex items-center gap-2.5">
			<InitialsAvatar :name="row.title" size="sm" />
			<span class="min-w-0 flex-1 truncate text-base font-medium text-ink-gray-9">{{
				row.title
			}}</span>
		</span>
		<span class="flex items-center gap-2">
			<span class="min-w-0 flex-1 truncate text-sm text-ink-gray-6">
				{{ row.deal_value ? money(row.deal_value, row.currency) : "No value yet" }}
				<template v-if="row.lead_name && row.lead_name !== row.title">
					· {{ row.lead_name }}</template
				>
			</span>
			<StatusBadge :badge="badge" />
		</span>
		<span v-if="showOwner" class="flex items-center gap-1.5 truncate text-sm text-ink-gray-6">
			<LucideUserRound class="size-3.5 shrink-0" aria-hidden="true" />
			<span class="truncate">{{
				[row.owner_name || "Unassigned", row.territory].filter(Boolean).join(" · ")
			}}</span>
		</span>
	</button>
</template>

<script setup>
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { money } from "@/utils/format";

defineProps({
	row: { type: Object, required: true },
	badge: { type: Object, default: null },
	// on a region, team or queue list: who has the deal and where
	showOwner: { type: Boolean, default: false },
});
const emit = defineEmits(["open"]);
</script>
