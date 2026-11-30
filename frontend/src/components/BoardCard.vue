<template>
	<button
		type="button"
		class="board-card flex w-full flex-col gap-1 rounded-field border border-outline-gray-1 bg-surface-base p-3.5 text-left shadow-card transition-[border-color,opacity] hover:border-outline-gray-3"
		:class="lifted && 'opacity-35'"
	>
		<span class="flex items-start gap-3">
			<span class="min-w-0 flex-1 truncate text-base font-semibold text-ink-gray-9">{{
				row.title
			}}</span>
			<span
				v-if="isDeal"
				class="shrink-0 text-base font-semibold tabular-nums"
				:class="row.deal_value ? 'text-ink-gray-9' : 'text-ink-gray-5'"
				>{{ row.deal_value ? money(row.deal_value, row.currency) : "—" }}</span
			>
		</span>
		<span class="truncate text-sm text-ink-gray-6">{{ second }}</span>
		<span class="flex items-center gap-2 pt-2">
			<span v-if="showOwner" class="flex min-w-0 items-center gap-1.5">
				<InitialsAvatar :name="row.owner_name || '?'" size="xs" />
				<span class="truncate text-sm text-ink-gray-7">{{
					firstName(row.owner_name) || "Unassigned"
				}}</span>
			</span>
			<StatusBadge v-if="badge" :badge="badge" />
			<span
				v-if="isDeal"
				class="ml-auto flex shrink-0 items-center gap-1 text-sm"
				:class="closingLate ? 'text-danger' : 'text-ink-gray-6'"
				:title="
					row.expected_closure_date ? 'Expected closing date' : 'No closing date yet'
				"
			>
				<LucideCalendarClock class="size-3.5" aria-hidden="true" />
				{{ closingText }}
			</span>
			<span
				v-else-if="row.mobile_no"
				class="ml-auto flex shrink-0 items-center gap-1 text-sm text-ink-gray-6"
			>
				<LucidePhone class="size-3.5" aria-hidden="true" />
				{{ row.mobile_no }}
			</span>
		</span>
	</button>
</template>

<script setup>
// A deal or lead on the Pipeline board. A deal: name and value, its contact, then its owner (on a team
// list), how it's doing and when it should close. A lead: name, company, owner and phone.
// The board (PipelineBoard) handles tapping and dragging it.
import dayjs from "dayjs";
import { computed } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { firstName, money } from "@/utils/format";

const props = defineProps({
	row: { type: Object, required: true },
	badge: { type: Object, default: null },
	// on a region, team or queue list: who has it
	showOwner: { type: Boolean, default: false },
	// being dragged: the card stays in place, faded, while its copy follows the finger
	lifted: { type: Boolean, default: false },
});

const isDeal = computed(() => props.row.doctype !== "CRM Lead");

const second = computed(() => {
	const row = props.row;
	const other = isDeal.value ? row.lead_name : row.organization;
	const parts = [other && other !== row.title ? other : ""];
	if (props.showOwner) parts.push(row.territory);
	return parts.filter(Boolean).join(" · ") || (isDeal.value ? "No contact yet" : "Lead");
});

const closingLate = computed(
	() =>
		props.row.expected_closure_date &&
		dayjs(props.row.expected_closure_date).isBefore(dayjs(), "day")
);
const closingText = computed(() =>
	props.row.expected_closure_date
		? dayjs(props.row.expected_closure_date).format("D MMM")
		: "No date"
);
</script>

<style scoped>
/* a long press lifts the card to drag it: no text selection or phone callout menu on the way */
.board-card {
	-webkit-user-select: none;
	user-select: none;
	-webkit-touch-callout: none;
}
</style>
